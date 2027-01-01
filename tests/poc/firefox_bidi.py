"""Masa köprüsü sayfasını gerçek tarayıcıda deneyen testler için küçük bir başsız Firefox sürücüsü (WebDriver BiDi).

Yalnız standart kitaplık: geckodriver, Selenium ya da websockets gerekmez. Her açılış kendi geçici profilini kullanır
(kullanıcının profiline dokunmaz), mikrofon sahtedir, ses çıkışı sıfırdır, dışarıya hiçbir istek yapılmaz.
"""
import base64
import json
import os
import re
import shutil
import signal
import socket
import struct
import subprocess
import tempfile
import threading
import time
from pathlib import Path

PREFS = {
    'media.navigator.permission.disabled': True,     # no permission prompt ...
    'media.navigator.streams.fake': True,            # ... and never the real microphone
    'media.volume_scale': '0.0',                     # nobody hears the tests
    'media.autoplay.default': 0,
    'media.autoplay.blocking_policy': 0,
    'focusmanager.testmode': True,                   # :focus and key presses work without a window manager
    'browser.shell.checkDefaultBrowser': False,
    'browser.startup.page': 0,
    'browser.aboutwelcome.enabled': False,
    'browser.newtabpage.enabled': False,
    'datareporting.policy.dataSubmissionEnabled': False,
    'datareporting.healthreport.uploadEnabled': False,
    'toolkit.telemetry.enabled': False,
    'app.update.auto': False,
    'app.normandy.enabled': False,
    'extensions.update.enabled': False,
    'extensions.getAddons.cache.enabled': False,
    'browser.safebrowsing.malware.enabled': False,
    'browser.safebrowsing.phishing.enabled': False,
    'browser.safebrowsing.downloads.enabled': False,
    'network.captive-portal-service.enabled': False,
    'network.connectivity-service.enabled': False,
    'network.dns.disablePrefetch': True,
    'network.prefetch-next': False,
    'services.settings.server': 'data:,#remote-settings-dummy/v1',
    # everything but this machine goes to a closed proxy port
    'network.proxy.type': 1,
    'network.proxy.http': '127.0.0.1', 'network.proxy.http_port': 9,
    'network.proxy.ssl': '127.0.0.1', 'network.proxy.ssl_port': 9,
    'network.proxy.no_proxies_on': '127.0.0.1,localhost',
    'network.proxy.allow_hijacking_localhost': False,
}


def find_firefox():
    """Firefox'un yolu ya da None (REHBER_FIREFOX ile başka bir yol verilebilir)."""
    return os.environ.get('REHBER_FIREFOX') or shutil.which('firefox-esr') or shutil.which('firefox')


class BidiError(RuntimeError):
    pass


class _WebSocket:
    """The client half of RFC 6455 that BiDi needs: text messages, fragments, ping/pong."""

    def __init__(self, host, port, path):
        self.s = socket.create_connection((host, port), timeout=20)
        key = base64.b64encode(os.urandom(16)).decode()
        self.s.sendall((f'GET {path} HTTP/1.1\r\nHost: {host}:{port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n'
                        f'Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n').encode())
        self.buf = b''
        while b'\r\n\r\n' not in self.buf:
            self.buf += self._recv()
        head, self.buf = self.buf.split(b'\r\n\r\n', 1)
        if b' 101 ' not in head.split(b'\r\n')[0]:
            raise BidiError(head.decode('latin-1')[:200])
        self.lock = threading.Lock()

    def _recv(self):
        got = self.s.recv(1 << 16)
        if not got:
            raise BidiError('bağlantı kapandı')
        return got

    def _take(self, n):
        while len(self.buf) < n:
            self.buf += self._recv()
        out, self.buf = self.buf[:n], self.buf[n:]
        return out

    def _frame(self, op, data):
        n, mask = len(data), os.urandom(4)
        head = bytes([0x80 | op]) + (bytes([0x80 | n]) if n < 126 else bytes([0x80 | 126]) + struct.pack('>H', n)
                                     if n < 65536 else bytes([0x80 | 127]) + struct.pack('>Q', n))
        full = (mask * (n // 4 + 1))[:n]
        body = (int.from_bytes(data, 'big') ^ int.from_bytes(full, 'big')).to_bytes(n, 'big') if n else b''
        with self.lock:
            self.s.sendall(head + mask + body)

    def send(self, text):
        self._frame(1, text.encode('utf-8'))

    def recv(self, timeout):
        self.s.settimeout(timeout)
        out = b''
        while True:
            b0, b1 = self._take(2)
            n = b1 & 0x7f
            if n == 126:
                n = struct.unpack('>H', self._take(2))[0]
            elif n == 127:
                n = struct.unpack('>Q', self._take(8))[0]
            data = self._take(n)
            op = b0 & 0x0f
            if op == 9:
                self._frame(10, data)
            elif op == 8:
                raise BidiError('tarayıcı bağlantıyı kapattı')
            elif op in (0, 1):
                out += data
                if b0 & 0x80:
                    return out.decode('utf-8')

    def close(self):
        self.s.close()


def _plain(v):
    """A BiDi RemoteValue as a Python value."""
    t = v.get('type')
    if t in ('undefined', 'null'):
        return None
    if t == 'number':
        x = v['value']
        return {'NaN': float('nan'), '-0': 0, 'Infinity': float('inf'), '-Infinity': float('-inf')}.get(x, x) \
            if isinstance(x, str) else x
    if t in ('string', 'boolean', 'bigint'):
        return v['value']
    if t in ('array', 'set'):
        return [_plain(x) for x in v.get('value', [])]
    if t == 'object':
        return {k if isinstance(k, str) else _plain(k): _plain(x) for k, x in v.get('value', [])}
    return f'<{t}>'


class Firefox:
    """with Firefox() as ff: ff.go(url); ff.js('await ...; return ...'); ff.keys('s')"""

    def __init__(self, prefs=None):
        self.prefs = {**PREFS, **(prefs or {})}

    def __enter__(self):
        self.dir = tempfile.mkdtemp(prefix='rehber-ff-')
        (Path(self.dir) / 'user.js').write_text(
            ''.join(f'user_pref({json.dumps(k)}, {json.dumps(v)});\n' for k, v in self.prefs.items()), encoding='utf-8')
        env = {**os.environ, 'MOZ_CRASHREPORTER_DISABLE': '1', 'TMPDIR': self.dir}
        show = os.environ.get('REHBER_FIREFOX_WAYLAND')   # a Wayland socket (kwin_wayland --virtual): not headless
        if show:
            env.update(WAYLAND_DISPLAY=show, MOZ_ENABLE_WAYLAND='1')
        else:
            env['MOZ_HEADLESS'] = '1'
        self.errlog = open(Path(self.dir) / 'stderr.txt', 'w+', encoding='utf-8', errors='replace')
        self.proc = subprocess.Popen([find_firefox(), *([] if show else ['--headless']), '--no-remote', '--profile', self.dir,
                                      '--remote-debugging-port', '0', 'about:blank'],
                                     stdout=subprocess.DEVNULL, stderr=self.errlog, env=env, start_new_session=True)
        try:
            host, port = self._address()
            self.ws = _WebSocket(host, port, '/session')
            self.n = 0
            self.events = []
            self.cmd('session.new', {'capabilities': {}})
            self.cmd('session.subscribe', {'events': ['log.entryAdded']})
            self.ctx = self.cmd('browsingContext.getTree', {})['contexts'][0]['context']
            self.cmd('browsingContext.activate', {'context': self.ctx})
        except BaseException:
            self.__exit__(None, None, None)
            raise
        return self

    def _address(self, seconds=30):
        end = time.monotonic() + seconds
        while time.monotonic() < end and self.proc.poll() is None:
            m = re.search(r'WebDriver BiDi listening on ws://([\d.]+):(\d+)',
                          (Path(self.dir) / 'stderr.txt').read_text(encoding='utf-8', errors='replace'))
            if m:
                return m.group(1), int(m.group(2))
            time.sleep(0.05)
        raise BidiError('Firefox açılmadı')

    def __exit__(self, *exc):
        try:
            self.ws.close()
        except (AttributeError, OSError):
            pass
        self._signal(signal.SIGTERM)
        try:
            self.proc.wait(10)
        except subprocess.TimeoutExpired:
            pass
        self._signal(signal.SIGKILL)
        self.proc.wait()
        self.errlog.close()
        shutil.rmtree(self.dir, ignore_errors=True)

    def _signal(self, sig):   # the whole group: where `firefox` is a script, the browser is its child
        try:
            os.killpg(self.proc.pid, sig)
        except (ProcessLookupError, PermissionError):
            pass

    def cmd(self, method, params, timeout=30):
        self.n += 1
        self.ws.send(json.dumps({'id': self.n, 'method': method, 'params': params}))
        end = time.monotonic() + timeout
        while True:
            got = json.loads(self.ws.recv(max(0.1, end - time.monotonic())))
            if got.get('id') == self.n:
                if got.get('type') == 'error':
                    raise BidiError(f"{method}: {got.get('error')}: {got.get('message')}")
                return got['result']
            if 'method' in got:
                self.events.append(got)

    def go(self, url):
        self.cmd('browsingContext.navigate', {'context': self.ctx, 'url': url, 'wait': 'complete'})

    def js(self, body, timeout=30):
        """Run `body` as an async function in the page; `return` gives the value back (awaited)."""
        r = self.cmd('script.evaluate', {'expression': '(async () => {' + body + '\n})()', 'awaitPromise': True,
                                         'target': {'context': self.ctx}, 'userActivation': True,
                                         'serializationOptions': {'maxObjectDepth': 6}}, timeout)
        if r['type'] == 'exception':
            raise BidiError(r['exceptionDetails']['text'])
        return _plain(r['result'])

    def wait(self, expr, seconds=5.0):
        """Poll a JS expression until it is true; returns its last value."""
        end = time.monotonic() + seconds
        while True:
            v = self.js(f'return ({expr});')
            if v or time.monotonic() > end:
                return v
            time.sleep(0.03)

    def keys(self, *keys):
        """Real key presses (they go wherever the focus is)."""
        acts = [{'type': t, 'value': k} for k in keys for t in ('keyDown', 'keyUp')]
        self.cmd('input.performActions', {'context': self.ctx, 'actions': [{'type': 'key', 'id': 'k', 'actions': acts}]})

    def console_errors(self):
        return [e['params'].get('text') for e in self.events
                if e['method'] == 'log.entryAdded' and e['params'].get('level') == 'error']
