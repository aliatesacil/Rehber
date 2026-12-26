"""Üst üste yanlış belirteç deneyen adresi yavaşlatır, zayıf belirteçle sunucuyu açtırmaz (EN 303 645, 5.1-5).

Asıl koruma belirtecin kendisidir: en az 32 rastgele karakter (`check_token`). Bir adresten 10 yanlış denemeden sonra yanlış
belirteç 401 yerine 429 ve Retry-After alır; bekleme 1 saniyeden başlar, her yanlışta iki katına çıkar, 60 saniyede durur.
Doğru belirteç hiçbir adresten beklemez: aynı evdeki bozuk bir cihaz, saatin "yardım çağır" sözünü susturamaz. Bu yüzden 429
denemeyi durdurmaz, yalnız kendi hâline bırakılmış bir cihazı seyrekleştirir ve günlüğe iz bırakır. /v1/sos yanlış belirteçte de
401 verir. Adresler yalnız bellektedir, günlüğe yazılmaz."""
import collections
import ipaddress
import json
import logging
import math
import threading
import time

LOG = logging.getLogger('rehber.token')
FREE = 10                 # wrong tokens before the first wait
MAX_WAIT_S = 60
FORGET_S = 15 * 60        # after this long without a wrong one the count starts again
MAX_SOURCES = 1024
MIN_TOKEN = 32            # app.App asks for the same length
MIN_KINDS = 8             # different characters; 32 random hex digits have fewer in about 1 of 28 million cases
SOS = '/v1/sos'
CALLBACK = '/v1/connectors/google/callback'      # manage.py: no token, its one-time state is the check


def check_token(token):
    """ValueError for a token that is short or plainly not random. The message never contains it."""
    if len(token) < MIN_TOKEN or len(set(token)) < MIN_KINDS or token in (token + token)[1:-1]:      # the last: one piece, repeated
        raise ValueError(f'REHBER_TOKEN zayıf: en az {MIN_TOKEN} rastgele karakter olmalı. '
                         'Üretmek için: python3 -c "import secrets; print(secrets.token_hex(32))"')


def source_of(env):
    """The client's address; behind our own proxy the last one of X-Forwarded-For (Caddy drops what the client wrote)."""
    peer = env.get('REMOTE_ADDR', '')
    try:
        address = ipaddress.ip_address(peer)
        if address.is_private or address.is_loopback:
            address = ipaddress.ip_address(env.get('HTTP_X_FORWARDED_FOR', '').rsplit(',', 1)[-1].strip() or peer)
    except ValueError:
        return peer
    if address.version == 6 and not address.ipv4_mapped:      # a home gets a whole /64
        return str(ipaddress.ip_network((address, 64), strict=False))
    return str(address)


class Guard:
    def __init__(self, clock=time.monotonic):
        self._clock, self._lock = clock, threading.Lock()
        self._rows = collections.OrderedDict()      # source -> [wrong ones, time of the last, wait until]

    def __len__(self):
        return len(self._rows)

    def wrong(self, source):
        """A wrong token from here: the seconds this address has to wait now, 0 = not yet."""
        with self._lock:
            now = self._clock()
            row = self._rows.setdefault(source, [0, now, 0.0])
            self._rows.move_to_end(source)
            if len(self._rows) > MAX_SOURCES:
                self._rows.popitem(last=False)
            if now < row[2]:
                return math.ceil(row[2] - now)
            row[0] = 1 if now - row[1] > FORGET_S else row[0] + 1
            row[1] = now
            if row[0] >= FREE:
                row[2] = now + min(MAX_WAIT_S, 2 ** min(row[0] - FREE, 10))
                LOG.warning('aynı adresten üst üste %d yanlış belirteç', row[0])
            return 0


def install(application, clock=time.monotonic):
    """app.App looks at the token as before; only its 401 is changed. Put it on last, so that it covers every path."""
    application.token_guard = guard = Guard(clock)
    plain = application._dispatch

    def dispatch(env, start_response):
        path = env.get('PATH_INFO') or ''
        if (not env.get('HTTP_AUTHORIZATION') or env.get('REQUEST_METHOD') != 'POST' or not path.startswith('/v1/')
                or path in (CALLBACK, SOS)):
            return plain(env, start_response)
        limited = []

        def answer(status, headers, exc_info=None):
            wait = guard.wrong(source_of(env)) if status[:3] == '401' else 0
            if wait:
                limited.append(json.dumps({'ok': False, 'error': 'rate_limited', 'retry_after': wait}).encode())
                status, headers = '429 Too Many Requests', [
                    ('Content-Type', 'application/json'), ('Content-Length', str(len(limited[0]))),
                    ('Cache-Control', 'no-store'), ('X-Content-Type-Options', 'nosniff'), ('Retry-After', str(wait))]
            return start_response(status, headers) if exc_info is None else start_response(status, headers, exc_info)
        body = plain(env, answer)
        return limited or body
    application._dispatch = dispatch
    return application
