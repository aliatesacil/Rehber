#!/usr/bin/env python3
"""Deney C'nin basılacak parçaları: düz tabanlı maket, üç bilek fantomu çekirdeği, iki yük diski.

1. deney_c.scad'den STL üretir (mechanical/deney-c/stl).
2. PrusaSlicer'da dilimler; düz maketin doluluğunu v84 maketleriyle (maket.json: S, M, L) aynı kütleye getirir.
3. Denetler: STL kapalı mı, dilimleyici uyardı mı, düz maket basınç modelinde v83 ile aynı sonucu veriyor mu,
   çekirdeğin üstüne katman sarılınca dış yüz modeldeki bilek elipsi mi.
Çıktı: mechanical/deney-c/check.json. Baskı ya da ölçüm değildir; yalnız çizim, dilimleme ve model denetimidir.

Kullanım:
  OPENSCAD=<openscad> PRUSA_SLICER=<prusa-slicer> .tools/placement-python/bin/python scripts/mechanical/deney_c_parcalari.py
  .tools/placement-python/bin/python scripts/mechanical/deney_c_parcalari.py --model 40   # ölçülen fantom sertliğiyle (kPa/mm) tahmin
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
import trimesh

sys.path.insert(0, str(Path(__file__).resolve().parent))
import maket_hissedilmez84 as maket  # noqa: E402
import wear_comfort_check as wear    # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'mechanical' / 'deney-c'
SCAD = BASE / 'deney_c.scad'
LAYER_MM = 5.0
PHANTOMS = {'F_P50': 'S', 'M_P50': 'M', 'M_P95': 'L'}   # fantom -> uygun v84 bedeni (protokol C.2)
MASS_TOL_G = 0.3                                        # protokol C.2: iki maket arasındaki izinli kütle farkı


def ellipse(key):
    a = wear.ASSUMPTIONS
    return wear.wrist_from_circumference(a['wrist_circumference_mm'][key], a['wrist_depth_to_breadth'])


def export(openscad, name, **variables):
    out = BASE / 'stl' / f'{name}.stl'
    args = [x for k, v in variables.items() for x in ('-D', f'{k}={json.dumps(v)}')]
    with tempfile.TemporaryDirectory() as td:
        fresh = Path(td) / 'out.stl'
        proc = subprocess.run([openscad, '-o', str(fresh), *args, str(SCAD)], env=maket.tool_env(openscad),
                              capture_output=True, text=True, timeout=1800)
        if proc.returncode or not fresh.exists():
            raise RuntimeError(f'{name}: OpenSCAD hatası\n{proc.stderr[-800:]}')
        out.write_bytes(fresh.read_bytes())
    return out


def flat_design(stl):
    """Düz maketi giyim yönüne çevirip v83'ün basınç modeli girdilerine koyar."""
    mesh = trimesh.load(stl, force='mesh')
    turn = trimesh.transformations.rotation_matrix(np.pi, [1, 0, 0])
    turn[:3, 3] = [0, 47, 9.85]
    mesh.apply_transform(turn)
    with tempfile.TemporaryDirectory() as td:
        worn = Path(td) / 'worn.stl'
        mesh.export(worn)
        xs, ys, bottom, top = wear.load_stl_design([worn], x_shift=-20.5)
    v83 = next(d for d in wear.designs() if d['key'] == 'v83_normal')
    return {**v83, 'xs': xs, 'ys': ys, 'bottom': bottom, 'top': top}, v83


def peaks(design, stiffness=None):
    a = dict(wear.ASSUMPTIONS)
    if stiffness is not None:
        a['tissue_winkler_kPa_per_mm'] = stiffness
    return {w: {t: round(float(wear.evaluate(design, a['wrist_circumference_mm'][w], a['wrist_depth_to_breadth'], n, a)
                               ['p_peak_kPa']), 2) for t, n in a['strap_tension_N'].items()} for w in PHANTOMS}


def model(stiffness):
    ds = {d['key']: d for d in wear.designs()}
    flat = peaks(ds['v83_normal'], stiffness)
    print(f'Model, fantom sertliği {stiffness:g} kPa/mm (wear-comfort.json {wear.ASSUMPTIONS["tissue_winkler_kPa_per_mm"]:g} ile hesaplandı)')
    print('fantom  kayış   v84 tepe   düz taban tepe (kPa)')
    for w, size in PHANTOMS.items():
        own = peaks(ds[f'v84_{size}'], stiffness)[w]
        for t in own:
            print(f'{w:7s} {t:6s} {size} {own[t]:6.2f}   {flat[w][t]:6.2f}')


def build(openscad, slicer):
    jobs = {'duz-maket': {'part': 'duz_maket'}, 'yuk-diski-10': {'part': 'yuk_diski', 'disk_d': 10},
            'yuk-diski-20': {'part': 'yuk_diski', 'disk_d': 20}}
    for w in PHANTOMS:
        a, b = ellipse(w)
        jobs[f'fantom-{w}'] = {'part': 'fantom', 'fantom_a': round(a, 3), 'fantom_b': round(b, 3), 'katman': LAYER_MM}
    v84 = {s: v['slicer']['mass_g'] for s, v in json.loads((maket.MECH / 'maket.json').read_text(encoding='utf-8'))['sizes'].items()
           if s in PHANTOMS.values()}
    target = round((min(v84.values()) + max(v84.values())) / 2, 2)

    def one(item):
        name, variables = item
        stl = export(openscad, name, **variables)
        mesh = trimesh.load(stl, force='mesh')
        if name == 'duz-maket':
            sliced = maket.tune(slicer, stl, target)
        else:
            infill = 15.0 if name.startswith('fantom') else 40.0
            mass, duration, warnings = maket.slice_mass(slicer, stl, infill)
            sliced = {'infill_pct': infill, 'mass_g': mass, 'print_time': duration, 'warnings': warnings}
        return name, {'stl': str(stl.relative_to(ROOT)), 'watertight': bool(mesh.is_watertight),
                      'size_mm': [round(float(v), 2) for v in mesh.extents], 'slicer': sliced}

    with ThreadPoolExecutor(len(jobs)) as pool:
        parts = dict(pool.map(one, jobs.items()))

    flat, v83 = flat_design(BASE / 'stl' / 'duz-maket.stl')
    ours, reference = peaks(flat), peaks(v83)
    # Maket dolu gövdedir: v83'ün vida ve şarj pimi delikleri maketinkinde kapalı, bu yüzden basınç %1'e kadar ayrılabilir.
    flat_error = max(abs(ours[w][t] / reference[w][t] - 1) for w in ours for t in ours[w])
    phantom_error = {}
    for w in PHANTOMS:
        a, b = ellipse(w)
        mesh = trimesh.load(BASE / 'stl' / f'fantom-{w}.stl', force='mesh')
        v = mesh.vertices
        v = v[v[:, 1] > -b + LAYER_MM + 3.01]                          # alttaki düzlük dışında
        phantom_error[w] = round(float(np.abs(wear.normal_height(v[:, 0], v[:, 1] - b, a, b) - LAYER_MM).max()), 4)
    mass = parts['duz-maket']['slicer']['mass_g']
    checks = {
        'parts_watertight': all(p['watertight'] for p in parts.values()),
        'slicer_quiet': not any(p['slicer'].get('warnings') for p in parts.values()),
        'flat_mass_g': {'flat': mass, 'v84': v84, 'worst_difference': round(max(abs(mass - m) for m in v84.values()), 2)},
        'flat_same_pressure_as_v83': {'flat': ours, 'v83': reference, 'worst_relative_difference': round(flat_error, 4)},
        'phantom_surface_error_mm': phantom_error,
    }
    ok = (checks['parts_watertight'] and checks['slicer_quiet'] and checks['flat_mass_g']['worst_difference'] <= MASS_TOL_G
          and flat_error <= 0.01 and max(phantom_error.values()) <= 0.02)
    report = {'note': 'Çizim, dilimleme ve model denetimi; baskı ya da basınç ölçümü değildir.', 'ok': ok, 'layer_mm': LAYER_MM,
              'ellipse_semi_axes_mm': {w: [round(float(v), 3) for v in ellipse(w)] for w in PHANTOMS}, 'parts': parts, 'checks': checks}
    (BASE / 'check.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    for name, p in parts.items():
        s = p['slicer']
        print(f"{name:14s} {p['size_mm']} mm, doluluk %{s['infill_pct']:g}, {s['mass_g']} g, {s['print_time']} {s.get('warnings') or ''}")
    print(json.dumps(checks, ensure_ascii=False))
    print('SONUÇ:', 'GEÇTİ' if ok else 'KALDI')
    return 0 if ok else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--model', type=float, metavar='SERTLİK', help='yalnız model tahminini yazdır (kPa/mm)')
    args = parser.parse_args()
    if args.model is not None:
        if not 1 <= args.model <= 1000:
            parser.error('sertlik 1–1000 kPa/mm olmalı')
        return model(args.model)
    openscad, slicer = os.environ.get('OPENSCAD'), os.environ.get('PRUSA_SLICER')
    if not (openscad and slicer):
        parser.error('OPENSCAD ve PRUSA_SLICER ortam değişkenleri gerekli')
    return build(openscad, slicer)


if __name__ == '__main__':
    sys.exit(main())
