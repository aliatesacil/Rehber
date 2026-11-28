#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Compile the portable client with the real ESP32-S3 compiler, without flashing.
This produces a relocatable ABI probe, NOT an integrated Arduino application.
"""
from pathlib import Path
import argparse,hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];P=R/'hardware/v10/research/nrf9151-cellular/reports'
P.mkdir(parents=True,exist_ok=True)
parser=argparse.ArgumentParser();parser.add_argument('--toolchain',default='/tmp/rehber-v03-tools/data/packages/esp32/tools/esp-x32/2507');a=parser.parse_args()
compiler=Path(a.toolchain)/'bin/xtensa-esp32s3-elf-g++';obj=P/'esp32-client-compile-probe.o'
cmd=[str(compiler),'-std=c++17','-Os','-g','-Wall','-Wextra','-Werror','-Wno-misleading-indentation','-fno-exceptions','-fno-rtti']
for inc in ['firmware/esp32/RehberV11Cellular','firmware/esp32/RehberV11','firmware/esp32/RehberV10','firmware/protocol']:cmd+=['-I',str(R/inc)]
cmd+=['-c',str(R/'tests/nrf/nrf_cell_target_compile.cpp'),'-o',str(obj)]
result=subprocess.run(cmd,capture_output=True,text=True)
(P/'esp32-client-compile.log').write_text(result.stdout+result.stderr);assert result.returncode==0,result.stderr
data=obj.read_bytes();assert data[:6]==b'\x7fELF\x01\x01' and int.from_bytes(data[16:18],'little')==1 and int.from_bytes(data[18:20],'little')==94
version=subprocess.run([str(compiler),'--version'],capture_output=True,text=True,check=True).stdout.splitlines()[0]
files=list((R/'firmware/esp32/RehberV11Cellular').glob('*.h'))+[R/'firmware/esp32/RehberV11/NrfModelProbe.h',R/'firmware/protocol/NrfCellWire.h',R/'firmware/protocol/NrfCellPolicy.h',R/'firmware/esp32/RehberV10/OcrAudioResponse.h',R/'tests/nrf/nrf_cell_target_compile.cpp',Path(__file__),obj]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
report=dict(status='PASS',compiler=version,machine='EM_XTENSA',ELF_type='ET_REL',scope='compile-only portable RPC and HTTP upload client; not an ESP32 application build',Arduino_application_integrated=False,flashable=False,physical_test=False,source_sha256={str(p.relative_to(R)):sha(p) for p in files})
(P/'esp32-client-compile.json').write_text(json.dumps(report,indent=2)+'\n')
print('PASS: ESP32-S3 relocatable client object; not a flashable app or hardware test.')
