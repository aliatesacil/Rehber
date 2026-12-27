"""Deney A betiklerinin ortak parçaları (komut değildir; deney_a_*.py dosyaları içe aktarır).

- klasör düzeni (release/deney-a/ ya da --klasor ile verilen prova klasörü) ve CSV okuma/yazma,
- .tools/ocr-debs Tesseract'ının bulunması ve services/ocr içerik özeti,
- yalnız bu bilgisayara (127.0.0.1) giden küçük HTTP istemcisi: vekil sunucu (proxy) kullanmaz, yönlendirme izlemez,
- fotolar.csv + foto/ denetimi (deney_a_hazirla.py denetle ile deney_a_calistir.py aynı kuralı kullanır).
"""
import csv
import datetime
import fcntl
import hashlib
import http.client
import io
import ipaddress
import json
import os
import re
import shutil
import subprocess
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OCR_DIZINI = ROOT / 'services/ocr'
KLASOR = ROOT / 'release/deney-a'
SABLON_CSV = ROOT / 'docs/tubitak-2204a/veri/deney_a_okumalar.csv'
IZLENEN_ALTIN = ROOT / 'docs/tubitak-2204a/veri/deney_a_altin.csv'
PYTHON = '.tools/placement-python/bin/python'

MODEL = 'gemma4:e4b-it-q4_K_M'
OLLAMA = 'http://127.0.0.1:11434'
FOTO_BOYUT = (1600, 1200)        # 1. prototip ve RehberUsbRead okuma karesi: UXGA, JPEG kalitesi 12
MESAFE_CM = '15'
ISIKLAR = ('50', '300', '1000')
ACILAR = ('0', '20', '40')
ISIK_PAYI = 0.20                 # protokol A.5: kabul aralığı hedefin ±%20'si
FOTO_SUTUNLARI = ['foto_id', 'dosya', 'urun_id', 'isik_hedef_lx', 'isik_lx', 'aci_derece', 'mesafe_cm']
FOTO_EK_SUTUNLARI = ['cekim_zamani', 'kenar_px', 'cekim_notu']
ALTIN_SUTUNLARI = ['urun_id', 'kategori', 'deger_id', 'deger_turu', 'altin_deger']
KATEGORILER = ('ilac', 'gida', 'raf')
TURLER = ('doz', 'skt', 'fiyat')
KIM_RE = re.compile(r'(?:Ö[1-9]|D)')


class DeneyHatasi(Exception):
    """Öğrenciye olduğu gibi gösterilecek, ne yapılacağını söyleyen Türkçe hata."""


# ------------------------------------------------------------------ klasör ve dosya

class Yollar:
    """Bir çalışma klasöründeki dosyalar. Varsayılan release/deney-a (git dışı)."""

    def __init__(self, klasor=None):
        self.klasor = Path(klasor or KLASOR).resolve()
        self.asil = self.klasor == KLASOR.resolve()
        self.fotolar = self.klasor / 'fotolar.csv'
        self.altin = self.klasor / 'altin.csv'
        self.altin_kilit = self.klasor / 'altin_kilit.json'
        self.foto = self.klasor / 'foto'
        self.yanitlar = self.klasor / 'yanitlar'
        self.kura = self.klasor / 'kura.json'
        self.netlik = self.klasor / 'netlik.json'
        self.kor = self.klasor / 'kor_degerlendirme.csv'
        self.kor_anahtar = self.klasor / 'kor_anahtar.json'
        self.sunucu = self.klasor / 'sunucu.json'
        self.belirtec = self.klasor / '.sunucu-belirteci'
        # Prova klasörünün satırları hiçbir zaman docs/…/veri/ altına gitmez.
        self.okumalar = SABLON_CSV if self.asil else self.klasor / 'okumalar.csv'


def simdi():
    return datetime.datetime.now().astimezone().isoformat(timespec='seconds')


def goster(yol):
    """Depo içindeki yolu kısa yaz."""
    try:
        return str(Path(yol).resolve().relative_to(ROOT))
    except ValueError:
        return str(yol)


def ozet(veri):
    return hashlib.sha256(veri).hexdigest()


def dosya_ozeti(yol):
    return ozet(Path(yol).read_bytes())


def atomik_yaz(yol, veri, izin=0o644):
    """Önce geçici dosya, sonra yeniden adlandırma: elektrik/disk hatasında yarım dosya kalmaz."""
    yol = Path(yol)
    yol.parent.mkdir(parents=True, exist_ok=True)
    gecici = yol.with_name(f'.{yol.name}.{os.getpid()}.tmp')
    if isinstance(veri, str):
        veri = veri.encode('utf-8')
    try:
        fd = os.open(gecici, os.O_WRONLY | os.O_CREAT | os.O_EXCL, izin)
        with os.fdopen(fd, 'wb') as f:
            f.write(veri)
            f.flush()
            os.fsync(f.fileno())
        os.replace(gecici, yol)
    except BaseException:
        gecici.unlink(missing_ok=True)
        raise


def disk_hatasi(e):
    """OSError'un öğrenciye söylenecek hâli."""
    return (f'HATA: dosyaya yazılamadı ({e.filename or "disk"}: {e.strerror}). Yer açıp aynı komutu yeniden çalıştırın; '
            'önceki kayıtlar yerinde.')


def json_yaz(yol, nesne, izin=0o644):
    atomik_yaz(yol, json.dumps(nesne, ensure_ascii=False, indent=2) + '\n', izin)


def json_oku(yol):
    try:
        return json.loads(Path(yol).read_text(encoding='utf-8'))
    except FileNotFoundError:
        return None
    except (ValueError, OSError) as e:
        raise DeneyHatasi(f'{goster(yol)} okunamadı ({type(e).__name__}).') from e


def csv_satirlari(yol, gerekli):
    """Başlık + sözlük satırları. ',' ve ';' ayırıcı, BOM ve '#' notları kabul edilir."""
    yol = Path(yol)
    try:
        metin = yol.read_text(encoding='utf-8-sig')
    except FileNotFoundError:
        raise DeneyHatasi(f'{goster(yol)} yok.') from None
    except UnicodeDecodeError:
        raise DeneyHatasi(f'{goster(yol)} UTF-8 değil; dosyayı "Unicode (UTF-8)" olarak yeniden kaydedin.') from None
    satirlar = [s for s in metin.splitlines() if s.strip() and not s.lstrip().startswith('#')]
    if not satirlar:
        raise DeneyHatasi(f'{goster(yol)} boş: başlık satırı yok.')
    ayirici = ';' if satirlar[0].count(';') > satirlar[0].count(',') else ','
    okur = csv.DictReader(satirlar, delimiter=ayirici)
    okur.fieldnames = [(s or '').strip() for s in okur.fieldnames]
    eksik = [s for s in gerekli if s not in okur.fieldnames]
    if eksik:
        raise DeneyHatasi(f'{goster(yol)}: eksik sütun(lar): {", ".join(eksik)}')
    kayitlar = []
    for ham in okur:
        if None in ham:
            raise DeneyHatasi(f'{goster(yol)}: fazla sütunlu satır: {ham.get(gerekli[0])!r}. '
                              'Ondalık sayıda virgül yerine nokta kullanın.')
        kayit = {k: (v or '').strip() for k, v in ham.items()}
        if any(kayit.values()):
            kayitlar.append(kayit)
    return list(okur.fieldnames), kayitlar


def csv_metni(sutunlar, kayitlar, baslik=True):
    tampon = io.StringIO()
    y = csv.DictWriter(tampon, fieldnames=sutunlar, extrasaction='ignore', lineterminator='\n')
    if baslik:
        y.writeheader()
    for k in kayitlar:
        # Tek satırlık hücre: satır sonu, yarım kalan satırın onarımını belirsizleştirirdi.
        y.writerow({s: ' '.join(str(k.get(s, '')).split()) for s in sutunlar})
    return tampon.getvalue()


def tablo_kilidi(yol):
    """Okuma tablosunu bu süreç için kilitler (kapatınca açılır); başka bir betikte açıksa DeneyHatasi."""
    yol = Path(yol)
    kilit = open(yol.with_name(f'.{yol.name}.kilit'), 'a')
    try:
        fcntl.flock(kilit, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        kilit.close()
        raise DeneyHatasi(f'{goster(yol)} başka bir çalıştırıcıda açık. Aynı anda iki tane çalıştırmayın.') from None
    return kilit


def sayi(metin):
    """'310', '4,3' -> float; boş ya da sayı değilse None."""
    try:
        d = float(str(metin).strip().replace(',', '.'))
    except ValueError:
        return None
    return d if d == d and abs(d) != float('inf') else None


# ------------------------------------------------------------------ Tesseract, kod özeti

def tesseract_ortami(ortam):
    """`ortam` sözlüğüne Tesseract'ı ekler ve yolunu döndürür: önce sistemdeki, yoksa .tools/ocr-debs."""
    yol = shutil.which('tesseract', path=ortam.get('PATH', ''))
    if yol:
        return yol
    kok = ROOT / '.tools/ocr-debs/root'
    ikili = kok / 'usr/bin/tesseract'
    veri = next(iter(sorted((kok / 'usr/share/tesseract-ocr').glob('*/tessdata'))), None)
    if not ikili.exists() or veri is None:
        raise DeneyHatasi('Tesseract bulunamadı: ne sistemde ne de .tools/ocr-debs içinde var (docs/TOOLS.md).')
    ortam['PATH'] = f'{ikili.parent}{os.pathsep}{ortam.get("PATH", "")}'
    ortam['LD_LIBRARY_PATH'] = os.pathsep.join(
        p for p in (str(kok / 'usr/lib/x86_64-linux-gnu'), ortam.get('LD_LIBRARY_PATH', '')) if p)
    ortam['TESSDATA_PREFIX'] = str(veri)
    return str(ikili)


def tesseract_bilgisi(ortam):
    """{'yol', 'surum', 'diller', 'dil_ozetleri'}; tur + eng yoksa DeneyHatasi."""
    yol = tesseract_ortami(ortam)

    def kos(*arg):
        try:
            r = subprocess.run([yol, *arg], capture_output=True, text=True, timeout=20, env=ortam, check=True)
        except (OSError, subprocess.SubprocessError) as e:
            raise DeneyHatasi(f'Tesseract çalışmıyor ({yol}): {type(e).__name__}') from e
        return (r.stdout or r.stderr).strip().splitlines()
    surum = kos('--version')[0].replace('tesseract', '').strip()
    satirlar = kos('--list-langs')
    diller = [s.strip() for s in satirlar[1:] if s.strip()]
    eksik = [d for d in ('tur', 'eng') if d not in diller]
    if eksik:
        raise DeneyHatasi(f'Tesseract dil paketi eksik: {", ".join(eksik)}')
    yer = re.search(r'"([^"]+)"', satirlar[0])
    ozetler = {}
    if yer:
        for d in ('tur', 'eng'):
            p = Path(yer.group(1)) / f'{d}.traineddata'
            if p.exists():
                ozetler[d] = dosya_ozeti(p)
    return {'yol': yol, 'surum': surum, 'diller': diller, 'dil_ozetleri': ozetler}


def kod_ozeti(dizin=OCR_DIZINI):
    """services/ocr altındaki bütün .py dosyalarının içerik özeti (commit'ten bağımsız izlenebilirlik).

    Aynı sayı elle: cd services/ocr && find . -name '*.py' -not -path '*/__pycache__/*' | sed 's|^\\./||' \\
        | LC_ALL=C sort | xargs sha256sum | sha256sum
    """
    dizin = Path(dizin)
    adlar = sorted((p.relative_to(dizin).as_posix() for p in dizin.rglob('*.py') if '__pycache__' not in p.parts),
                   key=lambda s: s.encode('utf-8'))
    dosyalar = {ad: dosya_ozeti(dizin / ad) for ad in adlar}
    toplam = ozet(''.join(f'{h}  {ad}\n' for ad, h in dosyalar.items()).encode('utf-8'))
    return toplam, dosyalar


def git_surumu():
    """'7631c7a1' ya da services/ocr commit'siz değişiklik taşıyorsa '7631c7a1+değişik'; git yoksa 'git-yok'."""
    try:
        rev = subprocess.run(['git', '-C', str(ROOT), 'rev-parse', '--short', 'HEAD'], capture_output=True, text=True,
                             check=True, timeout=20).stdout.strip()
        kirli = subprocess.run(['git', '-C', str(ROOT), 'status', '--porcelain', '--', 'services/ocr'],
                               capture_output=True, text=True, check=True, timeout=60).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return 'git-yok'
    return rev + ('+değişik' if kirli else '')


def surum_metni(git, kod):
    return f'{git} ocr:{kod[:12]}'


def ayni_kod(surum1, surum2):
    """İki sürüm metni aynı services/ocr içeriğini mi gösteriyor? Git kodu sayılmaz: belge commit'i okumayı durdurmamalı."""
    return bool(surum1 and surum2) and surum1.split()[-1] == surum2.split()[-1]


# ------------------------------------------------------------------ yalnız bu bilgisayara HTTP

def yerel_adres(url):
    """(host, port); yalnız http://127.0.0.1:<port> gibi geri döngü adresi. Başka her şey DeneyHatasi.

    http şifresizdir: fotoğraf ve belirteç yalnız bu bilgisayarın içinde kaldığı için kabul edilir. 'localhost' adı
    hosts dosyasından başka yere çözülebildiğinden 127.0.0.1'e çevrilir."""
    p = urllib.parse.urlsplit(str(url))
    host = p.hostname or ''
    if host == 'localhost':
        host = '127.0.0.1'
    try:
        yerel = ipaddress.ip_address(host).is_loopback
        port = p.port
    except ValueError:
        yerel, port = False, None
    if p.scheme != 'http' or not yerel or p.username or not port:
        raise DeneyHatasi(f'Adres kabul edilmedi: {url}. Yalnız bu bilgisayar (http://127.0.0.1:<port>) kullanılır; '
                          'fotoğraf ve belirteç ağa gönderilmez.')
    return host, port


class AgHatasi(Exception):
    """Yanıt alınamadı (bağlantı yok, koptu, zaman aşımı, yarım yanıt). Ölçüm sonucu değildir."""


def istek(url, yontem='GET', govde=None, basliklar=None, zaman_asimi=30.0):
    """(durum kodu, {başlık: değer}, gövde). Ağ sorunlarının hepsi, yanıt okunurken gelenler dahil, AgHatasi olur."""
    host, port = yerel_adres(url)
    p = urllib.parse.urlsplit(url)
    yol = (p.path or '/') + (f'?{p.query}' if p.query else '')
    b = http.client.HTTPConnection(host, port, timeout=zaman_asimi)   # http.client: vekil yok, yönlendirme izlenmez
    try:
        b.request(yontem, yol, body=govde, headers=basliklar or {})
        yanit = b.getresponse()
        veri = yanit.read()
        return yanit.status, dict(yanit.getheaders()), veri
    except TimeoutError as e:
        raise AgHatasi(f'zaman aşımı ({zaman_asimi:.0f} s)') from e
    except http.client.HTTPException as e:
        raise AgHatasi(f'yanıt yarım kaldı ({type(e).__name__})') from e
    except OSError as e:
        raise AgHatasi(f'{type(e).__name__}: {e.strerror or e}') from e
    finally:
        b.close()


# ------------------------------------------------------------------ fotolar.csv denetimi

def deger_kodu(urun, tur):
    """U01-skt. Koda sıra değil tür yazılır: bir değer sonradan "yok" olunca öbürünün kodu değişmez."""
    return f'{urun}-{tur}'


def altin_uyusmazligi(kayitlar, altin, disi=None):
    """{urun_id: ilk neden}: okuma tablosundaki satırı bugünkü altın değer listesine uymayan ürünler.

    Satır altın değeri kopya olarak taşır; liste okumadan sonra değişirse satır eski değerle kalır ve kör karar ile
    analiz ona göre çıkardı. `disi`: kapsam_disi() sonucu."""
    degerler, sonuc = {v['deger_id']: v for vs in altin.values() for v in vs}, {}
    for k in kayitlar:
        v, urun = degerler.get(k['deger_id']), k['urun_id']
        fark = [s for s in ALTIN_SUTUNLARI if v and k[s] != v[s]]
        var = {d['deger_turu'] for d in altin.get(urun, [])} | (disi or {}).get(urun, set())
        fazla = [t for t in TURLER if t in var and f'|{t}=' in '|' + k.get('urunde_olmayan', '')]
        if not v:
            sonuc.setdefault(urun, f'{k["deger_id"]} altın listede yok')
        elif fark:
            sonuc.setdefault(urun, f'{k["deger_id"]}: {fark[0]} tabloda "{k[fark[0]]}", altın listede "{v[fark[0]]}"')
        elif fazla:
            sonuc.setdefault(urun, f'{k["deger_id"]}: urunde_olmayan sütununda {fazla[0]} var, altın listeye göre üründe bulunuyor')
    return sonuc


ALTIN_DEGISTI = ('Altın değer okumadan sonra değişmiş. "deney_a_hazirla.py altin --yeniden-kilitle NEDEN" bu ürünlerin satırlarını '
                 'yedekleyip tablodan çıkarır; ardından deney_a_calistir.py onları ham yanıtlardan yeniden yazar. Altın değer '
                 'aynıysa tablo Excel ya da LibreOffice\'te kaydedilmiştir: kopyasını alın, başlık dışındaki satırları silin, '
                 'deney_a_calistir.py ile yeniden yazdırın.')


def tablo_sorunlari(kayitlar, fotolar, altin, disi):
    """Okuma tablosunun satırları bugünkü fotolar.csv ve altın listeyle aynı mı? Sorun satırları; sonuncusu ne yapılacağı."""
    foto, sorunlar = {f['foto_id']: f for f in fotolar}, {}
    for k in kayitlar:
        f = foto.get(k['foto_id'])
        fark = [s for s in FOTO_SUTUNLARI if f and s in k and k[s] != f[s]]
        if not f:
            sorunlar.setdefault(k['foto_id'], f'{k["foto_id"]} fotolar.csv içinde yok')
        elif fark:
            sorunlar.setdefault(k['foto_id'], f'{k["foto_id"]}: {fark[0]} tabloda "{k[fark[0]]}", fotolar.csv içinde "{f[fark[0]]}"')
    if sorunlar:
        return [*sorunlar.values(), 'fotolar.csv okumadan sonra değişmiş: eski hâline döndürün. Düzeltme gerçekten gerekiyorsa '
                'nedenini günlüğe yazın ve o fotoğrafın satırlarını okuma tablosundan düz metin düzenleyiciyle silin; '
                'deney_a_calistir.py onları ham yanıtlardan yeniden yazar.']
    uymayan = altin_uyusmazligi(kayitlar, altin, disi)
    return [*uymayan.values(), ALTIN_DEGISTI] if uymayan else []


def altin_oku(yol):
    """{urun_id: [altın değer satırı]}; biçim ve tekrar denetimiyle."""
    _, kayitlar = csv_satirlari(yol, ALTIN_SUTUNLARI)
    if not kayitlar:
        raise DeneyHatasi(f'{goster(yol)}: altın değer satırı yok.')
    urunler, gorulen, turler = {}, set(), set()
    for a in kayitlar:
        bos = [s for s in ALTIN_SUTUNLARI if not a[s]]
        if bos:
            raise DeneyHatasi(f'{goster(yol)}: {a["urun_id"] or "?"} {a["deger_id"]}: boş hücre ({", ".join(bos)})')
        if a['deger_turu'] not in TURLER:
            raise DeneyHatasi(f'{goster(yol)}: bilinmeyen deger_turu "{a["deger_turu"]}" (doz | skt | fiyat)')
        if a['deger_id'] != deger_kodu(a['urun_id'], a['deger_turu']):
            raise DeneyHatasi(f'{goster(yol)}: {a["deger_id"]}: deger_id {deger_kodu(a["urun_id"], a["deger_turu"])} olmalı. '
                              'Listeyi elle yazmayın: deney_a_hazirla.py altin')
        if a['deger_id'] in gorulen:
            raise DeneyHatasi(f'{goster(yol)}: {a["deger_id"]} iki kez var')
        if (a['urun_id'], a['deger_turu']) in turler:
            raise DeneyHatasi(f'{goster(yol)}: {a["urun_id"]} için iki "{a["deger_turu"]}" satırı var. Sunucu her tür '
                              'için tek değer verir; hangisinin ölçüleceğini çekimden önce seçin.')
        gorulen.add(a['deger_id'])
        turler.add((a['urun_id'], a['deger_turu']))
        urunler.setdefault(a['urun_id'], []).append(a)
    return urunler


def foto_yolu(yollar, foto):
    p = Path(foto['dosya'])
    return p if p.is_absolute() else yollar.klasor / p


def isik_sorunu(hedef, olculen):
    """Ölçülen ışık kabul aralığı dışındaysa Türkçe açıklama, yoksa None."""
    h, o = sayi(hedef), sayi(olculen)
    if h is None or h <= 0:
        return f'hedef ışık geçersiz: {hedef!r}'
    if o is None:
        return 'lüks yazılmamış' if not str(olculen).strip() else f'lüks sayı değil: {olculen!r}'
    alt, ust = h * (1 - ISIK_PAYI), h * (1 + ISIK_PAYI)
    if not alt - 1e-9 <= o <= ust + 1e-9:
        return f'ışık aralık dışı: {o:g} lx (hedef {h:g}; kabul {alt:g}–{ust:g})'
    return None


def jpeg_sorunu(veri, boyut=FOTO_BOYUT):
    from PIL import Image, UnidentifiedImageError
    try:
        with Image.open(io.BytesIO(veri)) as im:
            if im.format != 'JPEG':
                return f'JPEG değil ({im.format})'
            if im.size != boyut:
                return f'boyut {im.width}×{im.height}, beklenen {boyut[0]}×{boyut[1]}'
            im.load()
    except (UnidentifiedImageError, OSError, ValueError):
        return 'bozuk ya da yarım JPEG'
    return None


def cekilmemis(yollar, fotolar):
    """Kurada olup hiç çekilmemiş kareler: ne dosyası ne lüksü var. Biri varsa kare çekilmiş, sonra bozulmuştur."""
    return {f['foto_id'] for f in fotolar if not f['isik_lx'] and not (f['dosya'] and foto_yolu(yollar, f).is_file())}


def foto_denetle(yollar, fotolar, altin=None, atla=frozenset()):
    """Sorun listesi ve {foto_id: sha256}. Her sorun, okumadan önce yeniden çekimle/yazımla giderilebilir."""
    sorunlar, ozetler, sahibi, idler, kosullar = [], {}, {}, set(), {}
    for f in fotolar:
        fid = f['foto_id']
        if not re.fullmatch(r'F\d{3}', fid):
            sorunlar.append(f'{fid or "?"}: foto_id F001 biçiminde olmalı')
        if fid in idler:
            sorunlar.append(f'{fid}: iki kez var')
        idler.add(fid)
        kosul = (f['urun_id'], f['isik_hedef_lx'], f['aci_derece'])
        if kosul in kosullar:
            sorunlar.append(f'{fid}: {kosullar[kosul]} ile aynı ürün/ışık/açı')
        kosullar.setdefault(kosul, fid)
        for s in ('urun_id', 'aci_derece', 'mesafe_cm'):
            if not f[s]:
                sorunlar.append(f'{fid}: {s} boş')
        if altin is not None and f['urun_id'] and f['urun_id'] not in altin:
            sorunlar.append(f'{fid}: {f["urun_id"]} altin.csv içinde yok')
        if fid in atla:
            continue
        p = foto_yolu(yollar, f) if f['dosya'] else None
        if p is None or not p.is_file():
            sorunlar.append(f'{fid}: fotoğraf yok ({f["dosya"] or "dosya adı boş"})')
            continue
        veri = p.read_bytes()
        s = jpeg_sorunu(veri)
        if s:
            sorunlar.append(f'{fid}: {s}')
        s = isik_sorunu(f['isik_hedef_lx'], f['isik_lx'])
        if s:
            sorunlar.append(f'{fid}: {s}')
        h = ozetler[fid] = ozet(veri)
        if h in sahibi:
            sorunlar.append(f'{fid}: {sahibi[h]} ile birebir aynı dosya (biri yanlış kaydedilmiş)')
        sahibi.setdefault(h, fid)
    kura = json_oku(yollar.kura)
    if kura:
        eksik = sorted(set(kura['foto_idler']) - idler)
        fazla = sorted(idler - set(kura['foto_idler']))
        if eksik:
            sorunlar.append(f'fotolar.csv içinden silinmiş satırlar: {", ".join(eksik[:10])}'
                            + (' …' if len(eksik) > 10 else ''))
        if fazla:
            sorunlar.append(f'kurada olmayan satırlar: {", ".join(fazla[:10])}' + (' …' if len(fazla) > 10 else ''))
    if altin is not None:
        for u in sorted(set(altin) - {f['urun_id'] for f in fotolar}):
            sorunlar.append(f'{u}: altin.csv içinde var ama hiç fotoğrafı yok')
    return sorunlar, ozetler


def kilit_sorunu(yollar):
    """altin.csv kilitten sonra değişmişse açıklama; kilit yoksa 'kilit yok'; sorunsuzsa None."""
    kilit = json_oku(yollar.altin_kilit)
    if kilit is None:
        return 'kilit yok'
    if kilit.get('sha256') != dosya_ozeti(yollar.altin):
        return (f'{goster(yollar.altin)} kilitlendikten sonra değişmiş (kilit {kilit.get("tarih")}). '
                'Eski içeriğe dönün ya da "deney_a_hazirla.py altin --yeniden-kilitle NEDEN" ile nedeni yazarak '
                'yeniden kilitleyin.')
    return None


def kapsam_disi(yollar):
    """{urun: {tür}}: üründe bulunan ama deney planında ölçülmeyen değer türleri (ör. ilaç kutusundaki fiyat etiketi)."""
    return {u: set(t) for u, t in ((json_oku(yollar.altin_kilit) or {}).get('kapsam_disi') or {}).items()}


def sorun_yaz(sorunlar, en_cok=30):
    for s in sorunlar[:en_cok]:
        print(f'  - {s}')
    if len(sorunlar) > en_cok:
        print(f'  … ve {len(sorunlar) - en_cok} sorun daha')


# ------------------------------------------------------------------ sunucunun gerçek bir istekle sınanması

SINAMA_DOZ, SINAMA_SKT = '500 mg', '12/2027'


def sinama_karesi():
    """Bilinen yazılı, çizilmiş UXGA etiket. Ölçüme girmez; sunucunun iki yolu da gerçekten çalışıyor mu diye sorulur."""
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new('RGB', FOTO_BOYUT, (244, 244, 240))
    c = ImageDraw.Draw(im)
    for i, (satir, boy) in enumerate((('PROVA', 110), (f'{SINAMA_DOZ} tablet', 90), (f'SKT: {SINAMA_SKT}', 90))):
        c.text((260, 280 + i * 200), satir, font=ImageFont.load_default(size=boy), fill=(15, 15, 15))
    tampon = io.BytesIO()
    im.save(tampon, 'JPEG', quality=92)
    return tampon.getvalue()


def rehber_istegi(adres, yol, jpeg, belirtec, soru, zaman_asimi=60.0):
    """REHBER sunucusuna bir kare + soru: (durum kodu, başlıklar, JSON gövde ya da None)."""
    kod, basliklar, veri = istek(
        f'{adres}{yol}?question={urllib.parse.quote(soru)}', 'POST', jpeg,
        {'Content-Type': 'image/jpeg', 'Authorization': f'Bearer {belirtec}', 'X-Request-Id': os.urandom(16).hex()},
        zaman_asimi)
    try:
        govde = json.loads(veri.decode('utf-8'))
    except ValueError:
        govde = None
    return kod, basliklar, govde if isinstance(govde, dict) else None


def yol1_sina(adres, belirtec, kare=None, denetim=False):
    """Yol 1 (ya da denetim) sunucusunda Tesseract çalışıyor, model kapalı ve ikinci okuma beklenen ayarda mı?
    Değilse DeneyHatasi. Yanıtta `offline_check` varsa ikinci okuma çalışmıştır (denetim: 'agree' olmalı)."""
    kare = kare or sinama_karesi()
    kod, _, g = rehber_istegi(adres, '/v1/ask', kare, belirtec, 'Son kullanma tarihi ne?')
    okunan = ((g or {}).get('highlights') or {}).get('expiry')
    if kod != 200 or okunan != SINAMA_SKT:
        raise DeneyHatasi(f'Yol 1 sunucusu sınama etiketini okuyamadı (HTTP {kod}, SKT {okunan!r}). Tesseract '
                          'çalışmıyor olabilir: deney_a_sunucu.py --denetle')
    if 'source' in g or 'vlm_status' in g:
        raise DeneyHatasi(f'Yol 1 yanıtı yalnız OCR değil (source={g.get("source")}).')
    if g.get('offline_check') != ('agree' if denetim else None):
        raise DeneyHatasi(f'İkinci OCR okuması {"denetim" if denetim else "Yol 1"} sunucusunda beklenen ayarda değil '
                          f'(offline_check={g.get("offline_check")!r}). Sunucuyu deney_a_sunucu.py ile başlatın.')
    kod, _, g = rehber_istegi(adres, '/v1/describe', kare, belirtec, 'Ne yazıyor?')
    if kod != 200 or (g or {}).get('vlm_status') != 'disabled':
        raise DeneyHatasi(f'Yol 1 sunucusunda model KAPALI değil (vlm_status={(g or {}).get("vlm_status")!r}). '
                          'Yol 1 yalnız OCR olmalı; sunucuyu deney_a_sunucu.py ile başlatın.')


def yol23_sina(adres, belirtec, model=MODEL, kare=None):
    """Yol 2/3 sunucusunda beklenen yerel model yanıt veriyor mu? Süreyi (s) döndürür; değilse DeneyHatasi."""
    import time
    kare = kare or sinama_karesi()
    for deneme in (1, 2):   # ilk istek modeli belleğe yükler ve süre sınırını aşabilir
        t0 = time.monotonic()
        kod, _, g = rehber_istegi(adres, '/v1/describe', kare, belirtec, 'Bu ürünün dozu ve son kullanma tarihi ne?')
        g = g or {}
        if kod == 200 and g.get('vlm_status') == 'ok' and g.get('source') == 'vlm+ocr':
            if g.get('vlm_model') != model:
                raise DeneyHatasi(f'Yanlış model yanıt verdi: {g.get("vlm_model")!r}, beklenen {model}')
            return time.monotonic() - t0
    raise DeneyHatasi(f'Yol 2/3 sunucusunda model yanıt vermiyor (HTTP {kod}, vlm_status={g.get("vlm_status")!r}). '
                      'Ollama açık mı, ekran kartı başka işle dolu mu: deney_a_sunucu.py --denetle')
