#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native build, fresh READ behavior, reused power contracts and Android RCF1."""
from pathlib import Path
import argparse,hashlib,json,os,re,shutil,subprocess,tempfile
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/nrf9151-read';P=O/'reports';P.mkdir(parents=True,exist_ok=True)
parser=argparse.ArgumentParser();parser.add_argument('--sdk',default='/tmp/rehber-ncs-sdk');a=parser.parse_args();S=Path(a.sdk)
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
names=['resistor-array-candidate','nrf9151-core','nrf9151-sequenced','nrf9151-radio','nrf9151-mainboard','nrf9151-placement','nrf9151-placement-refinement','molex-camera-candidate','nrf9151-host-firmware','nrf9151-application','nrf9151-navigation','nrf9151-peripherals','nrf9151-cellular']
prior={}
for name in names:
 for f,h in read(R/'hardware/v10/research'/name/'validation.json')['source_sha256'].items():assert sha(R/f)==h,f;prior[f]=h
b=read(P/'target-build.json');assert b['status']=='PASS'
for f,h in b['source_sha256'].items():assert sha(R/f)==h,f
cell=read(R/'hardware/v10/research/nrf9151-cellular/reports/check.json')
for f,h in cell['SDK_files_sha256'].items():assert sha(S/f)==h,f
common=['-Wall','-Wextra','-Werror','-Wno-misleading-indentation','-g','-O1','-fsanitize=address,undefined','-fno-omit-frame-pointer']
c=['cc','-std=c11']+common+['-I',str(R/'tests/stubs/cell_stubs'),'-I',str(S/'nrfxlib/nrf_modem/include'),'-I',str(S/'nrf/include'),'-I',str(R/'firmware/protocol')]
cpp=['c++','-std=c++17']+common
for p in ['tests/stubs/read_sketch_stubs','tests/stubs/assistive_sketch_stubs','tests/stubs/peripheral_stubs','tests/stubs/nrf_esp32_stubs','tests/stubs/esp32_stubs','firmware/esp32/RehberV11Read','firmware/esp32/RehberV11Assistive','firmware/esp32/RehberV11Cellular','firmware/esp32/RehberV11Navigation','firmware/esp32/RehberV11','firmware/esp32/RehberV10','firmware/protocol']:cpp+=['-I',str(R/p)]
cpp+=['-DREHBER_CAMERA_MODEL=3660','-DREHBER_CAMERA_CORE_MV=1500','-DREHBER_AUDIO_GAIN_DB=6']
tests=[];env=os.environ|{'ASAN_OPTIONS':'detect_leaks=0'}
def run(name,cmd,input=None):
 p=subprocess.run(cmd,input=input,capture_output=True,text=True,env=env)
 (P/(name+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
 tests.append(dict(name=name,output=p.stdout.strip(),sanitizers='ASan+UBSan; LeakSanitizer disabled in sandbox',physical=False));print(p.stdout.strip(),flush=True)
with tempfile.TemporaryDirectory(prefix='rehber-read-') as tmp:
 T=Path(tmp);obj=T/'backend.o'
 subprocess.run(c+['-Wno-unused-function','-DCELL_BACKEND_LIBRARY','-c',str(R/'tests/nrf/nrf_cell_backend_test.c'),'-o',str(obj)],check=True)
 for name in ['nrf_read_settings_test','nrf_read_clock_ids_test','nrf_read_settings_interop_test','nrf_read_sketch_test']:
  extra=[str(R/'firmware/esp32/RehberV11Read/CameraSccb.cpp'),str(obj)] if name=='nrf_read_sketch_test' else []
  subprocess.run(cpp+[str(R/'tests/nrf'/(name+'.cpp'))]+extra+['-o',str(T/name)],check=True)
 for name in ['nrf_read_settings_test','nrf_read_clock_ids_test']:run(name,[str(T/name)])
 java=R/'apps/android/app/src/main/java/org/rehber/bileklik/CellularSettingsBinary.java'
 subprocess.run([shutil.which('javac') or str(R/'.tools/java/usr/lib/jvm/java-21-openjdk-amd64/bin/javac'),'-d',str(T),str(java),str(R/'tests/app/SettingsInterop.java')],check=True)
 vectors=subprocess.run([shutil.which('java') or str(R/'.tools/java/usr/lib/jvm/java-21-openjdk-amd64/bin/java'),'-cp',str(T),'SettingsInterop'],capture_output=True,text=True,check=True).stdout
 run('android_nordic_rcf1_interop',[str(T/'nrf_read_settings_interop_test')],vectors)
 modes=[['happy'],['no_utc'],['corrupt_gps'],['bad_id'],['bad_http'],['close_fail'],['tls_fail'],['late_poll'],['aim_timeout'],['camera_bus_fault'],['audio_bus_fault'],['input_fault'],['startup_fault'],['upload_busy']]
 modes += [['stop',s] for s in ['clock','prompt','aim','capture','modem','probe','open','image','receive','close','speech']]
 for mode in modes:run('read_sketch_'+'_'.join(mode),[str(T/'nrf_read_sketch_test')]+mode)
android=(R/'apps/android/app/src/main/java/org/rehber/bileklik/UsbRouteTransfer.java').read_text();sketch=(R/'firmware/esp32/RehberV11Read/RehberV11Read.ino').read_text()
for marker in ['REHBER-V10-ROUTE/1','READY-V10-FLASH1','OK-V10-FLASH1','REHBER-V10-CONFIG/1 MAX=4366','READY-V10-CONFIG1','OK-V10-CONFIG1']:assert marker in android and marker in sketch,marker
settings_evidence=read(R/'hardware/v10/research/android-cellular-settings/reports/validation.json')
apk_hash=sha(R/'release/rehber-debug.apk');assert apk_hash==settings_evidence['public_APK_sha256']
for rel in ['apps/android/app/src/main/java/org/rehber/bileklik/CellularSettingsBinary.java','apps/android/app/src/main/java/org/rehber/bileklik/UsbRouteTransfer.java']:
 assert sha(R/rel)==settings_evidence['source_sha256'][rel]
assert sketch.index('readIds.beginEarly()')<sketch.index('initialized=board.begin()')
result=dict(status='PASS',tests=tests,prior_sha256=prior,prior_unique_hashed_files_preserved=len(prior),actual_Nordic_backend_linked_in_sketch_test=True,GNSS_GPIO_socket_DER_and_decoder_mocked=True,Android_RCF1_and_route_markers_match=True,Android_APK_unchanged=True,Android_APK_sha256=apk_hash,PEM_max_bytes=3584,RCF1_framing_max_bytes=4366,NVS_namespace='nrfcell',NVS_encrypted=False,native_ESP32_app_built=True,physical_test=False,live_TLS_OCR_test=False,complete_firmware=False)
(P/'check.json').write_text(json.dumps(result,indent=2)+'\n')
print('PASS:',len(modes),'READ orchestration scenarios;',len(prior),'previous evidence files preserved. No physical or live service test.')
