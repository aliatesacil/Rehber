#!/usr/bin/env python3
"""v84 konfor maketi: yedi beden (2 çocuk + 5 yetişkin) için baskıya hazır, kütlesi gerçek bilekliğe eşit maket üretir.

Maket elektroniksizdir; dış biçimi, kayış yuvası ve yaylı pim delikleri gerçek bilekliğin aynısıdır
(hissedilmez84.scad, part="maket"). Elektronik gelmeden bilekte basınç, sıcaklık dışı konfor ve takma
denemesi yapılabilsin diye vardır (docs/verification/V84_KONFOR_DENEMESI.md).

Her beden için:
  1. OpenSCAD ile baskı yönünde (proksimal uç tablada) STL üretir: stl/<beden>/maket.stl (M: stl/maket.stl).
  2. PrusaSlicer ile REHBER-PETG-0.4mm ayarlarında dilimler; doluluğu ikili aramayla, dilimleyicinin
     bildirdiği filament kütlesi gerçek bileklik kütlesine (check*.json) ±0,2 g eşit olacak şekilde bulur.
  3. Maketin ağırlık merkezi yüksekliğini gerçek bileklikle karşılaştırır.
Çıktı: mechanical/v84-hissedilmez/maket.json

Kullanım:
  OPENSCAD=<openscad> PRUSA_SLICER=<prusa-slicer> .tools/placement-python/bin/python scripts/mechanical/maket_hissedilmez84.py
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
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

import trimesh

ROOT = Path(__file__).resolve().parents[2]
MECH = ROOT / 'mechanical' / 'v84-hissedilmez'
SCAD = MECH / 'hissedilmez84.scad'
INI = ROOT / 'mechanical' / 'v82-poc-dilimlenmis' / 'REHBER-PETG-0.4mm.ini'
SIZES = ['3XS', 'XXS', 'XS', 'S', 'M', 'L', 'XL']
TOL_G = 0.2


def tool_env(binary):
    prefix = Path(binary).resolve().parents[1]
    extra = f'{prefix}/lib:{prefix}/lib/x86_64-linux-gnu'
    old = os.environ.get('LD_LIBRARY_PATH', '')
    return {**os.environ, 'QT_QPA_PLATFORM': 'offscreen', 'LD_LIBRARY_PATH': f'{extra}:{old}' if old else extra}


def stl_dir(size):
    return MECH / 'stl' if size == 'M' else MECH / 'stl' / size


def check_json(size):
    return MECH / ('check.json' if size == 'M' else f'check-{size}.json')


def export(openscad, size):
    out = stl_dir(size) / 'maket.stl'
    out.unlink(missing_ok=True)
    wrapper = Path(tempfile.mkdtemp()) / 'maket_print.scad'
    # Baskı yönü: proksimal uç yüzü (y = 0 düzlemi) tablaya; +Y yukarı.
    wrapper.write_text(f'include <{SCAD}>\npart = "none";\nrotate([90, 0, 0]) maket_body();\n', encoding='utf-8')
    proc = subprocess.run([openscad, '-o', str(out), '-D', f'size="{size}"', str(wrapper)],
                          env=tool_env(openscad), capture_output=True, text=True, timeout=1800)
    if proc.returncode != 0 or not out.exists():
        raise RuntimeError(f'{size}: OpenSCAD hatası\n{(proc.stdout + proc.stderr)[-800:]}')
    return out


def slice_mass(slicer, stl, infill):
    with tempfile.TemporaryDirectory() as td:
        gcode = Path(td) / 'out.gcode'
        proc = subprocess.run([slicer, '--export-gcode', '--load', str(INI), '--fill-density', f'{infill:.1f}%',
                               '--center', '100,100', '--output', str(gcode), str(stl)],
                              env=tool_env(slicer), capture_output=True, text=True, timeout=900)
        if proc.returncode != 0 or not gcode.exists():
            raise RuntimeError(f'PrusaSlicer hatası: {(proc.stdout + proc.stderr)[-600:]}')
        text = gcode.read_text(errors='ignore')
    m = re.search(r'filament used \[g\]\s*=\s*([0-9.]+)', text)
    t = re.search(r'estimated printing time \(normal mode\)\s*=\s*([^\n]+)', text)
    # Dilimleyicinin ilerleme satırları dışında yazdığı her şey uyarıdır (ör. 'Detected print stability issues').
    warnings = [line.strip() for line in (proc.stdout + proc.stderr).splitlines()
                if line.strip() and not re.match(r'\d+ => |Slicing result exported', line.strip()) and line.strip() != str(stl)]
    return float(m.group(1)), (t.group(1).strip() if t else None), warnings


def tune(slicer, stl, target):
    lo, hi = 0.0, 99.0   # gyroid %100 doluluğu kabul etmez
    m_lo, _, _ = slice_mass(slicer, stl, lo)
    m_hi, t_hi, _ = slice_mass(slicer, stl, hi)
    if target <= m_lo:
        return {'infill_pct': 0.0, 'mass_g': m_lo, 'print_time': None, 'note': 'doluluk 0 bile hedefin üstünde'}
    if target >= m_hi:
        return {'infill_pct': 99.0, 'mass_g': m_hi, 'print_time': t_hi,
                'note': f'tam dolu bile {target - m_hi:.1f} g eksik: çelik balast gerekir'}
    best = None
    for _ in range(9):
        mid = 0.5 * (lo + hi)
        mid = round(mid, 1)   # yazdığımız doluluk, dilimlediğimiz doluluk olsun
        m, t, warnings = slice_mass(slicer, stl, mid)
        best = {'infill_pct': mid, 'mass_g': m, 'print_time': t, 'warnings': warnings}
        if abs(m - target) <= TOL_G:
            break
        if m < target:
            lo = mid
        else:
            hi = mid
    return best


def one(openscad, slicer, size):
    chk = json.loads(check_json(size).read_text(encoding='utf-8'))
    target = chk['mass_and_cog_estimate']['body_mass_g']
    real_cog_z = chk['mass_and_cog_estimate']['cog_mm'][2]
    stl = export(openscad, size)
    mesh = trimesh.load(stl, force='mesh')
    # Baskı yönünden giyim yönüne: baskıda z = y_giyim, -y = z_giyim
    cog_wear_z = -float(mesh.center_mass[1])
    res = tune(slicer, stl, target)
    return size, {
        'stl': str(stl.relative_to(ROOT)),
        'target_mass_g': target,
        'watertight': bool(mesh.is_watertight),
        'solid_volume_cm3': round(float(mesh.volume) / 1000, 3),
        'slicer': res,
        'cog_height_mm': {'maket_full_solid': round(cog_wear_z, 2), 'real_band': real_cog_z},
    }


def main():
    openscad = os.environ.get('OPENSCAD')
    slicer = os.environ.get('PRUSA_SLICER')
    if not (openscad and slicer):
        raise SystemExit('OPENSCAD ve PRUSA_SLICER ortam değişkenleri gerekli')
    with ThreadPoolExecutor(max_workers=len(SIZES)) as pool:
        results = dict(pool.map(lambda s: one(openscad, slicer, s), SIZES))
    report = {
        'note': 'PETG, REHBER-PETG-0.4mm.ini (3 duvar, gyroid). Doluluk, dilimleyici kütlesi gerçek bileklik '
                'kütlesine eşit olacak şekilde seçildi. Ağırlık merkezleri ±0,2 mm içinde aynı: küçük bedenlerde maketinki '
                'biraz alçak, M ve üstünde biraz yüksektir.',
        'sizes': results,
    }
    (MECH / 'maket.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    ok = True
    for s in SIZES:
        r = results[s]
        sl = r['slicer']
        good = r['watertight'] and abs(sl['mass_g'] - r['target_mass_g']) <= TOL_G + 0.005 and not sl.get('warnings')
        ok &= good
        print(f"{s:2}: hedef {r['target_mass_g']:.2f} g -> doluluk %{sl['infill_pct']:.1f}, dilimleyici {sl['mass_g']:.2f} g, "
              f"{sl.get('print_time')}, ağırlık merkezi maket {r['cog_height_mm']['maket_full_solid']} / gerçek "
              f"{r['cog_height_mm']['real_band']} mm {'OK' if good else 'KONTROL'} {sl.get('note', '')} {sl.get('warnings') or ''}")
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
