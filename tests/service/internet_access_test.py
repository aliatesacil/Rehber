"""Telefonsuz, internet üzerinden: scripts/hardware/run_server.py ve internet_check.py (gerçek TLS, bu makinede)."""
import contextlib
import io
import json
import os
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
import types
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/hardware'))
import internet_check as ic  # noqa: E402
import run_server as rs  # noqa: E402

TOKEN = 'deneme-' + 'a1' * 20


def make_cert(folder, name):
    crt, key = Path(folder) / f'{name}.crt', Path(folder) / f'{name}.key'
    subprocess.run(['openssl', 'req', '-x509', '-newkey', 'ec', '-pkeyopt', 'ec_paramgen_curve:prime256v1', '-nodes', '-days', '2',
                    '-subj', f'/CN={name}', '-addext', 'subjectAltName=DNS:localhost', '-keyout', str(key), '-out', str(crt)],
                   check=True, capture_output=True)
    return crt, key


def ping_app(token):
    """/v1/ping gibi davranır; token None ise herkesi kabul eder."""
    def app(env, start):
        ok = token is None or env.get('HTTP_AUTHORIZATION') == f'Bearer {token}'
        start('200 OK' if ok else '401 Unauthorized', [('X-Request-Id', env.get('HTTP_X_REQUEST_ID', ''))])
        return [b'{"ok":true}' if ok else b'{}']
    return app


class InternetCheck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.crt, cls.key = make_cert(cls.tmp.name, 'sunucu')
        cls.other, _ = make_cert(cls.tmp.name, 'baska')

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def serve(self, app):
        srv = rs.make(app, 0)
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(self.crt, self.key)
        srv.socket = ctx.wrap_socket(srv.socket, server_side=True)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        return f'https://localhost:{srv.server_address[1]}'

    def check(self, url, token=TOKEN, ca=None, **kw):
        return ic.check(url, token, ca or self.crt, **{'home': True, **kw})

    def test_a_good_server_passes(self):
        r = self.check(self.serve(ping_app(TOKEN)))
        self.assertEqual(r.code, 'tamam')
        self.assertGreater(r.ms, 0)

    def test_each_fault_has_its_own_name(self):
        url = self.serve(ping_app(TOKEN))
        self.assertEqual(self.check(url, token='x' * 40).code, 'belirtec')
        self.assertEqual(self.check(url, ca=self.other).code, 'sertifika')
        self.assertEqual(self.check('https://yok.invalid').code, 'adres')
        with socket.socket() as s:
            s.bind(('127.0.0.1', 0))
            closed = s.getsockname()[1]
        self.assertEqual(self.check(f'https://localhost:{closed}').code, 'ulasilamiyor')
        self.assertEqual(self.check(self.serve(lambda env, start: (start('404 Not Found', []), [b''])[1])).code, 'sunucu')

    def test_a_server_that_lets_everyone_in_is_refused(self):
        self.assertEqual(self.check(self.serve(ping_app(None))).code, 'herkese_acik')

    def test_plain_http_is_refused_before_the_token_leaves(self):
        for url in ('http://localhost', 'ftp://x', 'https://', 'https://u:p@localhost'):
            with self.assertRaises(ValueError):
                self.check(url)

    def test_a_home_address_does_not_count_as_the_internet(self):
        url = self.serve(ping_app(TOKEN))
        asked = []
        r = self.check(url, home=False, public_dns=lambda host: asked.append(host) or [])
        self.assertEqual((r.code, asked), ('yalniz_evde', ['localhost']))
        self.assertIn('10 dakika', ic.SAY['yalniz_evde'])      # yeni açılan ad birkaç dakika "yok" görünür (23 Aralık'ta oldu)
        for ip in ('192.168.1.10', '100.101.102.103', '127.0.0.1', 'fd7a:115c:a1e0::1', '169.254.1.1'):
            self.assertFalse(ic.on_internet(ip), ip)
        self.assertTrue(ic.on_internet('8.8.8.8'))

    def test_reads_a_dns_answer(self):
        q = ic.dns_query('ornek.ts.net', 7)
        self.assertEqual(q[:2], b'\x00\x07')
        self.assertIn(b'\x05ornek\x02ts\x03net\x00\x00\x01\x00\x01', q)
        a = b'\x00\x07\x81\x80\x00\x01\x00\x02\x00\x00\x00\x00' + q[12:]
        a += b'\xc0\x0c\x00\x05\x00\x01\x00\x00\x00\x3c\x00\x04\x01a\xc0\x12'       # CNAME: atlanır
        a += b'\xc0\x0c\x00\x01\x00\x01\x00\x00\x00\x3c\x00\x04\x08\x08\x04\x04'
        self.assertEqual(ic.dns_addresses(a, 7), ['8.8.4.4'])
        self.assertEqual(ic.dns_addresses(a, 8), [])                                 # başka sorunun cevabı
        self.assertEqual(ic.dns_addresses(a[:-3], 7), [])                            # kesik

    def test_the_token_is_never_printed_and_never_an_argument(self):
        url, out = self.serve(ping_app(TOKEN)), io.StringIO()
        with mock.patch.dict(os.environ, {'REHBER_TOKEN': TOKEN}), contextlib.redirect_stdout(out):
            self.assertEqual(ic.main(['--url', url, '--ca', str(self.crt), '--ev']), 0)
        self.assertNotIn(TOKEN, out.getvalue())
        self.assertIn('Tamam', out.getvalue())
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            ic.main(['--url', url, '--token', TOKEN])

    def test_the_default_root_is_the_one_the_watch_trusts(self):
        java = (ROOT / 'apps/android/app/src/main/java/org/rehber/bileklik/RootCerts.java').read_text(encoding='utf-8')
        pem = ic.isrg_root_x1()
        body = [x for x in pem.splitlines() if x and '-----' not in x]
        self.assertTrue(all(x in java for x in body))


class RunServer(unittest.TestCase):
    def test_listens_only_inside_the_computer(self):
        srv = rs.make(ping_app(TOKEN), 0)
        self.addCleanup(srv.server_close)
        self.assertEqual(srv.server_address[0], '127.0.0.1')

    def test_no_common_program_shares_the_public_port(self):
        # Funnel, sunucu kapanınca da açık kalır; `python3 -m http.server` 8000'i kullansa klasörü internete açardı.
        self.assertNotIn(rs.PORT, (80, 443, 3000, 5000, 5173, 8000, 8080, 8090, 8443, 8888, 9000, 11434))
        self.assertLess(rs.PORT, 32768)       # Linux'un kendiliğinden dağıttığı aralığın dışında
        for doc in ('services/ocr/README.md',):
            self.assertIn(f'funnel --bg {rs.PORT}', (ROOT / doc).read_text(encoding='utf-8'))

    def test_the_token_file_is_private_and_kept(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'rehber' / 'token'
            first = rs.token(path, {})
            self.assertGreaterEqual(len(first), 32)
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            self.assertEqual(rs.token(path, {}), first)
            self.assertEqual(rs.token(path, {'REHBER_TOKEN': TOKEN}), TOKEN)
            path.chmod(0o644)
            with self.assertRaises(SystemExit):
                rs.token(path, {})

    def test_the_computer_cannot_be_driven_over_the_internet(self):
        env = rs.environment({'REHBER_DESK': '1', 'PATH': '/usr/bin', 'HOME': '/yok'}, TOKEN, Path('/yok'))
        self.assertEqual(env['REHBER_DESK'], '0')
        self.assertEqual(env['REHBER_TOKEN'], TOKEN)
        self.assertEqual(rs.environment({'REHBER_WHISPER_MODEL': 'base'}, TOKEN, Path('/yok'))['REHBER_WHISPER_MODEL'], 'base')

    def test_the_fair_opens_nothing_personal(self):
        mine = {'REHBER_TOKEN': TOKEN, 'REHBER_SOS_NOTIFIERS': 'telegram', 'REHBER_SOS_TELEGRAM_CHAT_IDS': '1', 'REHBER_WEB': '1',
                'REHBER_CONNECTORS': 'mail', 'REHBER_GEOCODER': 'nominatim', 'REHBER_METRICS_FILE': '/x', 'PATH': '/usr/bin'}
        env = rs.environment(rs.fair(mine), TOKEN, Path('/yok'))
        for name in ('REHBER_SOS_NOTIFIERS', 'REHBER_SOS_TELEGRAM_CHAT_IDS', 'REHBER_WEB', 'REHBER_CONNECTORS', 'REHBER_GEOCODER',
                     'REHBER_METRICS_FILE'):
            self.assertNotIn(name, env)
        self.assertEqual((env['REHBER_TOKEN'], env['REHBER_STATE_DB'], env['REHBER_MANAGE'], env['PATH']), (TOKEN, '', '0', '/usr/bin'))

    def start(self, *argv, env=()):
        """main() sahte bir uygulamayla: (create_app anındaki ortam, HOME'da oluşan dosyalar, çıkış iletisi)."""
        seen, app = {}, types.SimpleNamespace(create_app=lambda: seen.update(os.environ) or ping_app(TOKEN))
        with tempfile.TemporaryDirectory() as home, mock.patch.dict(sys.modules, {'service': app}), \
                mock.patch.dict(os.environ, {'HOME': home, 'REHBER_TOKEN': TOKEN, 'REHBER_WARMUP': '0', **dict(env)}), \
                mock.patch.object(rs.shutil, 'which', lambda *a, **k: '/usr/bin/tesseract'), \
                mock.patch.object(rs.Server, 'serve_forever', side_effect=KeyboardInterrupt), \
                mock.patch.object(rs, 'load_model'), mock.patch.object(sys, 'path', list(sys.path)), \
                contextlib.redirect_stdout(io.StringIO()) as self.printed:
            try:
                said = rs.main(list(argv))
            except SystemExit as e:
                said = str(e)
            return seen, sorted(x.name for x in Path(home).rglob('*')), said

    def test_the_fair_leaves_no_file(self):
        env, files, code = self.start('--port', '0', '--sergi', env={'REHBER_CONNECTORS': 'mail'})
        self.assertEqual((env['REHBER_STATE_DB'], files, code), ('', [], 0))
        self.assertNotIn('REHBER_CONNECTORS', env)
        env, files, code = self.start('--port', '0')
        self.assertTrue(env['REHBER_STATE_DB'].endswith('rehber.db'))
        self.assertIn('rehber', files)

    def test_an_emergency_that_reaches_nobody_is_said_at_the_start(self):
        # Ayarsız sunucu SOS'a not_configured diyordu; kullanıcı bunu ilk gerçek çağrıda öğrenirdi (27 Aralık)
        ready = {'REHBER_SOS_NOTIFIERS': 'telegram', 'REHBER_SOS_TELEGRAM_BOT_TOKEN': 't', 'REHBER_SOS_TELEGRAM_CHAT_IDS': '1'}
        half = {**ready, 'REHBER_SOS_TELEGRAM_CHAT_IDS': ''}
        for env, argv, there in (({}, (), True), ({'REHBER_SOS_NOTIFIERS': 'log'}, (), True), (half, (), True),
                                 (ready, (), False), (ready, ('--sergi',), None)):
            with self.subTest(env=env, argv=argv):
                self.start('--port', '0', *argv, env=env)
                said = self.printed.getvalue()
                self.assertEqual('SOS bildirimi kurulu değil: imdat çağrısı kimseye gitmez' in said, there is True)
                self.assertEqual('REHBER_SOS_NOTIFIERS' in said, there is True)      # nasıl kurulacağı
                self.assertEqual('sergi kipi: SOS kimseye gitmez' in said, there is None)

    def test_a_busy_port_says_what_to_do(self):
        with socket.socket() as taken:
            taken.bind(('127.0.0.1', 0))
            taken.listen()
            port = taken.getsockname()[1]
            said = self.start('--port', str(port))[2]
        self.assertIn(f'{port} kapısı açılamadı', said)
        self.assertIn('başka bir pencerede', said)

    def test_the_model_is_loaded_before_the_first_question(self):
        asked, said, stop = [], [], threading.Event()

        def ollama(env, start):
            asked.append(json.loads(env['wsgi.input'].read(int(env['CONTENT_LENGTH']))))
            if len(asked) == 2:
                stop.set()
            start('200 OK', [])
            return [b'{}']
        srv = rs.make(ollama, 0)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        say = lambda text, flush: said.append(text)      # noqa: E731
        url = f'http://127.0.0.1:{srv.server_address[1]}'
        rs.load_model(url, 'm', 8192, stop, every=0.01, say=say)
        self.assertEqual(asked, [{'model': 'm', 'keep_alive': '30m', 'options': {'num_ctx': 8192}}] * 2)
        with socket.socket() as s:
            s.bind(('127.0.0.1', 0))
            closed = s.getsockname()[1]
        rs.load_model(f'http://127.0.0.1:{closed}', 'm', 8192, stop, say=say)
        self.assertEqual(said[0], 'm hazır.')
        self.assertIn('Ollama kapalıysa', said[1])

    def test_waiting_connections_are_limited(self):
        gate, inside, most, lock = threading.Event(), [0], [0], threading.Lock()

        def slow(env, start):
            with lock:
                inside[0] += 1
                most[0] = max(most[0], inside[0])
            gate.wait(5)
            with lock:
                inside[0] -= 1
            start('200 OK', [])
            return [b'x']
        srv = rs.make(slow, 0)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        socks = [socket.create_connection(srv.server_address) for _ in range(rs.MAX_CONNECTIONS + 8)]
        for s in socks:
            s.sendall(b'GET / HTTP/1.0\r\n\r\n')
        for _ in range(100):
            if most[0] >= rs.MAX_CONNECTIONS:
                break
            threading.Event().wait(0.02)
        threading.Event().wait(0.1)
        self.assertEqual(most[0], rs.MAX_CONNECTIONS)
        gate.set()
        for s in socks:
            s.close()


if __name__ == '__main__':
    unittest.main()
