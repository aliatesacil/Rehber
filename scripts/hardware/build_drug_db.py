#!/usr/bin/env python3
"""TİTCK SKRS e-reçete ilaç listesinden (xlsx) çevrimdışı barkod → ilaç adı tablosu (TSV).

Kaynak: https://www.titck.gov.tr/dinamikmodul/43 — haftalık "SKRS E-Reçete İlaç ve Diğer Farmasötik Ürünler
Listesi". Yalnız ilk sayfa (aktif ürünler) okunur. xlsx standart kütüphaneyle açılır (openpyxl gerekmez).
Liste kamuya açık bir resmî listedir; çıktı `.tools/` altına gider (git dışı) ve listeyle birlikte güncellenmelidir.

Çıktı sütunları: code (13 haneli barkod), name, ingredient (ATC adı), atc, prescription (reçete türü).
Kullanım:
  python3 scripts/hardware/build_drug_db.py .tools/datasets/titck/skrs-2026-12-08.xlsx --out .tools/datasets/titck/drugs-tr.tsv
"""
import argparse
import csv
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

NS = {'m': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
COLUMNS = {'İlaç Adı': 'name', 'Barkod': 'code', 'ATC Kodu': 'atc', 'ATC Adı': 'ingredient', 'Reçete Türü': 'prescription'}
OUT = ('code', 'name', 'ingredient', 'atc', 'prescription')


def _parse(data):
    """ElementTree on a downloaded file: refuse DTDs and entities (billion laughs); spreadsheets never need them."""
    head = data[:4096].lower()
    if b'<!doctype' in head or b'<!entity' in data.lower():
        raise ValueError('xlsx içinde DTD/ENTITY var; dosya reddedildi')
    return ET.fromstring(data)


def _text(node):
    return ''.join(t.text or '' for t in node.iter('{%s}t' % NS['m']))


def read_rows(path, sheet='xl/worksheets/sheet1.xml'):
    """Rows of one sheet as lists of strings (column letters respected)."""
    with zipfile.ZipFile(path) as z:
        shared = []
        if 'xl/sharedStrings.xml' in z.namelist():
            shared = [_text(si) for si in _parse(z.read('xl/sharedStrings.xml')).findall('m:si', NS)]
        root = _parse(z.read(sheet))
    for row in root.find('m:sheetData', NS).findall('m:row', NS):
        cells = {}
        for c in row.findall('m:c', NS):
            ref = ''.join(ch for ch in c.get('r', '') if ch.isalpha())
            v = c.find('m:v', NS)
            if v is None:
                inline = c.find('m:is', NS)
                value = _text(inline) if inline is not None else ''
            else:
                value = shared[int(v.text)] if c.get('t') == 's' else (v.text or '')
            col = 0
            for ch in ref:
                col = col * 26 + (ord(ch) - 64)
            cells[col - 1] = value
        if cells:
            yield [cells.get(i, '') for i in range(max(cells) + 1)]


def convert(path):
    """[(code, name, ingredient, atc, prescription)] from the active-products sheet."""
    header, out = None, []
    for row in read_rows(path):
        cleaned = [' '.join(str(x).split()) for x in row]
        if header is None:
            if 'Barkod' in cleaned and 'İlaç Adı' in cleaned:
                header = {COLUMNS[name]: i for i, name in enumerate(cleaned) if name in COLUMNS}
            continue
        get = lambda key: cleaned[header[key]] if header.get(key, 99) < len(cleaned) else ''  # noqa: E731
        code = get('code')
        if len(code) == 13 and code.isdigit() and get('name'):
            out.append((code, get('name')[:120], get('ingredient')[:80], get('atc')[:10], get('prescription')[:20]))
    if header is None:
        raise ValueError('başlık satırı (İlaç Adı / Barkod) bulunamadı')
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('xlsx')
    p.add_argument('--out', required=True)
    a = p.parse_args(argv)
    rows = convert(a.xlsx)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open('w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter='\t', lineterminator='\n')
        w.writerow(OUT)
        w.writerows(rows)
    print(f'{len(rows)} ilaç -> {out}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
