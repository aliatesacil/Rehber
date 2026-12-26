#!/usr/bin/env python3
"""v14 saatin içinde her şeyin yeri var mı? Kart, pil, hoparlör, motor, konum alıcısı, nabız kartı, kamera, anten şeridi, vida
yuvaları, tuş direkleri, şarj konnektörü, mikrofon ve tel lehimleri; taban çokgeni × yükseklik aralığı olarak. Kasa çizimi (v14_case.py)
ölçüleri buradan alır. Hiçbir parça eldeyken ölçülmedi.

  .tools/placement-python/bin/python scripts/hardware/v14_fit.py [--record]    hardware/v14-anakart/dizme.json'u yazar; sığmayan varsa 1 ile çıkar
Eksen: iç boşluğun köşesi sıfır; x parmağa, y başparmaktan uzağa, z deriden dışarı (mm).
"""
import itertools
import json
import math
from pathlib import Path
import sys

import numpy as np
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

BASE = Path(__file__).resolve().parents[2] / 'hardware' / 'v14-anakart'
OUT = BASE / 'dizme.json'
ROOM = (55.4, 36.0, 10.6)                               # iç boşluk
WALL, LID, BACK = 2.0, 1.6, 1.6                         # duvar; üst kabuk; arka kapak
CARD_Z = (6.2, 7.0)
OUTLINE = [(6.5, 0.3), (34.98, 0.3), (55.1, 20.42), (55.1, 35.7), (31.3, 35.7), (31.3, 20.3), (6.5, 20.3)]    # v14_board.py ile aynı (testi karşılaştırır)
HOLES = [(53.3, 33.9), (40.2, 33.9), (28.4, 2.1)]
KEYS = {'OKU': (39.5, 29.3), 'DUR': (50.0, 29.3)}
POSTS, POST_R = {'OKU': (39.1, 28.0), 'DUR': (50.8, 29.4)}, 0.8    # tuşa basınca kartı alttan tutan direk (arka kapakta); lehimlere basmaz
TILT, HEAD, DEEP = 50.0, 8.5, 5.5                       # kameranın eğimi, başı ve boyu (Seeed MJY5OAF, süngeriyle)
STRIP = [(53.85, 20.9), (53.85, 34.45), (31.6, 34.45)]    # anten şeridinin ortası: benzetilen biçim; yayın bastığı uç 0,8 mm geriye uzar (elle yapıştırma payı, ≈0,03 pF)
STRIP_W, STRIP_Z = 1.5, (10.1, 10.3)
WALL_BOSS = 9.8                                         # 1. ve 2. vidanın yuvası kapağa değil yan duvara bağlıdır: üstünden anten şeridi geçer
PLUG = (51.9, 14.0, 55.4, 31.0, 0.8, 4.8)              # şarj konnektörünün içeride kalan yeri: x0, y0, x1, y1, alt, üst; burnu uç duvarda
MIC, MIC_H, SLEEVE_R = (32.0, 2.22), 1.1, 1.7           # mikrofonun ses deliği; boyu; silikon kılıfın yarıçapı
WIRES = {'J1': 3, 'J2': 3, 'J3': 2, 'J5': 2, 'J6': 2, 'J9': 4}    # tel lehimlenen yerler: uç sayısı (ped 1,5 × 2,2, aralık 2,54)
SOLDER = 1.0                                            # lehimin ve telin karttan yüksekliği
LEAST = 0.3                                             # iki parça arasında istenen en az boşluk


def camera():
    """Köşede eğik duran kameranın (taban çokgeni, z aralığı); a: köşeden köşegen boyunca içeri."""
    t = math.radians(TILT)
    wide, tall = HEAD * math.cos(t) + DEEP * math.sin(t), HEAD * math.sin(t) + DEEP * math.cos(t)
    near = HEAD / 2 + 0.1                               # başın yarı eni kadar içeride köşenin iki duvarına değer
    pts = [(ROOM[0] - (a + b) / math.sqrt(2), (a - b) / math.sqrt(2)) for a, b in ((near, -HEAD / 2), (near + wide, -HEAD / 2), (near + wide, HEAD / 2), (near, HEAD / 2))]
    low = (ROOM[2] - tall) / 2
    return Polygon(pts), (low, low + tall)


def solder():
    """{yer: (ped alanı, alt, üst)}: v14_board.py'nin yerleşiminden."""
    out = {}
    for r in json.loads((BASE / 'yerlesim.json').read_text(encoding='utf-8'))['parcalar']:
        if r['ref'] in WIRES:
            long, wide = ((WIRES[r['ref']] - 1) * 2.54 + 1.5) / 2, 1.1
            w, h = (wide, long) if r['donus'] % 180 else (long, wide)
            z = (CARD_Z[0] - SOLDER, CARD_Z[0]) if r['yuz'] == 'B' else (CARD_Z[1], CARD_Z[1] + SOLDER)
            out[f"{r['ref']} lehimi"] = (box(r['x'] - w, r['y'] - h, r['x'] + w, r['y'] + h), *z)
    return out


def parts():
    """{ad: (taban çokgeni, alt, üst)}"""
    shape, z = camera()
    out = {
        'kart': (Polygon(OUTLINE), *CARD_Z),
        'işlemci modülü': (box(0.3, 1.3, 26.0, 19.3), 7.0, 10.2),
        'pil': (box(6.9, 5.5, 37.9, 35.5), 0.0, 5.4),
        'pil ısı ölçeri': (box(24.0, 3.9, 30.0, 5.5), 2.3, 4.3),        # hücrenin başparmak yanı, kapaktaki çıtanın üstü; x 37,9 ucu olmaz: orada pilin koruma kartı ve telleri var
        'hoparlör': (box(6.9, 20.6, 30.9, 35.6), 5.4, 9.4),
        'titreşim motoru': (Point(44.75, 30.8).buffer(5.0, 64), 0.0, 3.2),
        'konum alıcısı': (box(38.65, 15.25, 48.35, 25.35), 3.5, 6.2),
        'nabız kartı': (box(38.3, 13.3, 48.7, 19.3), 0.0, 2.0),
        'kamera': (shape, *z),
        'anten şeridi': (LineString(STRIP).buffer(STRIP_W / 2, cap_style='flat', join_style='mitre'), *STRIP_Z),
        'anten yayı': (box(52.6, 21.0, 55.0, 23.0), 7.0, 10.1),
        'şarj konnektörü': (box(*PLUG[:4]), *PLUG[4:]),
        'mikrofon': (box(30.5, 1.0, 33.5, 5.0), CARD_Z[1], CARD_Z[1] + MIC_H),
        'mikrofon kılıfı': (Point(MIC).buffer(SLEEVE_R, 32), CARD_Z[1] + MIC_H, ROOM[2]),
        **solder(),
    }
    for i, (x, y) in enumerate(HOLES, 1):
        out[f'vida yuvası {i}'] = (Point(x, y).buffer(1.6, 32), 7.0, WALL_BOSS if i < 3 else ROOM[2])
        out[f'vida başı {i}'] = (Point(x, y).buffer(1.6, 32), 5.2, 6.2)
    for name, (x, y) in KEYS.items():
        out[f'{name} tuşu'] = (box(x - 2.75, y - 2.0, x + 2.75, y + 2.0), 7.0, 9.0)
    for name, (x, y) in POSTS.items():
        out[f'{name} direği'] = (Point(x, y).buffer(POST_R, 32), 0.0, CARD_Z[0])
    return out


TOUCH = {frozenset(p) for p in [('kart', 'işlemci modülü'), ('kart', 'konum alıcısı'), ('kart', 'anten yayı'), ('anten şeridi', 'anten yayı'), ('pil', 'hoparlör'), ('pil', 'pil ısı ölçeri'), ('kart', 'mikrofon'), ('mikrofon', 'mikrofon kılıfı'), *(('kart', f'{r} lehimi') for r in WIRES),
                                *((('kart', f'vida {k} {i}')) for k in ('yuvası', 'başı') for i in (1, 2, 3)), *(('kart', f'{n} {k}') for n in KEYS for k in ('tuşu', 'direği'))]}


def gaps(rows):
    """[(boşluk mm, a, b)]: yandan ve yükseklikten boşluğun büyüğü (eksi: iç içe); bilerek değen çiftler sayılmaz."""
    out = []
    for (na, (sa, la, ha)), (nb, (sb, lb, hb)) in itertools.combinations(rows.items(), 2):
        if frozenset((na, nb)) in TOUCH:
            continue
        side = sa.distance(sb) if not sa.intersects(sb) else -1.0
        out.append((round(max(side, lb - ha, la - hb), 3), na, nb))
    return sorted(out)


def outside(rows):
    return [n for n, (s, lo, hi) in rows.items() if not box(0, 0, ROOM[0], ROOM[1]).buffer(1e-6).contains(s) or lo < -1e-9 or hi > ROOM[2] + 1e-9]


def result():
    rows = parts()
    close = gaps(rows)
    return {
        'durum': 'HESAP: yer denetimi. Hiçbir parça eldeyken ölçülmedi.',
        'ic_mm': list(ROOM), 'dis_mm': [round(ROOM[0] + 2 * WALL, 1), round(ROOM[1] + 2 * WALL, 1), round(ROOM[2] + LID + BACK, 1)],
        'en_az_bosluk_mm': LEAST, 'disari_tasan': outside(rows), 'fazla_yakin': [list(g) for g in close if g[0] < LEAST],
        'en_dar_on': [list(g) for g in close[:10]],
        'pilin_ustundeki_bosluk_mm': round(CARD_Z[0] - rows['pil'][2], 2),
        'parcalar': {n: {'x0y0x1y1': [round(v, 2) for v in s.bounds], 'z': [round(lo, 2), round(hi, 2)]} for n, (s, lo, hi) in rows.items()},
    }


def main():
    r = result()
    if '--record' in sys.argv:
        OUT.write_text(json.dumps(r, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print('dış', r['dis_mm'], '| taşan', r['disari_tasan'], '| fazla yakın', r['fazla_yakin'])
    for g in r['en_dar_on']:
        print('  ', *g)
    return int(bool(r['disari_tasan'] or r['fazla_yakin']))


if __name__ == '__main__':
    sys.exit(main())
