#!/usr/bin/env python3
"""Deney A punto kartı (protokol A.6.5): kamera hangi mesafede hangi puntoyu tam doğru okutuyor?

bas    Basılacak kartları ve altın metin listesini yazar (depoda hazır: docs/tubitak-2204a/duzenek/punto_kartlari.pdf, .csv).
       Üç ölçüm kartı ve mercek ayarı için ayrı bir N kartı, her birinde dokuz satır: rastgele dört rakam + kısa bir sözcük. Sayılar yıla benzemez, sözcükler ilaç ya da
       fiyat sözü değildir; yoksa sunucu satırı kritik değer sayıp yanıtta öne alır ya da siler.
cek    Dokuz fotoğraf: 10, 15, 20 cm × üç kart; ≈300 lx, 0°. Çekimi deney_a_cek.py yapar (köprü açık olmalı).
oku    Her fotoğrafı iki yoldan geçirir (deney_a_sunucu.py açık olmalı) ve 162 satırı bir seferde yazar.
         Yol 1  /v1/ask "Hepsini oku", tek Tesseract okumasının bütün metni (`full_text`).
         Yol 2  /v1/describe, modelin `visible_text` alanı. Model yanıt vermezse sunucu bu alana OCR metnini koyar; o metin
                modele yazılmaz, satır boş kalır ve nedeni `not` sütununa geçer.

Çıktıdaki karşılık iki yolda da aynı kuralla bulunur: altın satıra en az harf değişikliğiyle benzeyen parça, sözcük
sınırına kadar genişletilir ("12537 masa" okunduysa "2537 masa" sayılmaz). Önce tam tutan satırlar ayrılır, kalanlar geri
kalan metinde aranır; harflerin üçte birinden çoğu tutmuyorsa satır okunmamış sayılır. `tam_dogru` boş bırakılır; kararı deney_analiz.py karakter karşılaştırmasıyla verir.

Dosyalar release/deney-a/punto/ altındadır; satırlar docs/tubitak-2204a/veri/deney_a_punto.csv dosyasına gider. `--klasor` ile
prova yapılırsa satırlar o klasördeki punto/okumalar.csv dosyasına yazılır, asıl tabloya yazılmaz.

Örnek:
  .tools/placement-python/bin/python scripts/tubitak/deney_a_punto.py cek --goster
  .tools/placement-python/bin/python scripts/tubitak/deney_a_punto.py oku --kim Ö2
  .tools/report-python/bin/python scripts/tubitak/deney_analiz.py a --punto docs/tubitak-2204a/veri/deney_a_punto.csv --out release/deney-a/analiz
"""
import argparse
import random
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import deney_a_calistir as calistir  # noqa: E402
import deney_a_cek as cek  # noqa: E402
import deney_a_ortak as o  # noqa: E402

KARTLAR = ('K1', 'K2', 'K3')
PUNTOLAR = (16, 14, 12, 11, 10, 9, 8, 7, 6)
MESAFELER = ('10', '15', '20')
ISIK = '300'
TOHUM = 2027
SOZCUKLER = ('kalem masa bulut elma deniz yaprak toprak köprü çiçek kitap ağaç güneş ırmak pencere kiraz yıldız orman bardak '
             'kumaş sepet tavşan ördek kazak yelken çanta duvar gömlek').split()
KART_MM = (64, 52)                       # 10 cm'de karenin dörtte üçünden küçük (54° × 41° görüş açısı varsayımıyla)
SATIR_ARASI = 1.35
SORU = 'Hepsini oku'
SUTUNLAR = ['kart_id', 'mesafe_cm', 'punto', 'yol', 'isik_lx', 'altin_metin', 'okunan_metin', 'tam_dogru', 'tarih', 'kim', 'not']
TABLO = o.ROOT / 'docs/tubitak-2204a/veri/deney_a_punto.csv'
DUZENEK = o.ROOT / 'docs/tubitak-2204a/duzenek'


# ------------------------------------------------------------------ kartlar

def kartlar(tohum=TOHUM, adlar=KARTLAR):
    """[{'kart_id', 'punto', 'altin_metin'}]; aynı tohum hep aynı kartları verir."""
    r = random.Random(tohum)
    sayilar = r.sample([n for n in range(1000, 10000) if not 1900 <= n <= 2099], len(adlar) * len(PUNTOLAR))
    sozcukler = r.sample(SOZCUKLER, len(sayilar))
    sira = iter(zip(sayilar, sozcukler, strict=True))
    return [{'kart_id': k, 'punto': p, 'altin_metin': '{} {}'.format(*next(sira))} for k in adlar for p in PUNTOLAR]


def netlik_karti():
    """Mercek ayarının kartı. Ölçüme girmez: mercek, ölçülecek kartlara bakılarak ayarlanmaz."""
    return kartlar(TOHUM + 1, ('N',))


def _yazi(x, y, punto, metin, renk='#000'):
    return (f'<text x="{x:g}" y="{y:.3f}" font-family="Liberation Sans, Arial, sans-serif" '
            f'font-size="{punto * 25.4 / 72:.4f}" fill="{renk}">{metin}</text>')


def _kart(kart_id, liste, x=0.0, y=0.0):
    en, boy = KART_MM
    c = [f'<rect x="{x:g}" y="{y:g}" width="{en}" height="{boy}" fill="#fff" stroke="#999" stroke-width="0.1"/>']
    taban = y + 4
    for k in liste:
        if k['kart_id'] == kart_id:
            mm = k['punto'] * 25.4 / 72
            taban += mm * SATIR_ARASI
            c.append(_yazi(x + 5, taban - mm * (SATIR_ARASI - 1), k['punto'], k['altin_metin']))
    return '\n'.join([*c, _yazi(x + en - 8, y + boy - 4, 8, kart_id)])


def tek_kart_svg(kart_id, liste):
    en, boy = KART_MM
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{en}mm" height="{boy}mm" viewBox="0 0 {en} {boy}">'
            f'{_kart(kart_id, liste)}</svg>')


def sayfa_svg(liste):
    """A4; üç kart, 100 mm'lik ölçek çizgisi ve baskı notu."""
    c = [_yazi(20, 22, 13, 'REHBER · Deney A punto kartları'),
         _yazi(20, 29, 9, '%100 ölçekte ("gerçek boyut") basın; "sayfaya sığdır" kapalı olsun. Çizgi cetvelle 100 mm çıkmalı:'),
         '<line x1="20" y1="36" x2="120" y2="36" stroke="#000" stroke-width="0.3"/>',
         *(f'<line x1="{x}" y1="33.5" x2="{x}" y2="38.5" stroke="#000" stroke-width="0.3"/>' for x in (20, 120))]
    c += [_kart(k, liste, 20, 48 + i * (KART_MM[1] + 12)) for i, k in enumerate(KARTLAR)]
    c += [_kart('N', netlik_karti(), 116, 48), _yazi(116, 105, 9, 'N: yalnız mercek netliği denemesi (15 cm).'),
          _yazi(116, 110, 9, 'Punto ölçümüne girmez.')]
    c += [_yazi(20, 246, 9, 'Gri çizgiden kesin, boş bir kutunun düz yüzüne bantlayın. Üzerine yazmayın, katlamayın.'),
          _yazi(20, 252, 9, 'Fotoğraflar: 10, 15 ve 20 cm; üç kart; 300 lüks; 0°. Komut: deney_a_punto.py cek')]
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">'
            '<rect width="210" height="297" fill="#fff"/>' + '\n'.join(c) + '</svg>')


def bas():
    import cairosvg
    liste = kartlar()
    o.atomik_yaz(DUZENEK / 'punto_kartlari.csv', o.csv_metni(['kart_id', 'punto', 'altin_metin'], liste))
    o.atomik_yaz(DUZENEK / 'punto_kartlari.pdf', cairosvg.svg2pdf(bytestring=sayfa_svg(liste).encode('utf-8')))
    print(f'Yazıldı: {o.goster(DUZENEK / "punto_kartlari.pdf")} ve altın metin listesi punto_kartlari.csv')


# ------------------------------------------------------------------ çekim

def cekim_listesi():
    return [{'foto_id': f'{k}-{m}', 'dosya': f'foto/{k}-{m}.jpg', 'urun_id': k, 'isik_hedef_lx': ISIK, 'isik_lx': '',
             'aci_derece': '0', 'mesafe_cm': m} for m in MESAFELER for k in KARTLAR]


def fotograf_cek(yollar, alt, tablo, a, sor):
    if a.yeniden and dolu(tablo):
        raise o.DeneyHatasi(f'{o.goster(tablo)} yazılmış; okumadan sonra yeniden çekim yapılmaz (protokol A.6.2).')
    if not alt.fotolar.exists():
        o.atomik_yaz(alt.fotolar, o.csv_metni([*o.FOTO_SUTUNLARI, *o.FOTO_EK_SUTUNLARI], cekim_listesi()))
    if yollar.asil and not yollar.netlik.exists():
        print('UYARI: 15 cm netlik ön denemesi kaydı yok. Mercek, deneydeki ayarında değilse önce onu yapın.')
    arg = ['--klasor', str(alt.klasor), '--kopru', a.kopru, *(['--goster'] if a.goster else []),
           *(['--yeniden', a.yeniden] if a.yeniden else [])]
    return cek.main(arg, sor=sor, punto=True)


# ------------------------------------------------------------------ okuma

def eslestir(altin, metin):
    """Çıktıda altın satıra karşılık gelen parça ya da ''. Kural iki yolda da aynıdır (dosya başı)."""
    a, m = altin.casefold(), ' '.join(metin.split())
    k = m.casefold()
    if len(k) != len(m):                 # İ gibi harflerde uzunluk değişir; konumlar kaymasın
        k = m = unicodedata.normalize('NFC', m).lower()
    # Sellers: her sütunda, altının o noktada biten en iyi eşleşmesi (uzaklık, başlangıç).
    onceki = [(0, j) for j in range(len(k) + 1)]
    for i, h in enumerate(a, 1):
        simdi = [(i, 0)]
        for j, c in enumerate(k, 1):
            simdi.append(min((onceki[j - 1][0] + (h != c), onceki[j - 1][1]), (onceki[j][0] + 1, onceki[j][1]),
                             (simdi[j - 1][0] + 1, simdi[j - 1][1])))
        onceki = simdi
    son = min(range(len(onceki)), key=lambda j: onceki[j][0])
    uzaklik, bas_ = onceki[son]
    if uzaklik > len(a) // 3 or bas_ == son:
        return ''
    while bas_ > 0 and m[bas_ - 1] != ' ':
        bas_ -= 1
    while son < len(m) and m[son] != ' ':
        son += 1
    return m[bas_:son].strip(' .,;:')


def eslestir_hepsi(altinlar, metin):
    """{altın satır: karşılığı}. Tam okunan satır metinden çıkarılır; okunmayan satıra komşusunun metni yazılmasın."""
    c, metin = {}, ' '.join(metin.split())
    for a in altinlar:
        e = eslestir(a, metin)
        if e.casefold() == a.casefold():
            c[a] = e
            metin = metin.replace(e, ' ', 1)
    return {a: c[a] if a in c else eslestir(a, metin) for a in altinlar}


def _metinler(y1, y2):
    """(yol 1 metni, yol 2 metni, yol 2 notu). Modelden gelmeyen visible_text OCR'dır; atılır."""
    g1, g2 = y1.get('body') or {}, y2.get('body') or {}
    if g2.get('source') in ('vlm+ocr', 'vlm'):
        return g1.get('full_text') or '', g2.get('visible_text') or '', ''
    return g1.get('full_text') or '', '', f'model yanıt vermedi ({g2.get("vlm_status") or "HTTP " + str(y2.get("http"))})'


def satirlar(f, y1, y2, liste):
    """Bir fotoğrafın 18 satırı. Fotoğrafta başka kart görünüyorsa DeneyHatasi."""
    metin1, metin2, not2 = _metinler(y1, y2)
    tam = {k: sum(eslestir(x['altin_metin'], m) == x['altin_metin'] for x in liste if x['kart_id'] == k for m in (metin1, metin2))
           for k in KARTLAR}
    kart = [x for x in liste if x['kart_id'] == f['urun_id']]
    baska = max(tam, key=tam.get)
    if tam[baska] > tam[f['urun_id']]:
        raise o.DeneyHatasi(f'{f["foto_id"]}: fotoğrafta {f["urun_id"]} değil {baska} kartı görünüyor. Doğru kartla yeniden '
                            f'çekin: deney_a_punto.py cek --yeniden {f["foto_id"]}')
    c = []
    for yol, metin, y, neden in (('1', metin1, y1, ''), ('2', metin2, y2, not2)):
        okunan = eslestir_hepsi([x['altin_metin'] for x in kart], metin)
        c += [{'kart_id': x['kart_id'], 'mesafe_cm': f['mesafe_cm'], 'punto': x['punto'], 'yol': yol, 'isik_lx': f['isik_lx'],
               'altin_metin': x['altin_metin'], 'okunan_metin': okunan[x['altin_metin']], 'tam_dogru': '',
               'tarih': y['zaman'][:10], 'kim': y['kim'], 'not': '; '.join(n for n in (f.get('cekim_notu'), neden) if n)}
              for x in kart]
    return c


def dolu(tablo):
    return tablo.exists() and bool(o.csv_satirlari(tablo, SUTUNLAR)[1])


def denetle(alt, fotolar):
    """(sorunlar, {foto_id: sha256}). deney_a_ortak.foto_denetle ürün kurası içindir; üç mesafeyi yineleme sayar."""
    if [f['foto_id'] for f in fotolar] != [f['foto_id'] for f in cekim_listesi()]:
        return [f'{o.goster(alt.fotolar)} dokuz fotoğraflık listeye uymuyor'], {}
    sorunlar, ozetler = [], {}
    for f in fotolar:
        yol = o.foto_yolu(alt, f)
        if not yol.is_file():
            sorunlar.append(f'{f["foto_id"]}: fotoğraf yok')
            continue
        veri = yol.read_bytes()
        sorunlar += [f'{f["foto_id"]}: {s}' for s in (o.jpeg_sorunu(veri), o.isik_sorunu(f['isik_hedef_lx'], f['isik_lx'])) if s]
        h = o.ozet(veri)
        if h in ozetler.values():
            sorunlar.append(f'{f["foto_id"]}: başka bir fotoğrafla birebir aynı dosya')
        ozetler[f['foto_id']] = h
    return sorunlar, ozetler


def oku(yollar, alt, tablo, kim):
    if dolu(tablo):
        raise o.DeneyHatasi(f'{o.goster(tablo)} zaten dolu. Punto okuması bir kez yapılır; yineleme gerekiyorsa nedenini '
                            'günlüğe yazıp eski satırları başka dosyaya taşıyın.')
    _, fotolar = o.csv_satirlari(alt.fotolar, o.FOTO_SUTUNLARI)
    sorunlar, ozetler = denetle(alt, fotolar)
    if sorunlar:
        print(f'{len(sorunlar)} SORUN (okuma başlamadı):')
        o.sorun_yaz(sorunlar)
        return 1
    sunucu = calistir.SunucuBaglantisi(yollar, ['yol1', 'yol23'])
    print('Sunucu sınanıyor …', flush=True)
    for rol in ('yol1', 'yol23'):
        sunucu.sina(rol)
    okuyucu = calistir.Okuyucu(sunucu, alt.yanitlar, kim)
    liste, cikti = kartlar(), []
    for i, f in enumerate(fotolar, 1):
        jpeg, ozet = o.foto_yolu(alt, f).read_bytes(), ozetler[f['foto_id']]
        y1, y2 = okuyucu.tam_metin(f, jpeg, ozet, SORU), okuyucu.yol23(f, jpeg, ozet, SORU)
        cikti += satirlar(f, y1, y2, liste)
        print(f'  {i}/{len(fotolar)} {f["foto_id"]}', flush=True)
    o.atomik_yaz(tablo, o.csv_metni(SUTUNLAR, cikti))
    print(f'{len(cikti)} satır yazıldı: {o.goster(tablo)}\nHam yanıtlar: {o.goster(alt.yanitlar)}\n'
          f'Şimdi: .tools/report-python/bin/python scripts/tubitak/deney_analiz.py a --punto {o.goster(tablo)} --out release/deney-a/analiz')
    return 0


def main(argv=None, sor=input):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0], epilog=__doc__.split('\n', 1)[1],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    alt_ = ap.add_subparsers(dest='komut', required=True)
    alt_.add_parser('bas', help='kart PDF\'ini ve altın listeyi yeniden üret')
    c = alt_.add_parser('cek', help='dokuz fotoğrafı çek')
    c.add_argument('--kopru', default=cek.KOPRU, help='masa köprüsünün adresi (yalnız bu bilgisayar)')
    c.add_argument('--goster', action='store_true', help='her kareyi resim görüntüleyicide aç')
    c.add_argument('--yeniden', metavar='K1-15', help='okunmamış bir fotoğrafı yeniden çek')
    k = alt_.add_parser('oku', help='iki yoldan oku ve tabloya yaz')
    k.add_argument('--kim', required=True, help='rol kodu: Ö1, Ö2, Ö3 ya da D (isim yazılmaz)')
    for p in (c, k):
        p.add_argument('--klasor', help='Deney A çalışma klasörü (varsayılan release/deney-a)')
    a = ap.parse_args(argv)
    if a.komut == 'bas':
        bas()
        return 0
    yollar = o.Yollar(a.klasor)
    alt = o.Yollar(yollar.klasor / 'punto')
    tablo = TABLO if yollar.asil else alt.okumalar
    try:
        if a.komut == 'cek':
            return fotograf_cek(yollar, alt, tablo, a, sor)
        kim = unicodedata.normalize('NFC', a.kim.strip())
        if not o.KIM_RE.fullmatch(kim):
            ap.error('--kim rol kodu olmalı: Ö1, Ö2, Ö3 ya da D (isim yazılmaz)')
        return oku(yollar, alt, tablo, kim)
    except KeyboardInterrupt:
        print('\nDurduruldu; tabloya satır yazılmadı. Aynı komut, alınmış yanıtları yeniden kullanarak sürer.')
        return 130
    except o.DeneyHatasi as e:
        print(f'HATA: {e}')
        return 1
    except OSError as e:
        print(o.disk_hatasi(e))
        return 1


if __name__ == '__main__':
    sys.exit(main())
