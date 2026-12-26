#!/usr/bin/env python3
"""v14 kartlarının parça listesi.

  v14_bom.py                 hardware/v14-anakart/bom.json'u yazar
  v14_bom.py --check         dosya şemayla ve doğrulanmış parça dosyalarıyla aynı mı
  v14_bom.py --jlc klasör    fabrikanın istediği tabloyu (CSV) klasöre yazar
Şemadaki her kod arastirma/bom içindeki doğrulanmış dosyalarda aranır. Kod yoksa, parça adı tutmuyorsa ya da stok azsa durur.
"""
import argparse
import csv
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v14_schematic as schematic

BASE = schematic.BASE
NOTES, BOM = BASE / 'arastirma' / 'bom', BASE / 'bom.json'
ENOUGH = 20                 # en az bu kadar kartlık stok


def catalog():
    """{LCSC kodu: {mpn, uretici, stok, usd, sinif, dizgi, xray, kaynak, yedek}}"""
    read = lambda name: json.loads((NOTES / name).read_text(encoding='utf-8'))
    whole, passive, small, extra = (read(n) for n in ('entegre.json', 'pasif.json', 'kucuk.json', 'ek.json'))
    unfit, found = extra['yedek_olmaz'], {}

    def put(code, mpn, maker, stock, usd, kind, assembly, xray, source, spare):
        rows = [{'lcsc': y['lcsc'], 'mpn': y.get('mpn') or y['parca'], **({'dikkat': unfit[y['lcsc']]} if y['lcsc'] in unfit else {})} for y in spare]
        found.setdefault(code, {'mpn': mpn, 'uretici': maker, 'stok': stock, 'usd': usd, 'sinif': kind.lower(), 'dizgi': assembly, 'xray': xray, 'kaynak': source, 'yedek': rows})

    for x in whole['parcalar']:
        put(x['lcsc'], x['parca'], x['uretici'], x['siparis_edilebilir'], x['fiyat_1'], x['jlc_sinif'], x['dizgi'], x['xray'].startswith('gerekli') or 'ayaksız' in x['xray'], x['kaynak'], x['yedek'])
    for x in passive['parcalar'] + passive['denetim_sonucu']['kart_karsilastirma']['kartta_var_tabloda_yok'] + extra['parcalar']:
        put(x['lcsc'], x['mpn'], x['uretici'], x['stok'], x['fiyat_usd'], x['tur'], x['dizgi'], x.get('xray', False), x['kaynak'], x.get('yedek', []))
    for group in ('mosfet', 'tvs', 'tus'):
        first, *rest = small[group]
        for x in small[group]:
            put(x['lcsc'], x['parca'], x['uretici'], x['stok']['jlc_siparis_edilebilir'], next(iter(x['fiyat_usd'].values())), x['jlc_sinifi'], 'Economic and Standard', False, f"https://jlcpcb.com/partdetail/{x['lcsc']}",
                [y for y in rest if x is first and y['durum'].startswith('yedek')])
    return found


def by_hand(part):
    """Fabrikada dizilmeyen: tel yerleri ve alt yüzdekiler."""
    return not part['lcsc'] or part['note'].startswith('Alt yüzde')


def lines(design, known):
    """(dizilen satırlar, elle lehimlenenler, boş bırakılanlar, sorunlar)"""
    rows, wrong = {}, []
    for p in design:
        if by_hand(p) or p['dnp']:
            continue
        k = known.get(p['lcsc'])
        if k is None:
            wrong.append(f"{p['ref']}: {p['lcsc']} doğrulanmış listede yok")
            continue
        if k['mpn'].split('/')[0] != p['mpn'].split('/')[0]:
            wrong.append(f"{p['ref']}: şemada {p['mpn']}, {p['lcsc']} ise {k['mpn']}")
        row = rows.setdefault(p['lcsc'], {'lcsc': p['lcsc'], 'deger': p['value'], 'yerler': [], 'kilif': p['footprint'].split(':')[1], **k})
        row['yerler'].append(p['ref'])
    for row in rows.values():
        row['adet'] = len(row['yerler'])
        if row['stok'] < ENOUGH * row['adet']:
            wrong.append(f"{row['lcsc']} ({row['mpn']}): stok {row['stok']}, {ENOUGH} karta yetmez")
    order = sorted(rows.values(), key=lambda r: (-r['usd'] * r['adet'], r['lcsc']))
    return order, [p for p in design if by_hand(p)], [p['ref'] for p in design if p['dnp'] and not by_hand(p)], wrong


def bill():
    known, boards, wrong = catalog(), {}, []
    for name, board in schematic.BOARDS.items():
        design = json.loads((board.out / 'design.json').read_text(encoding='utf-8'))
        rows, hand, empty, bad = lines(design, known)
        wrong += [f'{board.project}: {b}' for b in bad]
        boards[name] = {'kart': board.project, 'parca_bedeli_usd': round(sum(r['usd'] * r['adet'] for r in rows), 3), 'dizilen_parca': sum(r['adet'] for r in rows), 'cesit': len(rows),
                        'ucretli_cesit': sum(r['sinif'] == 'extended' for r in rows), 'yalniz_standard_dizgi': sorted(r['mpn'] for r in rows if r['dizgi'].startswith('Standard')),
                        'xray': sorted(y for r in rows if r['xray'] for y in r['yerler']), 'satirlar': rows,
                        'elle': [{'yer': p['ref'], 'ne': p['value'], 'not': p['note'].split('. ')[0] + ('' if p['note'].split('. ')[0].endswith('.') else '.')} for p in hand], 'bos_kalan': empty}
    return {'aciklama': 'v14_bom.py yazar. Fiyat ve stok 25 Aralık 2026 okumasıdır; KDV, kargo, gümrük, kart ve dizgi bedeli yok. Hiçbir şey sipariş edilmedi.', 'kartlar': boards}, wrong


def text(data):
    return json.dumps(data, ensure_ascii=False, indent=1) + '\n'


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--jlc', type=Path, metavar='KLASÖR')
    args = ap.parse_args(argv)
    data, wrong = bill()
    for w in wrong:
        print('HATA:', w)
    if wrong:
        return 1
    if args.check:
        same = BOM.is_file() and BOM.read_text(encoding='utf-8') == text(data)
        print('Parça listesi güncel.' if same else 'HATA: bom.json eski; v14_bom.py çalıştırılmalı.')
        return int(not same)
    if args.jlc:
        args.jlc.mkdir(parents=True, exist_ok=True)
        for b in data['kartlar'].values():
            with open(args.jlc / f"{b['kart']}-bom.csv", 'w', newline='', encoding='utf-8') as f:
                out = csv.writer(f)
                out.writerow(['Comment', 'Designator', 'Footprint', 'LCSC Part #'])
                out.writerows([r['mpn'], ','.join(r['yerler']), r['kilif'], r['lcsc']] for r in b['satirlar'])
        print(f'Tablolar {args.jlc} klasöründe.')
        return 0
    BOM.write_text(text(data), encoding='utf-8')
    for b in data['kartlar'].values():
        print(f"{b['kart']}: {b['dizilen_parca']} parça, {b['cesit']} çeşit ({b['ucretli_cesit']} ücretli çeşit), {b['parca_bedeli_usd']:.2f} $; X-ray {len(b['xray'])}; elle {len(b['elle'])}; boş {len(b['bos_kalan'])}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
