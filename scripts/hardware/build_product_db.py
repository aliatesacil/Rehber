#!/usr/bin/env python3
"""Türkiye ürün barkodu veritabanı: OpenFoodFacts CSV dökümünden çevrimdışı EAN → ad/alerjen tablosu.

Kaynak: https://static.openfoodfacts.org/data/en.openfoodfacts.org.products.csv.gz (≈1,6 GB gz, sekmeyle
ayrılmış). Döküm diske yazılmaz; akış halinde okunur ve yalnız Türkiye'yle ilgili satırlar tutulur:
barkodu 868/869 (GS1 Türkiye) ile başlayanlar ya da `countries_tags` içinde `en:turkey` olanlar.

Lisans: OpenFoodFacts veritabanı ODbL 1.0 (içerik DbCL). Çıktı bu veritabanından türetilmiştir; dağıtılırsa
ODbL'e uyulmalı ve "© Open Food Facts katkıcıları" atfı yapılmalıdır. Çıktı `.tools/` altına gider (git dışı).

Çıktı (TSV, UTF-8): code, name, brand, quantity, allergens, traces — alerjenler `en:milk` gibi etiketler.
Kullanım:
  curl -sL <kaynak> | gunzip -c | python3 scripts/hardware/build_product_db.py --out .tools/datasets/off-tr/products-tr.tsv
"""
import argparse
import csv
import sys
from pathlib import Path

KEEP = ('code', 'name', 'brand', 'quantity', 'allergens', 'traces')
TR_PREFIXES = ('868', '869')


def _first(row, *names):
    for name in names:
        value = (row.get(name) or '').strip()
        if value:
            return value
    return ''


def turkish(row):
    code = (row.get('code') or '').strip()
    return code.isdigit() and (code.startswith(TR_PREFIXES) or 'en:turkey' in (row.get('countries_tags') or ''))


def convert(lines, out):
    """Filter OFF CSV lines (an iterable of str) into a TSV writer; returns (seen, kept)."""
    csv.field_size_limit(1 << 26)
    reader = csv.DictReader(lines, delimiter='\t', quoting=csv.QUOTE_NONE)
    writer = csv.writer(out, delimiter='\t', lineterminator='\n', quoting=csv.QUOTE_MINIMAL)
    writer.writerow(KEEP)
    seen = kept = 0
    for row in reader:
        seen += 1
        if not turkish(row):
            continue
        name = _first(row, 'product_name_tr', 'product_name', 'generic_name_tr', 'generic_name')
        if not name:
            continue
        writer.writerow([row['code'].strip(), ' '.join(name.split())[:120], _first(row, 'brands')[:60],
                         _first(row, 'quantity')[:30], _first(row, 'allergens_tags', 'allergens')[:200],
                         _first(row, 'traces_tags', 'traces')[:200]])
        kept += 1
    return seen, kept


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('--out', required=True)
    a = p.parse_args(argv)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix('.part')
    stdin = open(sys.stdin.fileno(), encoding='utf-8', errors='replace', newline='', closefd=False)
    with tmp.open('w', encoding='utf-8', newline='') as f:
        seen, kept = convert(stdin, f)
    tmp.replace(out)
    print(f'{seen} satır okundu, {kept} Türkiye ürünü -> {out}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
