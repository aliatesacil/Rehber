#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze only this new stage; verify all historical manifests without rewriting them."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'servo-camera-inside'
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
parent=read(B/'stm32u575-camera-config/validation.json');names=parent['prior_manifest_names']+['stm32u575-camera-config'];prior={}
for name in names:
 for rel,h in read(B/name/'validation.json')['source_sha256'].items():
  assert rel not in prior or prior[rel]==h,rel
  prior[rel]=h
for rel,h in prior.items():assert sha(R/rel)==h,rel
g=read(R/'mechanical/v12-servo-inside/reports/geometry.json');t=read(O/'controller-test.json');k=read(O/'kicad-review-check.json')
assert g['closed_bounds_mm']==[[0,0,0],[47,41,9.85]] and g['servo_inside_main_body']
assert g['continuous_collision_proof'] and g['camera_rigidly_coupled_to_cap']
assert all(p['intersection_mm3']==0 for p in g['collision_checks']) and g['sector_fixed_intersection_mm3']==0
assert g['stroke_required_mm']<g['manufacturer_stroke_mm'] and g['total_mass_budget_g']==55.5
assert t['scenarios']==132 and t['assertions']==14714 and t['ASan'] and t['UBSan'] and t['ARM_Cortex_M33_object_compiled']
assert not t['board_pins_bound'] and not t['physical_test'] and not t['default_motion_enabled']
assert k['electrical_footprints_pads_nets_positions_tracks_edges_preserved'] and k['footprints']==252
assert not k['enforced_DRC_keepout'] and not k['full_BOM_fit']
for rel,h in t['source_sha256'].items():assert sha(R/rel)==h,rel
files={f for folder in [O,R/'mechanical/v12-servo-inside'] for f in folder.rglob('*') if f.is_file() and f.name not in ['validation.json','package-check.json']}
files|={R/s for s in t['source_sha256']}
files|={R/'scripts'/_script_path(s) for s in ['build_v12_servo_inside.py','build_v12_servo_kicad_review.py','validate_v12_servo_inside.py','package_v12_servo_inside.py','check_v12_servo_inside_package.py']}
files|={B/n/'validation.json' for n in names}
d=dict(status='INSIDE_SERVO_NOMINAL_MECHANICAL_AND_PORTABLE_CONTROL_STAGE_FROZEN',prior_manifest_names=names,prior_unique_hashed_files_preserved=len(prior),closed_body_mm=[47,41,9.85],open45_max_height_mm=g['open45_bounds_mm'][1][2],servo_inside_main_body=True,servo_candidate='AFRC D1015PRO',nominal_continuous_shell_servo_separation_proven=True,full_BOM_fit=False,mass_budget_g=55.5,measured_mass_g=None,controller_scenarios=132,controller_assertions=14714,hardware_effects_mocked=True,ARM_object_compile_only=True,board_pins_bound=False,servo_PWM_calibrated=False,guard_clutch_feedback_circuit_integrated=False,STM32_camera_application_integrated=False,physical_pinch_durability_test=False,PCB_graphical_annotations_only=True,prior_native_parts=252,prior_native_DRC=262,prior_native_unconnected=499,prior_hint_collisions=12,prior_firmware_flash_bytes=103228,manufacturing_qualified=False,goal_complete=False,source_sha256={str(f.relative_to(R)):sha(f)for f in sorted(files)})
(O/'validation.json').write_text(json.dumps(d,indent=2)+'\n');print(len(prior),'prior unique files preserved;',len(files),'new-stage files frozen.')
