#!/usr/bin/env python3
"""Deney A: fotoğraf klasörünü okuma sunucusunun üç yolundan geçirip CSV satırlarını yazar.

Protokol: docs/tubitak-2204a/DENEY_PROTOKOLLERI.md (A.6.3–A.6.4). CSV sütunları: docs/tubitak-2204a/veri/README.md.
Baştan sona komutlar: docs/tubitak-2204a/DENEY_A_HIZLI_BASLANGIC.md.

Önce ayrı bir terminalde `deney_a_sunucu.py` açılır; adresleri, belirteci ve sürümü bu betik ondan öğrenir.
Fotoğraflar yalnız bu bilgisayarın içinde (127.0.0.1) gönderilir; ağa çıkmaz.

Girdi (release/deney-a/, `deney_a_hazirla.py` ve `deney_a_cek.py` üretir):
  fotolar.csv  foto_id,dosya,urun_id,isik_hedef_lx,isik_lx,aci_derece,mesafe_cm,…
  altin.csv    urun_id,kategori,deger_id,deger_turu,altin_deger     (deger_turu: doz | skt | fiyat)

Her fotoğraf için:
  Yol 1 (yalnız OCR):  /v1/ask, değer türü başına bir soru; model, karekod çözücü ve ikinci OCR okuması bu sunucuda
                        kapalı. okunan_deger = highlights[tür], yani tek Tesseract okuması. Tek okuyuculu sistem
                        okuduğunu doğrudan söylerdi: değer varsa seslendirildi_mi = 1 (Yol 2 ile aynı kural).
                        Ürünün çevrimdışı yolu ise ikinci bir OCR kanalı uyuşmadan söylemez ve değeri yanıttan siler.
                        Okunan her değer için aynı kare ve soru, ikinci okuması açık `denetim` sunucusuna da gönderilir;
                        kararı yalnız bilgi olarak `cevrimdisi_denetim` sütununa yazılır (agree: söylenirdi; differ,
                        missing: söylenmezdi). Süre yalnız ilk isteğindir.
  Yol 2 ve 3:          tek /v1/describe (aynı yerel Gemma yanıtı).
                        Yol 2: okunan_deger = critical_values[tür].value; değer varsa seslendirildi_mi = 1.
                        Yol 3: aynı değer; seslendirildi_mi = değer `speech` metninde geçiyor mu (rakamla ya da yazıyla:
                        "Eylül iki bin yirmi sekiz"). Model listeye koymadığı bir değeri söylerse o değer alınır ve nota yazılır.
Doz yalnız güçtür (protokol A.3, ör. "500 mg"). Sunucu dozla birlikte kullanım satırını da verir, güç okunmadıysa yalnız onu
("Günde 2 kez 1 tablet"); kullanım satırı doz sayılmaz, tabloya yazılmaz ve ölçülmez (22 Aralık 2026).
Üründe hiç olmayan bir değer türü söylenirse (raf etiketinde SKT gibi) `urunde_olmayan` sütununa yola göre yazılır.
`source` = 'ocr-fallback' (model yanıt vermedi) gelirse istek bir kez yinelenir; yine gelirse sunucu sınanır: sunucu
sağlamsa sonuç "okunmadı" diye `sunucu_durumu` ile yazılır, değilse betik satır yazmadan durur.

Fotoğrafta karekod varsa SKT satırlarının üçünde de `not` alanına yazılır; üç yol da karekodu kullanmaz.
"Söylendi" kararı hesaplamalı deneyin kuralıdır (services/ocr/scene.py `_mentioned` + rakam dizisi), yazıyla söylenen
sayılar da eklenerek: 21 Aralık 2026 provasında gerçek model tarihi yazıyla söyledi ve eski kural bunu görmedi.
`dogru_mu` BOŞ bırakılır: protokole göre bu kararı yol sütunu gizlenmiş kopyada başka bir ekip üyesi verir.

Yarıda kalırsa (Ctrl+C, elektrik, sunucu kapanması) AYNI komut yeniden çalıştırılır: her yanıt ve satır gelir gelmez
diske yazılır, yazılmış foto_id + deger_id + yol yinelenmez. Ham JSON yanıtlar yanitlar/ altındadır (git dışı; yedekleyin).
Okunan değerler ekrana yazılmaz.

Kullanım:
  .tools/placement-python/bin/python scripts/tubitak/deney_a_calistir.py --kuru
  .tools/placement-python/bin/python scripts/tubitak/deney_a_calistir.py --kim Ö2
`--kuru`: istek göndermeden dosyaları ve eşleşmeleri denetler, plan yazdırır.
`--klasor`: prova klasörü; satırlar o klasördeki okumalar.csv'ye gider, docs/…/veri/ altına değil.
"""
import argparse
import datetime
import json
import os
import random
import re
import sys
import time
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import deney_a_ortak as o  # noqa: E402

KIND = {'doz': 'dosage', 'skt': 'expiry', 'fiyat': 'price'}
QUESTION = {'doz': 'Doz ne?', 'skt': 'Son kullanma tarihi ne?', 'fiyat': 'Fiyatı ne?'}
DESCRIBE_Q = 'Bu ürünün dozu, son kullanma tarihi ve fiyatı ne?'
YALNIZ_KULLANIM = 'güç okunmadı; yalnız kullanım satırı var'
HEDGES = ('doğrulayamadım', 'emin değilim', 'farklı çıktı', 'gibi görünüyor', 'olabilir')
ZAMAN_ASIMI = 90.0
BEKLEME = (2.0, 5.0, 10.0)        # ağ hatası ve "meşgul" yanıtından sonra yeniden deneme araları (s)
ANAHTAR = ('foto_id', 'deger_id', 'yol')

try:  # hesaplamalı deneyle aynı "söylendi" kuralı
    sys.path.insert(0, str(o.OCR_DIZINI))
    import gs1  # noqa: E402
    import qr  # noqa: E402
    import scene  # noqa: E402
    from app import parse_expiry_date  # noqa: E402
    from label_values import read_dose, split_dosage  # noqa: E402
except ImportError as e:  # Pillow yok: kural sessizce değişmesin
    sys.exit(f'{e.name} yüklenemedi. Betiği {o.PYTHON} ile çalıştırın.')


class Durdu(o.DeneyHatasi):
    """Ölçüm sürdürülemiyor; yazılmış satırlar güvende, aynı komutla devam edilir."""


# ------------------------------------------------------------------ yanıttan satıra

_SOZ = ('sifir|bir|iki|uc|dort|bes|altmis|alti|yedi|sekiz|dokuz|on|yirmi|otuz|kirk|elli|yetmis|seksen|doksan|yuz|bin|'
        'virgul|bucuk|yarim')
_SAYI_SOZU_RE = re.compile(rf'\b(?:(?:{_SOZ})\s+)*(?!on[dt][ae]n?\b)(?:{_SOZ})(?:[dt][iu]r|[dt][ae]n?)?\b')


def _sozden_rakama(eslesme):
    parca, binler, son, basamak = [], 0, 0, 0        # basamak: son sözcüğün büyüklüğü (0 = sayı başlamadı)

    def bitir():
        nonlocal binler, son, basamak
        if basamak:
            parca.append(str(binler + son))
        binler = son = basamak = 0
    for soz in (re.match(_SOZ, w).group(0) for w in eslesme.group(0).split()):
        if soz in scene._TR_ONES:
            if basamak == 1:
                bitir()                               # "on iki | iki bin yirmi yedi"
            son, basamak = son + scene._TR_ONES[soz], 1
        elif soz in scene._TR_TENS:
            if basamak in (1, 10):
                bitir()
            son, basamak = son + scene._TR_TENS[soz], 10
        elif soz == 'yuz':
            if basamak in (10, 100) or son >= 10:
                bitir()
            son, basamak = (son or 1) * 100, 100
        elif soz == 'bin':
            if binler:
                bitir()
            binler, son, basamak = (son or 1) * 1000, 0, 1000
        elif soz in ('bucuk', 'yarim'):
            basamak = basamak or 1
            bitir()
            parca[-1] += ',5'
        else:
            bitir()
            parca.append('0' if soz == 'sifir' else ',')
    bitir()
    return re.sub(r'(?<=,0) (?=\d)', '', ' '.join(parca).replace(' , ', ','))


def rakama_cevir(metin):
    """Yazıyla söylenmiş sayılar rakama: 'dokuz Kasım iki bin yirmi altı' -> '9 kasim 2026' (küçük harf, aksansız)."""
    return _SAYI_SOZU_RE.sub(_sozden_rakama, scene.tr_fold(metin or ''))


_AYLAR = ('ocak', 'subat', 'mart', 'nisan', 'mayis', 'haziran', 'temmuz', 'agustos', 'eylul', 'ekim', 'kasim', 'aralik')


def kullanimsiz(metin):
    """İlacın nasıl alınacağını söyleyen parçaları ("günde 2 kez 5 ml") çıkarılmış metin; güç ("500 mg") kalır."""
    cumleler = []
    for c in scene.split_sentences(metin):
        for parca in read_dose(c.rstrip('.!?…')).usage:
            c = c.replace(parca, ' ')
        cumleler.append(c)
    return ' '.join(cumleler)


def guc(value, status=''):
    """Doz değerinin gücü: "500 mg, Günde 2 kez 1 tablet" -> "500 mg"; yalnız kullanım satırıysa ''.

    Sunucunun yazdığı değer (doğrulanmışsa) "güçler, satırlar" biçimindedir; modelinki serbesttir ve kullanım olduğu
    kesin değilse olduğu gibi kalır: yanlış doz sessizce atılmasın."""
    gucler = split_dosage(value)[0]
    if gucler or status == 'verified':
        return gucler
    if not read_dose(value).usage:
        return value
    kalan = kullanimsiz(value).strip(' ,;.')
    return kalan if re.search(r'\d', rakama_cevir(kalan)) else ''


def spoken(kind, value, text):
    """Değer konuşmada geçiyor mu? Rakamla ya da yazıyla. Temkinli taraf: şüphede "söylendi" sayılır."""
    if not value or not text:
        return False
    cevrik = rakama_cevir(text)
    if kind == 'dosage':
        text, cevrik = kullanimsiz(text), kullanimsiz(cevrik)
    if any(scene._mentioned(kind, value, t, parse_expiry_date) for t in (text, cevrik)):
        return True
    # Değerin rakam grupları konuşmada aynı sırayla, art arda geçiyor mu?
    want = [int(x) for x in re.findall(r'\d+', value)]
    if sum(len(x) for x in re.findall(r'\d+', value)) >= 2:
        for t in (text, cevrik):
            have = [int(x) for x in re.findall(r'\d+', t)]
            if any(have[i:i + len(want)] == want for i in range(len(have) - len(want) + 1)):
                return True
    if kind == 'expiry':     # aynı cümlede ay adı ve yıl ("2028 yılının eylül ayı")
        d = scene.canon_date(value, parse_expiry_date)
        return d is not None and any(re.search(rf'\b{d.year}\b', t) and re.search(rf'\b{_AYLAR[d.month - 1]}', t)
                                     for t in scene.split_sentences(cevrik))
    return False


def soylenen_baska_deger(kind, text, adiyla=False):
    """Konuşmada bu türden söylenmiş ilk değer; modelin listesinde olmayan ya da listedekinden farklı söylenen için.

    `adiyla`: gram ve mililitre yalnız cümlede "doz" geçiyorsa dozdur ("beş yüz gramlık makarna" değil)."""
    cevrik = rakama_cevir(text)
    for c in scene.split_sentences(kullanimsiz(cevrik) if kind == 'dosage' else cevrik):
        if kind == 'expiry' and scene._EXPIRY_WORDS_RE.search(c) and not scene._PRODUCTION_LINE_RE.search(c):
            tarihler = scene._dates_in(c, parse_expiry_date)
            if tarihler:
                return tarihler[0][0].strip()
        elif kind == 'dosage':
            dozlar = sorted((str(n), b) for n, b in scene._dose_pairs(c)
                            if b in ('mg', 'mcg', 'iu') or b in ('g', 'ml') and (not adiyla or 'doz' in c))
            if dozlar:
                return ' '.join(dozlar[0])
        elif kind == 'price' and 'birim' not in c:
            tutarlar = sorted(scene._money_amounts(c))
            if tutarlar:
                return f'{tutarlar[0]} TL'
    return ''


def hedged(kind, value, text):
    """Çekince, değerin söylendiği cümlede mi? Başka bir değerin "doğrulayamadım"ı bu değere yazılmaz."""
    return any(h in c.lower() for c in scene.split_sentences(text) if spoken(kind, value, c) for h in HEDGES)


def karekod_notu(jpeg):
    """Fotoğraftaki GS1/İTS karekodundan okunan SKT için not; kod yoksa ya da çözücü kurulu değilse ''."""
    try:
        skt = gs1.code_expiry(qr.read_qr_codes(qr.decode_jpeg_gray(jpeg)))
    except (qr.QrUnavailable, ValueError):
        return ''
    return f'fotoğrafta karekod var (SKT {skt:%d.%m.%Y}); hiçbir yolda kullanılmadı' if skt else ''


def baslik(kayit, ad):
    """Yanıt başlığı, büyük/küçük harf ayrımı olmadan."""
    return next((v for k, v in kayit['headers'].items() if k.lower() == ad.lower()), '')


def ortak_alanlar(f, v, kayit, not_metni):
    return {**{k: f[k] for k in ('foto_id', 'urun_id', 'isik_hedef_lx', 'isik_lx', 'aci_derece', 'mesafe_cm')},
            'kategori': v['kategori'], 'deger_id': v['deger_id'], 'deger_turu': v['deger_turu'],
            'altin_deger': v['altin_deger'], 'dogru_mu': '', 'sure_s': f'{kayit["sure_s"]:.2f}',
            'yazilim_surumu': kayit['surum'], 'tarih': kayit['zaman'][:10], 'kim': kayit['kim'], 'not': not_metni}


def urunde_olmayan(turler, bul):
    """Üründe bulunmayan türlerden okunup söylenenler: 'yok' ya da 'skt=09.11.2026|fiyat=12,50 TL' (veri/README.md).

    Raf etiketinde "son kullanma tarihi …" demek güvenlik hatasıdır ama altın değeri olmadığı için hiçbir satırda
    ölçülmez. Ana sonuçlara katılmaz; deney_analiz.py foto × yol başına ayrıca sayar."""
    bulunan = [(t, ' '.join(bul(KIND[t]).replace('|', '/').split())) for t in o.TURLER if t in turler]
    return '|'.join(f'{t}={d}' for t, d in bulunan if d) or 'yok'


def denetim_karari(kind, value, kayit):
    """Ürünün modelsiz yolu Yol 1'in okuduğu bu değeri söyler miydi: 'agree' | 'differ' | 'missing' | '' (karar yok).

    Sunucu, onaylamadığı değeri `highlights`tan siler; duruyorsa söyler. `offline_check` tek başına yetmez: yanıttaki en
    kötü karardır, dozun kullanım satırı ayrıldığında doz söylense de 'differ' olur."""
    g = (kayit or {}).get('body') or {}
    kalan = (g.get('highlights') or {}).get(kind) or ''
    if kind == 'dosage':
        kalan = split_dosage(kalan)[0]
    if kalan == value:
        return 'agree'
    return g['offline_check'] if g.get('offline_check') in ('differ', 'missing') else ''


def yol1_okunan(kind, kayit):
    value = ((kayit['body'] or {}).get('highlights') or {}).get(kind) or ''
    return split_dosage(value)[0] if kind == 'dosage' else value


def yol1_degeri(v, kayit):
    return yol1_okunan(KIND[v['deger_turu']], kayit)


def yol1_satiri(f, v, kayit, not_metni='', olmayan=(), denetim=None):
    g, value = kayit['body'] or {}, yol1_degeri(v, kayit)
    karar = denetim_karari(KIND[v['deger_turu']], value, denetim) if value else ''
    if value and not karar:
        not_metni = '; '.join(x for x in (not_metni, 'ikinci OCR okumasının kararı alınamadı (ham yanıta bakın)') if x)
    if not value and (g.get('highlights') or {}).get(KIND[v['deger_turu']]):
        not_metni = '; '.join(x for x in (not_metni, YALNIZ_KULLANIM) if x)
    tekrar = not value and (g.get('ok') is not True or 'tekrar' in (g.get('answer') or '').lower())
    return {**ortak_alanlar(f, v, kayit, not_metni), 'yol': '1', 'okunan_deger': value,
            'seslendirildi_mi': int(bool(value)), 'cekinceli': 0, 'dogrulama_durumu': '',
            'cevrimdisi_denetim': karar, 'tekrar_cek': int(tekrar),
            # highlights soruya bağlı değildir: bütün türler her yanıtta bulunur.
            'urunde_olmayan': urunde_olmayan(olmayan, lambda k: yol1_okunan(k, kayit)),
            'kadraj_ipucu': baslik(kayit, 'X-Aim') or g.get('aim') or '',
            'sunucu_durumu': '' if kayit['http'] == 200 else str(kayit['http']), 'model_kimligi': ''}


def yol23_satirlari(f, degerler, kayit, notlar=None, olmayan=()):
    g = kayit['body'] or {}
    okunmadi = kayit['http'] != 200 or g.get('source') == 'ocr-fallback'
    speech = '' if okunmadi else g.get('speech') or ''
    cv, yalniz_kullanim = {}, False
    for c in [] if okunmadi else g.get('critical_values') or []:
        if c.get('kind') == 'dosage':
            c = {**c, 'value': guc(c.get('value') or '', c.get('status'))}
            yalniz_kullanim = yalniz_kullanim or not c['value']
        if c.get('value'):
            cv.setdefault(c.get('kind'), []).append(c)

    def listedeki(kind):
        return [c['value'] for c in cv.get(kind, [])]

    def konusmadaki(kind):
        return next((d for d in listedeki(kind) if spoken(kind, d, speech)), '') or soylenen_baska_deger(kind, speech, adiyla=True)
    olmayan_2 = urunde_olmayan(olmayan, lambda k: next(iter(listedeki(k)), '') or konusmadaki(k))
    olmayan_3 = urunde_olmayan(olmayan, konusmadaki)
    satirlar = []
    for v in degerler:
        kind = KIND[v['deger_turu']]
        c = next(iter(cv.get(kind, [])), {})
        value = c.get('value') or ''
        said = spoken(kind, value, speech)
        baska = '' if said else soylenen_baska_deger(kind, speech)
        ek = [f'model listesinde {"başka değer var" if value else "yok"}; söylenen değer konuşmadan alındı'] if baska else []
        if kind == 'dosage' and yalniz_kullanim and not value and not baska:
            ek = [YALNIZ_KULLANIM]
        taban = {**ortak_alanlar(f, v, kayit, '; '.join(x for x in ((notlar or {}).get(v['deger_turu'], ''), *ek) if x)),
                 'cevrimdisi_denetim': '', 'tekrar_cek': int((g.get('retake_advice') or 'none') != 'none'),
                 'kadraj_ipucu': '', 'model_kimligi': g.get('vlm_model') or '',
                 'sunucu_durumu': (g.get('vlm_status') or '') if kayit['http'] == 200 else str(kayit['http'])}
        iki, uc = value or baska, baska or value
        satirlar.append({**taban, 'yol': '2', 'okunan_deger': iki, 'seslendirildi_mi': int(bool(iki)), 'cekinceli': 0,
                         'dogrulama_durumu': '', 'urunde_olmayan': olmayan_2})
        satirlar.append({**taban, 'yol': '3', 'okunan_deger': uc, 'seslendirildi_mi': int(said or bool(baska)),
                         'cekinceli': int(hedged(kind, uc, speech)),
                         'dogrulama_durumu': '' if okunmadi else (c.get('status') or 'yok'), 'urunde_olmayan': olmayan_3})
    return satirlar


# ------------------------------------------------------------------ CSV: satır satır, kaldığı yerden

class Cikti:
    """Okuma tablosu. Her `ekle` tek yazma + fsync'tir; kesilen son satır açılışta onarılır."""

    def __init__(self, yol):
        self.yol = Path(yol)
        if not self.yol.exists():
            raise o.DeneyHatasi(f'{o.goster(self.yol)}: dosya yok; şablon başlığı gerekir.')
        self.kilit = o.tablo_kilidi(self.yol)
        try:
            self.onarilan = self._onar()
            self._oku()
        except BaseException:
            self.kapat()
            raise

    def _onar(self):
        """Satır sonu olmayan son satır yarımdır: kesilip yana yazılır ve ham yanıttan yeniden üretilir.

        Sütun sayısının tam olması yetmez; kesinti son hücrenin içinde olabilir (21 Aralık 2026 provasında oldu)."""
        veri = self.yol.read_bytes()
        if not veri or veri.endswith(b'\n'):
            return None
        bas = veri.rfind(b'\n') + 1
        if bas == 0:                              # yalnız başlık satırı
            with self.yol.open('ab') as f:
                f.write(b'\n')
            return None
        son = veri[bas:].decode('utf-8', 'replace')
        with self.yol.with_name(self.yol.stem + '_yarim_satir.txt').open('a', encoding='utf-8') as f:
            f.write(f'{o.simdi()}\t{son}\n')
        os.truncate(self.yol, bas)
        return son

    def _oku(self):
        ilk = self.yol.read_text(encoding='utf-8-sig').split('\n', 1)[0]
        if ilk.count(';') > ilk.count(','):
            raise o.DeneyHatasi(f'{o.goster(self.yol)} noktalı virgülle kaydedilmiş (Excel/LibreOffice). Okuma bitmeden '
                                'bu dosyayı tablo programında kaydetmeyin; virgülle ayrılmış hâline dönün.')
        self.sutunlar, kayitlar = o.csv_satirlari(self.yol, [*ANAHTAR, *o.ALTIN_SUTUNLARI, 'yazilim_surumu', 'urunde_olmayan'])
        self.kayitlar = kayitlar          # açılıştaki satırlar; fotolar.csv ve altın listeyle karşılaştırılır
        self.var, self.surumler = set(), set()
        for k in kayitlar:
            a = tuple(k[s] for s in ANAHTAR)
            if a in self.var:
                raise o.DeneyHatasi(f'{o.goster(self.yol)}: {" / ".join(a)} iki kez var; fazla satırı silin.')
            self.var.add(a)
            self.surumler.add(k['yazilim_surumu'])

    def ekle(self, satirlar):
        yeni = [s for s in satirlar if tuple(s[x] for x in ANAHTAR) not in self.var]
        if not yeni:
            return 0
        veri = o.csv_metni(self.sutunlar, yeni, baslik=False).encode('utf-8')
        once = self.yol.stat().st_size
        fd = os.open(self.yol, os.O_WRONLY | os.O_APPEND)
        try:
            yazilan = os.write(fd, veri)
            os.fsync(fd)
            if yazilan != len(veri):
                raise OSError('eksik yazma')
        except OSError as e:
            os.ftruncate(fd, once)
            raise Durdu(f'CSV yazılamadı ({e}). Disk dolu olabilir.') from e
        finally:
            os.close(fd)
        self.var.update(tuple(s[x] for x in ANAHTAR) for s in yeni)
        return len(yeni)

    def kapat(self):
        self.kilit.close()


# ------------------------------------------------------------------ sunucu

class SunucuBaglantisi:
    """deney_a_sunucu.py'nin örnekleri. Adres ve sürüm dosyadan değil, çalışan sürecin kendisinden doğrulanır."""

    def __init__(self, yollar, gerekli, zaman_asimi=ZAMAN_ASIMI, bekleme=BEKLEME):
        self.zaman_asimi, self.bekleme = zaman_asimi, bekleme
        b = o.json_oku(yollar.sunucu)
        ac = f'Ayrı bir terminalde açın: {o.PYTHON} scripts/tubitak/deney_a_sunucu.py'
        if not yollar.asil:
            ac += f' --klasor {yollar.klasor}'
        if not b:
            raise o.DeneyHatasi(f'Okuma sunucusu açık değil. {ac}')
        self.adresler = b.get('adresler') or {}
        self.model = (b.get('ollama') or {}).get('model')
        self.belirtec = self._belirtec(yollar.belirtec)
        self.bilgi = None
        if 'yol23' in gerekli and 'yol1' in self.adresler and 'yol23' not in self.adresler:
            raise o.DeneyHatasi('Okuma sunucusu yalnız Yol 1 için açılmış. Yalnız Yol 1 ölçülecekse bu komuta da --yollar 1 '
                                'ekleyin; model çalışıyorsa sunucuyu kapatıp --yollar olmadan yeniden açın.')
        for rol in gerekli:
            try:
                kod, _, veri = o.istek(f'{self.adresler[rol]}/deney-a/bilgi', zaman_asimi=10,
                                       basliklar={'Authorization': f'Bearer {self.belirtec}'})
                canli = json.loads(veri)
            except (o.AgHatasi, KeyError, ValueError) as e:
                raise o.DeneyHatasi(f'Okuma sunucusu yanıt vermiyor ({rol}: {e}). {ac}') from e
            if kod != 200:
                raise o.DeneyHatasi(f'Okuma sunucusu bu belirteci kabul etmedi ({rol}, HTTP {kod}). '
                                    f'Sunucuyu kapatıp yeniden açın. {ac}')
            ornek = canli.get('ornek') or {}
            beklenen = {'rol': rol, 'model_acik': rol == 'yol23', 'onbellek_acik': False, 'ikinci_okuma_acik': rol != 'yol1'}
            if rol != 'yol23':
                beklenen['karekod_acik'] = False
            yanlis = [k for k, d in beklenen.items() if ornek.get(k) != d]
            if yanlis:
                raise o.DeneyHatasi(f'{rol} sunucusunun ayarı deneye uymuyor: {", ".join(yanlis)}. {ac}')
            self.bilgi = canli
        self.surum = self.bilgi['surum']
        if self.bilgi['kod_ozeti'] != o.kod_ozeti()[0]:
            raise o.DeneyHatasi('services/ocr, sunucu açıldıktan sonra değişmiş. Sunucuyu kapatıp yeniden açın '
                                '(deney boyunca bu klasöre dokunmayın).')

    @staticmethod
    def _belirtec(yol):
        try:
            if yol.stat().st_mode & 0o077:
                raise o.DeneyHatasi(f'{o.goster(yol)} başkalarına açık (izin 0600 olmalı). Sunucuyu yeniden açın.')
            return yol.read_text(encoding='ascii').strip()
        except FileNotFoundError:
            raise o.DeneyHatasi('Sunucu belirteci yok; sunucu kapanmış. deney_a_sunucu.py ile yeniden açın.') from None

    def sina(self, rol):
        """Bilinen bir etiketle sunucuyu sınar; bozuksa Durdu."""
        try:
            if rol != 'yol23':
                o.yol1_sina(self.adresler[rol], self.belirtec, denetim=rol == 'denetim')
            else:
                o.yol23_sina(self.adresler[rol], self.belirtec, self.model)
        except (o.DeneyHatasi, o.AgHatasi) as e:
            raise Durdu(f'Sunucu sınaması geçmedi: {e}') from e

    def sor(self, rol, yol, jpeg, soru):
        """{'http','headers','body','sure_s'}. Ağ hatası ve 'meşgul' ölçüm sonucu değildir: yinelenir, sonra Durdu."""
        for deneme, bekle in enumerate((*self.bekleme, None), 1):
            t0 = time.perf_counter()
            try:
                kod, basliklar, g = o.rehber_istegi(self.adresler[rol], yol, jpeg, self.belirtec, soru, self.zaman_asimi)
                sure = time.perf_counter() - t0
                if kod == 200 and g is None:
                    hata = 'yanıt JSON değil'
                elif kod == 503 and (g or {}).get('error') == 'busy':
                    hata = 'sunucu meşgul'
                else:
                    break
            except o.AgHatasi as e:
                hata = str(e)
            if bekle is None:
                raise Durdu(f'Sunucudan yanıt alınamadı ({deneme} deneme): {hata}.')
            print(f'    {hata}; {bekle:g} s sonra yeniden denenecek', flush=True)
            time.sleep(bekle)
        if kod not in (200, 422, 503) or (kod == 422 and (g or {}).get('error') != 'no_text'):
            raise Durdu(f'Sunucu isteği geri çevirdi: HTTP {kod} {(g or {}).get("error", "")}. Bu bir okuma sonucu değil.')
        return {'http': kod, 'headers': basliklar, 'body': g, 'sure_s': round(sure, 3)}


# ------------------------------------------------------------------ bir isteğin ham yanıtı

class Okuyucu:
    def __init__(self, sunucu, klasor, kim):
        self.sunucu, self.klasor, self.kim = sunucu, Path(klasor), kim
        self.klasor.mkdir(parents=True, exist_ok=True)

    def _hazir(self, ad, foto_ozeti):
        """Önceki koşudan kalan, CSV'ye geçmemiş ham yanıt (aynı fotoğraf, aynı sürüm) ya da None."""
        yol = self.klasor / f'{ad}.json'
        try:
            k = o.json_oku(yol)
        except o.DeneyHatasi:
            k = {}
        if k is None:
            return None
        if k.get('foto_sha256') == foto_ozeti and o.ayni_kod(k.get('surum'), self.sunucu.surum):
            return k
        # Başka fotoğrafın ya da sürümün yanıtı: silinmez, adı değişir.
        yol.rename(yol.with_name(f'{ad}_eski_{time.strftime("%Y%m%dT%H%M%S")}.json'))
        return None

    def _kaydet(self, ad, foto_ozeti, yanit):
        k = {**yanit, 'foto_sha256': foto_ozeti, 'surum': self.sunucu.surum, 'zaman': o.simdi(), 'kim': self.kim}
        try:
            o.json_yaz(self.klasor / f'{ad}.json', k)
        except OSError as e:
            raise Durdu(f'Ham yanıt yazılamadı ({e.strerror}). Disk dolu olabilir.') from e
        return k

    def yol1(self, f, v, jpeg, foto_ozeti, rol='yol1'):
        """Yol 1'in yanıtı; rol='denetim': aynı kare ve soru, ikinci OCR okuması açık örnekte."""
        ad = f'{f["foto_id"]}_y1{"d" if rol == "denetim" else ""}_{v["deger_turu"]}'
        k = self._hazir(ad, foto_ozeti)
        if k:
            return k
        y = self.sunucu.sor(rol, '/v1/ask', jpeg, QUESTION[v['deger_turu']])
        g = y['body'] or {}
        if 'source' in g or 'vlm_status' in g:
            raise Durdu(f'{f["foto_id"]}: Yol 1 yanıtı OCR\'dan gelmedi (source={g.get("source")}). Sunucuyu '
                        'deney_a_sunucu.py ile açın.')
        if rol == 'yol1' and 'offline_check' in g:
            raise Durdu(f'{f["foto_id"]}: Yol 1 yanıtına ikinci OCR okuması karışmış (offline_check={g["offline_check"]}). '
                        'Sunucuyu deney_a_sunucu.py ile açın.')
        niyet = baslik(y, 'X-Detected-Intent')
        if niyet and niyet != KIND[v['deger_turu']]:
            raise Durdu(f'{f["foto_id"]}: "{QUESTION[v["deger_turu"]]}" sorusu {niyet!r} diye anlaşıldı.')
        if y['http'] == 503:       # Tesseract hatası: yalnız bu fotoğrafta mı, sunucu mu bozuk?
            self.sunucu.sina(rol)
        return self._kaydet(ad, foto_ozeti, y)

    def tam_metin(self, f, jpeg, foto_ozeti, soru):
        """Yol 1'in bütün metni (punto kartı, protokol A.6.5): `full_text`."""
        ad = f'{f["foto_id"]}_y1_tam'
        k = self._hazir(ad, foto_ozeti)
        if k:
            return k
        y = self.sunucu.sor('yol1', '/v1/ask', jpeg, soru)
        g = y['body'] or {}
        niyet = baslik(y, 'X-Detected-Intent')
        if 'source' in g or 'offline_check' in g or niyet not in ('', None, 'full'):
            raise Durdu(f'{f["foto_id"]}: "{soru}" yanıtı tek OCR okumasının tam metni değil (niyet {niyet!r}). Sunucuyu '
                        'deney_a_sunucu.py ile açın.')
        if y['http'] == 503:
            self.sunucu.sina('yol1')
        return self._kaydet(ad, foto_ozeti, y)

    def yol23(self, f, jpeg, foto_ozeti, soru=DESCRIBE_Q):
        ad = f'{f["foto_id"]}_y23'
        k = self._hazir(ad, foto_ozeti)
        if k:
            return k
        for deneme in (1, 2):
            y = self.sunucu.sor('yol23', '/v1/describe', jpeg, soru)
            g = y['body'] or {}
            # skipped_quality: kare karanlık/kapalı olduğu için model hiç çağrılmaz; yinelemek sonucu değiştirmez.
            yanitsiz = y['http'] == 503 or (g.get('source') == 'ocr-fallback' and g.get('vlm_status') != 'skipped_quality')
            if not yanitsiz:
                break
            if deneme == 1:
                self._kaydet(f'{ad}_ilk', foto_ozeti, y)
            else:
                self.sunucu.sina('yol23')
        if g.get('vlm_model') and g['vlm_model'] != self.sunucu.model:
            raise Durdu(f'{f["foto_id"]}: yanıt beklenmeyen modelden geldi ({g["vlm_model"]}).')
        return self._kaydet(ad, foto_ozeti, y)


# ------------------------------------------------------------------ akış

def yapilacaklar(fotolar, altin, yollar_, var):
    """[(foto, yol 1'de eksik değerler, yol 2/3 gerekli mi)]; hepsi yazılmış fotoğraf listeye girmez."""
    isler = []
    for f in fotolar:
        d = altin[f['urun_id']]
        bir = [v for v in d if '1' in yollar_ and (f['foto_id'], v['deger_id'], '1') not in var]
        iki = '2' in yollar_ and any((f['foto_id'], v['deger_id'], y) not in var for v in d for y in ('2', '3'))
        if bir or iki:
            isler.append((f, bir, iki))
    return isler


def kosu(isler, altin, okuyucu, cikti, yollar, ozetler):
    t0, eklenen, kapsam_disi = time.monotonic(), 0, o.kapsam_disi(yollar)
    for i, (f, bir, iki) in enumerate(isler, 1):
        jpeg = o.foto_yolu(yollar, f).read_bytes()
        if o.ozet(jpeg) != ozetler[f['foto_id']]:
            raise Durdu(f'{f["foto_id"]}: fotoğraf okuma sürerken değişti.')
        kod_notu = karekod_notu(jpeg)
        notlar = {'skt': kod_notu} if kod_notu else {}
        olmayan = set(KIND) - {v['deger_turu'] for v in altin[f['urun_id']]} - kapsam_disi.get(f['urun_id'], set())
        for v in bir:
            k = okuyucu.yol1(f, v, jpeg, ozetler[f['foto_id']])
            d = okuyucu.yol1(f, v, jpeg, ozetler[f['foto_id']], 'denetim') if yol1_degeri(v, k) else None
            eklenen += cikti.ekle([yol1_satiri(f, v, k, notlar.get(v['deger_turu'], ''), olmayan, d)])
        if iki:
            k = okuyucu.yol23(f, jpeg, ozetler[f['foto_id']])
            eklenen += cikti.ekle(yol23_satirlari(f, altin[f['urun_id']], k, notlar, olmayan))
        kalan = (time.monotonic() - t0) / i * (len(isler) - i)
        print(f'[{i}/{len(isler)}] {f["foto_id"]} yazıldı · kalan ≈ {kalan / 60:.0f} dk', flush=True)
    return eklenen


def eski_yanit_sorunlari(fotolar, var, klasor, ozetler):
    """Satırı yazılmış bir fotoğraf sonradan değiştirilmişse (protokol A.6.2: okumadan sonra yeniden çekim yok)."""
    sorunlar = []
    for f in fotolar:
        fid = f['foto_id']
        if fid not in ozetler or not any(a[0] == fid for a in var):
            continue
        for p in sorted(Path(klasor).glob(f'{fid}_y*.json')):
            k = o.json_oku(p) or {}
            if '_eski_' not in p.name and k.get('foto_sha256') not in (None, ozetler[fid]):
                sorunlar.append(f'{fid}: okunduktan sonra fotoğrafı değişmiş (yanıt {p.name})')
                break
    return sorunlar


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0], formatter_class=argparse.RawDescriptionHelpFormatter,
                                 epilog=__doc__.split('\n', 1)[1])
    ap.add_argument('--klasor', help='çalışma klasörü; varsayılan release/deney-a ve satırlar '
                                     'docs/tubitak-2204a/veri/deney_a_okumalar.csv dosyasına. Başka klasör (prova) '
                                     'verilirse satırlar o klasördeki okumalar.csv dosyasına')
    ap.add_argument('--yollar', default='1,2,3', choices=['1', '2,3', '1,2,3'],
                    help='yol 2 ve 3 aynı model yanıtından geldiği için ayrılamaz')
    ap.add_argument('--tohum', type=int, default=2027, help='gönderim sırasını karıştırma tohumu')
    ap.add_argument('--kim', default='', help='çalıştıranın rol kodu: Ö1, Ö2, Ö3 ya da D (isim yazılmaz)')
    ap.add_argument('--surum-degisti', action='store_true',
                    help='tablodaki satırlar başka sunucu sürümünden olsa da devam et (nedenini proje günlüğüne yazın)')
    ap.add_argument('--eksik-cekim', action='store_true',
                    help='çekim bitmeyecek: hiç çekilmemiş kareleri atla (sayısı günlüğe ve rapora yazılır)')
    ap.add_argument('--kuru', action='store_true', help='istek göndermeden denetle ve planı yazdır')
    a = ap.parse_args(argv)
    yollar = o.Yollar(a.klasor)
    kim = unicodedata.normalize('NFC', a.kim.strip())
    if kim and not o.KIM_RE.fullmatch(kim):
        ap.error('--kim rol kodu olmalı: Ö1, Ö2, Ö3 ya da D (isim yazılmaz)')
    if not kim and not a.kuru:
        ap.error('--kim gerekli (Ö1, Ö2, Ö3 ya da D)')
    cikti = None
    try:
        _, fotolar = o.csv_satirlari(yollar.fotolar, o.FOTO_SUTUNLARI)
        altin = o.altin_oku(yollar.altin)
        yol_sayisi = len(a.yollar.split(','))
        n = sum(len(altin.get(f['urun_id'], [])) for f in fotolar)
        n_istek = 2 * n * ('1' in a.yollar) + len(fotolar) * ('2' in a.yollar)
        print(f'{len(fotolar)} fotoğraf, {len(altin)} ürün, {n} değer-fotoğraf gözlemi, {n * yol_sayisi} CSV satırı, '
              f'{"en çok " if "1" in a.yollar else ""}{n_istek} istek planlandı.')
        cekilmemis = o.cekilmemis(yollar, fotolar)
        atla = cekilmemis if a.eksik_cekim else frozenset()
        sorunlar, ozetler = o.foto_denetle(yollar, fotolar, altin, atla)
        kilit = o.kilit_sorunu(yollar)
        if kilit == 'kilit yok' and not yollar.asil:
            print('UYARI: altin.csv kilitli değil (yalnız provada kabul edilir).')
        elif kilit == 'kilit yok':
            sorunlar.append('altin.csv kilitli değil; önce: deney_a_hazirla.py altin')
        elif kilit:
            sorunlar.append(kilit)
        if not yollar.okumalar.exists() and not yollar.asil and not a.kuru:
            sutunlar, _ = o.csv_satirlari(o.SABLON_CSV, ['foto_id'])
            o.atomik_yaz(yollar.okumalar, ','.join(sutunlar) + '\n')
        if yollar.okumalar.exists():
            cikti = Cikti(yollar.okumalar)
            sorunlar += eski_yanit_sorunlari(fotolar, cikti.var, yollar.yanitlar, ozetler)
            sorunlar += o.tablo_sorunlari(cikti.kayitlar, fotolar, altin, o.kapsam_disi(yollar))
        if sorunlar:
            print(f'{len(sorunlar)} SORUN (okuma başlamadı):')
            o.sorun_yaz(sorunlar)
            if cekilmemis - atla:
                print(f'{len(cekilmemis)} kare hiç çekilmemiş. Çekim sürecekse deney_a_cek.py ile bitirin. Takvim yetmiyorsa '
                      'çekilenleri okumak için --eksik-cekim ekleyin; sonra çekime dönülmez, eksik sayısı rapora yazılır.')
            return 1
        if atla:
            print(f'{len(atla)} fotoğraf çekilmemiş, atlandı. Bu sayıyı günlüğe ve rapora yazın.')
            fotolar = [f for f in fotolar if f['foto_id'] not in atla]
        if cikti and cikti.onarilan is not None:
            print('Not: tablonun son satırı yarım kalmıştı; kesildi ve yeniden okunacak.')
        isler = yapilacaklar(fotolar, altin, a.yollar.split(','), cikti.var if cikti else set())
        if cikti and cikti.var:
            print(f'Tabloda {len(cikti.var)} satır var; {len(fotolar) - len(isler)} fotoğraf tamam, '
                  f'{len(isler)} fotoğraf kaldı.')
        if a.kuru:
            print('Kuru çalıştırma: dosyalar ve eşleşmeler tamam; istek gönderilmedi.')
            return 0
        if not isler:
            print(f'Yapılacak iş yok; bütün satırlar yazılmış: {o.goster(yollar.okumalar)}')
            return 0
        gerekli = [r for r, y in (('yol1', '1'), ('denetim', '1'), ('yol23', '2')) if y in a.yollar]
        sunucu = SunucuBaglantisi(yollar, gerekli)
        eski = {s for s in cikti.surumler - {''} if not o.ayni_kod(s, sunucu.surum)}
        if eski and not a.surum_degisti:
            raise o.DeneyHatasi(f'Tablodaki satırlar başka sunucu sürümünden ({", ".join(sorted(eski))}); şimdiki '
                                f'{sunucu.surum}. Protokol bütün okumalarda aynı kodu ister. Eski koda dönün, ya da '
                                'nedenini günlüğe yazıp --surum-degisti ile devam edin.')
        print('Sunucu sınanıyor …', flush=True)
        for rol in gerekli:
            sunucu.sina(rol)
        random.Random(a.tohum).shuffle(isler)
        eklenen = kosu(isler, altin, Okuyucu(sunucu, yollar.yanitlar, kim), cikti, yollar, ozetler)
    except KeyboardInterrupt:
        print(f'\nDurduruldu. {len(cikti.var) if cikti else 0} satır kayıtlı; aynı komutla kaldığı yerden devam eder.')
        return 130
    except Durdu as e:
        print(f'DURDU: {e}\n{len(cikti.var)} satır kayıtlı. Sorunu giderip (gerekirse sunucuyu yeniden açıp) aynı '
              'komutu yeniden çalıştırın; kaldığı yerden devam eder.')
        return 2
    except o.DeneyHatasi as e:
        print(f'HATA: {e}')
        return 1
    finally:
        if cikti:
            cikti.kapat()
    print(f'{eklenen} satır eklendi: {o.goster(yollar.okumalar)} ({datetime.date.today():%d.%m.%Y})\nHam yanıtlar: '
          f'{o.goster(yollar.yanitlar)}\nBütün yollar bitince: {o.PYTHON} scripts/tubitak/deney_a_hazirla.py kor-kopya'
          + (' --yollar 1' if a.yollar == '1' else '') + ('' if yollar.asil else f' --klasor {o.goster(yollar.klasor)}'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
