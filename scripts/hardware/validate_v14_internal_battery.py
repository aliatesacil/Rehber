import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'servo-internal-battery';M=R/'mechanical/v14-internal-battery'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();read=lambda p:json.loads(p.read_text())
parent=read(B/'stm32u575-lid-read-control/validation.json');names=parent['prior_manifest_names']+['stm32u575-lid-read-control'];prior={}
for name in names:
 for n,h in read(B/name/'validation.json')['source_sha256'].items():assert n not in prior or prior[n]==h,n;prior[n]=h
for n,h in prior.items():assert sha(R/n)==h,n
for path in [O/'independent-check.json',O/'area-domain-check.json',O/'kicad-review-check.json',O/'kicad-byte-preservation.json',M/'reports/macro-geometry.json']:
 for n,h in read(path)['source_sha256'].items():assert sha(R/n)==h,n
c=read(O/'independent-check.json');a=read(O/'area-domain-check.json');k=read(O/'kicad-byte-preservation.json')
assert c['macro_checks']==47 and c['mechanical_BAT_servo_intersection_mm3']==0 and c['all310_native_refs_reopened']
assert a['necessary_area_deficit_mm2']==310.016056 and a['area_relaxation_status']=='INFEASIBLE'
assert k['unchanged_existing_native_records']==599 and k['added_Dwgs_User_only_records']==14
assert read(O/'review-status.json')['all_current_handles_terminal']
files={f for root in [O,M]for f in root.rglob('*')if f.is_file()and f.name not in ['validation.json','package-check.json']}
files|={B/n/'validation.json'for n in names}
files|={R/'scripts'/_script_path(n) for n in ['build_v14_internal_battery.py','screen_v14_internal_battery.py','check_v14_internal_battery.py','build_v14_internal_kicad_review.py','check_v14_review_byte_preservation.py','validate_v14_internal_battery.py','package_v14_internal_battery.py','check_v14_internal_battery_package.py']}
d=dict(status='INTERNAL_BATTERY_SERVO_MACRO_AND_ALL310_BOARD_INFEASIBILITY_STAGE_FROZEN',prior_manifest_names=names,prior_unique_hashed_files_preserved=len(prior),user_battery_inside_body_confirmed=True,strap_battery_alternative_rejected=True,closed_body_mm=[47,41,9.85],servo_inside_body=True,battery_inside_body=True,camera_inside_closed_body=True,catalog_battery_capacity_mAh=270,battery_envelope_size_unchanged=True,servo_envelopes_size_unchanged=True,moving_camera_geometry_unchanged=True,macro_intersection_checks=47,continuous_rigid_moving_bounds_checked=True,mechanical_BAT_servo_intersection_mm3=0,same_310_electric_parts_retained=True,same_104_7_3_functional_rules_retained=True,native_parent_unchanged=True,separate_KiCad_copy_adds_only14_Dwgs_User_root_records=True,all599_parent_native_root_records_byte_identical=True,proposed_lower_two_face_board_area_deficit_mm2=310.016056,complete_placement_not_searched_because_area_infeasible=True,empty_relaxed_entry_domains=['U901','J701'],STOP_new_position_proposed_only=True,J2_FPC_support_projection_overlap_mm2=c['old_J2_FPC_projection_and_new_support_hole_overlap_mm2'],FPC_Z_route_qualified=False,native_placement_outline_or_keepout_applied=False,prior_native_ERC=0,prior_native_DRC=307,prior_unrouted_graph_edges=783,all310_3D_fit=False,development_mass_budget_g=56.1,actual_total_mass_g=None,physical_pinch_force_retention_durability_or_runtime_measured=False,battery_pack_qualified=False,clutch_bellows_and_actual_servo_linkage_complete=False,physical_test=False,goal_complete=False,source_sha256={str(f.relative_to(R)):sha(f)for f in sorted(files)})
assert not (O/'validation.json').exists()
(O/'validation.json').write_text(json.dumps(d,indent=2)+'\n');print(len(prior),'prior hashes preserved;',len(files),'new stage files frozen. Rigid macro passes;all310 board/physical safety remain incomplete.',flush=True)
