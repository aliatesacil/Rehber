#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Check the real nonblocking executor and shared-power wrapper with simulated I/O."""
from pathlib import Path
import subprocess,os,json,hashlib,re
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/stm32u575-camera-config';F=R/'firmware/stm32u575/RehberU575CameraConfig';sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();rows=[]
for name in ['u575_camera_config_test','u575_camera_config_integration_test']:
 src=R/'tests/stm32u575'/(name+'.cpp');exe=R/'.tools'/name
 subprocess.run(['g++','-std=c++17','-O1','-g','-Wall','-Wextra','-Werror','-I'+str(R/'firmware/protocol'),'-DREHBER_CAMERA_MODEL=3660','-DREHBER_CAMERA_CORE_MV=1500','-fsanitize=address,undefined','-fno-omit-frame-pointer',str(src),'-o',str(exe)],check=True)
 argv=[str(exe)]+([str(O/'source-oracle-trace.txt')] if name=='u575_camera_config_test' else [])
 p=subprocess.run(argv,env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0'},capture_output=True,text=True);(O/(name+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr;print(p.stdout,end='');rows.append(dict(source=str(src.relative_to(R)),output=p.stdout))
assert '557 configuration' in rows[0]['output'] and '221299 assertions' in rows[0]['output'] and '264 bus fail/drop positions each' in rows[0]['output']
assert '2016 actual' in rows[1]['output'] and '98878 assertions' in rows[1]['output'] and 'config integration bus points=264' in rows[1]['output']
files=[Path(__file__),*[R/q['source'] for q in rows],R/'tests/stm32u575/u575_nrf_host_fixture.h',O/'program-source-check.json',O/'source-oracle-trace.txt',*[f for f in F.iterdir() if f.suffix=='.h']]
d=dict(status='PASS',tests=rows,executor_scenarios=557,executor_assertions=221299,integration_scenarios=2016,integration_assertions=98878,inherited_power_scenarios_reexecuted=1483,new_integration_scenarios=533,configuration_bus_calls=264,fail_and_late_lease_drop_positions_each=264,critical_readback_registers=20,source_sequence_compared_to_compiled_pinned_original=True,ASan=True,UBSan=True,actual_headers_used=True,hardware_effects_mocked=True,configuration_C_transport_callbacks_mocked=True,sensor_settings_or_capture_not_physically_qualified=True,goal_complete=False,source_sha256={str(f.relative_to(R)):sha(f) for f in files})
(O/'config-test-check.json').write_text(json.dumps(d,indent=2)+'\n')
