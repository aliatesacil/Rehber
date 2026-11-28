import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'servo-nrf-pocket';M=R/'mechanical/v15-nrf-pocket';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();read=lambda p:json.loads(p.read_text())
parent=read(B/'servo-internal-battery/validation.json');names=parent['prior_manifest_names']+['servo-internal-battery'];prior={}
for name in names:
 for n,h in read(B/name/'validation.json')['source_sha256'].items():assert n not in prior or prior[n]==h,n;prior[n]=h
for n,h in prior.items():assert sha(R/n)==h,n
for proof in [O/'independent-check.json',O/'typed-area-domain-check.json',O/'native-option-check.json',O/'preview/check.json',M/'reports/pocket-geometry.json',M/'reports/polymer-connectivity-check.json']:
 for n,h in read(proof)['source_sha256'].items():assert sha(R/n)==h,n
assert read(O/'review-status.json')['all_current_handles_terminal']
g=read(M/'reports/pocket-geometry.json');a=read(O/'typed-area-domain-check.json');n=read(O/'native-option-check.json');c=read(O/'independent-check.json');pc=read(M/'reports/polymer-connectivity-check.json')
assert c['extra90_180_270_module_case_checks_empty']and n['copper_pin_comparisons']==452 and pc['positive_components']==1
assert a['typed_area_relaxation_status']=='INFEASIBLE' and a['remaining_necessary_area_deficit_mm2']==161.32844
assert g['empty_check_count']==63 and g['development_mass_budget_g']==56.8 and not g['physical_test']
files={f for folder in [O,M]for f in folder.rglob('*')if f.is_file()and f.name not in ['validation.json','package-check.json']and f.suffix!='.kicad_prl'and not f.name.endswith('.lck')}
files|={B/name/'validation.json'for name in names};files|={R/'scripts'/_script_path(name) for name in ['build_v15_nrf_rear_options.py','build_v15_nrf_pocket_geometry.py','screen_v15_nrf_pocket.py','check_v15_nrf_pocket.py','check_v15_connected_polymer.py','render_v15_nrf_probe.py','validate_v15_nrf_pocket.py','package_v15_nrf_pocket.py','check_v15_nrf_pocket_package.py']}
d=dict(status='LOCAL_REAR_POCKET_AND_NATIVE_NRF_BACK_OPTIONS_STAGE_FROZEN',prior_manifest_names=names,prior_unique_hashed_files_preserved=len(prior),closed_body_mm=[47,41,9.85],battery_inside_body=True,servo_inside_body=True,camera_inside_closed_body=True,catalog_capacity_retained_mAh=270,battery_servo_moving_camera_envelopes_unchanged=True,all310_physical_parts_retained=True,all104proximity_7gap_3hard_rules_retained=True,original4Foptions_preserved=True,new4nativeBoptions_inside_localpocket_only=True,primary_vendor_copper_comparisons=452,all113_copper_lands_match_each_Brotation_within1um=True,all_pad_items_per_module_preserved=n['all_pad_items_per_module_preserved'],native_orientation_probes_single_module_not_full_circuit=True,whole_native_candidate_unchanged=True,nominal_pocket_module_gap_mm=.33,conditional_stack_scenario_gap_mm=.161,stack_scenario_assumptions_unqualified=True,macro_empty_positive_volume_checks=63,extra3quarterturn_module_case_checks_empty=True,PCB_contact_zero_depth_not_printable_part=True,one_connected_polymer_case_and_supports=True,full_ground_shadow_retained_with_Cu_only_servo_zone_overlap=True,typed_singleboard_necessary_area_deficit_mm2=161.32844,all310_placement_and_J701_Fdomain_incomplete=True,upperFPC_resistor_closure_optimistic_area_mm2=146.32914,upperFPC_all_net_interconnect_support_return_current_and_qualified_SKUs_incomplete=True,nominal_mass_increment_with_unqualified_tape_mass_allocation_g=g['nominal_mass_increment_with_tape_allocation_g'],development_mass_budget_g=56.8,actual_total_mass_g=None,physical_RF_thermal_skin_bond_insulation_retention_force_water_aging_cycles_or_runtime_measured=False,guard_bellows_clutch_actual_servo_linkage_camera_dynamicFPC_complete=False,physical_test=False,manufacturing_ready=False,goal_complete=False,source_sha256={str(f.relative_to(R)):sha(f)for f in sorted(files)})
assert not (O/'validation.json').exists()
(O/'validation.json').write_text(json.dumps(d,indent=2)+'\n');print(len(prior),'prior hashes preserved;',len(files),'new rearpocket stage files frozen;fullgoal incomplete.',flush=True)
