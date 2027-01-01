#!/usr/bin/env python3
"""Modüllü tek saatin bedeli: KDV, kargo, işçilik ve beklenmedik gider dahil; beklenen ve yüksek değer.

  python3 scripts/hardware/v13_module_cost.py             bedeli yazar ve denetler
  python3 scripts/hardware/v13_module_cost.py --siparis   SIPARIS.md'deki listeyi maliyet.json'dan yeniler
"""
import json
import sys
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / 'hardware' / 'v13-modullu' / 'maliyet.json'
ORDER = DATA.parent / 'SIPARIS.md'
MARKS = '<!-- liste: v13_module_cost.py --siparis yazar -->', '<!-- liste sonu -->'
LIMIT = 15000
LOCAL = ('yerel',)


def load(path=DATA):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def line(row, price=None, vat=0.20):
    value = row['adet'] * (row['fiyat'] if price is None else price)
    return value if row['kdv_dahil'] else value * (1 + vat)


def high_price(row, factor):
    return row.get('fiyat_yuksek', row['fiyat'] * factor)


def problems(d):
    out, rows = [], d['kalemler']
    shipped = {r['satici'] for r in rows if r['grup'] == 'kargo'}
    for r in rows:
        if r['dayanak'] == 'magaza':
            out += [f"{r['ad']}: {k} yok" for k in ('adres', 'okundu', 'stok') if not r.get(k)]
            if r.get('stok') != 'var':
                out.append(f"{r['ad']}: stok doğrulanmadı")
        if r.get('sira') == 1 and r['dayanak'] != 'magaza' and r['grup'] != 'kargo':
            out.append(f"{r['ad']}: ilk siparişte, ama fiyatı ve stoğu okunmadı")
        if not r['satici'].startswith(LOCAL) and r['satici'] not in shipped:
            out.append(f"{r['satici']}: kargo satırı yok")
    return out


def total(d, way='ucretli', options=()):
    """way: 'ucretli' (montaj yaptırılır, alet gerekmez), 'kendimiz' (alet alınır, işçilik yok), 'ikisi' (en kötü),
    'aletler_var' (montajı ekip yapar, prototipin aletleriyle: ikisi de ödenmez)."""
    vat, extra, tools = d['kdv'], 1 + d['beklenmedik_gider'], d['alet_seti']
    rows = [r for r in d['kalemler'] if way not in ('kendimiz', 'aletler_var') or r['grup'] != 'iscilik']
    low = sum(line(r, vat=vat) for r in rows)
    high = sum(line(r, high_price(r, d['varsayilan_yuksek_carpan']), vat) for r in rows)
    if way in ('kendimiz', 'ikisi'):
        low, high = low + tools['fiyat'], high + tools['fiyat_yuksek']
    for name in options:
        low, high = low + d['secenekler'][name]['fiyat'], high + d['secenekler'][name]['fiyat_yuksek']
    return {'beklenen': low * extra, 'yuksek': high * extra}


def tl(x):
    return f'{x:,.0f} TL'.replace(',', '.')


def order_list(d):
    """Sipariş listesi (Markdown): ilk sipariş mağaza mağaza, sonra yerelden alınacaklar, en son parçalar ölçülünce yaptırılacaklar."""
    rows, out = [r for r in d['kalemler'] if r['grup'] != 'kargo'], []

    def price(r):
        each = line({**r, 'adet': 1}, vat=d['kdv'])
        return ' | '.join(f'{x:,.2f}'.translate(str.maketrans(',.', '.,')) for x in (each, line(r, vat=d['kdv'])))
    shops = list(dict.fromkeys(r['satici'] for r in rows if r['sira'] == 1))
    for shop in shops:
        mine = [r for r in rows if r['sira'] == 1 and r['satici'] == shop]
        out += [f'### {shop}', '', '| ☐ | Parça | Adet | Birim, TL | Tutar, TL |', '|---|---|---:|---:|---:|']
        out += [f"| ☐ | [{r['ad']}]({r['adres']}) | {r['adet']} | {price(r)} |" for r in mine]
        out += ['', f'Toplam, KDV dahil, kargo hariç: **{tl(sum(line(r, vat=d["kdv"]) for r in mine))}**', '']
    for order, title in ((2, 'Yerelden alınacaklar (fiyat tahmin)'), (3, 'Parçalar ölçülünce (şimdi alınmaz, fiyat tahmin)')):
        out += [f'### {title}', '', '| ☐ | Ne | Adet | Birim, TL | Tutar, TL |', '|---|---|---:|---:|---:|']
        out += [f"| ☐ | {r['ad']} | {r['adet']} | {price(r)} |" for r in rows if r['sira'] == order] + ['']
    return '\n'.join(out).rstrip()


def order_text(d, text):
    head, rest = text.split(MARKS[0])
    return head + MARKS[0] + '\n\n' + order_list(d) + '\n\n' + MARKS[1] + rest.split(MARKS[1])[1]


def report(d):
    out = []
    for g in ('elektronik', 'kucuk', 'su', 'govde', 'istasyon', 'iscilik', 'kargo'):
        rows = [r for r in d['kalemler'] if r['grup'] == g]
        high = sum(line(r, high_price(r, d['varsayilan_yuksek_carpan'])) for r in rows)
        out.append(f'{g:11}{tl(sum(line(r) for r in rows)):>10} … {tl(high):>10}')
    names = {'ucretli': 'Montaj yaptırılırsa', 'kendimiz': 'Biz yaparsak (bütün aletler yeni)',
             'aletler_var': 'Biz yaparsak, prototipin aletleriyle', 'ikisi': 'Hem ücretli montaj hem alet, ikisi birden'}
    out.append(f"Toplamlar (%{d['beklenmedik_gider'] * 100:.0f} beklenmedik gider dahil), beklenen … yüksek:")
    for way, name in names.items():
        t = total(d, way)
        out.append(f"  {name}: {tl(t['beklenen'])} … {tl(t['yuksek'])}" + ('' if t['yuksek'] < LIMIT else '  (sınırı aşar)'))
    for name, o in d['secenekler'].items():
        t = total(d, options=(name,))
        out.append(f"  Montaj yaptırılır, ayrıca {o['ad']}: {tl(t['beklenen'])} … {tl(t['yuksek'])}"
                   + ('' if t['yuksek'] < LIMIT else '  (sınırı aşabilir)'))
    return '\n'.join(out)


def main():
    d = load()
    if '--siparis' in sys.argv[1:]:
        ORDER.write_text(order_text(d, ORDER.read_text(encoding='utf-8')), encoding='utf-8')
    bad = problems(d)
    for p in bad:
        print('HATA:', p)
    print(report(d))
    over = [w for w in ('ucretli', 'kendimiz', 'aletler_var') if total(d, w)['yuksek'] >= LIMIT]
    print(f"Sınır {tl(LIMIT)}: " + (f"AŞILDI ({', '.join(over)})" if over else 'üç yolda da ALTINDA, en pahalı hesap dahil')
          + (' (kayıt eksik)' if bad else ''))
    return 1 if bad or over else 0


if __name__ == '__main__':
    raise SystemExit(main())
