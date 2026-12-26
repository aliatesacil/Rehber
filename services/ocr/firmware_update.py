"""Modüllü saatin kablosuz güncellemesi, sunucu tarafı (docs/architecture/TELEFONSUZ_AJAN.md §4.19).

`REHBER_FIRMWARE_DIR` içindeki `modullu.rfw` paketini, ondan eski yazılımı olan saate verir: POST /v1/firmware,
`X-Firmware: <kart> <yapı no>`. İmzayı saat denetler; sunucuda anahtar yoktur, bu yüzden sunucuyu ele geçiren biri saate
kendi yazılımını kuramaz. Paketi scripts/firmware/firmware_release.py yapar. Klasör verilmezse kapalıdır."""
import json
import os
import re
import struct
import threading

FILE = 'modullu.rfw'
PATH = '/v1/firmware'
BOARD, HEADER = 1, 128
MAX_BYTES = HEADER + 0x330000          # the slot (default_8MB.csv)
_ASK_RE = re.compile(r'(\d{1,3}) (\d{1,10})')
_TAG_RE = re.compile(r'[A-Za-z0-9._+-]*m\.(\d{1,10})')   # "poc-0.6m.5": the module watch, build 5, with the update key

_VERSION_RE = re.compile(r'poc-(\d+\.\d+)([vma]?)(?:\.(\d{1,10}))?')
# The letter in the tag -> the model (VERSIONS.md); the tags are in firmware/esp32/RehberPoc/Config.h.
MODELS = {'': "Rehber v82, GPS'li prototip", 'v': 'Rehber v85, mikrofonlu prototip', 'm': 'Rehber v13, modüllü saat',
          'a': 'Rehber v14, anakartlı saat'}


def describe(tag):
    """(model, version, build or None) of the wristband's `fw=`; None when it did not say or is not known here."""
    match = _VERSION_RE.fullmatch(tag or '')
    return (MODELS[match[2]], match[1], match[3]) if match else None


def camera_rests_in_station(state):
    """Is this the module watch, charging? Its firmware refuses live look, the glass scan and the light search there."""
    match = _VERSION_RE.fullmatch(state.get('fw') or '')
    return bool(match and match[2] == 'm' and state.get('usb'))


def build_of(tag):
    """The build number in the wristband's `fw=`, or None: a program that takes no wireless update."""
    match = _TAG_RE.fullmatch(tag or '')
    return int(match[1]) if match else None


class Store:
    def __init__(self, folder):
        self.path = os.path.join(folder, FILE)
        self._lock, self._seen, self._build = threading.Lock(), None, None

    def read(self):
        """(build, package), or None when there is no whole package."""
        try:
            with open(self.path, 'rb') as f:
                data = f.read(MAX_BYTES + 1)
        except OSError:
            return None
        if not HEADER < len(data) <= MAX_BYTES or data[:6] != b'RHFW\x01' + bytes([BOARD]):
            return None
        build, size = struct.unpack('<II', data[8:16])
        return (build, data) if size == len(data) - HEADER else None

    def build(self):
        """The package's build number; the file is read again only when it changed."""
        try:
            stat = os.stat(self.path)
        except OSError:
            return None
        with self._lock:
            if self._seen != (stat.st_mtime_ns, stat.st_size, stat.st_ino):
                got = self.read()
                self._seen, self._build = (stat.st_mtime_ns, stat.st_size, stat.st_ino), got and got[0]
            return self._build


def install(application, folder=None):
    """app.App learns POST /v1/firmware; every other path stays its own. The reading code of app.py is not touched."""
    folder = os.environ.get('REHBER_FIRMWARE_DIR', '').strip() if folder is None else folder
    application.agent.firmware = store = Store(folder) if folder else None
    if store is None:
        return application
    plain = application._dispatch

    def dispatch(env, start_response):
        if env.get('PATH_INFO') != PATH:
            return plain(env, start_response)

        def respond(status, body=b'', kind='application/json', extra=()):
            start_response(status, [('Content-Type', kind), ('Content-Length', str(len(body))), ('Cache-Control', 'no-store'),
                                    ('X-Content-Type-Options', 'nosniff'), *extra])
            return [body]

        def error(status, reason):
            return respond(status, json.dumps({'error': reason}).encode())
        if env.get('REQUEST_METHOD') != 'POST':
            return error('404 Not Found', 'endpoint')
        if application._authorize(env.get('HTTP_AUTHORIZATION', '').encode('utf-8')) is None:
            return error('401 Unauthorized', 'authorization')
        request_id = env.get('HTTP_X_REQUEST_ID', '')
        asked = _ASK_RE.fullmatch(env.get('HTTP_X_FIRMWARE', ''))
        if not re.fullmatch('[a-f0-9]{32}', request_id) or not asked:
            return error('400 Bad Request', 'request_id' if asked else 'firmware')
        echo = [('X-Request-Id', request_id)]
        got = store.read() if int(asked[1]) == BOARD else None
        if got is None or got[0] <= int(asked[2]):
            return respond('204 No Content', extra=echo)
        return respond('200 OK', got[1], 'application/octet-stream', echo)
    application._dispatch = dispatch
    return application
