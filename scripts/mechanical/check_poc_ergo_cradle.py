#!/usr/bin/env python3
"""PoC (v82/v85) kavisli önkol beşiği denetimi: poc_ergo_cradle.scad -> stl/poc85-ergo-cradle.stl.

1. OpenSCAD ile STL'i part="print" olarak yeniden üretir. Geometri kayıtlı STL'den farklıysa stl/'e yazar;
   aynıysa dosyaya dokunmaz (OpenSCAD üçgen sırasını her koşumda değiştirir, içerik aynı kalır).
2. trimesh ile: tek gövde, kapalı (watertight), 0 açık ve 0 manifold olmayan kenar, tutarlı yönlü üçgenler,
   hacim, sınır kutusu; baskı yönünde tablaya değmeyen aşağı bakan yüzler (> 45°, destek ister).
3. r_arm = 36 ve 56 mm çeşitlerini geçici klasörde üretip aynı denetimden geçirir (SCAD 36–56 mm parametrik
   olduğunu söylüyor; dışı assert ile reddedilir).
4. Konfor modeli (wear_comfort_check.poc_ergo_cradle_design) ile STL'in cilde bakan yüzünü karşılaştırır:
   x istasyonlarında Y boyu, y istasyonlarında X eni (fark > 1 mm hata), alan/örtüşme ve alt yüz yüksekliği.
   Böylece model ile CAD birbirinden kopamaz. SCAD'in yazdırdığı pah açısı da modelinkiyle karşılaştırılır.
5. PrusaSlicer + REHBER-PETG-0.4mm.ini ile dilimler (desteksiz ve otomatik destekli); filament kütlesi,
   süre ve uyarılar yazılır. Desteksiz kütle modeldeki CRADLE_PRINTED_MASS_G ile karşılaştırılır (±0,5 g).
Çıktı: mechanical/v85-poc-ses/cradle-check.json (yalnız iki araç da bulunduğunda yazılır).

Araçlar: OPENSCAD ve PRUSA ortam değişkenleri (varsayılan /tmp/rehber-build-tools/kicad/usr/bin/...). Bu makinede
.tools/cad-debs/*.deb dosyaları `dpkg-deb -x` ile geçici bir klasöre açılır (bkz. mechanical/v85-poc-ses/README.md).
Araç yoksa açıkça yazar, yapılabilen denetimleri kayıtlı STL üzerinde yapar ve JSON'u yazmaz; --strict verilirse
araç eksikliği de hata (çıkış 1) sayılır. Geometri denetimi başarısızsa her durumda çıkış 1'dir.

  OPENSCAD=<klasör>/usr/bin/openscad PRUSA=<klasör>/usr/bin/prusa-slicer \\
    .tools/placement-python/bin/python scripts/mechanical/check_poc_ergo_cradle.py [--strict]
"""
import sys as _rehber_sys
from pathlib import Path as _RehberPath

_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [
    str(_rehber_scripts / _n)
    for _n in ('common', 'hardware', 'mechanical', 'firmware', 'release', 'tests', 'android')
]
from script_paths import script_path as _script_path  # noqa: E402,F401

import argparse  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
from pathlib import Path  # noqa: E402
import re  # noqa: E402
import subprocess  # noqa: E402
import sys  # noqa: E402
import tempfile  # noqa: E402

import numpy as np  # noqa: E402
import trimesh  # noqa: E402

import wear_comfort_check as w  # noqa: E402

R = Path(__file__).resolve().parents[2]
M = R / 'mechanical' / 'v85-poc-ses'
SCAD = M / 'poc_ergo_cradle.scad'
STL = M / 'stl' / 'poc85-ergo-cradle.stl'
INI = M / 'REHBER-PETG-0.4mm.ini'
OUT = M / 'cradle-check.json'
OPENSCAD = os.environ.get('OPENSCAD', '/tmp/rehber-build-tools/kicad/usr/bin/openscad')
PRUSA = os.environ.get('PRUSA', '/tmp/rehber-build-tools/kicad/usr/bin/prusa-slicer')

R_ARM_VARIANTS = (36.0, 56.0)
EXTENT_TOL_MM = 1.0       # model ile STL'in cilt tarafı boy/en farkı
Z_TOL_MM = 0.15           # ortak hücrelerde alt yüz yüksekliği farkı (ter kanalı derinliği dahil)
IOU_MIN = 0.97            # cilt tarafı ayak izi örtüşmesi
CHAMFER_TOL_DEG = 0.05
MASS_TOL_G = 0.5
OVERHANG_COS = 0.7071     # yatayla 45°'den yatık aşağı bakan yüz


def tool_env(binary):
    k = Path(binary).parents[1]
    return {**os.environ, 'QT_QPA_PLATFORM': 'offscreen',
            'LD_LIBRARY_PATH': f'{k}/lib:{k}/lib/x86_64-linux-gnu:' + os.environ.get('LD_LIBRARY_PATH', '')}


def tool_found(binary):
    p = Path(binary)
    return p.is_file() and os.access(p, os.X_OK)


def tool_version(binary, flag):
    q = subprocess.run([binary, flag], capture_output=True, text=True, env=tool_env(binary), timeout=60)
    lines = (q.stdout + q.stderr).strip().splitlines()
    return lines[0].strip() if lines else '?'


def run_openscad(out_stl, r_arm=None):
    args = [OPENSCAD, '-o', str(out_stl), '-D', 'part="print"']
    if r_arm is not None:
        args += ['-D', f'r_arm={r_arm:g}']
    q = subprocess.run(args + [str(SCAD)], capture_output=True, text=True, env=tool_env(OPENSCAD), timeout=600)
    log = q.stdout + q.stderr
    m = re.search(r'ECHO: CHAMFER_DEG = ([\d.]+)', log)
    warn = [ln.strip() for ln in log.splitlines() if re.match(r'^(WARNING|ERROR)', ln.strip())]
    return {'rc': q.returncode, 'chamfer_deg_echo': float(m.group(1)) if m else None, 'warnings': warn}


def face_set(mesh):
    """Üçgen sırasından bağımsız geometri imzası (köşeler 1e-4 mm'ye yuvarlanır)."""
    tris = np.round(mesh.vertices[mesh.faces], 4) + 0.0   # -0.0 -> 0.0
    return sorted(tuple(sorted(map(tuple, t.tolist()))) for t in tris)


def body_count(mesh):
    """Kenar paylaşan üçgenlerden bağlı bileşen sayısı (union-find; networkx/scipy gerekmez)."""
    parent = list(range(len(mesh.faces)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for a, b in mesh.face_adjacency:
        ra, rb = find(int(a)), find(int(b))
        if ra != rb:
            parent[ra] = rb
    return len({find(i) for i in range(len(mesh.faces))})


def mesh_report(mesh):
    _, counts = np.unique(mesh.edges_sorted, axis=0, return_counts=True)
    n = mesh.face_normals
    zmin = mesh.triangles[:, :, 2].min(axis=1)
    zmax = mesh.triangles[:, :, 2].max(axis=1)
    over = (n[:, 2] < -OVERHANG_COS) & (zmin > 0.05)
    bed = (n[:, 2] < -0.999) & (zmax <= 0.05)
    r = {
        'faces': int(len(mesh.faces)),
        'bodies': body_count(mesh),
        'watertight': bool(mesh.is_watertight),
        'winding_consistent': bool(mesh.is_winding_consistent),
        'open_edges': int(np.sum(counts == 1)),
        'nonmanifold_edges': int(np.sum(counts > 2)),
        'volume_mm3': round(float(mesh.volume), 1),
        'bbox_min_mm': [round(float(x), 3) for x in mesh.bounds[0]],
        'bbox_max_mm': [round(float(x), 3) for x in mesh.bounds[1]],
        'size_mm': [round(float(x), 3) for x in mesh.extents],
        'print_orientation': {
            'bed_contact_area_mm2': round(float(mesh.area_faces[bed].sum()), 1),
            'unsupported_overhang_area_mm2': round(float(mesh.area_faces[over].sum()), 1),
            'unsupported_overhang_z_mm': sorted({round(float(z), 2) for z in mesh.triangles_center[over, 2]}),
        },
    }
    r['ok'] = (r['bodies'] == 1 and r['watertight'] and r['winding_consistent'] and r['open_edges'] == 0
               and r['nonmanifold_edges'] == 0 and r['volume_mm3'] > 0)
    return r


def skin_faces(mesh, r_arm):
    """Cilde bakan yüz üçgenleri: bütün köşeleri önkol silindirinde ya da bir ter kanalı elipsinde olanlar.

    Bu sınıflama yalnız SCAD'in yüzey tanımlarını kullanır (silindir r_arm, kanal elipsleri), modelin ayak izini değil.
    """
    c = w.CRADLE_SCAD
    v = mesh.vertices
    dist = np.hypot(v[:, 0], v[:, 2] + r_arm)
    on = (dist >= r_arm - 0.02) & (dist <= r_arm + 0.005)    # 144 köşeli silindir: yüz sehimi ≈0,011 mm
    ca, cb = c['channel_semi_axes_mm']
    e = c['channel_axis_inset_mm']
    for ang in np.radians(c['channel_angles_deg']):
        cx, cz = (r_arm - e) * np.sin(ang), (r_arm - e) * np.cos(ang) - r_arm
        u = (v[:, 0] - cx) * np.cos(ang) - (v[:, 2] - cz) * np.sin(ang)
        t = (v[:, 0] - cx) * np.sin(ang) + (v[:, 2] - cz) * np.cos(ang)
        q = np.hypot(u / ca, t / cb)
        on |= (q >= 0.97) & (q <= 1.01)                         # 16 köşeli elips: yüzler ≈%2 içeride
    return on[mesh.faces].all(axis=1) & (mesh.face_normals[:, 2] < 0)


def model_vs_stl(print_mesh, r_arm):
    """Baskı yönündeki STL'i beşik yönüne çevirip cilt tarafını konfor modeliyle karşılaştırır."""
    design, geo = w.poc_ergo_cradle_design(r_arm)
    c = w.CRADLE_SCAD
    seat_top = c['base_min_t'] + c['lip_h']
    m = print_mesh.copy()
    # part="print": rotate([180,0,0]) translate([0,0,-(SEAT_Z+LIP_H)]) -> tersi; kasa Y 0..OUT_Y (model ızgarası)
    m.apply_transform(np.array([[1.0, 0, 0, 0], [0, -1.0, 0, geo['out_y'] / 2], [0, 0, -1.0, seat_top], [0, 0, 0, 1.0]]))
    sel = skin_faces(m, r_arm)
    skin_mesh = m.submesh([np.where(sel)[0]], append=True)
    bottom, _ = w.raster_heightmaps([skin_mesh], design['xs'], design['ys'])
    stl_skin = np.isfinite(bottom)
    mod_skin = np.isfinite(design['bottom'])
    xs, ys = design['xs'], design['ys']
    yc = geo['out_y'] / 2
    e_stl = w.skin_extents(xs, ys, stl_skin, w.CRADLE_X_STATIONS, w.CRADLE_Y_OFFSETS, yc)
    e_mod = w.skin_extents(xs, ys, mod_skin, w.CRADLE_X_STATIONS, w.CRADLE_Y_OFFSETS, yc)
    diffs = []
    for kind in ('length_y_at_x', 'width_x_at_y'):
        for k in e_mod[kind]:
            diffs.append(abs(e_stl[kind][k] - e_mod[kind][k]))
    both = stl_skin & mod_skin
    z_diff = float(np.max(np.abs(bottom[both] - design['bottom'][both]))) if both.any() else float('inf')
    iou = float(np.sum(both) / max(1, np.sum(stl_skin | mod_skin)))
    da = w.GRID * w.GRID
    r = {
        'r_arm_mm': r_arm,
        'stl_skin_faces': int(np.sum(sel)),
        'stl_extents_mm': e_stl,
        'model_extents_mm': e_mod,
        'max_extent_difference_mm': round(max(diffs), 2),
        'stl_skin_area_mm2': round(float(np.sum(stl_skin)) * da, 1),
        'model_skin_area_mm2': round(float(np.sum(mod_skin)) * da, 1),
        'footprint_iou': round(iou, 4),
        'max_bottom_z_difference_mm': round(z_diff, 3),
        'model_arch_length_mm': round(geo['arch_len'], 2),
        'model_channel_depth_mm': round(geo['channel_depth'], 3),
        'model_chamfer_deg': round(geo['chamfer_deg_from_horizontal'], 2),
    }
    r['ok'] = (r['max_extent_difference_mm'] <= EXTENT_TOL_MM and z_diff <= Z_TOL_MM and iou >= IOU_MIN)
    return r


def hms(t):
    s = 0
    for v, u in re.findall(r'(\d+)([dhms])', t or ''):
        s += int(v) * {'d': 86400, 'h': 3600, 'm': 60, 's': 1}[u]
    return s


def slice_stl(stl, gcode, extra):
    env = tool_env(PRUSA)
    info = subprocess.run([PRUSA, '--info', str(stl)], capture_output=True, text=True, env=env, timeout=600).stdout
    man = re.search(r'^manifold = (\w+)', info, re.M)
    size_z = re.search(r'^size_z = ([\d.]+)', info, re.M)
    q = subprocess.run([PRUSA, '--load', str(INI)] + extra + ['--export-gcode', '-o', str(gcode), str(stl)],
                       capture_output=True, text=True, env=env, timeout=3600)
    noise = re.compile(r'^\d+ => |^Slicing result exported|^\s*$|' + re.escape(stl.name) + '$')
    warn = [ln.strip() for ln in (q.stdout + q.stderr).splitlines() if not noise.search(ln.strip())]
    r = {'args': extra, 'rc': q.returncode, 'manifold': bool(man and man.group(1) == 'yes'),
         'size_z_mm': float(size_z.group(1)) if size_z else None, 'warnings': warn}
    if q.returncode == 0 and gcode.exists():
        g = gcode.read_text(errors='replace')
        zs = [float(z) for z in re.findall(r'^;Z:([\d.]+)', g, re.M)]
        t = re.search(r'estimated printing time \(normal mode\) = (.*)', g)
        f = re.search(r'filament used \[g\] = ([\d.]+)', g)
        fc = re.search(r'filament used \[cm3\] = ([\d.]+)', g)
        fd = re.search(r'^; fill_density = (.*)$', g, re.M)
        fp = re.search(r'^; fill_pattern = (.*)$', g, re.M)
        r.update({
            'layers': len(zs), 'top_z_mm': max(zs) if zs else 0.0,
            'time': t.group(1).strip() if t else None, 'time_s': hms(t.group(1)) if t else 0,
            'filament_g': float(f.group(1)) if f else 0.0,
            'filament_cm3': float(fc.group(1)) if fc else 0.0,
            'fill': f"{fd.group(1).strip() if fd else '?'} {fp.group(1).strip() if fp else ''}".strip(),
            'support_extrusions': bool(re.search(r'^;TYPE:Support material', g, re.M)),
        })
    r['sliced'] = (r['rc'] == 0 and r['manifold'] and r.get('layers', 0) > 0 and r['size_z_mm'] is not None
                   and abs(r.get('top_z_mm', 0.0) - r['size_z_mm']) <= 0.2)
    return r


def main(argv=None):
    ap = argparse.ArgumentParser(description='PoC kavisli önkol beşiği denetimi (OpenSCAD + trimesh + PrusaSlicer).')
    ap.add_argument('--strict', action='store_true',
                    help='OpenSCAD veya PrusaSlicer bulunamazsa da 1 ile çık (varsayılan: uyar, atla, 0)')
    args = ap.parse_args(argv)

    have_scad = tool_found(OPENSCAD)
    have_prusa = tool_found(PRUSA)
    missing = []
    if not have_scad:
        missing.append(f'OpenSCAD bulunamadı: {OPENSCAD} (OPENSCAD=<yol> verin)')
    if not have_prusa:
        missing.append(f'PrusaSlicer bulunamadı: {PRUSA} (PRUSA=<yol> verin)')
    for msg in missing:
        print('UYARI: ' + msg)
    if missing:
        print('UYARI: araçlar .tools/cad-debs/*.deb içinde; `dpkg-deb -x <deb> <klasör>` ile açın '
              '(mechanical/v85-poc-ses/README.md). Eksik adımlar atlanıyor; cradle-check.json yazılmayacak.')

    out = {'status': 'V85_POC_ERGO_CRADLE_CHECK', 'scad': str(SCAD.relative_to(R)), 'stl': str(STL.relative_to(R)),
           'criteria': {'extent_tolerance_mm': EXTENT_TOL_MM, 'bottom_z_tolerance_mm': Z_TOL_MM,
                        'footprint_iou_min': IOU_MIN, 'chamfer_tolerance_deg': CHAMFER_TOL_DEG,
                        'mass_tolerance_g': MASS_TOL_G,
                        'overhang_rule': 'baskı yönünde yatayla 45°den yatık, tablaya değmeyen aşağı bakan yüz'},
           'tools': {}}
    ok = True
    with tempfile.TemporaryDirectory(prefix='rehber-cradle-') as tmp:
        tmp = Path(tmp)
        # 1) STL'i yeniden üret
        regen = {'regenerated': False}
        if have_scad:
            out['tools']['openscad'] = tool_version(OPENSCAD, '--version')
            fresh = tmp / 'cradle-46.stl'
            sc = run_openscad(fresh)
            regen.update({'regenerated': sc['rc'] == 0 and fresh.exists(), 'openscad_rc': sc['rc'],
                          'openscad_warnings': sc['warnings'], 'chamfer_deg_echo': sc['chamfer_deg_echo']})
            if regen['regenerated']:
                new_mesh = trimesh.load(fresh, force='mesh')
                same = STL.exists() and face_set(new_mesh) == face_set(trimesh.load(STL, force='mesh'))
                regen['geometry_changed'] = not same
                if not same:
                    STL.parent.mkdir(parents=True, exist_ok=True)
                    STL.write_bytes(fresh.read_bytes())
                    print(f'STL güncellendi: {STL.relative_to(R)}')
            ok &= regen['regenerated'] and not sc['warnings']
        if not STL.exists():
            print(f'HATA: {STL.relative_to(R)} yok')
            return 1
        out['stl_regeneration'] = regen

        # 2) Kayıtlı (ya da yeni yazılan) STL'in ağ denetimi ve 4) modelle karşılaştırma
        main_mesh = trimesh.load(STL, force='mesh')
        out['mesh'] = mesh_report(main_mesh)
        out['model_vs_stl'] = model_vs_stl(main_mesh, w.CRADLE_R_ARM)
        geo46 = w.cradle_geometry(w.CRADLE_R_ARM)
        if regen.get('chamfer_deg_echo') is not None:
            out['model_vs_stl']['scad_chamfer_deg'] = regen['chamfer_deg_echo']
            out['model_vs_stl']['ok'] &= abs(regen['chamfer_deg_echo'] - geo46['chamfer_deg_from_horizontal']) <= CHAMFER_TOL_DEG
        ok &= out['mesh']['ok'] and out['model_vs_stl']['ok']

        # 3) r_arm çeşitleri (geçici klasörde)
        if have_scad:
            variants = {}
            for ra in R_ARM_VARIANTS:
                p = tmp / f'cradle-{ra:g}.stl'
                sc = run_openscad(p, ra)
                v = {'openscad_rc': sc['rc'], 'openscad_warnings': sc['warnings'], 'chamfer_deg_echo': sc['chamfer_deg_echo']}
                if sc['rc'] == 0 and p.exists():
                    vm = trimesh.load(p, force='mesh')
                    v['mesh'] = mesh_report(vm)
                    v['model_vs_stl'] = model_vs_stl(vm, ra)
                    g = w.cradle_geometry(ra)
                    v['model_vs_stl']['ok'] &= (sc['chamfer_deg_echo'] is not None and abs(
                        sc['chamfer_deg_echo'] - g['chamfer_deg_from_horizontal']) <= CHAMFER_TOL_DEG)
                    v['ok'] = v['mesh']['ok'] and v['model_vs_stl']['ok'] and not sc['warnings']
                else:
                    v['ok'] = False
                variants[f'{ra:g}'] = v
                ok &= v['ok']
            # Aralık dışı değer reddedilmeli (assert)
            bad = run_openscad(tmp / 'cradle-30.stl', 30.0)
            variants['assert_rejects_r_arm_30'] = bad['rc'] != 0
            ok &= variants['assert_rejects_r_arm_30']
            out['r_arm_variants'] = variants

        # 5) Dilimleme
        if have_prusa:
            out['tools']['prusa_slicer'] = tool_version(PRUSA, '--help')
            plain = slice_stl(STL, tmp / 'cradle.gcode', [])
            sup = slice_stl(STL, tmp / 'cradle-support.gcode', ['--support-material', '--support-material-auto'])
            mass = plain.get('filament_g', 0.0)
            out['slice'] = {
                'config': INI.name,
                'no_support': plain,
                'auto_support': sup,
                'printed_mass_g': mass,
                'model_mass_assumption_g': w.CRADLE_PRINTED_MASS_G,
                'mass_matches_model': abs(mass - w.CRADLE_PRINTED_MASS_G) <= MASS_TOL_G,
                'needs_support': bool(plain['warnings']),
                'note': 'Baskı yönünde (kasa dudağı tablada) kasa oturma tabanı köprü/tavan kalır; PrusaSlicer '
                        'desteksiz dilimde kararlılık uyarısı verir. Otomatik destekli dilim uyarısızsa geçer. '
                        'Parça kütlesi desteksiz dilimin kütlesidir (destek söküldükten sonra kalan).',
            }
            s_ok = (plain['sliced'] and sup['sliced'] and not sup['warnings'] and out['slice']['mass_matches_model'])
            out['slice']['ok'] = s_ok
            ok &= s_ok

    complete = have_scad and have_prusa
    out['all_ok'] = bool(ok) and complete
    out['physical_test'] = False
    out['note'] = ('Geometri ve dilim denetimi; baskı, kasaya geçme ve kolda giyim denenmedi. '
                   'r_arm çeşitleri geçici klasörde üretilir, stl/ altına yazılmaz.')

    mr = out['mesh']
    print(f"STL: {mr['bodies']} gövde, kapalı {mr['watertight']}, açık kenar {mr['open_edges']}, "
          f"manifold olmayan kenar {mr['nonmanifold_edges']}, hacim {mr['volume_mm3'] / 1000:.2f} cm³, "
          f"boyut {mr['size_mm']} mm, desteksiz tavan {mr['print_orientation']['unsupported_overhang_area_mm2']} mm²")
    mv = out['model_vs_stl']
    print(f"model ↔ STL (r_arm {mv['r_arm_mm']:g}): en büyük boy/en farkı {mv['max_extent_difference_mm']} mm, "
          f"örtüşme {mv['footprint_iou']}, alt yüz z farkı {mv['max_bottom_z_difference_mm']} mm -> "
          f"{'OK' if mv['ok'] else 'HATA'}")
    for k, v in out.get('r_arm_variants', {}).items():
        if isinstance(v, dict):
            vm = v.get('mesh', {})
            print(f"r_arm {k}: {vm.get('bodies')} gövde, kapalı {vm.get('watertight')}, açık {vm.get('open_edges')}, "
                  f"hacim {vm.get('volume_mm3', 0) / 1000:.2f} cm³, pah {v.get('chamfer_deg_echo')}°, model farkı "
                  f"{v.get('model_vs_stl', {}).get('max_extent_difference_mm')} mm -> {'OK' if v['ok'] else 'HATA'}")
    if 'assert_rejects_r_arm_30' in out.get('r_arm_variants', {}):
        print(f"r_arm 30 assert ile reddedildi: {out['r_arm_variants']['assert_rejects_r_arm_30']}")
    if 'slice' in out:
        s = out['slice']
        print(f"PrusaSlicer ({s['config']}, {s['no_support'].get('fill')}): desteksiz {s['no_support'].get('filament_g')} g "
              f"{s['no_support'].get('time')} uyarı {s['no_support']['warnings']}; otomatik destekli "
              f"{s['auto_support'].get('filament_g')} g {s['auto_support'].get('time')} uyarı {s['auto_support']['warnings']}; "
              f"model kütlesi {s['model_mass_assumption_g']} g -> {'OK' if s['ok'] else 'HATA'}")

    if complete:
        OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
        print(f"yazıldı: {OUT.relative_to(R)}; all_ok {out['all_ok']}")
        return 0 if out['all_ok'] else 1
    if not ok:
        return 1
    return 1 if args.strict else 0


if __name__ == '__main__':
    sys.exit(main())
