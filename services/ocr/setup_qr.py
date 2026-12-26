#!/usr/bin/env python3
"""Bileklik kurulumu için karekod: sunucu adresi ve cihaz belirteci.

Telefondaki kurulum ekranında "Sunucu karekodunu tara" düğmesi bu karekodu okur. Böylece 32 karakterden uzun
belirteç elle yazılmaz. Karekodun metni şöyledir: `REHBER1?u=<adres>&t=<belirteç>&c=le`; değerler yüzde
kodludur. `c=le`, sunucunun sertifikasının Let's Encrypt'ten geldiğini söyler (Caddyfile). Telefon bu durumda
kök sertifika olarak ISRG Root X1'i kendisi ekler. Biçim: apps/android/.../SetupQr.java.

    docker compose run --rm ocr python setup_qr.py
    docker compose run --rm ocr python setup_qr.py --url https://rehber.ornek.org:8443 --no-le

Belirteç komut satırından alınmaz, yalnız ortamdan gelir (REHBER_TOKEN), çünkü komut satırı süreç listesinde ve
kabuk geçmişinde görünür. Adres sırasıyla şuralardan alınır: --url, REHBER_PUBLIC_URL, https:// + REHBER_DOMAIN.

Karekod belirteci taşır. Yalnız kurulumu yapan kişiye gösterin ve fotoğrafını saklamayın. Telefon fotoğrafı
kendi içinde çözer ve siler.
"""
import argparse
import os
import sys
import urllib.parse

PREFIX = 'REHBER1?'
MAX_URL = 120               # SetupBlob.MAX_URL / AgentLink kUrlMax
MIN_TOKEN, MAX_TOKEN = 32, 128


def _printable(text):
    return all(0x21 <= ord(c) <= 0x7E for c in text)


def check(url, token):
    """The wristband's own rules (SetupBlob, TELEFONSUZ_AJAN.md §3.2); a Turkish reason, never the token."""
    if not url.startswith('https://') or len(url.encode('utf-8')) > MAX_URL or url == 'https://' or \
            not _printable(url):
        raise ValueError('Sunucu adresi https:// ile başlamalı, en çok 120 karakter olmalı, boşluk ve Türkçe '
                         'harf içermemeli.')
    if not MIN_TOKEN <= len(token) <= MAX_TOKEN or not _printable(token):
        raise ValueError('REHBER_TOKEN 32 ile 128 karakter arasında olmalı; boşluk ve Türkçe harf içermemeli.')


def payload(url, token, letsencrypt=True):
    url = url.rstrip('/')
    check(url, token)
    text = f"{PREFIX}u={urllib.parse.quote(url, safe='')}&t={urllib.parse.quote(token, safe='')}"
    return text + ('&c=le' if letsencrypt else '')


def terminal_lines(matrix):
    """Rows of (dark, dark) module pairs -> ANSI lines, two module rows per text line ("▀": top half).

    The colours are set explicitly (black / white), so the code is the right way round on a light and on a dark
    terminal theme; segno's own compact output draws only the light modules and comes out inverted on a light
    theme, which phone scanners may not read. 65 columns for the largest code (version 10 with a 4-module border).
    """
    rows = [list(r) for r in matrix]
    if len(rows) % 2:
        rows.append([0] * len(rows[0]))
    lines = []
    for top, bottom in zip(rows[0::2], rows[1::2]):
        cells = []
        for t, u in zip(top, bottom):
            fg = 30 if t else 97    # top module: black or bright white
            bg = 40 if u else 107   # bottom module
            cells.append(f'\x1b[{fg};{bg}m\u2580')
        lines.append(''.join(cells) + '\x1b[0m')
    return lines


def server_url(arg_url=None, env=os.environ):
    if arg_url:
        return arg_url
    if env.get('REHBER_PUBLIC_URL'):
        return env['REHBER_PUBLIC_URL']
    domain = env.get('REHBER_DOMAIN', '').strip()
    return f'https://{domain}' if domain else ''


def main(argv=None, env=os.environ, out=sys.stdout):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--url', help='sunucunun bilekliğe görünen adresi (varsayılan: https:// + REHBER_DOMAIN)')
    ap.add_argument('--no-le', action='store_true',
                    help="sertifika Let's Encrypt'ten gelmiyor: telefon kök sertifikayı eklemesin")
    ap.add_argument('--png', help='karekodu ayrıca bu PNG dosyasına yaz (belirteci taşır: işin bitince sil)')
    args = ap.parse_args(argv)
    url = server_url(args.url, env)
    token = env.get('REHBER_TOKEN', '')
    if not url:
        ap.error('adres yok: --url ver ya da REHBER_DOMAIN / REHBER_PUBLIC_URL ayarla')
    if not token:
        ap.error('REHBER_TOKEN ortamda yok (docker compose run --rm ocr python setup_qr.py)')
    try:
        text = payload(url, token, letsencrypt=not args.no_le)
    except ValueError as error:
        ap.error(str(error))
    try:
        import segno  # noqa: PLC0415 - only for drawing; requirements.txt installs it in the image
    except ImportError:
        ap.error('segno kurulu değil: pip install segno==1.6.6')
    qr = segno.make(text, error='m', micro=False)
    out.write('REHBER bileklik kurulumu: telefonda "Sunucu karekodunu tara"ya bas ve bu karekodun fotoğrafını çek.\n')
    out.write(f'Sunucu adresi: {url.rstrip("/")}\n')
    out.write("Kök sertifika: Let's Encrypt (ISRG Root X1), telefon ekler.\n" if not args.no_le else
              'Kök sertifika: telefonda ayrıca seçilmeli.\n')
    for line in terminal_lines(qr.matrix_iter(border=4)):
        out.write(line + '\n')
    if args.png:
        qr.save(args.png, scale=10, border=4)
        out.write(f'PNG: {args.png} (belirteci taşır; işin bitince sil)\n')
    out.write('Karekod belirteci taşır: yalnız kurulumu yapan kişiye göster, fotoğrafını saklama.\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
