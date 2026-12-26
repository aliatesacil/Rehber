#!/usr/bin/env python3
"""Barkodu olmayan eşyalar için yazdırılabilir karekod etiketleri (kavanoz, giysi, dosya, anahtar).

    python3 scripts/android/esya_etiketi.py --adet 24 --cikti etiketler.html

Sayfayı tarayıcıda açıp yazdır, etiketleri kes, eşyaya yapıştır. Telefonda "Tanı" sayfasındaki "Eşya ya da barkod"
etiketi okur; ilk seferde "Konuş"a basıp örneğin "bunun adı tuz" denir. Sonraki okumada telefon "tuz" der. Etiketin
içinde yalnız rastgele bir kod vardır: ad telefonda durur, etikette yazmaz (LabelBook.java).

Her çalıştırma yeni kodlar üretir. Aynı etiketi iki ayrı eşyaya yapıştırma: ikisi aynı adı alır.
"""
import argparse
import base64
import html
import os
import secrets
import sys

PREFIX = 'REHBER ETIKET '       # LabelBook.STICKER
MAX_LABELS = 500


def codes(count):
    """Farklı rastgele etiket metinleri (40 bit)."""
    seen = []
    while len(seen) < count:
        c = PREFIX + base64.b32encode(secrets.token_bytes(5)).decode('ascii')
        if c not in seen:
            seen.append(c)
    return seen


def matrix(code):
    """Karekodun kareleri, çevresindeki boşlukla; Q düzeyi: kirli ya da kıvrık etiket de okunsun."""
    try:
        import segno  # noqa: PLC0415 - yalnız çizim için
    except ImportError:
        sys.exit('segno kurulu değil: pip install segno==1.6.6')
    return [list(row) for row in segno.make(code, error='q', micro=False, boost_error=False).matrix_iter(border=4)]


def svg(code):
    rows = matrix(code)
    path = ''.join(f'M{x} {y}h1v1h-1z' for y, row in enumerate(rows) for x, dark in enumerate(row) if dark)
    return (f'<svg viewBox="0 0 {len(rows)} {len(rows)}" shape-rendering="crispEdges" role="img" '
            f'aria-label="{html.escape(code)}"><path d="{path}"/></svg>')


def sheet(labels):
    cells = ''.join(f'<div class="e">{svg(c)}<b>{c[len(PREFIX):]}</b></div>' for c in labels)
    return f'''<!DOCTYPE html>
<html lang="tr"><head><meta charset="utf-8"><title>REHBER eşya etiketleri</title><style>
@page {{ size: A4; margin: 10mm }}
body {{ font: 11pt sans-serif; margin: 0; color: #000; background: #fff }}
p {{ margin: 0 0 5mm }}
main {{ display: grid; grid-template-columns: repeat(4, 45mm) }}
.e {{ width: 45mm; height: 42mm; box-sizing: border-box; border: .2mm dashed #999; text-align: center; break-inside: avoid }}
.e svg {{ width: 34mm; height: 34mm; margin-top: 1mm; display: block; margin-inline: auto }}
.e b {{ font: 8pt monospace }}
</style></head><body>
<p>Yazdırırken ölçeği yüzde 100 bırak. Kesik çizgilerden kes, eşyanın düz bir yerine yapıştır. Yerini elle bulmak için
etiketin bir kenarına çentik aç ya da kabartma nokta koy.</p>
<main>{cells}</main></body></html>
'''


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--adet', type=int, default=24, help=f'etiket sayısı, 1–{MAX_LABELS} (bir sayfaya 24 sığar)')
    ap.add_argument('--cikti', required=True, help='yazılacak HTML dosyası')
    args = ap.parse_args(argv)
    if not 1 <= args.adet <= MAX_LABELS:
        ap.error(f'--adet 1 ile {MAX_LABELS} arasında olmalı')
    if os.path.exists(args.cikti):
        ap.error(f'{args.cikti} zaten var; başka bir ad ver')
    text = sheet(codes(args.adet))
    with open(args.cikti, 'x', encoding='utf-8') as f:
        f.write(text)
    print(f'{args.adet} etiket yazıldı: {args.cikti}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
