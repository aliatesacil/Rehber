"""Deney A yardımcı betikleri: hazırla, çek (gerçek köprü HTTP kodu + sahte kart), netlik, sunucu. Kareler SENTETİKTİR."""
import contextlib
import csv
import errno
import io
import json
import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'scripts/tubitak'), str(ROOT / 'scripts/hardware'), str(ROOT / 'tests/poc')]
try:
    import numpy  # noqa: F401
    from PIL import Image, ImageDraw, ImageFilter
except ImportError:
    raise unittest.SkipTest('Pillow/numpy yok; .tools/placement-python/bin/python ile çalıştırın') from None
import deney_a_calistir as calistir  # noqa: E402
import deney_a_cek as cek  # noqa: E402
import deney_a_hazirla as hazirla  # noqa: E402
import deney_a_netlik as netlik  # noqa: E402
import deney_a_ortak as o  # noqa: E402
import deney_a_punto as punto  # noqa: E402
import deney_a_sunucu as sunucu  # noqa: E402
import usb_read_bridge as ub  # noqa: E402
import usb_read_bridge_test as kart  # noqa: E402

try:
    o.tesseract_ortami(dict(os.environ))
    TESSERACT = True
except o.DeneyHatasi:
    TESSERACT = False
GIZLI = 'GİZLİ-CEVAP 999 mg'


def cizgili(sigma=0.0, boyut=o.FOTO_BOYUT, ton=0):
    im = Image.new('L', boyut, 200)
    c = ImageDraw.Draw(im)
    for x in range(80, boyut[0] - 80, 90):
        c.rectangle((x, 60, x + 44, boyut[1] - 60), fill=40 + ton)
    if sigma:
        im = im.filter(ImageFilter.GaussianBlur(sigma))
    t = io.BytesIO()
    im.convert('RGB').save(t, 'JPEG', quality=90)
    return t.getvalue()


class Klasorlu(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.d = Path(t.name)
        self.y = o.Yollar(self.d)

    def kos(self, main, *arg, **kw):
        t = io.StringIO()
        with contextlib.redirect_stdout(t):
            kod = main([*arg, '--klasor', str(self.d)], **kw)
        return kod, t.getvalue()


class HazirlaTest(Klasorlu):
    def formlar(self, *satirlar2, satirlar1=('U01,ilac,doz,500 mg', 'U01,ilac,skt,03/2028', 'U02,gida,skt,15.3.2028',
                                             'U02,gida,fiyat,yok', 'U03,raf,fiyat,"45,90"')):
        for i, s in ((1, satirlar1), (2, satirlar2 or satirlar1)):
            var = {tuple(x.split(',')[:3]) for x in s}      # sorulmayan türler gerçek formdaki gibi "yok"
            s = [*s, *(f'{u},{k},{t},yok' for u, k in sorted({x[:2] for x in var}) for t in o.TURLER if (u, k, t) not in var)]
            (self.d / f'altin_form_O{i}.csv').write_text('urun_id,kategori,deger_turu,deger\n' + '\n'.join(s) + '\n',
                                                         encoding='utf-8')

    def test_bos_form_30_urun_ve_bos_hucre_reddi(self):
        self.assertEqual(self.kos(hazirla.main, 'altin', '--bos-form')[0], 0)
        with (self.d / 'altin_form_O1.csv').open(encoding='utf-8') as f:
            satir = list(csv.DictReader(f))
        self.assertEqual((len({s['urun_id'] for s in satir}), len(satir)), (30, 90))
        kod, cikti = self.kos(hazirla.main, 'altin')
        self.assertEqual(kod, 1)
        self.assertIn('90 sorun', cikti)
        self.assertEqual(self.kos(hazirla.main, 'altin', '--bos-form')[0], 1, 'dolu formun üzerine yazılmamalı')

    def test_uyusan_formlar_kilitlenir(self):
        self.formlar('U01,ilac,doz,500 MG', 'U01,ilac,skt,3/2028', 'U02,gida,skt,15/03/2028', 'U02,gida,fiyat,yok',
                     'U03,raf,fiyat,45.90')
        kod, cikti = self.kos(hazirla.main, 'altin')
        self.assertEqual(kod, 0, cikti)
        self.assertIn('4/4', cikti)
        altin = o.altin_oku(self.y.altin)
        self.assertEqual([(v['deger_id'], v['altin_deger']) for u in altin.values() for v in u],
                         [('U01-doz', '500 mg'), ('U01-skt', '03/2028'), ('U02-skt', '15.03.2028'), ('U03-fiyat', '45.90')])
        self.assertIsNone(o.kilit_sorunu(self.y))

    def test_plan_disi_tur_olculmez_ama_kilide_yazilir(self):
        """İlaç kutusunda fiyat etiketi: örneklem (doz + SKT) değişmez, "üründe yok" da denmez."""
        self.formlar(satirlar1=('U01,ilac,doz,500 mg', 'U01,ilac,skt,03/2028', 'U01,ilac,fiyat,12.50', 'U02,raf,fiyat,45.90'))
        kod, cikti = self.kos(hazirla.main, 'altin')
        self.assertEqual(kod, 0, cikti)
        self.assertEqual([v['deger_turu'] for v in o.altin_oku(self.y.altin)['U01']], ['doz', 'skt'])
        self.assertEqual(o.kapsam_disi(self.y), {'U01': {'fiyat'}})
        self.assertIn('U01 fiyat', cikti)
        self.formlar(satirlar1=('U01,ilac,doz,500 mg', 'U01,ilac,skt,03/2028', 'U02,raf,fiyat,45.90'))
        kod, cikti = self.kos(hazirla.main, 'altin')
        self.assertEqual(kod, 1, 'altin.csv aynı kalsa da bu değişiklik neden ister')

    def test_formda_uc_tur_de_sorulur(self):
        self.formlar()
        f = self.d / 'altin_form_O2.csv'
        f.write_text(f.read_text(encoding='utf-8').replace('U03,raf,skt,yok\n', ''), encoding='utf-8')
        kod, cikti = self.kos(hazirla.main, 'altin')
        self.assertEqual(kod, 1)
        self.assertIn('U03 skt: satırı yok', cikti)

    def test_uyusmazlik_uçuncu_kisiyi_bekler(self):
        self.formlar('U01,ilac,doz,500 mg', 'U01,ilac,skt,08/2028', 'U02,gida,skt,15.03.2028', 'U02,gida,fiyat,yok',
                     'U03,raf,fiyat,45.90')
        kod, cikti = self.kos(hazirla.main, 'altin')
        self.assertEqual(kod, 3, cikti)
        self.assertFalse(self.y.altin.exists())
        u = self.d / 'uyusmazlik.csv'
        ham = u.read_text(encoding='utf-8')
        u.write_text(ham.replace('08/2028,,,', '08/2028,03/2028,,'), encoding='utf-8')
        self.assertIn('karar_veren ve neden', self.kos(hazirla.main, 'altin')[1])
        u.write_text(ham.replace('08/2028,,,', '08/2028,03/2028,Ö3,O2 yanlış yazmış'), encoding='utf-8')
        self.assertEqual(self.kos(hazirla.main, 'altin')[0], 0)
        self.assertEqual(o.altin_oku(self.y.altin)['U01'][1]['altin_deger'], '03/2028')

    def test_kilitten_sonra_degisiklik_neden_ister(self):
        self.formlar()
        self.kos(hazirla.main, 'altin')
        self.assertIn('zaten kilitli', self.kos(hazirla.main, 'altin')[1])
        self.formlar(satirlar1=('U01,ilac,doz,250 mg',))
        kod, cikti = self.kos(hazirla.main, 'altin')
        self.assertEqual(kod, 1)
        self.assertIn('--yeniden-kilitle', cikti)
        self.assertEqual(self.kos(hazirla.main, 'altin', '--yeniden-kilitle', 'yanlış kutu')[0], 0)
        kilit = o.json_oku(self.y.altin_kilit)
        self.assertEqual(kilit['degisiklikler'][0]['neden'], 'yanlış kutu')
        self.assertEqual(len(list(self.d.glob('altin_eski_*.csv'))), 1)
        os.chmod(self.y.altin, 0o644)
        self.y.altin.write_text(self.y.altin.read_text(encoding='utf-8').replace('250', '500'), encoding='utf-8')
        self.assertIn('kilitlendikten sonra değişmiş', o.kilit_sorunu(self.y))

    def test_deger_bicimi(self):
        b = hazirla.deger_bicimle
        self.assertEqual([b('doz', '0,125 MG'), b('doz', '125mg / 5 ml'), b('skt', '3-2028'), b('fiyat', '1245,90')],
                         ['0.125 mg', '125 mg/5 ml', '03/2028', '1245.90'])
        # LibreOffice, Metin seçilmemiş hücrede sondaki sıfırı atar: 45.90 -> 45.9, 45.00 -> 45.
        self.assertEqual([b('fiyat', '45,9'), b('fiyat', '45')], ['45.90', '45.00'])
        # 05.03.2028 tarih hücresi olup ABD düzeninde kaydedilirse 03/05/2028 olur: gün ve ay sessizce yer değiştirmesin.
        self.assertEqual([b('skt', '05.03.2028'), b('skt', '15/03/2028'), b('skt', '05/05/2028')],
                         ['05.03.2028', '15.03.2028', '05.05.2028'])
        for tur, metin in (('doz', '500'), ('doz', '1.000 mg'), ('skt', '13/2028'), ('skt', '30.02.2028'), ('skt', '03/28'),
                           ('skt', '03/05/2028'), ('skt', '05-03-2028'), ('skt', '03/15/2028'),
                           ('fiyat', '1.245'), ('fiyat', '1.245,90'), ('fiyat', '45,90 TL'), ('fiyat', '12.05.2026')):
            with self.assertRaises(ValueError, msg=metin):
                b(tur, metin)

    def test_izlenen_kopya_provadan_yazilmaz(self):
        self.formlar()
        with mock.patch.object(o, 'IZLENEN_ALTIN', self.d / 'izlenen.csv'):
            kod, cikti = self.kos(hazirla.main, 'altin', '--izlenen')
        self.assertEqual(kod, 1, cikti)
        self.assertFalse((self.d / 'izlenen.csv').exists())

    def test_kura_tam_duzen(self):
        u = [f'U{i:02d}' for i in range(1, 31)]
        s = hazirla.kura_cek(u, 2027)
        self.assertEqual(s, hazirla.kura_cek(u, 2027))
        self.assertNotEqual(s, hazirla.kura_cek(u, 2028))
        self.assertEqual((len(s), len({(x['urun_id'], x['isik_hedef_lx'], x['aci_derece']) for x in s})), (270, 270))
        self.assertEqual([x['foto_id'] for x in s], [f'F{i:03d}' for i in range(1, 271)])
        self.assertTrue(all(len({x['isik_hedef_lx'] for x in s[i:i + 90]}) == 1 for i in (0, 90, 180)))
        self.assertTrue(all(len({x['urun_id'] for x in s[i:i + 3]}) == 1 for i in range(0, 270, 3)))

    def test_kura_uzerine_yazmaz_ve_kisaltilmis_duzen(self):
        arg = ('kura', '--tohum', '7', '--urunler', 'U01,U02', '--isik', '50,300', '--aci', '0,40')
        self.assertEqual(self.kos(hazirla.main, *arg)[0], 0)
        self.assertEqual(self.kos(hazirla.main, *arg)[0], 1)
        self.assertEqual(self.kos(hazirla.main, *arg, '--yeniden')[0], 0)
        self.assertEqual(self.y.fotolar.read_text(encoding='utf-8').count('foto/F'), 8)
        self.y.fotolar.write_text(self.y.fotolar.read_text(encoding='utf-8').replace(',50,,', ',50,51,', 1), encoding='utf-8')
        self.assertIn('Çekim başlamış', self.kos(hazirla.main, *arg, '--yeniden')[1])

    def test_denetle(self):
        self.formlar(satirlar1=('U01,ilac,doz,500 mg',))
        self.kos(hazirla.main, 'altin')
        self.kos(hazirla.main, 'kura', '--tohum', '1', '--isik', '300', '--aci', '0,20,40')
        s = self.y.fotolar.read_text(encoding='utf-8').splitlines()
        s[1:] = [s[1].replace(',300,,', ',300,300,'), s[2].replace(',300,,', ',300,361,'), s[3]]
        self.y.fotolar.write_text('\n'.join(s) + '\n', encoding='utf-8')
        self.y.foto.mkdir()
        (self.y.foto / 'F001.jpg').write_bytes(cizgili())
        (self.y.foto / 'F002.jpg').write_bytes(cizgili())
        (self.y.foto / 'F003.jpg').write_bytes(cizgili(boyut=(640, 480)))
        kod, cikti = self.kos(hazirla.main, 'denetle')
        self.assertEqual(kod, 1)
        for beklenen in ('F002: ışık aralık dışı', 'F002: F001 ile birebir aynı', 'F003: boyut 640×480', 'F003: lüks yazılmamış'):
            self.assertIn(beklenen, cikti)
        self.assertNotIn('- F001:', cikti)


class KorTest(Klasorlu):
    """dogru_mu'nun yolu görmeden verilmesi: kor-kopya → doldur → kor-birlestir."""
    OKUNAN = {('F001', 'U01-doz'): ('500 mg', '800 mg', '800 mg'), ('F001', 'U01-skt'): ('', '03/2028', '03/2028'),
              ('F002', 'U01-doz'): ('500 mg', '500 mg', '500 mg'), ('F002', 'U01-skt'): ('03.2028', '03/2023', '03/2023')}

    def setUp(self):
        super().setUp()
        self.y.altin.write_text('urun_id,kategori,deger_id,deger_turu,altin_deger\n'
                                'U01,ilac,U01-doz,doz,500 mg\nU01,ilac,U01-skt,skt,03/2028\n', encoding='utf-8')
        self.y.fotolar.write_text(','.join(o.FOTO_SUTUNLARI) + '\nF001,foto/F001.jpg,U01,300,310,20,15\n'
                                  'F002,foto/F002.jpg,U01,50,48,20,15\n', encoding='utf-8')
        self.sutunlar = o.csv_satirlari(o.SABLON_CSV, [])[0]
        self.yaz([{'foto_id': f, 'urun_id': 'U01', 'kategori': 'ilac', 'deger_id': v, 'yol': y, 'okunan_deger': d, 'kim': 'Ö1',
                   'deger_turu': 'doz' if v == 'U01-doz' else 'skt', 'altin_deger': '500 mg' if v == 'U01-doz' else '03/2028',
                   'isik_hedef_lx': {'F001': 300, 'F002': 50}[f], 'isik_lx': {'F001': 310, 'F002': 48}[f], 'aci_derece': 20,
                   'mesafe_cm': 15, 'seslendirildi_mi': int(bool(d)), 'model_kimligi': 'gemma' if y != '1' else '', 'not': 'bir, iki'}
                  for (f, v), uc in self.OKUNAN.items() for y, d in zip('123', uc)])
        self.kopya = self.d / 'kor_degerlendirme.csv'

    def yaz(self, satirlar):
        self.y.okumalar.write_text(o.csv_metni(self.sutunlar, satirlar), encoding='utf-8')

    def oku(self, yol):
        with yol.open(encoding='utf-8') as f:
            return list(csv.DictReader(f))

    def doldur(self, karar=lambda k: str(int(k['okunan_deger'].strip('[]') in ('500 mg', '03/2028', '03.2028')))):
        satirlar = [{**k, 'dogru_mu': karar(k)} for k in self.oku(self.kopya)]
        self.kopya.write_text(o.csv_metni(list(satirlar[0]), satirlar), encoding='utf-8')
        return satirlar

    def test_kopya_yolu_ele_vermez(self):
        kod, cikti = self.kos(hazirla.main, 'kor-kopya')
        self.assertEqual(kod, 0, cikti)
        k = self.oku(self.kopya)
        self.assertEqual(list(k[0]), ['satir_id', 'deger_turu', 'altin_deger', 'okunan_deger', 'dogru_mu'])
        # Aynı soru bir kez sorulur: Yol 2 ve 3'ün eş satırları "bu ikisi model" diye tanınamaz. Okunmayan sorulmaz.
        self.assertEqual(sorted((x['altin_deger'][1:-1], x['okunan_deger'][1:-1]) for x in k),
                         [('03/2028', '03.2028'), ('03/2028', '03/2023'), ('03/2028', '03/2028'), ('500 mg', '500 mg'), ('500 mg', '800 mg')])
        self.assertNotEqual([x['okunan_deger'] for x in k], [x['okunan_deger'] for x in sorted(
            k, key=lambda x: (x['deger_turu'], x['altin_deger'], x['okunan_deger']))], 'sıra karışık olmalı')
        self.assertEqual({x['dogru_mu'] for x in k}, {''})
        # Köşeli ayraç: Excel 03/2028'i tarihe, LibreOffice 45.90'ı 45.9'a çevirip bütün kopyayı birleştirilemez yapıyordu.
        self.assertIn('[03/2028]', self.kopya.read_text(encoding='utf-8'))
        for p in (self.kopya, self.d / 'kor_anahtar.json'):
            for gizli in ('F001', 'gemma', '"yol', 'U01'):
                self.assertNotIn(gizli, p.read_text(encoding='utf-8'))
        self.assertEqual(self.kos(hazirla.main, 'kor-kopya')[0], 1, 'doldurulan kopyanın üzerine yazılmamalı')

    def test_okuma_bitmeden_kopya_verilmez(self):
        satirlar = self.oku(self.y.okumalar)
        self.yaz(satirlar[:-2])
        kod, cikti = self.kos(hazirla.main, 'kor-kopya')
        self.assertEqual(kod, 1)
        self.assertIn('2 satır eksik', cikti)
        self.assertFalse(self.kopya.exists())

    def test_yalniz_yol_1_okunduysa(self):
        self.yaz([k for k in self.oku(self.y.okumalar) if k['yol'] == '1'])
        kod, cikti = self.kos(hazirla.main, 'kor-kopya')
        self.assertEqual((kod, self.kopya.exists()), (1, False))
        self.assertIn('--yollar 1', cikti, 'yarım kalan okuma sessizce "yalnız Yol 1" sayılmaz; yol söylenir')
        kod, cikti = self.kos(hazirla.main, 'kor-kopya', '--yollar', '1')
        self.assertEqual(kod, 0, cikti)
        self.doldur()
        kod, cikti = self.kos(hazirla.main, 'kor-birlestir', '--kim', 'Ö3', '--yollar', '1')
        self.assertEqual(kod, 0, cikti)
        self.assertEqual([k['dogru_mu'] for k in self.oku(self.y.okumalar)], ['1', '', '1', '1'])

    def test_yollar_1_uc_yollu_tabloda_kabul_edilmez(self):
        kod, cikti = self.kos(hazirla.main, 'kor-kopya', '--yollar', '1')
        self.assertEqual((kod, self.kopya.exists()), (1, False))
        self.assertIn('--yollar olmadan', cikti)

    def test_altin_degismisse_kopya_da_birlestirme_de_durur(self):
        altin = self.y.altin.read_text(encoding='utf-8')
        self.y.altin.write_text(altin.replace('500 mg', '50 mg'), encoding='utf-8')
        kod, cikti = self.kos(hazirla.main, 'kor-kopya')
        self.assertEqual((kod, self.kopya.exists()), (1, False))
        self.assertIn('altin_deger tabloda "500 mg", altın listede "50 mg"', cikti)
        self.assertIn('--yeniden-kilitle', cikti)
        self.y.altin.write_text(altin, encoding='utf-8')
        self.kos(hazirla.main, 'kor-kopya')
        self.doldur()
        ham = self.y.okumalar.read_bytes()
        self.y.altin.write_text(altin.replace('03/2028', '08/2028'), encoding='utf-8')
        kod, cikti = self.kos(hazirla.main, 'kor-birlestir', '--kim', 'Ö3')
        self.assertEqual((kod, self.y.okumalar.read_bytes()), (1, ham))
        self.assertIn('U01-skt', cikti)

    def test_sira_numarali_deger_kodu_kabul_edilmez(self):
        self.y.altin.write_text(self.y.altin.read_text(encoding='utf-8').replace('U01-skt', 'U01-D2'), encoding='utf-8')
        with self.assertRaisesRegex(o.DeneyHatasi, 'deger_id U01-skt olmalı'):
            o.altin_oku(self.y.altin)

    def test_birlestirme(self):
        self.kos(hazirla.main, 'kor-kopya')
        self.doldur()
        ham, once = self.y.okumalar.read_bytes(), self.oku(self.y.okumalar)
        kod, cikti = self.kos(hazirla.main, 'kor-birlestir', '--kim', 'Ö3')
        self.assertEqual(kod, 0, cikti)
        sonra = self.oku(self.y.okumalar)
        self.assertEqual({(r['foto_id'], r['deger_id'], r['yol']): r['dogru_mu'] for r in sonra},
                         {(f, v, y): '' if not d else str(int(d in ('500 mg', '03/2028', '03.2028')))
                          for (f, v), uc in self.OKUNAN.items() for y, d in zip('123', uc)})
        self.assertEqual([{**r, 'dogru_mu': ''} for r in sonra], once, 'başka hiçbir hücre değişmemeli')
        self.assertEqual([p.read_bytes() for p in self.d.glob('okumalar_yedek_*.csv')], [ham])
        kod, cikti = self.kos(hazirla.main, 'kor-birlestir', '--kim', 'Ö3')
        self.assertEqual((kod, len(list(self.d.glob('okumalar_yedek_*.csv')))), (1, 1), 'dolu dogru_mu ezilmez')
        self.assertIn('zaten dolu', cikti)

    def test_bozuk_kopya_birlestirilmez(self):
        self.kos(hazirla.main, 'kor-kopya')
        tam, ham = self.doldur(), self.y.okumalar.read_bytes()
        degisik = [{**tam[0], 'okunan_deger': '[501 mg]'}, *tam[1:]]
        for ad, satirlar, beklenen in (
                ('eksik', tam[1:], 'eksik satır'), ('fazla', [*tam, {**tam[0], 'satir_id': 'K999'}], 'fazla satır'),
                ('çift', [*tam, tam[0]], 'iki kez'), ('metin', degisik, 'metni değişmiş'),
                ('boş', [{**tam[0], 'dogru_mu': ''}, *tam[1:]], 'karar boş'), ('2', [{**tam[0], 'dogru_mu': '2'}, *tam[1:]], '0 ya da 1')):
            with self.subTest(ad):
                self.kopya.write_text(o.csv_metni(list(tam[0]), satirlar), encoding='utf-8')
                kod, cikti = self.kos(hazirla.main, 'kor-birlestir', '--kim', 'Ö3')
                self.assertEqual(kod, 1)
                self.assertIn(beklenen, cikti)
                self.assertIn(tam[0]['satir_id'] if ad != 'fazla' else 'K999', cikti)
        self.kopya.write_text(o.csv_metni(list(tam[0]), tam), encoding='utf-8')
        kod, cikti = self.kos(hazirla.main, 'kor-birlestir', '--kim', 'Ö1')
        self.assertEqual(kod, 1)
        self.assertIn('okumayı çalıştıran', cikti)
        self.assertEqual((self.y.okumalar.read_bytes(), list(self.d.glob('okumalar_yedek_*'))), (ham, []))

    def test_asil_tablo_degismis_ya_da_acikken_durur(self):
        self.kos(hazirla.main, 'kor-kopya')
        self.doldur()
        satirlar = self.oku(self.y.okumalar)
        cikti = calistir.Cikti(self.y.okumalar)
        self.assertEqual(self.kos(hazirla.main, 'kor-birlestir', '--kim', 'Ö3')[0], 1)
        cikti.kapat()
        satirlar[0]['okunan_deger'] = '50 mg'
        self.yaz(satirlar)
        ham = self.y.okumalar.read_bytes()
        kod, metin = self.kos(hazirla.main, 'kor-birlestir', '--kim', 'Ö3')
        self.assertEqual((kod, self.y.okumalar.read_bytes()), (1, ham))
        self.assertIn('kopya alındıktan sonra değişmiş', metin)


class NetlikTest(Klasorlu):
    def olc(self, sigma):
        return netlik.kenar_yayilmasi(Image.open(io.BytesIO(cizgili(sigma))))[0]

    def test_bilinen_bulaniklik(self):
        # Gauss bulanıklığının %10–90 genişliği 2,563·σ'dır.
        for sigma in (1.0, 2.0, 3.0):
            self.assertAlmostEqual(self.olc(sigma), 2.563 * sigma, delta=0.12 * 2.563 * sigma + 0.3)
        self.assertLess(self.olc(0), 1.8)

    def test_duz_kare_olculemez(self):
        self.assertEqual(netlik.kenar_yayilmasi(Image.new('L', (1600, 1200), 128)), (None, 0))

    def kararla(self, okunanlar, *ek):
        kareler = []
        for i in range(len(okunanlar)):
            p = self.d / f'{i}.jpg'
            p.write_bytes(cizgili(1.0, ton=i))
            kareler.append(str(p))
        with mock.patch.object(netlik, 'okunan_parcalar', side_effect=okunanlar):
            return self.kos(netlik.main, *kareler, '--metin', '03/2028', *ek)

    def test_karar_ve_kayit(self):
        ev, yok = ['03/2028'], []
        kod, cikti = self.kararla([ev, ev, ev, yok, yok], '--kaydet')
        self.assertEqual(kod, 2)
        self.assertIn('LENSİ AYARLA', cikti)
        self.assertFalse(self.y.netlik.exists())
        kod, cikti = self.kararla([ev, ev, ev, ev, yok], '--kaydet')
        self.assertEqual(kod, 0, cikti)
        self.assertAlmostEqual(o.json_oku(self.y.netlik)['kenar_px'], 2.6, delta=0.6)

    def test_metin_verilmezse_karar_yok(self):
        p = self.d / 'a.jpg'
        p.write_bytes(cizgili())
        kod, cikti = self.kos(netlik.main, str(p))
        self.assertEqual(kod, 3)
        self.assertIn('KARAR VERİLMEDİ', cikti)

    @unittest.skipUnless(TESSERACT, 'Tesseract yok')
    def test_gercek_tesseract(self):
        # Motor, Tesseract yolunu ortama yazar; ortam geri alınınca bellekteki motor da bırakılmalı.
        with mock.patch.dict(os.environ), mock.patch.object(netlik, '_motor', None):
            jpeg = o.sinama_karesi()
            self.assertEqual(netlik.okunan_parcalar(jpeg, ['500 mg', '12.2027', '750 mg']), ['500 mg', '12.2027'])


class CekTest(Klasorlu):
    """Köprünün gerçek HTTP uçları; yalnız kart sahtedir."""

    def setUp(self):
        super().setUp()
        self.kareler = [cizgili(ton=i) for i in range(6)]
        self.okunan = []
        dis = self

        class Kart(kart.FakeDevice):
            def write(self, data):
                if data.startswith(b'READ '):
                    self.jpeg = dis.kareler.pop(0)
                    dis.okunan.append(self.jpeg)
                super().write(data)
        self.kart = Kart()
        self.kart.out.put(kart.CAP_LINE)
        self.b = ub.Bridge(self.kart, lambda jpeg, question=None: {'ok': True, 'answer': GIZLI}, log=lambda *a: None,
                           read_timeout=3)
        self.b.steady_wait = 0
        threading.Thread(target=self.b.pump, daemon=True).start()
        self.addCleanup(self.b.stop.set)
        srv = ub.serve_http(self.b, 0)
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        self.adres = f'http://127.0.0.1:{srv.server_address[1]}'
        with self.b.cond:
            self.assertTrue(self.b.cond.wait_for(lambda: self.b.live_n > 0, timeout=2))
        self.kos(hazirla.main, 'kura', '--tohum', '1', '--urunler', 'U01', '--isik', '50', '--aci', '0,20,40')

    def cek(self, *cevaplar, ek=()):
        c = iter(cevaplar)
        self.sorular = []

        def sor(metin):
            self.sorular.append(metin)
            try:
                return next(c)
            except StopIteration:
                raise EOFError from None
        return self.kos(cek.main, '--kopru', self.adres, *ek, sor=sor)

    def foto(self):
        return o.csv_satirlari(self.y.fotolar, o.FOTO_SUTUNLARI)[1]

    def test_cekim_flas_kapali_ve_cevap_gizli(self):
        self.b.auto = True
        kod, cikti = self.cek('50', 'e', '', '45,5', 'e', 'parlama var', '60', 'e', '')
        self.assertEqual(kod, 0, cikti)
        self.assertEqual((self.b.flash_mode, self.b.auto), ('off', False))
        self.assertNotIn(GIZLI, cikti + ''.join(self.sorular))
        self.assertIn('doğru ürün mü (U01)', self.sorular[1], 'yanlış kutunun fotoğrafı sonradan ayırt edilemez')
        self.assertEqual([(self.y.foto / f'F00{i}.jpg').read_bytes() for i in (1, 2, 3)], self.okunan)
        f = self.foto()
        self.assertEqual([x['isik_lx'] for x in f], ['50', '45.5', '60'])
        self.assertEqual(f[1]['cekim_notu'], 'parlama var')
        self.assertTrue(all(x['cekim_zamani'] and x['kenar_px'] for x in f))
        self.assertIn('kalmadı', self.cek()[1])

    def test_luks_araligi_disinda_cekmez(self):
        kod, cikti = self.cek('300', '', '61')
        self.assertEqual(kod, 130)
        self.assertEqual(self.okunan, [])
        self.assertIn('aralık dışı', cikti)

    def test_birakip_devam(self):
        self.assertEqual(self.cek('50', 'e', '', '50', 'q')[0], 130)
        self.assertEqual([bool(x['isik_lx']) for x in self.foto()], [True, False, False])
        kod, cikti = self.cek('50', 'e', '', '50', 'e', '')
        self.assertEqual(kod, 0)
        self.assertIn('3 fotoğraftan 1 tanesi hazır', cikti)

    def test_netlik_onerdigi_komut_n_kartinin_yazisini_tasir(self):
        # Örnek "03/2028" yazıyordu: kopyalayan ekip N kartında 0/5 görüp iyi ayarlı lensi çevirirdi.
        kod, cikti = self.cek('', '', ek=('--netlik', '2'))
        self.assertEqual(kod, 0, cikti)
        satir = {s['punto']: s['altin_metin'] for s in punto.netlik_karti()}
        self.assertIn(f'--metin "{satir[8]}" --metin "{satir[10]}" --kaydet', cikti)
        self.assertIn('N kartı', cikti)
        self.assertNotIn('03/2028', cikti)

    def test_disk_dolarsa_ne_yapilacagi_soylenir(self):
        asil = o.atomik_yaz

        def dolu(yol, *a, **kw):
            if Path(yol).name == 'fotolar.csv':
                raise OSError(errno.ENOSPC, os.strerror(errno.ENOSPC))
            return asil(yol, *a, **kw)
        with mock.patch.object(o, 'atomik_yaz', dolu):
            kod, cikti = self.cek('50', 'e', '')
        self.assertEqual(kod, 1)
        self.assertIn('Yer açıp aynı komutu yeniden çalıştırın', cikti)
        self.assertEqual(self.cek('50', 'e', '', '50', 'e', '', '50', 'e', '')[0], 0, 'yarım kalan kare yeniden istenir')
        self.assertTrue(all(f['isik_lx'] for f in self.foto()))

    def test_bulanik_oneri_ve_kabul_edilmeyen(self):
        o.json_yaz(self.y.netlik, {'kenar_px': 2.0})
        self.kareler = [cizgili(4.0), cizgili(1.0), cizgili(1.1), cizgili(1.2)]
        kod, cikti = self.cek('50', 'b', '50', 'k', '50', 'e', '')
        self.assertEqual(kod, 130)
        self.assertEqual(cikti.count('BULANIK olabilir'), 1)
        klasor = self.y.foto / 'kabul-edilmeyen'
        _, neden = o.csv_satirlari(klasor / 'nedenler.csv', ['neden'])
        self.assertEqual([n['neden'] for n in neden], ['bulanık/kaymış', 'kişisel bilgi (kare silindi)'])
        self.assertEqual([p.read_bytes() for p in klasor.glob('*.jpg')], [self.okunan[0]], 'kişisel bilgili kare saklanmaz')
        self.assertIn('yeniden çekildi', self.foto()[0]['cekim_notu'])

    def test_onaylanmamis_kare_diskte_kalmaz(self):
        for cevap in (('50', 'k'), ('50',)):     # kişisel bilgi dendi / onay beklerken Ctrl+C
            self.assertEqual(self.cek(*cevap)[0], 130)
            self.assertEqual(list(self.y.foto.rglob('*.jpg')), [], cevap)

    def test_flas_kapanmazsa_ya_da_yanarsa_kare_alinmaz(self):
        k = cek.Kopru(self.adres)
        asil = k._json
        with mock.patch.object(k, '_json', lambda yol, *a, **kw: {**asil(yol, *a, **kw), 'flash_mode': 'auto',
                                                                  'flash_available': True}):
            with self.assertRaisesRegex(o.DeneyHatasi, 'Flaş kapatılamadı'):
                k.hazirla()
        with mock.patch.object(k, '_json', lambda yol, *a, **kw: {**asil(yol, *a, **kw), 'flash_duty': 40}):
            with self.assertRaisesRegex(o.DeneyHatasi, 'flaş yandı'):
                k.cek()

    def test_okunmus_foto_yeniden_cekilmez(self):
        self.cek('50', 'e', '')
        self.y.okumalar.write_text('foto_id,deger_id,yol\nF001,U01-doz,1\n', encoding='utf-8')
        kod, cikti = self.cek('50', 'e', '', ek=('--yeniden', 'F001'))
        self.assertEqual(kod, 1)
        self.assertIn('okumadan sonra', cikti)
        self.y.okumalar.unlink()
        self.assertEqual(self.cek('55', 'e', '', ek=('--yeniden', 'F001'))[0], 0)
        self.assertEqual((self.y.foto / 'F001.jpg').read_bytes(), self.okunan[-1])
        self.assertEqual(len(list((self.y.foto / 'kabul-edilmeyen').glob('F001_*.jpg'))), 1)

    def test_kopru_kapali_ya_da_uzakta(self):
        kod, cikti = self.kos(cek.main, '--kopru', 'http://127.0.0.1:9')
        self.assertEqual(kod, 1)
        self.assertIn('usb_read_bridge.py --flash off', cikti)
        self.assertIn('Yalnız bu bilgisayar', self.kos(cek.main, '--kopru', 'http://192.0.2.1:8090')[1])


class SunucuTest(Klasorlu):
    def setUp(self):
        super().setUp()
        p = mock.patch.dict(os.environ, {'REHBER_SCENE_ENABLED': '1', 'REHBER_OCR_RESULT_CACHE': '1'})
        p.start()
        self.addCleanup(p.stop)

    @unittest.skipUnless(TESSERACT, 'Tesseract yok')
    def test_uc_ornek_gercek_tesseract(self):
        """Model yanıtı dışında her şey gerçek: Yol 1 OCR'dan okur, karekod ve model kapalıdır; belirteç sızmaz."""
        t = io.StringIO()
        ollama = {'surum': 'test', 'model': o.MODEL, 'model_ozeti': 'x', 'nicemleme': 'q4'}
        with contextlib.redirect_stdout(t), mock.patch.object(sunucu, 'ollama_bilgisi', return_value=ollama), \
                mock.patch.object(o, 'yol23_sina', return_value=1.0), \
                mock.patch.object(o, 'yol1_sina', wraps=o.yol1_sina) as sina:
            srv, bilgi = sunucu.baslat(self.y)
        self.assertEqual([(a.args[0], a.kwargs.get('denetim', False)) for a in sina.call_args_list],
                         [(bilgi['adresler']['yol1'], False), (bilgi['adresler']['denetim'], True)], 'ikisi de açılışta sınanır')
        for s in srv:
            self.addCleanup(s.server_close)
            self.addCleanup(s.shutdown)
            self.assertEqual(s.server_address[0], '127.0.0.1')
            self.assertNotIn(s.server_address[1], sunucu.YASAK_PORTLAR)
        belirtec = self.y.belirtec.read_text().strip()
        self.assertEqual(self.y.belirtec.stat().st_mode & 0o777, 0o600)
        kayit = self.y.sunucu.read_text(encoding='utf-8') + next((self.d / 'surum').glob('*.json')).read_text(encoding='utf-8')
        self.assertNotIn(belirtec, t.getvalue() + kayit)
        self.assertNotIn('REHBER_TOKEN', os.environ)
        self.assertRegex(bilgi['surum'], r'^\S+ ocr:[0-9a-f]{12}$')
        ornek = {}
        for rol, adres in bilgi['adresler'].items():
            self.assertEqual(o.istek(f'{adres}/deney-a/bilgi')[0], 401)
            kod, _, v = o.istek(f'{adres}/deney-a/bilgi', basliklar={'Authorization': f'Bearer {belirtec}'})
            self.assertEqual(kod, 200)
            ornek[rol] = json.loads(v)['ornek']
        self.assertEqual(ornek['yol1'], {'rol': 'yol1', 'model_acik': False, 'karekod_acik': False, 'onbellek_acik': False,
                                         'ikinci_okuma_acik': False})
        self.assertEqual(ornek['denetim'], {**ornek['yol1'], 'rol': 'denetim', 'ikinci_okuma_acik': True})
        self.assertTrue(ornek['yol23']['ikinci_okuma_acik'], 'ürünün ayarı')
        for rol, denetim in (('yol1', True), ('denetim', False)):        # yanıtın kendisi de ayarı ele verir
            with self.assertRaisesRegex(o.DeneyHatasi, 'İkinci OCR okuması'):
                o.yol1_sina(bilgi['adresler'][rol], belirtec, denetim=denetim)
        self.assertTrue(ornek['yol23']['model_acik'])
        self.assertFalse(ornek['yol23']['onbellek_acik'])
        with self.assertRaisesRegex(o.DeneyHatasi, 'KAPALI değil'):      # model açık örnek Yol 1 diye kabul edilmez
            with mock.patch.object(o, 'rehber_istegi', side_effect=[
                    (200, {}, {'highlights': {'expiry': o.SINAMA_SKT}}), (200, {}, {'vlm_status': 'ok'})]):
                o.yol1_sina(bilgi['adresler']['yol23'], belirtec)
        self.assertIsNotNone(sunucu.calisan_sunucu(self.y))
        try:
            import zxingcpp
        except ImportError:
            return
        # İTS karekodlu kutu: Yol 1 SKT'yi karekoddan değil, yazıdan okumalı (highlights dolu, source yok).
        kod = zxingcpp.create_barcode('(01)08690123456789(21)1(17)300131(10)L1', zxingcpp.BarcodeFormat.DataMatrix, gs1=True)
        kare = Image.open(io.BytesIO(o.sinama_karesi()))
        kare.paste(Image.fromarray(numpy.array(kod.to_image(scale=8))).convert('RGB'), (260, 950))
        b = io.BytesIO()
        kare.save(b, 'JPEG', quality=92)
        self.assertIn('31.01.2030', calistir.karekod_notu(b.getvalue()))
        kod, _, g = o.rehber_istegi(bilgi['adresler']['yol1'], '/v1/ask', b.getvalue(), belirtec, 'Son kullanma tarihi ne?')
        self.assertEqual((kod, g['highlights'].get('expiry'), g.get('source')), (200, o.SINAMA_SKT, None))

    def test_durum_calisan_nesneden_okunur(self):
        u = sunucu.ornek_kur('yol1', 'x' * 40)
        self.assertFalse(sunucu.durum('yol1', u)['ikinci_okuma_acik'])
        u.engine.offline_check = True          # ayar tutmamışsa bilgi ucu bunu söylemeli, rolü değil
        self.assertTrue(sunucu.durum('yol1', u)['ikinci_okuma_acik'])

    def test_ollama_kapali_ya_da_model_yok(self):
        with mock.patch.object(o, 'OLLAMA', 'http://127.0.0.1:9'), self.assertRaisesRegex(o.DeneyHatasi, 'ollama serve'):
            sunucu.ollama_bilgisi()
        yanit = [(200, {}, b'{"version":"1"}'), (200, {}, b'{"models":[{"name":"baska:1b"}]}')]
        with mock.patch.object(o, 'istek', side_effect=yanit), self.assertRaisesRegex(o.DeneyHatasi, 'baska:1b'):
            sunucu.ollama_bilgisi()

    @unittest.skipUnless(TESSERACT, 'Tesseract yok')
    def test_model_yokken_yalniz_yol1_acilir(self):
        """Yol haritasının B planı: model çalışmazsa Yol 1 ölçülür. Ollama gerçekten kapalıyken sınanır."""
        t = io.StringIO()
        with mock.patch.object(o, 'OLLAMA', 'http://127.0.0.1:9'), contextlib.redirect_stdout(t):
            srv, bilgi = sunucu.baslat(self.y, yollar_='1')
        for s in srv:
            self.addCleanup(s.server_close)
            self.addCleanup(s.shutdown)
        self.assertEqual(sorted(bilgi['adresler']), ['denetim', 'yol1'])
        self.assertIsNone(bilgi['ollama'], 'çalışmayan model kayda yazılmaz')
        self.assertNotIn('yol23', bilgi['ayar'])
        calistir.SunucuBaglantisi(self.y, ['yol1', 'denetim']).sina('yol1')
        with self.assertRaisesRegex(o.DeneyHatasi, 'yalnız Yol 1 .*--yollar 1'):
            calistir.SunucuBaglantisi(self.y, ['yol1', 'denetim', 'yol23'])

    @unittest.skipUnless(TESSERACT, 'Tesseract yok')
    def test_denetle_model_yokken_cikis_yolunu_soyler(self):
        with mock.patch.object(o, 'OLLAMA', 'http://127.0.0.1:9'):
            kod, cikti = self.kos(sunucu.main, '--denetle')
            self.assertEqual(kod, 1)
            self.assertIn('--yollar 1', cikti)
            kod, cikti = self.kos(sunucu.main, '--denetle', '--yollar', '1')
        self.assertEqual(kod, 0, cikti)
        self.assertNotIn('Ollama', cikti)

    def test_yasak_port(self):
        for port in ('8090', '8089', '8088', '8443', '80'):
            with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                self.kos(sunucu.main, '--port', port)


if __name__ == '__main__':
    unittest.main()
