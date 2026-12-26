#!/usr/bin/env python3
"""v84 şarj pedi uçlarının düz kesimi: gövde düzeltmesinin denemesi (FINAL_URUN.md, "Gövdenin bir sonraki düzeltmesi").

Ana çizim (hissedilmez84.scad) değişmez. ped_ucu84.scad onu içine alır, pads() ve charge_springs() modüllerini değiştirir.
Yedi bedende: ana çizimin 4, 5 ve 20 numaralı probları, ped ve taban parçalarının kapalılığı, dış yüzün aynı kalması,
Rev A yerleşimindeki parçalarla kesişim ve iki bilerek bozulan uç.

  .tools/placement-python/bin/python scripts/mechanical/v84_pad_tips.py           ölçer, sonuc.json yazar (openscad PATH'te)
  .tools/placement-python/bin/python scripts/mechanical/v84_pad_tips.py --check   OpenSCAD'siz: kayıt bugünkü girdilere mi ait?

Bu bir çizim hesabıdır: parça basılmadı, yay alınmadı, kuvvet ve temas ölçülmedi.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts' / 'hardware'))
import v84_electronics_budget as budget  # noqa: E402
import v84_rev_a_body as body  # noqa: E402

FOLDER = ROOT / 'mechanical' / 'v84-hissedilmez' / 'ped-ucu-denemesi'
TRIAL, RESULT = FOLDER / 'ped_ucu84.scad', FOLDER / 'sonuc.json'
PROBES = ('4', '5', '20')                               # ped ya da yay geçen problar
BREAK = 0.20                                            # mm: bilerek bozma


def scad_value(text, name):
    """`AD = değer;` atamasının değeri (sayı ya da liste)."""
    return json.loads(re.search(rf'\b{name}\s*=\s*([^;]+);', text).group(1))


MAIN_TEXT = budget.SCAD.read_text(encoding='utf-8')
STEM_D, FLOOR, PAD_Y, ISLAND = (scad_value(MAIN_TEXT, k) for k in ('PAD_STEM_D', 'FLOOR', 'POGO_Y', 'ISL_C'))
BAND_R = scad_value(MAIN_TEXT, 'ISL_OPEN') / 2 + scad_value(MAIN_TEXT, 'SEAL_LAND')      # körüğün yapışma bandının dış kenarı
TRIM_R = BAND_R + budget.CLEAR_Z
TIP_Z = scad_value(TRIAL.read_text(encoding='utf-8'), 'PED_UCU_Z')
BOARD_Z = budget.geometry()['pcb']['z0']


def gap(x, r):
    """Yeni uçta kart altı ile ped arası: uç düz olduğu için x'e ve bedene bağlı değildir; yeter ki uç tabanın üstünde bitsin."""
    if TIP_Z < math.sqrt((r + FLOOR) ** 2 - x * x) - r:
        raise ValueError('kesim tabanın iç yüzünün altında kalıyor')
    return BOARD_Z - TIP_Z


def old_gap(x, r):
    return BOARD_Z - (math.sqrt((r + FLOOR) ** 2 - x * x) - r)


def tip_centre(x, r):
    """Bileğin yayına dik duran ped gövdesinin ekseni kesim düzlemini nerede deler (x, y)."""
    return (r + TIP_Z) * math.tan(math.asin(x / r)), PAD_Y


# ---------------------------------------------------------------- OpenSCAD
def flat_pads():
    """Deneme çizimindeki flat_pads() modülü, başka bir çizime gömülebilir metin olarak."""
    text = TRIAL.read_text(encoding='utf-8')
    return f'PED_UCU_Z = {TIP_Z}; PAH_R = {TRIM_R}; ' + re.search(r'(module flat_pads\(\).*?\n\})', text, re.S).group(1)


def solve(source, size, *defines):
    """OpenSCAD çıktısı: trimesh gövdesi ya da None (boş)."""
    import trimesh
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / 'a.stl'
        args = [v for d in (f'size="{size}"', *defines) for v in ('-D', d)]
        if not isinstance(source, Path):
            path = Path(tmp) / 'a.scad'
            path.write_text(source, encoding='utf-8')
            source = path
        done = subprocess.run(['openscad', *args, '-o', str(target), str(source)], capture_output=True, text=True)
        if 'Current top level object is empty' in done.stderr:
            return None
        noise = [line for line in done.stderr.splitlines() if ('WARNING' in line or 'ERROR' in line) and 'valid 2-manifold' not in line]
        if done.returncode or noise:
            raise RuntimeError(done.stderr[-2000:])
        return trimesh.load(target)


def volume(mesh):
    """Hacim, ıraksama teoremiyle (mm³); boş çıktı ya da yalnız değen yüzler 0."""
    if mesh is None:
        return 0.0
    t = np.asarray(mesh.triangles, float)
    t = t - t.reshape(-1, 3).mean(axis=0)
    return round(abs(float((t[:, 0] * np.cross(t[:, 1], t[:, 2])).sum() / 6)), 5)


def board_cut(size):
    """Rev A parçalarının düz uçlu pedlerle kesişimi; '+' 0,2 mm büyütülmüş kutu."""
    return body.cut(size, body.measured(), flat_pads() + ' flat_pads();')


def board_rows(got):
    return {'kart_parcalari_mm3': {r: round(v, 4) for r, v in got.items() if not r.endswith('+') and v > body.ZERO},
            'kart_parcalari_0_2_mm_icinde': sorted(r[:-1] for r, v in got.items() if r.endswith('+') and v > body.ZERO)}


def solids(mesh):
    """Ortak köşeyle bağlı gövdelerin köşe listeleri ve özet (scipy/networkx istemez)."""
    label = np.arange(len(mesh.vertices))
    while True:
        low = label[mesh.faces].min(axis=1)
        new = label.copy()
        np.minimum.at(new, mesh.faces, low[:, None])
        if (new == label).all():
            break
        label = new
    parts = [mesh.vertices[label == k] for k in np.unique(label)]
    return parts, {'govde_sayisi': len(parts), 'kapali': bool(mesh.is_watertight), 'hacim_mm3': round(abs(float(mesh.volume)), 3)}


def measure_size(size, pool):
    none = 'part="none"'
    touch = f'include <{TRIAL}>\nintersection() {{ pads(); charge_springs(); }}\n'
    lost = f'include <{budget.SCAD}>\n{flat_pads()}\ndifference() {{ pads(); flat_pads(); }}\n'
    jobs = {f'prob {n}': pool.submit(solve, TRIAL, size, none, f'probe={n}') for n in PROBES}
    jobs |= {part: pool.submit(solve, TRIAL, size, f'part="{part}"') for part in ('pads', 'base')}
    jobs |= {'eksilen': pool.submit(solve, lost, size, none),
             'uzun': pool.submit(solve, touch, size, none, f'PED_UCU_Z={TIP_Z + BREAK}'),
             'alcak': pool.submit(solve, touch, size, none, f'YAY_ALT_Z={TIP_Z - BREAK}'),
             'kart': pool.submit(board_cut, size)}
    got = {name: job.result() for name, job in jobs.items()}
    pads_mesh = got['pads']
    pads, pad_row = solids(pads_mesh)
    points = pads_mesh.vertices
    over = points[points[:, 2] > np.sqrt(np.maximum((budget.R_I[size] + FLOOR) ** 2 - points[:, 0] ** 2, 0)) - budget.R_I[size] + 0.01]     # taban iç yüzünün üstü
    band = float(np.hypot(over[:, 0] - ISLAND[0], over[:, 1] - ISLAND[1]).min()) - BAND_R
    pad_row['uc_z_mm'] = sorted(round(float(p[:, 2].max()), 3) for p in pads)
    row = {'ped': pad_row, 'taban': solids(got['base'])[1], 'prob_mm3': {n: volume(got[f'prob {n}']) for n in PROBES},
           'eski_pedden_eksilen_mm3': volume(got['eksilen']), 'uc_ile_koruk_bandi_mm': round(band, 3),
           **board_rows(got['kart']),
           'yan_ped_uzama_mm': round(old_gap(5.0 * (1 + FLOOR / budget.R_I[size]), budget.R_I[size]) - gap(5.0, budget.R_I[size]), 2),
           'sinama': {'uzun_ped_mm3': volume(got['uzun']), 'alcak_yay_mm3': volume(got['alcak'])}}
    print(size, json.dumps(row, ensure_ascii=False), flush=True)
    return row


# ---------------------------------------------------------------- kayıt
def inputs():
    return {'govde_sha256': body.sha(budget.SCAD.read_bytes()), 'deneme_sha256': body.sha(TRIAL.read_bytes()),
            'kart_sha256': body.sha(json.dumps(body.measured(), sort_keys=True))}


def stale(record):
    """Kayıt ile bugünkü girdiler arasındaki farklar (boşsa güncel)."""
    out = [k for k, v in inputs().items() if record.get('girdi', {}).get(k) != v]
    rows = record.get('bedenler', {})
    if list(rows) != list(budget.R_I) or any(set(r['prob_mm3']) != set(PROBES) for r in rows.values()):
        out.append('bedenler')
    return out


def board_again(record, cut=board_cut):
    """Yalnız kart yerleşimi değiştiyse kart bölümünü yeniden ölçer; gövde ya da deneme çizimi değiştiyse ValueError."""
    if [k for k in stale(record) if k != 'kart_sha256']:
        raise ValueError('gövde ya da deneme çizimi değişmiş: hepsi yeniden ölçülmeli')
    rows = {size: {**row, **board_rows(cut(size))} for size, row in record['bedenler'].items()}
    return {**record, 'girdi': inputs(), 'bedenler': rows}


def save(data):
    text = json.dumps(data, ensure_ascii=False, indent=1)
    RESULT.write_text(re.sub(r'\[\s+(-?[\d.]+(?:,\s+-?[\d.]+)*)\s+\]', lambda m: '[' + re.sub(r'\s+', ' ', m.group(1)) + ']', text) + '\n', encoding='utf-8')


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument('--check', action='store_true', help='OpenSCAD’siz: kayıt bugünkü çizime ve yerleşime mi ait')
    a.add_argument('--board', action='store_true', help='yalnız kart yerleşimi değiştiyse: kart parçalarıyla kesişimi yeniden ölçer')
    a.add_argument('--jobs', type=int, default=6, help='aynı anda çalışan OpenSCAD sayısı')
    args = a.parse_args(argv)
    if args.check:
        old = stale(json.loads(RESULT.read_text(encoding='utf-8')) if RESULT.exists() else {})
        print('HATA: kayıt bugünkü girdilere ait değil: ' + ', '.join(old) if old else 'Kayıt güncel.')
        return int(bool(old))
    if args.board:
        save(board_again(json.loads(RESULT.read_text(encoding='utf-8'))))
        return 0
    with ThreadPoolExecutor(args.jobs) as pool, ThreadPoolExecutor(len(budget.R_I)) as sizes:
        rows = dict(zip(budget.R_I, sizes.map(lambda s: measure_size(s, pool), budget.R_I)))
    data = {'durum': 'ÇİZİM HESABI: parça basılmadı, yay alınmadı, temas ölçülmedi', 'girdi': inputs(), 'ped_ucu_z_mm': TIP_Z,
            'kart_alti_ped_arasi_mm': round(BOARD_Z - TIP_Z, 3), 'yay': 'Harwin S7271-45R, çalışma 1,40-1,70 mm; dolu kutu olarak alındı', 'bedenler': rows}
    save(data)
    return 0


if __name__ == '__main__':
    sys.exit(main())
