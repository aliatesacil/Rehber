#!/usr/bin/env python3
"""Çekilmiş Rev A kartını KiCad'siz okur ve ölçer: bağlantı, boşluk, iz direnci, kritik mesafeler.

KiCad denetiminden bağımsız ikinci bir gözdür ve `scripts/check.sh` içinde KiCad kurulu olmadan çalışır.
Pedlerin köşe biçimine bakmaz: iz-ped boşluğunun hakemi KiCad'dir.
"""
import heapq
import json
import math
from pathlib import Path
import sys

import numpy as np

import v84_electronics_budget as budget
import v84_rev_a_board as board
from v84_camera_flex import children, parse

RHO = 1.72e-8                                           # bakır, 20 °C (Ω·m)
COPPER = {'F.Cu': 35e-6, 'B.Cu': 35e-6}                 # dış 1 oz; iç katman 0,5 oz (yaygın 6 katman dizilimi, teklif alınmadı)
INNER, PLATING = 17.5e-6, 18e-6                         # geçiş deliğinin kaplaması (varsayım)
GRID = 0.1                                              # bakır alanın hesap ızgarası (mm)
SWITCH = ((3.6, 0.600), (5.0, 0.465))                   # tps62840.txt: DLC üst anahtar RDS(on) en çok (V, Ω), −40…85 °C
CUTOFFS = (3.66, 3.68, 3.70)                            # denenen pil kesme gerilimleri (V); ilki bugünkü
WARM, COIL_WARM = 0.00393 * 40, 0.00393 * 35            # 60 °C'de bakırın direnç artışı: izler 20 °C'den, bobinler 25 °C'den
DIRECT = {'A: Wi-Fi + hoparlör azami': ('U6', 'A2')}    # olayda VSYS'ten doğrudan çeken yük


def value(node, key, default=None):
    found = children(node, key)
    return found[0][1] if found else default


def read(path):
    """{'pads', 'tracks', 'vias', 'zones'}; uzunluklar mm, konumlar KiCad sayfasında."""
    root = parse(Path(path).read_text(encoding='utf-8'))
    names = {str(n[1]): str(n[2]) for n in children(root, 'net')}
    out = {'pads': [], 'tracks': [], 'vias': [], 'zones': []}
    for s in children(root, 'segment'):
        a, b = children(s, 'start')[0], children(s, 'end')[0]
        out['tracks'].append({'net': names[str(value(s, 'net'))], 'layer': str(value(s, 'layer')), 'w': float(value(s, 'width')),
                              'a': (float(a[1]), float(a[2])), 'b': (float(b[1]), float(b[2]))})
    for v in children(root, 'via'):
        at = children(v, 'at')[0]
        out['vias'].append({'net': names[str(value(v, 'net'))], 'at': (float(at[1]), float(at[2])), 'd': float(value(v, 'size')), 'hole': float(value(v, 'drill'))})
    for z in children(root, 'zone'):
        out['zones'].append({'net': names[str(value(z, 'net'))], 'layer': str(value(z, 'layer')), 'dolu': bool(children(z, 'filled_polygon')),
                             'oncelik': int(value(z, 'priority', 0)),
                             'alan': [[(float(q[1]), float(q[2])) for q in children(children(f, 'pts')[0], 'xy')] for f in children(z, 'filled_polygon')]})
    for fp in children(root, 'footprint'):
        at = [float(v) for v in children(fp, 'at')[0][1:]]
        turn = math.radians(at[2] if len(at) > 2 else 0.0)
        ref = next(str(p[2]) for p in children(fp, 'property') if str(p[1]) == 'Reference')
        for pad in children(fp, 'pad'):
            net = children(pad, 'net')
            layers = [str(v) for v in children(pad, 'layers')[0][1:]]
            copper = [layer for layer in layers if layer.endswith('.Cu')]
            if not net or not copper:
                continue
            p = [float(v) for v in children(pad, 'at')[0][1:]]
            w, h = (float(v) for v in children(pad, 'size')[0][1:3])
            x, y = at[0] + p[0] * math.cos(turn) + p[1] * math.sin(turn), at[1] - p[0] * math.sin(turn) + p[1] * math.cos(turn)
            polygon = [[tuple(float(v) for v in xy[1:3]) for xy in children(children(g, 'pts')[0], 'xy')]
                       for prim in children(pad, 'primitives') for g in children(prim, 'gr_poly')]
            out['pads'].append({'ref': ref, 'no': str(pad[1]), 'net': str(net[0][-1]), 'layer': copper[0], 'at': (x, y), 'w': w, 'h': h,
                                'rot': math.radians(p[2] if len(p) > 2 else 0.0), 'poly': polygon})
    return out


def inside(pad, point, slack=0.012):
    """Nokta pedin üstünde mi? (dikdörtgen ya da çizilmiş çokgen)"""
    dx, dy = point[0] - pad['at'][0], point[1] - pad['at'][1]
    c, s = math.cos(pad['rot']), math.sin(pad['rot'])
    x, y = dx * c - dy * s, dx * s + dy * c
    if abs(x) <= pad['w'] / 2 + slack and abs(y) <= pad['h'] / 2 + slack:
        return True
    for poly in pad['poly']:
        hit = False
        for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
            if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
                hit = not hit
        if hit or any(to_segment((x, y), a, b) <= slack for a, b in zip(poly, poly[1:] + poly[:1])):
            return True
    return False


def overlapping(a, b):
    """Aynı bacağın iki pedi üst üste mi? (bazı kılıflarda bir bacak iki dikdörtgenden oluşur)"""
    if (a['ref'], a['no'], a['layer']) != (b['ref'], b['no'], b['layer']):
        return False
    c, s, n = math.cos(a['rot']), math.sin(a['rot']), 8
    return any(inside(b, (a['at'][0] + x * c + y * s, a['at'][1] - x * s + y * c), 0.0)
               for x in (a['w'] * (i / n - 0.5) for i in range(n + 1)) for y in (a['h'] * (j / n - 0.5) for j in range(n + 1)))


def foot(p, a, b):
    """a-b parçasının p'ye en yakın noktası."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = dx * dx + dy * dy
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / n)) if n else 0.0
    return a[0] + t * dx, a[1] + t * dy


def to_segment(p, a, b):
    return math.dist(p, foot(p, a, b))


def segments(a, b, c, d):
    """İki doğru parçası arası uzaklık."""
    cross = lambda o, p, q: (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])
    if cross(a, b, c) * cross(a, b, d) < 0 and cross(c, d, a) * cross(c, d, b) < 0:
        return 0.0
    return min(to_segment(a, c, d), to_segment(b, c, d), to_segment(c, a, b), to_segment(d, a, b))


def covers(area, point):
    """Nokta dolu çokgenin içinde mi? (tek-çift kuralı; KiCad'in delikleri dışa bağlayan yarıkları sonucu değiştirmez)"""
    a = np.asarray(area)
    b = np.roll(a, -1, axis=0)
    cross = (a[:, 1] > point[1]) != (b[:, 1] > point[1])
    a, b = a[cross], b[cross]
    return bool(np.count_nonzero(point[0] < (b[:, 0] - a[:, 0]) * (point[1] - a[:, 1]) / (b[:, 1] - a[:, 1]) + a[:, 0]) % 2)


def raster(area):
    """Dolu çokgen ızgarada: (doluluk dizisi [satır, sütun], sol üst hücrenin merkezi)."""
    a = np.asarray(area)
    b = np.roll(a, -1, axis=0)
    x0, y0 = a.min(axis=0) + GRID / 2
    cols, rows = (int(math.ceil(v / GRID)) for v in np.ptp(a, axis=0))
    xs, full = x0 + GRID * np.arange(cols), np.zeros((rows, cols), bool)
    for j in range(rows):
        y = y0 + GRID * j
        cross = (a[:, 1] > y) != (b[:, 1] > y)
        p, q = a[cross], b[cross]
        hits = np.sort((q[:, 0] - p[:, 0]) * (y - p[:, 1]) / (q[:, 1] - p[:, 1]) + p[:, 0])
        full[j] = np.searchsorted(hits, xs) % 2 == 1
    return full, (x0, y0)


def own_width(track, a, b, tracks):
    """İzin a-b parçasının kendi payına düşen genişliği: yan yana binen izlerin ortak bakırı ikisi arasında bölünür."""
    long = math.dist(a, b)
    ux, uy = (b[0] - a[0]) / long, (b[1] - a[1]) / long
    lost = 0.0
    for t in tracks:
        if t['layer'] != track['layer'] or (size := math.dist(t['a'], t['b'])) == 0:
            continue
        along = sorted((q[0] - a[0]) * ux + (q[1] - a[1]) * uy for q in (t['a'], t['b']))
        side = [(q[1] - a[1]) * ux - (q[0] - a[0]) * uy for q in (t['a'], t['b'])]
        away, part = abs(sum(side)) / 2, min(long, along[1]) - max(0.0, along[0])
        if abs(side[0] - side[1]) > 0.05 * size or away < 0.002 or part <= 0:
            continue                                    # paralel değil, aynı çizgide (ayrıca sayılır) ya da yan yana değil
        both = min(track['w'], t['w'], (track['w'] + t['w']) / 2 - away)
        lost += max(0.0, both) / 2 * part / long
    return max(track['w'] / 3, track['w'] - lost)


def network(data, net):
    """Hattın elektrik ağı: (kenarlar [(düğüm, düğüm, ohm)], {ped sırası: düğüm}, {alan düğümü: [(geçiş ucu, geçiş)]}).

    Bakır alan (düzlem) burada tek düğümdür; içindeki direnci `resistance` ayrıca hesaplar.
    """
    tracks = [t for t in data['tracks'] if t['net'] == net]
    vias = [v for v in data['vias'] if v['net'] == net]
    pads = [(i, p) for i, p in enumerate(data['pads']) if p['net'] == net]
    spot = lambda layer, p: (layer, round(p[0], 3), round(p[1], 3))
    parent = {}

    def find(n):
        parent.setdefault(n, n)
        while parent[n] != n:
            parent[n] = parent[parent[n]]
            n = parent[n]
        return n
    points = {}
    for t in tracks:
        points.setdefault(t['layer'], set()).update((t['a'], t['b']))
    layers = {'F.Cu', 'B.Cu'} | set(points)
    for v in vias:
        for layer in layers:
            points.setdefault(layer, set()).add(v['at'])
    for _, pad in pads:                                 # iz, ucu içeride olmadan pedin üstünden geçebilir
        for t in tracks:
            if t['layer'] == pad['layer'] and inside(pad, middle := foot(pad['at'], t['a'], t['b'])):
                points.setdefault(t['layer'], set()).add(middle)
    edges, areas = [], {}
    zones = [(k, z['layer'], area) for k, z in enumerate(data['zones']) if z['net'] == net for area in z.get('alan', [])]
    for v in vias:                                      # delik: kartın kalınlığı boyunca, katmanlar arası pay edilmez
        ohm = RHO * 0.8e-3 / (math.pi * v['hole'] * 1e-3 * PLATING)
        middle = ('delik', *spot('', v['at'])[1:])
        edges += [(middle, spot(layer, v['at']), ohm / 2) for layer in sorted(layers)]
        for n, (k, layer, area) in enumerate(zones):
            if covers(area, v['at']):
                end = ('alan ucu', n, *middle[1:])
                edges.append((middle, end, ohm / 2))
                areas.setdefault(('alan', n), []).append((end, v))
    copper = {}                                         # üst üste çizilmiş izler tek bakırdır: en genişi sayılır
    for t in tracks:
        on = sorted((p for p in points[t['layer']] if to_segment(p, t['a'], t['b']) < 0.002), key=lambda p: math.dist(p, t['a']))
        for a, b in zip(on, on[1:]):
            key = tuple(sorted((spot(t['layer'], a), spot(t['layer'], b))))
            if key[0] != key[1]:
                area = own_width(t, a, b, tracks) * 1e-3 * COPPER.get(t['layer'], INNER)
                copper[key] = min(copper.get(key, math.inf), RHO * math.dist(a, b) * 1e-3 / area)
    edges += [(*key, ohm) for key, ohm in copper.items()]
    for i, pad in pads:
        for p in points.get(pad['layer'], ()):
            if inside(pad, p):
                parent[find(spot(pad['layer'], p))] = find(('ped', i))
    for k, (i, a) in enumerate(pads):
        for j, b in pads[k + 1:]:
            if overlapping(a, b) or overlapping(b, a):
                parent[find(('ped', i))] = find(('ped', j))
    return ([(find(a), find(b), ohm) for a, b, ohm in edges], {i: find(('ped', i)) for i, _ in pads},
            {node: {'layer': zones[node[1]][1], 'alan': zones[node[1]][2], 'uclar': ends} for node, ends in areas.items()})


def islands(data, net):
    """Hat kaç ayrı parçaya bölünmüş? 1 = tamamı bağlı."""
    edges, pads, areas = network(data, net)
    edges += [(end, node, 0.0) for node, area in areas.items() for end, _ in area['uclar']]
    group = {n: n for e in edges for n in e[:2]} | {n: n for n in pads.values()}

    def find(n):
        while group[n] != n:
            n = group[n]
        return n
    for a, b, _ in edges:
        group[find(a)] = find(b)
    return len({find(n) for n in pads.values()})


def unconnected(data):
    return {net: k - 1 for net in sorted({p['net'] for p in data['pads']}) if (k := islands(data, net)) > 1}


def closest(data):
    """Farklı hatların iz ve geçişleri arasındaki en dar boşluk: (mm, açıklama)."""
    best = (math.inf, '')
    items = [(t['layer'], t['net'], t['a'], t['b'], t['w'] / 2) for t in data['tracks']]
    for v in data['vias']:
        items += [(layer, v['net'], v['at'], v['at'], v['d'] / 2) for layer in board.SIGNAL_LAYERS]
    cells = {}
    for i, (layer, _, a, b, _) in enumerate(items):
        for cx in range(math.floor(min(a[0], b[0]) - 0.5), math.floor(max(a[0], b[0]) + 0.5) + 1):
            for cy in range(math.floor(min(a[1], b[1]) - 0.5), math.floor(max(a[1], b[1]) + 0.5) + 1):
                cells.setdefault((layer, cx, cy), []).append(i)
    seen = set()
    for bucket in cells.values():
        for k, i in enumerate(bucket):
            for j in bucket[k + 1:]:
                if items[i][1] == items[j][1] or (i, j) in seen:
                    continue
                seen.add((i, j))
                gap = segments(items[i][2], items[i][3], items[j][2], items[j][3]) - items[i][4] - items[j][4]
                if gap < best[0]:
                    best = (gap, f'{items[i][1]} ile {items[j][1]}, {items[i][0]}')
    return best


def resistance(data, net, source, target):
    """`source` pedlerinden (hepsi birden) `target` pedlerine direnç (Ω); pedler (parça, bacak).

    İzler ve geçişler tek tek dirençtir; bakır alan GRID aralıklı direnç ağıdır; geçiş düzleme deliğinin çevresinden değer.
    """
    edges, pads, areas = network(data, net)
    where = {}
    for i, node in pads.items():
        where.setdefault((data['pads'][i]['ref'], data['pads'][i]['no']), []).append(node)
    high, low = ({n for key in keys for n in where[key]} for keys in (source, target))
    if high & low:                                      # iki ped birbirine değiyor
        return 0.0
    ids = {}
    number = lambda n: ids.setdefault('H' if n in high else 'L' if n in low else n, len(ids))
    a, b, g = ([f(e) for e in edges] for f in (lambda e: number(e[0]), lambda e: number(e[1]), lambda e: 1.0 / max(e[2], 1e-7)))
    ends = [ids.setdefault(n, len(ids)) for n in 'HL']
    parts = [[np.array(v) for v in (a, b, g)]]
    size = len(ids)
    for area in areas.values():
        full, (x0, y0) = raster(area['alan'])
        cell = np.full(full.shape, -1)
        cell[full] = size + np.arange(np.count_nonzero(full))
        size += np.count_nonzero(full)
        for end, v in area['uclar']:
            n = math.ceil(v['hole'] / 2 / GRID) + 1
            cx, cy = round((v['at'][0] - x0) / GRID), round((v['at'][1] - y0) / GRID)
            for j in range(max(0, cy - n), min(full.shape[0], cy + n + 1)):
                for k in range(max(0, cx - n), min(full.shape[1], cx + n + 1)):
                    if full[j, k] and math.dist((x0 + k * GRID, y0 + j * GRID), v['at']) <= v['hole'] / 2:
                        cell[j, k] = ids[end]
        square = COPPER.get(area['layer'], INNER) / RHO # bir karenin iletkenliği
        for p, q in ((cell[:, :-1], cell[:, 1:]), (cell[:-1], cell[1:])):
            on = (p >= 0) & (q >= 0) & (p != q)
            parts.append([p[on], q[on], np.full(np.count_nonzero(on), square)])
    a, b, g = (np.concatenate([p[k] for p in parts]) for k in range(3))
    return solve(a, b, g, size, *ends)


def solve(a, b, g, size, high, low):
    """Direnç ağının iki ucu arasındaki direnç: eşlenik gradyan, köşegen ön koşul."""
    group = np.arange(size)                             # uçlara bağlı olmayan adalar denklemi tekil yapar: at
    while True:
        least = np.minimum(group[a], group[b])
        new = group.copy()
        np.minimum.at(new, a, least)
        np.minimum.at(new, b, least)
        new = new[new]
        if (new == group).all():
            break
        group = new
    if group[high] != group[low]:
        return math.inf
    live = group == group[high]
    keep = live[a]
    a, b, g = a[keep], b[keep], g[keep]
    free = live.copy()
    free[[high, low]] = False
    diagonal = np.bincount(a, g, size) + np.bincount(b, g, size)
    diagonal[~free] = 1.0

    def flow(v):
        amps = g * (v[a] - v[b])
        return np.bincount(a, amps, size) - np.bincount(b, amps, size)
    v = np.where(free, 0.5, 0.0)
    v[high] = 1.0
    rest = np.where(free, -flow(v), 0.0)
    z = rest / diagonal
    dot = lambda x, y: float((x * y).sum())             # BLAS'ın iş parçacıkları bu boyda yalnız yavaşlatıyor
    p, rz = z.copy(), dot(rest, z)
    enough = 1e-9 * rz
    for _ in range(20000):
        if rz <= enough:
            break
        ap = np.where(free, flow(p), 0.0)
        step = rz / dot(p, ap)
        v += step * p
        rest -= step * ap
        z = rest / diagonal
        rz, old = dot(rest, z), rz
        p = z + rz / old * p
    return 1.0 / dot(g, (v[a] - v[b]) ** 2)        # güçten: çözümdeki küçük hata sonuca karesiyle yansır


def common(data, net, source, first, second):
    """İki yüke giden yolların ortak direnci (Ω): birinin akımı öbürünün gerilimini bu kadar düşürür."""
    a, b, across = (resistance(data, net, [p], [q]) for p, q in ((source, first), (source, second), (first, second)))
    return (a + b - across) / 2


# ---------------------------------------------------------------- ölçülenler
def switch_ohm(volts):
    """Düşürücünün üst anahtarı (Ω, en çok). 3,6 V'un altı veri sayfasında yok: iki noktadan R = a / (V + b) ile uzatılır."""
    (v1, r1), (v2, r2) = SWITCH
    b = (v2 * r2 - v1 * r1) / (r1 - r2)
    return r1 * (v1 + b) / (volts + b)


def cutoffs(rows, ruled):
    """Pil kesme gerilimine göre işlemciye kalan (V); her sütun öncekine bir düzeltme ekler."""
    val, coil = {k: v[0] for k, v in budget.PEAK.items()}, budget.PEAK['bobin_ohm'][0]
    rail = val['esp_wifi_ma'] + val['hat_digerleri_ma']
    copper = sum(r['dusum_mv'] for r in rows) / 1000
    after = sum(r['dusum_mv'] for r in rows if r['yol'].startswith(('U3', 'L'))) / 1000
    out = []
    for cut in CUTOFFS:
        plain = ruled + cut - budget.RULES['pil_v'] - copper
        entry = plain + after + rail * (val['dusurucu_anahtar_ohm'] + coil) / 1000 + budget.radio_drop()    # U3 girişi
        low = plain - rail * (switch_ohm(entry) - val['dusurucu_anahtar_ohm']) / 1000
        warm = low - WARM * copper - COIL_WARM * (rail * coil / 1000 + budget.radio_drop())
        out.append({'kesme_v': cut, 'yalniz_bakir_v': round(plain, 3), 'anahtar_dusuk_gerilimde_v': round(low, 3), 'ayrica_60_derece_v': round(warm, 3)})
    return out


def supply(data):
    """Pilden işlemci bacağına gidip toprağa dönen bakırın direnci ve tepe akımdaki düşümü (izin verilen en kötü olay)."""
    events = {n: e for n, e in budget.peak_events().items() if n.startswith('A') and n != budget.ALL_AT_ONCE}
    name = max(events, key=lambda n: sum(events[n]))
    rail, direct = events[name]
    path = [
        ('pil pedleri → U2', 'VBAT', [('J2', '1'), ('J3', '1')], [('U2', '8')], rail + direct),
        ('U2 → U3', 'VSYS', [('U2', '9')], [('U3', '2')], rail),
        ('U3 → L2', 'BUCK_SW', [('U3', '7')], [('L2', '1')], rail),
        ('L2 → L100', '3V2', [('L2', '2')], [('L100', '1')], budget.PEAK['esp_wifi_ma'][0]),
        ('L100 → U1 bacak 2-3', 'MCU_RF_3V2', [('L100', '2')], [('U1', '2'), ('U1', '3')], budget.PEAK['esp_wifi_ma'][0]),
        ('dönüş: U1 altı → pil pedleri', board.GND, [('U1', '57')], [('J2', '2'), ('J3', '2')], rail + direct),    # üst sınır: akımın tamamı U1'den döner
    ]
    rows, total = [], 0.0
    for label, net, a, b, ma in path:
        ohm = resistance(data, net, a, b)
        total += ohm * ma
        rows.append({'yol': label, 'hat': net, 'miliohm': round(ohm * 1000, 1), 'akim_ma': round(ma), 'dusum_mv': round(ohm * ma, 1)})
        if label == 'U2 → U3':
            ohm = common(data, net, *a, *b, DIRECT[name])
            total += ohm * direct
            rows.append({'yol': 'U2 → U3: hoparlörle ortak bölüm', 'hat': net, 'miliohm': round(ohm * 1000, 1), 'akim_ma': round(direct), 'dusum_mv': round(ohm * direct, 1)})
    ruled = budget.peak()['islemci_gerilimi']['kosullarla_en_dusuk_v']
    return {'olay': name, 'yollar': rows, 'toplam_dusum_mv': round(total, 1), 'butce_en_dusuk_v': ruled,
            'izlerle_en_dusuk_v': round(ruled - total / 1000, 3), 'kesme': cutoffs(rows, ruled), 'sinir_v': budget.PEAK['islemci_en_az_v'][0]}


def size(area):
    """Çokgenin alanı (mm²)."""
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(area, [*area[1:], area[0]]))) / 2


def weak(data, heavy, reach=1.2):
    """Akımı bölünmeyen ağır pedler: her kenarından `reach` mm büyütülmüş pedin (köşede √2 katı) içinde, düzlemine inen geçiş istenenden az."""
    out = []
    for (ref, no), count in heavy.items():
        pad = next(p for p in data['pads'] if (p['ref'], p['no']) == (ref, no))
        areas = [a for z in data['zones'] if z['net'] == pad['net'] for a in z['alan'] if size(a) > 1]         # geçişin çevresindeki 0,07 mm²'lik halka düzlem değildir
        vias = [v for v in data['vias'] if v['net'] == pad['net'] and inside(pad, v['at'], reach) and any(covers(a, v['at']) for a in areas)]
        if len(vias) < count:
            out.append(f'{ref}.{no}')
    return out


def copper_path(data, a, b):
    """Aynı hattaki iki pedin arası, akımın gittiği bakır boyunca (mm, ped ortasından ped ortasına, en kısa yol); bağ yoksa sonsuz.

    Düzlemde iki geçiş arası düz çizgi sayılır ve geçişin derinliği eklenmez: gerçek yol bundan kısa değildir.
    """
    net = next(p['net'] for p in data['pads'] if (p['ref'], p['no']) == a)
    pads = [p for p in data['pads'] if p['net'] == net]
    tracks, vias = ([t for t in data[k] if t['net'] == net] for k in ('tracks', 'vias'))
    links = {}

    def join(m, n, length):
        links.setdefault(m, []).append((n, length))
        links.setdefault(n, []).append((m, length))
    via = lambda i: ('gecis', i)
    for i, t in enumerate(tracks):
        on = [(('iz', t['layer'], *q), q) for q in (t['a'], t['b'])]
        on += [(via(k), foot(v['at'], t['a'], t['b'])) for k, v in enumerate(vias) if to_segment(v['at'], t['a'], t['b']) <= v['d'] / 2]
        for k, p in enumerate(pads):                                                    # iz, ucu içeride olmadan pedin üstünden geçebilir
            if p['layer'] == t['layer'] and inside(p, q := foot(p['at'], t['a'], t['b'])):
                on.append((('dokunma', i, k), q))
                join(('ped', k), ('dokunma', i, k), math.dist(p['at'], q))
        on += [(('iz', t['layer'], *q), q) for o in tracks if o is not t and o['layer'] == t['layer'] for q in (o['a'], o['b']) if to_segment(q, t['a'], t['b']) <= t['w'] / 2]
        on.sort(key=lambda item: math.dist(item[1], t['a']))
        for (m, q), (n, r) in zip(on, on[1:]):
            join(m, n, math.dist(q, r))
    for i, p in enumerate(pads):
        me = ('ped', i)
        for t in tracks:
            if t['layer'] == p['layer']:
                for q in (t['a'], t['b']):
                    if inside(p, q):
                        join(me, ('iz', t['layer'], *q), math.dist(p['at'], q))
        for k, v in enumerate(vias):
            if inside(p, v['at'], v['d'] / 2):
                join(me, via(k), math.dist(p['at'], v['at']))
        for j in range(i):                                                              # aynı bacağın üst üste binen iki pedi
            if overlapping(p, pads[j]):
                join(me, ('ped', j), math.dist(p['at'], pads[j]['at']))
    for area in (area for z in data['zones'] if z['net'] == net for area in z['alan']):
        held = [k for k, v in enumerate(vias) if covers(area, v['at'])]
        for x, k in enumerate(held):
            for n in held[:x]:
                join(via(k), via(n), math.dist(vias[k]['at'], vias[n]['at']))
    goal = {('ped', i) for i, p in enumerate(pads) if (p['ref'], p['no']) == b}
    queue, done = [(0.0, i, ('ped', i)) for i, p in enumerate(pads) if (p['ref'], p['no']) == a], set()
    tie = len(pads)
    while queue:
        length, _, node = heapq.heappop(queue)
        if node in goal:
            return length
        if node in done:
            continue
        done.add(node)
        for other, step in links.get(node, ()):
            if other not in done:
                tie += 1
                heapq.heappush(queue, (length + step, tie, other))
    return math.inf


# Üreticilerin kısa istediği yollar; kayda bakır boyunca yazılır (near() düz çizgidir)
PATHS = ('C207.1-U2.17', 'C207.2-U2.15', 'C200.1-U2.17', 'C200.2-U2.15', 'C204.1-U2.18', 'C201.1-U2.9', 'C203.1-U2.8', 'L1.1-U2.16',
         'C211.1-U3.2', 'C211.2-U3.1', 'C210.1-U3.8', 'Y1.3-U1.53', 'Y1.1-R109.2', 'C108.1-Y1.1', 'C109.1-Y1.3', 'L101.1-U1.1', 'J5.1-L101.2')


def paths(data):
    return {name: round(copper_path(data, *(tuple(end.split('.')) for end in name.split('-'))), 2) for name in PATHS}


def corners(pad):
    c, s = math.cos(pad['rot']), math.sin(pad['rot'])
    return [(pad['at'][0] + x * c + y * s, pad['at'][1] - x * s + y * c)
            for x, y in ((sx * pad['w'] / 2, sy * pad['h'] / 2) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)))]


def stitches(data, target, pitch=0.8, step=0.05):
    """Büyük pedin içine, hiçbir yabancı bakıra kural boşluğundan yakın olmadan eklenebilecek geçişlerin yeri (en az `pitch` arayla)."""
    pad = next(p for p in data['pads'] if (p['ref'], p['no']) == target)
    r = board.VIA_D / 2
    room = r + board.CLEAR + board.SAFE
    lines = [t for t in data['tracks'] if t['net'] != pad['net']]
    dots = [v for v in data['vias'] if v['net'] != pad['net']]
    walls = [(p, corners(p)) for p in data['pads'] if p['net'] != pad['net'] and p['layer'] != pad['layer']]
    used = [v['at'] for v in data['vias'] if v['net'] == pad['net']]
    c, s, out = math.cos(pad['rot']), math.sin(pad['rot']), []
    steps = lambda size: [step * k for k in range(-int((size / 2 - r) / step + 1e-9), int((size / 2 - r) / step + 1e-9) + 1)]
    for y in steps(pad['h']):
        for x in steps(pad['w']):
            q = (pad['at'][0] + x * c + y * s, pad['at'][1] - x * s + y * c)
            if any(math.dist(q, o) < pitch for o in used) or any(to_segment(q, t['a'], t['b']) < t['w'] / 2 + room for t in lines) \
                    or any(math.dist(q, v['at']) < v['d'] / 2 + room for v in dots) \
                    or any(inside(p, q, 0.0) or min(to_segment(q, e, f) for e, f in zip(k, k[1:] + k[:1])) < room for p, k in walls):
                continue
            used.append(q)
            out.append((round(q[0], 6), round(q[1], 6)))
    return out


def pad_gap(data, a, b):
    """Aynı hattaki iki pedin merkez uzaklığı (mm)."""
    pads = {(p['ref'], p['no']): p for p in data['pads']}
    return math.dist(pads[a]['at'], pads[b]['at'])


def near(data, design, gap=pad_gap):
    """{kondansatör: beslediği bacağa uzaklık (mm)}: düz çizgi, ya da `gap=copper_path` ile bakır boyunca."""
    out = {}
    for ref, target in board.NEAR.items():
        net = design[target[0]]['pins'][target[1]]
        pin = next(k for k, v in design[ref]['pins'].items() if v == net)
        out[ref] = round(gap(data, (ref, pin), target), 2)
    return out


def length(data, net):
    return round(sum(math.dist(t['a'], t['b']) for t in data['tracks'] if t['net'] == net), 1)


NTC = ('BAT_NTC', 'TS_BIAS')                             # pil sıcaklığı: şarjı sıcakta kesen ölçüm, gürültülü hatlardan uzak kalmalı
LOOPS = {'C207': (('C207.1', 'U2.17'), ('C207.2', 'U2.15')), 'C204': (('C204.1', 'U2.18'),),     # şarj yongası: bacağın dibinde (BQ25628 §11.1)
         'C211': (('C211.1', 'U3.2'), ('C211.2', 'U3.1'))}                                          # düşürücünün giriş halkası: TPS62840'ın en önemli saydığı yol
LIMITS = {'C207': 1.5, 'C204': 1.5, 'C211': 2.5}        # mm; C211'in toprak bacağı düz çizgide bile 1,5 mm uzakta


def long_loops(data, limits=LIMITS):
    """{kondansatör: mm}: bakır boyunca yolu sınırını geçenler."""
    paths = {cap: sum(copper_path(data, tuple(a.split('.')), tuple(b.split('.'))) for a, b in ends) for cap, ends in LOOPS.items()}
    return {cap: round(v, 2) for cap, v in paths.items() if v > limits[cap]}


def sensitive(data, design):
    """Kısa olması gereken hatların toplamı (mm): bütün kondansatörler, C211'in toprak ucu, USB çifti, kamera saati, pil sıcaklığı. Eksiksiz kartlar arasında seçim için."""
    return round(sum(near(data, design, copper_path).values()) + copper_path(data, ('C211', '2'), ('U3', '1'))
                 + sum(length(data, n) for n in ('USB_DM', 'USB_DP', 'CAM_XCLK', *NTC)), 1)


def antenna(data, nets, margin=0.1):
    """Anten hattı kurala uyuyor mu: katmanlar, geçiş, iz genişliği, uzunluk ve izin altında (her yandan `margin` mm fazlasıyla) In1 toprağının eksik oranı."""
    tracks = [t for t in data['tracks'] if t['net'] in nets]
    ground = [a for z in data['zones'] if z['layer'] == 'In1.Cu' and z['net'] == 'GND' for a in z['alan']]
    missing = total = 0
    for t in tracks:
        long = math.dist(t['a'], t['b'])
        n, half = max(1, math.ceil(long / 0.05)), t['w'] / 2 + margin
        ux, uy = ((t['b'][i] - t['a'][i]) / long for i in (0, 1))
        for i in range(n + 1):
            x, y = (t['a'][j] + (t['b'][j] - t['a'][j]) * i / n for j in (0, 1))
            for s in (-half, -half / 2, 0.0, half / 2, half):
                total += 1
                missing += not any(covers(a, (x - uy * s, y + ux * s)) for a in ground)
    return {'katman': sorted({t['layer'] for t in tracks}), 'gecis': sum(v['net'] in nets for v in data['vias']), 'iz_mm': sorted({t['w'] for t in tracks}),
            'uzunluk_mm': {net: length(data, net) for net in sorted(nets)}, 'alti_topraksiz_orani': round(missing / total, 3)}


def measure(path):
    data, design = read(path), board.load_design()
    gap, where = closest(data)
    far = near(data, design)
    return {
        'iz_uzunlugu_mm': round(sum(math.dist(t['a'], t['b']) for t in data['tracks'])), 'gecis_sayisi': len(data['vias']),
        'cekilmemis': unconnected(data), 'en_dar_bosluk_mm': round(gap, 3), 'en_dar_bosluk_yeri': where,
        'hat_uzunluklari_mm': {n: length(data, n) for n in ('WIFI_RF', 'WIFI_ANT', 'XTAL_P', 'XTAL_P_IC', 'XTAL_N', 'CHG_SW', 'BUCK_SW', 'USB_DM', 'USB_DP', 'CAM_XCLK', 'CAM_XCLK_S', 'CAM_PCLK', 'VMON')},
        'kondansator_uzakligi_mm': dict(sorted(far.items(), key=lambda kv: -kv[1])),
        'kondansator_bakir_yolu_mm': dict(sorted(near(data, design, copper_path).items(), key=lambda kv: -kv[1])),
        'besleme_dusumu': supply(data),
        'bakir_yolu_mm': paths(data),
        'anten_hatti': antenna(data, board.RF_NETS),
    }


def picture(path, place, out):
    """İki yüzün önizlemesi (parçalar ve o yüze yakın iz katmanları) ve bölünmüş besleme düzlemi."""
    from PIL import Image, ImageDraw, ImageFont
    data, p, k = read(path), budget.geometry()['pcb'], 42
    wide, tall, gap = 2 * p['x'], p['y1'] - p['y0'], 1.2
    image = Image.new('RGB', (int((3 * wide + 4 * gap) * k), int((tall + 3.4) * k)), '#ffffff')
    draw = ImageDraw.Draw(image)
    try:
        small, big = (ImageFont.truetype('DejaVuSans.ttf', n) for n in (15, 30))
    except OSError:
        small = big = ImageFont.load_default()
    faces = (('F', 'Üst yüz', (('In2.Cu', '#9db8d9'), ('F.Cu', '#c0392b'))), ('B', 'Alt yüz (üstten bakış)', (('In3.Cu', '#a9cfa4'), ('B.Cu', '#1f5fa8'))))
    for n, (face, title, layers) in enumerate(faces):
        at = lambda x, y: ((gap + n * (wide + gap) + x + p['x']) * k, (1.9 + p['y1'] - y) * k)
        page = lambda q: at(q[0] - board.OX, board.OY - q[1])
        draw.rectangle([*at(-p['x'], p['y1']), *at(p['x'], p['y0'])], outline='#222222', width=3, fill='#fbfaf6')
        draw.text((at(-p['x'], 0)[0], 0.5 * k), title, font=big, fill='#222222')
        for s, _ in place.values():
            if s['yuz'] == face:
                draw.rectangle([*at(s['cx'] - s['w'] / 2, s['cy'] + s['h'] / 2), *at(s['cx'] + s['w'] / 2, s['cy'] - s['h'] / 2)], outline='#8a8a8a', fill='#ece9e0')
        springs = budget.springs(budget.geometry()) if face == 'B' else []
        for s in springs:
            x0, y0, x1, y1 = s['govde']
            draw.rectangle([*at(x0, y1), *at(x1, y0)], outline='#8a6d1f', fill='#f3dfa2')
        for layer, colour in layers:
            for t in data['tracks']:
                if t['layer'] == layer:
                    draw.line([page(t['a']), page(t['b'])], fill=colour, width=max(2, round(t['w'] * k)))
        for v in data['vias']:
            x, y = page(v['at'])
            draw.ellipse([x - 5, y - 5, x + 5, y + 5], fill='#444444')
        names = [(ref, s['cx'], s['cy']) for ref, (s, _) in place.items() if s['yuz'] == face and min(s['w'], s['h']) > 1.4]
        names += [('şarj yayı', (s['govde'][0] + s['govde'][2]) / 2, (s['govde'][1] + s['govde'][3]) / 2) for s in springs]
        for ref, x, y in names:
            x, y = at(x, y)
            box = draw.textbbox((x, y), ref, font=small, anchor='mm')
            draw.rectangle([box[0] - 3, box[1] - 2, box[2] + 3, box[3] + 2], fill='#ffffff')
            draw.text((x, y), ref, font=small, anchor='mm', fill='#111111')
    at = lambda x, y: ((gap + 2 * (wide + gap) + x + p['x']) * k, (1.9 + p['y1'] - y) * k)
    page = lambda q: at(q[0] - board.OX, board.OY - q[1])
    draw.rectangle([*at(-p['x'], p['y1']), *at(p['x'], p['y0'])], outline='#222222', width=3, fill='#fbfaf6')
    draw.text((at(-p['x'], 0)[0], 0.5 * k), 'Besleme düzlemi (In4)', font=big, fill='#222222')
    parts = {board.PLANE_3V2: ('#f0dfb4', '3,2 V', (-4.6, 21.8)), 'VSYS': ('#a9c6e8', 'şarj yongası → düşürücü', (0.2, 14.6)), 'VBAT': ('#a8d5b0', 'pil', (3.6, 5.9))}
    for z in data['zones']:
        for area in z['alan'] if z['net'] in parts else ():
            draw.polygon([page(q) for q in area], fill=parts[z['net']][0])
    for v in data['vias']:
        if v['net'] in parts and any(z['net'] == v['net'] and any(covers(a, v['at']) for a in z['alan']) for z in data['zones']):
            x, y = page(v['at'])
            draw.ellipse([x - 5, y - 5, x + 5, y + 5], fill='#444444')
    for _, text, spot in parts.values():
        box = draw.textbbox(at(*spot), text, font=small, anchor='mm')
        draw.rectangle([box[0] - 4, box[1] - 3, box[2] + 4, box[3] + 3], fill='#ffffff')
        draw.text(at(*spot), text, font=small, anchor='mm', fill='#111111')
    note = f"Sığma denemesi, üretilecek kart değildir. Kırmızı: üst bakır, mavi: alt bakır, soluk: iç katman. {len(data['vias'])} geçiş deliği."
    draw.text((gap * k, (tall + 2.4) * k), note, font=ImageFont.truetype('DejaVuSans.ttf', 20) if small is not big else small, fill='#444444')
    image.save(out, optimize=True)


if __name__ == '__main__':
    print(json.dumps(measure(sys.argv[1]), ensure_ascii=False, indent=1))
