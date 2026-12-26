#!/usr/bin/env python3
"""Kamera FPC'sinin v84 gövdesindeki yolu: kıvrımlar, boy, çakışma ve J4 bacak eşlemesi.

Sorular: FPC modülden J4'e gerçekten gidebiliyor mu; J4'te açık temaslar karta mı, karttan uzağa mı
bakıyor; kameranın 1. bacağı hangi pede değiyor? Eşleme burada elle yazılmaz: modülün çıkış kenarındaki
çerçeve kıvrım kıvrım taşınır, J4'ün pedleri ayak izi dosyasından okunup karta yerleştirilir ve parmaklar
pedlerle koordinattan eşlenir. Gövde ölçüleri SCAD'den, J4'ün yeri placement-revA.json'dan gelir.

Koordinatlar SCAD ile aynı: X çevresel, Y önkol boyunca (elden yana +), Z yukarı. Kıvrım çizgileri X'e
paraleldir; kıvrım açısı +X ekseni çevresinde (kesitte Y sağa, Z yukarı iken saat yönünün tersine) artıdır.

  .tools/placement-python/bin/python scripts/hardware/v84_camera_flex.py            hesaplar; kamera-fpc.json ve kamera-fpc.svg yazar
  .tools/placement-python/bin/python scripts/hardware/v84_camera_flex.py --check    yazmaz, karşılaştırır
  ... --collide   7 bedende çakışma hacmini OpenSCAD ile ölçer (openscad PATH'te olmalı) ve kayda ekler

Bu bir çizim hesabıdır. FPC üretilmedi, hiçbir şey ölçülmedi; modülün temas yüzü ve bacak sırası bizim
sipariş şartımızdır, satıcı onayı değildir.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import functools
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'scripts'), str(ROOT / 'scripts' / 'common'), str(ROOT / 'scripts' / 'hardware')]
os.environ.setdefault('KICAD9_SYMBOL_DIR', str(ROOT / 'hardware' / 'v10' / 'electrical' / 'libraries'))
import v84_electronics_budget as budget  # noqa: E402
from kicad_sexpr import children, parse  # noqa: E402

BASE = ROOT / 'hardware' / 'v12-hissedilmez'
RESULT = BASE / 'kamera-fpc.json'
DRAWING = BASE / 'kamera-fpc.svg'
FOOTPRINT = BASE / 'kicad' / 'footprints' / 'RehberMolex.pretty' / 'Molex_5034802400_REVIEW.kicad_mod'

PINS, PITCH = 24, 0.5
# Molex SD-503480-001 rev J (depoda: molex-camera-candidate/sources): giriş derinliği 1,58; ağız, sinyal pedinin
# merkezinden 3,5 + 0,15 − 0,35 = 3,30 mm ileride. Temasların orta düzlemi A-A kesitinden ölçekle okundu.
INSERT, MOUTH_Y, SLOT_H = 1.58, 3.30, 0.475
STIFF_T, TAIL_W = 0.30, 12.5              # takviyeli uç kalınlığı ve genişliği (Molex önerisi 0,3 ± 0,05; 12,5 ± 0,05)
BEND_RATIO = 6.0                          # tek katman, montajda bir kez: iç yarıçap ≥ 6 × kalınlık (Minco kılavuzu s. 26, IPC önerisi diye verir)
NECK_W = 6.0                              # modülün genişliği kadar
DESIGN = {
    'kalinlik': 0.12,                     # varsayım: Molex'in önerdiği tek katman dizilim ≈ 0,12–0,14; satıcı vermeli
    'ic_yaricap': 0.72,                   # 6 × 0,12
    'arka_pay': 0.30,                     # FPC, modül arkasından 0,30 mm içeride (Seeed OV3660 çizimindeki takviye)
    'cikis_duz': 0.50,                    # varsayım: modül kenarında kıvrılmayan bölge
    'ek_aci': 24.0,                       # ilk kıvrım 180° + 24°
    'takviye': 3.0,                       # Molex: en az 3 mm
}
REFERENCE = 'hardware/v10/research/nrf9151-placement-refinement/sources/ov3660-module.pdf'


# ---------------------------------------------------------------- vektörler
def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def along(p, v, k):
    return [x + k * y for x, y in zip(p, v)]


def turn_x(v, degrees):
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return [v[0], c * v[1] - s * v[2], s * v[1] + c * v[2]]


# ---------------------------------------------------------------- SCAD'den modül ve kart
@functools.lru_cache(maxsize=None)
def scad():
    text = budget.SCAD.read_text(encoding='utf-8')
    v = budget.scad_vars(text)
    m = re.search(r'module ccm\(\) cam_frame\((-?[\d.]+)\) translate\(\[(-?[\d.]+), (-?[\d.]+), (-?[\d.]+)\]\) cube\(\[([\d.]+), ([\d.]+), ([\d.]+)\]\);', text)
    ax, _, _, back, w, h, depth = (float(x) for x in m.groups())
    tilt = math.radians(v['CAM_TILT'])
    return {'tilt': tilt, 'origin': v['CAM_O'], 'back': -(ax + back), 'module': (w, h, depth),
            'axis': [0.0, math.sin(tilt), math.cos(tilt)], 'down': [0.0, math.cos(tilt), -math.sin(tilt)], 'floor': v['FLOOR']}


@functools.lru_cache(maxsize=None)
def geometry():
    return budget.geometry()


def module_point(s, d):
    """(y, z): modül yüzünde s (aşağı-ele doğru), arka yüzden lense doğru d."""
    m = scad()
    p = along(along(m['origin'], m['axis'], d - m['back']), m['down'], s)
    return p[1], p[2]


# ---------------------------------------------------------------- FPC çerçevesi
def exit_pose(lens, heading, contacts='arka', pin1='sag', p=(0.0, 0.0, 0.0)):
    """Modülden çıkış. contacts: açık temaslar lensin arkasında ('arka') ya da lens yüzünde ('lens').
    pin1: temas yüzüne, uç aşağı bakacak biçimde bakılınca 1. bacağın yeri ('sag': Seeed OV3660 çizimi)."""
    back = [-c for c in lens]
    face = back if contacts == 'arka' else list(lens)
    rise = cross(heading, face)                                   # bacak numarasının arttığı yön (1. bacak sağdaysa)
    return {'p': list(p), 'h': list(heading), 'n': back, 'c': face, 'a': rise if pin1 == 'sag' else [-c for c in rise]}


def module_exit(edge, **order):
    """edge: 'ust' = tavana ve dirseğe bakan kenar, 'alt' = tabana ve ele bakan kenar."""
    m = scad()
    s = m['module'][1] / 2
    down = m['down'] if edge == 'alt' else [-c for c in m['down']]
    y, z = module_point(s if edge == 'alt' else -s, DESIGN['arka_pay'] + DESIGN['kalinlik'] / 2)
    return exit_pose(m['axis'], down, p=(0.0, y, z), **order)


def walk(pose, steps, fine=6.0):
    """Orta çizgi boyunca çerçeveler. Adımlar: ('duz', boy), ('kivrim', derece, yarıçap), ('kay', x). fine: örnek aralığı (derece)."""
    now = {k: list(v) for k, v in pose.items()}
    out = [dict(now, turned=0.0, wide=False)]
    turned, wide = 0.0, False
    for kind, amount, *radius in steps:
        if kind == 'kay':
            now['p'], wide = [now['p'][0] + amount, *now['p'][1:]], True      # boyun burada 12,5 mm'lik uca açılır
        elif kind == 'duz':
            n = max(1, math.ceil(abs(amount) / (fine / 60.0)))
            for _ in range(n):
                now = dict(now, p=along(now['p'], now['h'], amount / n))
                out.append(dict(now, turned=turned, wide=wide))
            continue
        else:
            sign = math.copysign(1.0, amount)
            n = max(1, math.ceil(abs(amount) / fine))
            normal = cross([1.0, 0.0, 0.0], now['h'])
            centre, arm = along(now['p'], normal, sign * radius[0]), [-sign * radius[0] * c for c in normal]
            start = now
            for i in range(1, n + 1):
                a = amount * i / n
                now = {k: turn_x(start[k], a) for k in ('h', 'n', 'c', 'a')}
                now['p'] = [c + d for c, d in zip(centre, turn_x(arm, a))]
                out.append(dict(now, turned=turned + a, wide=wide))
            turned += amount
            continue
        out.append(dict(now, turned=turned, wide=wide))
    return out


def follow(pose, steps):
    return walk(pose, steps, 360.0)[-1]


# ---------------------------------------------------------------- J4
@functools.lru_cache(maxsize=None)
def footprint_pads():
    pads = {}
    for pad in children(parse(FOOTPRINT.read_text(encoding='utf-8')), 'pad'):
        if str(pad[1]).isdigit():
            at = children(pad, 'at')[0]
            pads[int(pad[1])] = (float(at[1]), float(at[2]))
    return pads


def connector(face, mouth, x, row_y):
    """J4 kartta. face: 'F' üst, 'B' alt. mouth: FPC ağzının baktığı yön. (x, row_y): ped sırasının ortası.

    KiCad ayak izi parçaya bakan gözle çizilir: x sağa, y aşağı; bu ayak izinde ağız +y'dedir."""
    view = [0.0, 0.0, -1.0 if face == 'F' else 1.0]               # parçaya bakış yönü; kart bu yönün ilerisindedir
    right = cross(view, [-c for c in mouth])
    pads = {n: [x + px * right[0] + py * mouth[0], row_y + px * right[1] + py * mouth[1]] for n, (px, py) in footprint_pads().items()}
    return {'pedler': pads, 'agiz': list(mouth), 'kart': view, 'x': x, 'agiz_y': row_y + MOUTH_Y * mouth[1]}


@functools.lru_cache(maxsize=None)
def board_connector():
    """placement-revA.json'daki J4; avlu, ayak izinin avlusuna iki yandan 0,045 mm paylıdır."""
    row = next(r for r in json.loads(budget.PLACEMENT.read_text(encoding='utf-8'))['parcalar'] if r['ref'] == 'J4')
    size = next(q for q in budget.PARTS if q['ref'] == 'J4')
    court = next(r for r in children(parse(FOOTPRINT.read_text(encoding='utf-8')), 'fp_rect') if children(r, 'layer')[0][1] == 'F.CrtYd')
    y0, y1 = (float(children(court, k)[0][2]) for k in ('start', 'end'))
    pad = (size['h'] - (y1 - y0)) / 2
    if row['dondu'] or row['yuz'] != 'B':
        raise ValueError('J4 bu yerleşimde beklenen yüzde ya da yönde değil')
    if row['agiz'] == '+y':
        return connector('B', [0.0, 1.0, 0.0], row['x'] + size['w'] / 2, row['y'] + pad - y0)
    return connector('B', [0.0, -1.0, 0.0], row['x'] + size['w'] / 2, row['y'] + pad + y1)


def mate(end, conn):
    """FPC ucu konnektöre girince: temas yüzü, ped → kamera bacağı eşlemesi ve 1. bacağın yeri."""
    if dot(end['h'], conn['agiz']) > -0.9999:
        raise ValueError('FPC, konnektörün ağzına dik girmiyor')
    side = dot(end['c'], conn['kart'])
    if abs(side) < 0.9999:
        raise ValueError('FPC ucu karta paralel değil')
    tip = {n: end['p'][0] + (n - (PINS + 1) / 2) * PITCH * end['a'][0] for n in range(1, PINS + 1)}
    pairs = {}
    for pad, (x, _) in sorted(conn['pedler'].items()):
        cam = min(tip, key=lambda n: abs(tip[n] - x))
        if abs(tip[cam] - x) > 0.1 or cam in pairs.values():
            raise ValueError('FPC parmakları pedlerin karşısına gelmiyor')
        pairs[pad] = cam
    return {'temas': 'karta' if side > 0 else 'karttan_uzaga', 'ped_kamera': pairs, 'bacak1_x': round(tip[1], 3)}


# ---------------------------------------------------------------- tasarım yolu
def slot_z():
    """Uçta FPC'nin orta düzlemi: 0,30 mm'lik takviyeli ucun temas yüzünde (karttan uzak) durur."""
    return geometry()['pcb']['z0'] - SLOT_H - (STIFF_T - DESIGN['kalinlik']) / 2


def tail_start(conn):
    """Takviyenin modül tarafındaki ucu (y)."""
    return conn['agiz_y'] - INSERT + DESIGN['takviye']


def route(inner, thick, straight, extra, conn, back=None):
    """İki kıvrımlı yol: çıkış, 180° + extra geri kıvrım, düz, karşı yöne kıvrım, takviyeli uç. Olmuyorsa None."""
    r = inner + thick / 2
    pose = module_exit('ust')
    if back is not None:
        m = scad()
        y, z = module_point(-m['module'][1] / 2, back + thick / 2)
        pose['p'] = [0.0, y, z]
    tilt = math.degrees(scad()['tilt'])
    first = [('duz', straight), ('kivrim', 180.0 + extra, r)]
    second = ('kivrim', -(180.0 - tilt + extra), r)
    probe = follow(pose, first + [second])
    fall = follow(pose, first)['h'][2]
    if fall > -0.05:
        return None
    middle = (slot_z() - probe['p'][2]) / fall
    if middle < 0:
        return None
    steps = first + [('duz', middle), ('kay', conn['x']), second]
    rest = follow(pose, steps)['p'][1] - (conn['agiz_y'] - INSERT)
    if rest < DESIGN['takviye']:
        return None
    return pose, steps + [('duz', rest)]


@functools.lru_cache(maxsize=None)
def design():
    d = DESIGN
    return route(d['ic_yaricap'], d['kalinlik'], d['cikis_duz'], d['ek_aci'], board_connector())


def design_steps():
    return list(design()[1])


def design_end():
    return follow(*design())


def points(pose, steps, thick, conn, fine=6.0):
    """[(y, z, x0, x1, yarı kalınlık, dönülen açı)]: J4'ün ağzına kadar."""
    out, board = [], geometry()['pcb']
    for q in walk(pose, steps, fine):
        stiff = q['p'][1] < tail_start(conn) + 1e-6 and q['p'][2] < board['z0']
        if stiff and q['p'][1] < conn['agiz_y']:
            continue
        half = (TAIL_W if q['wide'] else NECK_W) / 2
        out.append((q['p'][1], q['p'][2] + ((STIFF_T - thick) / 2 if stiff else 0.0), q['p'][0] - half, q['p'][0] + half,
                    (STIFF_T if stiff else thick) / 2, q['turned']))
    return out


def design_points():
    return points(*design(), DESIGN['kalinlik'], board_connector())


# ---------------------------------------------------------------- aralık
def obstacles(placement=None, modem_y1=None):
    """[(ad, x0, y0, z0, x1, y1, z1)]: kart, titreşim motoru ve (verilirse) yerleşimdeki parçalar; J4 hariç."""
    g = geometry()
    p = g['pcb']
    top, bottom = p['z0'] + p['t'], p['z0']
    out = [('kart', -p['x'], p['y0'], bottom, p['x'], p['y1'], top)]
    lx, ly, ld, lh = g['lra']
    out.append(('M1', lx - ld / 2, ly - ld / 2, top, lx + ld / 2, ly + ld / 2, top + 1.04 + lh))        # SCAD'deki yüksekliğiyle
    if modem_y1 is not None:
        x, y, w = g['sip'][:3]
        out.append(('U12', x, y, top, x + w, modem_y1, top + g['sip'][4]))
    if placement:
        want = {q['ref']: q for q in budget.PARTS}
        rows = [(ref, face, rect, want[ref.split('.')[0]]['z']) for ref, face, rect in budget.fixed_rects(g, 'A') if ref.split('.')[0] not in ('M1', 'J1')]
        for r in placement['parcalar']:
            q = want[r['ref'].split('#')[0]]
            w, h = (q['h'], q['w']) if r['dondu'] else (q['w'], q['h'])
            if r['ref'] != 'J4':
                rows.append((r['ref'], r['yuz'], (r['x'], r['y'], r['x'] + w, r['y'] + h), q['z']))
        for ref, face, (x0, y0, x1, y1), z in rows:
            out.append((ref, x0, y0, top if face == 'F' else bottom - z, x1, y1, top + z if face == 'F' else bottom))
    return out


def gap(y, z, y0, z0, y1, z1):
    dy, dz = max(y0 - y, 0.0, y - y1), max(z0 - z, 0.0, z - z1)
    return math.hypot(dy, dz) if dy or dz else -min(y - y0, y1 - y, z - z0, z1 - z)


def clearances(pts, solids):
    """Ad → en dar aralık. Kesitte (x sabit) hesaplanır: kıvrım çizgileri X'e paralel olduğu için yeterlidir."""
    m = scad()
    g = geometry()
    _, height, depth = m['module']
    out = {}

    def keep(name, value):
        out[name] = min(out.get(name, math.inf), value)
    for y, z, x0, x1, half, turned in pts:
        for name, ax, ay, az, bx, by, bz in solids:
            if ax < x1 and bx > x0:
                keep(name, gap(y, z, ay, az, by, bz) - half)
        keep('taban', z - m['floor'] - half)
        keep('tavan', min(budget.ceiling_z(g, x, min(y, g['body_l'] - g['wall'])) for x in (x0, x1)) - z - half)
        if turned >= 90.0:                                        # çıkışta FPC zaten modüle bağlıdır
            v = [0.0, y - m['origin'][1], z - m['origin'][2]]
            keep('modül', gap(dot(v, m['down']), dot(v, m['axis']) + m['back'], -height / 2, 0.0, height / 2, depth) - half)
    return out


def clearance(pts, solids):
    return min(clearances(pts, solids).values())


@functools.lru_cache(maxsize=None)
def best_clearance(inner, thick, modem_y1=None):
    """Bu iç yarıçap ve kalınlıkla, kart kenarında hiç parça yokken bulunabilen en geniş aralık (mm). Kaba ızgara: sonuç ±0,02 mm."""
    conn, solids, best = board_connector(), obstacles(modem_y1=modem_y1), -math.inf
    for back in (0.0, DESIGN['arka_pay']):
        for straight in (0.3, 0.5, 0.8):
            for extra in range(4, 57, 4):
                found = route(inner, thick, straight, float(extra), conn, back)
                if found:
                    best = max(best, clearance(points(*found, thick, conn, 12.0), solids))
    return best


def routes():
    """Çıkış kenarı ve konnektör ağzı seçenekleri; sığmayanlarda eksik kalan yükseklik (mm)."""
    m, d, g = scad(), DESIGN, geometry()['pcb']
    r = d['ic_yaricap'] + d['kalinlik'] / 2
    room = g['z0'] - m['floor'] - 2 * budget.CLEAR_Z - d['kalinlik']      # kart altı ile taban arasında orta çizginin gezebileceği yükseklik
    z = module_exit('alt')['p'][2]
    below = z - r * (1 + math.cos(m['tilt'])) - d['kalinlik'] / 2 - budget.CLEAR_Z - m['floor']
    turn = 'FPC J4’ün altından geçip 180° dönmeli; kart altı ile taban arası 1,6 mm, dönüş ise iki yarıçap ister'
    return [
        {'cikis': 'ust', 'agiz': '+y', 'sigar': True, 'neden': ''},
        {'cikis': 'alt', 'agiz': '+y', 'sigar': False, 'eksik_mm': round(below, 2), 'neden': 'modülün alt kenarı tabana değiyor; kıvrım tabanın içine iner'},
        {'cikis': 'ust', 'agiz': '-y', 'sigar': False, 'eksik_mm': round(room - 2 * r, 2), 'neden': turn},
        {'cikis': 'alt', 'agiz': '-y', 'sigar': False, 'eksik_mm': round(room - 2 * r, 2), 'neden': turn},
    ]


def last_ok(gap_at):
    """0'dan başlayarak aralık kuralını sağlayan son adım; tasarımın kendisi (0) sağlamıyorsa hata."""
    k = 0
    if gap_at(0) < budget.CLEAR_Z:
        raise ValueError('tasarım yolu aralık kuralını sağlamıyor')
    while gap_at(k + 1) >= budget.CLEAR_Z:
        k += 1
    return k


# ---------------------------------------------------------------- sonuç
@functools.lru_cache(maxsize=None)
def compute():
    d, conn = DESIGN, board_connector()
    pose, steps = design()
    placement = json.loads(budget.PLACEMENT.read_text(encoding='utf-8'))
    near = clearances(design_points(), obstacles(placement))
    worst = min(near.values())
    got = mate(follow(pose, steps), conn)
    lengths = [s[1] if s[0] == 'duz' else math.radians(abs(s[1])) * s[2] for s in steps if s[0] != 'kay']
    largest = last_ok(lambda k: best_clearance(round(d['ic_yaricap'] + k / 50, 2), d['kalinlik'])) / 50 + d['ic_yaricap']
    thickest = last_ok(lambda k: best_clearance(round(BEND_RATIO * (d['kalinlik'] + k / 200), 3), round(d['kalinlik'] + k / 200, 3))) / 200 + d['kalinlik']
    g = geometry()
    modem_end = g['sip'][1] + g['sip'][3]
    back_off = next((k / 5 for k in range(1, 30) if best_clearance(d['ic_yaricap'], d['kalinlik'], round(modem_end - k / 5, 3)) >= budget.CLEAR_Z), None)
    data = {
        'durum': 'ÇİZİM HESABI; FPC üretilmedi, hiçbir değer ölçülmedi. Temas yüzü ve bacak sırası sipariş şartıdır, satıcı onayı değildir',
        'kaynaklar': {
            'govde': str(budget.SCAD.relative_to(ROOT)), 'yerlesim': budget.PLACEMENT.name,
            'konnektor': 'Molex SD-503480-001 rev J: hardware/v10/research/molex-camera-candidate/sources/molex-series-mirror.pdf',
            'modul_ornegi': f'{REFERENCE} (Seeed OV3660, 24 bacak; bizim modülümüz değil)',
            'kivrim_kurali': 'Minco Flex Circuits Design Guide (2019) s. 26: tek katman, sabit kıvrım en az 6 × kalınlık (IPC önerisi olarak verilir). '
                             'FPC üreticisinin kendi sınırı yok',
            'kalinlik': 'varsayım: tek katman 0,12 mm; satıcı vermedi',
            'cikis_duz': 'varsayım: modül kenarında 0,5 mm kıvrılmayan bölge',
        },
        'siparis_sarti': {'cikis_kenari': 'modülün tavana bakan kenarı', 'acik_temaslar': 'lensin arkasındaki yüzde',
                          'bacak_1': 'temas yüzüne bakılıp uç aşağı tutulunca sağda', 'katman': 'tek'},
        'yol': {
            'kalinlik_mm': d['kalinlik'], 'ic_yaricap_mm': d['ic_yaricap'],
            'adimlar': [[s[0], *(round(v, 3) for v in s[1:])] for s in steps],
            'kenardan_uca_boy_mm': round(sum(lengths), 2), 'boyun_genisligi_mm': NECK_W, 'uc_genisligi_mm': TAIL_W,
            'ucun_yana_kaymasi_mm': round(conn['x'], 3), 'takviye_mm': d['takviye'],
            'takviye_ile_kivrim_arasi_mm': round(lengths[-1] - d['takviye'], 2),
            'araliklar_mm': {k: round(v, 2) for k, v in sorted(near.items(), key=lambda kv: kv[1])[:6]},
            'en_dar_aralik_mm': round(worst, 3), 'sonuc': 'SIĞIYOR' if worst >= budget.CLEAR_Z else 'SIĞMIYOR',
        },
        'j4': {**got, 'ped_kamera': {str(k): v for k, v in got['ped_kamera'].items()},
               'bacak1': f"ped {next(k for k, v in got['ped_kamera'].items() if v == 1)}, x = {got['bacak1_x']:+.2f} mm (STOP tuşu tarafı)" if got['bacak1_x'] < 0
               else f"ped {next(k for k, v in got['ped_kamera'].items() if v == 1)}, x = {got['bacak1_x']:+.2f} mm (READ tuşu tarafı)"},
        'yollar': routes(),
        'sinirlar': {
            'en_buyuk_ic_yaricap_mm': round(largest, 2), 'kurala_uyan_en_buyuk_kalinlik_mm': round(thickest, 3),
            'rev_b_nrf9151_ile_aralik_mm': round(best_clearance(d['ic_yaricap'], d['kalinlik'], modem_end), 2),
            'rev_b_nrf9151_geri_cekilmeli_mm': back_off,
        },
    }
    return json.loads(json.dumps(data, ensure_ascii=False))


# ---------------------------------------------------------------- çakışma hacmi (OpenSCAD)
def ribbon(pts, half):
    """Orta çizgiden şerit kesiti: [(y, z)]."""
    left, right = [], []
    for i, (y, z) in enumerate(pts):
        a, b = pts[max(i - 1, 0)], pts[min(i + 1, len(pts) - 1)]
        n = math.hypot(b[0] - a[0], b[1] - a[1])
        ny, nz = -(b[1] - a[1]) / n, (b[0] - a[0]) / n
        left.append((y + half * ny, z + half * nz))
        right.append((y - half * ny, z - half * nz))
    return left + right[::-1]


def solid(pts, grow=0.0):
    """points() çıktısından SCAD gövdesi; boyun, geniş kısım ve takviye ayrı prizmalardır."""
    groups = []
    for y, z, x0, x1, half, _ in pts:
        key = (round(x0, 4), round(x1, 4), half)
        if not groups or groups[-1][0] != key:
            groups.append((key, [groups[-1][1][-1]] if groups and groups[-1][0][2] == half else []))
        if not groups[-1][1] or math.dist(groups[-1][1][-1], (y, z)) > 1e-6:
            groups[-1][1].append((y, z))
    out = []
    for (x0, x1, half), line in groups:
        if len(line) > 1:
            poly = ', '.join(f'[{y:.4f}, {z:.4f}]' for y, z in ribbon(line, half + grow))
            out.append(f'translate([{x0 - grow:.4f}, 0, 0]) rotate([90, 0, 90]) linear_extrude({x1 - x0 + 2 * grow:.4f}) polygon([{poly}]);')
    return 'union() {\n' + '\n'.join(out) + '\n}'


def boxes(solids):
    return 'union() {\n' + '\n'.join(f'translate([{a:.4f}, {b:.4f}, {c:.4f}]) cube([{d - a:.4f}, {e - b:.4f}, {f - c:.4f}]);'
                                     for _, a, b, c, d, e, f in solids) + '\n}'


BODY = ('rigid_shell(); cells(); key_stacks(); key_caps(); mic_boots(); mic_membranes(); window_part(); led_pkg(); led_diffuser_part(); '
        'shutter_part(0); shutter_part(1); speaker_body(); island_part(0); island_part(1); ppg_seal(); vent_membrane(); key_skins(); seam_psa(); charge_springs(); discs();')


def old_placement(placement):
    """21 Aralık yerleşiminde kıvrımın yerinde duran iki parça."""
    data = json.loads(json.dumps(placement))
    for ref, x, y in (('C600', -4.1, 23.4), ('J2-J3#2', -0.2, 23.2)):
        next(r for r in data['parcalar'] if r['ref'] == ref).update(yuz='F', dondu=False, x=x, y=y)
    return data


def lower_exit_points():
    r = DESIGN['ic_yaricap'] + DESIGN['kalinlik'] / 2
    pose = module_exit('alt')
    return [(q['p'][1], q['p'][2], -NECK_W / 2, NECK_W / 2, DESIGN['kalinlik'] / 2, q['turned'])
            for q in walk(pose, [('kivrim', -(180.0 - math.degrees(scad()['tilt'])), r)])]


def digest():
    placement = json.loads(budget.PLACEMENT.read_text(encoding='utf-8'))
    text = '\n'.join([budget.SCAD.read_text(encoding='utf-8'), solid(design_points()), boxes(obstacles(placement)), BODY, solid(lower_exit_points()),
                      boxes(obstacles(old_placement(placement)))])
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def volume(size, first, second):
    """İki SCAD gövdesinin kesişim hacmi, mm³."""
    import trimesh
    with tempfile.TemporaryDirectory() as tmp:
        source, target = Path(tmp) / 'a.scad', Path(tmp) / 'a.stl'
        source.write_text(f'include <{budget.SCAD}>\nintersection() {{\n{first}\nunion() {{ {second} }}\n}}\n', encoding='utf-8')
        done = subprocess.run(['openscad', '-D', 'part="none"', '-D', f'size="{size}"', '-o', str(target), str(source)], capture_output=True, text=True)
        if 'Current top level object is empty' in done.stderr:
            return 0.0
        if done.returncode or 'WARNING' in done.stderr or 'ERROR' in done.stderr:
            raise RuntimeError(done.stderr[-2000:])
        return float(abs(trimesh.load(target).volume))


def collide():
    placement = json.loads(budget.PLACEMENT.read_text(encoding='utf-8'))
    pts, near = design_points(), obstacles(placement)
    out = {'yontem': 'OpenSCAD kesişimi; aralıkla: FPC her yandan 0,2 mm kalınlaştırıldı (modül hariç)', 'girdi_sha256': digest(), 'bedenler': {}, 'denetim': {}}
    with ThreadPoolExecutor(4) as pool:
        plain = {s: pool.submit(volume, s, solid(pts), f'{BODY} ccm(); {boxes(near)}') for s in budget.R_I}
        grown = {s: pool.submit(volume, s, solid(pts, budget.CLEAR_Z - 0.001), f'{BODY} {boxes(near)}') for s in budget.R_I}
        for s in budget.R_I:
            out['bedenler'][s] = {'cakisma_mm3': round(plain[s].result(), 3), 'aralikla_cakisma_mm3': round(grown[s].result(), 3)}
            print(s, out['bedenler'][s], flush=True)
    out['denetim'] = {'eski_yerlesim_mm3': round(volume('M', solid(pts), boxes(obstacles(old_placement(placement)))), 3),
                      'alt_kenardan_cikis_mm3': round(volume('M', solid(lower_exit_points()), 'rigid_shell();'), 3)}
    print(out['denetim'])
    return out


def with_volumes(data):
    """Hesaba, kayıttaki çakışma ölçümünü ekler."""
    saved = json.loads(RESULT.read_text(encoding='utf-8')) if RESULT.exists() else {}
    return {**data, 'cakisma': saved.get('cakisma')}


# ---------------------------------------------------------------- çizim
INK, GREY, FLEX, GOLD, RED = '#1d2433', '#6b7280', '#d9730d', '#b8860b', '#b42318'


def tr(value, digits=2):
    return f'{value:.{digits}f}'.rstrip('0').rstrip('.').replace('.', ',') if digits else f'{value:.0f}'


class Sheet:
    def __init__(self):
        self.out = []

    def line(self, pts, color=INK, width=1.5, dash='', fill='none', close=False, opacity=1.0):
        d = 'M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in pts) + (' Z' if close else '')
        self.out.append(f'<path d="{d}" fill="{fill}" fill-opacity="{opacity:g}" stroke="{color}" stroke-width="{width:g}"'
                        + (f' stroke-dasharray="{dash}"' if dash else '') + '/>')

    def text(self, x, y, words, size=13, color=INK, anchor='start', bold=False, halo=True):
        for i, row in enumerate(words.split('\n')):
            row = row.replace('&', '&amp;').replace('<', '&lt;').replace('   ', '\u2003')
            self.out.append(f'<text x="{x:.1f}" y="{y + i * size * 1.3:.1f}" font-size="{size}" fill="{color}" text-anchor="{anchor}"'
                            + (' font-weight="700"' if bold else '') + (' class="halo"' if halo else '') + f'>{row}</text>')

    def dim(self, a, b, label, off=(0, 0), color=GREY, anchor='middle'):
        """Ölçü çizgisi: iki uçta küçük çentik, ortada yazı."""
        n = math.dist(a, b)
        nx, ny = -(b[1] - a[1]) / n * 4, (b[0] - a[0]) / n * 4
        self.line([a, b], color, 1)
        for q in (a, b):
            self.line([(q[0] - nx, q[1] - ny), (q[0] + nx, q[1] + ny)], color, 1)
        self.text((a[0] + b[0]) / 2 + off[0], (a[1] + b[1]) / 2 + off[1], label, 12, color, anchor)

    def note(self, tip, at, words, color=INK, anchor='start'):
        self.line([tip, (at[0], at[1] - 4)], color, 0.8)
        self.text(at[0] + (3 if anchor == 'start' else -3), at[1], words, 12, color, anchor)

    def arrow(self, a, b, color=INK, width=1.6):
        self.line([a, b], color, width)
        n = math.dist(a, b)
        ux, uy = (b[0] - a[0]) / n, (b[1] - a[1]) / n
        self.line([b, (b[0] - 9 * ux + 4 * uy, b[1] - 9 * uy - 4 * ux), (b[0] - 9 * ux - 4 * uy, b[1] - 9 * uy + 4 * ux)], color, 1, fill=color, close=True)


def strip(sheet, at, pts, half, color, opacity=1.0):
    sheet.line([at(y, z) for y, z in ribbon(pts, half)], color, 0.6, fill=color, close=True, opacity=opacity)


def draw_section(s, data, at):
    g, m, conn = geometry(), scad(), board_connector()
    board, top = g['pcb'], g['pcb']['z0'] + g['pcb']['t']
    inner = m['back'] - 1.6                                       # burun yüzünün iç düzlemi (SCAD cam_frame(-1.6))
    ys = [19.5 + 0.1 * i for i in range(200)]
    roof = [(y, budget.ceiling_z(g, 0.0, y)) for y in ys if y < g['body_l'] - g['wall']]
    face = [module_point(-8 + 0.05 * i, inner) for i in range(400)]
    end_wall = g['body_l'] - g['wall']
    face = [q for q in face if q[0] <= end_wall and m['floor'] <= q[1] <= budget.ceiling_z(g, 0.0, q[0])]
    s.line([at(*q) for q in [(19.5, m['floor']), (end_wall, m['floor'])] + face[::-1] + [q for q in roof if q[0] < face[0][0]][::-1]], GREY, 2, fill='#f5f6f8')
    s.line([at(y, z) for y, z in ((19.5, board['z0']), (board['y1'], board['z0']), (board['y1'], top), (19.5, top))], '#2f6f4f', 1, fill='#bfe0cd')
    x0, y0, x1, y1 = budget.FPC_ZONE
    s.line([at(y0, top), at(y1, top), at(y1, top + 0.75), at(y0, top + 0.75)], RED, 1, '4 3', '#fde8e6', True)
    lx, ly, ld, lh = g['lra']
    s.line([at(19.5, top + 1.04), at(ly + ld / 2, top + 1.04), at(ly + ld / 2, top + 1.04 + lh), at(19.5, top + 1.04 + lh)], GREY, 1, '4 3')
    s.text(*[a + b for a, b in zip(at(19.6, top + 1.9), (0, 0))], 'titreşim motoru', 12, GREY)
    mouth = conn['agiz_y']
    s.line([at(y, z) for y, z in ((mouth - 3.6, board['z0']), (mouth, board['z0']), (mouth, board['z0'] - 1.0), (mouth - 3.6, board['z0'] - 1.0))], INK, 1.2, fill='#d7dae0', close=True)
    w, h, depth = m['module']
    s.line([at(*module_point(a, b)) for a, b in ((-h / 2, 0), (h / 2, 0), (h / 2, depth), (-h / 2, depth))], '#27477a', 1.5, fill='#cfdcf2', close=True)
    s.line([at(*module_point(a, b)) for a, b in ((-2.8, inner - 0.7), (2.8, inner - 0.7), (2.8, inner), (-2.8, inner))], '#4b8bb8', 1, fill='#dff1fb', close=True)
    s.arrow(at(*module_point(0, depth - 1.2)), at(*module_point(0, depth + 2.2)), '#27477a')
    s.text(*[a + b for a, b in zip(at(*module_point(0, depth + 2.2)), (6, 2))], 'lens', 12, '#27477a')
    x, y = at(*module_point(0.2, 2.0))
    s.text(x, y, 'kamera modülü\n6 × 6 × 4,4', 12, '#27477a', 'middle')
    pose, steps = design()
    path = walk(pose, steps)
    half = DESIGN['kalinlik'] / 2
    line = [(q['p'][1], q['p'][2]) for q in path]
    strip(s, at, line, half, FLEX)
    tail = [q for q in path if q['p'][1] <= tail_start(conn) + 1e-6 and q['p'][2] < board['z0']]
    back = tail[-1]['p'][2] + STIFF_T / 2                         # takviye, FPC'nin karta bakan yüzünde
    strip(s, at, [(tail_start(conn), back), (tail[-1]['p'][1], back)], (STIFF_T - DESIGN['kalinlik']) / 2, '#8a5a2b', 0.8)
    end = tail[-1]['p'][1]
    s.line([at(end, tail[-1]['p'][2] - half - 0.03), at(end + 2.0, tail[-1]['p'][2] - half - 0.03)], GOLD, 4)
    zt = tail[-1]['p'][2]
    s.note(at(end + 1.9, zt - 0.1), at(22.2, 0.35), 'açık temaslar tabana bakar (karttan uzağa)', GOLD, 'start')
    s.text(*at(mouth - 3.5, 1.75), 'J4', 13, INK, bold=True)
    s.text(*at(19.6, board['z0'] + 0.25), 'kart 0,8', 12, '#2f6f4f')
    s.text(*[a + b for a, b in zip(at(y0, top + 0.75), (0, -6))], 'parçasız bölge', 12, RED)
    arc1 = follow(pose, steps[:1])['p']
    r = steps[1][2]
    c1 = along(arc1, [-c for c in m['axis']], r)
    s.note(at(c1[1], c1[2]), at(24.2, 7.4), f"1. kıvrım {tr(steps[1][1], 0)}°, iç R {tr(DESIGN['ic_yaricap'])}\n(temas yüzü içte)", FLEX, 'end')
    before = follow(pose, steps[:4])
    normal = cross([1.0, 0.0, 0.0], before['h'])
    c2 = along(before['p'], normal, -steps[4][2])
    s.note(at(c2[1], c2[2]), at(30.4, 2.6), f"2. kıvrım {tr(-steps[4][1], 0)}°, iç R {tr(DESIGN['ic_yaricap'])}\n(temas yüzü dışta)", FLEX)
    near = data['yol']['araliklar_mm']
    s.text(*at(25.92, 3.25), tr(near['kart']), 12, INK)
    s.text(*at(26.35, 4.2), tr(near['modül']), 12, INK)
    s.text(*at(33.9, 0.7), 'taban iç yüzü', 12, GREY, 'end')
    a, b = at(end, 0.0), at(mouth, 0.0)
    s.dim(a, b, f'giriş {tr(INSERT)}', (0, 16))
    s.dim(b, at(tail_start(conn), 0.0), f"{tr(DESIGN['takviye'] - INSERT)}", (0, 16))
    s.dim(at(tail_start(conn), 0.0), at(line[-1][0] + steps[5][1], 0.0), tr(data['yol']['takviye_ile_kivrim_arasi_mm']), (0, 16))


def draw_top(s, data, at):
    g, conn = geometry(), board_connector()
    b, m = g['pcb'], scad()
    s.line([at(y, x) for y, x in ((19.5, -b['x']), (b['y1'], -b['x']), (b['y1'], b['x']), (19.5, b['x']))], '#2f6f4f', 1.5, fill='#e3f2ea')
    x0, y0, x1, y1 = budget.FPC_ZONE
    s.line([at(y, x) for y, x in ((y0, x0), (y1, x0), (y1, x1), (y0, x1))], RED, 1, '4 3', '#fde8e6', True)
    corners = [module_point(a, d)[0] for a in (-3, 3) for d in (0, m['module'][2])]
    s.line([at(y, x) for y, x in ((min(corners), -3), (max(corners), -3), (max(corners), 3), (min(corners), 3))], '#27477a', 1.5, fill='#cfdcf2', close=True, opacity=0.55)
    pose, steps = design()
    path = walk(pose, steps)
    neck, wide = [q for q in path if not q['wide']], [q for q in path if q['wide']]
    lo = min(q['p'][1] for q in neck)
    hi = max(q['p'][1] for q in wide)
    tip = path[-1]['p'][1]
    s.line([at(y, x) for y, x in ((lo, -NECK_W / 2), (neck[-1]['p'][1], -NECK_W / 2), (neck[-1]['p'][1], NECK_W / 2), (lo, NECK_W / 2))], FLEX, 1.5, fill='#f6c89a', close=True, opacity=0.75)
    cx, half = conn['x'], TAIL_W / 2
    s.line([at(y, x) for y, x in ((tip, cx - half), (hi, cx - half), (hi, cx + half), (tip, cx + half))], FLEX, 1.5, '7 4', '#f6c89a', True, 0.35)
    mouth = conn['agiz_y']
    s.line([at(y, x) for y, x in ((mouth - 3.6, cx - 6.75), (mouth, cx - 6.75), (mouth, cx + 6.75), (mouth - 3.6, cx + 6.75))], INK, 1.3, '7 4', close=True)
    cam = {v: k for k, v in data['j4']['ped_kamera'].items()}
    for n, (x, y) in conn['pedler'].items():
        s.line([at(y - 0.35, x - 0.15), at(y + 0.35, x - 0.15), at(y + 0.35, x + 0.15), at(y - 0.35, x + 0.15)], INK, 0.6, fill=RED if n in (1, 24) else '#9aa1ad', close=True)
        if n in (1, 24):
            px, py = at(y - 0.55, x)
            s.text(px, py + 4, f"ped {n} = kamera {data['j4']['ped_kamera'][str(n)]}", 12, RED, 'end', True)
    assert int(cam[1]) in (1, 24)
    s.text(*[a + b for a, b in zip(at(mouth - 3.6, cx - 6.75), (0, -6))], 'J4 (kartın alt yüzünde)', 12, INK)
    s.text(*at(29.8, 0.15), 'modül', 13, '#27477a', 'middle')
    s.text(*[a + b for a, b in zip(at(19.5, -b['x']), (0, -8))], 'STOP tuşu tarafı (−x)', 12, GREY)
    s.text(*[a + b for a, b in zip(at(19.5, b['x']), (0, 18))], 'READ tuşu tarafı (+x)', 12, GREY)
    s.line([at(19.5, 0), at(33.4, 0)], '#27477a', 0.8, '12 4 2 4')
    s.line([at(19.5, cx), at(28.6, cx)], INK, 0.8, '12 4 2 4')
    s.dim(at(28.3, 0), at(28.3, cx), tr(cx, 3), (6, 4), INK, 'start')
    s.dim(at(33.2, -3), at(33.2, 3), '6', (6, -20), GREY, 'start')
    s.dim(at(28.0, cx - half), at(28.0, cx + half), '', (0, 0))
    s.text(*[a + b for a, b in zip(at(28.0, cx + half - 1.6), (6, 4))], 'uç 12,5', 12, GREY)
    s.dim(at(b['y1'], 7.95), at(hi, 7.95), tr(hi - b['y1']), (0, 16))
    s.text(*at(29.6, 6.0), 'kesik çizgi: kartın altında', 12, GREY)
    s.arrow(at(29.6, -7.6), at(32.4, -7.6), GREY)
    s.text(*at(32.6, -7.45), 'el', 12, GREY)
    s.text(*at(29.4, -7.45), 'dirsek', 12, GREY, 'end')


def draw_flat(s, data, at):
    """Düz açınım; temas yüzünden, uç aşağı bakar. at(x sağa, v uca doğru)."""
    d, (_, steps) = DESIGN, design()
    cx = -board_connector()['x']                                 # temas yüzünden bakınca +x sola düşer
    v = [0.0]
    for kind, amount, *radius in steps:
        if kind != 'kay':
            v.append(v[-1] + (amount if kind == 'duz' else math.radians(abs(amount)) * radius[0]))
    end, half, neck = v[-1], TAIL_W / 2, NECK_W / 2
    s.line([at(x, y) for x, y in ((-3, -6), (3, -6), (3, 0), (-3, 0))], '#27477a', 1.5, fill='#cfdcf2', close=True)
    s.text(*at(0, -3.4), 'modülün arkası\n(lens öbür yüzde)', 12, '#27477a', 'middle')
    s.line([at(x, y) for x, y in ((-neck, 0), (neck, 0), (neck, v[3]), (cx + half, v[3]), (cx + half, end), (cx - half, end), (cx - half, v[3]), (-neck, v[3]))],
           FLEX, 1.5, fill='#f9dcbf', close=True)
    for a, b, x0, x1, label in ((v[1], v[2], -neck, neck, f'1. kıvrım, 204°\niç R {tr(d["ic_yaricap"])}'), (v[3], v[4], cx - half, cx + half, f'2. kıvrım, 164°, iç R {tr(d["ic_yaricap"])}')):
        s.line([at(x, y) for x, y in ((x0, a), (x1, a), (x1, b), (x0, b))], FLEX, 0.8, '4 3', '#f0b27a', True, 0.7)
        s.text(*at((x0 + x1) / 2, (a + b) / 2 + 0.1), label, 12, INK, 'middle')
    s.line([at(cx - half, end - d['takviye']), at(cx + half, end - d['takviye'])], '#8a5a2b', 1.2, '6 3')
    for n in range(1, PINS + 1):
        x = cx + (PINS + 1 - 2 * n) / 2 * PITCH                   # 1. bacak sağda
        s.line([at(x - 0.175, end - 2.0), at(x + 0.175, end - 2.0), at(x + 0.175, end), at(x - 0.175, end)], GOLD, 0.4, fill=GOLD, close=True)
        if n in (1, 24):
            px, py = at(x, end)
            s.text(px, py + 16, str(n), 14, RED, 'middle', True)
    s.text(*[a + b for a, b in zip(at(cx, end), (0, 16))], 'açık temaslar (bu yüzde)', 12, GOLD, 'middle')
    right = at(max(neck, cx + half) + 1.0, 0)[0]
    marks = [(v[0], v[1], tr(v[1])), (v[1], v[2], tr(v[2] - v[1])), (v[2], v[3], tr(v[3] - v[2])), (v[3], v[4], tr(v[4] - v[3])),
             (v[4], end - d['takviye'], tr(end - d['takviye'] - v[4])), (end - d['takviye'], end, f"{tr(d['takviye'])} takviye")]
    for a, b, label in marks:
        s.dim((right, at(0, a)[1]), (right, at(0, b)[1]), label, (8, 4), GREY, 'start')
    left = at(cx - half - 0.6, 0)[0]
    s.dim((left, at(0, 0)[1]), (left, at(0, end)[1]), tr(data['yol']['kenardan_uca_boy_mm']), (-6, 0), INK, 'end')
    low = at(0, end)[1] + 34
    s.dim((at(cx - half, 0)[0], low), (at(cx + half, 0)[0], low), '12,5 ± 0,05', (0, 16))
    s.dim((at(cx, 0)[0], at(0, 0.0)[1] - 6.4 * 27), (at(0, 0)[0], at(0, 0.0)[1] - 6.4 * 27), tr(-cx, 3), (-20, 4), INK, 'end')
    s.line([(at(cx, 0)[0], at(0, 0)[1] - 6.6 * 27), at(cx, end)], INK, 0.7, '12 4 2 4')
    s.line([(at(0, 0)[0], at(0, 0)[1] - 6.6 * 27), at(0, v[3])], '#27477a', 0.7, '12 4 2 4')


def draw(data):
    s = Sheet()
    s.text(40, 34, 'Kamera FPC’si: v84 gövdesindeki yol ve J4 yönü (Rev A)', 20, bold=True, halo=False)
    s.text(40, 56, 'Ölçüler mm. Çizim hesabıdır; hiçbir şey üretilmedi ya da ölçülmedi. Temas yüzü ve bacak sırası sipariş şartıdır, satıcı onayı değildir.', 13, GREY, halo=False)
    s.text(40, 92, 'A. Kesit, x = 0 (bileğin ortası)', 15, bold=True, halo=False)
    draw_section(s, data, lambda y, z: (150 + (y - 19.5) * 50, 110 + (9.0 - z) * 50))
    s.text(40, 640, 'B. Üstten görünüş (A ile aynı ölçek ve hiza)', 15, bold=True, halo=False)
    draw_top(s, data, lambda y, x: (150 + (y - 19.5) * 50, 1100 + x * 50))
    s.text(920, 92, 'Sonuç', 15, bold=True, halo=False)
    p = data['yol']
    s.text(920, 116, '\n'.join([
        '• Açık temaslar karttan uzağa, tabana bakar.', '• Ped n = kamera n (ped 1: STOP tarafı).',
        f"• Boy {tr(p['kenardan_uca_boy_mm'])}; tek katman, en çok {tr(data['sinirlar']['kurala_uyan_en_buyuk_kalinlik_mm'])} kalın.",
        f"• En dar aralık {tr(p['en_dar_aralik_mm'])}: modülün arkası (kural 0,2).", '• Kart kenarında parçasız bölge gerekir.', '',
        'Varsayımlar', f"• FPC kalınlığı {tr(p['kalinlik_mm'])}.", '• İç yarıçap en az 6 × kalınlık', '   (genel kılavuz; FPC üreticisinden değil).',
        '• Modül kenarında 0,5 kıvrılmayan bölge.', '', 'Sığmayan yollar', '• Alt kenardan çıkış: kıvrım tabana girer.',
        '• J4 ağzı dirseğe bakarsa: kartın altında', '   180° dönüşe yer yok.', '• Rev B: nRF9151 bu geçidi kapatır.']), 13, halo=False)
    s.text(920, 640, 'C. Düz açınım, temas yüzünden', 15, bold=True, halo=False)
    draw_flat(s, data, lambda x, v: (1095 + x * 27, 850 + v * 27))
    body = '\n'.join(s.out)
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1340 1560" width="1340" height="1560" font-family="Arial, Helvetica, sans-serif">\n'
            '<style>.halo{paint-order:stroke;stroke:#ffffff;stroke-width:3px;stroke-linejoin:round}</style>\n'
            f'<rect width="1340" height="1560" fill="#ffffff"/>\n{body}\n</svg>\n')


def main(argv=None):
    ap = argparse.ArgumentParser(description='Kamera FPC yolu ve J4 eşlemesi')
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--collide', action='store_true')
    args = ap.parse_args(argv)
    data = compute()
    path, j4 = data['yol'], data['j4']
    print(f"YOL {path['sonuc']}: boy {path['kenardan_uca_boy_mm']} mm, iç yarıçap {path['ic_yaricap_mm']} mm, en dar aralık {path['en_dar_aralik_mm']} mm")
    print(f"J4  açık temaslar {j4['temas']}; kamera 1 → {j4['bacak1']}; ped n = kamera " + ('n' if j4['ped_kamera']['2'] == 2 else '25 − n'))
    for r in data['yollar']:
        print(f"    çıkış {r['cikis']:3} ağız {r['agiz']}: " + ('sığar' if r['sigar'] else f"SIĞMIYOR ({r['eksik_mm']} mm): {r['neden']}"))
    if args.check:
        same = RESULT.exists() and DRAWING.exists() and json.loads(RESULT.read_text(encoding='utf-8')) == with_volumes(data)
        same = same and DRAWING.read_text(encoding='utf-8') == draw(data) and with_volumes(data)['cakisma']['girdi_sha256'] == digest()
        print('Kayıtlı dosyalar hesapla aynı.' if same else 'HATA: kayıtlı dosyalar hesapla aynı değil.')
        return 0 if same else 1
    data = {**data, 'cakisma': collide()} if args.collide else with_volumes(data)
    RESULT.write_text(json.dumps(data, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    DRAWING.write_text(draw(compute()), encoding='utf-8')
    return 0


if __name__ == '__main__':
    sys.exit(main())
