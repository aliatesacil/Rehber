#!/usr/bin/env python3
"""USB kablosuyla okuma döngüsü: ESP32-CAM kareyi kablodan gönderir, dizüstü okur, cevabı aynı kablodan geri yollar.

Cihaz: firmware/esp32/RehberUsbRead (AI-Thinker ESP32-CAM + ESP32-CAM-MB, CH340). Wi-Fi kullanılmaz.
Protokol (1 500 000 baud, sayılar little-endian, crc32 = zlib.crc32):
  cihaz -> dizüstü  "#..."\\n                                  metin satırı
                    "RFRM" u32 uzunluk, JPEG                    canlı önizleme (VGA)
                    "RIMG" u32 id, u32 uzunluk, u32 crc, JPEG   okuma karesi (UXGA)
  dizüstü -> cihaz  "READ <id>"\\n, "LIVE 0|1"\\n
                    "RTXT" u32 id, u32 uzunluk, u32 crc, UTF-8  cevap; cihaz "#TXT <id> ok ..." ile onaylar
Okuma: varsayılan yerel Tesseract + services/ocr/app.py Engine.ask (ağ gerekmez, bulut kapalı);
--vlm MODEL verilirse yazıyı Ollama'daki yerel görsel dil modeli çıkarır (önerilen gemma4:e4b-it-q4_K_M; 8 Ara 2026
ölçümü README'de), cevap aynı yoldan kurulur ve son kullanma tarihi / fiyat / doz Tesseract'ın aynı kare okumasıyla
doğrulanmadıkça söylenmez. Model ikinci bir çağrıyla kareye bakar (scene_look.py): yol tabelasının adını ve anlamını,
kare yazısızsa öndeki cismi, giysiyse rengiyle söyler. Model yanıt vermezse Tesseract'ın okuması seslendirilmez ("okuyamadım").
--server verilirse aynı kare REHBER sunucusunun POST /v1/ask ucuna gider.
Tetik: terminalde Enter, tarayıcıda http://127.0.0.1:8090/ "Oku" düğmesi ya da POST /read.
Yüz tanıma (--faces, varsayılan kapalı): "Kim var?" (sayfa, POST /who ya da terminalde k + Enter) yalnız sayfadan açık
rızayla kaydedilmiş kişileri adıyla söyler; ayrıntı scripts/hardware/face_registry.py.
Sözlü istek (--stt auto, varsayılan): sayfada Konuş (S) ya da "Eller serbest" ("Rehber, ..."); söz yerel Whisper'la
(stt_turkish.py, köprü kendisi başlatır) yazıya çevrilir, bridge_tools.voice_route ne istendiğini, shot_plan nasıl bir
fotoğraf gerektiğini söyler (yazı yakın ve loşsa flaşlı, uzak sahne flaşsız, kişi hiç flaşsız), cevap sesli gelir.
Ses diske yazılmaz. Uçlar: POST /hear (yalnız anla), POST /listen (anla + çek + cevapla).
Konuşma bağlamı ve hafıza (16 Ara 2026 gece, services/ocr/memory.py, TELEFONSUZ_AJAN.md §4.13): köprü son 12 turu (soru,
cevap, okunan yazının özeti) yalnız RAM'de 30 dk tutar; Gemma'nın görsel sorusu son 6 turu ve hafızadan söze en yakın
bilgileri veri olarak görür ("peki kulpu ne renk?"). "Bunu hatırla: …", "neler hatırlıyorsun", "X'i unut", "hafızanı
tamamen sil" (önce sorulur); hafıza --memory-file'da (varsayılan ~/.local/share/rehber-kopru/hafiza.sqlite, 0600; '' =
yalnız RAM). "Unut" konuşmayı siler, hafızayı silmez. --connectors mail,calendar,...: e-posta, takvim, kişiler, hava
(services/ocr/assistant_tools.py, §4.14); gönderme/silme gibi işler "evet"le yapılır.
Otomatik ("netken oku", --auto ya da sayfadaki kutu): kamera sabit odaklı olduğu için sayfayı yaklaştırıp
uzaklaştırırken önizleme sabitlenip son saniyelerin en net karesine yaklaşınca okuma kendiliğinden başlar;
aynı sayfa, sahne değişmeden yeniden okunmaz. Sayfadaki netlik çubuğu en net uzaklığı bulmaya yardım eder.

Örnek:
  .tools/placement-python/bin/python scripts/hardware/usb_read_bridge.py --save /tmp/rehber-usb-okuma
  .tools/placement-python/bin/python scripts/hardware/usb_read_bridge.py --once
  .tools/placement-python/bin/python scripts/hardware/usb_read_bridge.py --auto
  .tools/placement-python/bin/python scripts/hardware/usb_read_bridge.py --auto --vlm gemma4:e4b-it-q4_K_M
  .tools/placement-python/bin/python scripts/hardware/usb_read_bridge.py --server https://rehber.example \\
      --token-file ~/.rehber-token
(pyserial gerekir: .tools/placement-python/bin/pip install pyserial)
"""
import argparse
import base64
import collections
import datetime
import glob
import hmac
import http.client
import http.server
import io
import json
import os
import re
import secrets
import shutil
import socket
import socketserver
import struct
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bridge_tools  # noqa: E402  (instant Q&A, offline QR, dual-cue TL banknotes, age profiles, flash plan)
import tr_speech  # noqa: E402  (services/ocr: "500 mg" -> "beş yüz miligram" before the voice)
import tts  # noqa: E402  (services/ocr: the Piper voice kept loaded, here in a child process)
import local_vlm  # noqa: E402  (services/ocr: the one num_ctx every Ollama request uses)
import scene_look  # noqa: E402  (road signs and objects: second Gemma call)
import web_lookup  # noqa: E402  (--web: optional text-only Wikipedia search)
# The Skydive-like modules live in services/ocr since 16 Dec 2026 (shared with the wristband's server); bridge_tools
# above has put services/ocr on sys.path.
import bridge_settings  # noqa: E402  (answer speed, standing instructions, "unut")
import live_look  # noqa: E402  (live look: Gemma says what changes in front of the camera)
import panel_guide  # noqa: E402  (panel guide: the finger to the wanted button)
import desk_control  # noqa: E402  (--desk: use this computer by voice, every action confirmed)
import memory  # noqa: E402  (conversation context and long-term memory, TELEFONSUZ_AJAN.md §4.13)
MAX_JPEG = 512 * 1024   # as the sketch's kMaxJpeg
MAX_TEXT = 2048         # as the sketch's kMaxText
LIVE_FRESH_S = 1.0      # a preview frame older than this is not read for a QR code or a colour (a full READ is)
LUMA_FRESH_S = 3.0      # an older light level is not said as "now" (the page also calls the feed lost after 3 s)
BAUD = 1_500_000        # 8 Ara 2026, CH340 + ESP32-CAM-MB: 2 Mbaud'da 30 okumanın 27'si bozuk, 1,5 Mbaud ve
                        # 921 600'de 30/30 temiz. Sketch'teki REHBER_USB_BAUD ile aynı olmalı.


# ---------------------------------------------------------------- wire format

def encode_text(read_id, text):
    """Cevap çerçevesi. Metin MAX_TEXT baytı aşarsa UTF-8 karakteri bölünmeden kesilir."""
    data = text.encode('utf-8')
    if len(data) > MAX_TEXT:
        data = data[:MAX_TEXT].decode('utf-8', errors='ignore').encode('utf-8')
    return b'RTXT' + struct.pack('<III', read_id, len(data), zlib.crc32(data)) + data


def read_command(read_id, flash_duty=0):
    if flash_duty and int(flash_duty) > 0:
        d = max(1, min(255, int(flash_duty)))
        return b'READ %d F%d\n' % (read_id, d)
    return b'READ %d\n' % read_id


def _text_lines(chunk):
    """Yalnız '#' ile başlayan yazdırılabilir ASCII satırlar; açılış çöpü ve önizleme artıkları atılır."""
    out = []
    for line in bytes(chunk).split(b'\n'):
        line = line.strip()
        if line.startswith(b'#') and all(32 <= c < 127 for c in line):
            out.append(line.decode('ascii'))
    return out


class LinkParser:
    """Cihazdan gelen bayt akışını olaylara böler.

    feed() şunların listesini döndürür: ('line', str), ('live', jpeg), ('read', id, jpeg), ('bad', id, sebep).
    Bozuk başlık atlanır ve bir sonraki sihirli dizgeden devam edilir.
    """
    _MAGICS = (b'RFRM', b'RIMG')

    def __init__(self):
        self.buf = bytearray()

    def _next_magic(self):
        hits = [i for i in (self.buf.find(m) for m in self._MAGICS) if i >= 0]
        return min(hits) if hits else -1

    def feed(self, data):
        self.buf += data
        events = []
        while True:
            i = self._next_magic()
            if i < 0:
                cut = self.buf.rfind(b'\n')
                if cut >= 0:
                    events += [('line', s) for s in _text_lines(self.buf[:cut])]
                    del self.buf[:cut + 1]
                if len(self.buf) > 512:   # no newline, no magic: junk; keep a possible partial magic
                    del self.buf[:-3]
                return events
            if i:
                events += [('line', s) for s in _text_lines(self.buf[:i])]
                del self.buf[:i]
            magic = bytes(self.buf[:4])
            head = 8 if magic == b'RFRM' else 16
            if len(self.buf) < head:
                return events
            if magic == b'RFRM':
                (n,) = struct.unpack_from('<I', self.buf, 4)
                read_id = crc = None
            else:
                read_id, n, crc = struct.unpack_from('<III', self.buf, 4)
            if not 0 < n <= MAX_JPEG:
                del self.buf[:4]
                continue
            if len(self.buf) < head + n:
                return events
            jpeg = bytes(self.buf[head:head + n])
            del self.buf[:head + n]
            if magic == b'RFRM':
                if jpeg[:2] == b'\xff\xd8':
                    events.append(('live', jpeg))
            elif zlib.crc32(jpeg) != crc:
                events.append(('bad', read_id, 'crc'))
            elif jpeg[:2] != b'\xff\xd8':
                events.append(('bad', read_id, 'jpeg'))
            else:
                events.append(('read', read_id, jpeg))


# ---------------------------------------------------------------- readers (jpeg -> answer text)

def _use_local_tesseract():
    """Sistemde yoksa .tools/ocr-debs içindeki açılmış Debian paketini kullan (gimbal_bench_loop.py gibi)."""
    if shutil.which('tesseract'):
        return True
    root = ROOT / '.tools/ocr-debs/root'
    binary = root / 'usr/bin/tesseract'
    if not binary.exists():
        return False
    tessdata = next((root / 'usr/share/tesseract-ocr').glob('*/tessdata'), None)
    if tessdata is None:
        return False
    os.environ['PATH'] = f"{binary.parent}{os.pathsep}{os.environ.get('PATH', '')}"
    os.environ['LD_LIBRARY_PATH'] = f"{root / 'usr/lib/x86_64-linux-gnu'}{os.pathsep}{os.environ.get('LD_LIBRARY_PATH', '')}"
    os.environ['TESSDATA_PREFIX'] = str(tessdata)
    return True


def _import_app():
    path = str(ROOT / 'services/ocr')
    if path not in sys.path:
        sys.path.insert(0, path)
    import app  # noqa: E402  (services/ocr/app.py; needs Pillow)
    return app


def _need_tesseract():
    if not _use_local_tesseract():
        raise RuntimeError('tesseract bulunamadı: sisteme kurun ya da .tools/ocr-debs içine açın (docs/TOOLS.md)')


class LocalReader:
    """Sunucunun kendi okuma kodu, burada: Engine.ask (bulut kapalı, ses üretilmez)."""

    def __init__(self, mode='smart', question='', profile='yetiskin'):
        _need_tesseract()
        app = _import_app()
        self.app = app
        self.engine = app.Engine()   # its text cache: the second part of a question reads the same photo again
        self.mode, self.question, self.profile = mode, question, bridge_tools.normalize_profile(profile)

    def _ask(self, jpeg, question):
        return self.engine.ask(jpeg, question=question, read_mode=self.mode, profile=self.profile, cloud_consent=False)

    def __call__(self, jpeg, question=None):
        question = question or self.question
        # Engine.ask answers the first intent only; "Son kullanma tarihi ve dozu ne?" (page M) gets both. Each part is
        # asked by itself, so that each is compared with the second reading (until 22 Dec 2026 the raw text answered).
        parts = bridge_tools.medicine_parts(self.app, question) or [question]
        try:
            answers = [self._ask(jpeg, part) for part in parts]
        except self.app.NoTextError as e:
            return {'ok': False, 'answer': e.hint, 'diagnosis': e.diagnosis}
        except (self.app.EngineError, ValueError) as e:
            return {'ok': False, 'answer': 'Okuma sırasında hata oldu.', 'diagnosis': type(e).__name__}
        r = answers[0]
        return {'ok': bool(r.get('ok')), 'answer': bridge_tools.join_part_answers(answers), 'diagnosis': r.get('diagnosis', ''),
                'full_text': r.get('full_text', ''), 'timing_ms': r.get('timing_ms', {})}


VLM_DEFAULT = 'gemma4:e4b-it-q4_K_M'
# Measured on 8 Dec 2026 (README "Yerel görsel dil modeli"): English instruction, Turkish text kept, [?] for unreadable.
VLM_PROMPT = ("Transcribe all the text in this image exactly as written, line by line, keeping the original language "
              "and characters (the text is usually Turkish: keep ç ğ ı İ ö ş ü). If a part is unreadable, write [?] "
              "instead of guessing. If there is no text, answer only NONE. Output only the text.")
_VLM_CONTROL_RE = re.compile(r'<[a-z_]+>')         # leaked control tokens, e.g. <start_of_image> (Gemma 3n)
# LaTeX and arrow glyphs for the arrows on a sign: "Hamitler 9 $\rightarrow$" (Gemma 4 E4B, 10 Dec 2026) would be
# spoken as "dolar rightarrow". The arrow's meaning comes from the second look, not from the text.
_VLM_ARROW_RE = re.compile(r'\$?\\(?:long)?(?:right|left|up|down|nearrow|nwarrow)?(?:arrow|nearrow|nwarrow)\$?|'
                           r'\$\s*\$|[\u2190-\u21ff\u27f0-\u27ff\u2b00-\u2b0f]')
_VLM_NONE_RE = re.compile(r'\s*\bNONE\W*$')       # "NONE" tacked onto real text


def clean_transcription(text):
    """Model çıktısını yazıya indirger: sızan denetim belirteçleri, [?] işaretleri ve NONE atılır; aynı satır art arda
    3+ kez geliyorsa (tekrar döngüsü) bire indirilir. Tekrarlanan rakamlara dokunulmaz: "0 0 0 0 0 0 0 4" gerçek bir
    kitapçık numarası olabilir; döngünün boyunu num_predict sınırlar. Yazı yoksa ''."""
    text = _VLM_ARROW_RE.sub(' ', _VLM_CONTROL_RE.sub(' ', text or '')).replace('[?]', ' ')
    lines = [_VLM_NONE_RE.sub('', ' '.join(line.split())) for line in text.splitlines()]
    lines = [line for line in lines if line]
    out, i = [], 0
    while i < len(lines):
        j = i
        while j < len(lines) and lines[j] == lines[i]:
            j += 1
        out.extend(lines[i:j] if j - i < 3 else [lines[i]])
        i = j
    return '\n'.join(out).strip()


def cut_connections(conns, lock):
    """Shut the sockets of open model requests: Ollama stops generating, the waiting call raises OSError."""
    with lock:
        open_now = list(conns)
        for conn in open_now:
            conn.cut = True   # still connecting (no socket yet): _post sees this when the connection stands
    for conn in open_now:
        sock = conn.sock
        if sock is not None:
            try:
                sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass


class ModelChannel:
    """OllamaReader'ın modeline ikinci hat: canlı bakış, panel rehberi ve ekran tarifi. Kendi bağlantı kümesi
    vardır: bir okuma başlayınca yalnız bu hat kesilir (GPU okumaya kalır), Durdur ikisini de keser."""

    def __init__(self, reader, timeout):
        self.reader, self.timeout = reader, timeout
        self.model = reader.model
        self._inflight, self._lock = set(), threading.Lock()

    def generate(self, body):
        r = self.reader
        if r._think is None:
            r.check()
        if r._think:
            body['think'] = False
        return r._post('/api/generate', body, inflight=(self._inflight, self._lock), timeout=self.timeout)

    def abort(self):
        cut_connections(self._inflight, self._lock)


class OllamaReader:
    """Yazıyı yerel görsel dil modeli (Ollama) çıkarır; cevap ve sayı denetimi servisin kendi yolundan geçer.

    - Model yazıyı aynen çıkarır (VLM_PROMPT); Tesseract aynı kareyi aynı anda işlemcide okur.
    - Cevap Tesseract yolundaki gibi `answer_question` ile kurulur, sonra bulut katmanının çift okuyucu kuralından geçer
      (`verify_critical_values` + `compose_speech`): Tesseract'ın doğrulamadığı son kullanma tarihi, fiyat ve doz
      söylenmez ("... doğrulayamadım, bu yüzden söylemiyorum"). Ölçüm: Gemma 3n "12.2027"yi "12.02.2027" okumuştu.
    - Model yazıyı okuduktan sonra ikinci bir çağrıyla kareye "bakar" (scene_look): yol tabelası varsa adını ve
      anlamını, kare yazısızsa öndeki cismi, giysiyse rengini ve desenini söyler. Uzun yazıda (kitap sayfası, > LOOK_MAX_WORDS sözcük) bu çağrı
      yapılmaz.
    - Yazıyı yalnız model okur. Model yanıt vermezse (Ollama kapalı, zaman aşımı) Tesseract'ın okuması seslendirilmez:
      bu kamerada çoğu zaman anlamsız (8 Ara: 145 karede 31 bilinen sözcük); "okuyamadım" denir. Tesseract yalnız
      sayı denetçisidir.
    generate / ocr / today: testlerde sahteyle değiştirilir.
    """
    CHECKED = (('expiry', 'expiry'), ('dosage', 'dosage'), ('price', 'price'))   # highlight key -> critical kind
    LOOK_MAX_WORDS = 25   # a road sign has a handful of words; a page of a book is not looked at as a scene
    WEB_KINDS = ('object', 'clothing', 'text')   # road signs keep their fixed sentences (and the ear check last)
    # Questions whose answer is a number or a medicine/food detail go through the transcription, where Tesseract
    # verifies every number; Gemma's free answer is used only for what the text cannot answer (colour, light, "bu ne").
    ASK_TEXT_INTENTS = ('expiry', 'dosage', 'allergen', 'price', 'phone', 'number')
    ASK_PERSON = 'Görüntüde bir kişi var. Kişileri anlatmıyorum; kim olduğunu "Kim var?" söyler.'
    ASK_UNSURE = 'Bunu görüntüden anlayamadım. Kamerayı biraz uzaklaştırıp tekrar sor.'
    VLM_FAILED = 'Okuyamadım, yerel model cevap vermedi. Biraz sonra tekrar dene.'

    def __init__(self, model=VLM_DEFAULT, url='http://127.0.0.1:11434', mode='smart', question='', profile='yetiskin',
                 timeout=15.0, max_tokens=600, generate=None, ocr=None, today=None, web=None, enhance=None,
                 enhance_vlm=False, enhance_ocr=False):
        if ocr is None:
            _need_tesseract()
        self.app = _import_app()
        self.filter_unsafe = sys.modules['scene'].filter_unsafe_speech   # imported by app (services/ocr/scene.py)
        self.engine = self.app.Engine(enable_cache=False)
        self.model, self.url, self.mode, self.question, self.profile = model, url.rstrip('/'), mode, question, profile
        self.timeout, self.max_tokens, self.today = timeout, max_tokens, today
        self.generate = generate or self._ollama
        self.ocr = ocr or self._tesseract
        self._think = None   # does the model think? (asked once; thinking is switched off for transcription)
        self.web = web       # web_lookup.WebLookup (--web) or None: the model is not even offered a search
        # Phone-style processing (photo_enhance.enhance or None) and which reader gets the processed frame. Measured
        # 10 Dec 2026 (scripts/tests/eval_photo_enhance.py): it does not help Gemma, it helps Tesseract on dim frames.
        self.enhance, self.enhance_vlm, self.enhance_ocr = enhance, enhance_vlm, enhance_ocr
        self._inflight, self._inflight_lock = set(), threading.Lock()   # open Ollama connections (abort cuts them)
        # bridge_settings.Settings (the bridge links it): answer speed and the user's standing instructions
        self.settings = None
        # callable(question) -> the conversation block (memory.context_block) for the visual question; the bridge links
        # it. Never given to the transcription: the text is copied out of the photo, nothing else.
        self.context = None

    def _post(self, path, body, inflight=None, timeout=None):
        """POST JSON to Ollama. Any failure (no server, timeout, HTTP error, abort) is an OSError, as with urllib.

        inflight: (set, lock) the connection is kept in while it is open, so that abort() of its owner can cut it
        (default: this reader's own; the live-look channel has its own, see ModelChannel)."""
        if path == '/api/generate':   # the server's value: another one would make Ollama reload the model (≈4,8 s)
            body = {**body, 'options': {'num_ctx': local_vlm.env_num_ctx(), **body.get('options', {})}}
        conns, lock = inflight or (self._inflight, self._inflight_lock)
        u = urllib.parse.urlsplit(self.url + path)
        conn_cls = http.client.HTTPSConnection if u.scheme == 'https' else http.client.HTTPConnection
        conn = conn_cls(u.hostname, u.port, timeout=timeout or self.timeout)
        with lock:
            conns.add(conn)
        try:
            conn.connect()
            with lock:
                if getattr(conn, 'cut', False):
                    raise OSError('istek kesildi')
            conn.request('POST', u.path or '/', body=json.dumps(body).encode('utf-8'),
                         headers={'Content-Type': 'application/json'})
            r = conn.getresponse()
            data = r.read()
            if r.status >= 400:
                raise OSError(f'Ollama HTTP {r.status}: {data[:200].decode("utf-8", "replace")}')
            return json.loads(data.decode('utf-8'))
        except http.client.HTTPException as e:   # cut mid-answer (abort) or a broken reply
            raise OSError(f'{type(e).__name__}: {e}') from e
        finally:
            with lock:
                conns.discard(conn)
            conn.close()

    def abort(self):
        """Durdur: cut every open model request. Ollama stops generating when its client goes away, so the GPU is
        free for the next question; the waiting call raises OSError and its (unwanted) answer never comes."""
        cut_connections(self._inflight, self._inflight_lock)

    def channel(self, timeout=None):
        """A second line to the same model for live look, the panel guide and the screen (ModelChannel): cut on its
        own, so that a read can take the GPU from live look without stopping a read, and Durdur stops both."""
        return ModelChannel(self, timeout or live_look.MODEL_TIMEOUT_S)

    def speed_cfg(self):
        return self.settings.speed_cfg() if self.settings is not None else {'id': 'careful',
                                                                             **bridge_settings.SPEEDS['careful']}

    def instructions(self):
        return self.settings.prompt_block() if self.settings is not None else ''

    def _context(self, question):
        try:
            return (self.context(question) or '') if callable(self.context) else ''
        except Exception:   # noqa: BLE001  (the context never costs the answer)
            return ''

    def _for_model(self, jpeg):
        """Hızlı kip: Gemma küçültülmüş kareyi görür (Tesseract her zaman tam kareyi; sayılar orada denetlenir)."""
        side = self.speed_cfg().get('vlm_max_side')
        if not side:
            return jpeg
        try:
            from PIL import Image
            with Image.open(io.BytesIO(jpeg)) as im:
                if max(im.size) <= side:
                    return jpeg
                im = im.convert('RGB')
                im.thumbnail((side, side))
                buf = io.BytesIO()
                im.save(buf, 'JPEG', quality=90)
                return buf.getvalue()
        except (OSError, ValueError):
            return jpeg

    def check(self):
        """Model Ollama'da var mı ve görüntü alıyor mu? Yeteneklerini döndürür; yoksa RuntimeError."""
        try:
            caps = self._post('/api/show', {'model': self.model}).get('capabilities', [])
        except (OSError, ValueError) as e:
            raise RuntimeError(f'Ollama\'ya ulaşılamadı ya da model yok ({e}); kurulum: ollama pull {self.model}') from e
        if 'vision' not in caps:
            raise RuntimeError(f'{self.model} görüntü almıyor (yetenekler: {", ".join(caps)})')
        self._think = 'thinking' in caps
        return caps

    def warm_up(self):
        """Modeli belleğe yükler: ilk okuma yükleme süresini beklemesin."""
        self._post('/api/generate', {'model': self.model, 'keep_alive': '30m'})

    def _ollama(self, body):
        if self._think is None:
            self.check()
        if self._think:
            body['think'] = False   # otherwise the token budget goes to hidden reasoning
        return self._post('/api/generate', body)

    def transcribe(self, jpeg):
        tokens = min(self.max_tokens, self.speed_cfg().get('transcribe_tokens') or self.max_tokens)
        body = {'model': self.model, 'prompt': VLM_PROMPT, 'images': [base64.b64encode(jpeg).decode('ascii')],
                'stream': False, 'keep_alive': '30m', 'options': {'temperature': 0, 'num_predict': tokens}}
        r = self.generate(body)
        return clean_transcription(r.get('response', '')), r.get('done_reason')

    def look(self, jpeg):
        """İkinci çağrı: tabela ve cisim, şemaya bağlı JSON (scene_look.LOOK_SCHEMA). Bozuk cevap -> None."""
        prompt, schema = scene_look.look_request(web=self.web is not None)
        body = {'model': self.model, 'prompt': prompt,
                'images': [base64.b64encode(jpeg).decode('ascii')], 'stream': False, 'keep_alive': '30m',
                'format': schema, 'options': {'temperature': 0, 'num_predict': 330}}
        r = self.generate(body)
        try:
            return scene_look.parse_look(json.loads(r.get('response') or ''))
        except ValueError:
            return None

    def lookup(self, look, text, kind, spoken):
        """--web: Gemma bir arama istediyse ve sorgu süzgeçten geçerse Wikipedia'dan tek cümle ekler.

        Dışarı yalnız sorgu metni gider; görüntü ve karenin yazısı gitmez. Arama başarısız, ilgisiz ya da cümle
        doz/fiyat/tarih/telefon içeriyorsa cevap olduğu gibi kalır. Döner: (kayıt ya da None, cümle).
        """
        query = (look or {}).get('search_query', '')
        if self.web is None or not query or kind not in self.WEB_KINDS:
            return None, spoken
        reason = self.web.block_reason(query, text, look)
        if reason:
            return {'query': query, 'blocked': reason}, spoken
        info, sentence, t0 = {'query': query}, '', time.perf_counter()
        try:
            results = self.web.search(query)
            info['titles'] = [f'{r["lang"]}: {r["title"]}' for r in results]
            if results:
                seen = {'object': look.get('object', ''), 'text_read': (text or '')[:300]}
                r = self.generate(web_lookup.summary_request(self.model, query, seen, results))
                sentence = web_lookup.parse_summary(r.get('response'))
        except (OSError, ValueError) as e:   # no network, Wikipedia or the model too slow: the answer stands
            info['error'] = f'{type(e).__name__}: {e}'
        info['ms'] = round((time.perf_counter() - t0) * 1000, 1)
        if sentence and not web_lookup.sentence_ok(sentence):
            info['dropped'] = sentence
        elif sentence:
            sentence = self.filter_unsafe(sentence)[0]
            info['sentence'] = sentence
            spoken = f'{spoken} {web_lookup.PREFIX}{sentence}'
        return info, spoken

    def _tesseract(self, jpeg, image, diag):
        with tempfile.TemporaryDirectory(prefix='rehber-vlm-') as tmp:
            text, _ = self.engine._extract_raw_text(image, diag, Path(tmp))
        return text

    def _hint(self, diag):
        reason = diag['code'] if diag['code'] != 'ok' else 'no_text'
        return {'ok': False, 'answer': self.app.guidance_hint(reason, self.profile), 'diagnosis': reason, 'full_text': ''}

    def ask(self, jpeg, question, text, ocr_text, diag, info, today, ocr_future=None):
        """Görüntüyle ilgili soru. Tarih/doz/fiyat/numara soruları yazı yolundan (sayılar Tesseract'la doğrulanır),
        geri kalanı Gemma'nın görüntüye bakarak verdiği kısa cevaptan; cevaptaki sayılar da aynı denetimden geçer."""
        intent = self.app.classify_question_intent(question)
        base = {**info, 'kind': 'ask', 'question': question, 'intent': intent}
        if intent in self.ASK_TEXT_INTENTS or (intent == 'summary' and text):
            if ocr_future is not None:
                ocr_text = ocr_future.result() or ''
                base['ocr_text'] = ocr_text
            speech, checked = self._text_answer(text, ocr_text, diag, today, question) if text else ('', [])
            if not speech:
                return {**base, **self._hint(diag), 'ask_path': 'text'}
            return {**base, 'ok': True, 'answer': speech, 'ask_path': 'text', 'diagnosis': '', 'full_text': text,
                    'checked': checked}
        prompt, schema = scene_look.ask_request(question, text, web=self.web is not None,
                                                context=self._context(question))   # §4.13: "peki kulpu ne renk?"
        prompt += self.instructions()   # the user's standing instructions, after the rules (bridge_settings)
        body = {'model': self.model, 'prompt': prompt, 'images': [base64.b64encode(jpeg).decode('ascii')],
                'stream': False, 'keep_alive': '30m', 'format': schema,
                'options': {'temperature': 0, 'num_predict': 200}}
        t0 = time.perf_counter()
        try:
            got = scene_look.parse_ask(self.generate(body).get('response'))
        except (OSError, ValueError) as e:
            got, base['ask_error'] = None, f'{type(e).__name__}: {e}'
        base['ask_ms'] = round((time.perf_counter() - t0) * 1000, 1)
        if ocr_future is not None:   # Tesseract ran in parallel on CPU while Gemma answered on GPU
            ocr_text = ocr_future.result() or ''
            base['ocr_text'] = ocr_text
        checked = []
        if got is None or not got['answer']:
            speech = self.ASK_UNSURE
        elif got['about_person']:
            speech = self.ASK_PERSON
        else:
            speech, checked = self._checked_speech(got['answer'], text, ocr_text, diag, today)
            speech = speech or self.ASK_UNSURE
        if got is not None and speech not in (self.ASK_UNSURE, self.ASK_PERSON):
            pseudo_look = {'sign': 'none', 'object': '', 'search_query': got['search_query']}
            base['web'], speech = self.lookup(pseudo_look, text, 'text', speech)
        elif got is not None and got['search_query']:
            base['web'] = {'query': got['search_query'], 'blocked': 'person' if got['about_person'] else 'no_answer'}
        return {**base, 'ok': speech != self.ASK_UNSURE, 'answer': speech, 'ask_path': 'visual', 'diagnosis': '',
                'full_text': text or '', 'ask': got, 'checked': checked}

    def _checked_speech(self, speech, text, ocr_text, diag, today):
        """Bir cümledeki tarih/doz/fiyat Tesseract'ın okumasında yoksa söylenmez (services/ocr compose_speech)."""
        app, prof = self.app, self.profile
        hi = app.extract_smart_highlights(speech, today=today)
        values = [{'kind': kind, 'value': hi[key]} for key, kind in self.CHECKED if hi.get(key)]
        scene = {'speech': speech, 'hazards': [], 'visible_text': (text or '')[:600], 'critical_values': values,
                 'confidence': 'medium', 'retake_advice': 'none'}
        ocr_hi = app.extract_smart_highlights(ocr_text, today=today) if ocr_text.strip() else {}
        checked = app.verify_critical_values(values, ocr_text, ocr_hi, parse_date=app.parse_expiry_date)
        composed = app.compose_speech(scene, checked, profile=prof, quality_code=diag['code'],
                                      format_expiry=lambda v: app._verified_expiry_phrase(v, prof, today),
                                      parse_date=app.parse_expiry_date)
        speech = self.filter_unsafe(composed['speech'])[0] if composed['speech'] else ''
        return speech, [{k: c[k] for k in ('kind', 'value', 'status')} for c in checked]

    def _text_answer(self, text, ocr_text, diag, today, question=None):
        """Yazıdan cevap (answer_question), sayılar Tesseract'la doğrulanmış. Döner: (cümle, denetim listesi)."""
        app, prof = self.app, self.profile
        hi = app.extract_smart_highlights(text, today=today)
        values = [{'kind': kind, 'value': hi[key]} for key, kind in self.CHECKED if hi.get(key)]
        qa = bridge_tools.answer_question_parts(app, text, question or self.question, read_mode=self.mode,
                                                profile=prof, today=today)   # page M: expiry AND dose
        scene = {'speech': qa['answer'], 'hazards': [], 'visible_text': text[:600], 'critical_values': values,
                 'confidence': 'medium', 'retake_advice': 'none'}
        ocr_hi = app.extract_smart_highlights(ocr_text, today=today) if ocr_text.strip() else {}
        named = qa.get('named_price')   # "Peynir kaç lira?": o satırın tutarı iki okumada karşılaştırılır, toplam değil
        checked = app.verify_critical_values([v for v in values if not (named and v['kind'] == 'price')], ocr_text, ocr_hi,
                                             parse_date=app.parse_expiry_date)
        if named:
            checked.append(app.check_named_price(named, text, ocr_text))
        composed = app.compose_speech(scene, checked, profile=prof, quality_code=diag['code'],
                                      format_expiry=lambda v: app._verified_expiry_phrase(v, prof, today),
                                      parse_date=app.parse_expiry_date, printed=True)
        return composed['speech'], [{k: c[k] for k in ('kind', 'value', 'status')} for c in checked]

    def _processed(self, jpeg, image):
        """(Gemma'nın karesi, Tesseract'ın karesi ve görüntüsü, bilgi): işleme yalnız açık olan okuyucuya gider;
        işleme başarısızsa ikisi de ham kareyi okur."""
        if self.enhance is None or not (self.enhance_vlm or self.enhance_ocr):
            return jpeg, jpeg, image, None
        try:
            processed, info = self.enhance(jpeg)
        except Exception as e:   # noqa: BLE001  (processing must never cost the reading)
            processed, info = jpeg, {'ok': False, 'error': f'{type(e).__name__}: {e}'}
        if not info.get('ok'):
            return jpeg, jpeg, image, {**info, 'vlm': False, 'ocr': False}
        ocr_jpeg, ocr_image = jpeg, image
        if self.enhance_ocr:
            try:
                ocr_jpeg, ocr_image = processed, self.engine._decode_jpeg(processed)
            except ValueError:
                ocr_jpeg, ocr_image = jpeg, image
        return (processed if self.enhance_vlm else jpeg), ocr_jpeg, ocr_image, \
            {**info, 'vlm': self.enhance_vlm, 'ocr': self.enhance_ocr and ocr_jpeg is processed}

    def __call__(self, jpeg, question=None):
        app, prof = self.app, bridge_tools.normalize_profile(self.profile)
        today = self.today or datetime.date.today()
        try:
            image = self.engine._decode_jpeg(jpeg)
        except ValueError:
            return {'ok': False, 'answer': 'Görüntü çözülemedi.', 'diagnosis': 'bad_jpeg', 'full_text': ''}
        diag = app.diagnose_image(image, profile=prof)
        # Ultra-fast zero-VLM paths for light and QR questions (< 25 ms).
        q_intent = app.classify_question_intent(question) if question else None
        if question and q_intent == 'light':
            lt = app.classify_light(image, profile=prof)
            return {'ok': True, 'answer': lt['message'], 'kind': 'ask', 'question': question, 'intent': 'light',
                    'ask_path': 'light', 'diagnosis': '', 'full_text': '', 'reader': self.model, 'vlm_ms': 0.0,
                    'light': lt}
        if question and bridge_tools.is_qr_question(question):
            qr_res = bridge_tools.read_qr_jpeg(jpeg)
            return {**qr_res, 'kind': 'ask', 'question': question, 'intent': 'qr', 'ask_path': 'qr',
                    'full_text': '', 'reader': self.model, 'vlm_ms': 0.0}
        # Visual-only questions (e.g. "Bu ne renk?", "Bu ne?") skip the redundant transcribe() VLM call (~2x faster)
        # while still running Tesseract in parallel so _checked_speech verifies every critical number.
        visual_fast = bool(question) and q_intent not in self.ASK_TEXT_INTENTS and q_intent != 'summary'
        look, look_error, look_ms = None, None, None
        jpeg, ocr_jpeg, ocr_image, enhance_info = self._processed(jpeg, image)   # jpeg: what Gemma sees
        jpeg = self._for_model(jpeg)   # answer speed "Hızlı": a smaller frame for Gemma only
        with ThreadPoolExecutor(max_workers=1) as pool:
            ocr_future = pool.submit(self.ocr, ocr_jpeg, ocr_image, diag)   # CPU, while the model runs on the GPU
            if visual_fast:
                info = {'reader': self.model, 'vlm_ms': 0.0, 'vlm_truncated': False, 'ocr_text': '',
                        'look': None, 'look_ms': None, 'look_error': None, 'web': None, 'enhance': enhance_info}
                return self.ask(jpeg, question, '', '', diag, info, today, ocr_future=ocr_future)
            t0 = time.perf_counter()
            try:
                text, done = self.transcribe(jpeg)
                vlm_error = None
            except (OSError, ValueError) as e:   # Ollama down or too slow (URLError, timeout), bad JSON
                text, done, vlm_error = None, None, f'{type(e).__name__}: {e}'
            vlm_ms = round((time.perf_counter() - t0) * 1000, 1)
            if not question and text is not None and len(text.split()) <= self.LOOK_MAX_WORDS:
                t1 = time.perf_counter()
                try:
                    look = self.look(jpeg)
                except (OSError, ValueError) as e:   # the reading still stands without the second look
                    look_error = f'{type(e).__name__}: {e}'
                look_ms = round((time.perf_counter() - t1) * 1000, 1)
            ocr_text = ocr_future.result() or ''
        if text is None:
            return {'ok': False, 'answer': self.VLM_FAILED, 'diagnosis': 'vlm_error', 'full_text': '',
                    'reader': self.model, 'vlm_error': vlm_error, 'vlm_ms': vlm_ms, 'ocr_text': ocr_text,
                    'enhance': enhance_info}
        info = {'reader': self.model, 'vlm_ms': vlm_ms, 'vlm_truncated': done == 'length', 'ocr_text': ocr_text,
                'look': look, 'look_ms': look_ms, 'look_error': look_error, 'web': None, 'enhance': enhance_info}
        if question:
            return self.ask(jpeg, question, text, ocr_text, diag, info, today)
        text_answer, checked = self._text_answer(text, ocr_text, diag, today) if text else ('', [])
        kind, spoken = scene_look.compose(look, text, text_answer, filter_unsafe=self.filter_unsafe)
        if not spoken:
            return {**info, **self._hint(diag), 'kind': ''}
        info['web'], spoken = self.lookup(look, text, kind, spoken)
        return {**info, 'ok': True, 'answer': spoken, 'kind': kind, 'diagnosis': '', 'full_text': text,
                'checked': checked}


def master_voice(wav):
    """Ses son işlemesi (services/ocr/voice_master.py): eşit yükseklik, kırpılmış sessizlik, tıklamasız uçlar.
    WAV değilse ya da numpy yoksa ses olduğu gibi döner (ses hiçbir zaman okumayı bozmaz)."""
    try:
        import voice_master  # noqa: PLC0415  (services/ocr; numpy)
        return voice_master.master_wav_bytes(wav)
    except Exception:   # noqa: BLE001
        return wav


class _SpeechCache:
    """Son söylenenler (yalnız RAM): "Tekrar et", bekleme sözleri ve aynı cevap yeniden üretilmesin."""

    def __init__(self, size=64):
        self.size, self.lock, self.items = size, threading.Lock(), collections.OrderedDict()

    def get(self, key):
        with self.lock:
            if key in self.items:
                self.items.move_to_end(key)
            return self.items.get(key)

    def put(self, key, wav):
        with self.lock:
            self.items[key] = wav
            self.items.move_to_end(key)
            while len(self.items) > self.size:
                self.items.popitem(last=False)


class PiperVoice:
    """Bilekliğin sesi: cevabı yerel Piper ile WAV'a çevirir (sunucunun TTS'iyle aynı ses modeli). İnternet yok.

    Metin önce Türkçe söylenişe çevrilir (tr_speech: doz, tarih, tutar, saat), Piper'ın üretim gürültüsü kısılır
    (11 Ara 2026, scripts/tests/eval_tts_turkish.py, 3'er koşu: Whisper kelime hatası ort. %12,9 -> %9,8) ve ses
    son işlemeden geçer.

    live (20 Ara 2026): yüklü kalan ses, `wav(söyleniş, length_scale) -> WAV`. Köprünün Python'unda piper_tts yok
    (.tools/placement-python), bu yüzden find() Piper'ın kendi Python'unda bir yardımcı süreç açar (services/ocr/tts.py
    PiperWorker). O konuşamazsa her cümle için `piper` komutu çalışır (eski yol)."""
    DEFAULT_MODEL = ROOT / '.tools/piper-voices/tr_TR-dfki-medium.onnx'
    DEFAULT_PIPER = ROOT / '.tools/agent-e2e/bin/piper'
    NOISE_SCALE, NOISE_W, SENTENCE_SILENCE = tts.NOISE_SCALE, tts.NOISE_W, tts.SENTENCE_SILENCE_S

    def __init__(self, piper, model, run=subprocess.run, timeout=20.0, live=None):
        self.piper, self.model, self.run, self.timeout, self.live = str(piper), str(model), run, timeout, live
        self.cache = _SpeechCache()

    def __call__(self, text, rate_wpm=None, slow=False):
        return self.say(tr_speech.normalize(text) or text, rate_wpm, slow)

    def stream(self, text, rate_wpm=None, slow=False):
        """Cümle cümle WAV: sayfa ilkini çalarken gerisi hazırlanır."""
        for piece in tts.split_spoken(tr_speech.normalize(text) or text) or [text]:
            yield self.say(piece, rate_wpm, slow)

    def warm_up(self):
        """Yardımcı süreci aç ve sesi yükle: ilk cevap model yüklemesini (≈1 sn) beklemesin."""
        self._live_wav('Hazır.', None)

    def say(self, spoken, rate_wpm=None, slow=False):
        scale = bridge_tools.piper_length_scale(rate_wpm, slow=slow) if rate_wpm is not None or slow else None
        key = (spoken, scale or 1.0)
        wav = self.cache.get(key)
        if wav is None:
            wav = master_voice(self._live_wav(spoken, scale) or self._command_wav(spoken, scale))
            self.cache.put(key, wav)
        return wav

    def _live_wav(self, spoken, scale):
        if self.live is None or not self.live.usable:
            return None
        try:
            return self.live.wav(spoken, scale or 1.0, timeout=self.timeout)
        except tts.SpeechUnavailable:
            return None

    def _command_wav(self, spoken, scale):
        with tempfile.TemporaryDirectory(prefix='rehber-ses-') as tmp:
            out = Path(tmp) / 'cevap.wav'
            cmd = [self.piper, '--model', self.model, '--output_file', str(out),
                   '--noise_scale', f'{self.NOISE_SCALE}', '--noise_w', f'{self.NOISE_W}',
                   '--sentence_silence', f'{self.SENTENCE_SILENCE}']
            if scale is not None:
                cmd += ['--length_scale', f'{scale:.2f}']
            self.run(cmd, input=spoken.encode('utf-8'),
                     timeout=self.timeout, check=True, capture_output=True)
            return out.read_bytes()

    @classmethod
    def find(cls, model=None, piper=None):
        """Piper ve ses modeli varsa PiperVoice, yoksa None (sayfada "Dinle" görünmez)."""
        model = Path(model or cls.DEFAULT_MODEL)
        piper = piper or shutil.which('piper') or str(cls.DEFAULT_PIPER)
        if model.is_file() and Path(piper).is_file() and os.access(piper, os.X_OK):
            python = Path(piper).with_name('python')   # the environment Piper is installed in
            live = tts.PiperWorker(python, model) if python.is_file() and tts.in_process_enabled() else None
            return cls(piper, model, live=live)
        return None


class NaturalVoice:
    """Doğal Türkçe ses: yerel Chatterbox ses sunucusu (scripts/hardware/chatterbox_voice.py --serve 8096).

    Sunucu yoksa, hata verirse ya da `timeout` içinde cevap gelmezse aynı cümle Piper'la söylenir: ses hiçbir
    zaman susmaz. Sunucu bir kez düşerse `retry_s` boyunca denenmez (her cevapta bekletmesin)."""

    def __init__(self, url, fallback, timeout=12.0, retry_s=30.0, opener=None):
        self.url, self.fallback, self.timeout, self.retry_s = url.rstrip('/'), fallback, timeout, retry_s
        self.opener = opener or urllib.request.urlopen
        self.down_until = 0.0
        self.last_used = 'none'
        self.model = getattr(fallback, 'model', 'chatterbox')

    def available(self):
        try:
            with self.opener(self.url + '/health', timeout=2.0) as r:
                return json.loads(r.read() or b'{}').get('ok') is True
        except Exception:   # noqa: BLE001
            return False

    def _request(self, path, body, rate_wpm, slow):
        return urllib.request.Request(self.url + path, method='POST', headers={'Content-Type': 'application/json'},
                                      data=json.dumps({**body, 'slow': bool(slow), 'rate_wpm': rate_wpm},
                                                      ensure_ascii=False).encode('utf-8'))

    def __call__(self, text, rate_wpm=None, slow=False):
        if time.monotonic() >= self.down_until:
            try:
                with self.opener(self._request('/tts', {'text': text}, rate_wpm, slow), timeout=self.timeout) as r:
                    wav = r.read()
                if wav[:4] == b'RIFF':
                    self.last_used = 'chatterbox'
                    return wav
            except Exception:   # noqa: BLE001  (no server, timeout, GPU busy: Piper speaks instead)
                pass
            self.down_until = time.monotonic() + self.retry_s
        return self._fallback(text, rate_wpm, slow)

    def _fallback(self, text, rate_wpm, slow):
        if self.fallback is None:
            raise RuntimeError('ses yok')
        self.last_used = 'piper'
        return self.fallback(text, rate_wpm=rate_wpm, slow=slow)

    def stream(self, text, rate_wpm=None, slow=False):
        """Cümle cümle (POST /tts/stream): ilk cümle 3 cümlelik bir cevapta 6-9 sn yerine ≈2 sn'de hazır olur. Akış
        yarıda kalırsa söylenmemiş cümleleri Piper söyler; hiçbir cümle atlanmaz, hiçbiri iki kez söylenmez."""
        pieces = tts.split_spoken(tr_speech.normalize(text) or text) or [text]
        said = 0
        if time.monotonic() >= self.down_until:
            try:
                with self.opener(self._request('/tts/stream', {'texts': pieces}, rate_wpm, slow), timeout=self.timeout) as r:
                    while said < len(pieces):
                        size = struct.unpack('<I', r.read(4))[0]
                        wav = r.read(size)
                        if len(wav) != size or wav[:4] != b'RIFF':
                            raise ValueError('wav')
                        self.last_used = 'chatterbox'
                        said += 1
                        yield wav
            except Exception:   # noqa: BLE001
                self.down_until = time.monotonic() + self.retry_s
        for piece in pieces[said:]:
            yield self._fallback(piece, rate_wpm, slow)


def join_wavs(parts):
    """Cümle WAV'ları -> tek WAV (aynı biçim, 0,15 sn arayla). Biçimler farklıysa (sunucu yarıda kaldı, Piper
    tamamladı: 24 / 22,05 kHz) ilkinin hızına çevrilir; okunamayan WAV varsa baytlar olduğu gibi eklenir."""
    if len(parts) == 1:
        return parts[0]
    try:
        import numpy as np  # noqa: PLC0415
        import voice_master  # noqa: PLC0415
        sounds = [voice_master.read_wav(p) for p in parts]
        rate = sounds[0][1]
        out = []
        for x, sr in sounds:
            if sr != rate:
                t = np.arange(int(len(x) * rate / sr)) * (sr / rate)
                x = np.interp(t, np.arange(len(x)), x)
            out += [x, np.zeros(int(tts.SENTENCE_SILENCE_S * rate))]
        return voice_master.write_wav(np.concatenate(out[:-1]), rate)
    except Exception:   # noqa: BLE001
        return b''.join(parts)


STT_SCRIPT = Path(__file__).resolve().parent / 'stt_turkish.py'
STT_URL_DEFAULT = 'http://127.0.0.1:8097'
MAX_SPEECH_WAV = 4 * 1024 * 1024   # 10 s of 48 kHz float32 mono is 1.9 MB


class SttClient:
    """Yerel Türkçe konuşma tanıma (scripts/hardware/stt_turkish.py --serve): WAV -> yazı. Ses diske yazılmaz.

    `state`: 'starting' (sunucu yükleniyor), 'ready', 'error' (nedeni `error`'da). Köprü --stt auto ile sunucuyu
    kendisi başlatır (`process`), çıkarken kapatır."""

    def __init__(self, url=STT_URL_DEFAULT, timeout=20.0, opener=None):
        self.url, self.timeout = url.rstrip('/'), timeout
        self.opener = opener or urllib.request.urlopen
        self.state, self.error, self.info, self.process = 'starting', None, {}, None
        self.spawn = None            # start_stt: starts the server again if it dies (revive)
        self.log = print

    def health(self):
        try:
            with self.opener(self.url + '/health', timeout=2.0) as r:
                info = json.loads(r.read() or b'{}')
        except Exception:   # noqa: BLE001
            return None
        return info if info.get('ok') is True else None

    def revive(self):
        """Köprünün başlattığı sunucu öldüyse yeniden başlat (bir sonraki istek çalışır). Başlattıysa True."""
        if self.spawn is None or self.process is None or self.process.poll() is None or self.state == 'starting':
            return False
        self.log('konuşma tanıma sunucusu kapanmış; yeniden başlatılıyor')
        self.state, self.process = 'starting', self.spawn()
        threading.Thread(target=self.wait_ready, kwargs={'log': self.log}, daemon=True).start()
        return True

    def __call__(self, wav):
        req = urllib.request.Request(self.url + '/stt', data=wav, headers={'Content-Type': 'audio/wav'},
                                     method='POST')
        try:
            with self.opener(req, timeout=self.timeout) as r:
                out = json.loads(r.read() or b'{}')
        except urllib.error.URLError as e:
            if not isinstance(e, urllib.error.HTTPError) and self.revive():
                raise OSError('konuşma tanıma yeniden başlıyor, birkaç saniye sonra tekrar deneyin') from None
            if not isinstance(e, urllib.error.HTTPError):
                raise
            try:
                out = json.loads(e.read() or b'{}')
            except ValueError:
                out = {}
            raise ValueError(out.get('error') or f'konuşma tanıma HTTP {e.code}') from None   # 400: not a WAV
        if self.state != 'ready':
            self.state, self.error = 'ready', None
        return out

    def wait_ready(self, timeout=90.0, log=print):
        """Sunucu /health cevabı verene dek bekle (model yüklemesi GPU'da ≈2 sn, işlemcide ≈2-5 sn)."""
        t_end = time.monotonic() + timeout
        while time.monotonic() < t_end:
            info = self.health()
            if info is not None:
                self.state, self.info, self.error = 'ready', info, None
                log(f"konuşma tanıma hazır: Whisper {info.get('model')} ({info.get('device')}, "
                    f"{info.get('compute_type')})" + (f" — {'; '.join(info['notes'])}" if info.get('notes') else ''))
                return True
            if self.process is not None and self.process.poll() is not None:
                break
            time.sleep(0.5)
        self.state = 'error'
        self.error = self.error or 'konuşma tanıma sunucusu açılmadı'
        log(f'{self.error} (sayfada Konuş düğmesi görünmez)')
        return False


def find_stt_python():
    """faster-whisper kurulu bir Python: REHBER_STT_PYTHON, .tools/stt, .tools/agent-e2e, ya da köprünün kendisi."""
    cands = [os.environ.get('REHBER_STT_PYTHON'), str(ROOT / '.tools' / 'stt' / 'bin' / 'python'),
             str(ROOT / '.tools' / 'agent-e2e' / 'bin' / 'python'), sys.executable]
    for py in cands:
        if not py or not Path(py).is_file():
            continue
        try:
            r = subprocess.run([py, '-c', 'import faster_whisper'], capture_output=True, timeout=30)
        except (OSError, subprocess.SubprocessError):
            continue
        if r.returncode == 0:
            return py
    return None


def start_stt(url, model='small', device='auto', log=print):
    """--stt auto: açık bir sunucu varsa onu kullan, yoksa yerelde başlat. Arka planda hazırlanır; SttClient döner."""
    stt = SttClient(url)
    if stt.health() is not None:
        threading.Thread(target=stt.wait_ready, kwargs={'timeout': 5, 'log': log}, daemon=True).start()
        return stt
    parsed = urllib.parse.urlparse(stt.url)
    if parsed.hostname not in ('127.0.0.1', 'localhost') or not parsed.port:
        stt.state, stt.error = 'error', f'konuşma tanıma sunucusu yok: {url}'
        return stt
    py = find_stt_python()
    if py is None:
        stt.state, stt.error = 'error', ('faster-whisper kurulu Python bulunamadı (REHBER_STT_PYTHON ya da '
                                         '.tools/agent-e2e); konuşma tanıma kapalı')
        log(stt.error)
        return stt
    log_path = Path(tempfile.gettempdir()) / f'rehber-stt-{parsed.port}.log'

    def spawn():
        with open(log_path, 'ab') as logf:
            return subprocess.Popen([py, str(STT_SCRIPT), '--serve', str(parsed.port), '--model', model,
                                     '--device', device], stdout=logf, stderr=subprocess.STDOUT,
                                    stdin=subprocess.DEVNULL)
    stt.spawn, stt.log = spawn, log
    stt.process = spawn()
    log(f'konuşma tanıma başlatılıyor: Whisper {model} ({Path(py).parent.parent.name}, günlük {log_path})')
    threading.Thread(target=stt.wait_ready, kwargs={'log': log}, daemon=True).start()
    return stt


class ServerReader:
    """Aynı kare REHBER sunucusuna: POST /v1/ask (JSON cevap)."""

    def __init__(self, server, token, mode='smart', question='', timeout=30):
        self.url = server.rstrip('/') + '/v1/ask'
        self.token, self.mode, self.question, self.timeout = token, mode, question, timeout

    def __call__(self, jpeg, question=None):
        headers = {'Content-Type': 'image/jpeg', 'Authorization': f'Bearer {self.token}',
                   'X-Request-Id': secrets.token_hex(16), 'X-Read-Mode': self.mode}
        if question or self.question:
            headers['X-Question'] = urllib.parse.quote(question or self.question)
        req = urllib.request.Request(self.url, data=jpeg, headers=headers, method='POST')
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                body = json.loads(r.read().decode('utf-8'))
        except (OSError, ValueError) as e:
            return {'ok': False, 'answer': 'Sunucuya ulaşılamadı.', 'diagnosis': type(e).__name__}
        return {'ok': bool(body.get('ok')), 'answer': body.get('answer', ''), 'diagnosis': body.get('diagnosis', ''),
                'full_text': body.get('full_text', ''), 'timing_ms': body.get('timing_ms', {})}

# ---------------------------------------------------------------- auto read ("netken oku")
# The OV3660 on the ESP32-CAM is fixed-focus (no lens motor, no AF in esp32-camera), so instead of moving the lens
# the user moves the page: the read fires when the preview has been still for a moment and is about as sharp as the
# sharpest frame of the last few seconds, as a contrast-detect AF would stop at the peak. After a read it waits
# for the scene to change (a new page) before it fires again.

def frame_metrics(jpeg):
    """Önizleme karesinden (netlik, küçük kare, parlaklık). Netlik: 640x480 gri karede Laplace süzgecinin varyansı;
    odak kaçınca ve kare titreyince düşer (8 Ara 2026: netteki kâğıt 50-130, odak dışı kitap sayfası 9-23, düz duvar
    6; karanlıkta gürültü de yükseltir, bu yüzden parlaklık ayrıca bakılır). Küçük kare: hareket ölçümü için 80x60
    gri. Parlaklık: ortalama gri, 0-255. Bozuk JPEG'de OSError/ValueError."""
    from PIL import Image, ImageFilter, ImageStat
    g = Image.open(io.BytesIO(jpeg)).convert('L')
    if g.size != (640, 480):
        g = g.resize((640, 480))
    lap = g.filter(ImageFilter.Kernel((3, 3), (0, 1, 0, 1, -4, 1, 0, 1, 0), scale=1, offset=128))
    small = g.resize((80, 60))
    return ImageStat.Stat(lap).var[0], small, ImageStat.Stat(small).mean[0]


def mean_abs_diff(a, b):
    """İki küçük kare arasındaki ortalama mutlak fark, 0-255 (sabit sahnede 0,3; 4 piksel kayma 3; 32 piksel 12,6)."""
    from PIL import ImageChops, ImageStat
    return ImageStat.Stat(ImageChops.difference(a, b)).mean[0]


class AutoTrigger:
    """Kare kare beslenir; update() True dönerse okuma istenmeli, okuma bitince read_done() çağrılmalı.

    Durumlar: armed (tetiklemeye hazır) -> okuma -> settling (pozlama otursun) -> cooldown (aynı sayfa; sahne
    okuma anındaki kareden `moved` kadar ayrışınca yeniden armed).
    diff: iki küçük karenin farkı (testlerde sayılarla çalışmak için değiştirilebilir).
    """

    def __init__(self, diff=mean_abs_diff, still=2.5, moved=10.0, still_frames=3, rel=0.8, min_sharp=10.0,
                 window=4.0, settle=1.0, min_luma=35.0):
        self.diff = diff
        self.still, self.moved, self.still_frames = still, moved, still_frames
        self.rel, self.min_sharp, self.window, self.settle = rel, min_sharp, window, settle
        self.min_luma = min_luma   # services/ocr: mean luma < 35 is "dark" (8 Dec: a face-down board fired a read)
        self.state, self.prev, self.ref = 'armed', None, None
        self.still_n, self.until = 0, 0.0
        self.recent = collections.deque()   # (time, sharpness)
        self.status = {'state': 'armed', 'sharp': 0.0, 'peak': 0.0, 'motion': None, 'luma': None,
                       'light_level': 'unknown', 'hint': ''}

    def update(self, small, sharp, now, luma=None):
        motion = None if self.prev is None else self.diff(small, self.prev)
        self.prev = small
        self.recent.append((now, sharp))
        while self.recent and self.recent[0][0] < now - self.window:
            self.recent.popleft()
        peak = max(s for _, s in self.recent)
        fire, hint = False, ''
        if self.state == 'settling':
            if now >= self.until:
                self.state, self.ref = 'cooldown', small
            hint = 'Okundu.'
        elif self.state == 'cooldown':
            if self.diff(small, self.ref) > self.moved:
                self.state, self.still_n = 'armed', 0
            else:
                hint = 'Okundu. Yeni sayfa için kâğıdı değiştirin.'
        if self.state == 'armed':
            self.still_n = self.still_n + 1 if motion is not None and motion < self.still else 0
            if self.still_n < self.still_frames:
                hint = 'Sabit tutun.'
            elif luma is not None and luma < self.min_luma:
                hint = 'Ortam karanlık ya da kameranın önü kapalı.'
            elif sharp < self.min_sharp:
                hint = 'Görüntü düz ya da çok bulanık.'
            elif sharp < self.rel * peak:
                hint = 'Daha net bir uzaklık vardı: biraz yaklaştırın ya da uzaklaştırın.'
            else:
                fire, hint = True, 'Okunuyor...'
        self.status = {'state': self.state, 'sharp': round(sharp, 1), 'peak': round(peak, 1),
                       'motion': None if motion is None else round(motion, 2),
                       'luma': None if luma is None else round(float(luma), 1),
                       'light_level': bridge_tools.classify_luma(luma), 'hint': hint}
        return fire

    def read_done(self, now):
        self.state, self.until, self.still_n = 'settling', now + self.settle, 0


# ---------------------------------------------------------------- bridge

class Bridge:
    """Seri hattı okur, okuma karelerini okuyucuya verir, cevabı kablodan geri yollar.

    port: read(n) / write(b) / in_waiting olan herhangi bir nesne (testlerde sahte cihaz).
    """

    def __init__(self, port, reader, save_dir=None, log=print, read_timeout=8.0, retries=1, trigger=None,
                 on_result=None, faces=None, answer_timeout=60.0, steady_wait=0.5):
        self.port, self.reader, self.log = port, reader, log
        self.faces = faces                  # face_registry.FaceReader, or None: face recognition off
        self.save_dir = Path(save_dir) if save_dir else None
        # read_timeout: READ -> frame over the cable (UXGA ~60 KB at 1.5 Mbaud is well under a second).
        # answer_timeout: frame -> reader's answer. Separate, because a local model takes seconds and its answer
        # must not be thrown away (and the frame asked for again) just because it is slower than the cable.
        self.read_timeout, self.answer_timeout, self.retries = read_timeout, answer_timeout, retries
        self.trigger = trigger or AutoTrigger()
        self.trigger_lock = threading.Lock()
        self.on_result = on_result          # called with every auto read's result (terminal output)
        self.auto = False
        self.read_lock = threading.Lock()   # one read at a time; auto skips while a manual read runs
        self.reading = False
        # steady shutter (10 Dec 2026): a manual read waits at most this long for a still, sharp preview before READ
        # (0 = off); meanwhile the page says "Sabit tutun…"
        self.steady_wait = steady_wait
        self.steadying = False
        self.last_result = None
        self.parser = LinkParser()
        self.write_lock = threading.Lock()
        self.cond = threading.Condition()
        self.live_jpeg, self.live_n = None, 0
        self.last_read_jpeg = None   # the last text/ask read frame, for the page (never a "Kim var?" frame)
        self.current_read = None     # id of the read in progress: the page shows "taking the photo" or "thinking"
        self.frame_wait = 2.5        # GET /frame waits this long for a newer preview, then answers 204
        self.speech = None           # PiperVoice (or a test fake): the page's "Dinle" plays the answer in the wrist voice
        self.spoken = collections.OrderedDict()   # read id -> {'done': Event, 'wav': bytes, 'error': str, 'text': str, ...}
        self.cue_cache = {}          # (cue_name, rate_wpm) -> wav bytes
        self.cue_dir = None          # folder of pre-rendered cue WAVs (natural voice), used before the live voice
        self.stt = None              # SttClient: the page's spoken requests (Konuş / hands-free "Rehber ...")
        # A pulled cable (11 Dec 2026: the pump thread died and the page stayed without a picture until a restart, and
        # the board came back as /dev/ttyUSB1). reconnect: callable() -> a new open port, OSError while the board is
        # not back; None = the pump stops on a lost cable (tests, --once).
        self.reconnect = None
        self.reconnect_every = 1.0
        self.link = {'up': True, 'port': getattr(port, 'port', None), 'lost_at': None, 'error': None, 'reconnects': 0}
        self.resync_pending = False  # after a reconnect: on the first preview frame, flush + CAP + NIGHT/BEACON again
        self.recent = collections.deque(maxlen=15)   # the page reloads its list of answers from here (no photos)
        self.profile = bridge_tools.normalize_profile(getattr(reader, 'profile', 'yetiskin'))
        # who chose the profile: 'default' (nobody; the page may restore its own), 'cli' (--profile), 'page', 'voice'
        self.profile_source = 'default'
        # GPIO4 LED of an upgraded RehberUsbRead, only after its "#CAP flash=1 ...": a CAPTURE flash, never a torch.
        # 'on' = "READ <id> F<duty>" on every read, 'auto' = only when the live picture is dark, 'off' = never.
        self.flash_mode = 'auto'
        self.beacon = False          # walking visibility blink ("#BEACON 0|1" from the board keeps it in step)
        self.night = False           # low-light sensor profile ("#NIGHT 0|1")
        self.board_flash_duty = 0    # the LED's duty as the board last reported it ("#FLASH <duty>")
        self.flash_thermal = False   # the board's thermal guard cut the LED ("#FLASH 0 thermal")
        self.board_caps = {}         # populated from "#CAP flash=1 ..." emitted by RehberUsbRead
        self.cancel_ev = threading.Event()
        self.cancelled_ids = collections.deque(maxlen=32)   # read ids stopped by Durdur: their answer is dropped
        self.live_at = 0.0           # time.monotonic() of the last preview frame
        self.next_id = 1
        self.reads = {}   # id -> {'jpeg', 'got', 'result', 'acked', 'error', 't0', 'kind'}
        self.stop = threading.Event()
        # ChatGPT Skydive's features, local (16 Dec 2026): answer speed + standing instructions + "unut"
        # (bridge_settings), live look and the panel guide (live_look / panel_guide), and --desk (desk_control).
        self.settings = bridge_settings.Settings()   # in memory; main() gives it the file (DEFAULT_STORE)
        self.link_settings()
        self.pending = None          # a question waiting for the user's "evet": {'kind', 'data', 'answer', 'until'}
        self.confirm_s = desk_control.CONFIRM_S
        self.model_channel = None    # ModelChannel of an OllamaReader (or a test fake); None: made on first use
        self.live = None             # live_look.LiveLoop while live look or the panel guide runs
        self.live_thread = None
        self.live_info = {'mode': None, 'goal': None, 'started': None}
        self.live_events = collections.deque(maxlen=30)   # what live look said (the page long-polls GET /live)
        self.desk = None             # desk_control.DeskControl (--desk), or None: the computer is not touched
        self.screen_channel = None   # ModelChannel for "Ekranda ne var?" (longer timeout; Durdur cuts it)
        # §4.13: the conversation (RAM, 30 min, key None: one user) and the long-term memory (RAM here; main() opens
        # --memory-file); §4.14: the connector tool router (--connectors), or None.
        self.conversation = memory.ConversationLog()
        self.memories = memory.MemoryStore()
        self.router = None
        if hasattr(self.reader, 'context'):
            self.reader.context = self.reader_context
        if self.save_dir:
            self.save_dir.mkdir(parents=True, exist_ok=True)

    def _write(self, data):
        with self.write_lock:
            self.port.write(data)

    def flush_board(self):
        """Kartın satır arabelleğini boş satırla bitir, yetenekleri yeniden sor (açılıştaki bozuk baytlar READ'e
        yapışmasın). Kart boş satırı yok sayar; arabellekte artık varsa bir kez "#? unknown command" der."""
        return self._send(b'\nCAP\n')

    def _send(self, line):
        """A control command (FLASH, NIGHT, BEACON). A pulled cable must not break the page's request."""
        try:
            self._write(line)
            return True
        except OSError as e:
            self.log('kart komutu gönderilemedi:', line.strip().decode('ascii', 'replace'), e)
            return False

    def _fresh_live(self, max_age=LIVE_FRESH_S):
        """The last preview frame if it is newer than max_age seconds, else None."""
        with self.cond:
            if self.live_jpeg is not None and time.monotonic() - self.live_at <= max_age:
                return self.live_jpeg
        return None

    def _fresh_luma(self):
        if self._fresh_live(LUMA_FRESH_S) is None:
            return None
        with self.trigger_lock:
            return self.trigger.status.get('luma')

    def pump(self):
        """Seri hattı olaylara çevir; stop kurulana dek döner (ayrı iş parçacığında). Kablo çıkarsa ölmez:
        kart yeniden takılınca bağlanır (reconnect)."""
        while not self.stop.is_set():
            try:
                waiting = self.port.in_waiting
                data = self.port.read(waiting or 1)
            except (OSError, ValueError) as e:   # pyserial's SerialException is an OSError; ValueError: closed port
                if not self._link_lost(e):
                    return
                continue
            if data:
                for ev in self.parser.feed(data):
                    self._on_event(ev)

    def _link_lost(self, err):
        """Kablo çıktı: süren okuma hemen biter (8 sn zaman aşımı beklenmez), sonra kart geri gelene dek her
        reconnect_every saniyede bir yeniden açılır. Döner: pump sürsün mü."""
        self.log(f'kablo bağlantısı koptu ({err})' + ('; kart yeniden takılınca kendiliğinden bağlanacak'
                                                       if self.reconnect else ''))
        with self.cond:
            self.link.update(up=False, lost_at=round(time.time(), 1), error=str(err))
            cur = self.reads.get(self.current_read)
            if cur is not None and cur['result'] is None and cur['error'] is None:
                cur['error'] = 'kablo: bağlantı koptu'
            self.cond.notify_all()
        try:
            self.port.close()
        except Exception:   # noqa: BLE001  (already gone)
            pass
        if self.reconnect is None:
            return False
        while not self.stop.wait(self.reconnect_every):
            try:
                port = self.reconnect()
            except (OSError, ValueError):   # not plugged back yet, or udev has not given the node its rights yet
                continue
            with self.write_lock:
                self.port = port
            self.parser = LinkParser()
            with self.cond:
                self.link.update(up=True, port=getattr(port, 'port', None), error=None,
                                 reconnects=self.link['reconnects'] + 1)
                self.resync_pending = True
            self.log(f"kart yeniden bağlandı: {self.link['port'] or 'seri port'}")
            return True
        return False

    def _resync_board(self):
        """Yeniden bağlanan kart sıfırdan açıldı: açılış artığını bitir, yetenekleri sor, gece kipi ve yürüyüş ışığı
        açıktıysa yeniden aç (kart kendi durumunu unuttu)."""
        self.flush_board()
        with self.cond:
            night, beacon = self.night, self.beacon
        if night:
            self._send(b'NIGHT 1\n')
        if beacon:
            self._send(b'BEACON 1\n')

    def _on_event(self, ev):
        kind = ev[0]
        if kind == 'live':
            with self.cond:
                self.live_jpeg, self.live_n, self.live_at = ev[1], self.live_n + 1, time.monotonic()
                resync, self.resync_pending = self.resync_pending, False
                self.cond.notify_all()
            if resync:   # the board is up again and talking: now its line buffer can be ended
                self._resync_board()
        elif kind == 'line':
            line = ev[1]
            parts = line.split()
            head, arg = (parts + ['', ''])[:2]   # the board's lines: "<#WORD> <value> [extra words]"
            if head == '#CAP' and arg:
                caps = {}
                for tok in parts[1:]:
                    if '=' in tok:
                        k, v = tok.split('=', 1)
                        caps[k] = v == '1' if v in ('0', '1') else v
                with self.cond:
                    self.board_caps.update(caps)
            elif head == '#BTN' and arg:
                if self.board_caps.get('btn'):   # only a board that announced its GPIO13 button
                    self._on_board_button(arg)
            elif head == '#FLASH' and arg.isdigit():   # FLASH's reply, or "#FLASH 0 thermal" (guard cut the LED)
                with self.cond:
                    self.board_flash_duty, self.flash_thermal = int(arg), 'thermal' in parts[2:]
            elif head in ('#NIGHT', '#BEACON') and arg in ('0', '1'):
                with self.cond:
                    setattr(self, 'night' if head == '#NIGHT' else 'beacon', arg == '1')
            if len(parts) >= 3 and parts[0] == '#TXT' and parts[1].isdigit():
                with self.cond:
                    st = self.reads.get(int(parts[1]))
                    if st is not None:
                        st['acked'] = parts[2] == 'ok'
                        self.cond.notify_all()
            if len(parts) >= 3 and parts[0] == '#READ' and parts[2] == 'fail' and parts[1].isdigit():
                self._finish(int(parts[1]), error='cihaz kareyi alamadı: ' + ' '.join(parts[3:]))
            self.log('cihaz:', line)
        elif kind == 'bad':
            self._finish(ev[1], error=f'bozuk kare ({ev[2]})')
        elif kind == 'read':
            with self.cond:
                st = self.reads.get(ev[1])
                if st is not None:
                    st['got'] = True   # the frame is here: from now on only the reader is waited for
                    self.cond.notify_all()
            if st is None:   # nobody waits for this read any more (timed out): do not queue work on the reader
                self.log(f'kare {ev[1]} geç geldi, okunmadı')
                return
            threading.Thread(target=self._answer, args=(ev[1], ev[2]), daemon=True).start()

    def _on_board_button(self, action):
        """Karttaki isteğe bağlı GPIO13 fiziksel düğmesi: READ, LIGHT, STOP."""
        act = (action or '').strip().upper()
        if act == 'STOP':
            self.cancel_read()
        elif act == 'READ':
            threading.Thread(target=self._run_bg_read, args=('button',), daemon=True).start()
        elif act == 'LIGHT':
            threading.Thread(target=self._run_bg_tool, args=('light',), daemon=True).start()

    def _run_bg_read(self, source):
        r = self.request_read(source=source, blocking=False)
        if r is not None and self.on_result:
            self.on_result(r)

    def _run_bg_tool(self, tool):
        r = self.run_tool(tool)
        if r is not None and self.on_result:
            self.on_result(r)

    def cancel_read(self):
        """Süren okumayı / beklemeyi anında iptal et (Durdur / Escape / GPIO13 uzun basış).

        Kesin: iptal edilen okumanın cevabı sonradan gelse de karta (RTXT) yazılmaz, geçmişe girmez, seslendirilmez;
        okuyucu süren model isteğini keser (OllamaReader.abort). Kartın LED'i yanıyorsa (#FLASH > 0) söndürülür;
        yürüyüş görünürlük ışığına (BEACON) dokunulmaz. Canlı bakış / panel rehberi de durur, bekleyen onay
        sorusu ("... basılsın mı?") düşer: Skydive'daki gibi tek tuş her şeyi durdurur."""
        self.cancel_ev.set()
        live_stopped = self.stop_live(quiet=True)
        if self.screen_channel is not None:
            self.screen_channel.abort()
        with self.cond:
            self.pending = None
        desk_task_stopped = bool(self.desk is not None and hasattr(self.desk, 'cancel_task')
                                 and self.desk.cancel_task())   # a task on the computer ends too
        with self.cond:
            cur_id = self.current_read
            cur = self.reads.get(cur_id)
            if cur is not None:
                cur['cancelled'] = True
                cur['error'] = 'cancelled'
                self.cancelled_ids.append(cur_id)
            lit = self.board_flash_duty > 0 and bool(self.board_caps.get('flash'))
            self.cond.notify_all()
        abort = getattr(self.reader, 'abort', None)
        if cur is not None and callable(abort):
            try:
                abort()
            except Exception as e:   # noqa: BLE001  (stopping must never fail)
                self.log('okuyucu durdurulamadı:', e)
        if lit:
            self._send(b'FLASH 0\n')
        return {'ok': True, 'cancelled': True, 'live_stopped': live_stopped, 'desk_task_stopped': desk_task_stopped}

    def set_profile(self, profile, source='page'):
        prof = bridge_tools.normalize_profile(profile)
        with self.cond:
            self.profile, self.profile_source = prof, source
            if hasattr(self.reader, 'profile'):
                self.reader.profile = prof
        return self.status()

    def set_flash(self, mode=None, beacon=None, night=None):
        """Kartın GPIO4 çekim flaşı kipi, görünürlük ışığı (beacon) ve gece kipi; yalnız kart #CAP'te bildirdiyse.

        mode: 'on' her okumada, 'auto' yalnız canlı görüntü loşken, 'off' hiç ("READ <id> F<duty>"). Sürekli fener
        yakılmaz; 'off' seçilince yanan bir LED varsa söndürülür."""
        with self.cond:
            caps = dict(self.board_caps)
        if mode in ('auto', 'on', 'off') and caps.get('flash'):
            with self.cond:
                self.flash_mode = mode
                lit = self.board_flash_duty > 0
            if mode == 'off' and lit:
                self._send(b'FLASH 0\n')
        if beacon is not None and caps.get('beacon'):
            self.beacon = bool(beacon)
            self._send(b'BEACON %d\n' % (1 if self.beacon else 0))
        if night is not None and caps.get('night'):
            self.night = bool(night)
            self._send(b'NIGHT %d\n' % (1 if self.night else 0))
        return self.status()

    def _record_local(self, out):
        """Kamera çekmeden üretilen anlık cevabı geçmişe ekle ve yerel sesi hazırla."""
        with self.cond:
            read_id = self.next_id
            self.next_id += 1
            out = {**out, 'id': read_id, 'at': round(time.time(), 1), 'acked': None, 'attempts': 0}
            self.last_result = out
            self.recent.append({k: v for k, v in out.items() if not isinstance(v, (bytes, bytearray))})
        self._prepare_speech(out)
        self._log_turn(out)
        return out

    # ------------------------------------------------------------ conversation context and memory (§4.13)
    def reader_context(self, question):
        """The conversation block Gemma's visual question gets: the last turns and the closest memory items."""
        return memory.context_block(self.conversation.recent(None), self.memories.search(None, question or ''),
                                    guard=False)

    def _log_turn(self, out):
        """Every answer goes into the 30 min conversation: the question (or '' for a read), what was said, and for a
        read the start of the text read. Not a "Kim var?" answer (names), not a cancelled read, not "Unuttum"."""
        answer = out.get('answer')
        if (not answer or out.get('cancelled') or 'who' in (out.get('kind'), out.get('source'))
                or out.get('confirmed_kind') == 'forget' or (out.get('error') and not out.get('ok'))):
            return
        question = out.get('question') or ''
        read_text = out.get('full_text') if not question and isinstance(out.get('full_text'), str) else None
        self.conversation.add(None, question, answer, out.get('intent') or out.get('kind') or 'read',
                              observation=out.get('observation') or read_text)

    def _memory_command(self, cmd, question, source):
        kind = cmd['kind']
        if kind == 'remember':
            saved, err = self.memories.add(None, cmd['text'])
            if err:
                return self._local(memory.error_speech(err, polite=True), 'memory', question, source, ok=False,
                                   intent='memory_' + err)
            return self._local(memory.saved_speech(saved), 'memory', question, source, intent='memory_saved')
        if kind == 'list':
            return self._local(memory.list_speech(self.memories.list(None)), 'memory', question, source,
                               intent='memory_list')
        if kind == 'forget_item':
            if not cmd['query']:   # "bunu unut": only right after "Hatırlayacağım: …"
                last = self.conversation.recent(None, 1)
                if not (last and last[-1]['kind'] == 'memory_saved'):
                    return self._local(memory.which_speech(polite=True), 'memory', question, source,
                                       intent='memory_which')
                newest = self.memories.remove_newest(None)
                removed = [newest] if newest else []
            else:
                removed = self.memories.remove(None, cmd['query'])
            return self._local(memory.forgot_speech(removed), 'memory', question, source, intent='memory_forgot')
        n = self.memories.count(None)   # forget_all: asked first
        if not n:
            return self._local(memory.list_speech([]), 'memory', question, source, intent='memory_list')
        return self._ask_confirm('memory_clear', {}, memory.clear_question(n, polite=True), question, source)

    TOOL_FAILED = 'Bu işi şu an yapamadım.'

    def _tool(self, question, source):
        """The connector tools (§4.14): the router's answer, a confirmation question, or None (not a tool request)."""
        try:
            got = self.router.handle(question, key=None, context=self.conversation.recent(None))
        except Exception as e:   # noqa: BLE001  (a connector bug never costs the bridge's own answers)
            self.log(f'bağlayıcı hatası: {type(e).__name__}')
            return None
        if not isinstance(got, dict) or not (got.get('answer') or got.get('confirm')):
            return None
        answer = ' '.join(str(got.get('answer') or '').split())[:600] or self.TOOL_FAILED
        tool = got.get('tool') if isinstance(got.get('tool'), str) and got.get('tool') else 'tool'
        # intent = the tool ('mail_list' ...): the turn's kind in the conversation, by which the router keeps mail and
        # calendar content out of its own Gemma prompt
        if got.get('confirm'):
            return self._ask_confirm('tool', got['confirm'], answer, question, source, tool=tool, intent=tool)
        return self._local(answer, 'tool', question, source, tool=tool, intent=tool)

    def try_instant(self, question):
        """Kamera / VLM gerektirmeyen soruyu <20 ms içinde yerelde cevapla; uygun değilse None."""
        luma = self._fresh_luma()   # an old light level (camera stopped) is not answered as "now"
        with self.cond:
            last_ans = ''
            for item in reversed(self.recent):
                if item.get('answer') and not item.get('error') and not item.get('cancelled'):
                    last_ans = item['answer']
                    break
            prof = self.profile
        hit = bridge_tools.try_instant_answer(question, luma=luma, last_answer=last_ans, profile=prof)
        if hit is None:
            return None
        action, answer = hit.get('action'), hit['answer']
        if action:
            if action[0] == 'flash':
                if self.board_caps.get('flash'):
                    self.set_flash(mode=action[1])
                else:   # old firmware (no "#CAP flash=1"): nothing to switch
                    answer = bridge_tools.FLASH_MISSING
            elif action[0] == 'profile':
                self.set_profile(action[1], source='voice')
        return self._record_local({
            'ok': True, 'answer': answer, 'question': question, 'source': 'ask', 'kind': 'ask',
            'intent': hit['intent'], 'ask_path': 'instant', 'instant': True, 'slow': bool(hit.get('slow')),
            'ocr_ms': 0.5, 'cable_ms': 0.0, 'error': None,
        })

    # ------------------------------------------------------------ Skydive's features, local (16 Dec 2026)
    def link_settings(self):
        """The reader (Gemma) follows the answer speed and the standing instructions of self.settings."""
        if hasattr(self.reader, 'settings'):
            self.reader.settings = self.settings

    def _channel(self):
        if self.model_channel is None and callable(getattr(self.reader, 'channel', None)):
            self.model_channel = self.reader.channel()
        return self.model_channel

    def _local(self, answer, kind, question=None, source='ask', ok=True, **extra):
        """A spoken answer that needed no photo (setting, live look, computer, confirmation)."""
        return self._record_local({
            'ok': ok, 'answer': answer, 'question': question, 'source': source, 'kind': kind, 'intent': kind,
            'ask_path': 'command', 'instant': True, 'ocr_ms': 0.0, 'cable_ms': 0.0, 'error': None,
            'shot': bridge_tools.shot_plan('none'), **extra})

    def _ask_confirm(self, kind, data, answer, question, source, **extra):
        """Sonuçlu bir işi önce sor: kullanıcının "evet"i CONFIRM_S içinde gelirse yapılır (confirm()). Bilgisayarda
        görevin her adımı da buradan sorulur: bekleyen soru hep tektir."""
        with self.cond:
            self.pending = {'kind': kind, 'data': data, 'answer': answer, 'until': time.monotonic() + self.confirm_s}
        return self._local(answer, 'confirm', question, source, confirm={'kind': kind, 'question': answer,
                                                                         'seconds': self.confirm_s}, **extra)

    # Pending kinds that only an explicit "evet" confirms (memory.explicit_answer), as on the wristband server
    STRICT_CONFIRMS = ('tool', 'memory_clear', 'desk')

    def confirm(self, answer, question=None, source='ask'):
        """Bekleyen soruya cevap: 'yes' yapar, 'no' bırakır. Bekleyen soru yoksa ya da süresi geçtiyse None.
        Sözlü cevap buraya command() üzerinden gelir (STRICT_CONFIRMS için yalnız açık "evet"); sayfanın Evet düğmesi
        (/confirm) doğrudan açık bir "evet"tir."""
        with self.cond:
            p, self.pending = self.pending, None
        if p is None or time.monotonic() > p['until']:
            return None
        kind, data = p['kind'], p['data']
        if answer != 'yes':
            said = 'Tamam, yapmadım.'
            if kind == 'desk' and self.desk is not None and hasattr(self.desk, 'decline'):
                # a task's step: that step is not done and the task waits for the user ("iptal" ends it)
                got = self.desk.decline(data, question or '')
                said = (got.get('answer') if isinstance(got, dict) else got) or said
            elif kind == 'tool' and self.router is not None:
                try:
                    got = self.router.decline(data, said=question or '', key=None)
                except Exception:   # noqa: BLE001
                    got = None
                if isinstance(got, dict) and got.get('confirm'):   # "hayır, Ayşe'ye gönder": a new question
                    return self._ask_confirm('tool', got['confirm'], got.get('answer') or said, question, source,
                                             confirmed=False, **self._tool_intent(got['confirm']))
                said = (got.get('answer') if isinstance(got, dict) else None) or said
            elif kind == 'memory_clear':
                said = 'Tamam, hafıza duruyor.'
            return self._local(said, 'confirm', question, source, confirmed=False,
                               **(self._tool_intent(data) if kind == 'tool' else {}))
        nxt = None
        if kind == 'instruction':
            text, err = self.settings.add_instruction(data['text'])
            said = (f'Kaydedildi. Bundan sonra: {text}' if not err else bridge_settings.INSTRUCTION_ERRORS[err])
        elif kind == 'clear_instructions':
            n = self.settings.clear_instructions()
            said = f'{n} talimat silindi.' if n else 'Kayıtlı talimat yoktu.'
        elif kind == 'forget':
            said = self.forget()['answer']
        elif kind == 'memory_clear':
            said = memory.cleared_speech(self.memories.clear(None))
        elif kind == 'tool' and self.router is not None:
            try:
                got = self.router.execute(data, key=None)
            except Exception as e:   # noqa: BLE001
                self.log(f'bağlayıcı hatası: {type(e).__name__}')
                got = {'answer': self.TOOL_FAILED}
            said, nxt = (got.get('answer') or '', got.get('confirm')) if isinstance(got, dict) else (str(got), None)
        elif kind == 'desk' and self.desk is not None:
            got = self.desk.execute(data)
            # {'answer', 'confirm'}: a multi-step task's next step comes back as a new question (str: older API)
            said, nxt = (got.get('answer') or '', got.get('confirm')) if isinstance(got, dict) else (got, None)
        else:
            said = 'Bunu yapamadım.'
        self.log(f'onaylandı: {kind}')
        tool = self._tool_intent(nxt or data) if kind == 'tool' else {}   # the conversation keeps a placeholder
        if nxt:   # the next step of the task: asked again, done only after another "evet"
            return self._ask_confirm(kind, nxt, said, question, source, confirmed=True, confirmed_kind=kind, **tool)
        return self._local(said, 'confirm', question, source, confirmed=True, confirmed_kind=kind, **tool)

    @staticmethod
    def _tool_intent(confirm):
        """{'intent': 'mail_send' ...} for a connector confirmation: the turn's kind, so the conversation keeps only a
        placeholder for what the action said (memory.CONNECTOR_PLACEHOLDERS)."""
        tool = confirm.get('tool') if isinstance(confirm, dict) else None
        return {'intent': tool} if isinstance(tool, str) and tool else {}

    def forget(self):
        """"Unut": köprünün hatırladığı her şey (son cevaplar, okunan kare, ses önbelleği, canlı bakışın söyledikleri,
        konuşma bağlamı, bağlayıcıların "ikincisi" için tuttuğu liste) silinir; ayarlar, talimatlar ve hafıza kalır
        (onu "hafızanı tamamen sil" siler). Skydive'daki "belleği sıfırla"."""
        with self.cond:
            n = len(self.recent) + len(self.live_events)
            self.recent.clear()
            self.live_events.clear()
            self.spoken.clear()
            self.last_result = None
            self.last_read_jpeg = None
            live = self.live
        n += self.conversation.clear(None)
        if self.router is not None:
            try:
                self.router.forget(key=None)
            except Exception:   # noqa: BLE001  (forgetting never fails because of a connector)
                pass
        if live is not None and hasattr(live.mode, 'said'):
            live.mode.said = []
        self.log('unut: geçmiş silindi')
        said = 'Unuttum. Son cevaplar ve okunan kare silindi; ayarlar ve talimatlar duruyor.'
        if self.memories.count(None):
            said += " Hatırlamamı istedikleriniz de duruyor; onları 'hafızanı tamamen sil' siler."
        if self.save_dir:   # --save: frames written for development stay where the developer put them
            said += ' Kayıt klasörüne yazılan kareler silinmedi.'
        return {'ok': True, 'forgot': n, 'answer': said}

    _LIVE_ON_RE = re.compile(r'^(?:canli (?:bak|bakis|anlat|izle|goruntu|takip)\w*(?: ac| baslat)?|surekli (?:anlat|bak)|'
                             r'etrafi(?:mi)? (?:anlat|izle)|yururken anlat|beni izle|gozum ol|canli bakisi ac)$')
    _LIVE_OFF_RE = re.compile(r'^(?:canli (?:bakis\w* )?(?:kapat|durdur|bitir)|canli bakisi (?:kapat|durdur|bitir)|'
                              r'anlatmayi (?:birak|kes)|panel rehberi(?:ni)? (?:kapat|bitir|durdur)|'
                              r'rehberligi birak|yeter bu kadar)$')

    _PANEL_ASK_RE = re.compile(r'^(?:panel rehber(?:i|ini|ligi)?|paneli? rehberi(?:ni)? (?:ac|baslat)|'
                               r'panelde yardim(?: et)?|panel yardimi)$')

    def _settings_command(self, cmd, question, source):
        kind = cmd['kind']
        if kind == 'speed':
            self.settings.set_speed(cmd['value'])
            said = ('Hızlı kipe geçildi: cevaplar daha çabuk gelir, küçük yazıyı kaçırabilirim.' if cmd['value'] == 'fast'
                    else 'Dikkatli kipe geçildi: tam kareye bakarım, cevap biraz daha uzun sürer.')
            return self._local(said, 'settings', question, source)
        if kind == 'speed_ask':
            return self._local(f'Cevap hızı: {self.settings.speed_cfg()["label"]}.', 'settings', question, source)
        if kind == 'list_instructions':
            return self._local(self.settings.instructions_speech(), 'settings', question, source)
        if kind == 'add_instruction':
            text, err = bridge_settings.clean_instruction(cmd['text'])
            if err:
                return self._local(bridge_settings.INSTRUCTION_ERRORS[err], 'settings', question, source, ok=False)
            return self._ask_confirm('instruction', {'text': text},
                                     f'Bu talimatı kaydedeyim mi: {text} Evet ya da hayır deyin.', question, source)
        if kind == 'clear_instructions':
            n = len(self.settings.to_dict()['instructions'])
            if not n:
                return self._local('Kayıtlı talimat yok.', 'settings', question, source)
            return self._ask_confirm('clear_instructions', {},
                                     f'Kayıtlı {n} talimatın hepsi silinsin mi? Evet ya da hayır deyin.', question,
                                     source)
        if kind == 'forget':
            return self._ask_confirm('forget', {}, 'Son cevaplar ve okunan kare silinsin mi? Ayarlar ve talimatlar '
                                                   'kalır. Evet ya da hayır deyin.', question, source)
        return None

    def command(self, question, source='ask'):
        """Söz ya da yazılı soru bir komutsa (onay cevabı, ayar, canlı bakış, panel rehberi, bilgisayar) onu yapar ve
        cevabı döndürür; değilse None (soru her zamanki yoldan gider). Okunan yazı buraya hiç gelmez: yalnız
        kullanıcının sözü ya da sayfaya yazdığı soru komut olabilir."""
        with self.cond:
            p = self.pending
        if p is not None:
            if p['kind'] in self.STRICT_CONFIRMS:
                # a connector action, deleting the memory, a computer step: only an explicit "evet" (or the page's Evet
                # button, /confirm); "tamam", "olur", "devam" are asked again and nothing is done
                yn = memory.explicit_answer(question, 'desk' if p['kind'] == 'desk' else 'tool')
                if yn == 'unclear':
                    left = round(p['until'] - time.monotonic(), 1)
                    if left > 0:
                        return self._local(memory.UNCLEAR_SPEECH, 'confirm', question, source, ok=False,
                                           confirmed=False, confirm={'kind': p['kind'], 'question': p['answer'],
                                                                     'seconds': left})
                    yn = 'late'
            else:
                yn = desk_control.yes_no(question)
            if yn == 'late':
                with self.cond:
                    if self.pending is p:
                        self.pending = None
                return self._local('Süre doldu, bir şey yapmadım. İsteği yeniden söyleyin.', 'confirm', question,
                                   source, ok=False, confirmed=False)
            if yn is not None:
                done = self.confirm(yn, question, source)
                if done is not None:
                    return done
                # too late: an "evet" never becomes a photo and a question to Gemma
                return self._local('Süre doldu, bir şey yapmadım. İsteği yeniden söyleyin.', 'confirm', question,
                                   source, ok=False, confirmed=False)
            else:   # another request: the question waiting for "evet" is dropped, nothing is done
                with self.cond:
                    self.pending = None
        # §4.13: "bunu hatırla: …", "neler hatırlıyorsun", "X'i unut", "hafızanı tamamen sil" ("şunu hatırla: …" is a
        # memory item here, not a standing instruction; "unut", "talimat …", "bundan sonra …" stay what they were)
        mem = memory.parse_memory_command(question)
        if mem is not None:
            return self._memory_command(mem, question, source)
        cmd = bridge_settings.parse_command(question)
        if cmd is not None:
            return self._settings_command(cmd, question, source)
        q = ' '.join(re.sub(r"[^\w\s']+", ' ', bridge_settings.fold(question)).split())
        if bridge_tools._STOP_RE.search(q):   # typed "dur" (spoken "dur" already reaches cancel_read via /cancel)
            out = self.cancel_read()
            said = 'Durduruldu.' + (' Bilgisayardaki görev bitti.' if out.get('desk_task_stopped') else '')
            return self._local(said, 'live', question, source, stopped=True, live_stopped=out.get('live_stopped'))
        if self._PANEL_ASK_RE.match(q):
            return self._local('Hangi düğmeyi arıyorsun? Örneğin: asansörde 3\'e basmama yardım et.', 'live', question,
                               source)
        if self._LIVE_OFF_RE.match(q):
            if not self.stop_live(quiet=True):
                return self._local('Canlı bakış zaten kapalı.', 'live', question, source)
            return self._local('Kapattım.', 'live', question, source)
        if self._LIVE_ON_RE.match(q):
            return self.start_live('look', question=question, source=source)
        if self.desk is not None:
            got = self.desk.handle(question)
            if got is not None:
                if got.get('confirm'):
                    return self._ask_confirm('desk', got['confirm'], got['answer'], question, source)
                return self._local(got['answer'], 'desk', question, source, desk=got.get('desk'),
                                   ok=not (got.get('desk') or {}).get('error'))
        goal = panel_guide.parse_goal(question)
        if goal:
            return self.start_live('panel', goal=goal, question=question, source=source)
        if self.router is not None:   # §4.14: "maillerimi oku", "yarın takvimimde ne var", "Ali'ye mail at: …"
            return self._tool(question, source)
        return None

    def start_live(self, mode, goal=None, question=None, source='ask'):
        """Canlı bakışı ('look') ya da panel rehberini ('panel', goal: aranan düğme) başlat; süren varsa önce durur."""
        channel = self._channel()
        if channel is None:
            return self._local('Canlı bakış ve panel rehberi için köprü yerel Gemma ile (--vlm) çalışmalı.', 'live',
                               question, source, ok=False)
        if self._fresh_live(LUMA_FRESH_S) is None:
            return self._local('Kamera görüntüsü yok.', 'live', question, source, ok=False)
        filt = getattr(self.reader, 'filter_unsafe', None)
        instr = self.settings.prompt_block()
        if mode == 'panel':
            loop_mode = panel_guide.PanelMode(goal, instructions=instr)
            every = lambda: min(1.0, self.settings.speed_cfg()['live_every_s'])  # noqa: E731  (the finger moves)
            said = (f'Panel rehberi: {loop_mode.goal}. Kamerayı panele tut, parmağını panele koy; yönü '
                    'söyleyeceğim. Bitirmek için dur deyin.')
        else:
            loop_mode = live_look.LookMode(instructions=instr, filter_unsafe=filt)
            every = lambda: self.settings.speed_cfg()['live_every_s']  # noqa: E731
            said = 'Canlı bakış açık. Önünde değişeni söyleyeceğim; bir şey arıyorsan söyle. Kapatmak için dur deyin.'
        holder = {}
        loop = live_look.LiveLoop(
            loop_mode, next_frame=self.next_live, busy=lambda: self.read_lock.locked() or self.stop.is_set(),
            generate=channel.generate, emit=lambda ev: self._live_emit(ev, holder.get('loop')),
            model=getattr(channel, 'model', None) or getattr(self.reader, 'model', ''), every_s=every,
            metrics=frame_metrics, diff=mean_abs_diff, log=self.log)
        holder['loop'] = loop
        with self.cond:   # installed in one step: two starts at once (a click and a voice) leave one loop running
            old, self.live = self.live, loop
            self.live_info = {'mode': mode, 'goal': loop_mode.goal if mode == 'panel' else None,
                              'started': round(time.time(), 1)}
        if old is not None:
            old.stop()
            ch = self.model_channel
            if ch is not None and callable(getattr(ch, 'abort', None)):
                ch.abort()   # before the new loop's first call: only the old loop's call is cut
        self.live_thread = threading.Thread(target=self._live_run, args=(loop,), daemon=True)
        self.live_thread.start()
        self.log(f'canlı bakış başladı: {mode}' + (f' ({loop_mode.goal})' if mode == 'panel' else ''))
        return self._local(said, 'live', question, source, live={'on': True, 'mode': mode,
                                                                  'goal': self.live_info['goal']})

    def _live_run(self, loop):
        try:
            loop.run()
        finally:
            with self.cond:
                if self.live is loop:   # it ended by itself (the finger was on the button, or the model failed)
                    self.live = None
                    self.live_info = {'mode': None, 'goal': None, 'started': None}
                self.cond.notify_all()

    def stop_live(self, quiet=False):
        """Canlı bakışı / panel rehberini durdur; süren model çağrısı kesilir. Döner: bir şey durdu mu."""
        with self.cond:
            loop, self.live = self.live, None
            self.live_info = {'mode': None, 'goal': None, 'started': None}
            self.cond.notify_all()
        if loop is None:
            return False
        loop.stop()
        ch = self.model_channel
        if ch is not None and callable(getattr(ch, 'abort', None)):
            ch.abort()
        if not quiet:
            self.log('canlı bakış durdu')
        return True

    def _live_yield(self):
        """A read starts: live look's model call (if any) is cut, so the read has the GPU; live look goes on after."""
        if self.live is not None and self.model_channel is not None:
            abort = getattr(self.model_channel, 'abort', None)
            if callable(abort):
                abort()

    def _live_emit(self, ev, loop=None):
        with self.cond:
            if loop is not None and loop is not self.live:   # a stopped (or replaced) loop's late sentence
                return
            mode = self.live_info.get('mode') or ('panel' if ev.get('goal') else 'look')
            item = {'id': self.next_id, 'at': round(time.time(), 1), 'answer': ev['text'], 'ok': True,
                    'kind': 'live', 'live_mode': mode, 'urgent': bool(ev.get('urgent')), 'done': bool(ev.get('done')),
                    'goal': ev.get('goal'), 'answer_to': ev.get('answer_to'), 'error': None}
            self.next_id += 1
            self.live_events.append(item)
            self.cond.notify_all()
        self._prepare_speech(item)
        self.log(f'canlı ({mode}): {ev["text"]}')

    def live_since(self, after, timeout=2.5):
        """GET /live: events newer than id `after` (waits up to timeout for one) and whether live look is on."""
        def newer():
            return [e for e in self.live_events if e['id'] > after]
        with self.cond:
            self.cond.wait_for(lambda: bool(newer()) or self.stop.is_set(), timeout=timeout)
            events = newer()
            info = dict(self.live_info)
            on = self.live is not None
        return {'on': on, **info, 'events': events}

    def ask(self, question, source='ask'):
        """Sayfadaki soru: anında yerel cevap, karekod (önce canlı kare), yoksa kareyle birlikte okuyucuya.

        Kare soruya göre çekilir (bridge_tools.shot_plan): yazı/ilaç/fiyat yakın çekim ve loşsa flaş, "Önümde ne
        var?" gibi uzak sahne flaşsız (yalnız karanlıkta) ve kısa beklemeyle, ışık sorusu fotoğrafsız.
        Önce komutlar (command): onay cevabı, ayar, canlı bakış, panel rehberi, bilgisayar. Canlı bakış açıkken
        sorulan soru canlı bakışa yön verir ("Kapıyı arıyorum"): cevabı canlı bakıştan, fotoğraf çekmeden gelir."""
        if bridge_tools.is_emergency(question):   # before a computer task, a waiting "evet" and the tools; all end
            self.cancel_read()
        else:
            done = self.command(question, source=source)
            if done is not None:
                return done
        fast = self.try_instant(question)
        if fast is not None:
            fast.update(source=source, shot=bridge_tools.shot_plan('none'))
            return fast
        with self.cond:
            live = self.live
        # A date, dose, price or number question never gets its answer from live look: it takes the read below,
        # where Tesseract verifies every number (the read pauses live look; it goes on after).
        # (bridge_tools._TEXT_INTENTS: expiry, dosage, price, allergen, phone. Not 'number': the classifier also
        # gives it to "Kapıyı arıyorum". Live look itself never says a number, see live_look.NUMBER_SENTENCE.)
        critical = self._intent(question) in bridge_tools._TEXT_INTENTS
        # Only live look is steered by a question; in the panel guide a new goal comes through command() (parse_goal)
        # and any other question takes the read below (the guide pauses meanwhile).
        if live is not None and live.mode.name == 'look' and not critical \
                and not bridge_tools.is_qr_question(question):
            live.steer(question)
            return self._local('Bakıyorum.', 'live', question, source, steer=True)
        if bridge_tools.is_qr_question(question):
            return self.run_tool('qr', question=question, source=source)
        intent = self._intent(question)
        shot = bridge_tools.shot_plan('ask', intent=intent, question=question)
        if shot['name'] == 'light':   # "Flaş gerekir mi?", "Burası aydınlık mı": the live picture, no photo
            out = self.run_tool('light', question=question, source=source)
            out['question'] = question
            return out
        return self.request_read(source=source, kind='ask', question=question, shot=shot)

    @staticmethod
    def _intent(question):
        try:
            return _import_app().classify_question_intent(question)
        except Exception:   # noqa: BLE001  (no Pillow: the default close-up photo)
            return None

    # ------------------------------------------------------------ spoken requests
    def hear(self, wav, wake=False):
        """Sözü yazıya çevir ve ne istendiğini söyle; hiçbir şey çekmez ya da söylemez (sayfa /hear).

        wake=True: eller serbest kip; "Rehber" ile başlamayan söz (odadaki başka konuşma) 'ignore' olur ve ne
        günlüğe ne geçmişe yazılır. Döner: {'ok', 'heard', 'action', 'tool', 'question', 'wake', 'stt_ms', 'stt'}."""
        if self.stt is None or getattr(self.stt, 'state', 'ready') == 'error':
            return {'ok': False, 'action': 'off', 'heard': '',
                    'error': getattr(self.stt, 'error', None) or 'Konuşma tanıma kapalı (köprü --stt).'}
        t0 = time.perf_counter()
        try:
            got = self.stt(wav)
        except (OSError, ValueError) as e:   # server gone, timeout, not a WAV
            self.log(f'konuşma tanıma hatası: {e}')
            return {'ok': False, 'action': 'error', 'heard': '', 'error': f'konuşma tanıma: {e}'}
        text = (got.get('text') or '') if got.get('ok') else ''
        route = bridge_tools.voice_route(text, need_wake=wake, faces=self.faces is not None)
        if route['action'] == 'ignore':   # someone else's sentence goes nowhere, not even back to the page
            text = ''
        out = {'ok': route['action'] not in ('ignore', 'unclear'), 'heard': text, **route,
               'stt_ms': round((time.perf_counter() - t0) * 1000, 1),
               'stt': {k: got.get(k) for k in ('reason', 'ms', 'audio_s', 'speech_s', 'avg_logprob', 'device')}}
        if route['action'] == 'ignore':   # that it happened, never what was said
            self.log('ses: "Rehber" duyulmadı, yok sayıldı' if got.get('ok')
                     else f'ses: konuşma bulunamadı ({got.get("reason") or "boş"}), yok sayıldı')
        else:
            self.log(f'duyulan: "{text}" -> {route["action"]}' + (f' {route["tool"]}' if route['tool'] else ''))
        return out

    def listen(self, wav, wake=False):
        """Sözlü istek baştan sona: duy, isteğe uygun kareyi çek, cevabı hazırla (sesi /speech?id= ile).

        Sayfa aynı işi /hear + /ask|/read|/tool|/who ile iki adımda yapar (bekleme koçu ve Durdur için); bu uç
        sayfasız istemciler ve testler için. 'ignore' ve 'wake' hiçbir şey çekmez."""
        h = self.hear(wav, wake=wake)
        action = h.get('action')
        meta = {k: h.get(k) for k in ('heard', 'stt_ms', 'stt', 'wake')}
        if action in ('off', 'error', 'ignore', 'wake'):
            return {**h, 'voice': True}
        if action == 'unclear':
            out = self._record_local({
                'ok': False, 'answer': bridge_tools.WAIT_CUES['unclear'], 'source': 'voice', 'kind': 'ask',
                'intent': 'unclear', 'ask_path': 'voice', 'instant': True, 'ocr_ms': 0.0, 'cable_ms': 0.0,
                'error': None, 'shot': bridge_tools.shot_plan('none')})
        elif action == 'stop':
            out = {**self.cancel_read(), 'answer': 'Durduruldu.', 'stopped': True}
        elif action == 'read':
            out = self.request_read(source='manual', kind='text', shot=bridge_tools.shot_plan('read'))
        elif action == 'who':
            out = self.request_read(source='who', kind='who', shot=bridge_tools.shot_plan('who'))
        elif action == 'tool':
            out = self.run_tool(h['tool'], question=h['question'], source='tool')
        else:
            out = self.ask(h['question'], source='ask')
        out = self.mark_voice(out if out is not None else {}, h['heard'])
        out.update(action=action, **{k: v for k, v in meta.items() if k != 'heard'})
        return out

    def mark_voice(self, out, heard):
        """Sözlü isteğin cevabına (yerinde) ve sayfanın geçmiş listesine duyulan cümleyi ekle ("Duyulan: ...")."""
        out.update(voice=True, heard=heard)
        if out.get('id') is not None:
            with self.cond:
                for item in reversed(self.recent):
                    if item.get('id') == out['id']:
                        item.update(heard=heard, voice=True)
                        break
        return out

    def run_tool(self, tool, question=None, source='tool'):
        """Günlük yaşam araçları: light (<10 ms), color (<20 ms), qr (çevrimdışı OpenCV), money (çift ipuçlu TL).

        light, color ve qr önce son canlı önizleme karesine bakar (LIVE_FRESH_S'den yeni ise; VGA, kablo beklenmez);
        karekod orada bulunmazsa ya da kare eskiyse tam çözünürlüklü okuma karesi (READ, UXGA, ~1,5-2,5 s) istenir."""
        t = (tool or '').strip().lower()
        with self.cond:
            prof = self.profile
        live_jpg = self._fresh_live()
        if t == 'light':
            luma = self._fresh_luma()
            if live_jpg is not None:
                try:
                    app = _import_app()
                    from PIL import Image
                    with Image.open(io.BytesIO(live_jpg)) as im:
                        lt = app.classify_light(im, profile=prof)
                    return self._record_local({
                        'ok': True, 'answer': lt['message'], 'source': source, 'kind': 'light', 'intent': 'light',
                        'ask_path': 'light', 'instant': True, 'light': lt, 'ocr_ms': 2.0, 'cable_ms': 0.0,
                        'error': None, 'frame': 'live', 'shot': bridge_tools.shot_plan('tool', 'light'),
                    })
                except Exception:  # noqa: BLE001
                    pass
            return self._record_local({
                'ok': luma is not None, 'answer': bridge_tools.room_light_speech(luma, prof), 'source': source,
                'kind': 'light', 'intent': 'light', 'ask_path': 'light', 'instant': True, 'ocr_ms': 0.5,
                'cable_ms': 0.0, 'error': None, 'shot': bridge_tools.shot_plan('tool', 'light'),
            })
        if t == 'color':
            if live_jpg is not None:
                try:
                    app = _import_app()
                    from PIL import Image
                    t0 = time.perf_counter()
                    with Image.open(io.BytesIO(live_jpg)) as im:
                        col = app.classify_color(im, profile=prof)
                    ms = round((time.perf_counter() - t0) * 1000, 1)
                    return self._record_local({
                        'ok': col['primary'] != 'bilinmiyor', 'answer': col['message'], 'source': source,
                        'kind': 'color', 'intent': 'color', 'ask_path': 'color', 'color': col, 'frame': 'live',
                        'ocr_ms': ms, 'cable_ms': 0.0, 'error': None, 'shot': bridge_tools.shot_plan('tool', 'color'),
                    })
                except Exception:  # noqa: BLE001
                    pass
            return self.request_read(source=source, kind='ask', question='Bu ne renk?',
                                     shot=bridge_tools.shot_plan('tool', 'color'))
        if t == 'qr':
            if live_jpg is not None:
                t0 = time.perf_counter()
                res = bridge_tools.read_qr_jpeg(live_jpg)
                if res.get('ok'):
                    return self._record_local({
                        **res, 'source': source, 'question': question, 'ask_path': 'qr', 'frame': 'live',
                        'shot': bridge_tools.shot_plan('tool', 'qr'), 'instant': True, 'ocr_ms': round((time.perf_counter() - t0) * 1000, 1), 'cable_ms': 0.0,
                        'error': None})
            out = self.request_read(source=source, kind='qr', question=question,
                                    shot=bridge_tools.shot_plan('tool', 'qr'))
            if out is not None and not out.get('cancelled'):
                out['frame'] = 'read'
            return out
        if t == 'money':
            return self.request_read(source=source, kind=t, shot=bridge_tools.shot_plan('tool', 'money'))
        raise ValueError(f'bilinmeyen araç: {tool}')

    def _finish(self, read_id, result=None, error=None, jpeg=None, acked=None):
        with self.cond:
            st = self.reads.get(read_id)
            if st is None:
                return
            st['result'], st['error'] = result, error
            if jpeg is not None:
                st['jpeg'] = jpeg
            if acked is not None:
                st['acked'] = acked
            self.cond.notify_all()

    def _dropped(self, read_id):
        """Durdur'la iptal edilmiş ya da artık beklenmeyen (zaman aşımı) okuma: cevabı karta gitmez."""
        with self.cond:
            st = self.reads.get(read_id)
            return read_id in self.cancelled_ids or st is None or bool(st.get('cancelled'))

    def _answer(self, read_id, jpeg):
        with self.cond:
            st = self.reads.get(read_id) or {}
            kind, question, prof = st.get('kind', 'text'), st.get('question'), self.profile
            if kind != 'who':
                self.last_read_jpeg = jpeg
        who = kind == 'who' and self.faces is not None
        t0 = time.perf_counter()
        try:
            result = self._read_frame(kind, question, prof, jpeg, who)
        except Exception as e:   # noqa: BLE001  (a crashing reader is reported now, not after answer_timeout)
            self.log(f'okuyucu hata verdi (okuma {read_id}): {type(e).__name__}: {e}')
            self._finish(read_id, error=f'okuyucu hata verdi: {type(e).__name__}', jpeg=jpeg)
            return
        if question:
            result.setdefault('question', question)
        result['ocr_ms'] = round((time.perf_counter() - t0) * 1000, 1)
        if self._dropped(read_id):   # Durdur came while the reader worked: nothing reaches the wrist
            self.log(f'okuma {read_id} durduruldu, cevabı gönderilmedi')
            return
        acked = None
        try:
            self._write(encode_text(read_id, result['answer']))
        except OSError as e:   # cable pulled: the answer is still shown on the page, the wrist did not get it
            result['cable_error'] = f'cevap karta gönderilemedi: {e}'
            acked = False
        with self.cond:
            st = self.reads.get(read_id)
            if st is not None:
                result['cable_ms'] = round((time.perf_counter() - st['t0']) * 1000 - result['ocr_ms'], 1)
        self._finish(read_id, result=result, jpeg=jpeg, acked=acked)
        if self.save_dir and not who:   # frames with faces are never written, --save or not
            stem = self.save_dir / time.strftime(f'%Y%m%d-%H%M%S-{read_id}')
            stem.with_suffix('.jpg').write_bytes(jpeg)
            stem.with_suffix('.json').write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding='utf-8')

    def _read_frame(self, kind, question, prof, jpeg, who):
        """Okuma karesinden cevap sözlüğü (yüz, karekod, para, soru ya da okuma)."""
        if who:
            return self.faces(jpeg)
        if kind == 'qr':
            return bridge_tools.read_qr_jpeg(jpeg)
        if kind == 'money':
            # Dual-cue Turkish Lira banknote recognition: extract text (VLM/OCR) + color hue signature.
            raw_text, ocr_text = '', ''
            if isinstance(self.reader, OllamaReader):
                try:
                    img = self.reader.engine._decode_jpeg(jpeg)
                    diag = self.reader.app.diagnose_image(img, profile=prof)
                    with ThreadPoolExecutor(max_workers=1) as pool:
                        ofut = pool.submit(self.reader.ocr, jpeg, img, diag)
                        try:
                            raw_text, _ = self.reader.transcribe(jpeg)
                        except (OSError, ValueError):
                            raw_text = ''
                        ocr_text = ofut.result() or ''
                except Exception:  # noqa: BLE001
                    pass
            else:
                try:
                    r0 = self.reader(jpeg)
                    ocr_text = r0.get('full_text') or r0.get('answer') or ''
                except Exception:  # noqa: BLE001
                    pass
            result = bridge_tools.recognize_banknote(jpeg, text=raw_text, ocr_text=ocr_text, profile=prof)
            result['full_text'] = raw_text or ocr_text
            return result
        if question:
            return self.reader(jpeg, question=question)
        return self.reader(jpeg)

    def wait_steady(self, max_wait):
        """Sabit an deklanşörü: önizleme sabit ve net olana dek en çok max_wait saniye bekler, sonra döner.

        Sabit: AutoTrigger'ın son ölçüsünde hareket `still`'in altında, netlik hem `min_sharp`'ın hem son saniyelerin
        zirvesinin `rel` katının üstünde (otomatik okumanın kendi eşikleri). Her yeni önizleme karesinde yeniden
        bakılır; kart önizleme göndermese de (kamera takıldı) max_wait aşılmaz. Sabit an gelmezse süre dolunca
        döner, kare yine çekilir. Beklerken status()['stage'] == 'steadying' (sayfa: "Sabit tutun…").
        Döner: {'waited_ms', 'steady', 'motion', 'sharp'}.
        """
        t0 = time.monotonic()
        deadline = t0 + max(0.0, max_wait)
        with self.cond:
            seen = self.live_n
        self.steadying = max_wait > 0
        try:
            while True:
                with self.trigger_lock:
                    trig, s = self.trigger, self.trigger.status
                    motion, sharp = s['motion'], s['sharp']
                    steady = (motion is not None and motion < trig.still and sharp >= trig.min_sharp
                              and sharp >= trig.rel * s['peak'])
                left = deadline - time.monotonic()
                if steady or left <= 0 or self.stop.is_set() or self.cancel_ev.is_set():
                    break
                with self.cond:   # a new preview frame: auto_loop measures it, then look again
                    self.cond.wait_for(lambda: self.live_n != seen or self.stop.is_set() or self.cancel_ev.is_set(),
                                       timeout=left)
                    seen = self.live_n
        finally:
            self.steadying = False
        return {'waited_ms': round((time.monotonic() - t0) * 1000, 1), 'steady': steady, 'motion': motion,
                'sharp': sharp}

    def request_read(self, source='manual', blocking=True, kind='text', question=None, shot=None):
        """READ gönder, cevap + cihaz onayını bekle. Sözlük döndürür (ok, answer, acked, error, attempts, source, ...).

        Kare kablodan bozuk ya da hiç gelmezse (CH340'ın akış denetimi yok, bayt düşebilir) en çok `retries` kez
        yeni bir kare istenir. Okuyucunun cevabı (yazı yok, bulanık, ...) tekrar sebebi değildir.
        blocking=False iken başka bir okuma sürüyorsa hemen None döner. kind='who': kare yüz tanımaya gider.
        question: kullanıcının bu kareyle ilgili sorusu (sayfadaki "Sor"); okuyucuya kareyle birlikte gider.
        Elle okumada READ'den önce sabit an beklenir (wait_steady, en çok steady_wait); sonuç `shutter` alanında.
        Otomatik okuma beklemez: zaten önizleme sabit ve netken tetiklenir.
        shot: isteğe göre çekim planı (bridge_tools.shot_plan): flaş ve sabit an beklemesi; sonuçta `shot` alanı.
        Verilmezse Oku düğmesinin yakın çekim planı (who: kişi planı).
        """
        if shot is None:
            shot = bridge_tools.shot_plan('who' if kind == 'who' else 'read')
        if not self.read_lock.acquire(blocking=blocking):
            return None
        try:
            self.cancel_ev.clear()
            self._live_yield()   # live look pauses while read_lock is held; its running model call is cut now
            # The shutter waits holding read_lock (an auto read meanwhile gets None) but before `reading` is set,
            # so auto_loop keeps measuring the preview frames it waits on.
            if source == 'auto':
                shutter = {'waited_ms': 0, 'steady': True, 'skipped': 'auto'}
            else:
                wait = self.steady_wait if shot.get('steady_s') is None else min(self.steady_wait, shot['steady_s'])
                fast_s = self.settings.speed_cfg().get('steady_s')
                if fast_s is not None:   # answer speed "Hızlı": a shorter wait for the still moment
                    wait = min(wait, fast_s)
                shutter = self.wait_steady(wait)
                if self.steady_wait <= 0:
                    shutter['skipped'] = 'off'
            if self.cancel_ev.is_set():
                return {'ok': False, 'cancelled': True, 'answer': 'Durduruldu.', 'error': None,
                        'source': source, 'shutter': shutter}
            self.reading = True
            for attempt in range(1, self.retries + 2):
                out = self._read_once(kind, question, shot=shot)
                out['attempts'] = attempt
                if out.get('cancelled') or out['result_ok_on_cable'] or self.cancel_ev.is_set():
                    break
            del out['result_ok_on_cable']
            out['shutter'] = shutter
            out['shot'] = {**shot, 'flash_duty': out.get('flash_duty', 0), 'waited_ms': shutter.get('waited_ms')}
            out['source'] = source
            out['at'] = round(time.time(), 1)   # when it was answered (the page's list of answers shows the time)
            with self.cond:   # checked and recorded under one lock: a Durdur that won is never shown nor spoken
                cancelled = bool(out.get('cancelled')) or out['id'] in self.cancelled_ids
                if not cancelled:
                    self.last_result = out
                    self.recent.append({k: v for k, v in out.items() if not isinstance(v, (bytes, bytearray))})
            if cancelled:
                out.update(ok=False, cancelled=True, answer='Durduruldu.', error=None)
                return out
            self._prepare_speech(out)
            if kind != 'who':   # "Kim var?" (names) never becomes context
                self._log_turn(out)
            return out
        finally:
            self.reading = False
            with self.trigger_lock:   # a manual read of this page also counts: auto waits for the next one
                self.trigger.read_done(time.monotonic())
            self.read_lock.release()

    def _call_voice(self, voice, text, slow=False):
        rate = bridge_tools.PROFILES[self.profile]['speech_rate']
        if isinstance(voice, (PiperVoice, NaturalVoice)):
            return voice(text, rate_wpm=rate, slow=slow)
        import inspect
        try:
            params = inspect.signature(voice).parameters
        except (TypeError, ValueError):
            params = {}
        any_kw = any(p.kind is inspect.Parameter.VAR_KEYWORD for p in params.values())   # voice(text, **kw)
        kw = {}
        if 'rate_wpm' in params or any_kw:
            kw['rate_wpm'] = rate
        if 'slow' in params or any_kw:
            kw['slow'] = slow
        return voice(text, **kw)

    def _speech_parts(self, voice, text, slow=False):
        """Cevabın sesi: ses cümle cümle üretebiliyorsa (stream) parça parça, yoksa tek parça."""
        if isinstance(voice, (PiperVoice, NaturalVoice)):
            yield from voice.stream(text, rate_wpm=bridge_tools.PROFILES[self.profile]['speech_rate'], slow=slow)
        else:
            yield self._call_voice(voice, text, slow=slow)

    def _speak_into(self, take, voice, text, slow):
        """take: {'parts', 'ended', 'error'}; every ready sentence wakes GET /speech?part=."""
        try:
            for wav in self._speech_parts(voice, text, slow=slow):
                if not wav:
                    raise RuntimeError('ses hazırlanamadı')
                with self.cond:
                    take['parts'].append(wav)
                    self.cond.notify_all()
        except Exception as e:   # noqa: BLE001  (a missing or broken voice never breaks the reading)
            take['error'] = f'{type(e).__name__}: {e}'
        with self.cond:
            take['ended'] = True
            self.cond.notify_all()

    def _prepare_speech(self, out):
        """Cevabın sesini hemen hazırla (arka planda): sayfadaki "Dinle" beklemesin. Son 20 cevap tutulur."""
        if self.speech is None or not out.get('answer') or out.get('id') is None:
            return
        job = {'text': out['answer'], 'lock': threading.Lock(),
               'normal': {'parts': [], 'ended': False, 'error': None}, 'slow': None}
        with self.cond:
            self.spoken[out['id']] = job
            while len(self.spoken) > 20:
                self.spoken.popitem(last=False)
        threading.Thread(target=self._speak_into, daemon=True,
                         args=(job['normal'], self.speech, out['answer'], bool(out.get('slow')))).start()

    def _take(self, read_id, slow):
        """(söyleyiş, hata): slow=True (kıdemli/çocuk için yavaş tekrar) ilk istendiğinde üretilmeye başlar."""
        with self.cond:
            job, voice = self.spoken.get(read_id), self.speech
        if job is None:
            return None, None
        if not slow:
            return job['normal'], None
        if voice is None:
            return None, 'ses yok'
        with job['lock']:
            if job['slow'] is None:
                job['slow'] = {'parts': [], 'ended': False, 'error': None}
                threading.Thread(target=self._speak_into, daemon=True, args=(job['slow'], voice, job['text'], True)).start()
        return job['slow'], None

    def speech_for(self, read_id, timeout=20.0, slow=False):
        """(wav, hata): bütün cevap tek WAV. None, None = böyle bir cevap yok."""
        take, error = self._take(read_id, slow)
        if take is None:
            return None, error
        with self.cond:
            done = self.cond.wait_for(lambda: take['ended'], timeout)
            parts, error = list(take['parts']), take['error']
        if not done or error or not parts:
            return None, error or 'ses hazırlanamadı'
        return join_wavs(parts), None

    def speech_part(self, read_id, part, timeout=20.0, slow=False):
        """(wav, devamı var mı, hata): cevabın `part` numaralı cümlesi, hazır olur olmaz. Son cümleden sonrası için
        (None, False, None); böyle bir cevap yoksa (None, None, None)."""
        take, error = self._take(read_id, slow)
        if take is None:
            return None, None, error
        with self.cond:
            self.cond.wait_for(lambda: len(take['parts']) > part or take['ended'], timeout)
            if len(take['parts']) > part:
                # While the voice is still working it is not known whether another sentence comes: the page asks.
                return take['parts'][part], not (take['ended'] and len(take['parts']) == part + 1 and not take['error']), None
            if take['ended'] and not take['error']:
                return None, False, None
            return None, None, take['error'] or 'ses hazırlanamadı'

    def cue_wav(self, name):
        """Bekleme koçu ve ışık arama için kısa Türkçe ses klibi (bellekte önbellekli)."""
        text = bridge_tools.WAIT_CUES.get(name)
        if not text:
            return None, None
        if self.cue_dir is not None:   # pre-rendered natural voice (chatterbox_voice.py --cues), no GPU at run time
            pre = Path(self.cue_dir) / f'{name}.wav'
            if pre.is_file():
                return pre.read_bytes(), None
        if self.speech is None:
            return None, None
        rate = bridge_tools.PROFILES[self.profile]['speech_rate']
        key = (name, rate)
        with self.cond:
            cached = self.cue_cache.get(key)
        if cached is not None:
            return cached, None
        try:
            wav = self._call_voice(self.speech, text, slow=False)
        except Exception as e:   # noqa: BLE001
            return None, f'{type(e).__name__}: {e}'
        with self.cond:
            if len(self.cue_cache) > 64:
                self.cue_cache.clear()
            self.cue_cache[key] = wav
        return wav, None

    def warm_cues(self):
        """Bekleme koçu seslerini baştan üret (arka planda): yavaş ama doğal bir ses ilk "Okuyorum."u geciktirmesin."""
        def work():
            warm = getattr(self.speech, 'warm_up', None)   # the cues may all be ready files: load the voice itself
            if callable(warm):
                warm()
            for name in bridge_tools.WAIT_CUES:
                if self.stop.is_set():
                    return
                self.cue_wav(name)
        t = threading.Thread(target=work, daemon=True)
        t.start()
        return t

    def auto_loop(self):
        """Önizleme karelerini ölçer (sayfadaki netlik çubuğu için her zaman), otomatik açıksa okumayı tetikler."""
        seen = -1
        while not self.stop.is_set():
            with self.cond:
                self.cond.wait_for(lambda: self.live_n != seen or self.stop.is_set(), timeout=1)
                jpeg, seen = self.live_jpeg, self.live_n
            if not jpeg or self.reading:
                continue
            try:
                sharp, small, luma = frame_metrics(jpeg)
            except (OSError, ValueError):
                continue   # torn preview frame
            with self.trigger_lock:
                fire = self.trigger.update(small, sharp, time.monotonic(), luma) and self.auto
                self.trigger.status['frame_n'] = seen   # which preview frame this measurement is (page: light seeker)
            if fire:
                r = self.request_read(source='auto', blocking=False)
                if r is not None and self.on_result:
                    self.on_result(r)

    def next_live(self, timeout=1.0):
        """Bir sonraki önizleme karesi (zaman aşımında None)."""
        with self.cond:
            n = self.live_n
            if not self.cond.wait_for(lambda: self.live_n > n or self.stop.is_set(), timeout=timeout):
                return None
            return self.live_jpeg

    def enroll_face(self, name, consent):
        """Sayfadan yüz kaydı: rıza ve ad denetlenir, sonra önizlemeden örnek toplanır. Hata: ValueError."""
        if self.faces is None:
            raise ValueError('Yüz tanıma kapalı (köprüyü --faces ile başlatın).')
        return self.faces.enroll(name, consent, self.next_live)

    def status(self):
        with self.trigger_lock:
            st = dict(self.trigger.status)
        st.setdefault('frame_n', None)
        st.update(auto=self.auto, reading=self.reading, faces=self.faces is not None,
                  reader=getattr(self.reader, 'model', None) or type(self.reader).__name__,
                  web_on=getattr(self.reader, 'web', None) is not None, stage=None, speech=self.speech is not None,
                  stt=None if self.stt is None else {
                      'state': getattr(self.stt, 'state', 'ready'), 'error': getattr(self.stt, 'error', None),
                      'device': (getattr(self.stt, 'info', None) or {}).get('device'),
                      'model': (getattr(self.stt, 'info', None) or {}).get('model')})
        if self.steadying:   # the shutter waits for a still moment; `reading` is set only after it
            st['stage'] = 'steadying'
        with self.cond:
            cur = self.reads.get(self.current_read) if self.reading else None
            if cur is not None:
                st['stage'] = 'thinking' if cur['got'] else 'capturing'
            prof, prof_source = self.profile, self.profile_source
            caps = dict(self.board_caps)
            r = self.last_result
            link = dict(self.link)
            board = {'flash_mode': self.flash_mode, 'beacon': self.beacon, 'night': self.night,
                     'board_flash_duty': self.board_flash_duty, 'flash_thermal': self.flash_thermal}
        st.update(profile=prof, profile_source=prof_source, profile_info=bridge_tools.profile_info(prof),
                  board_caps=caps, flash_available=bool(caps.get('flash')), link=link, **board)
        with self.cond:
            pending, live_info, live_on = self.pending, dict(self.live_info), self.live is not None
            last_live = self.live_events[-1]['id'] if self.live_events else None
        left = round(pending['until'] - time.monotonic(), 1) if pending else None
        st.update(settings=self.settings.to_dict(),
                  live={'on': live_on, **live_info, 'last_id': last_live,
                        'available': self._channel() is not None},
                  desk={'on': self.desk is not None},
                  memory={'items': self.memories.count(None), 'turns': len(self.conversation.recent(None,
                                                                                           memory.MAX_TURNS))},
                  connectors=self._connectors(),
                  pending=({'kind': pending['kind'], 'question': pending['answer'], 'left_s': left}
                           if pending and left > 0 else None))
        if self.reading:
            st['hint'] = 'Okunuyor...'
        elif not self.auto and st['hint'] == 'Okunuyor...':
            st['hint'] = 'Net ve sabit: Oku düğmesine basabilirsiniz.'
        if r is not None:
            st['last'] = {k: r.get(k) for k in ('id', 'answer', 'ok', 'error', 'acked', 'attempts', 'source',
                                                 'jpeg_bytes', 'ocr_ms', 'cable_ms', 'reader', 'full_text',
                                                 'checked', 'vlm_error', 'kind', 'look', 'look_error', 'web',
                                                 'question', 'ask_path', 'vlm_ms', 'look_ms', 'ask_ms', 'ask_error',
                                                 'intent', 'shutter', 'enhance', 'instant', 'slow', 'flash_duty',
                                                 'frame', 'cable_error', 'shot', 'heard', 'voice')}
        return st

    def _connectors(self):
        if self.router is None:
            return None
        try:
            return self.router.available() or None
        except Exception:   # noqa: BLE001
            return None

    def _read_once(self, kind='text', question=None, shot=None):
        with self.trigger_lock:
            luma = self.trigger.status.get('luma')
        with self.cond:   # the capture flash only on a board that announced it ("#CAP flash=1"), never for faces
            use_flash = bool(self.board_caps.get('flash')) and kind != 'who'
            mode = self.flash_mode
        flash_duty = bridge_tools.plan_shot_flash(luma, mode, shot) if use_flash else 0
        with self.cond:
            read_id = self.next_id
            self.next_id += 1
            self.reads[read_id] = st = {'jpeg': None, 'got': False, 'result': None, 'acked': None, 'error': None,
                                        'cancelled': False, 't0': time.perf_counter(), 'kind': kind,
                                        'question': question}
            self.current_read = read_id
        try:   # whatever happens (cable pulled, cancel, timeout), the read is not left behind
            try:
                self._write(read_command(read_id, flash_duty=flash_duty))
            except OSError as e:
                return {'id': read_id, 'jpeg_bytes': 0, 'acked': False, 'cancelled': False, 'flash_duty': 0,
                        'error': f'kablo: okuma komutu karta gönderilemedi ({e})', 'result_ok_on_cable': False}
            done = lambda: st['result'] is not None or st['error'] is not None or st['cancelled']  # noqa: E731
            with self.cond:
                self.cond.wait_for(lambda: st['got'] or done(), timeout=self.read_timeout)
                if st['got'] and not done():   # frame arrived intact: give the reader its own budget
                    self.cond.wait_for(done, timeout=self.answer_timeout)
                if st['result'] is not None and not st['cancelled']:   # the ack follows the answer within a frame
                    self.cond.wait_for(lambda: st['acked'] is not None or st['cancelled'], timeout=1.5)
                # a frame that arrived intact is not asked for again, even if the reader then failed or was too slow
                out = {'id': read_id, 'jpeg_bytes': len(st['jpeg'] or b''), 'acked': bool(st['acked']),
                       'error': st['error'], 'cancelled': bool(st['cancelled']), 'flash_duty': flash_duty,
                       'result_ok_on_cable': st['got'] or st['result'] is not None}
                if not done():
                    out['error'] = ('zaman aşımı: okuyucu cevap vermedi' if st['got'] else
                                    'zaman aşımı: cihaz okuma karesini göndermedi')
                out.update(st['result'] or {})
            return out
        finally:
            with self.cond:
                self.reads.pop(read_id, None)
                if self.current_read == read_id:
                    self.current_read = None


# ---------------------------------------------------------------- serial + HTTP front end

def gemma_json(channel, num_predict=400):
    """Gemma through a ModelChannel as `llm(prompt, schema=None, system='') -> JSON text` (the connector tool router
    json.loads it; AutoMemory too), as local_vlm.json_caller on the server. OSError / ValueError when it does not
    answer with a JSON object."""
    if channel is None:
        return None

    def llm(prompt, schema=None, system='', num_predict=num_predict):
        body = {'model': channel.model, 'prompt': f'{system}\n\n{prompt}' if system else str(prompt), 'stream': False,
                'keep_alive': '30m', 'format': schema or 'json', 'options': {'temperature': 0,
                                                                             'num_predict': num_predict}}
        text = channel.generate(body).get('response') or ''
        if not isinstance(json.loads(text), dict):
            raise ValueError('Gemma JSON nesnesi döndürmedi')
        return text
    llm.model = channel.model
    return llm


def make_router(names, llm=None, log=print):
    """--connectors mail,calendar,...: services/ocr/assistant_tools.ToolRouter over connectors.load_connectors, or None
    (modules missing, nothing set up) with one line that never names an account or a password."""
    wanted = tuple(n.strip().lower() for n in str(names or '').split(',') if n.strip())
    if not wanted:
        return None
    try:
        import assistant_tools  # noqa: PLC0415  (services/ocr)
        import connectors  # noqa: PLC0415  (services/ocr/connectors)
    except ImportError as e:
        log(f'bağlayıcılar açılamadı: {e}')
        return None
    try:
        loaded = connectors.load_connectors(config_dir=None, enabled=wanted)
    except Exception as e:   # noqa: BLE001  (a broken set-up never stops the bridge)
        log(f'bağlayıcılar yüklenemedi: {type(e).__name__}')
        return None
    if not loaded:
        log(f'bağlayıcı kurulu değil ({", ".join(wanted)}): kurulum services/ocr/connectors')
        return None
    router = assistant_tools.ToolRouter(loaded, llm=llm, tz='Europe/Istanbul', polite=True)
    log('bağlayıcılar açık: ' + ', '.join(sorted(loaded))
        + ('' if llm is not None else ' (Gemma yok: yalnız kalıplar)'))
    return router


def pick_port(preferred, ports):
    """Kartın seri aygıtı. ports: [(aygıt, usb_vid)]. Önce verilen yol (varsa), sonra CH340 (ESP32-CAM-MB, 0x1A86),
    sonra ilk /dev/ttyUSB* ya da /dev/ttyACM*. Hiçbiri yoksa None."""
    devices = [d for d, _ in ports]
    if preferred and preferred != 'auto' and preferred in devices:
        return preferred
    for dev, vid in sorted(ports):
        if vid == 0x1A86:
            return dev
    for dev in sorted(devices):
        if re.match(r'^/dev/tty(?:USB|ACM)\d+$', dev):
            return dev
    return None


def serial_ports():
    """[(aygıt, usb_vid)]: pyserial'ın listesi, yoksa /dev/ttyUSB*, /dev/ttyACM*."""
    try:
        from serial.tools import list_ports
        return [(p.device, p.vid) for p in list_ports.comports()]
    except ImportError:
        return [(d, None) for d in glob.glob('/dev/ttyUSB*') + glob.glob('/dev/ttyACM*')]


def open_serial(dev, baud=BAUD, reset=True):
    import serial  # pyserial; imported here so the tests do not need it
    p = serial.Serial()
    p.port, p.baudrate, p.timeout = dev, baud, 0.2
    p.dtr = False   # ESP32-CAM-MB: DTR -> IO0, keep it high (no download mode)
    p.rts = False   # RTS -> EN
    p.open()
    if reset:
        p.rts = True
        time.sleep(0.12)
        p.rts = False
    return p


# The page (dark camera console, Turkish): scripts/hardware/bridge_page.html, self-contained, no CDN or web font.
# __BRIDGE_TOKEN__ is replaced per run (POSTs and the frame endpoint need it). Read on every request, so the page can
# be edited while the bridge runs.
PAGE_FILE = Path(__file__).resolve().parent / 'bridge_page.html'


def _heard_of(body):
    """Sayfanın sözlü isteği: /hear'ın duyduğu cümle (görüntü ve geçmiş listesi için), en çok 200 harf."""
    heard = body.get('heard') if isinstance(body, dict) else None
    return ' '.join(heard.split())[:200] if isinstance(heard, str) and heard.strip() else None


def serve_http(bridge, port, token=None):
    """Yerel sayfa ve uç noktalar, yalnız 127.0.0.1. Tarayıcıdaki başka sitelere karşı (CSRF, DNS rebinding):
    Host yalnız 127.0.0.1:<port> ya da localhost:<port>; başka sitenin Origin'i reddedilir; her POST (okuma, kamera,
    yüz kaydı/silme) yalnız bu sayfaya gömülü oturum belirteciyle (X-Bridge-Token) kabul edilir. Özel başlık,
    başka sitenin isteğini CORS ön sorgusuna zorlar; köprü ona izin vermez."""
    token = token or secrets.token_urlsafe(32)

    class Handler(http.server.BaseHTTPRequestHandler):
        def _allowed(self, need_token):
            port_now = self.server.server_address[1]
            hosts = {f'127.0.0.1:{port_now}', f'localhost:{port_now}'}
            origin = self.headers.get('Origin')
            given = (self.headers.get('X-Bridge-Token') or '').encode('utf-8', 'replace')
            if self.headers.get('Host') not in hosts:
                reason = 'host'
            elif origin is not None and origin not in {f'http://{h}' for h in hosts}:
                reason = 'origin'
            elif need_token and not hmac.compare_digest(given, token.encode('ascii')):
                reason = 'token'
            else:
                return True
            self.send_error(403, f'izin yok ({reason})')
            return False

        def log_message(self, *a):
            pass

        def _send(self, code, ctype, body, headers=None):
            try:
                self.send_response(code)
                self.send_header('Content-Type', ctype)
                self.send_header('Content-Length', str(len(body)))
                for name, value in (headers or {}).items():
                    self.send_header(name, value)
                self.end_headers()
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError):   # the page gave up (Durdur aborts its request)
                self.close_connection = True

        def _json(self, obj, code=200):
            self._send(code, 'application/json; charset=utf-8', json.dumps(obj, ensure_ascii=False).encode('utf-8'))

        def _body(self):
            n = int(self.headers.get('Content-Length') or 0)
            if not 0 <= n <= 4096:
                return {}
            try:
                body = json.loads(self.rfile.read(n) or b'{}')
            except ValueError:
                return {}
            return body if isinstance(body, dict) else {}

        def _heard(self):
            return _heard_of(self._body())

        def _audio(self):
            """Ham WAV gövdesi (sözlü istek); boş, çok büyük ya da WAV değilse 4xx yazılır ve None döner."""
            n = int(self.headers.get('Content-Length') or 0)
            if n <= 0 or n > MAX_SPEECH_WAV:
                self._json({'ok': False, 'error': 'ses boş ya da 10 saniyeden uzun'}, code=413 if n > 0 else 400)
                return None
            wav = self.rfile.read(n)
            if wav[:4] != b'RIFF':
                self._json({'ok': False, 'error': 'ses WAV değil'}, code=400)
                return None
            return wav

        def _faces_post(self, path):
            if bridge.faces is None:
                self.send_error(404)
                return
            body = self._body()
            try:
                if path == '/who':
                    heard, out = _heard_of(body), bridge.request_read(source='who', kind='who')
                    self._json(bridge.mark_voice(out, heard) if heard else out)
                    return
                if path == '/faces/enroll':
                    name = bridge.enroll_face(body.get('name'), body.get('consent') is True)
                    self._json({'ok': True, 'name': name, 'people': bridge.faces.registry.names()})
                elif path == '/faces/delete':
                    self._json({'ok': bridge.faces.registry.delete(str(body.get('name', ''))),
                                'people': bridge.faces.registry.names()})
                elif path == '/faces/clear':
                    bridge.faces.registry.clear()
                    self._json({'ok': True, 'people': []})
                else:
                    self.send_error(404)
            except ValueError as e:
                self._json({'ok': False, 'error': str(e)}, code=400)

        def _frame(self, query):
            """Sayfanın görüntüsü: ?after=N'den yeni bir önizleme karesi (yoksa frame_wait sonunda 204).

            MJPEG akışının tersine her kare ayrı istek: bağlantı koparsa sayfa kendiliğinden yeniden ister, okuma
            sırasında kart önizlemeyi durdurduğunda sayfa bunu görür ("fotoğraf çekiliyor")."""
            try:
                after = int(query.get('after', ['-1'])[0])
            except ValueError:
                after = -1
            with bridge.cond:
                bridge.cond.wait_for(lambda: bridge.live_n != after or bridge.stop.is_set(), timeout=bridge.frame_wait)
                jpg, n = bridge.live_jpeg, bridge.live_n
            try:   # the page may give up on a frame (reload, tab closed): not an error worth a traceback
                if not jpg or n == after:
                    self.send_response(204)
                    self.send_header('Cache-Control', 'no-store')
                    self.end_headers()
                    return
                self.send_response(200)
                self.send_header('Content-Type', 'image/jpeg')
                self.send_header('Content-Length', str(len(jpg)))
                self.send_header('Cache-Control', 'no-store')
                self.send_header('X-Frame-N', str(n))
                self.end_headers()
                self.wfile.write(jpg)
            except (BrokenPipeError, ConnectionResetError):
                self.close_connection = True

        def do_POST(self):
            if not self._allowed(need_token=True):
                return
            url = urllib.parse.urlparse(self.path)
            if url.path == '/read':
                heard = self._heard()
                out = bridge.request_read()
                self._json(bridge.mark_voice(out, heard) if heard else out)
            elif url.path == '/cancel':
                self._json(bridge.cancel_read())
            elif url.path == '/ask':
                body = self._body()
                question, heard = body.get('question'), _heard_of(body)
                question = ' '.join(question.split()) if isinstance(question, str) else ''
                if not question or len(question) > 200:
                    self._json({'ok': False, 'error': 'Soru boş ya da 200 harften uzun.'}, code=400)
                else:
                    out = bridge.ask(question)
                    self._json(bridge.mark_voice(out, heard) if heard else out)
            elif url.path in ('/hear', '/listen'):   # a spoken request: the WAV never touches the disk
                wav = self._audio()
                if wav is not None:
                    wake = urllib.parse.parse_qs(url.query).get('wake', ['0'])[0] in ('1', 'true')
                    self._json(bridge.hear(wav, wake=wake) if url.path == '/hear' else bridge.listen(wav, wake=wake))
            elif url.path == '/tool':
                body = self._body()
                heard = _heard_of(body)
                try:
                    out = bridge.run_tool(body.get('tool'), question=heard or None)
                    self._json(bridge.mark_voice(out, heard) if heard and out is not None else out)
                except ValueError as e:
                    self._json({'ok': False, 'error': str(e)}, code=400)
            elif url.path == '/profile':
                body = self._body()
                self._json(bridge.set_profile(body.get('profile')))
            elif url.path == '/flash':
                body = self._body()
                self._json(bridge.set_flash(
                    mode=body.get('mode'),
                    beacon=body.get('beacon') if 'beacon' in body else None,
                    night=body.get('night') if 'night' in body else None,
                ))
            elif url.path == '/who' or url.path.startswith('/faces/'):
                self._faces_post(url.path)
            elif url.path == '/auto':
                on = urllib.parse.parse_qs(url.query).get('on', ['1'])[0]
                bridge.auto = on in ('1', 'true', 'on')
                self._json(bridge.status())
            elif url.path == '/live':   # Canlı bak (L) / Panel rehberi (G) / off
                body = self._body()
                mode, goal = body.get('mode'), body.get('goal')
                if mode == 'off':
                    stopped = bridge.stop_live()
                    self._json(bridge._local('Kapattım.' if stopped else 'Canlı bakış zaten kapalı.', 'live'))
                elif mode == 'look':
                    self._json(bridge.start_live('look'))
                elif mode == 'panel' and isinstance(goal, str) and 0 < len(goal.strip()) <= 120:
                    target = panel_guide.parse_goal(goal) or ' '.join(goal.split())
                    self._json(bridge.start_live('panel', goal=target, question=goal))
                else:
                    self._json({'ok': False, 'error': 'mode: look | panel (goal) | off'}, code=400)
            elif url.path == '/settings':   # the page's own controls: no spoken confirmation (a deliberate click)
                body = self._body()
                err = None
                if body.get('speed') in bridge_settings.SPEEDS:
                    bridge.settings.set_speed(body['speed'])
                if isinstance(body.get('add_instruction'), str):
                    _, err = bridge.settings.add_instruction(body['add_instruction'])
                if isinstance(body.get('remove_instruction'), int):
                    bridge.settings.remove_instruction(body['remove_instruction'])
                if body.get('clear_instructions') is True:
                    bridge.settings.clear_instructions()
                out = {'ok': err is None, 'settings': bridge.settings.to_dict()}
                if err:
                    out['error'] = bridge_settings.INSTRUCTION_ERRORS[err]
                self._json(out, code=200 if err in (None, 'same') else 400)
            elif url.path == '/forget':
                self._json(bridge.forget())
            elif url.path == '/confirm':   # the page's Evet / Hayır buttons
                answer = self._body().get('answer')
                out = bridge.confirm('yes' if answer == 'yes' else 'no') if answer in ('yes', 'no') else None
                self._json(out or {'ok': False, 'error': 'Bekleyen bir soru yok ya da süresi geçti.'},
                           code=200 if out else 409)
            else:
                self.send_error(404)

        def do_GET(self):
            url = urllib.parse.urlparse(self.path)
            if not self._allowed(need_token=url.path in ('/frame', '/last.jpg', '/speech', '/cue', '/recent', '/live',
                                                         '/settings')):
                return
            if url.path == '/live':
                try:
                    after = int(urllib.parse.parse_qs(url.query).get('after', ['0'])[0])
                except ValueError:
                    after = 0
                self._json(bridge.live_since(after, timeout=bridge.frame_wait))
            elif url.path == '/settings':
                self._json(bridge.settings.to_dict())
            elif url.path == '/recent':
                with bridge.cond:
                    items = list(bridge.recent)
                self._json({'results': items})
            elif url.path == '/frame':
                self._frame(urllib.parse.parse_qs(url.query))
            elif url.path == '/speech':
                qs = urllib.parse.parse_qs(url.query)
                read_id = qs.get('id', [''])[0]
                slow = qs.get('slow', ['0'])[0] in ('1', 'true', 'yes')
                part = qs.get('part', [''])[0]
                if read_id.isdigit() and part.isdigit():   # sentence by sentence: the page plays the first at once
                    wav, more, error = bridge.speech_part(int(read_id), int(part), slow=slow)
                    if more is False and wav is None:
                        return self._send(204, 'audio/wav', b'')
                else:
                    more = None
                    wav, error = bridge.speech_for(int(read_id), slow=slow) if read_id.isdigit() else (None, None)
                if wav:
                    self._send(200, 'audio/wav', wav, {'X-Speech-More': '1' if more else '0'})
                else:
                    self._json({'ok': False, 'error': error or 'böyle bir cevap yok'}, code=503 if error else 404)
            elif url.path == '/cue':
                name = urllib.parse.parse_qs(url.query).get('name', [''])[0]
                wav, error = bridge.cue_wav(name)
                if wav:
                    self._send(200, 'audio/wav', wav)
                else:
                    self._json({'ok': False, 'error': error or 'ses yok'}, code=503 if error else 404)
            elif url.path == '/last.jpg':
                with bridge.cond:
                    jpg = bridge.last_read_jpeg
                if jpg:
                    self._send(200, 'image/jpeg', jpg)
                else:
                    self.send_error(404)
            elif self.path == '/':
                page = (PAGE_FILE.read_text(encoding='utf-8')
                        .replace('__BRIDGE_TOKEN__', token)
                        .replace('__BRIDGE_PROFILE_SOURCE__', bridge.profile_source)
                        .replace('__BRIDGE_PROFILE__', bridge.profile))
                self._send(200, 'text/html; charset=utf-8', page.encode('utf-8'))
            elif self.path == '/status':
                self._json(bridge.status())
            elif self.path == '/faces':
                if bridge.faces is None:
                    self.send_error(404)
                else:
                    self._json({'people': bridge.faces.registry.names()})
            elif self.path == '/snap':
                with bridge.cond:
                    jpg = bridge.live_jpeg
                if jpg:
                    self._send(200, 'image/jpeg', jpg)
                else:
                    self.send_error(503)
            elif self.path == '/stream':
                self.send_response(200)
                self.send_header('Content-Type', 'multipart/x-mixed-replace; boundary=f')
                self.end_headers()
                seen = -1
                try:
                    while not bridge.stop.is_set():
                        with bridge.cond:
                            bridge.cond.wait_for(lambda: bridge.live_n != seen, timeout=5)
                            jpg, seen = bridge.live_jpeg, bridge.live_n
                        if jpg:
                            self.wfile.write(b'--f\r\nContent-Type: image/jpeg\r\nContent-Length: %d\r\n\r\n'
                                             % len(jpg) + jpg + b'\r\n')
                except (BrokenPipeError, ConnectionResetError):
                    pass
            else:
                self.send_error(404)

    class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
        daemon_threads = True

    srv = Server(('127.0.0.1', port), Handler)
    srv.token = token
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


_out_lock = threading.Lock()


def say(*parts):
    """Satırı tek parça yaz: cihaz satırları ve okuma sonuçları farklı iş parçacıklarından gelir."""
    with _out_lock:
        sys.stdout.write(' '.join(str(p) for p in parts) + '\n')
        sys.stdout.flush()


def print_result(r):
    tag = ' (otomatik)' if r.get('source') == 'auto' else (' (anlık)' if r.get('instant') else '')
    if r.get('error'):
        say(f"[{r.get('id', '-')}] {tag} HATA: {r['error']}")
        return
    if r.get('instant'):
        say(f"[{r.get('id', '-')}] {tag} {r.get('answer', '')} ({r.get('ocr_ms', 0)} ms)")
        return
    retry = f", {r['attempts']}. denemede" if r.get('attempts', 1) > 1 else ''
    say(f"[{r.get('id', '-')}] {tag} {r.get('answer', '')}\n"
        f"     kare {r.get('jpeg_bytes', 0)} B, okuma {r.get('ocr_ms')} ms, kamera+kablo {r.get('cable_ms')} ms, "
        f"cihaz onayı: {'evet' if r.get('acked') else 'HAYIR'}{retry}")


def _enrolled_names(faces, store):
    """Kayıtlı yüzlerin adları hiçbir aramaya girmesin: --faces kapalı olsa da kayıt dosyası okunur."""
    import face_registry  # noqa: E402  (standard library only; OpenCV is needed only for --faces)

    def names():
        try:
            registry = faces.registry if faces is not None else face_registry.FaceRegistry(
                store or face_registry.DEFAULT_STORE)
            return [p['name'] for p in registry.names()]
        except (OSError, ValueError, KeyError):
            return []
    return names


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--port', default='auto',
                    help='ESP32-CAM-MB seri aygıtı; auto: CH340 ya da ilk /dev/ttyUSB* (kablo çıkıp takılınca adı '
                         'değişebilir, köprü kartı yeniden bulur)')
    ap.add_argument('--baud', type=int, default=BAUD, help="sketch'teki REHBER_USB_BAUD ile aynı")
    ap.add_argument('--no-reset', action='store_true', help='açılışta kartı sıfırlama')
    ap.add_argument('--http', type=int, default=8090, help='yerel görüntüleyici portu (0 = kapalı)')
    ap.add_argument('--mode', default='smart', help='okuma kipi (services/ocr: smart, full, ...)')
    ap.add_argument('--profile', default=None,
                    help='kullanım profili: cocuk, yetiskin (standart, varsayılan), yasli (kıdemli), uzman; verilirse '
                         'sayfanın tarayıcıda hatırladığı profilin önüne geçer')
    ap.add_argument('--flash', default='auto', choices=('auto', 'on', 'off'),
                    help='ESP32-CAM GPIO4 çekim flaşı (kart #CAP bildirirse): auto yalnız canlı görüntü loşken, '
                         'on her okumada, off hiç; sürekli fener yakılmaz')
    ap.add_argument('--question', default='', help='isteğe bağlı soru (X-Question gibi)')
    ap.add_argument('--faces', action='store_true',
                    help='yüz tanımayı aç (yalnız sayfadan açık rızayla kaydedilen kişiler; varsayılan kapalı)')
    ap.add_argument('--faces-store', help='yüz kayıt dosyası (varsayılan ~/.local/share/rehber-yuz/kayitli.json)')
    ap.add_argument('--vlm', metavar='MODEL',
                    help=f'yazıyı Ollama\'daki görsel dil modeli okusun, yol tabelasını ve cismi söylesin (önerilen '
                         f'{VLM_DEFAULT}); Tesseract yalnız sayıları denetler')
    ap.add_argument('--vlm-url', default='http://127.0.0.1:11434', help='Ollama adresi')
    ap.add_argument('--no-enhance', action='store_true',
                    help='okuma karesini işleme (loş karede aydınlatma Tesseract için; ölçüm: eval_photo_enhance.py)')
    ap.add_argument('--no-voice', action='store_true',
                    help='sayfada cevabı bilekliğin sesiyle (yerel Piper) çalma; varsayılan: ses modeli varsa açık')
    ap.add_argument('--voice', default='auto', choices=['auto', 'natural', 'piper'],
                    help='natural: yerel Chatterbox ses sunucusu (chatterbox_voice.py --serve), olmazsa Piper; '
                         'auto: sunucu açıksa natural, değilse Piper; piper: yalnız Piper')
    ap.add_argument('--voice-url', default='http://127.0.0.1:8096', help='Chatterbox ses sunucusu')
    ap.add_argument('--stt', default='auto', metavar='auto|off|URL',
                    help='sözlü istekler (sayfada Konuş / S, eller serbest "Rehber ..."): auto yerel Whisper '
                         f'sunucusunu ({STT_URL_DEFAULT}) kullanır, açık değilse kendisi başlatır (stt_turkish.py); '
                         'off kapalı; URL başka bir stt_turkish.py --serve')
    ap.add_argument('--stt-model', default='small', help='Whisper modeli (.tools/whisper-models)')
    ap.add_argument('--stt-device', default='auto', choices=('auto', 'cuda', 'cpu'),
                    help='auto: GPU\'da 1 GB boş bellek varsa GPU (söz başına ≈0,1 sn), yoksa işlemci (≈1 sn)')
    ap.add_argument('--web', action='store_true',
                    help='--vlm ile: model yarım gördüğü ya da bağlam gereken şeyi isterse Wikipedia\'da arasın '
                         '(yalnız kısa sorgu metni gider; görüntü, kişi adı, adres, numara, ilaç gitmez; insanlı '
                         'deneylerde kapalı)')
    ap.add_argument('--desk', action='store_true',
                    help='bilgisayarı sesle kullan: "Ekranda ne var?", "Firefox\'u aç", "Kaydet\'e tıkla", "Şunu yaz: '
                         '...", çok adımlı görev "Dişçiden randevu al" (her eylem ayrı ayrı önce sorulur; ekran yalnız '
                         'yerel Gemma\'ya gider; varsayılan kapalı, insanlı deneylerde kapalı)')
    ap.add_argument('--memory-file', default=str(memory.BRIDGE_FILE),
                    help="hafıza dosyası (\"bunu hatırla: …\"; SQLite, 0600); '' = yalnız RAM "
                         "(TELEFONSUZ_AJAN.md §4.13)")
    ap.add_argument('--auto-memory', action='store_true',
                    help='kendiliğinden hafıza: 30 dk duran konuşmadan Gemma kullanıcının kendisi hakkında söylediği en '
                         'çok 3 kalıcı bilgiyi sormadan kaydeder (--vlm gerekir; varsayılan kapalı)')
    ap.add_argument('--connectors', default='', metavar='mail,calendar,contacts,weather',
                    help='bağlayıcılar (services/ocr/assistant_tools.py, §4.14): e-posta, takvim, kişiler, hava; '
                         'bağlantıyı kullanıcı kendisi kurar; gönderme / silme gibi işler önce sorulur')
    ap.add_argument('--settings-file', default=str(bridge_settings.DEFAULT_STORE),
                    help='cevap hızı ve kalıcı talimatların dosyası (yalnız bu dizüstünde, 0600); "" = bellekte')
    ap.add_argument('--server', help='REHBER sunucusu (https://...); verilmezse yerel Tesseract')
    ap.add_argument('--token-file', help='sunucu belirteci dosyası (komut satırına belirteç yazılmaz)')
    ap.add_argument('--save', help='okuma karelerini ve cevaplarını bu klasöre yaz')
    ap.add_argument('--once', action='store_true', help='bir okuma yap, sonucu yaz, çık')
    ap.add_argument('--auto', action='store_true', help='otomatik okuma açık başlasın (sayfadan da açılır)')
    ap.add_argument('--auto-still', type=float, default=2.5,
                    help='sabit sayılacak en büyük kareler arası hareket (80x60 ortalama mutlak fark, 0-255)')
    ap.add_argument('--auto-min-sharp', type=float, default=10.0,
                    help='otomatik okuma için en düşük netlik (640x480 Laplace varyansı)')
    ap.add_argument('--steady-wait', type=float, default=0.5,
                    help='elle okumada (Oku, Sor, Kim var?, Enter) önizleme sabit ve net olana dek en çok bu kadar '
                         'saniye bekle, sonra çek (0 = beklemeden çek); otomatik okuma beklemez')
    args = ap.parse_args(argv)
    if args.steady_wait < 0:
        ap.error('--steady-wait 0 ya da daha büyük olmalı')

    if args.server and args.vlm:
        ap.error('--server ile --vlm birlikte kullanılmaz')
    if args.web and not args.vlm:
        ap.error('--web yalnız --vlm ile çalışır')
    if args.vlm:
        enhance = None
        if not args.no_enhance:
            import functools
            import photo_enhance  # noqa: E402  (OpenCV)
            # 10 Dec 2026, seeds 40/41: brightening dim frames helps Tesseract; contrast and sharpening hurt it on
            # blurred frames, and any processing made Gemma read slightly worse -> Gemma reads the original.
            enhance = functools.partial(photo_enhance.enhance, clahe_clip=0, sharpen=0)
        reader = OllamaReader(model=args.vlm, url=args.vlm_url, mode=args.mode, question=args.question,
                              profile=bridge_tools.normalize_profile(args.profile),
                              enhance=enhance, enhance_vlm=False, enhance_ocr=True)
        try:
            reader.check()
            reader.warm_up()
        except RuntimeError as e:
            print(e, file=sys.stderr)
            return 2
        say(f'okuyucu: {args.vlm} (Ollama), sayıları Tesseract denetliyor')
    elif args.server:
        if not args.token_file:
            ap.error('--server için --token-file gerekir')
        token = Path(args.token_file).expanduser().read_text(encoding='utf-8').strip()
        reader = ServerReader(args.server, token, mode=args.mode, question=args.question)
    else:
        reader = LocalReader(mode=args.mode, question=args.question,
                             profile=bridge_tools.normalize_profile(args.profile))

    faces = None
    if args.faces:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import face_registry  # noqa: E402  (needs opencv-python-headless and .tools/face-models)
        try:
            engine = face_registry.FaceEngine()
        except (RuntimeError, ImportError) as e:
            print(f'yüz tanıma açılamadı: {e}', file=sys.stderr)
            return 2
        registry = face_registry.FaceRegistry(args.faces_store or face_registry.DEFAULT_STORE)
        faces = face_registry.FaceReader(engine, registry)
        say(f'yüz tanıma açık: {len(registry.names())} kayıtlı kişi ({registry.path})')

    if args.web:
        reader.web = web_lookup.WebLookup(blocked_names=_enrolled_names(faces, args.faces_store))
        say('internet araması açık: yalnız Gemma isterse, yalnız süzülmüş sorgu metni Wikipedia\'ya gider')

    dev = pick_port(args.port, serial_ports())
    if dev is None:
        print('kart bulunamadı: ESP32-CAM-MB USB\'ye takılı mı? (--port ile aygıtı verin)', file=sys.stderr)
        return 2
    port = open_serial(dev, args.baud, reset=not args.no_reset)
    bridge = Bridge(port, reader, save_dir=args.save,
                    log=(lambda *a: None) if args.once else say,
                    trigger=AutoTrigger(still=args.auto_still, min_sharp=args.auto_min_sharp), on_result=print_result,
                    faces=faces, steady_wait=args.steady_wait)
    bridge.auto = args.auto and not args.once   # --once: the one manual read only, nothing fires by itself
    if not args.once:   # a pulled and replugged cable: find the board again (its name may change), reset it, go on
        def reconnect():
            again = pick_port(bridge.link.get('port') or dev, serial_ports())
            if again is None:
                raise OSError('kart yok')
            return open_serial(again, args.baud, reset=not args.no_reset)
        bridge.reconnect = reconnect
    bridge.set_profile(args.profile or 'yetiskin', source='cli' if args.profile else 'default')
    bridge.flash_mode = args.flash   # used only after the board's #CAP line says flash=1
    bridge.settings = bridge_settings.Settings(args.settings_file or None)
    bridge.link_settings()
    s = bridge.settings.to_dict()
    say(f'cevap hızı: {s["speed_label"]}, {len(s["instructions"])} kalıcı talimat'
        + (f' ({args.settings_file})' if args.settings_file else ''))
    # §4.13-§4.14: the memory file, AutoMemory and the connector tools; Gemma through its own model line
    if args.memory_file:
        bridge.memories = memory.open_store(args.memory_file)
    say(f'hafıza: {bridge.memories.count(None)} bilgi' + (f' ({args.memory_file})' if args.memory_file else
                                                          ' (yalnız RAM)'))
    json_llm = gemma_json(reader.channel(timeout=30)) if callable(getattr(reader, 'channel', None)) else None
    if args.auto_memory:
        if json_llm is None:
            ap.error('--auto-memory yalnız --vlm ile çalışır')
        bridge.conversation.on_expire = memory.AutoMemory(bridge.memories, json_llm, enabled=True, log=say).on_expire
        say('kendiliğinden hafıza açık: konuşma 30 dk durunca kalıcı bilgiler sorulmadan kaydedilir')
    if args.connectors:
        bridge.router = make_router(args.connectors, llm=json_llm, log=say)
    if args.desk:
        # its own line to Gemma with a longer timeout (a big screenshot, maybe a cold model); a read does not cut it
        channel = reader.channel(timeout=30) if callable(getattr(reader, 'channel', None)) else None
        bridge.screen_channel = channel

        def describe(jpeg, prompt, schema):
            body = {'model': channel.model, 'prompt': prompt, 'images': [base64.b64encode(jpeg).decode('ascii')],
                    'stream': False, 'keep_alive': '30m', 'format': schema,
                    'options': {'temperature': 0, 'num_predict': 160}}
            return channel.generate(body).get('response') or ''
        bridge.desk = desk_control.DeskControl(describe=describe if channel is not None else None,
                                               instructions=bridge.settings.prompt_block)
        avail = bridge.desk.available()
        say('bilgisayar denetimi açık: her eylem önce sorulur'
            + ('' if avail['screenshot'] else '; ekran görüntüsü aracı yok (spectacle/grim)')
            + ('' if channel is not None else '; ekran tarifi için --vlm gerekir')
            + ('; masaüstünün erişilebilirlik desteği kapalı: düğme ve yazma için Sistem Ayarları > Erişilebilirlik'
               if avail.get('atspi_enabled') is False else ''))
    if not args.no_voice:
        piper = PiperVoice.find()
        cues = ROOT / '.tools' / 'tts-chatterbox' / 'cues'
        if args.voice != 'piper' and cues.is_dir() and any(cues.glob('*.wav')):
            bridge.cue_dir = cues
            say(f'bekleme sözleri: doğal ses ({cues})')
        natural = NaturalVoice(args.voice_url, piper) if args.voice != 'piper' else None
        # On an 8 GB GPU the natural voice (≈2,4 GB) and Gemma (≈4,8 GB) do not both fit: with the voice server
        # resident Gemma generated 30 instead of 172 tokens/s (11 Dec 2026). "auto" keeps Gemma fast.
        gpu_reader = bool(args.vlm)
        if natural is not None and args.voice == 'auto' and gpu_reader and natural.available():
            say('doğal ses sunucusu açık, ama okuyucu Gemma aynı GPU\'da: canlı cevaplar Piper ile '
                '(Gemma ≈5 kat yavaşlamasın). Zorlamak için --voice natural.')
            natural = None
        if natural is not None and (args.voice == 'natural' or natural.available()):
            bridge.speech = natural
            say(f'ses: Chatterbox (doğal Türkçe, {args.voice_url}); sunucu cevap vermezse '
                + (f'{Path(piper.model).name} (Piper)' if piper else 'ses yok'))
        else:
            bridge.speech = piper
            say('ses: ' + (f'{Path(piper.model).name} (Piper, yerel)' if piper else
                           f'yok ({PiperVoice.DEFAULT_MODEL.name} ya da piper bulunamadı); sayfada "Dinle" görünmez'))
    if bridge.speech is not None:
        bridge.warm_cues()
    if args.stt != 'off' and not args.once:
        url = STT_URL_DEFAULT if args.stt == 'auto' else args.stt
        bridge.stt = start_stt(url, model=args.stt_model, device=args.stt_device, log=say)
    threading.Thread(target=bridge.pump, daemon=True).start()
    bridge._write(b'CAP\n')   # discover board capabilities (flash / night / beacon / IO13 button) even with --no-reset

    # wait for the first preview frame: the board has booted and the camera runs
    with bridge.cond:
        if not bridge.cond.wait_for(lambda: bridge.live_n > 0, timeout=10):
            print('cihazdan önizleme gelmedi: RehberUsbRead yüklü mü, kablo/port doğru mu?', file=sys.stderr)
            return 2

    # The CAP above went out while the board was still booting (open_serial resets it): its bytes reach the sketch
    # as junk without a newline, and the first READ was glued to them ("#? unknown command", 8 s timeout, retry;
    # 11 Dec 2026). A bare newline ends that junk line now; CAP again in case the first one was lost.
    bridge.flush_board()
    # measures every preview frame: the page's sharpness bar, auto reads and the steady shutter of manual reads
    threading.Thread(target=bridge.auto_loop, daemon=True).start()
    if args.once:
        r = bridge.request_read()
        print_result(r)
        return 0 if not r.get('error') and r['acked'] else 1

    if args.http:
        serve_http(bridge, args.http)
        print(f'görüntü ve Oku düğmesi: http://127.0.0.1:{args.http}/', flush=True)
    print('Enter = oku' + (', k + Enter = kim var?' if faces else '') + ', Ctrl+C = çık'
          + (' (otomatik okuma açık)' if args.auto else ''), flush=True)
    try:
        for line in sys.stdin:
            who = faces is not None and line.strip().lower() in ('k', 'kim')
            print_result(bridge.request_read(kind='who' if who else 'text'))
        while True:   # stdin closed (background run): keep serving HTTP
            time.sleep(3600)
    except KeyboardInterrupt:
        pass
    finally:
        bridge.stop.set()
        proc = getattr(bridge.stt, 'process', None)
        if proc is not None and proc.poll() is None:   # the Whisper server this bridge started
            proc.terminate()
    return 0


if __name__ == '__main__':
    sys.exit(main())
