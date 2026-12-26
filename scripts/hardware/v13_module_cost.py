#!/usr/bin/env python3
"""Modüllü tek saatin bedeli: KDV, kargo, işçilik ve beklenmedik gider dahil; beklenen ve yüksek değer."""
import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / 'hardware' / 'v13-modullu' / 'maliyet.json'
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
