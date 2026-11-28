#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,os,subprocess
R=Path(__file__).resolve().parents[1];O=R/'hardware/v10/research/servo-camera-inside';O.mkdir(parents=True,exist_ok=True)
exe=Path('/tmp/rehber-camera-lid-test')
cmd=['g++','-std=c++17','-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer',str(R/'tests/media/camera_lid_test.cpp'),'-o',str(exe)]
subprocess.run(cmd,check=True)
p=subprocess.run([str(exe)],env=dict(os.environ,ASAN_OPTIONS='detect_leaks=0'),capture_output=True,text=True,check=True)
t=json.loads(p.stdout);assert t['scenarios']==132 and t['assertions']==14714
arm=Path('/tmp/rehber-stm32-arm/bin/arm-none-eabi-g++');assert arm.is_file()
obj=O/'camera-lid-arm-compile.o'
acmd=[str(arm),'-std=c++17','-mcpu=cortex-m33','-mthumb','-mfpu=fpv5-sp-d16','-mfloat-abi=hard','-Os','-fno-exceptions','-fno-rtti','-c',str(R/'firmware/mechanics/CameraLidCompileCheck.cpp'),'-o',str(obj)]
subprocess.run(acmd,check=True)
header=subprocess.check_output(['/tmp/rehber-stm32-arm/bin/arm-none-eabi-readelf','-h',str(obj)],text=True)
assert 'ARM' in header and 'REL (Relocatable file)' in header
(O/'arm-compile-header.txt').write_text(header)
files=['firmware/mechanics/CameraLidController.h','firmware/mechanics/CameraLidCompileCheck.cpp','tests/media/camera_lid_test.cpp','scripts/test_v12_camera_lid.py']
t.update(status='PASS',ASan=True,UBSan=True,LSan=False,LSan_reason='sandbox ptrace prevents LeakSanitizer; detect_leaks=0 only, address/undefined sanitizers remain enabled',ARM_Cortex_M33_object_compiled=True,ARM_executable_linked=False,board_pins_bound=False,physical_test=False,actual_servo_PWM_calibrated=False,default_motion_enabled=False,source_sha256={s:hashlib.sha256((R/s).read_bytes()).hexdigest()for s in files})
(O/'controller-test.json').write_text(json.dumps(t,indent=2)+'\n');print(p.stdout.strip(),';ARM object compile only, no board integration')
