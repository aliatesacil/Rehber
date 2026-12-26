"""Firefox'u REHBER'e ait ayrı bir profille sürer (WebDriver BiDi, yalnız standart kütüphane). shop_order.py kullanır.

Kullanıcının kendi Firefox profiline hiç dokunulmaz: her zaman `--profile <REHBER klasörü> --no-remote`. Bağlantı yalnız
bu bilgisayarın içindedir (127.0.0.1). Otomasyon gizlenmez (`navigator.webdriver` açık kalır): bunu istemeyen site
reddederse iş orada biter, dolanılmaz.
"""
import base64
import json
import os
import pathlib
import secrets
import shutil
import socket
import struct
import subprocess
import threading
import time

SERVER_FILE = 'WebDriverBiDiServer.json'      # Firefox writes the port here
MAX_MESSAGE = 16 * 1024 * 1024
# user.js of the profile: no pictures (nobody looks at them; pages open faster), no first-run pages, no saved passwords
PREFS = {
    'permissions.default.image': 2,
    'browser.shell.checkDefaultBrowser': False,
    'browser.aboutwelcome.enabled': False,
    'browser.startup.page': 0,
    'browser.startup.homepage_override.mstone': 'ignore',
    'datareporting.policy.dataSubmissionEnabled': False,
    'toolkit.telemetry.enabled': False,
    'app.normandy.enabled': False,
    'app.update.auto': False,
    'signon.rememberSignons': False,
    'extensions.formautofill.creditCards.enabled': False,
    'dom.disable_beforeunload': True,
    'network.captive-portal-service.enabled': False,
    'browser.sessionstore.resume_from_crash': False,
}


class BrowserError(Exception):
    """`kind`: 'missing' (Firefox yok), 'start', 'lost', 'timeout', 'script', 'load'."""

    def __init__(self, kind, message=''):
        super().__init__(f'{kind}: {message}' if message else kind)
        self.kind = kind


class _Socket:
    """The client side of one WebSocket, text messages only."""

    def __init__(self, host, port, path, timeout):
        self.sock = socket.create_connection((host, port), timeout=timeout)
        self.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        key = base64.b64encode(secrets.token_bytes(16)).decode()
        self.sock.sendall((f'GET {path} HTTP/1.1\r\nHost: {host}:{port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n'
                           f'Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n').encode())
        self.rest = b''
        while b'\r\n\r\n' not in self.rest:
            self.rest += self._recv()
        head, self.rest = self.rest.split(b'\r\n\r\n', 1)
        if b' 101 ' not in head.split(b'\r\n', 1)[0]:
            raise BrowserError('start', 'WebSocket kabul edilmedi')

    def _recv(self):
        data = self.sock.recv(65536)
        if not data:
            raise BrowserError('lost', 'bağlantı kapandı')
        return data

    def _take(self, n):
        while len(self.rest) < n:
            self.rest += self._recv()
        out, self.rest = self.rest[:n], self.rest[n:]
        return out

    def _frame(self, opcode, data):
        n = len(data)
        head = bytes([0x80 | opcode]) + (bytes([0x80 | n]) if n < 126 else bytes([0xfe]) + struct.pack('>H', n)
                                         if n < 65536 else bytes([0xff]) + struct.pack('>Q', n))
        mask = secrets.token_bytes(4)
        body = (int.from_bytes(data, 'big') ^ int.from_bytes((mask * (n // 4 + 1))[:n], 'big')).to_bytes(n, 'big') if n else b''
        self.sock.sendall(head + mask + body)

    def send(self, text):
        self._frame(1, text.encode())

    def receive(self, deadline):
        """The next text message; BrowserError('timeout') after `deadline` (time.monotonic)."""
        parts = []
        while True:
            left = deadline - time.monotonic()
            if left <= 0:
                raise BrowserError('timeout')
            self.sock.settimeout(left)
            try:
                first, second = self._take(2)
                n = second & 0x7f
                if n == 126:
                    n = struct.unpack('>H', self._take(2))[0]
                elif n == 127:
                    n = struct.unpack('>Q', self._take(8))[0]
                if n > MAX_MESSAGE:
                    raise BrowserError('lost', 'ileti çok büyük')
                data = self._take(n)
            except TimeoutError:
                raise BrowserError('timeout') from None
            except OSError as e:
                raise BrowserError('lost', type(e).__name__) from None
            opcode = first & 0x0f
            if opcode == 8:
                raise BrowserError('lost', 'tarayıcı kapandı')
            if opcode == 9:
                self._frame(10, data)
            elif opcode in (0, 1):
                parts.append(data)
                if first & 0x80:
                    return b''.join(parts).decode('utf-8', 'replace')

    def close(self):
        try:
            self.sock.close()
        except OSError:
            pass


def find_firefox():
    return shutil.which('firefox-esr') or shutil.which('firefox')


class Browser:
    """Tek sekme. Komutlar sırayla çalışır; sayfada çalışan her işlev JSON alır, JSON verir."""

    def __init__(self, profile, headless=True, firefox=None, start_timeout=30.0, extra_prefs=None):
        self.profile = pathlib.Path(profile).expanduser()
        self.headless, self.firefox, self.start_timeout = headless, firefox or find_firefox(), start_timeout
        self.prefs = {**PREFS, **(extra_prefs or {})}
        self.process = self.ws = self.context = None
        self.lock = threading.RLock()
        self._id = 0
        self.agree = None            # (words of a window.confirm()) -> answer it with yes?; None: always no

    # --- start and stop ---------------------------------------------------------------------------------------------
    @property
    def running(self):
        return self.ws is not None and self.process is not None and self.process.poll() is None

    def start(self):
        with self.lock:
            if self.running:
                return self
            self.close()
            if not self.firefox:
                raise BrowserError('missing', 'Firefox kurulu değil')
            self.profile.mkdir(parents=True, exist_ok=True, mode=0o700)
            (self.profile / 'user.js').write_text(
                ''.join(f'user_pref({json.dumps(k)}, {json.dumps(v)});\n' for k, v in self.prefs.items()), encoding='utf-8')
            server = self.profile / SERVER_FILE
            server.unlink(missing_ok=True)
            cmd = [self.firefox, '--profile', str(self.profile), '--no-remote', '--remote-debugging-port', '0']
            env = dict(os.environ)
            if self.headless:
                cmd.append('--headless')
                env['MOZ_HEADLESS'] = '1'
            self.process = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                            stderr=subprocess.DEVNULL, env=env, start_new_session=True)
            deadline = time.monotonic() + self.start_timeout
            try:
                while True:
                    if self.process.poll() is not None:
                        raise BrowserError('start', f'Firefox kapandı ({self.process.returncode})')
                    try:
                        where = json.loads(server.read_text())
                        self.ws = _Socket(where.get('ws_host', '127.0.0.1'), int(where['ws_port']), '/session', 5)
                        break
                    except (OSError, ValueError, KeyError):
                        if time.monotonic() > deadline:
                            raise BrowserError('start', 'Firefox hazır olmadı') from None
                        time.sleep(0.05)
                # window.confirm() stays open until `agree` has answered it (see _prompt); every other dialog is closed by the browser
                self.command('session.new', {'capabilities': {'alwaysMatch': {'unhandledPromptBehavior': {'confirm': 'ignore'}}}})
                self.command('session.subscribe', {'events': ['browsingContext.userPromptOpened']})
                self.context = self.command('browsingContext.getTree', {})['contexts'][0]['context']
            except BrowserError:
                self.close()
                raise
            return self

    def close(self):
        with self.lock:
            ws, self.ws, self.context = self.ws, None, None
            process, self.process = self.process, None
            if ws is not None:
                try:
                    self.ws = ws
                    self.command('browser.close', {}, timeout=3)
                except BrowserError:
                    pass
                self.ws = None
                ws.close()
            if process is not None:
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)

    def __enter__(self):
        return self.start()

    def __exit__(self, *exc):
        self.close()

    # --- commands ---------------------------------------------------------------------------------------------------
    def command(self, method, params, timeout=15.0):
        with self.lock:
            if self.ws is None:
                raise BrowserError('lost', 'tarayıcı açık değil')
            self._id += 1
            number, deadline = self._id, time.monotonic() + timeout
            try:
                self.ws.send(json.dumps({'id': number, 'method': method, 'params': params}))
            except OSError as e:
                raise BrowserError('lost', type(e).__name__) from None
            while True:
                got = json.loads(self.ws.receive(deadline))
                if got.get('method') == 'browsingContext.userPromptOpened':
                    self._prompt(got.get('params') or {})
                if got.get('id') != number:       # an event, or the late answer of a command that timed out
                    continue
                if got.get('type') == 'error' or 'error' in got:
                    raise BrowserError('script', f'{got.get("error")}: {str(got.get("message"))[:200]}')
                return got.get('result') or {}

    def _prompt(self, asked):
        """The page asks something in the browser's own dialog and waits. Yes only if `agree` says so of its words."""
        if asked.get('type') != 'confirm':
            return
        yes = bool(self.agree and self.agree(str(asked.get('message') or '')))
        self._id += 1
        try:
            self.ws.send(json.dumps({'id': self._id, 'method': 'browsingContext.handleUserPrompt',
                                     'params': {'context': asked.get('context'), 'accept': yes}}))
        except OSError as e:
            raise BrowserError('lost', type(e).__name__) from None

    def goto(self, url, timeout=15.0):
        """Open an address; returns when its document is there ('interactive'), not when every advert is."""
        try:
            self.command('browsingContext.navigate', {'context': self.context, 'url': url, 'wait': 'interactive'},
                         timeout=timeout)
        except BrowserError as e:
            if e.kind == 'script':
                raise BrowserError('load', str(e)) from None
            raise

    def call(self, function, arg=None, timeout=15.0):
        """`function` (JS source, one JSON argument) in the page, in a sandbox the page's own scripts cannot reach."""
        source = f'async (text) => JSON.stringify((await ({function})(JSON.parse(text))) ?? null)'
        got = self.command('script.callFunction', {
            'functionDeclaration': source, 'awaitPromise': True, 'target': {'context': self.context, 'sandbox': 'rehber'},
            'arguments': [{'type': 'string', 'value': json.dumps(arg)}]}, timeout=timeout)
        if got.get('type') != 'success':
            raise BrowserError('script', str((got.get('exceptionDetails') or {}).get('text'))[:200])
        return json.loads(got['result'].get('value') or 'null')

    def wait(self, function, arg=None, timeout=10.0, every=0.05):
        """Repeat `function` until it returns something truthy; a page change in between is not an error."""
        deadline = time.monotonic() + timeout
        while True:
            try:
                got = self.call(function, arg, timeout=max(0.5, deadline - time.monotonic()))
                if got:
                    return got
            except BrowserError as e:
                if e.kind != 'script':
                    raise
            if time.monotonic() > deadline:
                raise BrowserError('timeout')
            time.sleep(every)

    def press_enter(self, i):
        """A real Enter key in the element shop_page.js keeps as number `i` (many search boxes have no form)."""
        self.call('(i) => { rehberItems[i].focus(); return true; }', i)
        self.command('input.performActions', {'context': self.context, 'actions': [{'type': 'key', 'id': 'klavye', 'actions': [
            {'type': 'keyDown', 'value': '\ue007'}, {'type': 'keyUp', 'value': '\ue007'}]}]})
