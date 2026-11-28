import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze an explicitly failed/intermediate guard study, NOT safe product approval."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'servo-guard-interface';M=R/'mechanical/v17-guard-interface';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();read=lambda p:json.loads(p.read_text())
parent=read(B/'servo-spec-correction/validation.json');names=parent['prior_manifest_names']+['servo-spec-correction'];prior={}
for name in names:
 for n,h in read(B/name/'validation.json')['source_sha256'].items():assert n not in prior or prior[n]==h,n;prior[n]=h
for n,h in prior.items():assert sha(R/n)==h,n
proofs=[O/'guard-interface-check.json',O/'independent-check.json',M/'attempt04-all-bottom/baseline-check.json',M/'preview/check.json']
for proof in proofs:
 for n,h in read(proof)['source_sha256'].items():assert sha(R/n)==h,n
c=read(O/'independent-check.json');g=read(O/'guard-interface-check.json')
assert c['new_contacts']==40 and not c['boolean_errors']and c['prior_unique_hashes_preserved']==len(prior)==6043
assert c['positive_contact_counts']==dict(guard_fixed=10,guard_pin=10,guard_keepers=10,guard_sector=10)
assert not read(M/'preview/check.json')['visual_review_pending'] and read(O/'review-status.json')['all_current_handles_terminal']
assert not g['full_guard_feasible'] and not g['goal_complete']
scripts=['build_v17_guard_interface.py','normalize_v17_guard_metadata.py','check_v17_guard_interface.py','render_v17_guard_interface.py','validate_v17_guard_interface.py','package_v17_guard_interface.py','check_v17_guard_interface_package.py']
files={f for folder in [O,M]for f in folder.rglob('*')if f.is_file()and f.name not in ['validation.json','package-check.json']}
files|={R/'scripts'/_script_path(s) for s in scripts}|{B/name/'validation.json' for name in names}
d=dict(status='INTERMEDIATE_GUARD_INTERFACE_STAGE_FROZEN_WITH_40_UNRESOLVED_CONTACTS',prior_manifest_names=names,prior_unique_hashed_files_preserved=len(prior),body_target_mm=[47,41,9.85],chosen_v16_body_battery_servo_camera_and_firmware_unchanged=True,hybrid_front_upper_other_sides_under_attachment=True,controlled_pose_exports=120,discrete_angles_deg=list(range(0,46,5)),latest_CGAL_errors=0,guard_meshes_watertight_with_positive_volume_at_checked_poses=True,positive_contacts_remaining=40,positive_contact_counts=c['positive_contact_counts'],camera_front_camera_rear_camera_BAT_servo_positive_volume_collisions_at_checked_poses=0,actual_guard_safe_qualified=False,all_angles_tolerances_forces_bellows_fold_selfcontact_fatigue_or_bond_retention_not_proven=True,closed_guard_bounds_mm=c['closed_guard_bounds_mm'],closed_geometric_skin_mass_using_typical_density_g=c['rest_geometric_mass_using_typical_density_g'],geometric_mass_not_actual_physical_mass_or_incompressible_deformation=True,development_body_budget_g_still_unmeasured=57.2,largest_corner_span_increase_ratio=max(g['maximum_corner_extension_ratio_to_closed']),span_ratio_not_elastomer_strain_or_stress=True,sphere_fn=16,fn_not_actual_triangular_face_count=True,earlier_failed_attempts_preserved=True,native310_electrical_candidate_and_latest_firmware_unchanged=True,full310_placement_routing_HEIGHT_or_lowerboard_deficit_unresolved=True,actual_servo_drive_hold_clutch_dynamicFPC_endshroud_fullguard_durability_force_or_runtime_qualified=False,physical_test=False,manufacturing_ready=False,goal_complete=False,blocker_streak=0,source_sha256={str(f.relative_to(R)):sha(f)for f in sorted(files)})
assert not(O/'validation.json').exists();(O/'validation.json').write_text(json.dumps(d,indent=2)+'\n');print(len(prior),'prior hashes preserved;',len(files),'guardstudyfiles frozen;40contacts retained,goal incomplete.',flush=True)
