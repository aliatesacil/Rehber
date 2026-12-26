#!/usr/bin/env python3
"""Deney A lens netlik ön denemesi: 15 cm'de çekilmiş kareler deneye yetecek kadar net mi?

Kamera (OV3660) sabit odaklıdır ve çoğu modülde mercek uzağa ayarlı gelir. 270 fotoğraftan ÖNCE, 15 cm uzaklıkta,
0° ve ≈300 lx'te 5 kare çekilir; kare üstünde bilinen, küçük puntolu bir yazı olmalıdır (ör. ilaç kutusunun SKT satırı).

Ölçtükleri:
  kenar yayılması  Karedeki belirgin kenarlarda parlaklığın %10'dan %90'a kaç pikselde çıktığı (ortanca). Küçük = net.
                   Metne bağlı değildir; merceği çevirirken hangi yönün iyileştirdiğini gösterir.
  yazı okuma       `--metin` parçalarının her birini yalnız Tesseract (sunucunun OCR yolu) okuyabiliyor mu.

Karar: karelerin en az %80'inde bütün metinler okunuyorsa DEVAM, yoksa LENSİ AYARLA. Belirleyici olan okumadır.
  %80 bir VARSAYIMDIR (5 karede 4); gerçek ürün ölçümüne dayanmaz.
  Kenar yayılmasının sınırı harf boyuna bağlıdır. Sentetik etikette ölçüldü (`--olc`, 21 Aralık 2026; büyük harf 12–40
  piksel, oran başına 60 değer): yayılma / büyük harf yüksekliği 0,2 iken 58/60, 0,3 iken 33/60, 0,4 ve üstünde 0/60
  değer okundu. Gerçek kamerada doğrulanmadı. `--harf-px` verilirse oran yazılır; tek başına karar verdirmez.
Ölçünün sınırı: bilinen bulanıklıkla denendiğinde 8 pikselin altında %15'e kadar, üstünde ve gürültülü/loş karede daha
çok eksik ölçer. 19 Aralık'ın flaşlı iki karesinde 8,1–8,2 piksel verir (aynı kutuda elle seçilen kenarlar 8–15);
loş karelerinde 6–7 piksel verir ve olduğundan küçüktür, bu yüzden loş kare ortancaya katılmaz.
Yazı karede DÜZ durmalı: Tesseract yan yazıyı okumaz. 19 Aralık'ın dokuz karesinde yazı 90° dönüktü ve hiçbiri okunmadı;
flaşlı ikisi düz çevrilip kırpılınca iri yazı (robotistan.com) okundu. Yani o sonuç yalnız merceği göstermez.

Örnek:
  .tools/placement-python/bin/python scripts/tubitak/deney_a_netlik.py release/deney-a/netlik/*.jpg \\
      --metin "03/2028" --metin "500 mg"
`--kaydet`: DEVAM kararının ortanca kenar yayılmasını release/deney-a/netlik.json'a yazar; deney_a_cek.py yeni kareyi
bununla karşılaştırır.
"""
import argparse
import io
import os
import random
import statistics
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import deney_a_ortak as o  # noqa: E402

DAR, GENIS = 1.0, 3.0   # kenar eğiminin ölçüldüğü iki süzgeç ölçeği (piksel)
EN_AZ_EGIM = 3.0        # geniş ölçekte parlaklık/piksel; altındaki kenar gürültüden ayrılmaz
EN_COK_KENAR = 300      # yön başına
EN_AZ_KENAR = 20        # bundan az kenar varsa karede ölçülecek ayrıntı yok demektir
OKUMA_PAYI = 0.80       # varsayım (yukarıda)
LOS = 70                # ortalama parlaklık (0–255) bunun altındaysa gürültü kenar ölçüsünü düşük gösterir
ESIK_ORAN = 0.2         # kenar yayılması / büyük harf yüksekliği; sentetik ölçüm (--olc), yukarıda


def _gauss_egim(s, olcek):
    """Satır boyunca (kenara dik) Gauss süzgecinin türevi; diziyi kaydırıp toplayarak, SciPy'sız."""
    import numpy as np
    r = int(4 * olcek + 0.5)
    x = np.arange(-r, r + 1)
    k = np.exp(-x * x / (2 * olcek * olcek))
    k /= k.sum()
    k = k * x / (olcek * olcek)
    out = np.zeros_like(s)
    for i in range(1, r + 1):   # türev çekirdeği tek fonksiyondur: sağ eksi sol
        out[:, r:-r] += k[r + i] * (s[:, r + i:s.shape[1] - r + i] - s[:, r - i:-r - i])
    return out


def kenar_genislikleri(resim):
    """Dikeye ve yataya yakın belirgin kenarların %10–90 genişlikleri (piksel).

    Bulanıklığı σ olan kenarın tepe eğimi, s ölçekli süzgeçten sonra 1/√(σ²+s²) ile orantılıdır. İki ölçeğin oranı
    kenarın genliğini götürür ve σ'yı verir; %10–90 genişlik 2,563·σ'dır. (Kesiti yürüyerek ölçmek, 21 Aralık 2026'da
    bilinen bulanıklıkla denendi: 6 pikselden sonra gürültüde erken durup az ölçüyordu.)"""
    import numpy as np
    g = np.asarray(resim.convert('L'), dtype=np.float32)
    genislikler = []
    for a in (g, g.T):
        h, w = a.shape
        if min(h, w) < 64:
            continue
        # Kenar boyunca 7 satır ortalaması gürültüyü azaltır; kenara dik yönde yalnız ölçek süzgeçleri var.
        t = np.cumsum(np.pad(a, ((4, 3), (0, 0)), mode='edge'), axis=0, dtype=np.float64)
        s = ((t[7:] - t[:-7]) / 7.0).astype(np.float32)
        dar, genis = _gauss_egim(s, DAR), np.abs(_gauss_egim(s, GENIS))
        dik = np.zeros_like(s)
        dik[8:-8] = np.abs(s[16:] - s[:-16]) / 16.0
        guc = np.where((genis > EN_AZ_EGIM) & (genis > 3 * dik), genis, 0)   # yalnız eksene dik kenarlar
        tepe = np.zeros(s.shape, dtype=bool)
        tepe[:, 1:-1] = (guc[:, 1:-1] > guc[:, :-2]) & (guc[:, 1:-1] >= guc[:, 2:]) & (guc[:, 1:-1] > 0)
        ys, xs = np.nonzero(tepe)
        dolu, bulunan = np.zeros(s.shape, dtype=bool), 0
        for i in np.argsort(guc[ys, xs])[::-1]:
            if bulunan >= EN_COK_KENAR:
                break
            y, x = int(ys[i]), int(xs[i])
            if dolu[y, x]:
                continue
            dolu[max(0, y - 7):y + 8, max(0, x - 6):x + 7] = True
            oran = (float(np.abs(dar[y, x])) / float(genis[y, x])) ** 2
            if oran <= 1.0:
                continue        # kenar değil, geniş ölçekte görünen gölge
            kare = (GENIS ** 2 - oran * DAR ** 2) / (oran - 1.0)
            genislikler.append(2.563 * max(0.0, kare) ** 0.5)
            bulunan += 1
    return genislikler


def kenar_yayilmasi(resim):
    """(ortanca %10–90 genişlik ya da None, kenar sayısı)"""
    g = kenar_genislikleri(resim)
    return (round(statistics.median(g), 1) if len(g) >= EN_AZ_KENAR else None), len(g)


# ------------------------------------------------------------------ yazı okuma: sunucunun OCR yolu

_motor = None


def ocr_metni(jpeg):
    """Yol 1'in birinci OCR okumasıyla aynı kod: Engine._extract_raw_text + Tesseract tur+eng."""
    global _motor
    if _motor is None:
        o.tesseract_bilgisi(os.environ)
        os.environ['REHBER_SCENE_ENABLED'] = '0'
        sys.path.insert(0, str(o.OCR_DIZINI))
        import app
        _motor = (app, app.Engine(enable_cache=False))
    app, motor = _motor
    resim = motor._decode_jpeg(jpeg)
    with tempfile.TemporaryDirectory(prefix='rehber-netlik-') as d:
        return motor._extract_raw_text(resim, app.diagnose_image(resim), Path(d))[0]


def sade(metin):
    """Karşılaştırma biçimi: boşluksuz, küçük harf, '/', '-' ve ',' yerine '.'"""
    m = ''.join(metin.split()).replace('İ', 'i').replace('I', 'ı').lower()
    return m.translate(str.maketrans('/-,', '...'))


def okunan_parcalar(jpeg, metinler):
    ham = sade(ocr_metni(jpeg))
    return [m for m in metinler if sade(m) in ham]


# ------------------------------------------------------------------ eşiğin sentetik ölçümü

def _etiket(harf_px, sigma, tohum):
    """Bilinen büyük harf yüksekliği ve bulanıklıkla etiket; beklenen metin parçalarıyla."""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    r = random.Random(tohum)
    yol = r.choice(['dejavu/DejaVuSans.ttf', 'liberation/LiberationSans-Regular.ttf', 'liberation/LiberationSans-Bold.ttf'])
    boy = 10
    while True:   # istenen büyük harf yüksekliğini veren punto
        yazi = ImageFont.truetype(f'/usr/share/fonts/truetype/{yol}', boy)
        kutu = yazi.getbbox('H')
        if kutu[3] - kutu[1] >= harf_px:
            break
        boy += 1
    doz, skt = r.choice(['5', '25', '75', '150', '250', '500', '850', '1000']), f'{r.randint(1, 12):02d}/{r.randint(2027, 2029)}'
    # Protokoldeki sahne: mat gri fon, açık renkli kutu, koyu marka şeridi. (Kare yalnız boş kâğıt olursa sunucunun
    # %1 kırpmalı autocontrast'ı küçük yazıyı bulanıklıktan bağımsız siliyor; ölçülen o olmasın.)
    resim = Image.new('L', o.FOTO_BOYUT, r.randint(95, 130))
    c = ImageDraw.Draw(resim)
    c.rectangle((160, 140, 1440, 1060), fill=r.randint(200, 235))
    c.rectangle((160, 140, 1440, 330), fill=r.randint(30, 60))
    c.text((240, 180), r.choice(['PARODEX', 'KARDOLEN', 'DOLOREX']), font=yazi.font_variant(size=90), fill=225)
    for i, satir in enumerate((f'{doz} mg film tablet', '20 film tablet', f'Lot: {r.randint(1000, 9999)}', f'SKT: {skt}')):
        c.text((240, 420 + i * int(boy * 1.8)), satir, font=yazi, fill=r.randint(20, 60))
    if sigma:
        resim = resim.filter(ImageFilter.GaussianBlur(sigma))
    d = np.asarray(resim, dtype=float) + np.random.default_rng(tohum).normal(0, 4, (o.FOTO_BOYUT[1], o.FOTO_BOYUT[0]))
    tampon = io.BytesIO()
    Image.fromarray(d.clip(0, 255).astype('uint8')).convert('RGB').save(tampon, 'JPEG', quality=85)
    return tampon.getvalue(), [f'{doz} mg', skt]


def olc():
    """Kenar yayılması / harf yüksekliği oranına göre okuma başarısı (sentetik; gerçek kamera değildir)."""
    from PIL import Image
    isler = [(h, round(h * oran / 2.563, 2), 1000 * h + 10 * i + k) for h in (12, 16, 20, 28, 40)
             for i, oran in enumerate((0.0, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8)) for k in range(6)]

    def bir(x):
        jpeg, metinler = _etiket(*x)
        return x, len(okunan_parcalar(jpeg, metinler)), kenar_yayilmasi(Image.open(io.BytesIO(jpeg)))[0]
    ocr_metni(o.sinama_karesi())   # motoru tek iş parçacığında kur
    with ThreadPoolExecutor(4) as havuz:
        sonuc = list(havuz.map(bir, isler))
    print('harf(px)  gerçek oran  ölçülen oran  okunan değer')
    toplam = {}
    for h in (12, 16, 20, 28, 40):
        for sigma in sorted({x[1] for x, *_ in sonuc if x[0] == h}):
            g = [(n, y) for x, n, y in sonuc if x[:2] == (h, sigma)]
            olculen = [y / h for _, y in g if y is not None]
            k = sum(n for n, _ in g)
            print(f'{h:7d}  {2.563 * sigma / h:11.2f}  {statistics.median(olculen) if olculen else float("nan"):12.2f}  '
                  f'{k}/{2 * len(g)}')
            t = toplam.setdefault(round(2.563 * sigma / h, 1), [0, 0])
            t[0] += k
            t[1] += 2 * len(g)
    print('Bütün harf boyları:', ', '.join(f'{r:.1f}: {k}/{n}' for r, (k, n) in sorted(toplam.items())))
    return 0


# ------------------------------------------------------------------ karar

def main(argv=None):
    from PIL import Image, ImageStat
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0], epilog=__doc__.split('\n', 1)[1],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('kareler', nargs='*', help='15 cm\'de çekilmiş JPEG kareler (en az 5 önerilir)')
    ap.add_argument('--metin', action='append', default=[], help='karedeki bilinen yazı; birden çok verilebilir')
    ap.add_argument('--harf-px', type=float, help='karedeki en küçük önemli yazının büyük harf yüksekliği (piksel)')
    ap.add_argument('--kaydet', action='store_true', help='DEVAM ise ortancayı netlik.json olarak yaz')
    ap.add_argument('--klasor', help='çalışma klasörü (varsayılan release/deney-a)')
    ap.add_argument('--olc', action='store_true', help='eşiğin sentetik ölçümünü yeniden koş (birkaç dakika)')
    a = ap.parse_args(argv)
    try:
        if a.olc:
            return olc()
        if not a.kareler:
            ap.error('en az bir kare verin')
        yayilmalar, tam = [], 0
        for ad in a.kareler:
            veri = Path(ad).read_bytes()
            s = o.jpeg_sorunu(veri)
            if s:
                raise o.DeneyHatasi(f'{ad}: {s}')
            resim = Image.open(io.BytesIO(veri))
            yay, n = kenar_yayilmasi(resim)
            luma = ImageStat.Stat(resim.convert('L')).mean[0]
            satir = f'{Path(ad).name}: kenar yayılması {f"{yay} px" if yay is not None else "ölçülemedi"} ({n} kenar)'
            if luma < LOS:
                satir += f' [loş kare, parlaklık {luma:.0f}/255: ölçü olduğundan küçük çıkabilir]'
            elif yay is not None:
                yayilmalar.append(yay)
            if a.metin:
                okunan = okunan_parcalar(veri, a.metin)
                tam += len(okunan) == len(a.metin)
                satir += f' · okunan {len(okunan)}/{len(a.metin)}'
                eksik = [m for m in a.metin if m not in okunan]
                satir += f' (okunamayan: {", ".join(eksik)})' if eksik else ''
            print(satir)
        ortanca = round(statistics.median(yayilmalar), 1) if yayilmalar else None
        if ortanca is not None:
            print(f'Ortanca kenar yayılması: {ortanca} px')
            if a.harf_px:
                oran = ortanca / a.harf_px
                print(f'Yayılma / harf yüksekliği: {oran:.2f} '
                      f'(sentetik ölçümde {ESIK_ORAN} üstünde okuma bozuluyor, 0.4 üstünde hiç okunmuyor)')
        if not a.metin:
            print('KARAR VERİLMEDİ: karedeki bilinen yazıyı --metin ile verin; kenar yayılması tek başına yetmez.')
            return 3
        n = len(a.kareler)
        devam = tam >= OKUMA_PAYI * n - 1e-9
        print(f'{n} karenin {tam} tanesinde bütün yazılar okundu (ölçüt en az %{100 * OKUMA_PAYI:.0f}; varsayım).')
        if n < 5:
            print('Not: karar için en az 5 kare önerilir.')
        print('KARAR: DEVAM. Merceğe bir daha dokunmayın.' if devam else
              'KARAR: LENSİ AYARLA. Önce yazının karede düz durduğuna bakın (yan yazı hiç okunmaz). Düzse merceği küçük adımlarla çevirip 5 kare daha çekin; kenar yayılması küçülüyorsa yön doğru.')
        if devam and a.kaydet:
            if ortanca is None:
                raise o.DeneyHatasi('Kenar yayılması ölçülemedi (kareler loş ya da ayrıntısız); netlik.json yazılmadı.')
            yollar = o.Yollar(a.klasor)
            o.json_yaz(yollar.netlik, {'tarih': o.simdi(), 'kenar_px': ortanca, 'kare_sayisi': n, 'metinler': a.metin,
                                       'kareler': {Path(k).name: o.dosya_ozeti(k) for k in a.kareler}})
            print(f'Yazıldı: {o.goster(yollar.netlik)}')
        return 0 if devam else 2
    except OSError as e:
        print(f'HATA: {e.filename}: {e.strerror}')
        return 1
    except o.DeneyHatasi as e:
        print(f'HATA: {e}')
        return 1


if __name__ == '__main__':
    sys.exit(main())
