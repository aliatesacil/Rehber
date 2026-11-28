#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Run actual protocol/client/backend/UART paths with sanitizers and SDK headers."""
from pathlib import Path
import argparse,hashlib,json,os,subprocess,tempfile
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/nrf9151-cellular';P=O/'reports'
parser=argparse.ArgumentParser();parser.add_argument('--sdk',default='/tmp/rehber-ncs-sdk');a=parser.parse_args();S=Path(a.sdk)
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
names=['resistor-array-candidate','nrf9151-core','nrf9151-sequenced','nrf9151-radio','nrf9151-mainboard','nrf9151-placement','nrf9151-placement-refinement','molex-camera-candidate','nrf9151-host-firmware','nrf9151-application','nrf9151-navigation','nrf9151-peripherals']
prior={}
for name in names:
 for f,h in read(R/'hardware/v10/research'/name/'validation.json')['source_sha256'].items():assert sha(R/f)==h,f;prior[f]=h
for name in ['target-build.json','esp32-client-compile.json']:
 b=read(P/name);assert b['status']=='PASS'
 for f,h in b['source_sha256'].items():assert sha(R/f)==h,f
config=(P/'application.config').read_text()
for setting in ['CONFIG_MODEM_KEY_MGMT=y','CONFIG_NRF_MODEM_LIB=y','CONFIG_UART_ASYNC_API=y','# CONFIG_NETWORKING is not set','# CONFIG_CONSOLE is not set','CONFIG_TFM_LOG_LEVEL_SILENCE=y']:
 assert setting in config,setting
tests=[]
common=['-Wall','-Wextra','-Werror','-Wno-misleading-indentation','-g','-O1','-fsanitize=address,undefined','-fno-omit-frame-pointer']
cpp=['c++','-std=c++17']+common
for path in ['firmware/esp32/RehberV11Cellular','firmware/esp32/RehberV11','firmware/esp32/RehberV10','firmware/protocol']:cpp+=['-I',str(R/path)]
c=['cc','-std=c11']+common+['-I',str(R/'tests/stubs/cell_stubs'),'-I',str(S/'nrfxlib/nrf_modem/include'),'-I',str(S/'nrf/include'),'-I',str(R/'firmware/protocol')]
app=['cc','-std=c11']+common
for path in ['tests/stubs/cell_app_stubs','tests/stubs/nrf91_nav_stubs','tests/stubs/nrf91_stubs','firmware/nrf91/RehberNrf91/src','firmware/nrf91/RehberNrf91Nav/src','firmware/protocol']:app+=['-I',str(R/path)]
with tempfile.TemporaryDirectory(prefix='rehber-cellular-') as temp:
 T=Path(temp);obj=T/'backend.o'
 subprocess.run(c+['-Wno-unused-function','-DCELL_BACKEND_LIBRARY','-c',str(R/'tests/nrf/nrf_cell_backend_test.c'),'-o',str(obj)],check=True)
 commands=[('nrf_cell_wire_client_test',cpp,[]),('nrf_cell_backend_test',c,[]),('nrf_cell_application_test',app,[str(R/'firmware/nrf91/RehberNrf91/src/protocol.c'),'-lm']),('nrf_ocr_transfer_test',cpp,[str(obj)])]
 for name,cmd,extra in commands:
  ext='.cpp' if cmd[0]=='c++' else '.c';exe=T/name
  subprocess.run(cmd+[str(R/'tests/nrf'/(name+ext))]+extra+['-o',str(exe)],check=True)
  run=subprocess.run([str(exe)],capture_output=True,text=True,env=os.environ|{'ASAN_OPTIONS':'detect_leaks=0'})
  (P/(name+'.log')).write_text(run.stdout+run.stderr);assert run.returncode==0,run.stderr
  tests.append(dict(name=name,output=run.stdout.strip(),sanitizers='ASan+UBSan; LeakSanitizer disabled in sandbox',physical=False))
sdk_files=['nrfxlib/nrf_modem/include/nrf_socket.h','nrfxlib/nrf_modem/include/nrf_errno.h','nrfxlib/nrf_modem/include/nrf_modem_at.h','nrf/include/modem/modem_key_mgmt.h','nrf/lib/modem_key_mgmt/modem_key_mgmt.c']
result=dict(status='PASS',tests=tests,prior_sha256=prior,prior_unique_hashed_files_preserved=len(prior),SDK_files_sha256={f:sha(S/f) for f in sdk_files},native_Nordic_app_built=True,ESP32_client_native_object_built=True,ESP32_application_integrated=False,cellular_OCR_hardware_test=False,physical_test=False,complete_firmware=False)
(P/'check.json').write_text(json.dumps(result,indent=2)+'\n')
for test in tests:print(test['output'])
print('PASS:',len(prior),'previous evidence files preserved; no thread scheduling, radio, TLS server, eSIM or physical validation claimed.')
