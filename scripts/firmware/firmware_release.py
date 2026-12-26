#!/usr/bin/env python3
"""Modüllü saatin kablosuz güncelleme paketi: anahtar, derleme, imza. Karta yazmaz, internete çıkmaz.

  firmware_release.py anahtar                 imza anahtarını üretir (bir kez): ~/.config/rehber/saat-guncelleme.pem
  firmware_release.py paket --yapi 2          2 numaralı yazılımı derler, imzalar, sunucunun klasörüne koyar
  firmware_release.py kablo --yapi 1          aynı derleme, imzasız: saate ilk kez USB ile yazılacak olan

Saat yalnız bu anahtarla imzalanmış ve kendisininkinden büyük numaralı yazılımı kurar. Bu yüzden ilk yazılım da bu
anahtar varken derlenip USB ile yazılmalıdır (`kablo`). Anahtar kaybolursa o saat bir daha kablosuz güncellenemez;
yedeğini depoya ya da sunucuya değil, ayrı bir yere alın. openssl gerekir."""
import argparse
import hashlib
import os
import pathlib
import struct
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[2]
KEY = pathlib.Path.home() / '.config/rehber/saat-guncelleme.pem'
OUT = pathlib.Path.home() / '.local/share/rehber/yazilim'      # run_server.py gives this folder to the server
IMAGE = ROOT / '.tools/build/poc-modullu/RehberPoc.ino.bin'
FILE = 'modullu.rfw'
SLOT = 0x330000          # app0 / app1 of default_8MB.csv
SIG_MAX = 72


def openssl(*args, data=None):
    got = subprocess.run(['openssl', *map(str, args)], input=data, capture_output=True)
    if got.returncode:
        raise SystemExit('openssl: ' + got.stderr.decode(errors='replace').strip()[:300])
    return got.stdout


def make_key(path):
    path = pathlib.Path(path)
    if path.exists():
        raise SystemExit(f'{path} zaten var; saatteki yazılım ona bağlı, değiştirilmedi.')
    pem = openssl('ecparam', '-name', 'prime256v1', '-genkey', '-noout')
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with open(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'wb') as f:
        f.write(pem)


def public_point(path):
    """The uncompressed public point as 130 hex digits: one word for -DREHBER_OTA_KEY=."""
    if not pathlib.Path(path).exists():
        raise SystemExit(f'{path} yok. Önce: python3 scripts/firmware/firmware_release.py anahtar')
    der = openssl('ec', '-in', path, '-pubout', '-outform', 'DER')
    if len(der) != 91 or der[26] != 4:
        raise SystemExit(f'{path}: P-256 anahtarı değil')
    return der[26:].hex()


def pack(image, build, key):
    if image[:1] != b'\xe9' or len(image) > SLOT:
        raise SystemExit(f'Bu dosya saatin yazılımı değil ya da sığmıyor ({len(image)} bayt, yer {SLOT}).')
    if not 1 <= build < 1 << 32:
        raise SystemExit('Yapı numarası 1 ya da daha büyük olmalı.')
    head = struct.pack('<4sBBHII32s', b'RHFW', 1, 1, 0, build, len(image), hashlib.sha256(image).digest())
    sig = openssl('dgst', '-sha256', '-sign', key, data=head)
    if not 8 <= len(sig) <= SIG_MAX:
        raise SystemExit(f'Beklenmeyen imza boyu: {len(sig)}')
    return head + bytes([len(sig)]) + bytes(7) + sig.ljust(SIG_MAX, b'\0') + image


def compile_image(build, key):
    flags = f"{os.environ.get('REHBER_EXTRA_FLAGS', '')} -DREHBER_FW_BUILD={build} -DREHBER_OTA_KEY={public_point(key)}"
    subprocess.run(['bash', str(ROOT / 'scripts/firmware/build_poc.sh'), 'modullu'], check=True,
                   env={**os.environ, 'REHBER_EXTRA_FLAGS': flags.strip()})
    return IMAGE.read_bytes()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('is_', metavar='anahtar|paket|kablo', choices=('anahtar', 'paket', 'kablo'))
    ap.add_argument('--yapi', type=int, help='yapı numarası; her yeni yazılımda büyür')
    ap.add_argument('--anahtar-dosyasi', type=pathlib.Path, default=KEY)
    ap.add_argument('--klasor', type=pathlib.Path, default=OUT, help='sunucunun paketi okuduğu yer (REHBER_FIRMWARE_DIR)')
    a = ap.parse_args(argv)
    if a.is_ == 'anahtar':
        make_key(a.anahtar_dosyasi)
        print(f'Anahtar hazır: {a.anahtar_dosyasi}. Yedeğini ayrı bir yere alın, kimseyle paylaşmayın.')
        return 0
    if not a.yapi:
        ap.error('--yapi gerekli')
    old = a.klasor / FILE
    if a.is_ == 'paket' and old.exists():
        there = struct.unpack('<I', old.read_bytes()[8:12])[0]
        if a.yapi <= there:
            raise SystemExit(f'Sunucuda {there} numaralı yazılım var; saat yalnız daha büyük numarayı kurar.')
    image = compile_image(a.yapi, a.anahtar_dosyasi)
    if a.is_ == 'kablo':
        print(f'Hazır: {IMAGE} (yapı {a.yapi}). Saate USB ile yazılır; bu araç yazmaz.')
        return 0
    a.klasor.mkdir(mode=0o700, parents=True, exist_ok=True)
    new = a.klasor / (FILE + '.yeni')
    new.write_bytes(pack(image, a.yapi, a.anahtar_dosyasi))
    os.replace(new, old)
    print(f'Paket hazır: {old} (yapı {a.yapi}). Saat istasyondayken "Saati güncelle" deyin.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
