#!/usr/bin/env python3
"""1. prototipin (v82) takılıp çıkarılan kamera kapağı: STL üretir, dilimler, denetler.

Denetimler: gövde kapalı mı; kasaya, tambura (bütün açılar ve boşluklar), şerit kabloya, tuşlara değiyor mu;
yaylı diller yüzlere biniyor mu; mercek tamburun -45°, 0° ve +45° konumunda kapağın dışını görüyor mu.
Çıktı: mechanical/kamera-kapagi/check.json. Baskı değildir.

Kullanım:
  OPENSCAD=<openscad> PRUSA_SLICER=<prusa-slicer> .tools/placement-python/bin/python scripts/mechanical/kamera_kapagi.py
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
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

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'mechanical' / 'kamera-kapagi'
SCAD = BASE / 'kamera_kapagi.scad'
CASE = ROOT / 'mechanical' / 'v82-poc-dilimlenmis' / 'poc82.scad'
TARGETS = ('kasa-kapali', 'kasa-acik', 'tambur', 'serit-kablo', 'tuslar', 'servo', 'kart', 'vidalar')

# v82 çiziminden: tambur ekseni, mercek yüzünün eksene uzaklığı, kameranın x'i, tambur penceresinin yarı eni ve derinliği
AXIS_Y, AXIS_Z, LENS_R, CAM_X, DRUM_R = 9.0, 27.0, 6.0, 40.75, 6.5
HALF_VIEW_DEG = 40   # glass.py'nin 54° × 41° varsayımının köşesi 32°; pay bırakıldı (modülün açısı ölçülmedi)


def openscad(binary, out, **variables):
    args = [x for k, v in variables.items() for x in ('-D', f'{k}={json.dumps(v)}')]
    proc = subprocess.run([binary, '-o', str(out), *args, str(SCAD)], env=maket.tool_env(binary),
                          capture_output=True, text=True, timeout=1800)
    if 'Current top level object is empty' in proc.stderr:
        return None
    if proc.returncode or not Path(out).exists():
        raise RuntimeError(f'{variables}: OpenSCAD hatası\n{proc.stderr[-800:]}')
    return out


def volume(binary, **variables):
    with tempfile.TemporaryDirectory() as td:
        out = openscad(binary, Path(td) / 'out.stl', **variables)
        return 0.0 if out is None else round(abs(float(trimesh.load(out, force='mesh').volume)), 4)


def view_rays(angle):
    """Merceğin orta noktasından, görüş konisinin içindeki yönler; tambur `angle` derece dönmüş."""
    a = np.radians(angle)
    turn = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    origin = np.array([CAM_X, AXIS_Y, AXIS_Z]) + turn @ [0, 0, LENS_R]
    rays = [[0, 0, 1]]
    for off in np.radians(np.arange(4, HALF_VIEW_DEG + 1, 4)):
        for around in np.radians(np.arange(0, 360, 10)):
            rays.append([np.sin(off) * np.cos(around), np.sin(off) * np.sin(around), np.cos(off)])
    return origin, np.array(rays) @ turn.T


def open_view(mesh, angle):
    """Görüş yönlerinin kapağa çarpmadan geçen oranı (0 = tamamı örtülü)."""
    origin, rays = view_rays(angle)
    v0, v1, v2 = (mesh.triangles[:, i] for i in range(3))
    e1, e2, s = v1 - v0, v2 - v0, origin - v0
    free = 0
    for ray in rays:
        h = np.cross(ray, e2)
        det = np.einsum('ij,ij->i', e1, h)
        with np.errstate(divide='ignore', invalid='ignore'):
            u = np.einsum('ij,ij->i', s, h) / det
            q = np.cross(s, e1)
            v = (q @ ray) / det
            t = np.einsum('ij,ij->i', e2, q) / det
            hit = (np.abs(det) > 1e-9) & (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9) & (t > 1e-6)
        free += not hit.any()
    return round(free / len(rays), 4)


def main():
    scad, slicer = os.environ.get('OPENSCAD'), os.environ.get('PRUSA_SLICER')
    if not (scad and slicer):
        raise SystemExit('OPENSCAD ve PRUSA_SLICER ortam değişkenleri gerekli')
    worn, bed = BASE / 'stl' / 'kamera-kapagi-takili.stl', BASE / 'stl' / 'kamera-kapagi.stl'
    with ThreadPoolExecutor(6) as pool:
        parts = [pool.submit(openscad, scad, worn, parca='takili'), pool.submit(openscad, scad, bed, parca='baski')]
        clash = {t: pool.submit(volume, scad, parca='carp', hedef=t) for t in TARGETS}
        lowered = {t: pool.submit(volume, scad, parca='carp', hedef=t, kaydir=2) for t in ('kasa-kapali', 'tambur')}
        spring = pool.submit(volume, scad, parca='yay')
        [p.result() for p in parts]
        clash = {t: f.result() for t, f in clash.items()}
        lowered = {t: f.result() for t, f in lowered.items()}
        spring = spring.result()
    mesh, printed = trimesh.load(worn, force='mesh'), trimesh.load(bed, force='mesh')
    mass, duration, warnings = maket.slice_mass(slicer, bed, 40.0)
    view = {str(a): open_view(mesh, a) for a in (-45, 0, 45)}
    ok = (mesh.is_watertight and printed.is_watertight and not any(clash.values()) and spring > 0
          and all(lowered.values())
          and not any(view.values()) and not warnings)
    report = {'note': 'Çizim ve dilimleme denetimi; baskı ya da takma denemesi değildir.', 'ok': bool(ok),
              'size_mm': [round(float(v), 2) for v in mesh.extents], 'clash_mm3': clash, 'control_lowered_2mm_clash_mm3': lowered,
              'spring_contact_mm3': spring,
              'open_view_fraction': view, 'half_view_deg': HALF_VIEW_DEG,
              'slicer': {'infill_pct': 40.0, 'mass_g': mass, 'print_time': duration, 'warnings': warnings},
              'sha256': {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in (SCAD, CASE, worn, bed)}}
    (BASE / 'check.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in report.items() if k != 'sha256'}, ensure_ascii=False, indent=1))
    print('SONUÇ:', 'GEÇTİ' if ok else 'KALDI')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
