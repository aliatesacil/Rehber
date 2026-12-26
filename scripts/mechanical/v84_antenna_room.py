#!/usr/bin/env python3
"""v84 gövdesinde Wi-Fi/BLE antenine yer var mı, kablosu J5'ten oraya geçiyor mu (FINAL_URUN.md, G2: çevrede en az 3 mm metalsiz bölge).

Gövde 0,1 mm'lik hücrelere bölünür. Anten tavanın iç yüzüne yatık yapışır sayılır; yeri, en yakın metale uzaklığı en büyük
yapan yerdir. Kablo yolu düz-yay-düz eğrilerle aranır: üreticinin en küçük bükme yarıçapı ve her yanda 0,1 mm boşlukla.

  .tools/placement-python/bin/python scripts/mechanical/v84_antenna_room.py           ölçer, sonuc.json yazar (openscad PATH'te; ≈10 dakika)
  .tools/placement-python/bin/python scripts/mechanical/v84_antenna_room.py --check   OpenSCAD'siz: kayıt bugünkü girdilere mi ait?

Bu bir çizim hesabıdır: anten alınmadı, verim ve menzil ölçülmedi. Yalnız uzaklık hesaplanır, ışıma hesaplanmaz.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import itertools
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np

import v84_board_holder as holder
from v84_pad_tips import body, budget

FOLDER = budget.SCAD.parent / 'anten-yeri-denemesi'
RESULT = FOLDER / 'sonuc.json'
STEP = 0.1                                              # mm: hücre
REACH = 6.0                                             # mm: bundan uzak metal "6" yazılır
RULE = 3.0                                              # mm: G2 kapısındaki ölçüt
AIR = 0.1                                               # mm: kablonun her yanındaki boşluk
AXIS = 0.65                                             # mm: takılı fişte kablonun ekseni karttan bu kadar yukarıda. I-PEX 20611 Rev. 4 s. 1'de (10:1) ölçeklendi; üretici sayı vermiyor
CASES = {'bugünkü yerleşimde': (), 'fişin önü boş olsaydı': ('U1', 'L101', 'C110', 'C111')}      # kablonun yolundan çıkarılan parçalar
# Üreticilerin veri sayfalarından. bukme: içteki en küçük yarıçap; Molex vermiyor, Linx'in 1,13 mm kablo için yazdığı alındı.
ANTENNAS = {
    'Linx/TE ANT-2.4-FPC-SAH50M4': {'boy': 12.4, 'en': 8.2, 'kablo': 0.81, 'bukme': 4.0, 'kablo_boyu': 50, 'fis': 'MHF4'},
    'Molex 2069941100': {'boy': 15.4, 'en': 6.4, 'kablo': 1.13, 'bukme': 5.0, 'kablo_boyu': 100, 'fis': 'MHF4L'},
    'Taoglas FXP75.07.0045B': {'boy': 5.9, 'en': 4.1, 'kablo': 0.81, 'bukme': 4.0, 'kablo_boyu': 45, 'fis': 'MHF I (J5’e uymaz)'},
}
METAL = ('piller', 'kamera_modulu', 'kamera_esnek_devresi', 'led', 'tus_yiginlari', 'sarj_pedleri', 'sarj_diskleri')
PLASTIC = ('taban_tepsisi', 'ust_kapak', 'kamera_penceresi', 'mahremiyet_kapagi', 'led_difuzoru', 'tus_basliklari', 'tus_etekleri',
           'nabiz_adasi', 'nabiz_korugu', 'basinc_zari', 'ek_yeri_bandi', 'mikrofon_botlari', 'mikrofon_zarlari', 'hoparlor_bandi')


# ---------------------------------------------------------------- hücreler
class Grid:
    def __init__(self, low, shape):
        self.low, self.shape = np.array(low, float), tuple(shape)

    def index(self, points):
        return np.floor((np.asarray(points, float) - self.low[:np.shape(points)[-1]]) / STEP).astype(int)

    def corner(self, i, axis):
        return round(float(self.low[axis] + i * STEP), 2)


SPACE = Grid((-24.0, -0.5, -3.0), (480, 360, 130))


def fill(triangles, grid=SPACE):
    """Kapalı yüzeyin içi: hücre ortasından geçen dikey ışın yüzeyi tek sayıda kestiyse içeridedir."""
    nx, ny, nz = grid.shape
    flips = np.zeros((nx, ny, nz + 1), bool)
    t = (np.asarray(triangles, float) - grid.low) / STEP - 0.5
    t[:, :, :2] += (1.234e-5, 0.777e-5)                 # ışın kenara denk gelmesin
    for a, p, q in t:
        x0, x1 = max(0, math.ceil(min(a[0], p[0], q[0]))), min(nx - 1, math.floor(max(a[0], p[0], q[0])))
        y0, y1 = max(0, math.ceil(min(a[1], p[1], q[1]))), min(ny - 1, math.floor(max(a[1], p[1], q[1])))
        area = (p[0] - a[0]) * (q[1] - a[1]) - (q[0] - a[0]) * (p[1] - a[1])
        if x0 > x1 or y0 > y1 or area == 0:
            continue
        x, y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1), indexing='ij')
        u = ((x - a[0]) * (q[1] - a[1]) - (q[0] - a[0]) * (y - a[1])) / area
        v = ((p[0] - a[0]) * (y - a[1]) - (x - a[0]) * (p[1] - a[1])) / area
        hit = (u >= 0) & (v >= 0) & (u + v <= 1)
        z = (a[2] + u * (p[2] - a[2]) + v * (q[2] - a[2]))[hit]
        np.logical_xor.at(flips, (x[hit], y[hit], np.clip(np.ceil(z).astype(int), 0, nz)), True)
    return np.logical_xor.accumulate(flips, axis=2)[:, :, :-1]


def block(box, grid=SPACE):
    """[x0, y0, z0, x1, y1, z1] kutusunun hücreleri."""
    out = np.zeros(grid.shape, bool)
    a = np.clip(np.ceil((np.array(box[:3]) - grid.low) / STEP - 0.5 - 1e-9).astype(int), 0, grid.shape)
    b = np.clip(np.floor((np.array(box[3:]) - grid.low) / STEP - 0.5 - 1e-9).astype(int) + 1, 0, grid.shape)
    out[a[0]:b[0], a[1]:b[1], a[2]:b[2]] = True
    return out


def distance(solid, reach):
    """Her hücrenin en yakın dolu hücreye düz uzaklığı (mm), en çok `reach`."""
    n = math.ceil(reach / STEP)
    d = np.where(solid, 0, 3 * (n + 1) ** 2).astype(np.int32)
    for axis in range(3):
        out = d.copy()
        for s in range(1, n + 1):
            high, low = [slice(None)] * 3, [slice(None)] * 3
            high[axis], low[axis] = slice(s, None), slice(None, -s)
            high, low = tuple(high), tuple(low)
            np.minimum(out[high], d[low] + s * s, out=out[high])
            np.minimum(out[low], d[high] + s * s, out=out[low])
        d = out
    return np.minimum(np.sqrt(d) * STEP, reach).astype(np.float32)


# ---------------------------------------------------------------- tavan
def rectangle(mask):
    """Maskedeki en büyük dikdörtgen: (i0, j0, i1, j1), son değerler dışarıda."""
    best, height = (0, None), np.zeros(mask.shape[1], int)
    for i in range(mask.shape[0]):
        height = np.where(mask[i], height + 1, 0)
        stack = []
        for j in range(mask.shape[1] + 1):
            now, first = int(height[j]) if j < mask.shape[1] else 0, j
            while stack and stack[-1][1] >= now:
                first, h = stack.pop()
                if h * (j - first) > best[0]:
                    best = (h * (j - first), (i - h + 1, first, i + 1, j))
            stack.append((first, now))
    return best[1]


def window(values, size):
    """size × size' penceresindeki en küçük değer."""
    out = np.lib.stride_tricks.sliding_window_view(values, size[0], axis=0).min(axis=-1)
    return np.lib.stride_tricks.sliding_window_view(out, size[1], axis=1).min(axis=-1)


def place(far, size, grid=SPACE, over=None):
    """Antenin metale en uzak yeri: `far` tavandaki uzaklık haritası, tavan olmayan yerde 0. over: antenin örtmesi gereken [x0, y0, x1, y1]."""
    best = None
    for w, l in {tuple(size), tuple(size)[::-1]}:
        cells = [math.ceil(v / STEP - 1e-9) for v in (w, l)]
        low = window(far, cells)
        if over:
            a, b = grid.index(over[:2]), grid.index(over[2:]) + 1
            i, j = np.indices(low.shape)
            low = np.where((i <= a[0]) & (i + cells[0] >= b[0]) & (j <= a[1]) & (j + cells[1] >= b[1]), low, 0.0)
        i, j = np.unravel_index(low.argmax(), low.shape)
        if low[i, j] > 0 and (best is None or low[i, j] > best['metale_mm']):
            best = {'metale_mm': round(float(low[i, j]), 2), 'ortalama_mm': round(float(far[i:i + cells[0], j:j + cells[1]].mean()), 2),
                    'alan': [grid.corner(i, 0), grid.corner(j, 1), grid.corner(i + cells[0], 0), grid.corner(j + cells[1], 1)]}
    return best


def ceiling(free, top, grid=SPACE):
    """(tavan yüksekliği ya da nan, tavanın altındaki hücrenin sırası): üst kapağın hemen altındaki en yüksek boş hücre."""
    under = np.zeros_like(free)
    under[:, :, :-1] = free[:, :, :-1] & top[:, :, 1:]
    k = free.shape[2] - 1 - under[:, :, ::-1].argmax(axis=2)
    there = under.any(axis=2)
    return np.where(there, grid.low[2] + (k + 1) * STEP, np.nan), np.where(there, k, -1)


def at(values, k):
    i, j = np.indices(k.shape)
    return np.where(k >= 0, values[i, j, np.maximum(k, 0)], 0.0)


# ---------------------------------------------------------------- kablo
def curve(start, first, angle, radius, last, z_end):
    """Kablonun orta çizgisi: −y yönünde `first` mm, `angle` derece dönüş, `last` mm; yükseklik yol boyunca yumuşak artar."""
    turn = math.radians(abs(angle))
    side = 1.0 if angle >= 0 else -1.0
    total = first + radius * turn + last
    s = np.linspace(0.0, total, max(3, math.ceil(total / 0.1) + 1))
    a = np.clip((s - first) / radius, 0.0, turn)
    rest = np.clip(s - first - radius * turn, 0.0, None)
    down = np.minimum(s, first) + radius * np.sin(a) + rest * math.cos(turn)
    across = side * (radius * (1 - np.cos(a)) + rest * math.sin(turn))
    z = start[2] + (z_end - start[2]) * (1 - np.cos(math.pi * s / total)) / 2 if total else np.full_like(s, start[2])
    return np.stack([start[0] + across, start[1] - down, z], axis=1)


def tightest(points):
    """Çizginin en küçük bükülme yarıçapı (mm)."""
    d = np.diff(points, axis=0)
    n = np.linalg.norm(d, axis=1)
    if len(d) < 2:
        return math.inf
    unit = d / n[:, None]
    bend = np.linalg.norm(np.diff(unit, axis=0), axis=1) / ((n[1:] + n[:-1]) / 2)
    return float(1 / max(bend.max(), 1e-9))


def ways(clear, start, ceiling, od, radius, air=AIR, grid=SPACE):
    """Fişten tavana çarpmadan varan yollar: [x, y, yön x, yön y, uzunluk, ilk düz, açı, yarıçap, son düz]; clear: engele uzaklık (mm)."""
    out = []
    for first, angle, r in itertools.product(np.arange(0.0, 9.0), range(-270, 271, 15), (radius * 1.03, radius + 1, radius + 2)):
        if angle == 0 and r != radius * 1.03:
            continue
        turn, side = math.radians(abs(angle)), 1.0 if angle >= 0 else -1.0
        heading = (side * math.sin(turn), -math.cos(turn))
        for last in np.arange(0.0, 16.1, 0.5):
            length = first + r * turn + last
            end = (start[0] + side * r * (1 - math.cos(turn)) + last * heading[0], start[1] - first - r * math.sin(turn) + last * heading[1])
            i, j = grid.index(end)
            if length < 2.0 or not (0 <= i < grid.shape[0] and 0 <= j < grid.shape[1]) or not np.isfinite(ceiling[i, j]):
                continue
            points = curve(start, first, angle, r, last, float(ceiling[i, j]) - od / 2 - max(air, STEP))
            cells = grid.index(points)
            if (cells < 0).any() or (cells >= grid.shape).any() or clear[tuple(cells.T)].min() < od / 2 + air or tightest(points) < radius:
                continue
            out.append([*end, *heading, length, first, angle, r, last])
    return np.array(out, float).reshape(-1, 9)


def arrives(ends, area):
    """Hangi yollar antenin bir kenarında (±0,3 mm) ve içeri doğru biter (kenarın dikine 60° içinde)."""
    x, y, hx, hy = ends[:, :4].T
    x0, y0, x1, y1 = area
    tall, wide = (y >= y0) & (y <= y1), (x >= x0) & (x <= x1)
    return ((abs(x - x0) <= 0.3) & tall & (hx >= 0.5)) | ((abs(x - x1) <= 0.3) & tall & (hx <= -0.5)) \
        | ((abs(y - y0) <= 0.3) & wide & (hy >= 0.5)) | ((abs(y - y1) <= 0.3) & wide & (hy <= -0.5))


def reachable(far, size, ends, least=1.0, grid=SPACE):
    """Kablonun ulaşabildiği yerlerin metale en uzağı; yoksa None. Kablo boyu o yere giden en kısa yoldur."""
    best = None
    for w, l in {tuple(size), tuple(size)[::-1]}:
        cells = [math.ceil(v / STEP - 1e-9) for v in (w, l)]
        low = window(far, cells)
        for i, j in np.argwhere(low >= least)[np.argsort(-low[low >= least], kind='stable')]:
            if best and low[i, j] <= best['metale_mm']:
                break
            area = [grid.corner(i, 0), grid.corner(j, 1), grid.corner(i + cells[0], 0), grid.corner(j + cells[1], 1)]
            there = ends[arrives(ends, area)]
            if len(there):
                way = there[there[:, 4].argmin()]
                best = {'metale_mm': round(float(low[i, j]), 2), 'alan': area, 'kablo_mm': round(float(way[4]), 1), 'egri': [round(float(v), 2) for v in way[5:]]}
                break
    return best


# ---------------------------------------------------------------- gövde
def solids():
    """{ad: SCAD}: OpenSCAD'in çizeceği parçalar."""
    around = body.neighbours()
    return {**{n: around[n] for n in (*METAL, *PLASTIC)}, 'yayli_pimler': 'spring_bars();', 'kayis_uclari': 'strap_ends();', 'bosluk': 'cavity();'}


def boxes():
    return {ref: b['kutu'] for ref, b in body.boxes().items()}


def bodies():
    """Parçaların yalnız kılıfta çizilen gövdesi: ped yassıdır, kablo üstünden geçebilir."""
    out = boxes()
    root = body.flex.parse(body.PCB.read_text(encoding='utf-8'))
    for fp in body.flex.children(root, 'footprint'):
        ref = next(str(p[2]) for p in body.flex.children(fp, 'property') if str(p[1]) == 'Reference')
        drawn = body.outline(fp, ('F.Fab', 'B.Fab'))
        if not drawn or ref not in out or ref in ('LS1', 'MK1', 'MK2', 'J5'):
            continue
        here = body.numbers(body.flex.children(fp, 'at')[0])
        turned = [body.turn(q, here[2] if len(here) > 2 else 0.0) for q in drawn]
        x, y = [here[0] + a - body.board.OX for a, _ in turned], [body.board.OY - here[1] - b for _, b in turned]
        out[ref] = [min(x), min(y), out[ref][2], max(x), max(y), out[ref][5]]
    return out


def triangles(code, size):
    import trimesh
    with tempfile.TemporaryDirectory() as tmp:
        source, target = Path(tmp) / 'a.scad', Path(tmp) / 'a.stl'
        source.write_text(f'include <{budget.SCAD}>\n{code}\n', encoding='utf-8')
        done = subprocess.run(['openscad', '-D', 'part="none"', '-D', f'size="{size}"', '-o', str(target), str(source)], capture_output=True, text=True)
        if done.returncode:
            raise RuntimeError(done.stderr[-2000:])
        return np.asarray(trimesh.load(target, process=False).triangles, float)


def start_point(plug):
    """Kablonun fişten çıktığı yer: J5 kutusunun −y ucu."""
    return (plug[0] + plug[3]) / 2, plug[1], plug[2] + AXIS


def beside(start, od, parts, length=3.0):
    """{ad: mm}: fişten −y yönünde düz çıkan yuvarlak kablonun yanındaki kutulara uzaklığı; eksi değer içine giriyor demek."""
    x, y, z = start
    return {name: math.hypot(max(b[0] - x, 0.0, x - b[3]), max(b[2] - z, 0.0, z - b[5])) - od / 2 for name, b in parts.items() if b[1] < y and b[4] > y - length}


def measure_size(size, pool, probe=False):
    names = solids()
    cells = dict(zip(names, (fill(t) for t in pool.map(lambda c: triangles(c, size), names.values()))))
    parts = boxes()
    plug = parts.pop('J5')
    around = np.logical_or.reduce([cells[n] for n in (*METAL, 'yayli_pimler')] + [block(b) for b in parts.values()])      # J5'siz metal
    plastic = np.logical_or.reduce([cells[n] for n in (*PLASTIC, 'kayis_uclari')]
                                   + [block([k[0], k[1], 2.0, k[2], k[3], 9.0]) for key in ('KANCALAR', 'BASKILAR') for k in holder.AREAS[key]])
    roof, k = ceiling(cells['bosluk'] & ~around & ~plastic, cells['ust_kapak'])
    skin = np.where(cells['ust_kapak'].any(axis=2), cells['ust_kapak'].shape[2] - 1 - cells['ust_kapak'][:, :, ::-1].argmax(axis=2), -1)
    away, bare = distance(around | block(plug), REACH), distance(around, REACH)
    far = at(away, k)
    drawn, start = bodies(), start_point(plug)
    clear = {case: distance(np.logical_or.reduce([cells[n] for n in METAL] + [block(b) for ref, b in drawn.items() if ref != 'J5' and ref not in gone])
                            | plastic | ~cells['bosluk'], 1.0) for case, gone in CASES.items()}
    pad = [plug[0] + 0.25, plug[1] + 2.16, plug[3] - 0.25, plug[4] - 0.41]                                              # J5'in kılıfta çizilen gövdesi
    a, b = SPACE.index(pad[:2]), SPACE.index(pad[2:])
    gap = roof[a[0]:b[0] + 1, a[1]:b[1] + 1] - parts['kart'][5]
    out = {'tavanda_mm2': {str(limit): round(float((far >= limit).sum()) * STEP ** 2, 1) for limit in (2.0, 2.5, RULE)}, 'en_buyuk_dikdortgen_mm': {},
           'j5_ustunde_tavan_mm': [round(float(gap.min()), 1), round(float(gap.max()), 1)] if np.isfinite(gap).all() else None, 'antenler': {}}
    for limit in (2.0, 2.5, RULE):
        r = rectangle(far >= limit)
        out['en_buyuk_dikdortgen_mm'][str(limit)] = r and [round((r[2] - r[0]) * STEP, 1), round((r[3] - r[1]) * STEP, 1)]
    for name, kind in ANTENNAS.items():
        shape, od, radius = (kind['en'], kind['boy']), kind['kablo'], kind['bukme'] + kind['kablo'] / 2
        spot = place(far, shape)
        if spot:
            spot['kapagin_dis_yuzunde_mm'] = (place(at(away, skin), shape) or {'metale_mm': 0.0})['metale_mm']
            spot['kablo'] = {case: reachable(far, shape, ways(c, start, roof, od, radius)) for case, c in clear.items()}
        out['antenler'][name] = spot
    middle = [(pad[0] + pad[2]) / 2, (pad[1] + pad[3]) / 2]
    out['yayli_temas'] = {name: place(at(bare, k), (kind['en'], kind['boy']), over=[v - 0.5 for v in middle] + [v + 0.5 for v in middle]) for name, kind in ANTENNAS.items()}
    print(size, json.dumps(out, ensure_ascii=False), flush=True)
    if not probe:
        return out, None
    name, kind = next(iter(ANTENNAS.items()))
    plate = block([-8.0, 1.5, 6.6, 8.0, 27.0, 6.8])
    empty = clear['fişin önü boş olsaydı']
    wall = empty.copy()
    row = SPACE.index(start)[1]
    wall[:, row - 12:row - 8, :] = 0.0
    od, radius = kind['kablo'], kind['bukme'] + kind['kablo'] / 2
    return out, {'aciklama': 'tavanın altına bilerek metal levha; önü boş fişin önüne bilerek duvar', 'once_mm': out['antenler'][name]['metale_mm'],
                 'metal_eklenince_mm': (place(at(distance(around | plate, REACH), k), (kind['en'], kind['boy'])) or {'metale_mm': 0.0})['metale_mm'],
                 'duvarsiz_yol': len(ways(empty, start, roof, od, radius)), 'duvarla_yol': len(ways(wall, start, roof, od, radius))}


# ---------------------------------------------------------------- kayıt
def summary(rows):
    out = {}
    for name in ANTENNAS:
        spots = [r['antenler'][name] or {'metale_mm': 0.0, 'kapagin_dis_yuzunde_mm': 0.0, 'kablo': {}} for r in rows.values()]
        least = min(s['metale_mm'] for s in spots)
        out[name] = {'en_az_metale_mm': least, 'en_cok_metale_mm': max(s['metale_mm'] for s in spots), 'g2_3mm': least >= RULE,
                     'dis_yuzde_en_az_mm': min(s['kapagin_dis_yuzunde_mm'] for s in spots),
                     'kablo_gecen_beden': {key: sum(s['kablo'].get(key) is not None for s in spots) for key in next(iter(spots))['kablo']},
                     'yayli_temasla_en_az_mm': min((r['yayli_temas'][name] or {'metale_mm': 0.0})['metale_mm'] for r in rows.values())}
    return out


def inputs():
    text = json.dumps([solids(), boxes(), bodies(), holder.AREAS, ANTENNAS, METAL, PLASTIC, STEP, REACH, AIR, AXIS, CASES], sort_keys=True, ensure_ascii=False)
    return {'govde_sha256': body.sha(budget.SCAD.read_bytes()), 'olcum_sha256': body.sha(text)}


def stale(record):
    out = [k for k, v in inputs().items() if record.get('girdi', {}).get(k) != v]
    return out + ([] if list(record.get('bedenler', {})) == list(budget.R_I) else ['bedenler'])


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument('--check', action='store_true', help='OpenSCAD’siz: kayıt bugünkü çizime ve yerleşime mi ait')
    a.add_argument('--jobs', type=int, default=8, help='aynı anda çalışan OpenSCAD sayısı')
    a.add_argument('--sizes', nargs='+', choices=list(budget.R_I), help='yalnız bu bedenler; kayıt yazılmaz')
    args = a.parse_args(argv)
    if args.check:
        old = stale(json.loads(RESULT.read_text(encoding='utf-8')) if RESULT.exists() else {})
        print('HATA: kayıt bugünkü girdilere ait değil: ' + ', '.join(old) if old else 'Kayıt güncel.')
        return int(bool(old))
    rows, tried = {}, None
    with ThreadPoolExecutor(args.jobs) as pool:
        for size in args.sizes or list(budget.R_I):
            rows[size], check = measure_size(size, pool, probe=size == 'M')
            tried = check or tried
    data = {'durum': 'ÇİZİM HESABI: anten alınmadı, verim ve menzil ölçülmedi', 'girdi': inputs(), 'olcut_mm': RULE, 'antenler': ANTENNAS,
            'ozet': summary(rows), 'sinama': tried, 'bedenler': rows}
    print(json.dumps({'ozet': data['ozet'], 'sinama': tried}, ensure_ascii=False, indent=1))
    if not args.sizes:
        FOLDER.mkdir(exist_ok=True)
        RESULT.write_text(json.dumps(data, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    return 0


if __name__ == '__main__':
    sys.exit(main())
