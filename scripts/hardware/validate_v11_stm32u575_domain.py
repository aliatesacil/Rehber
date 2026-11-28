#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze a conditional architecture/reference study and preserve all earlier evidence."""
from pathlib import Path
import hashlib,json,math
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-io-domain'
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
old=read(B/'nrf9151-joint-layout/validation.json');names=old['prior_manifest_names']+['nrf9151-joint-layout'];prior={}
for name in names:
 for rel,h in read(B/name/'validation.json')['source_sha256'].items():
  if rel in prior:assert prior[rel]==h,rel
  prior[rel]=h
for rel,h in prior.items():assert sha(R/rel)==h,rel
inputs=set()
for f in O.rglob('*.json'):
 if f.name=='validation.json':continue
 for rel,h in read(f).get('source_sha256',{}).items():assert sha(R/rel)==h,(f,rel);inputs.add(R/rel)
d=read(O/'pin-domain-check.json');n=read(O/'native-reference-check.json');a=read(O/'native-options-check.json');s=read(O/'sources/provenance.json')
assert len(d['balls'])==90 and len(d['independent_table26_check'])==90 and d['allocated_pins']==46
assert len({v['ball'] for v in d['allocations']})==46 and d['all_old_application_signals_accounted_for']
assert d['camera_translator_cells_potentially_removed']==4 and d['combined_translation_parts_potentially_removed']==15 and d['camera_regulators_U701_U702_U703_preserved']
assert (n['physical_parts'],n['numbered_copper_pads'],n['connected_pin_nets'],n['unused_NC_pins'])==(1,90,66,24)
assert (n['ERC_errors'],n['ERC_warnings'],n['DRC'],n['unconnected'])==(23,46,0,14)
assert len(a['options'])==8 and (a['numbered_pad_checks'],a['mask_checks'],a['paste_checks'])==(720,720,720)
assert a['default_product_rule_negative_probe_violations']==226
assert math.isclose(a['conditional_host_only_reserve_difference_mm2'],43.314580)
assert math.isclose(a['conditional_camera_group_bbox_reserves_mm2'],50.351540)
assert not d['full_electrical_qualification'] and not a['full_fit_proven'] and not a['firmware_ported'] and not s['official_pdf_byte_identity_verified']
files=inputs|{p for p in O.rglob('*') if p.is_file() and p.name!='validation.json' and p.suffix not in ['.pyc','.kicad_prl']}
files|={Path(__file__),R/'scripts/hardware/check_v11_stm32u575_package.py'}|{B/name/'validation.json' for name in names}
record=dict(status='CONDITIONAL_STM32U575_90BALL_46PIN_REFERENCE_VALIDATED',prior_manifest_names=names,prior_unique_hashed_files_preserved=len(prior),
 body_target_mm=[47,41,9.85],mass_target_g_including_strap_buckle=60,physical_reference_parts=1,source_ball_names_checked=90,simultaneous_functional_pins=46,
 numbered_pad_geometry_checks=720,mask_geometry_checks=720,paste_geometry_checks=720,reference_connected_pin_nets=66,reference_NC_pins=24,
 reference_ERC_errors=23,reference_ERC_warnings=46,reference_DRC=0,reference_unconnected=14,reference_complete_circuit=False,
 package_only_clearance_rule_mm=.174,default_rule_negative_probe_violations=226,conditional_host_footprint_reserve_difference_mm2=43.31458,
 camera_translation_parts_potentially_removed=15,camera_three_regulators_preserved=True,actual_parts_removed=0,
 original238_candidate_and88poses_preserved=True,actual_ESP32_Nordic_Android_binaries_preserved=True,new_ARM_firmware=False,
 active_hardware_changed=False,active_firmware_changed=False,selected_for_production=False,full_fit_proven=False,full_electrical_qualification=False,
 assembly_qualified=False,physical_test=False,measured_mass=None,measured_runtime=None,goal_complete=False,
 source_sha256={str(f.relative_to(R)):sha(f) for f in sorted(files)})
(O/'validation.json').write_text(json.dumps(record,indent=2)+'\n');print(len(prior),'prior hashes preserved;',len(files),'evidence files frozen;90ball/46pin conditional study, fullfit/goal incomplete.')
