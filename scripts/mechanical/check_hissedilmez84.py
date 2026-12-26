#!/usr/bin/env python3
"""v84 "hissedilmez" eğimli normal kasa doğrulama betiği.

OpenSCAD üzerinden gövde parçalarını (base, top, caps, window, diffuser, shutter, island,
seals, pads) kapalı manifold olarak (tek gövdeliler tek gövde), 20 çakışma/işlev probunu
(0,000 mm³ hedefi) doğrular; konfor aracı için giyilen dış yüzü (worn.stl) ve önizleme PNG'lerini
üretir; kütle ve ağırlık merkezini STL hacimleri + bileşen tablosundan hesaplar;
mechanical/v84-hissedilmez/check.json yazar. Sonra wear_comfort_check.py'yi
çalıştırmak için gerekli zarf bilgisini (kayış pimleri, kayış ekseni) kaydeder.

Kullanım:
  OPENSCAD=<openscad> .tools/placement-python/bin/python scripts/mechanical/check_hissedilmez84.py
"""
import sys as _rehber_sys
from pathlib import Path as _RehberPath

_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [
    str(_rehber_scripts / _n)
    for _n in ('common', 'hardware', 'mechanical', 'firmware', 'release', 'tests', 'android')
]
from script_paths import script_path as _script_path  # noqa: E402,F401

from concurrent.futures import ThreadPoolExecutor
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys

import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parents[2]
MECH = ROOT / 'mechanical' / 'v84-hissedilmez'
SCAD = MECH / 'hissedilmez84.scad'
DOCK_SCAD = MECH / 'dock84.scad'
V83 = ROOT / 'mechanical' / 'v83-normal-ergo'
# Beden: REHBER_SIZE=3XS|XXS|XS|S|M|L|XL (alt tepsi; 3XS ve XXS çocuk bedenleri). M çıktıları stl/, checks/, check.json; diğerleri stl/<beden>/,
# checks/<beden>/, check-<beden>.json. Önizlemeler yalnız M için üretilir.
SIZE = os.environ.get('REHBER_SIZE', 'M').upper()
if SIZE not in ('3XS', 'XXS', 'XS', 'S', 'M', 'L', 'XL'):
    raise SystemExit('REHBER_SIZE 3XS, XXS, XS, S, M, L ya da XL olmalı')
CHECKS = MECH / 'checks' if SIZE == 'M' else MECH / 'checks' / SIZE
STL_DIR = MECH / 'stl' if SIZE == 'M' else MECH / 'stl' / SIZE
REPORT = MECH / ('check.json' if SIZE == 'M' else f'check-{SIZE}.json')
PREVIEW = MECH / 'preview'

# hissedilmez84.scad ile aynı değerler
R_REF, XE, L, T_C, R_O = 44.0, 23.0, 35.0, 9.5, 41.5
R_I = {'3XS': 27.0, 'XXS': 29.5, 'XS': 33.0, 'S': 38.0, 'M': 44.0, 'L': 47.0, 'XL': 54.0}[SIZE]
PHI_E = math.degrees(math.asin(XE / R_REF))
_d = R_I - R_REF
_c = math.cos(math.radians(PHI_E))
R_FACE = -_d * _c + math.sqrt(_d * _d * _c * _c - _d * _d + R_I * R_I)
REC_SHIFT = max(0.0, R_FACE - R_REF)
STRAP_SHIFT = R_FACE - R_REF
BAR_T, BAR_R = -1.4, 2.25 + STRAP_SHIFT
CELL_XC = {'3XS': 13.5, 'XXS': 13.9, 'XS': 13.9, 'S': 14.2, 'M': 14.565, 'L': 14.60, 'XL': 14.2}[SIZE]
CELL_T = 4.4 if SIZE == 'XL' else 4.95       # XL: 401230-sınıfı (4,0 mm + şişme)
CELL_G = 2.3 if SIZE == 'XL' else 2.6         # hücre başına kütle (g)
CELL_PHI = math.degrees(math.asin(CELL_XC / (R_I + 1.2)))
PC_DENSITY = 1.20  # g/cm^3 (PC)
SIZE_D = ['-D', f'size="{SIZE}"']


def resolve_openscad():
    for c in (
        os.environ.get('OPENSCAD'),
        '/tmp/rehber-build-tools/kicad/usr/bin/openscad',
        shutil.which('openscad'),
    ):
        if c and Path(c).is_file():
            return str(Path(c))
    raise FileNotFoundError('OpenSCAD bulunamadı; OPENSCAD ortam değişkenini ayarlayın.')


def openscad_env(binary_path):
    prefix = Path(binary_path).resolve().parents[1]
    extra = f'{prefix}/lib:{prefix}/lib/x86_64-linux-gnu'
    old = os.environ.get('LD_LIBRARY_PATH', '')
    return {**os.environ, 'QT_QPA_PLATFORM': 'offscreen',
            'LD_LIBRARY_PATH': f'{extra}:{old}' if old else extra}


def count_bodies(mesh):
    n = len(mesh.vertices)
    if n == 0:
        return 0
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for a, b, c in mesh.faces:
        ra, rb, rc = find(int(a)), find(int(b)), find(int(c))
        if ra != rb:
            parent[rb] = ra
        if ra != rc:
            parent[find(rc)] = ra
    return len({find(i) for i in range(n)})


PARTS = ['base', 'top', 'caps', 'window', 'diffuser', 'shutter', 'island', 'seals', 'pads', 'worn']
SINGLE_BODY = {'base', 'top', 'window', 'diffuser', 'shutter', 'island'}   # caps: 2 tuş; seals: etek, körük, zar, bant, PSA; pads: 3 ped; worn: gövde + ayrık tuş, kapak, ada
PROBES = {
    1: 'İki pil hücresi (+%10 şişme) vs kabuk, kart, yongalar, kamera, tuş yığınları',
    2: 'Ana kart vs kabuk, piller, kamera, PPG adası (dinlenme ve basılı)',
    3: 'Üst yüz yongaları (ESP32-S3, nRF9151, hoparlör, LRA, MK1/MK2, Hall) vs kabuk, piller, kamera, tuş yığını, mikrofon botları',
    4: 'Alt yüz (eSIM, şarj yay temasları) vs kabuk, PPG adası ve körüğü, gömülü pedler, piller',
    5: 'Yaylı PPG adası (0 ve 0,7 mm basılı) vs kabuk, kart, alt yongalar, piller',
    6: 'Sabit kamera modülü (6 x 6 x 4,4 mm, 40°) vs kabuk, kart, yongalar, piller, pencere',
    7: 'Kamera görüş konisi (±35°, kapak açık) vs gövde dış yüzü, kapak, tuşlar',
    8: 'Kapalı mahremiyet kapağı açıklığı tamamen örtüyor (örtülmeyen hacim)',
    9: 'Tuş başlıkları vs gövde (0,25 mm boşluk)',
    10: 'Tuş kubbe/destek yığını vs kabuk, piller (keseye basmaz), kart, yongalar',
    11: 'Taban tepsisi vs üst kapak (0,20 mm ek yeri)',
    12: '22 mm kayış ucu + yaylı pim vs gövde',
    13: 'Kayış yuvası vs iç boşluk (yuva gövdeyi delmez)',
    14: 'Pasif çelik şarj diskleri vs kabuk, piller, kart',
    15: 'Mikrofon akustik botları (takılı hâl) vs kabuk, kart, yongalar, piller, tuş yığını ve eteği, ePTFE zarlar',
    16: 'İç optik pencere vs kabuk, kamera, LED difüzörü',
    17: 'Mahremiyet kapağı (açık/kapalı) vs gövde, tuşlar, LED difüzörü',
    18: 'Az ışık / görünürlük SMD LED + buzlu difüzör vs kabuk, kart, yongalar, piller, kamera, pencere, kapak, mikrofon botları',
    19: 'Kamera–LED arası opak optik perde (>= 1,0 mm katı duvar, iç ışık sızması yok)',
    20: 'Sızdırmazlık parçaları (tuş eteği, PPG körüğü, Gore ve ePTFE zarlar, hoparlör bandı, ek yeri PSA) ve gömülü '
        'şarj pedleri vs kabuk, kart, yongalar, piller, tuşlar, kamera, pencere, difüzör, ada, yay temaslar, diskler',
}
DOCK_PROBES = {
    1: 'Bilek kolu beşiğine oturmuş bileklik (ada dinlenmede) vs beşik',
    2: 'Sıkışmış 3 pogo pini vs oturmuş bileklik (pinler gömülü düz pedlere değer, gövdeye girmez)',
    3: 'Pin delikleri vs mıknatıs cepleri',
    4: 'Kayış uçları vs beşik kolu (halka kolun altından serbest geçer)',
}


def run_stl(openscad, env, args, out_path, tag, scad=SCAD):
    out_path.unlink(missing_ok=True)
    proc = subprocess.run([openscad, '-o', str(out_path), *SIZE_D, *args, str(scad)],
                          env=env, capture_output=True, text=True, timeout=1800)
    log = proc.stdout + proc.stderr
    if 'ERROR:' in log:
        return {'tag': tag, 'error': log[-800:], 'ok': False}
    if not out_path.exists() or out_path.stat().st_size < 100:
        return {'tag': tag, 'empty': True, 'volume_mm3': 0.0}
    mesh = trimesh.load(out_path, force='mesh')
    if mesh.is_empty:
        return {'tag': tag, 'empty': True, 'volume_mm3': 0.0}
    vol = abs(float(mesh.volume))
    edges = np.sort(mesh.edges, axis=1)
    _, counts = np.unique(edges, axis=0, return_counts=True)
    return {
        'tag': tag, 'empty': False, 'volume_mm3': round(vol, 5),
        'watertight': bool(mesh.is_watertight), 'bodies': count_bodies(mesh),
        'boundary_edges': int(np.sum(counts == 1)), 'nonmanifold_edges': int(np.sum(counts > 2)),
        'bounds_mm': [[round(float(x), 3) for x in row] for row in mesh.bounds],
        'extents_mm': [round(float(x), 3) for x in mesh.extents],
        'center_mass_mm': ([round(float(x), 3) for x in mesh.center_mass]
                           if vol > 1e-6 and mesh.is_watertight else None),
    }


def arc_point(phi_deg, rho, local=(0.0, 0.0, 0.0), axis_r=None):
    """at_arc(phi, rho) translate(local) noktası (x, y, z); axis_r: dönme ekseninin yarıçapı (varsayılan cilt R_I)."""
    ar = R_I if axis_r is None else axis_r
    ph = math.radians(phi_deg)
    lx, ly, lz = local
    r = rho + lz
    return (r * math.sin(ph) + lx * math.cos(ph), ly, r * math.cos(ph) - lx * math.sin(ph) - ar)


def main():
    for d in (CHECKS, STL_DIR, PREVIEW):
        d.mkdir(parents=True, exist_ok=True)
    openscad = resolve_openscad()
    env = openscad_env(openscad)

    jobs = [(['-D', f'part="{p}"'], STL_DIR / f'{p}.stl', p, SCAD) for p in PARTS]
    jobs += [(['-D', f'probe={k}', '-D', 'part="none"'], CHECKS / f'probe_{k}.stl', f'probe_{k}', SCAD)
             for k in sorted(PROBES)]
    jobs += [(['-D', 'dpart="dock"'], STL_DIR / 'dock.stl', 'dock', DOCK_SCAD)]
    jobs += [(['-D', f'dock_probe={k}', '-D', 'dpart="none"'], CHECKS / f'dock_probe_{k}.stl', f'dock_probe_{k}',
              DOCK_SCAD) for k in sorted(DOCK_PROBES)]
    with ThreadPoolExecutor(max_workers=int(os.environ.get('REHBER_JOBS', '6'))) as pool:
        results = list(pool.map(lambda j: run_stl(openscad, env, j[0], j[1], j[2], j[3]), jobs))
    n_main = len(PARTS) + len(PROBES)
    dock_res = results[n_main]
    dock_probe_res = results[n_main + 1:]
    results = results[:n_main]

    all_ok = True
    parts = {}
    for r in results[:len(PARTS)]:
        ok = ('error' not in r and not r.get('empty', True) and r.get('watertight', False)
              and r.get('boundary_edges') == 0 and r.get('nonmanifold_edges') == 0
              and (r.get('bodies') == 1 or r['tag'] not in SINGLE_BODY))
        r['ok'] = ok
        parts[r['tag']] = r
        all_ok &= ok
    probes = []
    for k, r in zip(sorted(PROBES), results[len(PARTS):]):
        ok = 'error' not in r and r.get('volume_mm3', 1.0) < 1e-3
        probes.append({'probe': k, 'label': PROBES[k], **r, 'ok': ok})
        all_ok &= ok
    # Beşik: kapalı gövde; 2 mıknatıs cebi baskı duraklatılarak doldurulan iç boşluklardır (3 kabuk).
    dock_ok = ('error' not in dock_res and not dock_res.get('empty', True) and dock_res.get('watertight', False)
               and dock_res.get('boundary_edges') == 0 and dock_res.get('nonmanifold_edges') == 0
               and dock_res.get('bodies') in (1, 3))
    dock_res['ok'] = dock_ok
    parts['dock'] = dock_res
    all_ok &= dock_ok
    for k, r in zip(sorted(DOCK_PROBES), dock_probe_res):
        ok = 'error' not in r and r.get('volume_mm3', 1.0) < 1e-3
        probes.append({'probe': f'dock_{k}', 'label': DOCK_PROBES[k], **r, 'ok': ok})
        all_ok &= ok

    render_scene = MECH / 'render84.scad'
    renders = [
        # (çıktı, sahne dosyası, argümanlar) — STL'den içe aktarılan sahneler kesik yüz titreşimi göstermez
        ('iso.png', render_scene, ['-D', 'view="iso"', '--camera=0,17,4,55,0,35,120']),
        ('bottom.png', render_scene, ['-D', 'view="iso"', '--camera=0,17,0,125,0,205,120']),
        ('on_wrist.png', render_scene, ['-D', 'view="wrist"', '--camera=0,17,-6,62,0,28,175']),
        ('on_wrist_end.png', render_scene, ['-D', 'view="wrist"', '--camera=0,-30,-10,90,0,0,150']),
        ('cutaway.png', SCAD, ['-D', 'part="cutaway"', '--camera=0,17,3,50,0,30,110']),
        # Contalarla montaj ağacı OpenSCAD'in varsayılan 100.000 öğelik normalleştirme sınırını aşıyor;
        # sınır yükseltilmezse önizleme boş (tek renk) PNG yazar.
        ('privacy_closed.png', SCAD, ['-D', 'part="assembly"', '-D', 'shutter_closed=1',
                                      '--csglimit=2000000', '--camera=0,30,6,60,0,160,70']),
        ('dock.png', render_scene, ['-D', 'view="dock"', '--camera=0,15,-20,60,0,215,210']),
        ('dock_seated.png', render_scene, ['-D', 'view="docked"', '--camera=0,15,-16,60,0,215,210']),
    ]
    render_status = {}
    if SIZE != 'M':
        renders = []
    for fname, scene, args in renders:
        out = PREVIEW / fname
        proc = subprocess.run([openscad, '-o', str(out), *args, '--imgsize=1200,900', '--colorscheme=Cornfield',
                               str(scene)], env=env, capture_output=True, text=True, timeout=900)
        # Boş sahne 1200×900'de ≈6 KB'lık tek renkli PNG olur; gerçek çizimler ≥ 20 KB.
        ok = (proc.returncode == 0 and out.exists() and out.stat().st_size > 10000
              and 'resulted in an empty tree' not in proc.stderr)
        render_status[fname] = ok
        all_ok &= ok

    # ---- Kütle ve ağırlık merkezi ----
    def part_mass(tag):
        p = parts.get(tag, {})
        return p.get('volume_mm3', 0.0) * 1e-3 * PC_DENSITY, p.get('center_mass_mm') or [0.0, L / 2, 4.0]

    m_base, c_base = part_mass('base')
    m_top, c_top = part_mass('top')
    cell_l = arc_point(-CELL_PHI, R_I + 1.2, (0.0, L / 2, CELL_T / 2))
    cell_r = arc_point(CELL_PHI, R_I + 1.2, (0.0, L / 2, CELL_T / 2))
    mass_items = [
        ('PC taban tepsisi', m_base, c_base),
        ('PC üst kapak', m_top, c_top),
        ('Pil hücresi sol', CELL_G, list(cell_l)),
        ('Pil hücresi sağ', CELL_G, list(cell_r)),
        ('Ana kart 16,6 x 24,4 x 0,8 mm 6K', 0.756, [0.0, 13.5, 3.0]),
        ('Yongalar + pasifler (ESP32-S3, nRF9151, eSIM, PMIC)', 1.50, [-1.0, 15.0, 3.9]),
        ('Hoparlör LS1', 0.80, [5.55, 7.5, 4.9]),
        ('Z-LRA', 0.60, [-1.5, 19.5, 5.4]),
        ('Kamera modülü + pencere + kapak + mıknatıs', 0.70, [0.0, 29.0, 5.0]),
        ('Az ışık SMD LED + buzlu difüzör', 0.06, [-5.2, 30.2, 6.0]),
        ('Tuş başlıkları + LSR etek + kubbe/destek yığını', 0.50, [0.0, 15.0, 7.0]),
        ('Yaylı PPG adası (MAX30101 + PC disk + LSR zar)', 0.40, [0.0, 11.5, 0.4]),
        ('MK1+MK2 + botlar + ePTFE zarlar', 0.12, [0.0, 20.0, 5.0]),
        ('Gömülü düz şarj pedleri + yay temaslar + 2 çelik disk', 0.15, [0.0, 3.0, 0.8]),
        ('FPC, anten, ek yeri PSA, hoparlör bandı, Gore VE80205', 0.80, [0.0, 17.0, 4.0]),
    ]
    total = sum(m for _, m, _ in mass_items)
    cog = [round(sum(m * c[i] for _, m, c in mass_items) / total, 3) for i in range(3)]

    def rho_o(phi):
        e = T_C - R_O + R_REF
        ph = math.radians(phi)
        return e * math.cos(ph) + math.sqrt(R_O ** 2 - (e * math.sin(ph)) ** 2)

    pin_r = arc_point(PHI_E, 0.0, (BAR_T, 0.0, R_REF + BAR_R), axis_r=R_REF)
    # Beşik kol kesit çevresi (kapalı kayış halkasının tek elle geçebilmesi için min bilek çevresinin altında olmalı)
    arm_hx = min(23.5, R_FACE * math.sin(math.radians(PHI_E)) - 0.30)
    arm_r = R_I - 0.2
    arm_tip_z = -16.5 if SIZE == '3XS' else (-18.5 if SIZE == 'XXS' else -25.0)
    arm_tip_r = 5.0 if SIZE in ('3XS', 'XXS') else 6.5
    arm_z_side = math.sqrt(arm_r * arm_r - arm_hx * arm_hx) - R_I
    arm_side = math.sqrt(max(0.0, arm_hx * arm_hx + (arm_z_side - arm_tip_z) ** 2 - arm_tip_r * arm_tip_r))
    dock_arm_perim = 2.0 * arm_r * math.asin(arm_hx / arm_r) + 2.0 * arm_side + math.pi * arm_tip_r
    min_wrist_for_size = {'3XS': 115.0, 'XXS': 115.0, 'XS': 142.3, 'S': 142.3, 'M': 142.3, 'L': 154.0, 'XL': 170.0}[SIZE]
    dock_loop_ok = dock_arm_perim < min_wrist_for_size - 4.0
    all_ok &= dock_loop_ok
    report = {
        'version': 'mech-v84-hissedilmez',
        'size': SIZE,
        'ok': all_ok,
        'envelope_mm': {
            'skin_radius': R_I,
            'layout_radius': R_REF,
            'chord_at_skin': round(2 * R_FACE * math.sin(math.radians(PHI_E)), 2),
            'cell_phi_deg': round(CELL_PHI, 3),
            'along_forearm': L,
            'center_thickness': T_C,
            'edge_thickness': round(rho_o(PHI_E) - R_FACE, 2),
            'bbox_x': parts.get('worn', {}).get('extents_mm', [None])[0],
            'bbox_z': parts.get('worn', {}).get('extents_mm', [None, None, None])[2],
            'strap': '22 mm standart yaylı pim, yan yuvalarda, tüm bedenlerde ciltten 2,25 mm',
            'strap_pin_height_above_skin_mm': round((R_REF + BAR_R) - R_FACE, 2),
            'strap_pin_xz': [[round(-pin_r[0], 3), round(pin_r[2], 3)], [round(pin_r[0], 3), round(pin_r[2], 3)]],
            'strap_center_y': L / 2,
            'camera': 'sabit 6 x 6 x 4,4 mm modül, 40° ileri, ±35° görüş; eğimli yen-dostu mahremiyet kapağı + Hall',
            'low_light_led': '40° burun solunda (-5,2 mm) gömülü parlama-önleyici yuva (2,6 x 2,8 mm, 1,6 mm derin) + buzlu PC difüzör (4,2 x 4,2 mm, R0,8) + >=1,05 mm tam derinlikli opak kamera perdesi (okuma + VisibilityBeacon)',
            'tactile_orientation': 'distal 40° kamera/kapak/LED burnu + proksimal 0,55 mm yuvarlatılmış yön işareti + sol STOP çubuk / sağ READ nokta',
            'sweat_channels': 'alt yüzde 2 yarı-eliptik nefes kanalı (±21°, 1,52 x 0,35 mm, yumuşak cilt kenarı)',
            'battery': ('2 x 401230-sınıfı (4,0 x 12 x 30 mm, ≈2 x 100 mAh)' if SIZE == 'XL' else
                        '2 x 451230-sınıfı (4,5 x 12 x 30 mm, ≈2 x 120 mAh)') + '; tedarikçi değeri doğrulanmalı',
            'ppg': 'yaylı ada, 0,7 mm dışarıda, kuvvet yayla sınırlı (hedef ≈0,15 N)',
            'closure': 'PSA conta + kademeli dudak, vidasız',
            'sealing': 'IP67 tasarım hedefi (deney yok): Gore VE80205 tavan zarı, hoparlör oturma çerçevesi + bant, '
                       'mikrofon yatağı + ePTFE zar, LSR tuş eteği, LSR PPG körüğü, iç pencere/difüzör PSA, gömülü düz '
                       'şarj pedleri, ek yeri PSA; hesap docs/mechanical/IP_HESABI.md',
            'dock_arm_perimeter_mm': round(dock_arm_perim, 1),
            'dock_min_wrist_loop_mm': min_wrist_for_size,
            'dock_loop_clearance_mm': round(min_wrist_for_size - dock_arm_perim, 1),
            'dock_loop_ok': dock_loop_ok,
        },
        'parts': parts,
        'probes': probes,
        'renders': render_status,
        'mass_and_cog_estimate': {
            'body_mass_g': round(total, 2),
            'items': [{'item': n, 'g': round(m, 3), 'at_mm': [round(v, 2) for v in c]} for n, m, c in mass_items],
            'cog_mm': cog,
            'note': 'Kayış hariç. Kabuk kütlesi STL hacmi x 1,20 g/cm³ (PC).',
        },
    }
    REPORT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(f"v84-hissedilmez [{SIZE}]: {'PASS' if all_ok else 'FAIL'} | "
          f"parts={sum(1 for p in parts.values() if p['ok'])}/{len(parts)} | "
          f"probes={sum(1 for p in probes if p['ok'])}/{len(probes)} (beşik dahil) | "
          f"renders={sum(1 for v in render_status.values() if v)}/{len(render_status)} | "
          f"mass={total:.2f} g cog={cog}")
    for p in probes:
        if not p['ok']:
            print(f"  probe {p['probe']} FAIL: {p.get('volume_mm3')} mm³ — {p['label']} {p.get('error', '')[:300]}")
    for t, p in parts.items():
        if not p['ok']:
            print(f"  part {t} FAIL: {json.dumps({k: p.get(k) for k in ('watertight', 'bodies', 'boundary_edges', 'nonmanifold_edges', 'error')})[:400]}")
    return 0 if all_ok else 1


if __name__ == '__main__':
    sys.exit(main())
