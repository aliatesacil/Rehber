#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Check exact memory matching for original and PICO1 hardware profiles."""
from pathlib import Path
import hashlib,json,os,subprocess,tempfile
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'hardware/v10/research/pico1-candidate/firmware/reports';OUT.mkdir(parents=True,exist_ok=True)
rows=[]
with tempfile.TemporaryDirectory(prefix='rehber-memory-profile-') as tmp:
 for profile in [0,1]:
  binary=Path(tmp)/f'memory-{profile}'
  subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-pedantic','-fsanitize=address,undefined','-fno-omit-frame-pointer',f'-DREHBER_PICO1_N8R2={profile}','tests/app/board_memory_profile_v10_test.cpp','-o',str(binary)],cwd=ROOT,check=True)
  result=subprocess.run([str(binary)],cwd=ROOT,env=dict(os.environ,ASAN_OPTIONS='detect_leaks=0'),capture_output=True,text=True,check=True)
  rows.append(dict(profile=profile,cases=12,output=result.stdout.strip()))
 for value in [-1,2,8]:
  result=subprocess.run(['g++','-std=c++17','-I.','-x','c++','-fsyntax-only',f'-DREHBER_PICO1_N8R2={value}','-'],input='#include "firmware/esp32/RehberV10/BoardMemoryProfile.h"\n',cwd=ROOT,text=True,capture_output=True)
  assert result.returncode!=0 and 'static assertion failed' in result.stderr
files=['firmware/esp32/RehberV10/BoardMemoryProfile.h','firmware/esp32/RehberV10/RehberV10.ino','tests/app/board_memory_profile_v10_test.cpp']
r=dict(scope='Host memory guard tests with ASan/UBSan; not physical flash/PSRAM detection',results=rows,invalid_compile_profiles_rejected=3,physical_test=False,source_sha256={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in files})
(OUT/'memory-profile-check.json').write_text(json.dumps(r,indent=2)+'\n');print('24 memory guard cases and 3 invalid profile compile rejections PASS')
