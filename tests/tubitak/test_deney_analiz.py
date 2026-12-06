"""scripts/tubitak/deney_analiz.py için birim testleri.

Çalıştırma (depo kökünden):
    python3 -m unittest tests/tubitak/test_deney_analiz.py

İstatistik fonksiyonları ders kitabı / yayımlanmış değerlerle denetlenir. Uçtan uca
testler tests/tubitak/fixtures/ altındaki dosyaları kullanır: bunlar SENTETİK TEST
VERİSİDİR — gerçek ölçüm değildir.
"""

import contextlib
import importlib.util
import io
import math
import tempfile
import unittest
from pathlib import Path

R = Path(__file__).resolve().parents[2]
FIKSTUR = Path(__file__).resolve().parent / 'fixtures'
VERI = R / 'docs' / 'tubitak-2204a' / 'veri'

_spec = importlib.util.spec_from_file_location(
    'deney_analiz', R / 'scripts' / 'tubitak' / 'deney_analiz.py')
da = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(da)


def calistir(argv):
    """main(argv) çalıştırır; (çıkış kodu, stdout, stderr) döner."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        kod = da.main(argv)
    return kod, out.getvalue(), err.getvalue()


class OzelFonksiyonlar(unittest.TestCase):
    def test_gamma_kapali_bicimler(self):
        for x in (0.1, 1.0, 3.0, 10.0, 40.0):
            self.assertAlmostEqual(da.gamma_alt_duzenli(1.0, x), 1 - math.exp(-x), places=12)
            self.assertAlmostEqual(da.gamma_alt_duzenli(0.5, x), math.erf(math.sqrt(x)), places=12)
            self.assertAlmostEqual(da.gamma_alt_duzenli(2.5, x) + da.gamma_ust_duzenli(2.5, x),
                                   1.0, places=12)

    def test_ki_kare_kritik_degerler(self):
        # Ki-kare tablosundaki %5 kritik değerleri.
        for x, sd in ((3.841458820694124, 1), (5.991464547107979, 2),
                      (7.814727903251178, 3), (11.070497693516351, 5)):
            self.assertAlmostEqual(da.ki_kare_p(x, sd), 0.05, places=10)
        # sd = 2 için P(X >= x) = exp(-x/2) tam olarak.
        for x in (0.5, 2.0, 11.143, 30.0):
            self.assertAlmostEqual(da.ki_kare_p(x, 2), math.exp(-x / 2), places=12)
        self.assertEqual(da.ki_kare_p(0.0, 3), 1.0)

    def test_beta_simetri(self):
        self.assertAlmostEqual(da.beta_duzenli(2, 3, 0.4) + da.beta_duzenli(3, 2, 0.6), 1.0,
                               places=12)
        # I_x(1, 1) = x
        self.assertAlmostEqual(da.beta_duzenli(1, 1, 0.37), 0.37, places=12)


class Oranlar(unittest.TestCase):
    def test_wilson_sifir_alti_yuz(self):
        lo, hi = da.wilson(0, 600)
        self.assertEqual(lo, 0.0)
        self.assertAlmostEqual(hi, 0.0064, places=4)       # protokoldeki değer
        self.assertAlmostEqual(hi, da.Z95 ** 2 / (600 + da.Z95 ** 2), places=12)

    def test_wilson_newcombe_1998(self):
        # Newcombe (1998), Statistics in Medicine 17:857-872, Tablo I, yöntem 3 (Wilson).
        for k, n, alt, ust in ((81, 263, 0.2553, 0.3662), (15, 148, 0.0624, 0.1605),
                               (0, 20, 0.0, 0.1611), (1, 29, 0.0061, 0.1718)):
            lo, hi = da.wilson(k, n)
            self.assertAlmostEqual(lo, alt, places=4)
            self.assertAlmostEqual(hi, ust, places=4)

    def test_clopper_pearson(self):
        lo, hi = da.clopper_pearson(0, 10)
        self.assertEqual(lo, 0.0)
        self.assertAlmostEqual(hi, 1 - 0.025 ** 0.1, places=10)   # 0,3085
        lo, hi = da.clopper_pearson(5, 10)
        self.assertAlmostEqual(lo, 0.1871, places=4)
        self.assertAlmostEqual(hi, 0.8129, places=4)
        # Hesaplamalı deneydeki 10/67.500 için üst sınır %0,027.
        self.assertAlmostEqual(da.clopper_pearson(10, 67500)[1], 0.000272, places=6)
        self.assertEqual(da.clopper_pearson(7, 7)[1], 1.0)

    def test_uc_bolu_n(self):
        self.assertAlmostEqual(da.uc_bolu_n(630), 0.004762, places=6)

    def test_binom_kdf(self):
        self.assertEqual(da.binom_kdf(1, 10, 0.5), 11 / 1024)
        kesin = sum(math.comb(20, i) * 0.1 ** i * 0.9 ** (20 - i) for i in range(4))
        self.assertAlmostEqual(da.binom_kdf(3, 20, 0.1), kesin, places=12)   # ≈ 0,8670
        self.assertEqual(da.binom_kdf(-1, 5, 0.3), 0.0)
        self.assertEqual(da.binom_kdf(5, 5, 0.3), 1.0)


class McNemar(unittest.TestCase):
    def test_kesin_degerler(self):
        self.assertAlmostEqual(da.mcnemar_kesin(0, 6), 2 / 64, places=15)        # 0,03125
        self.assertAlmostEqual(da.mcnemar_kesin(1, 9), 2 * 11 / 1024, places=15)  # 0,0215
        self.assertEqual(da.mcnemar_kesin(5, 5), 1.0)
        self.assertEqual(da.mcnemar_kesin(0, 0), 1.0)
        self.assertEqual(da.mcnemar_kesin(3, 12), da.mcnemar_kesin(12, 3))
        # 0 ve 5 uyumsuz eş: p = 2/32 = 0,0625 (anlamlı değil).
        self.assertAlmostEqual(da.mcnemar_kesin(0, 5), 0.0625, places=15)


class SiraTestleri(unittest.TestCase):
    ROUNDING_TIMES = [  # Hollander & Wolfe (1973) s. 140; R friedman.test örneği
        [5.40, 5.50, 5.55], [5.85, 5.70, 5.75], [5.20, 5.60, 5.50], [5.55, 5.50, 5.40],
        [5.90, 5.85, 5.70], [5.45, 5.55, 5.60], [5.40, 5.40, 5.35], [5.45, 5.50, 5.35],
        [5.25, 5.15, 5.00], [5.85, 5.80, 5.70], [5.25, 5.20, 5.10], [5.65, 5.55, 5.45],
        [5.60, 5.35, 5.45], [5.05, 5.00, 4.95], [5.50, 5.50, 5.40], [5.45, 5.55, 5.50],
        [5.55, 5.55, 5.35], [5.45, 5.50, 5.55], [5.50, 5.45, 5.25], [5.65, 5.60, 5.40],
        [5.70, 5.65, 5.55], [6.30, 6.30, 6.25]]

    def test_friedman_ders_kitabi(self):
        f = da.friedman(self.ROUNDING_TIMES)
        self.assertAlmostEqual(f['chi2'], 11.143, places=3)   # Friedman chi-squared = 11.143
        self.assertEqual(f['sd'], 2)
        self.assertAlmostEqual(f['p'], 0.003805, places=6)    # p-value = 0.003805

    def test_friedman_tam_siralama(self):
        f = da.friedman([[30, 20, 10]] * 6)
        self.assertAlmostEqual(f['chi2'], 12.0, places=12)
        self.assertAlmostEqual(f['p'], math.exp(-6), places=12)
        self.assertAlmostEqual(f['kendall_w'], 1.0, places=12)
        self.assertTrue(math.isnan(da.friedman([[1, 1, 1]] * 4)['chi2']))

    def test_wilcoxon_kesin(self):
        # R wilcox.test(x, y, paired = TRUE) örneği (Hollander & Wolfe s. 29): V = 40.
        x = [1.83, 0.50, 1.62, 2.48, 1.68, 1.88, 1.55, 3.06, 1.30]
        y = [0.878, 0.647, 0.598, 2.05, 1.06, 1.29, 1.06, 3.14, 1.29]
        w = da.wilcoxon_isaretli(x, y)
        self.assertEqual(w['yontem'], 'kesin')
        self.assertEqual(w['w_arti'], 40.0)
        self.assertAlmostEqual(w['p'], 2 * 10 / 512, places=12)   # tek yönlü 0,01953
        self.assertEqual(da.wilcoxon_isaretli([1, 2, 3, 4, 5, 6])['p'], 2 / 64)

    def test_wilcoxon_esit_ve_sifir(self):
        w = da.wilcoxon_isaretli([10, 10, 10, 10, 10, 10, 0])
        self.assertEqual(w['sifir'], 1)
        self.assertEqual(w['n'], 6)
        self.assertEqual(w['yontem'], 'normal yaklaşım')
        # Elle: ortalama 10,5; varyans 22,75 - (216 - 6)/48 = 18,375; z_c = 10/sqrt(18,375)
        beklenen = 2 * 0.5 * math.erfc((10 / math.sqrt(18.375)) / math.sqrt(2))
        self.assertAlmostEqual(w['p'], beklenen, places=12)
        self.assertEqual(da.wilcoxon_isaretli([0, 0, 0])['p'], 1.0)

    def test_cochran_q(self):
        # k = 2 iken Cochran Q, süreklilik düzeltmesiz McNemar ki-karesine eşittir.
        a, b, c, d = 5, 7, 2, 6
        matris = [[1, 1]] * a + [[1, 0]] * b + [[0, 1]] * c + [[0, 0]] * d
        q = da.cochran_q(matris)
        self.assertAlmostEqual(q['q'], (b - c) ** 2 / (b + c), places=12)
        # Elle hesap: C = (4, 8, 12), N = 24, sum R^2 = 56 -> Q = 2*(3*224 - 576)/(72 - 56) = 12
        matris = [[1, 1, 1]] * 4 + [[0, 1, 1]] * 4 + [[0, 0, 1]] * 4
        q = da.cochran_q(matris)
        self.assertAlmostEqual(q['q'], 12.0, places=12)
        self.assertAlmostEqual(q['p'], math.exp(-6), places=12)
        self.assertTrue(math.isnan(da.cochran_q([[1, 1, 1], [0, 0, 0]])['q']))
        with self.assertRaises(ValueError):
            da.cochran_q([[1, 2, 0]])

    def test_bonferroni(self):
        self.assertEqual(da.bonferroni([0.01, 0.2, 0.5]), [0.03, 0.6000000000000001, 1.0])


class Anketler(unittest.TestCase):
    def test_sus(self):
        self.assertEqual(da.sus_puani([3] * 10), 50.0)
        self.assertEqual(da.sus_puani([5, 1] * 5), 100.0)
        self.assertEqual(da.sus_puani([1, 5] * 5), 0.0)
        self.assertEqual(da.sus_puani([4, 2] * 5), 75.0)
        # Tek maddeler (x-1): 4+3+4+2+3 = 16; çift maddeler (5-x): 4+3+4+3+2 = 16 -> 32 x 2,5 = 80
        self.assertEqual(da.sus_puani([5, 1, 4, 2, 5, 1, 3, 2, 4, 3]), 80.0)
        with self.assertRaises(ValueError):
            da.sus_puani([3] * 9)
        with self.assertRaises(ValueError):
            da.sus_puani([3] * 9 + [6])

    def test_ham_tlx(self):
        self.assertEqual(da.ham_tlx([10, 20, 30, 40, 50, 60]), 35.0)
        with self.assertRaises(ValueError):
            da.ham_tlx([10, 20, 30, 40, 50, 160])


class Yardimcilar(unittest.TestCase):
    def test_levenshtein(self):
        self.assertEqual(da.levenshtein('kitten', 'sitting'), 3)
        self.assertEqual(da.levenshtein('', 'abc'), 3)
        self.assertEqual(da.levenshtein('2093 skt', '2o93 skt'), 1)

    def test_ses_arka_plan(self):
        self.assertAlmostEqual(da.ses_arka_plan_duzelt(60, 50), 59.5424250944, places=8)
        self.assertIsNone(da.ses_arka_plan_duzelt(52, 50))

    def test_guc_ve_dogrusal_uydurma(self):
        xs = [1, 2, 5, 10, 20]
        a, b, r2 = da.guc_uydur(xs, [0.5 * x ** 1.3 for x in xs])
        self.assertAlmostEqual(a, 0.5, places=10)
        self.assertAlmostEqual(b, 1.3, places=10)
        self.assertAlmostEqual(r2, 1.0, places=10)
        m, c, r2 = da.dogrusal_uydur(xs, [2 * x + 1 for x in xs])
        self.assertAlmostEqual(m, 2.0, places=10)
        self.assertAlmostEqual(c, 1.0, places=10)

    def test_iletkenlik(self):
        self.assertAlmostEqual(da.iletkenlik_us(10000, 'ohm'), 100.0)
        self.assertAlmostEqual(da.iletkenlik_us(10, 'kohm'), 100.0)
        # Bölücü: adc yarı ölçekte -> R_fsr = R_olcum -> G = 1e6 / 10000
        self.assertAlmostEqual(da.iletkenlik_us(2047.5, 'adc', 10000, 4095), 100.0)
        self.assertEqual(da.iletkenlik_us(0, 'adc'), 0.0)
        with self.assertRaises(ValueError):
            da.iletkenlik_us(5, 'volt')

    def test_deger_normallestir(self):
        n = da.deger_normallestir
        self.assertEqual(n('500 Miligram'), n('500mg'))
        self.assertEqual(n('45,90 TL'), n('45.90'))
        self.assertEqual(n('03-2028'), n('03/2028'))
        self.assertNotEqual(n('500 mg'), n('50 mg'))

    def test_turkce_sayi_bicimi(self):
        self.assertEqual(da.sayi(67500, 0), '67.500')
        self.assertEqual(da.yuzde(0.0064, 2), '%0,64')
        self.assertEqual(da.p_yaz(0.0004), '< 0,001')


class SablonVeFikstur(unittest.TestCase):
    def test_sablonlar_betigin_sutunlarini_icerir(self):
        for ad, gerekli in da.GEREKLI_SUTUNLAR.items():
            baslik = (VERI / ad).read_text(encoding='utf-8').splitlines()[0].split(',')
            eksik = [s for s in gerekli if s not in baslik]
            self.assertEqual(eksik, [], f'{ad} şablonunda eksik sütun')

    def test_sablonlarda_veri_yok(self):
        for ad in da.GEREKLI_SUTUNLAR:
            satirlar = [s for s in (VERI / ad).read_text(encoding='utf-8').splitlines() if s.strip()]
            self.assertEqual(len(satirlar), 1, f'{ad} yalnız başlık satırı içermeli')

    def test_fiksturler_sentetik_etiketli(self):
        for ad in da.GEREKLI_SUTUNLAR:
            ilk = (FIKSTUR / ad).read_text(encoding='utf-8').splitlines()[0]
            self.assertTrue(ilk.startswith('# SENTETİK TEST VERİSİ — gerçek ölçüm değildir'), ad)

    def test_bos_sablon_hata_verir(self):
        kod, _, hata = calistir(['a', str(VERI / 'deney_a_okumalar.csv')])
        self.assertEqual(kod, 1)
        self.assertIn('veri satırı yok', hata)

    def test_eksik_sutun_hata_verir(self):
        with tempfile.TemporaryDirectory() as d:
            yol = Path(d) / 'x.csv'
            yol.write_text('foto_id,yol\nF1,1\n', encoding='utf-8')
            kod, _, hata = calistir(['a', str(yol)])
        self.assertEqual(kod, 1)
        self.assertIn('eksik sütun', hata)

    def test_noktali_virgul_ve_ondalik_virgul(self):
        with tempfile.TemporaryDirectory() as d:
            yol = Path(d) / 'b.csv'
            yol.write_text('olcum_turu;kosul;tekrar_no;deger;birim;arka_plan;model_degeri\n'
                           'kutle;tam;1;120,5;g;;\nkutle;tam;2;120,7;g;;\n', encoding='utf-8')
            kod, cikti, _ = calistir(['b', str(yol)])
        self.assertEqual(kod, 0)
        self.assertIn('120,60', cikti)


class DeneyA(unittest.TestCase):
    """Fikstür: SENTETİK TEST VERİSİ — gerçek ölçüm değildir."""

    @classmethod
    def setUpClass(cls):
        cls.tablo, cls.kayitlar, cls.otomatik = da.deney_a_oku(FIKSTUR / 'deney_a_okumalar.csv')
        cls.s = da.deney_a_analiz(cls.kayitlar)

    def test_sayimlar(self):
        self.assertTrue(self.tablo.sentetik)
        self.assertEqual(self.otomatik, 6)
        self.assertEqual({y: o['n'] for y, o in self.s['ozet'].items()}, {1: 12, 2: 12, 3: 12})
        self.assertEqual({y: o['ys'] for y, o in self.s['ozet'].items()}, {1: 2, 2: 4, 3: 1})
        self.assertEqual({y: o['ds'] for y, o in self.s['ozet'].items()}, {1: 8, 2: 8, 3: 7})
        self.assertEqual(self.s['ozet'][3]['ys_kesin_dil'], 0)   # tek hata çekinceliydi

    def test_mcnemar(self):
        m = self.s['mcnemar']
        self.assertEqual((m[(2, 'ys')]['b'], m[(2, 'ys')]['c']), (3, 0))
        self.assertAlmostEqual(m[(2, 'ys')]['p'], 0.25, places=15)
        self.assertEqual((m[(1, 'ys')]['b'], m[(1, 'ys')]['c']), (2, 1))
        self.assertEqual(m[(1, 'ys')]['p'], 1.0)

    def test_kosullu_ve_isi_haritasi(self):
        k = self.s['kosullu']
        self.assertEqual((k['bedel'], k['m_dogru']), (7, 8))
        self.assertEqual((k['ulasan'], k['m_yanlis']), (1, 4))
        self.assertAlmostEqual(k['azalma_nokta'], 4.0)
        self.assertEqual(self.s['isi'][2][('50', '40')], [3, 0, 3])
        self.assertEqual(self.s['isi'][3][('300', '40')], [0, 2, 3])
        self.assertEqual(self.s['kadraj'], (1, 8))

    def test_punto(self):
        _, _, en_kucuk = da.punto_analiz(FIKSTUR / 'deney_a_punto.csv')
        self.assertEqual(en_kucuk[(1, '10')], 8.0)
        self.assertEqual(en_kucuk[(1, '20')], 12.0)


class Komutlar(unittest.TestCase):
    """Uçtan uca; fikstürler SENTETİK TEST VERİSİDİR — gerçek ölçüm değildir."""

    def test_a_out_klasoru(self):
        with tempfile.TemporaryDirectory() as d:
            kod, cikti, _ = calistir(['a', str(FIKSTUR / 'deney_a_okumalar.csv'), '--punto',
                                      str(FIKSTUR / 'deney_a_punto.csv'), '--out', d])
            self.assertEqual(kod, 0)
            self.assertIn('SENTETİK TEST VERİSİ', cikti)
            self.assertIn('| 2 vs 3 | Yanlış seslendirme | 12 | 3 | 0 | 0,250 | 0,500 |', cikti)
            self.assertIn('| 50 lx | 1/3 · %67 | 3/3 · %0 |', cikti)
            self.assertTrue((Path(d) / 'deney_a_tablolar.md').exists())
            if da._matplotlib() is None:
                self.assertIn('matplotlib kurulu değil; grafik adımı atlandı', cikti)
            else:
                self.assertTrue((Path(d) / 'deney_a_isi_yanlis.png').exists())

    def test_b(self):
        kod, cikti, _ = calistir(['b', str(FIKSTUR / 'deney_b_tezgah.csv')])
        self.assertEqual(kod, 0)
        self.assertIn('| kutle | tam_cihaz | g | 5 | 120,20 ± 0,07 |', cikti)
        self.assertIn('| tambur_sesi | 30cm | 3 | 50,0 | 1/3 | 59,5 ± 0,0 |', cikti)

    def test_c(self):
        kal = da.csv_oku(FIKSTUR / 'deney_c_kalibrasyon.csv')
        bas = da.csv_oku(FIKSTUR / 'deney_c_basinc.csv')
        katsayilar, olcumler, disarida = da.deney_c_hesapla(kal, bas)
        self.assertAlmostEqual(katsayilar['FSR1']['b'], 1.1, places=6)
        self.assertEqual(disarida, 0)
        tepe = sorted(round(o['tepe'], 6) for o in olcumler.values() if o['govde'] == 'v84')
        self.assertEqual(tepe, [3.1, 3.2, 3.3])
        kod, cikti, _ = calistir(['c', str(FIKSTUR / 'deney_c_basinc.csv'), '--kalibrasyon',
                                  str(FIKSTUR / 'deney_c_kalibrasyon.csv')])
        self.assertEqual(kod, 0)
        self.assertIn('3/3 (≤ 4,3)', cikti)
        self.assertIn('| rahat | 3 | -6,20 |', cikti)

    def test_d(self):
        kod, cikti, _ = calistir(['d', str(FIKSTUR / 'deney_d_pilot.csv'), '--anket',
                                  str(FIKSTUR / 'deney_d_anket.csv')])
        self.assertEqual(kod, 0)
        self.assertIn('Q(2) = 12,000', cikti)
        self.assertIn('Friedman: χ²(2) = 12,000, p = 0,002', cikti)
        self.assertIn('| T – B0 | 6 | 21,0 | 0,031 | 0,094 | kesin |', cikti)
        self.assertIn('| Bileklik, koçlu | 6 | 100,00 [100,00 – 100,00] |', cikti)   # SUS
        kod, cikti, _ = calistir(['d', str(FIKSTUR / 'deney_d_pilot.csv'), '--grup', 'E'])
        self.assertEqual(kod, 0)
        self.assertIn('yalnız betimsel', cikti)
        self.assertNotIn('Friedman', cikti)

    def test_e(self):
        kod, cikti, _ = calistir(['e', str(FIKSTUR / 'deney_e_takton.csv')])
        self.assertEqual(kod, 0)
        self.assertIn('| Hepsi | 22/24 (%91,7) |', cikti)
        self.assertIn('sol → sag: 1', cikti)


if __name__ == '__main__':
    unittest.main()
