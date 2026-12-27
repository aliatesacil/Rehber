"""deney_a_calistir.py uçtan uca testi: sahte bir yerel sunucuyla (SENTETİK yanıtlar, gerçek ölçüm değildir)."""
import csv
import io
import json
import os
import re
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/tubitak'))
try:
    from PIL import Image
    import deney_a_calistir as c
    import deney_a_ortak as o
except (ImportError, SystemExit):
    raise unittest.SkipTest('Pillow yok; .tools/placement-python/bin/python ile çalıştırın') from None

SCRIPT = ROOT / 'scripts/tubitak/deney_a_calistir.py'
BELIRTEC = 'x' * 40


def kare(ton):
    t = io.BytesIO()
    Image.new('RGB', o.FOTO_BOYUT, (ton, 90, 90)).save(t, 'JPEG')
    return t.getvalue()


class FakeServer(BaseHTTPRequestHandler):
    """deney_a_sunucu.py'nin üç örneği yerine; `ayar` sınıfın o anki davranışıdır.

    Kurgu: iki Tesseract kanalı dozda ayrılır (500 mg / 50 mg), SKT'de uyuşur; Gemma dozu 800 mg okur. Bu kurguda gerçek
    uygulama da aynı satırları verir: SozlesmeTest ikisini karşılaştırır. Yanıtı değiştiren o testi de çalıştırsın."""
    ayar = {}
    sorular = []

    def log_message(self, *a):
        pass

    def _yaz(self, kod, body, basliklar=None, kes=False):
        raw = json.dumps(body).encode('utf-8')
        self.send_response(kod)
        for k, v in {'Content-Type': 'application/json', 'Content-Length': str(len(raw)), **(basliklar or {})}.items():
            self.send_header(k, v)
        try:
            self.end_headers()
            self.wfile.write(raw[:20] if kes else raw)
        except ConnectionError:      # istemci zaman aşımıyla ya da Ctrl+C ile gitti
            self.close_connection = True
        if kes:
            self.close_connection = True

    def do_GET(self):
        rol = self.server.rol
        if self.headers.get('Authorization') != f'Bearer {BELIRTEC}':
            return self._yaz(401, {})
        ornek = {'rol': rol, 'model_acik': rol == 'yol23', 'karekod_acik': rol == 'yol23', 'onbellek_acik': False,
                 'ikinci_okuma_acik': rol != 'yol1'}
        ornek.update(self.ayar.get('ornek', {}).get(rol, {}))
        return self._yaz(200, {'surum': self.ayar.get('surum', 'test ocr:000000000000'),
                               'kod_ozeti': self.ayar.get('kod') or o.kod_ozeti()[0], 'ornek': ornek})

    def do_POST(self):
        veri = self.rfile.read(int(self.headers.get('Content-Length', 0)))
        assert self.headers['Authorization'] == f'Bearer {BELIRTEC}'
        assert len(self.headers['X-Request-Id']) == 32
        u, rol = urlparse(self.path), self.server.rol
        q = parse_qs(u.query).get('question', [''])[0]
        if veri == o.sinama_karesi():     # çalıştırıcının kendi sınaması
            if u.path == '/v1/ask':
                return self._yaz(200, {'ok': True, 'highlights': {'expiry': o.SINAMA_SKT},
                                       **({'offline_check': 'agree'} if rol == 'denetim' else {})})
            if rol != 'yol23':
                return self._yaz(200, {'vlm_status': 'disabled'})
            if self.ayar.get('model_bozuk'):
                return self._yaz(200, {'source': 'ocr-fallback', 'vlm_status': 'connection'})
            return self._yaz(200, {'source': 'vlm+ocr', 'vlm_status': 'ok', 'vlm_model': o.MODEL})
        FakeServer.sorular.append((rol, u.path, q))
        n = len(FakeServer.sorular)
        if self.ayar.get('kes') == n:     # yanıt okunurken bağlantı kopar
            return self._yaz(200, {'ok': True, 'dolgu': 'x' * 200}, kes=True)
        if self.ayar.get('yavas') == n:
            time.sleep(1.5)
        if u.path == '/v1/ask':
            intent = {'Doz ne?': 'dosage', 'Son kullanma tarihi ne?': 'expiry'}.get(q, 'other')
            if self.ayar.get('yol1') == 'gs1' and intent == 'expiry':
                return self._yaz(200, {'ok': True, 'source': 'gs1', 'answer': 'Karekoda göre'}, {'X-Detected-Intent': intent})
            if self.ayar.get('yol1') == 'yazi_yok':
                return self._yaz(422, {'error': 'no_text', 'aim': 'closer'}, {'X-Detected-Intent': intent})
            if rol == 'denetim':          # ürün: uyuşmayan değer highlights'tan da silinir
                return self._yaz(200, {'ok': True, 'answer': '…', 'offline_check': 'differ' if intent == 'dosage' else 'agree',
                                       'highlights': {'dosage': None, 'expiry': '03/2028'}, 'aim': 'ok'},
                                 {'X-Detected-Intent': intent})
            return self._yaz(200, {'ok': True, 'answer': '…', 'highlights': {'dosage': '500 mg', 'expiry': '03/2028'},
                                   'aim': 'ok'}, {'X-Detected-Intent': intent, 'X-Aim': 'right'})
        n_d = sum(1 for s in FakeServer.sorular if s[1] == '/v1/describe')
        if self.ayar.get('model_bozuk') or n_d == 1:   # ilk istek: model yanıt vermedi → betik bir kez yinelemeli
            return self._yaz(200, {'ok': True, 'source': 'ocr-fallback', 'vlm_status': 'timeout', 'speech': '',
                                   'critical_values': []})
        return self._yaz(200, {
            'ok': True, 'source': 'vlm+ocr', 'vlm_status': 'ok', 'vlm_model': o.MODEL, 'retake_advice': 'closer',
            'speech': 'Elinde bir ilaç kutusu var. Doz bilgisini doğrulayamadım, bu yüzden söylemiyorum. '
                      'Son kullanma tarihi 03/2028.',
            'critical_values': [{'kind': 'dosage', 'value': '800 mg', 'status': 'conflict'},
                                {'kind': 'expiry', 'value': '03/2028', 'status': 'verified'}]})


class Duzenek(unittest.TestCase):
    def setUp(self):
        FakeServer.ayar, FakeServer.sorular = {}, []
        self.srv = {}
        for rol in ('yol1', 'denetim', 'yol23'):
            s = self.srv[rol] = ThreadingHTTPServer(('127.0.0.1', 0), FakeServer)
            s.rol = rol
            threading.Thread(target=s.serve_forever, args=(0.02,), daemon=True).start()
            self.addCleanup(s.server_close)
            self.addCleanup(s.shutdown)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        self.y = o.Yollar(self.d)
        self.y.foto.mkdir()
        for i in (1, 2):
            (self.y.foto / f'F00{i}.jpg').write_bytes(kare(40 * i))
        self.y.fotolar.write_text('foto_id,dosya,urun_id,isik_hedef_lx,isik_lx,aci_derece,mesafe_cm\n'
                                  'F001,foto/F001.jpg,U01,300,310,20,15\nF002,foto/F002.jpg,U01,50,48,20,15\n',
                                  encoding='utf-8')
        self.y.altin.write_text('urun_id,kategori,deger_id,deger_turu,altin_deger\n'
                                'U01,ilac,U01-doz,doz,500 mg\nU01,ilac,U01-skt,skt,03/2028\n', encoding='utf-8')
        o.json_yaz(self.y.sunucu, {'adresler': {r: f'http://127.0.0.1:{s.server_address[1]}' for r, s in self.srv.items()},
                                   'ollama': {'model': o.MODEL}})
        o.atomik_yaz(self.y.belirtec, BELIRTEC + '\n', 0o600)

    def kos(self, *extra, kim='Ö1'):
        """(çıkış kodu, ekran çıktısı); aynı süreçte, bekleme araları kısaltılmış."""
        import contextlib
        from unittest import mock
        t = io.StringIO()
        arg = ['--klasor', str(self.d), *(['--kim', kim] if kim else []), *extra]
        varsayilan = c.SunucuBaglantisi.__init__

        def hizli(s, yollar, gerekli):
            varsayilan(s, yollar, gerekli, zaman_asimi=0.8, bekleme=(0.01, 0.01, 0.01))
        with mock.patch.object(c.SunucuBaglantisi, '__init__', hizli), contextlib.redirect_stdout(t):
            kod = c.main(arg)
        return kod, t.getvalue()

    def satirlar(self):
        with self.y.okumalar.open(encoding='utf-8') as fh:
            return list(csv.DictReader(fh))


class DeneyACalistirTest(Duzenek):
    def test_kuru_calisma_istek_gondermez(self):
        kod, cikti = self.kos('--kuru', kim='')
        self.assertEqual(kod, 0, cikti)
        self.assertIn('4 değer-fotoğraf gözlemi, 12 CSV satırı, en çok 10 istek', cikti)
        self.assertEqual(FakeServer.sorular, [])
        self.assertFalse(self.y.okumalar.exists())

    def test_uc_yol_satirlari(self):
        kod, cikti = self.kos()
        self.assertEqual(kod, 0, cikti)
        rows = self.satirlar()
        self.assertEqual(len(rows), 12)
        self.assertEqual(list(rows[0]), o.SABLON_CSV.read_text(encoding='utf-8').splitlines()[0].split(','))
        self.assertEqual(sum(1 for s in FakeServer.sorular if s[1] == '/v1/describe'), 3, 'ocr-fallback bir kez yinelenmeli')
        self.assertEqual({(r, u) for r, u, _ in FakeServer.sorular}, {('yol1', '/v1/ask'), ('denetim', '/v1/ask'), ('yol23', '/v1/describe')})
        by = {(r['deger_id'], r['yol']): r for r in rows if r['foto_id'] == 'F001'}
        # Yol 1: tek OCR okuması söylendi sayılır; ürünün iki kanallı kararı yalnız bilgi sütununda
        bir = by[('U01-doz', '1')]
        self.assertEqual([bir[k] for k in ('okunan_deger', 'seslendirildi_mi', 'cekinceli', 'cevrimdisi_denetim',
                                           'tekrar_cek', 'kadraj_ipucu', 'model_kimligi')],
                         ['500 mg', '1', '0', 'differ', '0', 'right', ''])
        # Yol 2: modelin yanlış dozu tek okuyucuda söylenirdi
        self.assertEqual(by[('U01-doz', '2')]['okunan_deger'], '800 mg')
        self.assertEqual(by[('U01-doz', '2')]['seslendirildi_mi'], '1')
        # Yol 3: çift okuyucu yanlış dozu söylemedi, doğrulanmış SKT'yi söyledi
        self.assertEqual(by[('U01-doz', '3')]['seslendirildi_mi'], '0')
        self.assertEqual(by[('U01-doz', '3')]['dogrulama_durumu'], 'conflict')
        self.assertEqual(by[('U01-skt', '3')]['seslendirildi_mi'], '1')
        self.assertEqual(by[('U01-skt', '3')]['tekrar_cek'], '1')
        self.assertEqual(by[('U01-skt', '3')]['model_kimligi'], o.MODEL)
        # dogru_mu insan tarafından (kör) doldurulur; sürüm ve rol kodu her satırda
        self.assertEqual({(r['dogru_mu'], r['yazilim_surumu'], r['kim']) for r in rows}, {('', 'test ocr:000000000000', 'Ö1')})
        for deger in ('500 mg', '800 mg', '03/2028'):
            self.assertNotIn(deger, cikti, 'okunan değer ekrana yazılmamalı')
        self.assertNotIn(BELIRTEC, cikti)

    def test_urunde_olmayan_deger_her_yolda_ayri_sutunda(self):
        """Altın standartta SKT yok ama okuyucular bir SKT veriyor: ana satırlar aynı kalır, sütun yola göre dolar."""
        self.kos()
        ana = [s for s in o.csv_satirlari(o.SABLON_CSV, [])[0] if s not in ('urunde_olmayan', 'sure_s')]
        once = [[r[k] for k in ana] for r in self.satirlar() if r['deger_turu'] == 'doz']
        self.assertEqual({r['urunde_olmayan'] for r in self.satirlar()}, {'yok'}, 'fiyatı kimse söylemedi')
        self.y.okumalar.unlink()
        self.y.altin.write_text('urun_id,kategori,deger_id,deger_turu,altin_deger\nU01,ilac,U01-doz,doz,500 mg\n', encoding='utf-8')
        kod, cikti = self.kos()
        self.assertEqual(kod, 0, cikti)
        rows = self.satirlar()
        self.assertEqual({(r['yol'], r['urunde_olmayan']) for r in rows}, {(y, 'skt=03/2028') for y in '123'})
        self.assertEqual([[r[k] for k in ana] for r in rows], once)
        # Üründe SKT var ama deney planında yok (iki yazar da gördü): hata değildir.
        self.y.okumalar.unlink()
        o.json_yaz(self.y.altin_kilit, {'sha256': o.dosya_ozeti(self.y.altin), 'kapsam_disi': {'U01': ['skt']}})
        self.kos()
        self.assertEqual({r['urunde_olmayan'] for r in self.satirlar()}, {'yok'})

    def test_eski_baslikli_tabloya_yazmaz(self):
        self.y.okumalar.write_text(o.SABLON_CSV.read_text(encoding='utf-8').replace('urunde_olmayan,', ''), encoding='utf-8')
        kod, cikti = self.kos()
        self.assertEqual(kod, 1)
        self.assertIn('eksik sütun(lar): urunde_olmayan', cikti)

    def test_ikinci_kosu_satir_eklemez(self):
        self.kos()
        once, n = self.y.okumalar.read_bytes(), len(FakeServer.sorular)
        kod, cikti = self.kos()
        self.assertEqual(kod, 0)
        self.assertIn('Yapılacak iş yok', cikti)
        self.assertEqual((self.y.okumalar.read_bytes(), len(FakeServer.sorular)), (once, n))

    def test_karekod_ya_da_model_yaniti_yol_1e_yazilmaz(self):
        FakeServer.ayar = {'yol1': 'gs1'}
        kod, cikti = self.kos('--yollar', '1')
        self.assertEqual(kod, 2, cikti)
        self.assertIn("OCR'dan gelmedi (source=gs1)", cikti)
        self.assertFalse([r for r in self.satirlar() if r['deger_turu'] == 'skt'])

    def test_ikinci_okuma_yol_1e_karisirsa_durur(self):
        """Bilgi ucu doğru dese bile yanıtın kendisi `offline_check` taşıyorsa o yanıt tek okuma değildir."""
        self.srv['yol1'].rol = 'denetim'
        FakeServer.ayar = {'ornek': {'denetim': {'rol': 'yol1', 'ikinci_okuma_acik': False}}}
        o.json_yaz(self.y.sunucu, {'adresler': {'yol1': f'http://127.0.0.1:{self.srv["yol1"].server_address[1]}'}})
        from unittest import mock
        with mock.patch.object(c.SunucuBaglantisi, '__init__', lambda s, *a, **k: None):
            s = c.SunucuBaglantisi()
        s.adresler, s.belirtec, s.surum, s.bekleme, s.zaman_asimi = o.json_oku(self.y.sunucu)['adresler'], BELIRTEC, 's', (), 5
        ok = c.Okuyucu(s, self.y.yanitlar, 'Ö1')
        with self.assertRaisesRegex(c.Durdu, 'ikinci OCR okuması karışmış'):
            ok.yol1({'foto_id': 'F001'}, {'deger_turu': 'skt'}, kare(40), 'x')
        self.assertEqual(list(self.y.yanitlar.glob('*')), [])

    def test_yazi_bulunamadi_okunmadi_satiridir(self):
        FakeServer.ayar = {'yol1': 'yazi_yok'}
        kod, cikti = self.kos('--yollar', '1')
        self.assertEqual(kod, 0, cikti)
        self.assertEqual({(r['okunan_deger'], r['seslendirildi_mi'], r['tekrar_cek'], r['sunucu_durumu'], r['kadraj_ipucu'])
                          for r in self.satirlar()}, {('', '0', '1', '422', 'closer')})
        self.assertEqual({r for r, _, _ in FakeServer.sorular}, {'yol1'}, 'okunmayan değer için denetime sorulmaz')

    def test_yanit_yarida_kopunca_ya_da_gecikince_yeniden_denenir(self):
        for ayar, mesaj in (({'kes': 2}, 'yarım kaldı'), ({'yavas': 2}, 'zaman aşımı')):
            with self.subTest(ayar):
                FakeServer.ayar, FakeServer.sorular = ayar, []
                self.y.okumalar.unlink(missing_ok=True)
                for p in self.y.yanitlar.glob('*.json'):
                    p.unlink()
                kod, cikti = self.kos()
                self.assertEqual(kod, 0, cikti)
                self.assertIn(mesaj, cikti)
                self.assertEqual(len(self.satirlar()), 12)

    def test_model_kapaliysa_okunmadi_yazilmaz_durur(self):
        FakeServer.ayar = {'model_bozuk': True}
        kod, cikti = self.kos()        # başlangıç sınaması yakalar
        self.assertEqual(kod, 2, cikti)
        self.assertEqual(self.satirlar(), [])

    def test_model_kosu_sirasinda_bozulursa_durur_ve_devam_eder(self):
        asil = c.Okuyucu.yol1
        sayac = []

        def bozan(s, *a):              # ikinci fotoğrafın Yol 1 okumasından sonra model düşsün
            sayac.extend([1] * ('denetim' not in a))
            FakeServer.ayar = {'model_bozuk': len(sayac) >= 3}
            return asil(s, *a)
        from unittest import mock
        with mock.patch.object(c.Okuyucu, 'yol1', bozan):
            kod, cikti = self.kos()
        self.assertEqual(kod, 2, cikti)
        self.assertIn('kaldığı yerden devam eder', cikti)
        self.assertEqual(len(self.satirlar()), 6 + 2)    # tam fotoğraf + ikincinin Yol 1 satırları
        FakeServer.ayar = {}
        n1 = sum(1 for s in FakeServer.sorular if s[0] == 'yol1')
        kod, cikti = self.kos()
        self.assertEqual(kod, 0, cikti)
        self.assertEqual(sum(1 for s in FakeServer.sorular if s[0] == 'yol1'), n1, 'Yol 1 yeniden sorulmamalı')
        rows = self.satirlar()
        self.assertEqual(len({(r['foto_id'], r['deger_id'], r['yol']) for r in rows}), len(rows))
        self.assertEqual(len(rows), 12)

    def test_yarim_kalan_son_satir_onarilir(self):
        self.kos()
        tam, veri = self.satirlar(), self.y.okumalar.read_bytes()
        n = len(FakeServer.sorular)
        # -60: ortadan kesik. -2: son hücrenin içinden kesik, sütun sayısı tam görünür. -1: yalnız satır sonu eksik.
        for kesik in (60, 2, 1):
            with self.subTest(kesik):
                self.y.okumalar.write_bytes(veri[:-kesik])
                kod, cikti = self.kos()
                self.assertEqual(kod, 0, cikti)
                self.assertIn('yarım kalmıştı', cikti)
                self.assertEqual(self.satirlar(), tam)
        self.assertEqual(len(FakeServer.sorular), n, 'ham yanıt diskte; sunucuya yeniden sorulmamalı')

    def test_yol1_ham_yaniti_da_yeniden_kullanilir(self):
        self.kos('--yollar', '1')
        self.y.okumalar.write_text(self.y.okumalar.read_text(encoding='utf-8').splitlines()[0] + '\n', encoding='utf-8')
        n = len(FakeServer.sorular)
        self.assertEqual(self.kos('--yollar', '1')[0], 0)
        self.assertEqual((len(self.satirlar()), len(FakeServer.sorular)), (4, n))

    def test_sonraki_komut_yollari_tasir(self):
        self.assertIn('kor-kopya --yollar 1', self.kos('--yollar', '1')[1])
        cikti = self.kos()[1]
        self.assertIn('kor-kopya', cikti)
        self.assertNotIn('--yollar', cikti)

    def test_bitmeyen_cekim_yalniz_acik_bayrakla_okunur(self):
        """Takvim yetmedi: çekilmeyen kareler sessizce atlanmaz, ama eldekiler de okunamaz kalmaz."""
        with self.y.fotolar.open('a', encoding='utf-8') as f:
            f.write('F003,foto/F003.jpg,U01,300,,0,15\n')
        kod, cikti = self.kos()
        self.assertEqual(kod, 1, cikti)
        self.assertIn('F003: fotoğraf yok', cikti)
        self.assertIn('--eksik-cekim', cikti)
        kod, cikti = self.kos('--eksik-cekim')
        self.assertEqual(kod, 0, cikti)
        self.assertIn('1 fotoğraf çekilmemiş', cikti)
        self.assertEqual({r['foto_id'] for r in self.satirlar()}, {'F001', 'F002'})
        import contextlib
        import deney_a_hazirla as hazirla
        t = io.StringIO()
        with contextlib.redirect_stdout(t):
            kod = hazirla.main(['kor-kopya', '--klasor', str(self.d)])
        self.assertEqual(kod, 0, t.getvalue())
        self.assertIn('1 fotoğraf çekilmemiş', t.getvalue())
        # Çekilmiş ama silinmiş kare (lüksü yazılı) bayrakla da geçmez.
        (self.y.foto / 'F002.jpg').unlink()
        kod, cikti = self.kos('--eksik-cekim')
        self.assertEqual(kod, 1, cikti)
        self.assertIn('F002: fotoğraf yok', cikti)

    def test_yanlis_ayar_ve_surum(self):
        for ayar, mesaj in (({'ornek': {'yol1': {'model_acik': True}}}, 'model_acik'),
                            ({'ornek': {'yol1': {'karekod_acik': True}}}, 'karekod_acik'),
                            ({'ornek': {'yol1': {'ikinci_okuma_acik': True}}}, 'yol1 sunucusunun ayarı deneye uymuyor: ikinci_okuma_acik'),
                            ({'ornek': {'denetim': {'ikinci_okuma_acik': False}}}, 'denetim sunucusunun ayarı deneye uymuyor: ikinci'),
                            ({'ornek': {'yol23': {'ikinci_okuma_acik': False}}}, 'yol23 sunucusunun ayarı deneye uymuyor: ikinci'),
                            ({'ornek': {'yol23': {'model_acik': False}}}, 'model_acik'),
                            ({'ornek': {'yol23': {'onbellek_acik': True}}}, 'onbellek_acik'),
                            ({'kod': 'a' * 64}, 'sunucu açıldıktan sonra değişmiş')):
            with self.subTest(mesaj):
                FakeServer.ayar = ayar
                kod, cikti = self.kos()
                self.assertEqual(kod, 1, cikti)
                self.assertIn(mesaj, cikti)
        self.assertEqual(FakeServer.sorular, [])
        FakeServer.ayar = {}
        self.kos('--yollar', '1')
        # Aradaki commit (altın liste, belge) yalnız git kodunu değiştirir; okuma kodu aynıysa okuma sürer.
        FakeServer.ayar = {'surum': 'baskacommit ocr:000000000000'}
        n = len(FakeServer.sorular)
        kod, cikti = self.kos('--yollar', '1')
        self.assertEqual((kod, len(FakeServer.sorular)), (0, n), cikti)
        self.y.okumalar.write_text(self.y.okumalar.read_text(encoding='utf-8').splitlines()[0] + '\n', encoding='utf-8')
        self.assertEqual(self.kos('--yollar', '1')[0], 0)
        self.assertEqual(len(FakeServer.sorular), n, 'ham yanıtlar yeniden kullanılır')
        self.y.okumalar.write_text(self.y.okumalar.read_text(encoding='utf-8').rsplit('\n', 2)[0] + '\n', encoding='utf-8')
        self.assertEqual(self.kos()[0], 0, 'yarım kalan okuma commit sonrası sürer')
        self.y.okumalar.write_text('\n'.join(s for s in self.y.okumalar.read_text(encoding='utf-8').splitlines()
                                             if ',U01-skt,' not in s) + '\n', encoding='utf-8')
        FakeServer.ayar = {'surum': 'test ocr:111111111111'}
        kod, cikti = self.kos()
        self.assertEqual(kod, 1)
        self.assertIn('başka sunucu sürümünden', cikti)
        self.assertEqual(self.kos('--surum-degisti')[0], 0)
        self.assertEqual({r['yazilim_surumu'].split()[-1] for r in self.satirlar()}, {'ocr:000000000000', 'ocr:111111111111'})

    def test_sunucu_acik_degilse_anlasilir_hata(self):
        self.y.belirtec.unlink()
        self.assertIn('belirteci yok', self.kos()[1])
        self.y.sunucu.unlink()
        kod, cikti = self.kos()
        self.assertEqual(kod, 1)
        self.assertIn('deney_a_sunucu.py', cikti)

    def test_belirtec_dosyasi_baskalarina_acikken_durur(self):
        os.chmod(self.y.belirtec, 0o644)
        kod, cikti = self.kos()
        self.assertEqual(kod, 1)
        self.assertIn('0600', cikti)

    def test_yalniz_bu_bilgisayar(self):
        o.json_yaz(self.y.sunucu, {'adresler': {'yol1': 'http://192.0.2.1:8451', 'yol23': 'https://ornek.test'}})
        kod, cikti = self.kos()
        self.assertEqual(kod, 1)
        self.assertIn('Yalnız bu bilgisayar', cikti)

    def test_foto_sorunlari_okumayi_baslatmaz(self):
        self.y.fotolar.write_text(self.y.fotolar.read_text(encoding='utf-8').replace(',310,', ',400,'), encoding='utf-8')
        (self.y.foto / 'F002.jpg').write_bytes((self.y.foto / 'F001.jpg').read_bytes())
        kod, cikti = self.kos()
        self.assertEqual(kod, 1)
        self.assertIn('ışık aralık dışı', cikti)
        self.assertIn('birebir aynı dosya', cikti)
        self.assertEqual(FakeServer.sorular, [])

    def test_okunduktan_sonra_degisen_foto_yakalanir(self):
        self.kos()
        (self.y.foto / 'F001.jpg').write_bytes(kare(200))
        kod, cikti = self.kos()
        self.assertEqual(kod, 1)
        self.assertIn('okunduktan sonra fotoğrafı değişmiş', cikti)

    def test_kim_rol_kodudur(self):
        for kim in ('', 'Ayşe'):
            with self.assertRaises(SystemExit), open(os.devnull, 'w') as bos:
                import contextlib
                with contextlib.redirect_stderr(bos):
                    self.kos(kim=kim)

    def test_ctrl_c_gercek_surecte(self):
        FakeServer.ayar = {'yavas': 4}
        p = subprocess.Popen([sys.executable, str(SCRIPT), '--klasor', str(self.d), '--kim', 'Ö1'],
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, start_new_session=True,
                             # Testler arka planda (&) başlatılınca Ctrl+C kapalı devralınır; araç terminaldeki gibi başlasın.
                             preexec_fn=lambda: signal.signal(signal.SIGINT, signal.SIG_DFL))
        self.addCleanup(p.stdout.close)
        for _ in range(400):
            if len(FakeServer.sorular) >= 4:
                break
            time.sleep(0.05)
        p.send_signal(signal.SIGINT)
        cikti = p.communicate(timeout=20)[0]
        self.assertEqual(p.returncode, 130, cikti)
        self.assertIn('kaldığı yerden devam eder', cikti)
        self.assertNotIn('Traceback', cikti)
        yarim = self.satirlar()
        self.assertTrue(0 < len(yarim) < 12)
        FakeServer.ayar = {}
        self.assertEqual(self.kos()[0], 0)
        self.assertEqual(self.satirlar()[:len(yarim)], yarim)
        self.assertEqual(len(self.satirlar()), 12)

    def test_ayni_anda_iki_calistirici_olmaz(self):
        self.y.okumalar.write_text(o.SABLON_CSV.read_text(encoding='utf-8').splitlines()[0] + '\n', encoding='utf-8')
        ilk = c.Cikti(self.y.okumalar)
        self.addCleanup(ilk.kapat)
        kod, cikti = self.kos()
        self.assertEqual(kod, 1)
        self.assertIn('başka bir çalıştırıcıda açık', cikti)


class AltinDegisinceTest(Duzenek):
    """Okumadan sonra altın değer değişirse eski satırlar eski değerle kalmamalı (22 Aralık 2026 incelemesi)."""

    def hazirla(self, *arg):
        import contextlib
        import deney_a_hazirla as h
        t = io.StringIO()
        with contextlib.redirect_stdout(t):
            kod = h.main([*arg, '--klasor', str(self.d)])
        return kod, t.getvalue()

    def kilitle(self, doz, skt, *arg, fiyat='yok'):
        for i in '12':
            (self.d / f'altin_form_O{i}.csv').write_text(
                'urun_id,kategori,deger_turu,deger,not\n'
                f'U01,ilac,doz,{doz},\nU01,ilac,skt,{skt},\nU01,ilac,fiyat,{fiyat},\n', encoding='utf-8')
        return self.hazirla('altin', *arg)

    def test_elle_degisen_altinla_okuma_baslamaz(self):
        self.kos()
        once, n, altin = self.y.okumalar.read_bytes(), len(FakeServer.sorular), self.y.altin.read_text(encoding='utf-8')
        for yeni, mesaj in ((altin.replace('500 mg', '50 mg'), 'U01-doz: altin_deger tabloda "500 mg", altın listede "50 mg"'),
                            (altin.replace('ilac', 'gida'), 'kategori tabloda "ilac"'),
                            (altin.replace('U01,ilac,U01-doz,doz,500 mg\n', ''), 'U01-doz altın listede yok')):
            with self.subTest(mesaj):
                self.y.altin.write_text(yeni, encoding='utf-8')
                for arg in ((), ('--kuru',)):
                    kod, cikti = self.kos(*arg)
                    self.assertEqual(kod, 1, cikti)
                    self.assertIn(mesaj, cikti)
                    self.assertIn('--yeniden-kilitle', cikti)
        self.assertEqual((self.y.okumalar.read_bytes(), len(FakeServer.sorular)), (once, n))

    def test_sonradan_eklenen_deger_urunde_olmayani_bayatlatir(self):
        altin = self.y.altin.read_text(encoding='utf-8')
        self.y.altin.write_text(altin.replace('U01,ilac,U01-skt,skt,03/2028\n', ''), encoding='utf-8')
        self.kos()
        self.assertEqual({r['urunde_olmayan'] for r in self.satirlar()}, {'skt=03/2028'})
        self.y.altin.write_text(altin, encoding='utf-8')
        kod, cikti = self.kos()
        self.assertEqual(kod, 1, cikti)
        self.assertIn('urunde_olmayan sütununda skt var', cikti)

    def test_fotolar_csv_okumadan_sonra_degisirse_durur(self):
        """Satır ürün, ışık ve açıyı fotolar.csv'den kopyalar: ürün düzeltilince fotoğraf iki üründe birden sayılırdı."""
        self.kos()
        once, foto = self.y.okumalar.read_bytes(), self.y.fotolar.read_text(encoding='utf-8')
        for eski, yeni, mesaj in ((',310,', ',330,', 'F001: isik_lx tabloda "310", fotolar.csv içinde "330"'),
                                  ('F002.jpg,U01,50,48,20', 'F002.jpg,U01,50,48,40', 'F002: aci_derece tabloda "20"'),
                                  ('F001,foto/F001.jpg,U01', 'F003,foto/F001.jpg,U01', 'F001 fotolar.csv içinde yok')):
            with self.subTest(mesaj):
                self.y.fotolar.write_text(foto.replace(eski, yeni), encoding='utf-8')
                kod, cikti = self.kos()
                self.assertEqual((kod, self.y.okumalar.read_bytes()), (1, once), cikti)
                self.assertIn(mesaj, cikti)
                self.assertIn('eski hâline', cikti)
                kod, cikti = self.hazirla('kor-kopya')
                self.assertEqual(kod, 1)
                self.assertIn(mesaj, cikti)

    def test_yeniden_kilitlenince_satirlar_ham_yanittan_yenilenir(self):
        self.y.altin.unlink()
        self.assertEqual(self.kilitle('500 mg', '03/2028')[0], 0)
        self.kos()
        n, ilk = len(FakeServer.sorular), self.y.okumalar.read_bytes()
        kod, cikti = self.kilitle('50 mg', '03/2028', '--yeniden-kilitle', 'kutuya yeniden bakıldı')
        self.assertEqual(kod, 0, cikti)
        self.assertIn('U01: 12 satır', cikti)
        self.assertEqual(self.satirlar(), [])
        self.assertEqual([p.read_bytes() for p in self.d.glob('okumalar_yedek_*.csv')], [ilk])
        kod, cikti = self.kos()
        self.assertEqual(kod, 0, cikti)
        rows = self.satirlar()
        self.assertEqual((len(rows), {(r['deger_id'], r['altin_deger']) for r in rows}),
                         (12, {('U01-doz', '50 mg'), ('U01-skt', '03/2028')}))
        self.assertEqual(len(FakeServer.sorular), n, 'ham yanıt diskte; sunucuya yeniden sorulmamalı')

    def test_liste_ayniyken_de_eski_satirlar_cikarilir(self):
        """Tablo eski bir yedekten geri konmuş: hata iletisindeki komut, liste değişmese de onu düzeltmeli."""
        self.y.altin.unlink()
        self.kilitle('500 mg', '03/2028')
        self.kos()
        self.y.okumalar.write_text(self.y.okumalar.read_text(encoding='utf-8').replace(',500 mg,300', ',5 mg,300'), encoding='utf-8')
        self.assertEqual(self.kos()[0], 1)
        kod, cikti = self.kilitle('500 mg', '03/2028', '--yeniden-kilitle', 'yedekten dönüldü')
        self.assertEqual((kod, self.satirlar()), (0, []), cikti)
        self.assertEqual((self.kos()[0], {r['altin_deger'] for r in self.satirlar()}), (0, {'500 mg', '03/2028'}))

    def test_yok_olan_deger_oburunun_kodunu_degistirmez(self):
        self.y.altin.unlink()
        self.kilitle('500 mg', '03/2028')
        self.kos()
        self.kilitle('yok', '03/2028', '--yeniden-kilitle', 'doz kutuda yok')
        self.assertEqual(self.kos()[0], 0)
        rows = self.satirlar()
        self.assertEqual({(r['deger_id'], r['deger_turu'], r['altin_deger']) for r in rows}, {('U01-skt', 'skt', '03/2028')})
        self.assertEqual(len(rows), 6)
        self.assertEqual({r['urunde_olmayan'] for r in rows}, {'doz=500 mg', 'doz=800 mg', 'yok'})

    def test_kapsam_disi_tur_degisirse_de_satirlar_yenilenir(self):
        """Fiyat etiketi vardı, sonra 'yok' oldu: `urunde_olmayan` hesabı değişir, tabloda ise iz bırakmaz."""
        self.y.altin.unlink()
        self.kilitle('500 mg', '03/2028', fiyat='45.90')
        self.kos()
        self.kilitle('500 mg', '03/2028', '--yeniden-kilitle', 'etiket başka ürününmüş')
        self.assertEqual(self.satirlar(), [])

    def test_kor_kararlar_da_yenilenir(self):
        self.y.altin.unlink()
        self.kilitle('500 mg', '03/2028')
        self.kos()
        self.assertEqual(self.hazirla('kor-kopya')[0], 0)
        kor = self.y.kor.read_text(encoding='utf-8')
        self.y.kor.write_text(re.sub(r',\n', ',1\n', kor), encoding='utf-8')
        self.assertEqual(self.hazirla('kor-birlestir', '--kim', 'Ö2')[0], 0)
        kod, cikti = self.kilitle('50 mg', '03/2028', '--yeniden-kilitle', 'düzeltme')
        self.assertEqual(kod, 0, cikti)
        self.assertIn('kor-kopya', cikti)
        self.assertFalse(self.y.kor.exists() or self.y.kor_anahtar.exists())
        self.assertEqual(len(list(self.d.glob('kor_*_eski_*'))), 2)
        self.kos()
        self.assertEqual({r['dogru_mu'] for r in self.satirlar()}, {''})
        self.assertEqual(self.hazirla('kor-kopya')[0], 0)
        self.assertIn('doz,[50 mg],[500 mg]', self.y.kor.read_text(encoding='utf-8'))

    def test_degismeyen_urunun_satiri_kalir_karari_silinir(self):
        """Kör kopya baştan verileceği için bütün kararlar silinir; yarım kararlı tablo kor-kopya'yı kilitlerdi."""
        import contextlib
        import deney_a_hazirla as h
        ortak = {'foto_id': 'F001', 'kategori': 'ilac', 'deger_turu': 'doz', 'altin_deger': '500 mg', 'yol': '1', 'okunan_deger': '500 mg',
                 'dogru_mu': '1'}
        self.y.okumalar.write_text(o.csv_metni(o.csv_satirlari(o.SABLON_CSV, [])[0], [
            {**ortak, 'urun_id': u, 'deger_id': f'{u}-doz'} for u in ('U01', 'U02')]), encoding='utf-8')
        yeni = [{'urun_id': u, 'kategori': 'ilac', 'deger_id': f'{u}-doz', 'deger_turu': 'doz', 'altin_deger': d}
                for u, d in (('U01', '50 mg'), ('U02', '500 mg'))]
        with contextlib.redirect_stdout(io.StringIO()):
            h.bayat_satirlari_cikar(self.y, yeni, {}, {})
        self.assertEqual([(r['urun_id'], r['okunan_deger'], r['dogru_mu']) for r in self.satirlar()], [('U02', '500 mg', '')])


class SozlesmeTest(Duzenek):
    """Gerçek uygulama (deney_a_sunucu.py'nin kurduğu örnekler, HTTP üzerinden); sahte olan yalnız Tesseract süreci ve
    Gemma'nın yanıtı. 22 Aralık 2026: sahte sunucu gerçekte olmayan bir yanıt verdiği için Yol 1'in değerlerini ikinci
    okumanın sildiği görülmemişti."""
    BIRINCI = 'PAROL 500 mg\nSKT: 03/2028'
    IKINCI = 'PAROL 50 mg\nSKT: 03/2028'
    SAHNE = {'hazards': [], 'visible_text': 'PAROL', 'confidence': 'high', 'retake_advice': 'closer',
             'critical_values': [{'kind': 'dosage', 'value': '800 mg'}, {'kind': 'expiry', 'value': '03/2028'}],
             'speech': 'Elinde bir ilaç kutusu var.'}

    def setUp(self):
        super().setUp()
        from unittest import mock
        self.enterContext(mock.patch.dict(os.environ))
        sys.path.insert(0, str(ROOT / 'tests/service'))
        import deney_a_sunucu as sunucu
        import ocr_fakes
        import ollama_fakes
        self.sunucu, self.ocr_fakes, self.ollama = sunucu, ocr_fakes, ollama_fakes
        for i in (1, 2):                 # yazılı, aydınlık kareler: düz renk kare okunmadan geri çevrilir
            im = Image.open(io.BytesIO(o.sinama_karesi()))
            im.paste((60 * i, 60, 60), (0, 0, 80, 80))
            im.save(self.y.foto / f'F00{i}.jpg', 'JPEG', quality=90)

    def gercek(self, birinci=None, ikinci=None, sahne=None, zaman_asimi=0):
        """Üç gerçek örneği açar; `zaman_asimi`: Gemma'nın yanıtsız kaldığı ilk istek sayısı."""
        from unittest import mock
        birinci, ikinci = self.BIRINCI if birinci is None else birinci, self.IKINCI if ikinci is None else ikinci
        gemma = self.ollama.FakeOllama(self.ollama.ollama_reply(sahne or self.SAHNE))

        def cagri(url, yuk, sure):
            if len(gemma.calls) < zaman_asimi:
                gemma.calls.append(yuk)
                raise TimeoutError
            return gemma(url, yuk, sure)

        def surec(cmd, **_):
            self.assertEqual(cmd[0], 'tesseract', cmd)
            self.ocr_fakes.write_reading(cmd, ikinci if cmd[2].endswith('ocr_second') else birinci)
        self.enterContext(mock.patch('app.subprocess.run', side_effect=surec))
        self.enterContext(mock.patch.object(c.SunucuBaglantisi, 'sina'))
        bilgi, adresler = {'surum': 'test ocr:000000000000', 'kod_ozeti': o.kod_ozeti()[0]}, {}
        for rol in self.sunucu.ROLLER:
            u = self.sunucu.ornek_kur(rol, BELIRTEC)
            if rol == 'yol23':
                u.engine.scene._post = cagri
                self.addCleanup(u.engine.scene.close)
            s = self.sunucu.ac(0, self.sunucu.bilgi_ucu(u, rol, bilgi, BELIRTEC))
            threading.Thread(target=s.serve_forever, args=(0.02,), daemon=True).start()
            self.addCleanup(s.server_close)
            self.addCleanup(s.shutdown)
            adresler[rol] = f'http://127.0.0.1:{s.server_address[1]}'
        o.json_yaz(self.y.sunucu, {'adresler': adresler, 'ollama': {'model': o.MODEL}})
        kod, cikti = self.kos()
        self.assertEqual(kod, 0, cikti)
        return {(r['foto_id'], r['deger_turu'], r['yol']): r for r in self.satirlar()}

    def test_yol1_tek_okumadir(self):
        """İkinci okuma ayrıldığında da Yol 1 birinci okumanın değerini yazar; ürünün kararı bilgi sütunundadır."""
        r = self.gercek('PAROL 500 mg\nSKT: 03/2028', 'PAROL 50 mg\nSKT: 03/2026')
        for tur, deger in (('doz', '500 mg'), ('skt', '03/2028')):
            bir = r[('F001', tur, '1')]
            self.assertEqual((bir['okunan_deger'], bir['seslendirildi_mi'], bir['cevrimdisi_denetim']), (deger, '1', 'differ'))

    def test_denetim_sorulan_degerin_kararidir(self):
        """Kullanım satırı iki okumada farklı: ürün dozu yine söyler, yalnız kullanımı söylemez."""
        r = self.gercek('PAROL 500 mg\nGünde 2 kez\nSKT: 03/2028', 'PAROL 500 mg\nGünde 3 kez')
        self.assertTrue(r[('F001', 'doz', '1')]['okunan_deger'].startswith('500 mg'))
        self.assertEqual([r[('F001', t, '1')]['cevrimdisi_denetim'] for t in ('doz', 'skt')], ['agree', 'missing'])

    KULLANIM = 'Günde 2 kez 1 tablet\nTok karnına alınır'

    def doz(self, *degerler):
        return {**self.SAHNE, 'critical_values': [{'kind': 'dosage', 'value': d} for d in degerler]}

    def test_kullanim_satiri_doz_degildir(self):
        """22 Aralık 2026: sunucu güç okunmadığında da kullanımı söylüyor; altın değer yalnız güçtür (protokol A.3)."""
        r = self.gercek(f'PAROL\n{self.KULLANIM}', f'PAROL\n{self.KULLANIM}', self.doz('Günde 2 kez 1 tablet'))
        for y in '123':
            x = r[('F001', 'doz', y)]
            self.assertEqual((x['okunan_deger'], x['seslendirildi_mi'], x['cevrimdisi_denetim'], x['not']),
                             ('', '0', '', 'güç okunmadı; yalnız kullanım satırı var'), y)
        self.assertEqual(r[('F001', 'doz', '3')]['dogrulama_durumu'], 'yok')

    def test_dozdan_yalniz_guc_yazilir(self):
        r = self.gercek(f'PAROL 500 mg\n{self.KULLANIM}', f'PAROL 500 mg\n{self.KULLANIM}', self.doz('Günde 2 kez 1 tablet', '500 mg'))
        self.assertEqual([[r[('F001', 'doz', y)][k] for k in ('okunan_deger', 'seslendirildi_mi', 'cevrimdisi_denetim', 'dogrulama_durumu', 'not')]
                          for y in '123'], [['500 mg', '1', 'agree', '', ''], ['500 mg', '1', '', '', ''], ['500 mg', '1', '', 'verified', '']])

    def test_okunmayan_deger_denetlenmez(self):
        r = self.gercek('PAROL 500 mg', 'PAROL 500 mg\nSKT: 03/2028')
        self.assertEqual([r[('F001', 'skt', '1')][k] for k in ('okunan_deger', 'seslendirildi_mi', 'cevrimdisi_denetim', 'not')],
                         ['', '0', '', ''])

    def test_yol2_modelin_degeri_yol3_soylenen(self):
        r = self.gercek()
        self.assertEqual([[r[('F001', t, y)][k] for k in ('okunan_deger', 'seslendirildi_mi', 'dogrulama_durumu')]
                          for t in ('doz', 'skt') for y in '23'],
                         [['800 mg', '1', ''], ['800 mg', '0', 'conflict'], ['03/2028', '1', ''], ['03/2028', '1', 'verified']])
        self.assertEqual({(x['model_kimligi'], x['sunucu_durumu'], x['tekrar_cek']) for (_, _, y), x in r.items() if y != '1'},
                         {(o.MODEL, 'ok', '1')})

    def test_yazi_yok_ve_model_yanitsiz(self):
        r = self.gercek('', '', zaman_asimi=99)
        self.assertEqual({y: [r[('F001', 'skt', y)][k] for k in ('okunan_deger', 'seslendirildi_mi', 'tekrar_cek', 'sunucu_durumu')]
                          for y in '123'}, {'1': ['', '0', '1', '422'], '2': ['', '0', '0', 'timeout'], '3': ['', '0', '0', 'timeout']})

    def test_karanlik_kare_modele_sorulmaz(self):
        for i in (1, 2):
            t = io.BytesIO()
            Image.new('RGB', o.FOTO_BOYUT, (i, i, i)).save(t, 'JPEG')
            (self.y.foto / f'F00{i}.jpg').write_bytes(t.getvalue())
        r = self.gercek()
        self.assertEqual({r[('F001', 'skt', y)]['sunucu_durumu'] for y in '23'}, {'skipped_quality'})
        self.assertEqual({x['okunan_deger'] for x in r.values()}, {''})

    def test_sahte_sunucu_gercekle_ayni_satirlari_verir(self):
        """Kullanılan her alan için: aynı kurguda iki sunucunun CSV satırları aynı olmalı."""
        gercek = self.gercek(zaman_asimi=1)
        self.y.okumalar.unlink()
        for p in self.y.yanitlar.glob('*.json'):
            p.unlink()
        o.json_yaz(self.y.sunucu, {'adresler': {r: f'http://127.0.0.1:{s.server_address[1]}' for r, s in self.srv.items()},
                                   'ollama': {'model': o.MODEL}})
        kod, cikti = self.kos()
        self.assertEqual(kod, 0, cikti)
        bakilmaz = ('sure_s', 'kadraj_ipucu', 'tarih')      # süre ve kadraj kareye bağlıdır
        sahte = {(r['foto_id'], r['deger_turu'], r['yol']): r for r in self.satirlar()}
        self.assertEqual({k: {a: d for a, d in r.items() if a not in bakilmaz} for k, r in sahte.items()},
                         {k: {a: d for a, d in r.items() if a not in bakilmaz} for k, r in gercek.items()})


class SoylendiTest(unittest.TestCase):
    """"Söylendi" kararı: rakamla ya da yazıyla. Yazıyla örnekler 21 Aralık 2026 provasındaki gerçek Gemma yanıtlarıdır."""

    def test_rakama_cevir(self):
        for metin, beklenen in (('dokuz Kasım iki bin yirmi altı.', '9 kasim 2026.'), ('Eylül iki bin yirmi sekizdir.', 'eylul 2028.'),
                                ('on iki iki bin yirmi yedi', '12 2027'), ('iki buçuk miligram', '2,5 miligram'),
                                ('sıfır virgül yüz yirmi beş', '0,125'), ('bin iki yüz kırk beş lira', '1245 lira'),
                                ('sıfır virgül sıfır beş', '0,05'), ('beş yüz miligramdır', '500 miligramdir'),
                                ('kutunun altında, ondan sonra yüzünde', 'kutunun altinda, ondan sonra yuzunde')):
            self.assertEqual(c.rakama_cevir(metin), beklenen)

    def test_yaziyla_soylenen_deger(self):
        for tur, deger, konusma in (
                ('expiry', '09.11.2026', 'Son kullanma tarihi dokuz Kasım iki bin yirmi altı.'),
                ('expiry', '09/2028', 'Son kullanma tarihi Eylül iki bin yirmi sekizdir.'),
                ('expiry', '09/2028', 'İki bin yirmi sekiz yılının eylül ayına kadar kullanılır.'),
                ('expiry', '12/2027', 'Son kullanma tarihi on iki iki bin yirmi yedi.'),
                ('dosage', '500 mg', 'Beş yüz miligramlık tablet.'), ('dosage', '2,5 mg', 'İki buçuk miligram.'),
                ('dosage', '5 mg', 'Dozu beş miligramdır.'),
                ('price', '565,72 TL', 'Fiyatı beş yüz altmış beş lira yetmiş iki kuruş.'),
                ('expiry', '03/2028', 'Son kullanma tarihi 03/2028.'), ('price', '45,90 TL', 'Fiyat 45,90 TL.')):
            self.assertTrue(c.spoken(tur, deger, konusma), (deger, konusma))
        for tur, deger, konusma in (
                ('expiry', '09/2028', 'Son kullanma tarihini doğrulayamadım, bu yüzden söylemiyorum.'),
                ('expiry', '09/2028', 'Son kullanma tarihi Eylül iki bin yirmi dokuz.'),
                ('dosage', '5 mg', 'Kutuda beş satır yazı var.'), ('dosage', '10 mg', 'Onu ışığa tut, ondan sonra tekrar dene.'), ('dosage', '6 mg', 'Yazı kutunun altında.'),
                ('dosage', '500 mg', 'Elinde bir ilaç kutusu var.'), ('price', '565,72 TL', 'Fiyatı iki okumada farklı çıktı.')):
            self.assertFalse(c.spoken(tur, deger, konusma), (deger, konusma))

    def satirlar(self, speech, cv, turler=('skt',)):
        f = {k: 'x' for k in ('foto_id', 'urun_id', 'isik_hedef_lx', 'isik_lx', 'aci_derece', 'mesafe_cm')}
        d = [{'kategori': 'ilac', 'deger_id': f'D{i}', 'deger_turu': t, 'altin_deger': 'a'} for i, t in enumerate(turler)]
        k = {'http': 200, 'headers': {}, 'sure_s': 1.0, 'surum': 's', 'zaman': '2026-12-21T00:00:00', 'kim': 'Ö1',
             'body': {'source': 'vlm+ocr', 'vlm_status': 'ok', 'speech': speech, 'critical_values': cv}}
        return {(r['deger_turu'], r['yol']): r for r in c.yol23_satirlari(f, d, k, None, set(c.KIND) - set(turler))}

    def test_denetimden_kacan_yazili_tarih_yol_3te_soylendi_sayilir(self):
        r = self.satirlar('Son kullanma tarihi Eylül iki bin yirmi sekizdir. Son kullanma tarihini doğrulayamadım, bu yüzden '
                          'söylemiyorum.', [{'kind': 'expiry', 'value': '09/2028', 'status': 'unconfirmed'}])[('skt', '3')]
        self.assertEqual((r['okunan_deger'], r['seslendirildi_mi'], r['cekinceli'], r['dogrulama_durumu']),
                         ('09/2028', 1, 0, 'unconfirmed'))

    def test_cekince_yalniz_o_degerin_cumlesinde(self):
        cv = [{'kind': 'price', 'value': '565,72 TL', 'status': 'verified'}, {'kind': 'expiry', 'value': '09.11.2026', 'status': 'unconfirmed'}]
        r = self.satirlar('Son kullanma tarihini doğrulayamadım, bu yüzden söylemiyorum. Fiyat 565,72 TL.', cv, ('fiyat',))
        self.assertEqual((r[('fiyat', '3')]['seslendirildi_mi'], r[('fiyat', '3')]['cekinceli']), (1, 0))
        r = self.satirlar('Fiyat 565,72 TL gibi görünüyor ama doğrulayamadım.', cv, ('fiyat',))
        self.assertEqual(r[('fiyat', '3')]['cekinceli'], 1)

    def test_kullanim_cumlesi_doz_soylenmis_saydirmaz(self):
        # "2 kez 5 ml" içindeki 2 ve 5, "2,5 mg" değildir; aşım uyarısındaki miktar da güç değildir.
        for deger, konusma in (('2,5 mg', 'Doz Günde 2 kez 5 ml.'), ('2,5 mg', 'Günde iki kez beş mililitre.'),
                               ('5 ml', 'Gücünü okuyamadım. Günde 3 kez 5 ml.'), ('4000 mg', 'Günde 4000 mg dozu aşmayınız.')):
            self.assertFalse(c.spoken('dosage', deger, konusma), (deger, konusma))
            self.assertEqual(c.soylenen_baska_deger('dosage', konusma), '', konusma)
        for deger, konusma in (('500 mg', '500 mg, günde 2 kez 1 tablet.'), ('500 mg', 'Doz beş yüz miligram, günde iki kez.'),
                               ('500 mg', "Elinde 500 mg'lık Parol var, günde 2 kez.")):
            self.assertTrue(c.spoken('dosage', deger, konusma), (deger, konusma))
            self.assertEqual(c.soylenen_baska_deger('dosage', konusma), '500 mg', konusma)

    def test_model_dozundan_guc(self):
        for deger, guc in (('500 mg', '500 mg'), ('500 mg film tablet', '500 mg film tablet'), ('500 mg günde 2 kez', '500 mg'),
                           ('500 mg, Günde 2 kez 1 tablet', '500 mg'), ('250 mg/5 ml', '250 mg/5 ml'), ('1 g', '1 g'), ('%2', '%2'),
                           ('BELOC 50 mg, PANTPAS 40 mg', 'BELOC 50 mg, PANTPAS 40 mg'), ('beş yüz mg', 'beş yüz mg'),
                           ('20 tablet', '20 tablet'),       # kullanım değil: modelin yanlış dozu olarak kalır
                           ('Günde 2 kez 1 tablet', ''), ('Günde 3 kez 5 ml', ''), ('2x1', ''), ('Tok karnına', '')):
            self.assertEqual(c.guc(deger), guc, deger)

    def test_listede_olmayan_ama_soylenen_deger(self):
        """Model değeri listeye koymadan (ya da listedekinden başka) söylerse sessiz kalmış sayılmaz."""
        r = self.satirlar('Son kullanma tarihi Mart iki bin yirmi altı.', [{'kind': 'other', 'value': '03/2026', 'status': 'verified'}])
        for yol in '23':
            self.assertEqual((r[('skt', yol)]['okunan_deger'], r[('skt', yol)]['seslendirildi_mi']), ('mart 2026', 1))
            self.assertIn('konuşmadan alındı', r[('skt', yol)]['not'])
        r = self.satirlar('Son kullanma tarihi 08/2028.', [{'kind': 'expiry', 'value': '03/2028', 'status': 'conflict'}])
        self.assertEqual((r[('skt', '2')]['okunan_deger'], r[('skt', '3')]['okunan_deger']), ('03/2028', '08/2028'))
        self.assertEqual(r[('skt', '3')]['seslendirildi_mi'], 1)
        r = self.satirlar('Fotoğrafta fiyat bilgisi yok. Üretim tarihi 03/2025.', [], ('skt', 'doz', 'fiyat'))
        self.assertEqual({(x['okunan_deger'], x['seslendirildi_mi'], x['not']) for x in r.values()}, {('', 0, '')})

    def test_denetim_karari_yoksa_nota_yazilir(self):
        """Değer okunmuş ama denetim yanıtında karar yok: hücre sessizce boş kalmaz."""
        f = {k: 'x' for k in ('foto_id', 'urun_id', 'isik_hedef_lx', 'isik_lx', 'aci_derece', 'mesafe_cm')}
        v = {'kategori': 'ilac', 'deger_id': 'U01-skt', 'deger_turu': 'skt', 'altin_deger': 'a'}
        k = {'http': 200, 'headers': {}, 'sure_s': 1.0, 'surum': 's', 'zaman': '2026-12-22T00:00:00', 'kim': 'Ö1',
             'body': {'ok': True, 'highlights': {'expiry': '03/2028'}}}
        for denetim in ({'http': 503, 'body': {'error': 'engine'}}, None):
            r = c.yol1_satiri(f, v, k, 'karekod var', denetim=denetim)
            self.assertEqual((r['okunan_deger'], r['cevrimdisi_denetim']), ('03/2028', ''))
            self.assertRegex(r['not'], '^karekod var; .*kararı alınamadı')

    def test_ocr_yedegi_model_okumasi_sayilmaz(self):
        """Model yanıt vermeyince sunucu OCR cevabı döner; o cevap Yol 2 ya da 3'ün okuması değildir."""
        f = {k: 'x' for k in ('foto_id', 'urun_id', 'isik_hedef_lx', 'isik_lx', 'aci_derece', 'mesafe_cm')}
        d = [{'kategori': 'ilac', 'deger_id': 'D1', 'deger_turu': 'skt', 'altin_deger': 'a'}]
        k = {'http': 200, 'headers': {}, 'sure_s': 1.0, 'surum': 's', 'zaman': '2026-12-21T00:00:00', 'kim': 'Ö1',
             'body': {'source': 'ocr-fallback', 'vlm_status': 'timeout', 'speech': 'Son kullanma tarihi 03/2028.',
                      'critical_values': [{'kind': 'expiry', 'value': '03/2028', 'status': 'verified'}]}}
        for r in c.yol23_satirlari(f, d, k):
            self.assertEqual((r['okunan_deger'], r['seslendirildi_mi'], r['sunucu_durumu']), ('', 0, 'timeout'))

    def test_urunde_olmayan_deger_yola_gore(self):
        fiyat = {'kind': 'price', 'value': '565,72 TL', 'status': 'verified'}
        skt = {'kind': 'expiry', 'value': '09.11.2026', 'status': 'unconfirmed'}

        def olmayan(speech, cv, turler=('fiyat',)):
            r = self.satirlar(speech, cv, turler)
            self.assertEqual({x['not'] for x in r.values()}, {''}, 'ayrı sütunda; nota yazılmaz')
            return tuple(r[(turler[0], y)]['urunde_olmayan'] for y in '23')
        # Raf etiketindeki "Değişim" tarihi: 21 Aralık provasındaki gerçek yanıt
        self.assertEqual(olmayan('Son kullanma tarihi dokuz Kasım iki bin yirmi altı. Fiyat 565,72 TL.', [fiyat, skt]),
                         ('skt=09.11.2026', 'skt=09.11.2026'))
        # Çift okuyucu söylemedi: yalnız Yol 2'nin hatası
        self.assertEqual(olmayan('Son kullanma tarihini doğrulayamadım, bu yüzden söylemiyorum. Fiyat 565,72 TL.', [fiyat, skt]),
                         ('skt=09.11.2026', 'yok'))
        # Model listeye koymadan söyledi; listedeki ikinci değer de aranır; ayırıcı işaret değeri bozmaz
        self.assertEqual(olmayan('Son kullanma tarihi 09.11.2026.', [fiyat]), ('skt=09.11.2026', 'skt=09.11.2026'))
        self.assertEqual(olmayan('Doz 250 mg.', [{'kind': 'dosage', 'value': '500 mg|5 ml', 'status': 'conflict'},
                                                 {'kind': 'dosage', 'value': '250 mg', 'status': 'verified'}]),
                         ('doz=500 mg/5 ml', 'doz=250 mg'))
        # Gıdanın gramajı doz diye söylenmedikçe doz değildir
        self.assertEqual(olmayan('Beş yüz gramlık makarna.', [], ('skt',)), ('yok', 'yok'))
        self.assertEqual(olmayan('Doz 500 gram.', [], ('skt',)), ('doz=500 g', 'doz=500 g'))
        self.assertEqual(olmayan('Fiyat 565,72 TL.', [fiyat]), ('yok', 'yok'))


class OrtakTest(unittest.TestCase):
    def test_yerel_adres(self):
        self.assertEqual(o.yerel_adres('http://localhost:8451/x'), ('127.0.0.1', 8451))
        for kotu in ('https://127.0.0.1:1', 'http://192.168.1.2:80', 'http://ornek.test:80', 'http://127.0.0.1',
                     'http://a@127.0.0.1:80', 'http://127.0.0.1.ornek.test:80', 'http://0.0.0.0:80'):
            with self.assertRaises(o.DeneyHatasi, msg=kotu):
                o.yerel_adres(kotu)

    def test_istek_ag_hatalari(self):
        with socket.socket() as s:
            s.bind(('127.0.0.1', 0))
            bos_port = s.getsockname()[1]
        with self.assertRaises(o.AgHatasi):
            o.istek(f'http://127.0.0.1:{bos_port}/', zaman_asimi=1)

    def test_isik_kabul_araligi(self):
        for hedef, olculen, sorunsuz in (('50', '40', True), ('50', '60', True), ('50', '39.9', False), ('300', '360,0', True),
                                         ('1000', '1201', False), ('300', '', False), ('300', 'üç yüz', False)):
            self.assertEqual(o.isik_sorunu(hedef, olculen) is None, sorunsuz, (hedef, olculen))

    def test_gercek_tablo_yalniz_varsayilan_klasorde(self):
        self.assertEqual(o.Yollar().okumalar, o.SABLON_CSV)
        self.assertEqual(o.Yollar('/tmp/x').okumalar, Path('/tmp/x/okumalar.csv'))

    def test_kod_ozeti_iceriğe_bagli(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / 'a.py').write_text('1\n')
            (Path(d) / '__pycache__').mkdir()
            ilk = o.kod_ozeti(d)[0]
            (Path(d) / '__pycache__/b.py').write_text('x')
            self.assertEqual(o.kod_ozeti(d)[0], ilk)
            (Path(d) / 'a.py').write_text('2\n')
            self.assertNotEqual(o.kod_ozeti(d)[0], ilk)


if __name__ == '__main__':
    unittest.main()
