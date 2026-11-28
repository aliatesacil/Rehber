import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'servo-hinge-retention';M=R/'mechanical/v13-servo-hinge'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();read=lambda p:json.loads(p.read_text())
parent=read(B/'stm32u575-lid-capture/validation.json');names=parent['prior_manifest_names']+['stm32u575-lid-capture'];prior={}
for name in names:
 for rel,h in read(B/name/'validation.json')['source_sha256'].items():assert rel not in prior or prior[rel]==h,rel;prior[rel]=h
for rel,h in prior.items():assert sha(R/rel)==h,rel
a=read(O/'assembly-check.json');g=read(M/'reports/hinge-geometry.json')
for proof in [a,g]:
 for rel,h in proof['source_sha256'].items():assert sha(R/rel)==h,rel
assert a['new_connected_positive_solid_components']==1 and a['old_disconnected_positive_solid_components']==2
assert a['conditional_continuous_vertical_insertion_geometry'] and not a['native_PCB_modified'] and not a['goal_complete']
assert read(O/'review-status.json')['all_current_build_check_handles_terminal']
files={f for folder in [O,M]for f in folder.rglob('*')if f.is_file()and f.name not in ['validation.json','package-check.json']}
files|={B/n/'validation.json'for n in names}
files|={R/'scripts'/_script_path(n) for n in ['build_v13_servo_hinge.py','audit_v13_hinge_interfaces.py','check_v13_servo_hinge.py','render_v13_hinge_assembly.py','validate_v13_servo_hinge.py','package_v13_servo_hinge.py','check_v13_servo_hinge_package.py']}
d=dict(status='NOMINAL_CONNECTED_HINGE_AND_SPLIT_KEEPER_ASSEMBLY_STAGE_FROZEN',prior_manifest_names=names,prior_unique_hashed_files_preserved=len(prior),closed_body_target_mm=[47,41,9.85],servo_inside_main_body=True,old_floating_left_support_positive_component=True,new_nominal_supports_attached_to_case_floor=True,conditional_open_roof_top_down_pin_carrier_assembly=True,separate_upper_keeper_parts=True,nominal_right_axial_gap_mm=.3,nominal_sector_left_support_gap_mm=.5,keeper_to_roof_clearance_mm=.15,nominal_guide_clearance_mm=.05,additional_nominal_mass_g=a['additional_nominal_total_mass_g'],development_mass_budget_g=56.1,actual_total_mass_g=None,PA2200_density_typical=True,steel_density_unqualified_project_allocation=True,physical_assembly_or_retention_force_measured=False,roof_fastening_qualified=False,dynamic_FPC_selected=False,bellows_or_clutch_modeled=False,current_native_parts=310,prior_native_ERC=0,prior_native_DRC=307,prior_graph_unrouted_edges=783,native_PCB_changed=False,original_BAT_servo_conflict_unresolved=True,current_fixed_PCB_area_deficit_mm2=58.271056,battery_location_preference_pending=True,full_BOM_3D_synchronized=False,actual_pinch_or_durability_proven=False,physical_test=False,manufacturing_ready=False,goal_complete=False,source_sha256={str(f.relative_to(R)):sha(f)for f in sorted(files)})
(O/'validation.json').write_text(json.dumps(d,indent=2)+'\n');print(len(prior),'prior unique hashes preserved;',len(files),'new hinge stage files frozen. Physical/fullfit qualification remains.',flush=True)
