#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Validate an operator-selected root CA offline; print a ConfigPrivate.h macro.
This validates structure, current validity and self-signature, not provenance or
compatibility with a particular deployed server or EG800Q firmware.
"""
import argparse
import json
from pathlib import Path
import re
import subprocess
import tempfile


def prepare(path):
    with Path(path).open("rb") as stream:
        raw = stream.read(16385)
    if len(raw) > 16384:
        raise ValueError('CA input exceeds 16 KiB')
    pem = raw.replace(b'\r\n', b'\n')
    if not re.fullmatch(rb'-----BEGIN CERTIFICATE-----\n[A-Za-z0-9+/=\n]+-----END CERTIFICATE-----\n?', pem):
        raise ValueError('Expected exactly one PEM certificate, without keys or extra data')
    with tempfile.TemporaryDirectory(prefix='rehber-ca-') as directory:
        source = Path(directory) / 'root.pem'
        source.write_bytes(pem)
        def openssl(*args):
            result = subprocess.run(['openssl', *args], capture_output=True, check=False)
            if result.returncode:
                raise ValueError('OpenSSL validation failed: ' + result.stderr.decode(errors='replace').strip())
            return result.stdout
        canonical = openssl('x509', '-in', str(source), '-outform', 'PEM')
        details = openssl('x509', '-in', str(source), '-noout', '-text').decode()
        if not re.search(r'X509v3 Basic Constraints: critical\s+CA:TRUE(?:\s|,)', details):
            raise ValueError('Expected a root CA with critical CA:TRUE basic constraints')
        if not re.search(r'X509v3 Key Usage: critical\s+[^\n]*Certificate Sign', details):
            raise ValueError('Expected critical Certificate Sign key usage')
        names = openssl('x509', '-in', str(source), '-noout', '-subject', '-issuer', '-nameopt', 'RFC2253').decode().splitlines()
        if len(names) != 2 or names[0].split('=', 1)[1] != names[1].split('=', 1)[1]:
            raise ValueError('Expected a self-issued root CA')
        openssl('verify', '-check_ss_sig', '-x509_strict', '-CAfile', str(source), str(source))
    if not 128 <= len(canonical) <= 4096:
        raise ValueError('Canonical PEM must be 128–4096 bytes for this firmware')
    lines = canonical.decode('ascii').splitlines(keepends=True)
    return '#define REHBER_OCR_CA_PEM \\\n' + ' \\\n'.join(json.dumps(line) for line in lines) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pem', help='Trusted root CA PEM, obtained and selected separately')
    args = parser.parse_args()
    try:
        print(prepare(args.pem), end='')
    except (ValueError, OSError) as exc:
        parser.exit(1, str(exc) + '\n')


if __name__ == '__main__':
    main()
