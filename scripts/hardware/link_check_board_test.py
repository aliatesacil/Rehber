#!/usr/bin/env python3
"""Kurulum sonrası bağlantı denemesinin sunucu adımları, gerçek kartla ve gerçek ağla.

Kart `firmware/esp32/RehberBaglantiTest` ile yüklenir. Sketch, RehberPoc'un `PocNet.cpp`'sini değiştirmeden
kullanır. Bu betik bu dizüstünde gerçek REHBER servisini (services/ocr/app.py) yerel ağda TLS ile açar.
Sertifika geçici bir kök CA'dan, dizüstünün yerel IP adresi için üretilir. Kart aynı Wi-Fi ağına bağlanır,
sonra `poc_net::ping()` beş durumla denenir:

| Durum | Beklenen `link::Ping` |
|---|---|
| doğru adres, belirteç ve kök CA | Ok |
| yanlış belirteç | Token |
| başka bir kök CA (ISRG Root X1) | Certificate |
| çözülmeyen ad (`rehber-yok.invalid`) | NoAddress |
| kapalı port | Unreachable |

Wi-Fi şifresi yalnız bir dosyadan okunur ve hiçbir yere yazılmaz. Kayıtta ağ adı, şifre ve belirteç bulunmaz.
Ayarlar kartta yalnız RAM'de tutulur, NVS'e yazılmaz.

  .tools/placement-python/bin/python scripts/hardware/link_check_board_test.py --ssid-file A --pass-file B --log kayit.txt
"""
import argparse
import os
import pathlib
import secrets
import socket
import subprocess
import sys
import tempfile
import time

ROOT = pathlib.Path(__file__).resolve().parents[2]
SERVER_PY = ROOT / '.tools/agent-e2e/bin/python'
ISRG = pathlib.Path('/etc/ssl/certs/ISRG_Root_X1.pem')

SERVER_CODE = r'''
import os, ssl, sys
from wsgiref.simple_server import make_server, WSGIRequestHandler
sys.path.insert(0, sys.argv[1])
import app
class Quiet(WSGIRequestHandler):
    def log_message(self, *a): pass
srv = make_server('0.0.0.0', int(sys.argv[2]), app.create_app(), handler_class=Quiet)
ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
ctx.load_cert_chain(sys.argv[3], sys.argv[4])
srv.socket = ctx.wrap_socket(srv.socket, server_side=True)
print('ready', flush=True)
srv.serve_forever()
'''

CASES = (
    # name, url, token, ca, expected
    ('dogru', 'good', 'good', 'good', 'Ok'),
    ('yanlis-belirtec', 'good', 'bad', 'good', 'Token'),
    ('yanlis-kok-ca', 'good', 'good', 'isrg', 'Certificate'),
    ('olmayan-ad', 'noname', 'good', 'good', 'NoAddress'),
    ('kapali-port', 'closed', 'good', 'good', 'Unreachable'),
    ('yeniden-dogru', 'good', 'good', 'good', 'Ok'),
)


def lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('192.0.2.1', 9))   # no packet is sent: only picks the outgoing interface
        return s.getsockname()[0]
    finally:
        s.close()


def free_port():
    with socket.socket() as s:
        s.bind(('0.0.0.0', 0))
        return s.getsockname()[1]


def make_certs(tmp, ip):
    """A throwaway root CA and a server certificate for `ip` signed by it."""
    ca_key, ca_crt = tmp / 'ca.key', tmp / 'ca.crt'
    key, csr, crt = tmp / 'srv.key', tmp / 'srv.csr', tmp / 'srv.crt'
    run = lambda *a: subprocess.run(list(a), check=True, capture_output=True)   # noqa: E731
    run('openssl', 'req', '-x509', '-newkey', 'ec', '-pkeyopt', 'ec_paramgen_curve:prime256v1', '-nodes',
        '-keyout', str(ca_key), '-out', str(ca_crt), '-days', '2', '-subj', '/CN=REHBER test kok CA',
        '-addext', 'basicConstraints=critical,CA:TRUE', '-addext', 'keyUsage=critical,keyCertSign,cRLSign')
    run('openssl', 'req', '-newkey', 'ec', '-pkeyopt', 'ec_paramgen_curve:prime256v1', '-nodes',
        '-keyout', str(key), '-out', str(csr), '-subj', f'/CN={ip}')
    ext = tmp / 'ext.cnf'
    ext.write_text(f'subjectAltName=IP:{ip}\nbasicConstraints=CA:FALSE\nextendedKeyUsage=serverAuth\n')
    run('openssl', 'x509', '-req', '-in', str(csr), '-CA', str(ca_crt), '-CAkey', str(ca_key), '-CAcreateserial',
        '-out', str(crt), '-days', '2', '-extfile', str(ext))
    return ca_crt.read_text(), crt, key


class Board:
    def __init__(self, port, log):
        import serial  # noqa: PLC0415
        self.p = serial.Serial()
        self.p.port, self.p.baudrate, self.p.timeout = port, 115200, 0.2
        self.p.dtr = self.p.rts = False
        self.p.open()
        self.log, self.buf = log, b''

    def reset(self):
        self.p.rts = True
        time.sleep(0.12)
        self.p.rts = False

    def wait(self, prefix, timeout):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            self.buf += self.p.read(4096)
            while b'\n' in self.buf:
                raw, self.buf = self.buf.split(b'\n', 1)
                line = raw.decode('utf-8', 'replace').strip()
                if line and not line.startswith(('OK pass', 'OK ssid')):
                    self.log.append(line)
                if line.startswith(prefix):
                    return line
        raise SystemExit(f'kart cevap vermedi: {prefix}')

    def send(self, line, wait=None, timeout=10):
        self.p.write((line + '\n').encode('utf-8'))
        time.sleep(0.03)
        return self.wait(wait, timeout) if wait else None

    def send_ca(self, pem):
        self.send('ca')
        for line in pem.strip().splitlines():
            self.send(line)
        return self.send('end', 'CA bytes=')


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--port', default='/dev/ttyUSB0')
    ap.add_argument('--ssid-file', required=True, help='ağ adı bu dosyada (tek satır)')
    ap.add_argument('--pass-file', required=True, help='Wi-Fi şifresi bu dosyada (tek satır); yazdırılmaz')
    ap.add_argument('--log', help='kart çıktısının kaydı (ağ adı, şifre ve belirteç olmadan)')
    args = ap.parse_args(argv)
    ssid = pathlib.Path(args.ssid_file).read_text(encoding='utf-8').strip('\r\n')
    password = pathlib.Path(args.pass_file).read_text(encoding='utf-8').strip('\r\n')
    ip = lan_ip()
    token = secrets.token_hex(24)
    log, results = [], []
    with tempfile.TemporaryDirectory(prefix='rehber-link-') as tmp:
        tmp = pathlib.Path(tmp)
        ca_pem, crt, key = make_certs(tmp, ip)
        port, closed = free_port(), free_port()
        env = dict(os.environ, REHBER_TOKEN=token, REHBER_STT_ENGINE='disabled', REHBER_AGENT_LLM='',
                   REHBER_SCENE_ENABLED='')
        server = subprocess.Popen([str(SERVER_PY), '-c', SERVER_CODE, str(ROOT / 'services/ocr'), str(port), str(crt),
                                   str(key)], env=env, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        try:
            if server.stdout.readline().strip() != 'ready':
                raise SystemExit('sunucu açılmadı')
            board = Board(args.port, log)
            board.reset()
            board.wait('READY', 40)
            board.send('ssid ' + ssid, 'OK ssid')
            board.send('pass ' + password, 'OK pass')
            join = board.send('join', 'JOIN', 30)
            print(join)
            if 'connected=1' not in join:
                raise SystemExit('kart ağa bağlanamadı')
            urls = {'good': f'https://{ip}:{port}', 'noname': f'https://rehber-yok.invalid:{port}',
                    'closed': f'https://{ip}:{closed}'}
            tokens = {'good': token, 'bad': secrets.token_hex(24)}
            cas = {'good': ca_pem, 'isrg': ISRG.read_text()}
            for name, url, tok, ca, want in CASES:
                board.send('url ' + urls[url], 'OK url')
                board.send('token ' + tokens[tok], 'OK token')
                board.send_ca(cas[ca])
                line = board.send('ping', 'PING', 60)
                got = line.split('result=')[1].split()[0]
                ms = line.split('ms=')[1].split()[0]
                results.append((name, want, got, ms))
                print(f'{name:16} beklenen {want:12} kart {got:12} {ms} ms {"✓" if got == want else "✗"}')
        finally:
            server.terminate()
            server.wait(5)
    if args.log:
        clean = [ln.replace(token, '<belirteç>').replace(ip, '<ip>') for ln in log if ssid not in ln]
        pathlib.Path(args.log).write_text('\n'.join(clean) + '\n' + '\n'.join(
            f'CASE {n} want={w} got={g} ms={m}' for n, w, g, m in results) + '\n', encoding='utf-8')
    bad = [r for r in results if r[1] != r[2]]
    print(f'{len(results) - len(bad)}/{len(results)} durum beklendiği gibi')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
