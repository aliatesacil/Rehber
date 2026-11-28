import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-lid-read-control';F=R/'firmware/stm32u575/RehberU575LidReadControl';D=R/'release/firmware/stm32u575-lid-read-control'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();read=lambda p:json.loads(p.read_text())
parent=read(B/'servo-hinge-retention/validation.json');names=parent['prior_manifest_names']+['servo-hinge-retention'];prior={}
for name in names:
 for rel,h in read(B/name/'validation.json')['source_sha256'].items():assert rel not in prior or prior[rel]==h,rel;prior[rel]=h
for rel,h in prior.items():assert sha(R/rel)==h,rel
n=read(O/'native-check.json');t=read(O/'read-test-check.json');b=read(O/'target-build-check.json')
for proof in [n,t,b]:
 for rel,h in {**proof.get('source_sha256',{}),**proof.get('artifacts',{})}.items():assert sha(R/rel)==h,rel
assert n['flash_binary_bytes']==b['binary_bytes']==117380
assert n['ELF_HEX_BIN_equal'] and n['GPIO_pin_net_bindings']==51 and n['shared_single_I2C1_ADC1'] and n['physical_READ_aim_step_capture_bound']
assert n['sole_active_physical_READ_owner'] and n['single_existing_haptic_engine'] and n['borrowed_image_retained_across_cancellation']
assert not n['physical_test'] and not n['flashed'] and read(O/'review-status.json')['all_current_build_test_check_handles_terminal']
files={f for folder in [O,F,D]for f in folder.rglob('*')if f.is_file()and f.name not in ['validation.json','package-check.json']}
files|={R/n for n in t['source_sha256']};files|={B/n/'validation.json'for n in names}
files|={R/'scripts'/_script_path(n) for n in ['build_v13_u575_lid_read_control.py','test_v13_u575_lid_read_control.py','check_v13_u575_lid_read_native.py','validate_v13_u575_lid_read_control.py','package_v13_u575_lid_read_control.py','check_v13_u575_lid_read_package.py']}
d=dict(status='ARM_PHYSICAL_READ_AIM_CAPTURE_AND_IMAGE_BORROW_STAGE_FROZEN',prior_manifest_names=names,prior_unique_hashed_files_preserved=len(prior),flash_binary_bytes=117380,initialized_data_bytes=2072,constructor_table_bytes=8,zeroed_BSS_bytes=10832,camera_NOLOAD_bytes=524288,DMA_descriptor_bytes=576,native_pin_roles=51,hardware_NRST_not_GPIO=True,ELF_HEX_BIN_equal=True,single_I2C1_ADC1_owner=True,sole_active_READ_owner=True,single_existing_haptic_engine=True,physical_READ_aim_step_capture_bound=True,long_IDLE_navigation_preserved=True,only_explicit_long_AIM_release_may_request_zero_angle=True,no_auto_closing=True,default_motion_and_capture_unqualified_off=True,borrowed_image_retained_on_STOP_USB_and_service_gap=True,consumer_ticket_finish_required=True,idempotent_STOP_cleanup_timer=True,tests=t['tests'],scenario_total=2319,new_scenarios=58,inherited_reexecuted_scenarios=2261,ASan=True,UBSan=True,synthetic_JPEG_only=True,hardware_and_C_hooks_and_UI_motion_effects_mocked=True,actual_main_CPP_and_native_DMA_hardware_CPP_executed_in_host_tests=False,actual_GPIO_analogue_servo_camera_haptic_measurements=False,Android_OCR_audio_consumer_bound=False,flashed=False,physical_test=False,complete_firmware=False,current_native_parts=310,prior_ERC=0,prior_DRC=307,prior_unrouted_graph_edges=783,mechanical_budget_g=56.1,actual_mass_g=None,current_fixed_layout_area_deficit_mm2=58.271056,full_fit=False,pinch_or_durability_proven=False,goal_complete=False,source_sha256={str(f.relative_to(R)):sha(f)for f in sorted(files)})
(O/'validation.json').write_text(json.dumps(d,indent=2)+'\n');print(len(prior),'prior hashes preserved;',len(files),'new READ control files frozen;physical/fullgoal incomplete.',flush=True)
