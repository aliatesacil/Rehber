#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Run real power/probe and inherited app headers with simulated I/O faults."""
from pathlib import Path
import subprocess,os,json,hashlib,re
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/stm32u575-camera-power';F=R/'firmware/stm32u575/RehberU575CameraPower';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();rows=[]
for name in ['u575_camera_power_test','u575_camera_power_application_test']:
 src=R/'tests/stm32u575'/(name+'.cpp');exe=R/'.tools'/name
 cmd=['g++','-std=c++17','-O1','-g','-Wall','-Wextra','-Werror','-I'+str(R/'firmware/protocol'),'-DREHBER_CAMERA_MODEL=3660','-DREHBER_CAMERA_CORE_MV=1500','-fsanitize=address,undefined','-fno-omit-frame-pointer',str(src),'-o',str(exe)]
 subprocess.run(cmd,check=True)
 q=subprocess.run([str(exe)],env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0'},capture_output=True,text=True);(O/(name+'.log')).write_text(q.stdout+q.stderr);assert q.returncode==0,q.stderr
 print(q.stdout,end='');rows.append(dict(source=str(src.relative_to(R)),output=q.stdout))
metrics=re.search(r'(\d+) actual .* scenarios; (\d+) assertions; (\d+) I/O fail points',rows[0]['output']);assert metrics
count,assertions,failpoints=map(int,metrics.groups());assert count==1483 and failpoints==1465 and assertions>=19644
assert '27 persistent' in rows[1]['output'] and '17267 assertions' in rows[1]['output']
files=[Path(__file__),*[R/v['source'] for v in rows],R/'tests/stm32u575/u575_nrf_host_fixture.h',R/'tests/stm32u575/u575_flash_fixture.h',R/'firmware/protocol/NrfPositionWire.h',*[p for p in F.iterdir() if p.suffix=='.h']]
d=dict(status='PASS',tests=rows,power_probe_scenarios=count,power_probe_assertions=assertions,IO_failure_positions=failpoints,application_scenarios=27,application_assertions=17267,ASan=True,UBSan=True,actual_headers_used=True,hardware_effects_mocked=True,camera_control_and_DMA_callbacks_mocked=True,no_actual_sensor_or_rail_measurement=True,goal_complete=False,source_sha256={str(p.relative_to(R)):sha(p) for p in files})
(O/'power-test-check.json').write_text(json.dumps(d,indent=2)+'\n')
