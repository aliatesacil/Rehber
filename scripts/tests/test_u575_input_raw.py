import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Real shared transport, adapter/session and frozen acquisition core under mocks."""
from pathlib import Path
import subprocess,os,json,hashlib
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/stm32u575-input-raw';F=R/'firmware/stm32u575/RehberU575InputRaw';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert not(O/'review-manifest.json').exists(),'Frozen stage: create a new revision'
files={p for p in F.iterdir()if p.is_file()}|{R/'firmware/sensors/Tmag3001Pair.h',Path(__file__),R/'tests/stm32u575/u575_input_raw_test.cpp',R/'tests/stm32u575/u575_input_raw_fixture.h',R/'tests/stm32u575/u575_input_raw_legacy_transport_test.cpp',R/'tests/stm32u575/tmag3001_pair_test.cpp'}|{p for p in(R/'tests/stubs/u575_input_park_stubs').rglob('*')if p.is_file()}
initial={str(p.relative_to(R)):sha(p)for p in files};rows=[]
for name in ['u575_input_raw_test','tmag3001_pair_test','u575_input_raw_legacy_transport_test']:
 out=Path('/tmp')/('rehber-raw-'+name)
 cmd=['g++','-std=c++17','-O1','-g','-Wall','-Wextra','-Werror','-fsanitize=address,undefined','-fno-omit-frame-pointer','-ffunction-sections','-fdata-sections','-Wl,--gc-sections','-I'+str(R/'tests/stubs/u575_input_park_stubs'),str(R/'tests/stm32u575'/(name+'.cpp')),'-o',str(out)]
 p=subprocess.run(cmd,capture_output=True,text=True);(O/(name+'-compile.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
 p=subprocess.run([str(out)],capture_output=True,text=True,env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0'});(O/(name+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
 rows.append({'test':name,**json.loads(p.stdout)});print(name,p.stdout.strip(),flush=True)
assert rows[0]['scenarios']==23 and rows[0]['policy_write_combinations']==8388608 and rows[1]['scenarios']==163 and rows[2]['scenarios']==18
assert all(sha(R/f)==h for f,h in initial.items())
(O/'test-check.json').write_text(json.dumps({'status':'PASS_RAW_ACQUISITION_REAL_HAL_BINDING_AND_SESSION_WITH_MOCKS','tests':rows,'ASan':True,'UBSan':True,'LSan':False,'actual_transport_cpp_adapter_session_and_raw_core_executed':True,'HAL_sensor_GPIO_and_time_effects_mocked':True,'main_cpp_executed':False,'all_runtime_main_gates_proven_by_host_test':False,'repair_sleep_ACK_not_physical_sleep_current':True,'physical_test':False,'goal_complete':False,'source_sha256':initial},indent=2)+'\n')
