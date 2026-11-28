#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import hashlib,json,os,subprocess
from PIL import Image
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/stm32u575-camera-dma';F=R/'firmware/stm32u575/RehberU575CameraDma';P=O/'fixtures';P.mkdir(exist_ok=True)
Image.new('RGB',(1600,1200),(40,100,160)).save(P/'baseline.jpg',quality=85)
Image.new('RGB',(1600,1200),(40,100,160)).save(P/'progressive.jpg',quality=85,progressive=True)
Image.new('RGB',(1600,1199),(40,100,160)).save(P/'wrong-dimensions.jpg',quality=85)
exe=R/'.tools/u575-camera-dma-test';src=R/'tests/stm32u575/u575_camera_dma_test.cpp'
subprocess.run(['g++','-std=c++17','-O1','-g','-Wall','-Wextra','-Werror','-fsanitize=address,undefined','-fno-omit-frame-pointer','-I'+str(F),str(src),'-o',str(exe)],check=True)
p=subprocess.run([str(exe),*[str(P/n) for n in ['baseline.jpg','progressive.jpg','wrong-dimensions.jpg']]],env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0'},capture_output=True,text=True);(O/'core-test.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
files=[Path(__file__),src,F/'CameraDmaCore.h',F/'JpegFrame.h',*P.iterdir()]
(O/'core-test-check.json').write_text(json.dumps(dict(status='PASS',output=p.stdout,ASan=True,UBSan=True,hardware_effects_mocked=True,structural_JPEG_only=True,entropy_decode=False,physical_test=False,goal_complete=False,source_sha256={str(f.relative_to(R)):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}),indent=2)+'\n');print(p.stdout)
