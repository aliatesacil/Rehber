#!/usr/bin/env python3
"""Deney A okuma sunucusu: bu dizüstünde tek komutla, yalnız 127.0.0.1'de üç sunucu örneği açar.

Docker, gunicorn, sudo ve PATH'te tesseract gerekmez. Bir süreçte üç örnek vardır, çünkü yolların koşulu farklıdır:

  yol1 (yalnız OCR)    model katmanı (REHBER_SCENE_ENABLED=0), karekod çözücü ve ikinci OCR okuması kapalı.
      Model: istek parametresi yetmez; model yerel olduğu için app.py `_local()` her isteği izinli sayar ve OCR yazı
      bulamayınca /v1/ask kendiliğinden modele sorar. Karekod açıkken SKT kutudaki koddan gelir, OCR çalışmaz.
      İkinci okuma açıkken sunucu, iki okumanın ayrıldığı değeri yanıttan SİLER; o yanıt artık tek okuma değildir ve
      tek okumanın hata oranını düşük gösterir (22 Aralık 2026'da bulundu).
      Üçü de protokolün "açık kaynak OCR motoru tek başına" tanımına uymaz.
  denetim              yol1 ile aynı, yalnız ikinci OCR okuması üründeki gibi açık. Yol 1'in okuduğu değeri ürünün
      modelsiz yolu söyler miydi sorusunun yanıtı buradan gelir (CSV: cevrimdisi_denetim).
  yol23 (Yol 2 ve 3)   yerel Gemma açık; /v1/describe karekod kullanmaz.

Model çalışmazsa (yol haritasının B planı) `--yollar 1` yalnız ilk iki örneği açar; Ollama aranmaz, yol23 açılmaz.
Yol 1 modeli hiç kullanmadığı için ölçüm aynıdır. Çalıştırıcıya da `--yollar 1` verilir.

Üç örnekte de kare önbelleği kapalıdır: aynı fotoğrafın ikinci sorusu önbellekten gelip süreyi kısaltmasın.
Kabuktaki REHBER_* değişkenleri kullanılmaz; ayar yalnız buradadır.

Yazdıkları (release/deney-a/, git dışı):
  sunucu.json            adresler ve sürüm bilgisi (Tesseract, model özeti, kod özeti); sunucu kapanınca silinir
  surum/sunucu-*.json    aynı bilginin kalıcı kopyası
  .sunucu-belirteci      erişim belirteci, izin 0600; ekrana yazılmaz, sunucu kapanınca silinir

Kullanım (sunucu açık kaldıkça bu terminal açık kalır; Ctrl+C kapatır):
  .tools/placement-python/bin/python scripts/tubitak/deney_a_sunucu.py --denetle
  .tools/placement-python/bin/python scripts/tubitak/deney_a_sunucu.py
  .tools/placement-python/bin/python scripts/tubitak/deney_a_sunucu.py --yollar 1     (model çalışmıyorsa)
"""
import argparse
import hmac
import json
import os
import re
import secrets
import shutil
import signal
import sys
import threading
import time
from pathlib import Path
from socketserver import ThreadingMixIn
from wsgiref.simple_server import WSGIRequestHandler, WSGIServer, make_server

sys.path.insert(0, str(Path(__file__).resolve().parent))
import deney_a_ortak as o  # noqa: E402

ILK_PORT = 8451
ROLLER = ('yol1', 'denetim', 'yol23')
YASAK_PORTLAR = (8090, 8443)     # masa köprüsü; servis belgesindeki HTTPS portu
EN_AZ_DISK = 300 * 1024 * 1024   # 270 fotoğraf + yanıtlar ≈ 50 MB; kalanı pay

ORTAK_AYAR = {
    'REHBER_WARMUP': '0', 'REHBER_MANAGE': '0', 'REHBER_AGENT_LLM': '0', 'REHBER_GLASS_VLM': '0',
    'REHBER_OLLAMA_URL': o.OLLAMA, 'REHBER_OLLAMA_MODEL': o.MODEL,
}


# ------------------------------------------------------------------ ortam denetimi

def ollama_bilgisi(model=o.MODEL):
    """{'surum', 'model', 'model_ozeti', 'nicemleme'}; Ollama kapalıysa ya da model yoksa DeneyHatasi."""
    try:
        _, _, v = o.istek(f'{o.OLLAMA}/api/version', zaman_asimi=5)
        kod, _, t = o.istek(f'{o.OLLAMA}/api/tags', zaman_asimi=10)
        surum, modeller = json.loads(v).get('version'), json.loads(t).get('models') or []
    except (o.AgHatasi, ValueError, AttributeError) as e:
        raise o.DeneyHatasi(f'Ollama yanıt vermiyor ({o.OLLAMA}): {e}. Başlatmak için ayrı terminalde: ollama serve'
                            ) from e
    for m in modeller:
        if m.get('name') == model:
            return {'surum': surum, 'model': model, 'model_ozeti': m.get('digest'),
                    'nicemleme': (m.get('details') or {}).get('quantization_level')}
    raise o.DeneyHatasi(f'Ollama açık ama {model} kurulu değil. Kurulu: '
                        f'{", ".join(str(m.get("name")) for m in modeller) or "yok"}')


def roller(yollar_):
    return ROLLER if '2' in yollar_ else tuple(r for r in ROLLER if r != 'yol23')


def denetle(yollar, yollar_='1,2,3'):
    """[(ad, tamam mı, açıklama)]"""
    sonuc = []

    def dene(ad, is_):
        try:
            sonuc.append((ad, True, is_()))
        except o.DeneyHatasi as e:
            sonuc.append((ad, False, str(e)))

    def pillow():
        try:
            import PIL
        except ImportError:
            raise o.DeneyHatasi(f'Pillow yok. Betiği {o.PYTHON} ile çalıştırın.') from None
        return f'Pillow {PIL.__version__}'

    def tess():
        b = o.tesseract_bilgisi(dict(os.environ))
        return f'{b["surum"]} ({", ".join(b["diller"])}) — {o.goster(b["yol"])}'

    def model():
        b = ollama_bilgisi()
        return f'{b["model"]} (özet {str(b["model_ozeti"])[:12]}), Ollama {b["surum"]}'

    def disk():
        yer = yollar.klasor
        while not yer.exists():
            yer = yer.parent
        bos = shutil.disk_usage(yer).free
        if bos < EN_AZ_DISK:
            raise o.DeneyHatasi(f'diskte yalnız {bos // 2**20} MB boş; en az {EN_AZ_DISK // 2**20} MB açın')
        return f'{bos / 2**30:.1f} GB boş'

    dene('Python/Pillow', pillow)
    dene('Tesseract', tess)
    if 'yol23' in roller(yollar_):
        dene('Ollama ve model', model)
    dene('Disk', disk)
    return sonuc


# ------------------------------------------------------------------ üç örnek

def _karekod_kapali(_goruntu):
    import qr
    raise qr.QrUnavailable()   # app._code_expiry bunu "çözücü kurulu değil" sayar ve OCR yoluna geçer


def ornek_kur(rol, belirtec):
    """gunicorn'un da açtığı `create_app()`; yalnız ayarı deneye göre. rol: ROLLER'den biri."""
    for ad in [a for a in os.environ if a.startswith('REHBER_')]:
        del os.environ[ad]
    os.environ.update(ORTAK_AYAR, REHBER_TOKEN=belirtec, REHBER_SCENE_ENABLED='1' if rol == 'yol23' else '0')
    if str(o.OCR_DIZINI) not in sys.path:
        sys.path.insert(0, str(o.OCR_DIZINI))
    import app
    uygulama = app.create_app()
    uygulama.engine.enable_cache = False
    if rol != 'yol23':
        uygulama.qr_decoder = _karekod_kapali
    if rol == 'yol1':
        uygulama.engine.offline_check = False    # öbür örneklerde üründeki değer kalır
    return uygulama


def durum(rol, uygulama):
    """Örneğin çalışan nesnesinden okunan ayar (belgeden değil)."""
    return {'rol': rol, 'model_acik': uygulama.engine.scene.status() == 'ok',
            'karekod_acik': uygulama.qr_decoder is not _karekod_kapali,
            'onbellek_acik': bool(uygulama.engine.enable_cache),
            'ikinci_okuma_acik': bool(uygulama.engine.offline_check)}


def bilgi_ucu(uygulama, rol, bilgi, belirtec):
    """`GET /deney-a/bilgi`: çalıştırıcı, konuştuğu sürecin kendisinden sürümü ve ayarı öğrenir."""
    beklenen = f'Bearer {belirtec}'.encode('ascii')

    def cagri(env, baslat):
        if env.get('PATH_INFO') != '/deney-a/bilgi':
            return uygulama(env, baslat)
        verilen = env.get('HTTP_AUTHORIZATION', '').encode('utf-8', 'replace')
        if not hmac.compare_digest(verilen, beklenen):
            kod, nesne = '401 Unauthorized', {'error': 'authorization'}
        else:
            kod, nesne = '200 OK', {**bilgi, 'ornek': durum(rol, uygulama)}
        govde = json.dumps(nesne, ensure_ascii=False).encode('utf-8')
        baslat(kod, [('Content-Type', 'application/json; charset=utf-8'), ('Content-Length', str(len(govde)))])
        return [govde]
    return cagri


class Sunucu(ThreadingMixIn, WSGIServer):
    daemon_threads = True


class Sessiz(WSGIRequestHandler):
    def log_message(self, *a):
        pass


def ac(port, uygulama):
    """127.0.0.1'de dinleyen sunucu. port=None: ILK_PORT'tan başlayarak ilk boş port."""
    adaylar = [port] if port is not None else [p for p in range(ILK_PORT, ILK_PORT + 200) if p not in YASAK_PORTLAR]
    for p in adaylar:
        try:
            return make_server('127.0.0.1', p, uygulama, server_class=Sunucu, handler_class=Sessiz)
        except OSError as e:
            hata = e
    raise o.DeneyHatasi(f'Port açılamadı ({adaylar[0]}): {hata.strerror}')


def calisan_sunucu(yollar):
    """Bu klasörün sunucusu zaten yanıt veriyorsa bilgisi, yoksa None."""
    b = o.json_oku(yollar.sunucu)
    if not b:
        return None
    try:
        kod, _, _ = o.istek(f'{b["adresler"]["yol1"]}/health', zaman_asimi=3)
    except (o.AgHatasi, o.DeneyHatasi, KeyError, TypeError):
        return None
    return b if kod == 200 else None


def baslat(yollar, port=None, yollar_='1,2,3'):
    """Sunucuları açar, gerçek istekle sınar, bilgi dosyalarını yazar. ([sunucular], bilgi) döndürür."""
    tess = o.tesseract_bilgisi(os.environ)   # PATH / LD_LIBRARY_PATH / TESSDATA_PREFIX bu sürece yazılır
    acilacak = roller(yollar_)
    ollama = ollama_bilgisi() if 'yol23' in acilacak else None
    kod, dosyalar = o.kod_ozeti()
    git = o.git_surumu()
    belirtec = secrets.token_urlsafe(32)
    ornekler = {rol: ornek_kur(rol, belirtec) for rol in acilacak}
    os.environ.pop('REHBER_TOKEN', None)     # alt süreçlere (tesseract) geçmesin
    if o.kod_ozeti()[0] != kod:
        raise o.DeneyHatasi('services/ocr sunucu açılırken değişti; yeniden başlatın.')
    bilgi = {
        'baslangic': o.simdi(), 'surec': os.getpid(), 'surum': o.surum_metni(git, kod), 'git': git, 'kod_ozeti': kod,
        'tesseract': tess, 'ollama': ollama, 'python': sys.version.split()[0],
        'ayar': {'yol1': 'model kapalı, karekod kapalı, ikinci OCR okuması kapalı, kare önbelleği kapalı',
                 'denetim': 'model kapalı, karekod kapalı, ikinci OCR okuması açık, kare önbelleği kapalı',
                 'yol23': 'yerel model açık, kare önbelleği kapalı'},
    }
    bilgi['ayar'] = {rol: bilgi['ayar'][rol] for rol in acilacak}
    sunucular = []
    for i, rol in enumerate(acilacak):
        srv = ac(None if port is None else port + i, bilgi_ucu(ornekler[rol], rol, bilgi, belirtec))
        sunucular.append(srv)
        threading.Thread(target=srv.serve_forever, daemon=True, name=rol).start()
    adresler = dict(zip(acilacak, (f'http://127.0.0.1:{s.server_address[1]}' for s in sunucular)))
    bilgi['adresler'] = adresler
    try:
        kare = o.sinama_karesi()
        print('Yol 1 sınanıyor (yalnız Tesseract) …', flush=True)
        o.yol1_sina(adresler['yol1'], belirtec, kare)
        o.yol1_sina(adresler['denetim'], belirtec, kare, denetim=True)
        if 'yol23' in acilacak:
            print('Yol 2/3 sınanıyor (model belleğe yükleniyor, ilk sefer yarım dakika sürebilir) …', flush=True)
            bilgi['sinama_model_suresi_s'] = round(o.yol23_sina(adresler['yol23'], belirtec, kare=kare), 2)
    except (o.DeneyHatasi, o.AgHatasi):
        for s in sunucular:
            s.shutdown()
            s.server_close()
        raise
    o.atomik_yaz(yollar.belirtec, belirtec + '\n', 0o600)
    o.json_yaz(yollar.klasor / 'surum' / f'sunucu-{re.sub(r"[^0-9T]", "", bilgi["baslangic"][:19])}.json',
               {**bilgi, 'kod_dosyalari': dosyalar})
    o.json_yaz(yollar.sunucu, bilgi)
    return sunucular, bilgi


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0], epilog=__doc__.split('\n', 1)[1],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--denetle', action='store_true', help='yalnız ortamı sınar; sunucu açmaz, model yüklemez')
    ap.add_argument('--klasor', help='çalışma klasörü (varsayılan release/deney-a)')
    ap.add_argument('--port', type=int, help=f'ilk port; öbür iki sunucu sonrakileri alır (varsayılan: {ILK_PORT} ve '
                                             'sonrasındaki boş portlar)')
    ap.add_argument('--yollar', default='1,2,3', choices=['1', '1,2,3'],
                    help='1: model çalışmıyorsa yalnız yazı tanıma yolu (Ollama gerekmez)')
    a = ap.parse_args(argv)
    yollar = o.Yollar(a.klasor)
    if a.port is not None and (not 1024 <= a.port <= 65533 or set(range(a.port, a.port + 3)) & set(YASAK_PORTLAR)):
        ap.error(f'port 1024–65533 arasında olmalı; {" ve ".join(map(str, YASAK_PORTLAR))} kullanılamaz')
    sonuc = denetle(yollar, a.yollar)
    for ad, tamam, aciklama in sonuc:
        print(f'[{"tamam" if tamam else "SORUN"}] {ad}: {aciklama}')
    if not all(t for _, t, _ in sonuc):
        print('Ortam hazır değil; yukarıdaki SORUN satırlarını giderin.')
        if [ad for ad, t, _ in sonuc if not t] == ['Ollama ve model']:
            print('Model hiç çalışmıyorsa yalnız Yol 1 ölçülebilir: aynı komuta --yollar 1 ekleyin.')
        return 1
    if a.denetle:
        print('Ortam hazır. Sunucuyu açmak için aynı komutu --denetle olmadan çalıştırın.')
        return 0
    acik = calisan_sunucu(yollar)
    if acik:
        print(f'Sunucu zaten açık ({acik["adresler"]["yol1"]}, süreç {acik["surec"]}). İkincisi açılmadı.')
        return 1
    dur = threading.Event()
    for s in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        signal.signal(s, lambda *_: dur.set())
    try:
        sunucular, bilgi = baslat(yollar, a.port, a.yollar)
    except (o.DeneyHatasi, o.AgHatasi) as e:
        print(f'HATA: {e}')
        return 1
    modelli = 'yol23' in bilgi['adresler']
    print(f'HAZIR. Yol 1: {bilgi["adresler"]["yol1"]}   '
          + (f'Yol 2/3: {bilgi["adresler"]["yol23"]}\n' if modelli else
             'Yol 2/3 AÇILMADI; okuma komutuna da --yollar 1 ekleyin.\n')
          + f'Sürüm: {bilgi["surum"]} · Tesseract {bilgi["tesseract"]["surum"]} · '
          + (f'{o.MODEL} (sınama {bilgi["sinama_model_suresi_s"]} s)\n' if modelli else 'model yok\n') +
          f'Bilgi: {o.goster(yollar.sunucu)}. Bu pencereyi kapatmayın; bitince Ctrl+C.', flush=True)
    while not dur.is_set():
        dur.wait(1.0)
    print('\nKapatılıyor …')
    for s in sunucular:
        s.shutdown()
        s.server_close()
    if (o.json_oku(yollar.sunucu) or {}).get('surec') == os.getpid():
        yollar.sunucu.unlink(missing_ok=True)
        yollar.belirtec.unlink(missing_ok=True)
    time.sleep(0.1)
    return 0


if __name__ == '__main__':
    sys.exit(main())
