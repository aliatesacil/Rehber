import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-lid-capture';F=R/'firmware/stm32u575/RehberU575LidCapture';D=R/'release/firmware/stm32u575-lid-capture'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();read=lambda p:json.loads(p.read_text())
parent=read(B/'servo-full310/validation.json');names=parent['prior_manifest_names']+['servo-full310'];prior={}
for name in names:
 for rel,h in read(B/name/'validation.json')['source_sha256'].items():assert rel not in prior or prior[rel]==h,rel;prior[rel]=h
for rel,h in prior.items():assert sha(R/rel)==h,rel
n=read(O/'native-check.json');t=read(O/'capture-test-check.json');b=read(O/'target-build-check.json')
for proof in [n,t,b]:
 for rel,h in {**proof.get('source_sha256',{}),**proof.get('artifacts',{})}.items():assert sha(R/rel)==h,rel
assert n['flash_binary_bytes']==b['binary_bytes']==114588
assert n['ELF_HEX_BIN_equal'] and n['GPIO_pin_net_bindings']==51 and n['shared_single_I2C1_ADC1'] and n['lowlevel_ARM_pose_gate_calls']
assert n['actual_camera_capture_gate_bound'] and not n['physical_test'] and not n['flashed']
assert read(O/'review-status.json')['all_current_build_test_check_handles_terminal']
files={p for folder in [O,F,D]for p in folder.rglob('*')if p.is_file()and p.name not in ['validation.json','package-check.json']}
files|={R/n for n in t['source_sha256']}
files|={B/n/'validation.json'for n in names}
files|={R/'scripts'/_script_path(n) for n in ['build_v12_u575_lid_capture.py','test_v12_u575_lid_capture.py','check_v12_u575_lid_capture_native.py','validate_v12_u575_lid_capture.py','package_v12_u575_lid_capture.py','check_v12_u575_lid_capture_package.py']}
d=dict(status='ARM_LID_POSE_GATED_FINITE_CAPTURE_COMPONENT_STAGE_FROZEN',prior_manifest_names=names,prior_unique_hashed_files_preserved=len(prior),flash_binary_bytes=114588,initialized_data_bytes=2064,constructor_table_bytes=8,zeroed_BSS_bytes=10760,camera_NOLOAD_bytes=524288,DMA_descriptor_bytes=576,native_pin_roles=51,hardware_NRST_not_GPIO=True,ELF_HEX_BIN_equal=True,single_I2C1_ADC1_owner=True,default_motion_and_capture_unqualified_off=True,manual_pose_capture_API_bound=True,actual_lowlevel_ARM_pose_gate_calls=True,power_shutdown_actions_separated_across_polls=True,passive_ADC_permission_max_age_ms=20,passive_ready_sample_refresh_bound=True,lid_service_gap_limit_ms=50,ticketed_image_owner_bound=True,tests=t['tests'],ASan=True,UBSan=True,synthetic_JPEG_fixture=True,hardware_and_C_hooks_mocked=True,main_CPP_and_native_DMA_Hardware_CPP_executed_in_host_tests=False,actual_camera_frame_or_timing_measured=False,READ_Android_OCR_audio_bound=False,flashed=False,physical_test=False,complete_firmware=False,prior_native_parts=310,prior_ERC=0,prior_DRC=307,prior_graph_unrouted_edges=783,current_fixed_layout_area_deficit_mm2=58.271056,full_fit=False,mass_measured_g=None,runtime_measured_h=None,pinch_guard_clutch_FPC_hinge_durability_proven=False,goal_complete=False,source_sha256={str(f.relative_to(R)):sha(f)for f in sorted(files)})
(O/'validation.json').write_text(json.dumps(d,indent=2)+'\n');print(len(prior),'prior hashes preserved;',len(files),'new capture component files frozen.',flush=True)
