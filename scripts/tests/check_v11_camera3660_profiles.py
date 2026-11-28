#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Run both board-profile host suites and reject mismatched core-voltage builds."""
from pathlib import Path
import hashlib,json,os,subprocess,tempfile
root=Path(__file__).resolve().parents[2]
out=root/'hardware/v10/research/camera3660-coherent-candidate/reports';out.mkdir(parents=True,exist_ok=True)
rows=[]
with tempfile.TemporaryDirectory(prefix='rehber-camera-profile-') as work:
    for model,mv in [(2640,1300),(3660,1500)]:
        for test in ['camera_power_v10','camera_capture_v10','esp32_bringup_hal','camera_profile_v10']:
            binary=Path(work)/f'{test}-{model}'
            cmd=['g++','-std=c++17','-Wall','-Wextra','-Werror','-pedantic','-fsanitize=address,undefined','-fno-omit-frame-pointer',
                 '-Itests/stubs/esp32_stubs','-DREHBER_PICO1_N8R2=1','-DREHBER_AUDIO_GAIN_DB=6',f'-DREHBER_CAMERA_MODEL={model}',f'-DREHBER_CAMERA_CORE_MV={mv}',f'tests/media/{test}_test.cpp']
            if test in ['camera_capture_v10','camera_profile_v10']:cmd.append('firmware/esp32/RehberV10/CameraSccb.cpp')
            subprocess.run(cmd+['-o',str(binary)],cwd=root,check=True)
            result=subprocess.run([str(binary)],cwd=root,env=dict(os.environ,ASAN_OPTIONS='detect_leaks=0'),check=True,capture_output=True,text=True)
            (out/f'{test}-{model}.txt').write_text(result.stdout)
            rows.append(dict(model=model,test=test,cases=int(result.stdout.split()[0]),passed=True))
    for flags in [['-DREHBER_CAMERA_MODEL=3660'],['-DREHBER_CAMERA_CORE_MV=1500'],['-DREHBER_CAMERA_MODEL=5640']]:
        result=subprocess.run(['g++','-std=c++17','-I.','-x','c++','-fsyntax-only',*flags,'-'],input='#include "firmware/esp32/RehberV10/CameraBoardProfile.h"\n',cwd=root,text=True,capture_output=True)
        assert result.returncode!=0 and 'static assertion failed' in result.stderr
sources=[root/'firmware/esp32/RehberV10'/n for n in ['CameraBoardProfile.h','CameraPower.h','CameraSccb.cpp','CameraCapture.h','Esp32Bringup.h','RehberV10.ino']]
sources += [root/'tests/media'/f'{n}_test.cpp' for n in ['camera_power_v10','camera_capture_v10','camera_profile_v10']] + [root/'tests/esp32'/'esp32_bringup_hal_test.cpp']
r=dict(memory_profile='PICO1 N8R2',audio_gain_dB=6,scope='Host simulations with ASan/UBSan, not physical camera or voltage measurement',results=rows,
    compile_rejection_cases=3,default_model=2640,default_core_mV=1300,experimental_model=3660,experimental_core_mV=1500,
    default_startup_stop_instants=534,experimental_startup_stop_instants=552,
    module_selected=False,physical_test=False,complete_camera=False,
    source_sha256={str(f.relative_to(root)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sources})
(out/'host-check.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r['results'],indent=2));print('3 mismatched/unsupported profile builds rejected')
