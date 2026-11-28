#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Check existing latest control-shell meshes against the human envelope."""
from pathlib import Path
import hashlib, json
import trimesh

ROOT=Path(__file__).resolve().parents[2]
FOLDER=ROOT/'mechanical/v11/edge-controls'
OUT=ROOT/'mechanical/v11/reports/requested-envelope-check.json'
target=[47,41,9.85]
interface=json.loads((FOLDER/'interface.json').read_text())
assert interface['body_mm']==target
checked={}
for name,z in [('base',0),('lid',8.85),('caps',0),('board',0)]:
 path=FOLDER/(name+'.stl'); mesh=trimesh.load_mesh(path)
 mesh.apply_translation([0,0,z]); low,high=mesh.bounds
 assert mesh.is_watertight
 assert all(low[i]>=-.001 and high[i]<=target[i]+.001 for i in range(3))
 checked[name]=dict(bounds_mm=mesh.bounds.tolist(),volume_mm3=float(mesh.volume),
                    watertight=True,assembly_translation_z_mm=z,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
assert checked['base']['bounds_mm'][1][:2]==target[:2]
assert abs(checked['lid']['bounds_mm'][1][2]-target[2])<1e-6
report=dict(status='EXTERIOR_CAD_BOUNDS_PASS',latest_body_mm=target,mass_limit_g_including_strap_and_buckle=60,
 strap_width_mm=24,strap_arm_lengths_mm=[55,145],checked=checked,
 scope='Existing controls-only exterior mesh bounds. Lid translated into assembly coordinates; no complete electronics assembly claim.',
 full_electronics_fit_proven=False,manufacturing_tolerances_validated=False,measured_mass_g=None,
 physical_test=False,measured_battery_life_hours=None,previous_comparison_depth_mm=10.7)
OUT.write_text(json.dumps(report,indent=2)+'\n')
print('CAD exterior bounds PASS:47x41x9.85mm;60g target, complete electronics fit/mass/runtime unmeasured.')
