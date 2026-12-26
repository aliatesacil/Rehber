#!/usr/bin/env python3
"""Masa köprüsünün yüz tanıması: yalnız açık rızasıyla kaydedilmiş kişileri tanır (usb_read_bridge.py --faces).

Mahremiyet (docs/tubitak-2204a/etik/VERI_YONETIMI_VE_KVKK.md, bölüm 8):
- Varsayılan kapalı; köprü --faces ile açılır. İnsanlı deneylerde (Deney D, Deney E) açılmaz.
- Kayıt yalnız masa sayfasından: ad + "bu kişi açık rıza verdi" onayı. Fotoğraf saklanmaz; yalnız 128 sayılık yüz
  şablonu (SFace özelliği, örneklerin ortalaması) ve rıza kaydı (tarih, nereden) tutulur.
- Dosya deponun dışında: ~/.local/share/rehber-yuz/kayitli.json, klasör 0700, dosya 0600 (yalnız bu kullanıcı).
- Tanınmayan kişiye ad tahmin edilmez ("tanımadığım biri"); eşiğe yakın eşleşme "… olabilir, emin değilim" olur.
- Kişi tek tek ya da hepsi birden silinir.

Modeller (OpenCV model deposu opencv_zoo, .tools/face-models, SHA-256 ile sabitlenmiş): YuNet yüz bulucu (MIT),
SFace yüz eşleyici (Apache-2.0). Aynı kişi eşiği: kosinüs >= 0,363 (OpenCV samples/dnn/face_detect.py); bu kamerada
ayarlanmadı, bu yüzden 0,45'in altı "olabilir" diye söylenir.
"""
import datetime
import hashlib
import json
import os
import re
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODEL_DIR = ROOT / '.tools/face-models'
DETECTOR = 'face_detection_yunet_2023mar.onnx'
RECOGNIZER = 'face_recognition_sface_2021dec.onnx'
MODEL_SHA256 = {
    DETECTOR: '8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4',
    RECOGNIZER: '0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79',
}
MODEL_URL = 'https://github.com/opencv/opencv_zoo/raw/main/models/{}/{}'
DEFAULT_STORE = Path(os.environ.get('XDG_DATA_HOME') or Path.home() / '.local/share') / 'rehber-yuz/kayitli.json'

MATCH = 0.363        # same person at or above (OpenCV samples/dnn/face_detect.py, SFace cosine)
SURE = 0.45          # below this a match is said as "olabilir, emin değilim" (not calibrated on this camera)
MARGIN = 0.05        # another enrolled person this close to the best is also "emin değilim"
MIN_FACE_PX = 40     # narrower faces (far away) are counted but not identified
ENROLL_SAMPLES = 5
_NAME_RE = re.compile(r"[A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû][A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû .'-]{0,39}")
_COUNT = {2: 'İki', 3: 'Üç', 4: 'Dört', 5: 'Beş', 6: 'Altı', 7: 'Yedi', 8: 'Sekiz', 9: 'Dokuz', 10: 'On'}


def _np():
    import numpy  # noqa: E402  (with OpenCV; imported here so the module loads without it)
    return numpy


def unit(vector):
    np = _np()
    v = np.asarray(vector, dtype=np.float64).ravel()
    n = float(np.linalg.norm(v))
    return v / n if n else v


def cosine(a, b):
    return float(_np().dot(unit(a), unit(b)))


def _sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


class FaceEngine:
    """YuNet ile yüz bulur, SFace ile her yüzün birim uzunlukta 128 sayılık özelliğini çıkarır."""

    def __init__(self, model_dir=MODEL_DIR, score=0.8):
        model_dir = Path(model_dir)
        for name, digest in MODEL_SHA256.items():
            path = model_dir / name
            if not path.exists():
                folder = 'face_detection_yunet' if name == DETECTOR else 'face_recognition_sface'
                raise RuntimeError(f'{path} yok; indirin: curl -L -o {path} {MODEL_URL.format(folder, name)}')
            if _sha256(path) != digest:
                raise RuntimeError(f'{path} beklenen dosya değil (SHA-256 tutmuyor)')
        import cv2  # noqa: E402  (opencv-python-headless)
        if hasattr(cv2, 'utils') and hasattr(cv2.utils, 'logging'):
            cv2.utils.logging.setLogLevel(cv2.utils.logging.LOG_LEVEL_ERROR)
        self.cv2, self.np = cv2, _np()
        self.detector = cv2.FaceDetectorYN.create(str(model_dir / DETECTOR), '', (320, 320), score, 0.3, 50)
        self.recognizer = cv2.FaceRecognizerSF.create(str(model_dir / RECOGNIZER), '')
        self.lock = threading.Lock()   # OpenCV dnn objects are not thread-safe

    def faces(self, jpeg):
        """[{'box': (x, y, w, h), 'score', 'feature' (None if the face is too small), 'width'}], soldan sağa."""
        img = self.cv2.imdecode(self.np.frombuffer(jpeg, self.np.uint8), self.cv2.IMREAD_COLOR)
        if img is None:
            raise ValueError('JPEG çözülemedi')
        height, width = img.shape[:2]
        with self.lock:
            self.detector.setInputSize((width, height))
            _, rows = self.detector.detect(img)
            found = []
            for row in ([] if rows is None else rows):
                x, y, w, h = (float(v) for v in row[:4])
                feature = None
                if w >= MIN_FACE_PX:
                    feature = unit(self.recognizer.feature(self.recognizer.alignCrop(img, row)))
                found.append({'box': (x, y, w, h), 'score': float(row[-1]), 'feature': feature, 'width': width})
        return sorted(found, key=lambda f: f['box'][0])


class FaceRegistry:
    """Kayıtlı kişiler: ad -> şablon + rıza kaydı. Dosya yalnız bu kullanıcıya açık; fotoğraf tutulmaz."""

    def __init__(self, path=DEFAULT_STORE):
        self.path = Path(path)
        self.lock = threading.Lock()
        self.people = {}
        if self.path.exists():
            data = json.loads(self.path.read_text(encoding='utf-8'))
            for name, rec in data.get('people', {}).items():
                self.people[name] = {**rec, 'template': unit(rec['template'])}

    def _save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        os.chmod(self.path.parent, 0o700)
        data = {'format': 'rehber-yuz-1',
                'note': 'Yalnız açık rızasıyla kaydedilmiş kişilerin SFace yüz şablonu; fotoğraf yok. '
                        'Silmek için masa sayfası ya da bu dosyayı silin.',
                'people': {n: {**r, 'template': [round(float(v), 6) for v in r['template']]}
                           for n, r in self.people.items()}}
        tmp = self.path.with_name(self.path.name + '.tmp')
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        os.chmod(tmp, 0o600)
        os.replace(tmp, self.path)

    @staticmethod
    def clean_name(name):
        name = ' '.join(str(name or '').split())
        if not _NAME_RE.fullmatch(name):
            raise ValueError('Ad 1–40 harf olmalı (boşluk, kesme, tire olabilir).')
        return name

    def enroll(self, name, features, consent, source='masa sayfası', now=None):
        if consent is not True:
            raise ValueError('Açık rıza onayı olmadan yüz kaydedilmez.')
        name = self.clean_name(name)
        features = [unit(f) for f in features]
        if len(features) < 3:
            raise ValueError('En az 3 yüz örneği gerekir.')
        for i, a in enumerate(features):   # all samples must be the same person
            for b in features[i + 1:]:
                if cosine(a, b) < MATCH:
                    raise ValueError('Örnekler aynı kişiye benzemiyor; karede yalnız kaydedilecek kişi olsun.')
        template = unit(_np().mean(features, axis=0))
        with self.lock:
            for other, rec in self.people.items():
                if other != name and cosine(template, rec['template']) >= SURE:
                    raise ValueError(f'Bu yüz zaten "{other}" olarak kayıtlı.')
            stamp = (now or datetime.datetime.now()).isoformat(timespec='seconds')
            self.people[name] = {'template': template, 'samples': len(features),
                                 'consent': {'explicit': True, 'recorded_at': stamp, 'source': source}}
            self._save()
        return name

    def delete(self, name):
        with self.lock:
            if self.people.pop(name, None) is None:
                return False
            self._save()
            return True

    def clear(self):
        with self.lock:
            self.people = {}
            self._save()

    def names(self):
        with self.lock:
            return [{'name': n, 'enrolled_at': r['consent']['recorded_at'], 'samples': r['samples']}
                    for n, r in sorted(self.people.items())]

    def identify(self, feature):
        """(ad ya da None, en iyi benzerlik, emin mi). Eşiğin altı: None. Ad asla tahmin edilmez."""
        with self.lock:
            scored = sorted(((cosine(feature, r['template']), n) for n, r in self.people.items()), reverse=True)
        if not scored or scored[0][0] < MATCH:
            return None, (scored[0][0] if scored else 0.0), False
        best, name = scored[0]
        runner = scored[1][0] if len(scored) > 1 else None
        sure = best >= SURE and (runner is None or best - runner >= MARGIN)
        return name, best, sure


def position(box, width):
    centre = (box[0] + box[2] / 2) / width
    return 'solda' if centre < 1 / 3 else ('sağda' if centre > 2 / 3 else 'önünüzde')


def _who(item):
    if item['small']:
        return 'uzakta biri'
    if item['name'] is None:
        return 'tanımadığım biri'
    return item['name'] if item['sure'] else f"{item['name']} olabilir"


def describe(items):
    """Soldan sağa sıralı yüzlerden Türkçe cümle. items: [{'name', 'sure', 'small', 'position'}]."""
    if not items:
        return 'Karşınızda bir yüz görmüyorum.'
    unsure = any(i['name'] and not i['sure'] for i in items)
    tail = ', emin değilim.' if unsure else '.'
    if len(items) == 1:
        item = items[0]
        where = 'Önünüzde' if item['position'] == 'önünüzde' else item['position'].capitalize()
        if item['small']:
            return f'{where} uzakta biri var; tanımak için daha yakından bakın.'
        if item['name'] and not item['sure']:
            return f"{where} {item['name']} olabilir, emin değilim."
        return f'{where} {_who(item)} var.'
    shown = items[:4]
    parts = [f"{i['position']} {_who(i)}" for i in shown]
    more = f' ve {len(items) - len(shown)} kişi daha' if len(items) > len(shown) else ''
    count = _COUNT.get(len(items), str(len(items)))
    return f"{count} kişi var: {', '.join(parts)}{more}{tail}"


class FaceReader:
    """Köprünün okuyucu arayüzü: jpeg -> {'ok', 'answer', 'faces', ...}. Görüntü ve yüz özelliği saklanmaz."""

    def __init__(self, engine, registry):
        self.engine, self.registry = engine, registry

    def __call__(self, jpeg):
        t0 = time.perf_counter()
        try:
            found = self.engine.faces(jpeg)
        except ValueError:
            return {'ok': False, 'answer': 'Görüntü çözülemedi.', 'diagnosis': 'bad_jpeg', 'reader': 'faces',
                    'faces': [], 'full_text': ''}
        items = []
        for f in found:
            name, score, sure = (None, 0.0, False) if f['feature'] is None else self.registry.identify(f['feature'])
            items.append({'name': name, 'sure': sure, 'small': f['feature'] is None, 'score': round(score, 3),
                          'position': position(f['box'], f['width'])})
        return {'ok': bool(items), 'answer': describe(items), 'diagnosis': '' if items else 'no_face',
                'reader': 'faces', 'faces': items, 'full_text': '',
                'face_ms': round((time.perf_counter() - t0) * 1000, 1)}

    def enroll(self, name, consent, next_frame, n=ENROLL_SAMPLES, timeout=8.0):
        """Rıza ve ad denetlenmeden kamera karesine bakılmaz; sonra n örnek toplanır ve kaydedilir."""
        if consent is not True:
            raise ValueError('Açık rıza onayı olmadan yüz kaydedilmez.')
        name = self.registry.clean_name(name)
        features = collect_samples(next_frame, self.engine, n=n, timeout=timeout)
        return self.registry.enroll(name, features, consent=True)


def collect_samples(next_frame, engine, n=ENROLL_SAMPLES, timeout=8.0, clock=time.monotonic):
    """Kayıt için n ayrı karede tek ve yeterince büyük yüzün özelliğini toplar; olmazsa sebebiyle ValueError.

    next_frame(): yeni bir önizleme JPEG'i (ya da zaman aşımında None). Kareler ve yüzler bellekte kalır, yazılmaz.
    """
    features, reasons = [], {}
    deadline = clock() + timeout
    while len(features) < n and clock() < deadline:
        jpeg = next_frame()
        if jpeg is None:
            continue
        try:
            found = engine.faces(jpeg)
        except ValueError:
            continue
        if len(found) != 1:
            key = 'karede yüz yok' if not found else 'karede birden çok yüz var'
            reasons[key] = reasons.get(key, 0) + 1
        elif found[0]['feature'] is None:
            reasons['yüz çok küçük, yaklaşsın'] = reasons.get('yüz çok küçük, yaklaşsın', 0) + 1
        else:
            features.append(found[0]['feature'])
    if len(features) < n:
        why = max(reasons, key=reasons.get) if reasons else 'kamera kare göndermedi'
        raise ValueError(f'Kayıt olmadı: {why}. Kişi kameraya tek başına, yakından baksın.')
    return features
