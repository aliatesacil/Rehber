import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Execute real controller/adapter/low-level GPIO code with mocked effects."""
from pathlib import Path
import subprocess,os,json,hashlib
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/stm32u575-clutch-feedback';F=R/'firmware/stm32u575/RehberU575ClutchFeedback'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
names=['u575_clutch_old_start_repro','u575_clutch_feedback_motion_test','u575_clutch_feedback_offsets_test','u575_clutch_feedback_hardware_test','u575_clutch_feedback_adapter_test']
files={Path(__file__)}|{p for p in F.iterdir()if p.is_file()}|{R/'tests/stm32u575'/(n+'.cpp')for n in names}|{p for p in (R/'tests/stubs/u575_lid_stubs').rglob('*')if p.is_file()}
files|={R/'firmware/stm32u575/RehberU575LogicPower'/n for n in ['LidMotion.h','LidPwmBounds.h','LidHardware.h','HallOneShot.h']}
initial={str(f.relative_to(R)):sha(f)for f in files};rows=[]
for n in names:
 src=R/'tests/stm32u575'/(n+'.cpp');exe=Path('/tmp')/('rehber-'+n)
 p=subprocess.run(['g++','-std=c++17','-O1','-g','-Wall','-Wextra','-Werror','-fsanitize=address,undefined','-fno-omit-frame-pointer','-I'+str(R/'tests/stubs/u575_lid_stubs'),str(src),'-o',str(exe)],capture_output=True,text=True)
 (O/(n+'-compile.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
 p=subprocess.run([str(exe)],env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0'},capture_output=True,text=True)
 (O/(n+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,(n,p.stderr)
 row=json.loads(p.stdout);rows.append({'test':n,**row});print(n,p.stdout.strip(),flush=True)
assert rows[0]['old_first_pulse_us']==1000 and rows[0]['measured_start_expected_us']==1667
assert rows[1]['scenarios']==824 and rows[2]['scenarios']==199 and rows[2]['feasible_offset_sessions']==84 and rows[2]['range_rejected_before_PWM']==24
assert all(sha(R/f)==h for f,h in initial.items())
(O/'read-test-check.json').write_text(json.dumps({'status':'PASS_CONTROLLER_OFFSET_FAULT_GPIO_AND_ADAPTER_TESTS','tests':rows,'ASan':True,'UBSan':True,'LSan':False,'hardware_effects_mocked':True,'actual_controller_adapter_and_lowlevel_lid_cpp_executed':True,'main_cpp_executed':False,'actual_slider_sensor_bound':False,'physical_test':False,'force_limit_verified':False,'goal_complete':False,'source_sha256':initial},indent=2)+'\n')
