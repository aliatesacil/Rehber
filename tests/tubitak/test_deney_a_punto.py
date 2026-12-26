"""Deney A punto kartı ve masa şablonu. Kareler SENTETİKTİR: karttan çizilir, kamera kartı ve model sahtedir."""
import contextlib
import io
import math
import os
import re
import sys
import unittest
import xml.etree.ElementTree as ET
import zlib
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'scripts/tubitak'), str(ROOT / 'tests/tubitak')]
import test_deney_a_araclar as arac  # noqa: E402  (Pillow yoksa SkipTest)
import cairosvg  # noqa: E402
import deney_a_masa as masa  # noqa: E402
import deney_a_ortak as o  # noqa: E402
import deney_a_punto as punto  # noqa: E402
import deney_a_sunucu as sunucu  # noqa: E402
import deney_analiz as analiz  # noqa: E402
from PIL import Image, ImageFilter  # noqa: E402

DUZENEK = ROOT / 'docs/tubitak-2204a/duzenek'
SVG = '{http://www.w3.org/2000/svg}'


def fotograf(kart_id, mesafe_cm, bulanik=0.0):
    """Kartın kendi çiziminden, 54° yatay görüş açısı varsayımıyla karede kaplayacağı boyda fotoğraf."""
    px_mm = o.FOTO_BOYUT[0] / (2 * float(mesafe_cm) * 10 * math.tan(math.radians(27)))
    png = cairosvg.svg2png(punto.tek_kart_svg(kart_id, punto.kartlar() + punto.netlik_karti()).encode(), scale=1,
                           output_width=round(punto.KART_MM[0] * px_mm), output_height=round(punto.KART_MM[1] * px_mm))
    kart = Image.open(io.BytesIO(png)).convert('RGB')
    im = Image.new('RGB', o.FOTO_BOYUT, (150, 150, 150))
    im.paste(kart, ((im.width - kart.width) // 2, (im.height - kart.height) // 2))
    if bulanik:
        im = im.filter(ImageFilter.GaussianBlur(bulanik))
    b = io.BytesIO()
    im.save(b, 'JPEG', quality=88)
    return b.getvalue()


def satirlar(kart_id):
    return [k['altin_metin'] for k in punto.kartlar() if k['kart_id'] == kart_id]


class KartTest(unittest.TestCase):
    def test_uc_kart_dokuz_punto_ve_tahmin_edilemez_satirlar(self):
        k = punto.kartlar()
        self.assertEqual([(x['kart_id'], x['punto']) for x in k],
                         [(i, p) for i in ('K1', 'K2', 'K3') for p in (16, 14, 12, 11, 10, 9, 8, 7, 6)])
        sayilar = [x['altin_metin'].split()[0] for x in k]
        self.assertEqual(len(set(sayilar)), 27)
        for s in sayilar:
            self.assertRegex(s, r'^[1-9]\d{3}$')
            self.assertFalse(1900 <= int(s) <= 2099, 'yıla benzeyen sayıyı sunucu tarih sayabilir')

    def test_satirlar_sunucunun_kritik_deger_saydigi_bir_sey_degil(self):
        sys.path.insert(0, str(o.OCR_DIZINI))
        import app
        for i in ('K1', 'K2', 'K3'):
            metin = '\n'.join(satirlar(i))
            self.assertEqual(set(app.extract_smart_highlights(metin)) - {'product'}, set(), i)     # product: ilk satır, zararsız
            self.assertEqual(app.format_speech_text(metin, mode='smart'), ' '.join(f'{s}.' for s in satirlar(i)))

    def test_yazi_gercek_punto_boyunda(self):
        kok = ET.fromstring(punto.sayfa_svg(punto.kartlar()))
        self.assertEqual((kok.get('width'), kok.get('height'), kok.get('viewBox')), ('210mm', '297mm', '0 0 210 297'))
        yazilar = {t.text: float(t.get('font-size')) for t in kok.iter(f'{SVG}text')}
        for k in punto.kartlar():
            self.assertAlmostEqual(yazilar[k['altin_metin']], k['punto'] * 25.4 / 72, places=3)

    def test_netlik_karti_olcum_kartlarindan_ayri_ve_belgede_ayni(self):
        n, k = punto.netlik_karti(), punto.kartlar()
        self.assertEqual([(x['kart_id'], x['punto']) for x in n], [('N', p) for p in punto.PUNTOLAR])
        self.assertFalse({x['altin_metin'].split()[0] for x in n} & {x['altin_metin'].split()[0] for x in k})
        self.assertIn(n[0]['altin_metin'], punto.sayfa_svg(k))
        belge = (ROOT / 'docs/tubitak-2204a/DENEY_A_HIZLI_BASLANGIC.md').read_text(encoding='utf-8')
        yazi = {x['punto']: x['altin_metin'] for x in n}
        self.assertIn(f'--metin "{yazi[8]}" --metin "{yazi[10]}" --kaydet', belge)

    def test_kart_10_cm_de_kareye_sigar(self):
        en, boy = (2 * 100 * math.tan(math.radians(a / 2)) for a in (54, 41))
        self.assertLess(punto.KART_MM[0], 0.75 * en)      # görüş açısı ölçülmedi; pay bırakılır
        self.assertLess(punto.KART_MM[1], 0.75 * boy)

    def test_depodaki_dosyalar_ureticiyle_ayni(self):
        _, k = o.csv_satirlari(DUZENEK / 'punto_kartlari.csv', ['kart_id', 'punto', 'altin_metin'])
        self.assertEqual([(x['kart_id'], int(x['punto']), x['altin_metin']) for x in k],
                         [(x['kart_id'], x['punto'], x['altin_metin']) for x in punto.kartlar()])
        for ad, olcu in (('punto_kartlari.pdf', (595.28, 841.89)), ('masa_sablonu.pdf', (841.89, 595.28))):
            veri = (DUZENEK / ad).read_bytes()
            veri += b''.join(zlib.decompressobj().decompress(x) for x in re.findall(rb'FlateDecode.*?stream\r?\n(.*?)endstream',
                                                                                    veri, re.S))
            m = re.search(rb'/MediaBox\s*\[\s*0 0 ([\d.]+) ([\d.]+)', veri)
            self.assertIsNotNone(m, ad)
            for a, b in zip(m.groups(), olcu):
                self.assertAlmostEqual(float(a), b, delta=0.5, msg=ad)


class EslesmeTest(unittest.TestCase):
    def test_tam_satir_noktasiz_doner(self):
        self.assertEqual(punto.eslestir('2537 masa', '4439 kalem. 2537 masa. 8993 bulut.'), '2537 masa')
        self.assertEqual(punto.eslestir('2537 masa', '4439 kalem\n2537  Masa\n8993 bulut'), '2537 Masa')

    def test_fazla_rakam_gizlenmez(self):
        self.assertEqual(punto.eslestir('2537 masa', '4439 kalem. 12537 masa. 8993 bulut.'), '12537 masa')

    def test_yanlis_okunan_satir_oldugu_gibi_yazilir(self):
        self.assertEqual(punto.eslestir('2537 masa', '4439 kalem. 2587 masa. 8993 bulut.'), '2587 masa')

    def test_okunmayan_satira_komsusunun_metni_yazilmaz(self):
        c = punto.eslestir_hepsi(['2503 yaprak', '9503 toprak', '1222 gömlek'], '2503 yaprak 1272 gömlek')
        self.assertEqual(c, {'2503 yaprak': '2503 yaprak', '9503 toprak': '', '1222 gömlek': '1272 gömlek'})

    def test_benzeri_yoksa_bos(self):
        for metin in ('', '4439 kalem. 8993 bulut.', '...'):
            self.assertEqual(punto.eslestir('2537 masa', metin), '', metin)


class SatirTest(unittest.TestCase):
    F = {'foto_id': 'K1-15', 'urun_id': 'K1', 'mesafe_cm': '15', 'isik_lx': '310', 'cekim_notu': 'gölge'}

    def yanit(self, **g):
        return {'http': 200, 'headers': {}, 'body': g, 'zaman': '2026-12-28T10:00:00+03:00', 'kim': 'Ö1'}

    def test_iki_yol_ayri_alandan_okunur(self):
        s = satirlar('K1')
        y1 = self.yanit(full_text=' '.join(f'{x}.' for x in s))
        y2 = self.yanit(source='vlm+ocr', vlm_status='ok', visible_text=' '.join(s[:8]), full_text='BAŞKA')
        c = punto.satirlar(self.F, y1, y2, punto.kartlar())
        self.assertEqual(len(c), 18)
        self.assertEqual([x['okunan_metin'] for x in c if x['yol'] == '1'], s)
        self.assertEqual([x['okunan_metin'] for x in c if x['yol'] == '2'], [*s[:8], ''])
        self.assertEqual({(x['kart_id'], x['mesafe_cm'], x['isik_lx'], x['tarih'], x['kim']) for x in c},
                         {('K1', '15', '310', '2026-12-28', 'Ö1')})
        self.assertTrue(all(x['tam_dogru'] == '' for x in c), 'kararı analiz betiği verir')

    def test_model_yanit_vermezse_ocr_metni_modele_yazilmaz(self):
        s = ' '.join(satirlar('K1'))
        c = punto.satirlar(self.F, self.yanit(full_text=s),
                           self.yanit(source='ocr-fallback', vlm_status='timeout', visible_text=s), punto.kartlar())
        iki = [x for x in c if x['yol'] == '2']
        self.assertEqual({x['okunan_metin'] for x in iki}, {''})
        self.assertTrue(all('timeout' in x['not'] for x in iki))

    def test_yanlis_kart_konmussa_durur(self):
        y = self.yanit(full_text=' '.join(satirlar('K2')))
        with self.assertRaisesRegex(o.DeneyHatasi, 'K2'):
            punto.satirlar(self.F, y, self.yanit(source='vlm', vlm_status='ok', visible_text=''), punto.kartlar())


@unittest.skipUnless(arac.TESSERACT, 'Tesseract yok')
class NetlikKartiTest(arac.Klasorlu):
    def setUp(self):
        super().setUp()
        for p in (mock.patch.dict(os.environ), mock.patch.object(arac.netlik, '_motor', None)):
            p.start()
            self.addCleanup(p.stop)

    def test_net_karede_devam_bulanikta_ayarla(self):
        yazi = {x['punto']: x['altin_metin'] for x in punto.netlik_karti()}
        for bulanik, karar in ((0.8, 'DEVAM'), (6.0, 'AYARLA')):
            for i in range(5):
                (self.d / f'{i}.jpg').write_bytes(fotograf('N', 15, bulanik + i * 0.01))
            _, cikti = self.kos(lambda a: arac.netlik.main(a[:-2]), *(str(self.d / f'{i}.jpg') for i in range(5)),
                                '--metin', yazi[8], '--metin', yazi[10])
            self.assertIn(karar, cikti, bulanik)


@unittest.skipUnless(arac.TESSERACT, 'Tesseract yok')
class ZincirTest(arac.CekTest):
    """Gerçek köprü kodu, gerçek çekim betiği, gerçek okuma sunucusu ve Tesseract; yalnız kart ve model sahte."""

    def setUp(self):
        super().setUp()
        self.kareler[:] = [fotograf(k, m) for m in punto.MESAFELER for k in punto.KARTLAR]

    def sunucu_ac(self, bozuk=''):
        ortam = mock.patch.dict(os.environ)      # sunucu Tesseract yolunu bu sürece yazar; test bitince geri alınır
        ortam.start()
        self.addCleanup(ortam.stop)
        gercek = o.rehber_istegi

        def istek(adres, yol, jpeg, belirtec, soru, zaman_asimi=60.0):
            foto = next((p.stem for p in (self.d / 'punto/foto').glob('*.jpg') if p.read_bytes() == jpeg), None)
            if yol != '/v1/describe' or foto is None:
                return gercek(adres, yol, jpeg, belirtec, soru, zaman_asimi)
            s = satirlar(foto.split('-')[0])
            if foto == bozuk:
                s[-1] = '0000 yok'
            return 200, {}, {'source': 'vlm+ocr', 'vlm_status': 'ok', 'vlm_model': o.MODEL, 'visible_text': '\n'.join(s)}
        ollama = {'surum': 'test', 'model': o.MODEL, 'model_ozeti': 'x', 'nicemleme': 'q4'}
        with contextlib.redirect_stdout(io.StringIO()), mock.patch.object(sunucu, 'ollama_bilgisi', return_value=ollama), \
                mock.patch.object(o, 'yol23_sina', return_value=1.0):
            srv, _ = sunucu.baslat(self.y)
        for s in srv:
            self.addCleanup(s.server_close)
            self.addCleanup(s.shutdown)
        for p in (mock.patch.object(o, 'rehber_istegi', istek), mock.patch.object(o, 'yol23_sina', return_value=1.0)):
            p.start()
            self.addCleanup(p.stop)

    def cek_hepsi(self):
        c = iter(['300', 'e', ''] * 9)
        return self.kos(lambda a: punto.main(a, sor=lambda m: next(c)), 'cek', '--kopru', self.adres)

    def test_cekimden_analize(self):
        asil = (ROOT / 'docs/tubitak-2204a/veri/deney_a_punto.csv').read_bytes()
        kod, cikti = self.cek_hepsi()
        self.assertEqual(kod, 0, cikti)
        self.assertIn('deney_a_punto.py oku', cikti)
        self.assertNotIn('deney_a_hazirla.py denetle', cikti)
        self.assertEqual(sorted(p.stem for p in (self.d / 'punto/foto').glob('*.jpg')),
                         sorted(f'{k}-{m}' for k in punto.KARTLAR for m in punto.MESAFELER))
        self.sunucu_ac(bozuk='K2-20')
        kod, cikti = self.kos(punto.main, 'oku', '--kim', 'Ö1')
        self.assertEqual(kod, 0, cikti)
        tablo = self.d / 'punto/okumalar.csv'
        _, k = o.csv_satirlari(tablo, punto.SUTUNLAR)
        self.assertEqual(len(k), 9 * 9 * 2)
        _, _, en_kucuk = analiz.punto_analiz(tablo)
        self.assertEqual((en_kucuk[(2, '15')], en_kucuk[(2, '20')]), (6, 7), 'bir kartın 6 punto satırı okunmadı')
        self.assertLessEqual(en_kucuk[(1, '15')], 8, 'net sentetik karede Tesseract 8 puntoyu okur')
        self.assertEqual((ROOT / 'docs/tubitak-2204a/veri/deney_a_punto.csv').read_bytes(), asil, 'prova asıl tabloya yazmaz')
        kod, cikti = self.kos(punto.main, 'oku', '--kim', 'Ö1')
        self.assertEqual(kod, 1)
        self.assertIn('dolu', cikti)

    def test_eksik_fotografla_okuma_baslamaz(self):
        self.cek_hepsi()
        (self.d / 'punto/foto/K3-20.jpg').unlink()
        kod, cikti = self.kos(punto.main, 'oku', '--kim', 'Ö1')
        self.assertEqual(kod, 1)
        self.assertIn('K3-20', cikti)
        self.assertFalse((self.d / 'punto/okumalar.csv').exists())


# Üst sınıfın testleri burada yeniden koşmasın; yalnız düzeneği kullanılıyor.
for _ad in [a for a in dir(arac.CekTest) if a.startswith('test_')]:
    setattr(ZincirTest, _ad, None)


class MasaTest(unittest.TestCase):
    def setUp(self):
        self.kok = ET.fromstring(masa.svg())
        self.id = {e.get('id'): e for e in self.kok.iter() if e.get('id')}

    def uc(self, ad):
        e = self.id[ad]
        return [(float(e.get(f'x{i}')), float(e.get(f'y{i}'))) for i in (1, 2)]

    def test_mercek_cizgileri_eksenden_10_15_20_cm(self):
        self.assertEqual((self.kok.get('width'), self.kok.get('height')), ('297mm', '210mm'))
        x0, y0 = masa.EKSEN
        for cm in (10, 15, 20):
            (xa, ya), (xb, yb) = self.uc(f'mercek-{cm}')
            self.assertAlmostEqual(xa - x0, cm * 10)
            self.assertAlmostEqual(xa, xb, msg='kamera eksenine dik')
            self.assertAlmostEqual((ya + yb) / 2, y0)

    def test_urun_cizgileri_eksenden_gecer_ve_aci_dogru(self):
        x0, y0 = masa.EKSEN
        for aci in (0, 20, 40):
            (xa, ya), (xb, yb) = self.uc(f'aci-{aci}')
            self.assertAlmostEqual((xa + xb) / 2, x0, places=2)
            self.assertAlmostEqual((ya + yb) / 2, y0, places=2)
            self.assertAlmostEqual(math.degrees(math.atan2(abs(xb - xa), abs(yb - ya))), aci, places=1)

    def test_olcek_cizgisi_100_mm_ve_her_sey_yazdirilabilir_alanda(self):
        (xa, _), (xb, _) = self.uc('olcek')
        self.assertAlmostEqual(xb - xa, 100)
        for e in self.kok.iter(f'{SVG}line'):
            for x, y in self.uc(e.get('id')) if e.get('id') else ():
                self.assertTrue(5 <= x <= 292 and 5 <= y <= 205, (e.get('id'), x, y))


if __name__ == '__main__':
    unittest.main()
