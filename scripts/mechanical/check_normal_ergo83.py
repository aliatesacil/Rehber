#!/usr/bin/env python3
"""v83 ergonomik normal kasa + tek-el huni şarj beşiği mekanik doğrulama betiği.

OpenSCAD üzerinden 5 gövde parçasının (base, top, drum, dock, puck) su geçirmez
tek gövdeli manifoldluğunu, 12 bileklik probunu ve 3 şarj beşiği/seyahat fişi
probunu (0,000 mm^3 hedefi) doğrular; preview PNG görsellerini üretir ve
mechanical/v83-normal-ergo/check.json yazar.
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
MECH = ROOT / 'mechanical' / 'v83-normal-ergo'
SCAD = MECH / 'normal_ergo83.scad'
DOCK_SCAD = MECH / 'charge_dock83.scad'
CHECKS = MECH / 'checks'
STL_DIR = MECH / 'stl'
PREVIEW = MECH / 'preview'


def resolve_openscad():
    candidates = [
        os.environ.get('OPENSCAD'),
        '/tmp/rehber-normal-kasa-tools/usr/bin/openscad',
        '/tmp/rehber-build-tools/kicad/usr/bin/openscad',
        shutil.which('openscad'),
    ]
    for c in candidates:
        if c and Path(c).is_file():
            return str(Path(c))
    raise FileNotFoundError(
        'OpenSCAD ikilisi bulunamadı; OPENSCAD ortam değişkenini ayarlayın.'
    )


def openscad_env(binary_path):
    prefix = Path(binary_path).resolve().parents[1]
    extra = f'{prefix}/lib:{prefix}/lib/x86_64-linux-gnu'
    old = os.environ.get('LD_LIBRARY_PATH', '')
    return {
        **os.environ,
        'QT_QPA_PLATFORM': 'offscreen',
        'LD_LIBRARY_PATH': f'{extra}:{old}' if old else extra,
    }


def count_bodies_uf(mesh):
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
            rb = ra
        if ra != rc:
            parent[rc] = ra
    return len({find(i) for i in range(n)})


PROBES = {
    1: 'Swelled battery (+10% Z, +0.5 mm PORON) vs base, top, PCB, MAX30101, speaker',
    2: '0.8 mm 6L main PCB vs base, top, battery, MAX30101, speaker',
    3: 'Thermally separated host ICs (U1/U2/U3/U6/U7/J4/AE1/LRA) vs base, top, battery, speaker, stepper',
    4: 'Centered MAX30101 module vs base, top, battery, PCB, PPG window',
    5: 'Real 12.0 x 5.5 x 3.0 mm LS1 speaker vs base, top, battery, PCB',
    6: 'Flat-window drum at -110/-45/0/+45 deg vs base, top, PCB, host ICs',
    7: '6.0 x 6.0 x 4.4 mm CCM + illumination LED inside drum',
    8: 'IP67 keypad membrane (>= 1.5 mm land) vs base, top, battery',
    9: 'Base plate vs top shell (0.20 mm PSA seam clearance)',
    10: 'Camera FOV above case at -110 deg privacy park (must be 0.000)',
    11: 'Speaker seal duct overhang past LS1 footprint (must be 0.000)',
    12: 'Passive 430-SS magnetic pull discs vs base, top, battery, PCB, MAX30101, speaker',
    13: 'Dual IP67 MEMS beamforming mics (MK1+MK2) + sealed silicone acoustic boots vs shell, PCB, ICs, battery, speaker, keypad, drum',
}

DOCK_PROBES = {
    1: 'Seated v83 wristband (at -110 deg park) vs one-hand funnel charge dock',
    2: '3-pin symmetric pogo bores vs twin N52 magnet pockets inside dock',
    3: 'Seated v83 wristband vs reversible magnetic travel puck',
}


def run_stl(openscad, env, scad_path, args, out_path, tag):
    out_path.unlink(missing_ok=True)
    proc = subprocess.run(
        [openscad, '-o', str(out_path), *args, str(scad_path)],
        env=env,
        capture_output=True,
        text=True,
        timeout=300,
    )
    log = proc.stdout + proc.stderr
    if 'ERROR:' in log:
        return {'tag': tag, 'error': log[-600:], 'ok': False}
    empty = (
        (proc.returncode != 0 and 'empty' in log)
        or not out_path.exists()
        or out_path.stat().st_size < 100
    )
    if empty:
        return {'tag': tag, 'empty': True, 'volume_mm3': 0.0}
    mesh = trimesh.load(out_path, force='mesh')
    if mesh.is_empty or mesh.bounds is None:
        return {'tag': tag, 'empty': True, 'volume_mm3': 0.0}
    with np.errstate(divide='ignore', invalid='ignore'):
        vol = abs(float(mesh.volume))
    if not math.isfinite(vol):
        return {'tag': tag, 'error': 'non-finite volume', 'ok': False}
    edges = np.sort(mesh.edges, axis=1)
    _, counts = np.unique(edges, axis=0, return_counts=True)
    return {
        'tag': tag,
        'empty': False,
        'volume_mm3': round(vol, 5),
        'watertight': bool(mesh.is_watertight),
        'bodies': count_bodies_uf(mesh),
        'boundary_edges': int(np.sum(counts == 1)),
        'nonmanifold_edges': int(np.sum(counts > 2)),
        'bounds_mm': [[round(float(x), 3) for x in row] for row in mesh.bounds],
        'extents_mm': [round(float(x), 3) for x in mesh.extents],
        'center_mass_mm': (
            [round(float(x), 3) for x in mesh.center_mass]
            if (vol > 1e-6 and mesh.is_watertight)
            else None
        ),
    }


def main():
    CHECKS.mkdir(parents=True, exist_ok=True)
    STL_DIR.mkdir(parents=True, exist_ok=True)
    PREVIEW.mkdir(parents=True, exist_ok=True)

    openscad = resolve_openscad()
    env = openscad_env(openscad)

    part_jobs = [
        (SCAD, ['-D', 'part="base"'], STL_DIR / 'base.stl', 'base'),
        (SCAD, ['-D', 'part="top"'], STL_DIR / 'top.stl', 'top'),
        (SCAD, ['-D', 'part="drum"'], STL_DIR / 'drum.stl', 'drum'),
        (DOCK_SCAD, ['-D', 'part="dock"'], STL_DIR / 'dock.stl', 'dock'),
        (DOCK_SCAD, ['-D', 'part="puck"'], STL_DIR / 'puck.stl', 'puck'),
    ]
    probe_jobs = [
        (SCAD, ['-D', f'probe={k}', '-D', 'part="none"'], CHECKS / f'probe_{k}.stl', f'probe_{k}')
        for k in sorted(PROBES)
    ] + [
        (
            DOCK_SCAD,
            ['-D', f'dock_probe={k}', '-D', 'part="none"'],
            CHECKS / f'dock_probe_{k}.stl',
            f'dock_probe_{k}',
        )
        for k in sorted(DOCK_PROBES)
    ]

    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(
            pool.map(
                lambda j: run_stl(openscad, env, j[0], j[1], j[2], j[3]),
                part_jobs + probe_jobs,
            )
        )

    parts = {}
    all_ok = True
    n_parts = len(part_jobs)
    for r in results[:n_parts]:
        part_ok = (
            'error' not in r
            and not r.get('empty', True)
            and r.get('watertight', False)
            and r.get('bodies') == 1
            and r.get('boundary_edges') == 0
            and r.get('nonmanifold_edges') == 0
        )
        r['ok'] = part_ok
        parts[r['tag']] = r
        all_ok &= part_ok

    probes = []
    n_watch_probes = len(PROBES)
    for idx, k in enumerate(sorted(PROBES)):
        r = results[n_parts + idx]
        p_ok = 'error' not in r and r.get('volume_mm3', 1.0) < 1e-3
        probes.append({'probe': k, 'scope': 'watch', 'label': PROBES[k], **r, 'ok': p_ok})
        all_ok &= p_ok

    for idx, k in enumerate(sorted(DOCK_PROBES)):
        r = results[n_parts + n_watch_probes + idx]
        p_ok = 'error' not in r and r.get('volume_mm3', 1.0) < 1e-3
        probes.append({'probe': k, 'scope': 'dock', 'label': DOCK_PROBES[k], **r, 'ok': p_ok})
        all_ok &= p_ok

    renders = [
        (
            SCAD,
            'iso.png',
            [
                '-D', 'part="assembly"', '-D', 'tilt=0',
                '--camera=20.5,23.5,5,55,0,35,145', '--imgsize=1200,900',
                '--colorscheme=Cornfield',
            ],
        ),
        (
            SCAD,
            'bottom_privacy.png',
            [
                '-D', 'part="assembly"', '-D', 'tilt=-110',
                '--camera=20.5,23.5,3,130,0,210,145', '--imgsize=1200,900',
                '--colorscheme=Cornfield',
            ],
        ),
        (
            SCAD,
            'cutaway.png',
            [
                '-D', 'part="cutaway"', '-D', 'tilt=0',
                '--camera=20.5,23.5,5,50,0,30,145', '--imgsize=1200,900',
                '--colorscheme=Cornfield',
            ],
        ),
        (
            DOCK_SCAD,
            'dock_iso.png',
            [
                '-D', 'part="dock_iso"',
                '--camera=20.5,23.5,-2,55,0,32,175', '--imgsize=1200,900',
                '--colorscheme=Cornfield',
            ],
        ),
        (
            DOCK_SCAD,
            'dock_seated.png',
            [
                '-D', 'part="dock_seated"',
                '--camera=20.5,23.5,2,55,0,32,175', '--imgsize=1200,900',
                '--colorscheme=Cornfield',
            ],
        ),
        (
            DOCK_SCAD,
            'dock_cutaway.png',
            [
                '-D', 'part="dock_cutaway"',
                '--camera=20.5,23.5,-1,72,0,260,155', '--imgsize=1200,900',
                '--colorscheme=Cornfield',
            ],
        ),
    ]
    render_status = {}
    for scad_path, fname, rargs in renders:
        out_png = PREVIEW / fname
        proc = subprocess.run(
            [openscad, '-o', str(out_png), *rargs, str(scad_path)],
            env=env,
            capture_output=True,
            text=True,
            timeout=180,
        )
        ok = proc.returncode == 0 and out_png.exists() and out_png.stat().st_size > 1000
        render_status[fname] = ok
        all_ok &= ok

    mass_items = [
        ('PC shell (base+top)', 4.60, 20.5, 23.5, 5.0),
        ('Battery 601827 (6.0 mm)', 5.60, 22.7, 13.0, 5.35),
        ('Speaker LS1 (left-prox)', 0.80, 4.55, 12.0, 6.9),
        ('Stepper + drum + cam', 2.60, 17.5, 38.5, 7.2),
        ('Main PCB (0.8 mm 6L)', 1.35, 20.5, 34.4, 2.65),
        ('Host ICs + passives', 1.80, 19.5, 31.0, 2.8),
        ('Power/key card + keys', 0.90, 20.5, 28.8, 8.2),
        ('MAX30101 centered', 0.30, 20.5, 15.0, 0.9),
        ('Z-LRA haptic', 0.60, 31.5, 29.5, 4.05),
        ('2x 430-SS passive pull discs', 0.09, 20.5, 5.2, 0.67),
        ('MK1+MK2 dual MEMS + silicone boots + ePTFE', 0.16, 20.10, 30.10, 5.80),
        ('Vents, antennas, FPCs, screws', 1.15, 20.5, 23.5, 5.0),
    ]
    total_mass = sum(m for _, m, _, _, _ in mass_items)
    cog = [round(sum(m * c[i] for _, m, *c in mass_items) / total_mass, 2) for i in range(3)]

    report = {
        'version': 'mech-v83-normal-ergo',
        'ok': all_ok,
        'envelope_mm': {
            'body_x_across_wrist': 41.0,
            'body_y_along_forearm': 47.0,
            'body_z_height': 9.85,
            'lug_to_lug_x': 45.8,
            'wall_min': 1.25,
            'iso24503_tactile_mark_height': 0.60,
            'ppg_wrist_center_offset': 0.0,
            'privacy_park_deg': -110,
            'charge_interface': '3-pin symmetric reversible (GND / +5V / GND) + passive 430-SS pull discs + one-hand funnel dock',
            'mic_array': 'Dual 69 dBA IP67 MEMS (MK1+MK2, 37.3 mm beamforming baseline) + sealed silicone boots + top wind-chamfered ePTFE ports',
        },
        'parts': parts,
        'probes': probes,
        'renders': render_status,
        'mass_and_cog_estimate': {
            'body_mass_g': round(total_mass, 2),
            'geometric_center_mm': [20.5, 23.5, 4.925],
            'cog_mm': cog,
            'offset_mm': [
                round(cog[0] - 20.5, 2),
                round(cog[1] - 23.5, 2),
                round(cog[2] - 4.925, 2),
            ],
        },
    }
    (MECH / 'check.json').write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf-8'
    )
    print(
        f"v83-normal-ergo: {'PASS' if all_ok else 'FAIL'} | "
        f"parts={sum(1 for p in parts.values() if p['ok'])}/{n_parts} | "
        f"probes={sum(1 for p in probes if p['ok'])}/{len(probes)} | "
        f"renders={sum(1 for v in render_status.values() if v)}/{len(render_status)}"
    )
    return 0 if all_ok else 1


if __name__ == '__main__':
    sys.exit(main())
