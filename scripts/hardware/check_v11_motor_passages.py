#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Read actual case meshes and test the two strap-to-case passage openings."""
from pathlib import Path
import hashlib
import json
import subprocess
import tempfile
import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parents[2]
MECH = ROOT / 'mechanical/v11'
OUT = MECH / 'motor-leads'
d = json.loads((MECH / 'interface.json').read_text())
old_path = OUT / 'base-before-ports.stl'
new_path = MECH / 'stl/base.stl'
old = trimesh.load(old_path)
new = trimesh.load(new_path)
assert old.is_watertight and new.is_watertight
assert np.allclose(new.bounds, [[0, 0, 0], [47, 41, 8.85]], atol=.001)
removed = float(old.volume-new.volume)
assert abs(removed-4) < .01, removed
checks = []
with tempfile.TemporaryDirectory(prefix='rehber-wire-ports-') as temp:
    for port in d['motor_wire_passages']['openings']:
        side = port['side']
        origin, size = port['origin_mm'], port['size_mm']
        cutter = f'translate({origin})cube({size});'
        row = dict(side=side, origin_mm=origin, size_mm=size)
        objects = {
            'before': f'import("{old_path}");',
            'after_with_straps': 'union(){base();straps();}'
        }
        for phase, shape in objects.items():
            scad = Path(temp) / f'{side}-{phase}.scad'
            stl = scad.with_suffix('.stl')
            # Exact boundary contact leaves zero-thickness CGAL faces at the
            # strap channel walls. Test the open interior with a 1um inset;
            # retain the full cutter for measuring the removed original wall.
            probe = cutter
            if phase != 'before':
                interior_origin = [v+.001 for v in origin]
                interior_size = [v-.002 for v in size]
                probe = f'translate({interior_origin})cube({interior_size});'
            scad.write_text(f'use <{MECH}/rehber_mini.scad>\nintersection(){{{shape}{probe}}}\n')
            run = subprocess.run(['openscad', '-o', str(stl), str(scad)], capture_output=True, text=True)
            assert 'WARNING' not in run.stderr and 'ERROR' not in run.stderr, run.stderr
            if phase == 'before':
                assert run.returncode == 0 and stl.exists(), run.stderr
                volume = float(trimesh.load(stl).volume)
                assert abs(volume-2) < .01, volume
                row['previous_wall_obstruction_mm3'] = volume
            else:
                assert not stl.exists() and 'Current top level object is empty' in run.stderr, run.stderr
                row['case_and_strap_obstruction_after'] = 'empty'
        checks.append(row)

# Explicitly separate a passage opening from a routed harness. The egress study
# moves the terminals; this audit does not pretend their leads have been routed.
placement_path = ROOT / 'hardware/v10/research/passive-pool/joint-placement/joint-xy.json'
placement = json.loads(placement_path.read_text())
terminations = [r for r in placement['placements'] if r['ref'] in ('M501', 'M502')]
assert len(terminations) == 2
report = dict(
    scope='Case openings aligned with strap channels; not a complete motor harness',
    before_base_sha256=hashlib.sha256(old_path.read_bytes()).hexdigest(),
    after_base_sha256=hashlib.sha256(new_path.read_bytes()).hexdigest(),
    case_bounds_mm=new.bounds.tolist(),
    body_limit_mm=d['body_mm'],
    modeled_plastic_removed_mm3=removed,
    nominal_mass_difference_g_at_1p2_g_cm3=removed*1.2/1000,
    closed_manifold_case_mesh=True,
    open_interior_boolean_inset_mm=.001,
    waterproof=False,
    opening_checks=checks,
    current_termination_positions=[dict(ref=r['ref'],side=r['side'],rect_mm=r['rect_mm']) for r in terminations],
    termination_placement_source_sha256=hashlib.sha256(placement_path.read_bytes()).hexdigest(),
    full_wire_path_qualified=False,
    wire_insulation_OD_known=False,
    min_bend_radius_qualified=False,
    strain_relief_designed=False,
    root_attachment_and_seal_designed=False,
    active_electrical_board_changed=False,
    physical_test=False,
    full_fit_proven=False)
(OUT / 'check.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:report[k] for k in ('modeled_plastic_removed_mm3','opening_checks','full_wire_path_qualified','full_fit_proven')},indent=2))
