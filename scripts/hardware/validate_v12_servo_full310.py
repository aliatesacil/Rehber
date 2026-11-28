import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'servo-full310'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();read=lambda p:json.loads(p.read_text())
parent=read(B/'stm32u575-lid-control/validation.json')
names=parent['prior_manifest_names']+['stm32u575-lid-control'];prior={}
for name in names:
    for rel,h in read(B/name/'validation.json')['source_sha256'].items():
        assert rel not in prior or prior[rel]==h,rel;prior[rel]=h
for rel,h in prior.items():assert sha(R/rel)==h,rel
check=read(O/'native-area-check.json')
assert check['native_parts']==check['modeled_physical_parts']==310
assert check['current_model_area_deficit_um2']==58_271_056
assert check['historical_without_any_servo_deficit_um2']==34_421_056
assert not check['architecture_selected'] and check['unselected_study_solver']=='UNKNOWN'
assert not check['native_PCB_changed'] and not check['goal_complete']
for proof in [check,read(O/'unselected-study-solve.json')]:
    for rel,h in proof['source_sha256'].items():assert sha(R/rel)==h,rel
files={f for f in O.rglob('*')if f.is_file()and f.name not in ['validation.json','package-check.json']}
script_names=['build_v12_servo_full310.py','audit_v12_servo_volume_area.py','servo_study_edge_constraints.py','study_v12_servo_battery_architecture.py','servo_study_solver.py','solve_v12_servo_architecture_study.py','render_v12_servo_fit_review.py','check_v12_servo_full310.py','validate_v12_servo_full310.py','package_v12_servo_full310.py','check_v12_servo_full310_package.py']
files|={R/'scripts'/_script_path(n) for n in script_names}
files|={B/n/'validation.json'for n in names}
d=dict(status='FULL310_CURRENT_MODEL_INFEASIBILITY_AND_UNSELECTED_ARCHITECTURE_SCREEN_FROZEN',prior_manifest_names=names,prior_unique_hashed_files_preserved=len(prior),native_parts=310,entries=255,proximity_pairs=104,functional_gaps=7,hard_pairs=3,prior_native_PCB_ERC=0,prior_native_PCB_DRC=307,prior_connectivity_graph_unrouted_edges=783,all_native_parts_and_prior_reservations_rules_preserved=True,independent_integer_current_area_deficit_um2=58_271_056,historical_without_any_servo_area_deficit_um2=34_421_056,old_battery_servo_bbox_overlap_mm3=1510.5,unselected_strap_battery_area_margin_um2=459_488_319,unselected_whole_model_solver='UNKNOWN',single_entry_empty_domains=0,architecture_selected=False,user_battery_placement_preference_pending=True,native_board_modified=False,battery_capacity_reduced=False,closed_body_target_mm=[47,41,9.85],existing_mass_budget_g=56,additional_strap_enclosure_mass_g=None,actual_mass_g=None,missing_direct_entry_height_records=199,complete_height_audit=False,physical_test=False,full_fit=False,pinch_safety_or_durability_proven=False,manufacturing_qualified=False,goal_complete=False,source_sha256={str(f.relative_to(R)):sha(f)for f in sorted(files)})
(O/'validation.json').write_text(json.dumps(d,indent=2)+'\n')
print(len(prior),'prior unique hashes preserved;',len(files),'new stage files frozen. Currentfixedmodel cannotfit;alternativeunselected;goal incomplete.',flush=True)
