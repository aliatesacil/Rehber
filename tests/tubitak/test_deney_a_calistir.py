"""deney_a_calistir.py uçtan uca testi: sahte bir yerel sunucuyla (SENTETİK yanıtlar, gerçek ölçüm değildir)."""
import csv
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / 'scripts/tubitak/deney_a_calistir.py'
HEADER = ROOT / 'docs/tubitak-2204a/veri/deney_a_okumalar.csv'


class FakeServer(BaseHTTPRequestHandler):
    describe_calls = 0

    def log_message(self, *a):
        pass

    def do_POST(self):
        self.rfile.read(int(self.headers.get('Content-Length', 0)))
        assert self.headers['Authorization'].startswith('Bearer ')
        assert len(self.headers['X-Request-Id']) == 32
        u = urlparse(self.path)
        q = parse_qs(u.query).get('question', [''])[0]
        if u.path == '/v1/ask':
            intent = {'Doz ne?': 'dosage', 'Son kullanma tarihi ne?': 'expiry'}.get(q, 'other')
            body = {'ok': True, 'answer': 'Doz 500 mg.' if intent == 'dosage' else 'Son kullanma tarihi 03/2028.',
                    'highlights': {'dosage': '500 mg', 'expiry': '03/2028'}, 'aim': 'ok'}
            hdrs = {'X-Detected-Intent': intent, 'X-Aim': 'right'}
        else:
            FakeServer.describe_calls += 1
            if FakeServer.describe_calls == 1:  # ilk istek: bulut çağrılamadı → betik bir kez yinelemeli
                body = {'ok': True, 'source': 'ocr-fallback', 'speech': '', 'critical_values': []}
            else:
                body = {'ok': True, 'source': 'vlm+ocr', 'vlm_status': 'ok', 'vlm_model': 'sahte-model',
                        'speech': 'Elinde bir ilaç kutusu var. Doz bilgisini doğrulayamadım, bu yüzden söylemiyorum. '
                                  'Son kullanma tarihi 03/2028.',
                        'retake_advice': 'closer',
                        'critical_values': [{'kind': 'dosage', 'value': '800 mg', 'status': 'conflict'},
                                            {'kind': 'expiry', 'value': '03/2028', 'status': 'verified'}]}
            hdrs = {}
        raw = json.dumps(body).encode('utf-8')
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        for k, v in hdrs.items():
            self.send_header(k, v)
        self.send_header('Content-Length', str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


class DeneyACalistirTest(unittest.TestCase):
    def setUp(self):
        FakeServer.describe_calls = 0
        self.srv = ThreadingHTTPServer(('127.0.0.1', 0), FakeServer)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.tmp = tempfile.TemporaryDirectory()
        d = Path(self.tmp.name)
        (d / 'F001.jpg').write_bytes(b'\xff\xd8sahte\xff\xd9')
        (d / 'fotolar.csv').write_text('foto_id,dosya,urun_id,isik_hedef_lx,isik_lx,aci_derece,mesafe_cm\n'
                                       'F001,F001.jpg,U01,300,310,20,15\n', encoding='utf-8')
        (d / 'altin.csv').write_text('urun_id,kategori,deger_id,deger_turu,altin_deger\n'
                                     'U01,ilac,U01-D1,doz,500 mg\nU01,ilac,U01-D2,skt,03/2028\n', encoding='utf-8')
        self.out = d / 'okumalar.csv'
        self.out.write_text(HEADER.read_text(encoding='utf-8').splitlines()[0] + '\n', encoding='utf-8')
        self.d = d

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()
        self.tmp.cleanup()

    def run_script(self, *extra):
        env = {**os.environ, 'REHBER_TOKEN': 'x' * 40}
        return subprocess.run([sys.executable, str(SCRIPT), '--fotolar', str(self.d / 'fotolar.csv'),
                               '--altin', str(self.d / 'altin.csv'), '--cikti', str(self.out),
                               '--sunucu', f'http://127.0.0.1:{self.srv.server_address[1]}', '--kim', 'Ö1',
                               '--yanitlar', str(self.d / 'yanitlar'), *extra],
                              capture_output=True, text=True, env=env, cwd=self.d)

    def test_kuru_calisma_istek_gondermez(self):
        r = self.run_script('--kuru')
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        self.assertIn('2 değer-fotoğraf gözlemi, 6 CSV satırı', r.stdout)
        self.assertEqual(FakeServer.describe_calls, 0)

    def test_uc_yol_satirlari(self):
        r = self.run_script()
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        with self.out.open(encoding='utf-8') as fh:
            rows = list(csv.DictReader(fh))
        self.assertEqual(len(rows), 6)
        self.assertEqual(FakeServer.describe_calls, 2, 'ocr-fallback bir kez yinelenmeli')
        by = {(r['deger_id'], r['yol']): r for r in rows}
        # Yol 1: OCR değeri söylendi, kadraj ipucu başlıktan
        self.assertEqual(by[('U01-D1', '1')]['okunan_deger'], '500 mg')
        self.assertEqual(by[('U01-D1', '1')]['seslendirildi_mi'], '1')
        self.assertEqual(by[('U01-D1', '1')]['kadraj_ipucu'], 'right')
        # Yol 2: modelin yanlış dozu tek okuyucuda söylenirdi
        self.assertEqual(by[('U01-D1', '2')]['okunan_deger'], '800 mg')
        self.assertEqual(by[('U01-D1', '2')]['seslendirildi_mi'], '1')
        # Yol 3: çift okuyucu yanlış dozu söylemedi, doğrulanmış SKT'yi söyledi
        self.assertEqual(by[('U01-D1', '3')]['seslendirildi_mi'], '0')
        self.assertEqual(by[('U01-D1', '3')]['dogrulama_durumu'], 'conflict')
        self.assertEqual(by[('U01-D2', '3')]['seslendirildi_mi'], '1')
        self.assertEqual(by[('U01-D2', '3')]['tekrar_cek'], '1')
        self.assertEqual(by[('U01-D2', '3')]['model_kimligi'], 'sahte-model')
        # dogru_mu insan tarafından (kör) doldurulur
        self.assertTrue(all(r['dogru_mu'] == '' for r in rows))

    def test_belirtec_yoksa_durur(self):
        env = {k: v for k, v in os.environ.items() if k != 'REHBER_TOKEN'}
        r = subprocess.run([sys.executable, str(SCRIPT), '--fotolar', str(self.d / 'fotolar.csv'),
                            '--altin', str(self.d / 'altin.csv'), '--cikti', str(self.out),
                            '--yanitlar', str(self.d / 'yanitlar')],
                           capture_output=True, text=True, env=env, cwd=self.d)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('REHBER_TOKEN', r.stderr + r.stdout)


if __name__ == '__main__':
    unittest.main()
