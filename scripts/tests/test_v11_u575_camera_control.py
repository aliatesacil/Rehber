#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Exercise actual new camera control/transport sources with simulated hardware."""
from pathlib import Path
import subprocess,hashlib,json,os
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/stm32u575-camera-control';F=R/'firmware/stm32u575/RehberU575CameraControl';P=R/'tests/stubs/u575_camera_control_stubs';src=R/'tests/stm32u575/u575_camera_control_test.cpp';exe=R/'.tools/u575-camera-control-test'
subprocess.run(['g++','-std=c++17','-O1','-g','-Wall','-Wextra','-Werror','-fsanitize=address,undefined','-fno-omit-frame-pointer','-I'+str(P),str(src),'-o',str(exe)],check=True)
p=subprocess.run([str(exe)],env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0'},capture_output=True,text=True);(O/'control-test.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
assert '88 actual transport + camera clock/control source scenarios' in p.stdout
files=[Path(__file__),src,*sorted(P.iterdir()),F/'BoardPins.h',F/'TransportHardware.h',F/'RailConversion.h',F/'CameraControlHardware.h',F/'camera_control_hardware.cpp',F/'CameraDmaHardware.h',F/'transport_hardware.cpp']
(O/'control-test-check.json').write_text(json.dumps(dict(status='PASS',output=p.stdout,ASan=True,UBSan=True,source_scenarios=88,inherited_transport_scenarios=56,new_control_scenarios=32,hardware_effects_mocked=True,physical_timing=False,physical_sensor_test=False,goal_complete=False,source_sha256={str(f.relative_to(R)):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}),indent=2)+'\n');print(p.stdout)
