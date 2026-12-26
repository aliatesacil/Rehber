#!/usr/bin/env python3
"""Saat telefonsuz, evin dışından sunucuya ulaşabilir mi? Saatin bağlantı denetiminin aynısı, bu bilgisayardan.

Sırası saatinki gibidir (docs/architecture/TELEFONSUZ_AJAN.md §3.4): ad, bağlantı, sertifika (yalnız saatin tanıdığı kök,
ISRG Root X1; TLS 1.2; IPv4), sonra /v1/ping. Fazladan iki şeye bakar: adres gerçekten internette mi, yanlış belirteç
geri çevriliyor mu. Ad evdeki bir adrese çözülürse herkese açık bir ad sunucusuna sorulur; böylece sınama internetten geçer.

  REHBER_TOKEN=$(cat ~/.config/rehber/token) python3 scripts/hardware/internet_check.py --url https://ad.ts.net

Belirteç yalnız ortamdan okunur ve yazdırılmaz.
"""
import argparse
import http.client
import ipaddress
import os
import re
import secrets
import socket
import ssl
import statistics
import struct
import time
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
RESOLVERS = ('1.1.1.1', '8.8.8.8')
TIMEOUT = 10
SAY = {
    'tamam': 'Tamam. Saat bu adrese ulaşabilir; yanlış belirteç geri çevriliyor.',
    'adres': 'Sunucu adresi bulunamadı. Yeni açıldıysa adın yayılması 10 dakikayı bulabilir.',
    'yalniz_evde': 'Ad evde çözülüyor ama internette görünmüyor. Yeni açıldıysa 10 dakika bekleyip yeniden dene; '
                   'yine görünmezse saat evin dışında sunucuya ulaşamaz.',
    'ulasilamiyor': 'Sunucuya ulaşılamadı. Bilgisayar açık mı, internete açma ayarı duruyor mu?',
    'sertifika': 'Sunucunun sertifikası saatin tanıdığı köke ulaşmıyor.',
    'belirtec': 'Sunucu belirteci kabul etmedi.',
    'herkese_acik': 'TEHLİKE: sunucu yanlış belirteci de kabul ediyor. İnternete açma, hemen kapat.',
    'sunucu': 'Karşıda bir şey var ama REHBER sunucusu gibi cevap vermiyor. Sunucu programı çalışıyor mu?',
}


@dataclass
class Result:
    code: str
    ms: float = 0.0


def isrg_root_x1():
    """Telefonun saate yazdığı kök (RootCerts.java)."""
    java = (ROOT / 'apps/android/app/src/main/java/org/rehber/bileklik/RootCerts.java').read_text(encoding='utf-8')
    text = ''.join(x + '\n' for x in re.findall(r'"([^"\n]*)\\n"', java))
    return re.search(r'-----BEGIN CERTIFICATE-----.*?-----END CERTIFICATE-----\n', text, re.S).group(0)


def on_internet(ip):
    return ipaddress.ip_address(ip).is_global


def dns_query(host, ident):
    name = b''.join(bytes([len(x)]) + x for x in host.encode('idna').split(b'.')) + b'\x00'
    return struct.pack('>6H', ident, 0x0100, 1, 0, 0, 0) + name + struct.pack('>2H', 1, 1)


def dns_addresses(data, ident):
    """Cevaptaki IPv4 adresleri; bozuk ya da başka sorunun cevabıysa boş."""
    def skip_name(i):
        while data[i]:
            if data[i] >= 0xC0:
                return i + 2
            i += data[i] + 1
        return i + 1
    try:
        got, flags, questions, answers = struct.unpack('>4H', data[:8])
        if got != ident or not flags & 0x8000 or flags & 0xF:
            return []
        i, out = 12, []
        for _ in range(questions):
            i = skip_name(i) + 4
        for _ in range(answers):
            i = skip_name(i)
            kind, _cls, _ttl, size = struct.unpack('>2HIH', data[i:i + 10])
            value = data[i + 10:i + 10 + size]
            if len(value) != size:
                return []
            if kind == 1 and size == 4:
                out.append(socket.inet_ntoa(value))
            i += 10 + size
        return out
    except (IndexError, struct.error):
        return []


def ask_public_dns(host):
    for server in RESOLVERS:
        ident = secrets.randbelow(65536)
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.settimeout(3)
            try:
                s.connect((server, 53))
                s.send(dns_query(host, ident))
                found = dns_addresses(s.recv(2048), ident)
            except OSError:
                continue
        if found:
            return found
    return []


def resolve(host):
    try:
        return sorted({x[4][0] for x in socket.getaddrinfo(host, None, socket.AF_INET, socket.SOCK_STREAM)})
    except OSError:
        return []


def ping(ip, host, port, token, trust):
    """(kod, HTTP durumu, süre)."""
    start, rid = time.monotonic(), secrets.token_hex(16)
    try:
        raw = socket.create_connection((ip, port), TIMEOUT)
    except OSError:
        return 'ulasilamiyor', 0, 0.0
    try:
        with trust.wrap_socket(raw, server_hostname=host) as tls:
            conn = http.client.HTTPConnection(host, port, timeout=TIMEOUT)
            conn.sock = tls
            conn.request('POST', '/v1/ping', b'', {'Authorization': f'Bearer {token}', 'X-Request-Id': rid,
                                                   'Content-Type': 'application/octet-stream'})
            r = conn.getresponse()
            r.read(4096)
            same = r.status != 200 or r.getheader('X-Request-Id') == rid
            return '', r.status if same else 0, (time.monotonic() - start) * 1000
    except ssl.SSLCertVerificationError:
        return 'sertifika', 0, 0.0
    except (OSError, http.client.HTTPException):
        return 'ulasilamiyor', 0, 0.0
    finally:
        raw.close()


def check(url, token, ca=None, home=False, public_dns=ask_public_dns):
    u = urlsplit(url)
    if u.scheme != 'https' or not u.hostname or u.username or u.password:
        raise ValueError('Adres https:// ile başlamalı ve içinde kullanıcı adı olmamalı.')
    trust = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    trust.maximum_version = ssl.TLSVersion.TLSv1_2      # saatin kitaplığı da 1.2 konuşur
    trust.load_verify_locations(cadata=Path(ca).read_text(encoding='ascii') if ca else isrg_root_x1())
    found = resolve(u.hostname)
    if not home:
        near, found = found, [x for x in found if on_internet(x)]
        found = found or [x for x in public_dns(u.hostname) if on_internet(x)]
        if near and not found:
            return Result('yalniz_evde')
    if not found:
        return Result('adres')
    where = (found[0], u.hostname, u.port or 443)
    times = []
    for _ in range(3):
        fault, status, ms = ping(*where, token, trust)
        if fault:
            return Result(fault)
        if status != 200:
            return Result('belirtec' if status in (401, 403) else 'sunucu')
        times.append(ms)
    fault, status, _ms = ping(*where, 'yanlis-' + secrets.token_hex(20), trust)
    if status == 200:
        return Result('herkese_acik')
    if fault or status not in (401, 403):
        return Result(fault or 'sunucu')
    return Result('tamam', statistics.median(times))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False)
    ap.add_argument('--url', default=os.environ.get('REHBER_PUBLIC_URL', ''), help='https:// ile başlayan adres')
    ap.add_argument('--ca', help='başka bir kök sertifika (PEM)')
    ap.add_argument('--ev', action='store_true', help='yalnız ev ağında sına')
    a = ap.parse_args(argv)
    token = os.environ.get('REHBER_TOKEN', '')
    if not a.url or not token:
        ap.error('--url ve REHBER_TOKEN gerekli')
    r = check(a.url, token, a.ca, home=a.ev)
    print(SAY[r.code] + (f' Cevap süresi {r.ms:.0f} ms.' if r.ms else ''))
    if r.code == 'tamam' and a.ev:
        print('Bu sınama ev ağında yapıldı; internetten ulaşıldığını göstermez.')
    return 0 if r.code == 'tamam' else 1


if __name__ == '__main__':
    raise SystemExit(main())
