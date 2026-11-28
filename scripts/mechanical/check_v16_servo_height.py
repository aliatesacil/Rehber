import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent retained-envelope and analytic-stack check from exported STL."""
from pathlib import Path
import hashlib,json,math
import numpy as np,trimesh
R=Path(__file__).resolve().parents[2];M=R/'mechanical/v16-servo-spec';P=R/'mechanical/v15-nrf-pocket';O=R/'hardware/v10/research/servo-spec-correction'
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();mesh=lambda folder,n:trimesh.load_mesh(folder/'stl'/(n+'.stl'))
g=read(M/'reports/servo-height-geometry.json');files=[Path(__file__),M/'reports/servo-height-geometry.json']
for n,h in g['source_sha256'].items():assert sha(R/n)==h,n
retained=['battery','moving','pin','keeper_left','keeper_right','supports','rear_plate','rear_bond','rear_insulation','nrf_rear','main_pcb_patch','ground_shadow']
for n in retained:
 a,b=mesh(M,n),mesh(P,n);assert np.allclose(a.bounds,b.bounds,atol=2e-5) and abs(a.volume-b.volume)<1e-5,n
 files += [M/'stl'/(n+'.stl'),P/'stl'/(n+'.stl')]
for p in (M/'stl').glob('*.stl'):
 if p.stem=='nrf_pcb_collision':continue
 a=trimesh.load_mesh(p);assert a.is_watertight and a.volume>0,p;files.append(p)
s,p,i=mesh(M,'servo'),mesh(M,'front_plate'),mesh(M,'front_insulation')
assert abs(s.bounds[1,2]-9.45)<1e-6 and abs(p.bounds[0,2]-9.70)<1e-6 and abs(p.bounds[1,2]-9.85)<1e-6
assert abs(i.bounds[0,2]-s.bounds[1,2]-.18)<1e-6
assert abs(mesh(M,'servo_reservation').bounds[0,2]-mesh(M,'main_pcb_patch').bounds[1,2]-.10)<1e-6
assert np.allclose(mesh(M,'closed_body').bounds,[[0,0,0],[47,41,9.85]],atol=1e-5)
assert g['empty_check_count']==67 and len(g['positive_volume_intersection_empty_checks'])==67
for q in g['positive_volume_intersection_empty_checks']:
 name=q['part']
 if name=='insertion_collision':name='insertion_'+str(q['lift_mm']).replace('.','p')
 elif 'angle' in q:name+='_'+str(q['angle'])
 log=M/'reports'/(name+'-build.txt');assert 'Current top level object is empty.' in log.read_text() and not (M/'stl'/(name+'.stl')).exists();files.append(log)
assert abs(mesh(M,'legacy_height_collision').volume-21.2*15*.25)<1e-5
assert g['development_mass_budget_g']==math.ceil((56.8+p.volume*.0079-(mesh(P,'polymer_fixed').volume-mesh(M,'polymer_fixed').volume)*.00093+.10)*10)/10==57.2
assert abs(g['conditional_stack_gap_mm']-(9.85-.18-.089-9.52))<1e-9
# Parent torque bound is preserved, not reduced to make the clutch pass.
t=read(O/'torque-audit.json');old=read(R/'mechanical/v12-servo-inside/reports/geometry.json')
assert t['moving_mass_upper_allocation_g']==old['nominal_camera_mass_limit_g']==6
assert abs(t['gravity_torque_mNm']-old['nominal_gravity_torque_mNm'])<1e-12
assert t['clutch_torque_mNm']==old['clutch_torque_design_target_mNm']==.75
assert t['worst_opposing_gravity_motion_torque_minimum_mNm']>.75 and not t['constant_friction_hinge_hold_under_these_assumptions_feasible']
files += [O/'torque-audit.json',R/'mechanical/v12-servo-inside/reports/geometry.json']
d=dict(status='PASS_INDEPENDENT_RETAINED_MACRO_STACK_MASS_AND_TORQUE_CHECK',retained_geometry_parts=retained,empty_export_count=67,old_height_collision_mm3=79.5,closed_body_mm=[47,41,9.85],nominal_gap_mm=.18,conditional_gap_mm=.061,development_mass_budget_g=57.2,full310_native_layout_unchanged=True,friction_only_holding_model_rejected=True,physical_test=False,goal_complete=False,source_sha256={str(f.relative_to(R)):sha(f)for f in sorted(set(files))})
(O/'independent-check.json').write_text(json.dumps(d,indent=2)+'\n');print('PASS independent:12 retained envelopes;67 empty macro exports;analytic79.5mm3 parent clash;57.2g budget;friction-only hold rejected.',flush=True)
