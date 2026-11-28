#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Check real build, native pin contracts, unchanged radio logic and failure paths."""
from pathlib import Path
import hashlib,json,os,re,subprocess,tempfile
from kicad_sexpr import parse,children,child
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/nrf9151-peripherals';P=O/'reports'
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
prior={}
names=['resistor-array-candidate','nrf9151-core','nrf9151-sequenced','nrf9151-radio','nrf9151-mainboard','nrf9151-placement','nrf9151-placement-refinement','molex-camera-candidate','nrf9151-host-firmware','nrf9151-application','nrf9151-navigation']
for name in names:
 for f,h in read(R/'hardware/v10/research'/name/'validation.json')['source_sha256'].items():assert sha(R/f)==h,f;prior[f]=h
build=read(P/'target-build.json')
for f,h in build['source_sha256'].items():assert sha(R/f)==h,f
# Check the entire derivative radio state machine against the frozen original.
base=(R/'firmware/esp32/RehberV11/NrfBoardController.h').read_text().split('class NrfBoardController {')[1]
new=(R/'firmware/esp32/RehberV11Assistive/NrfSystemController.h').read_text().split('class NrfSystemController {')[1].replace('NrfSystemController','NrfBoardController')
a=new.index('  // Single expander owner:');b=new.index('  bool begin() {',a);new=new[:a]+new[b:]
new=new.replace('    peripheralLatch_=NrfExpander::safeLatch;\n','').replace('    if (state_!=NrfBoardState::Off || !peripheralsSafe()) return false;','    if (state_!=NrfBoardState::Off) return false;').replace('  uint16_t peripheralLatch_=NrfExpander::safeLatch;\n','')
assert new==base,'Unexpected radio sequencing delta'
original=(R/'tests/nrf/nrf_board_controller_test.cpp').read_text()
fake=original.split('struct SerialFake:')[0].replace('#include "../firmware/esp32/RehberV11/NrfBoardController.h"','#include "NrfSystemController.h"').replace('#include "../firmware/esp32/RehberV11/NrfModelProbe.h"','#include "NrfModelProbe.h"').replace('NrfBoardController','NrfSystemController')
assert (R/'tests/stubs/peripheral_stubs/NrfFake.h').read_text().split('\n',1)[1]==fake
# Pin names come from the native KiCad symbol, not a second hardcoded SiP pin table.
C=R/'hardware/v10/research/molex-camera-candidate';d={q['ref']:q for q in read(C/'design.json')}
t=parse((C/'mcu_core.kicad_sch').read_text());s=next(s for ls in children(t,'lib_symbols') for s in children(ls,'symbol') if s[1]==d['U201']['lib'])
gpio={child(p,'number')[1]:int(re.search(r'(?:GPIO|IO)(\d+)',child(p,'name')[1])[1]) for unit in children(s,'symbol') for p in children(unit,'pin') if re.search(r'(?:GPIO|IO)(\d+)',child(p,'name')[1])}
expected={'CAM_XCLK':11,'CAM_PCLK':12,'CAM_HREF':13,'CAM_VSYNC':14,'CAM_D0':15,'CAM_D1':16,'CAM_D2':17,'CAM_D3':18,'CAM_D4':21,'CAM_D5':33,'CAM_D6':34,'CAM_D7':35,'I2S_BCLK':38,'I2S_LRCLK':39,'I2S_DOUT':40,'IOX_RESET_N':48,'PWR_SDA':5,'PWR_SCL':6}
bindings=[]
for net,number in expected.items():
 pin=next(p for p,n in d['U201']['pins'].items() if n==net);assert gpio[pin]==number;bindings.append(dict(net=net,GPIO=number,SiP_pin=pin))
for p,n in {'1':'CAM_IO_EN','2':'CAM_ANALOG_EN','3':'CAM_CORE_EN','4':'CAM_PWDN_CMD','5':'CAM_RESET_N_CMD','7':'AMP_EN'}.items():assert d['U101']['pins'][p]==n
for ref,value,en,rail in [('U701','TPS7A2018PDQNR','CAM_IO_EN','CAM_DOVDD'),('U702','TPS7A2028PDQNR','CAM_ANALOG_EN','CAM_AVDD'),('U703','TPS7A2015PDQNR','CAM_CORE_EN','CAM_DVDD')]:
 assert d[ref]['value']==value and d[ref]['pins']['3']==en and d[ref]['pins']['1']==rail
assert d['U401']['value']=='MAX98357AEWL+T'
for ref,src,dst,pin in [('R403','I2S_BCLK','AUDIO_BCLK','C1'),('R404','I2S_LRCLK','AUDIO_LRCLK','C3'),('R405','I2S_DOUT','AUDIO_DIN','B1')]:
 assert d[ref]['pins']=={'1':src,'2':dst} and d['U401']['pins'][pin]==dst
# Real application code + deterministic SDK stubs. Prior scenarios are replayed
# on the new controller with only type/include substitution, no test weakening.
tests=[]
with tempfile.TemporaryDirectory(prefix='rehber-peripherals-') as tmp:
 root=Path(tmp);regression=root/'nrf_regression.cpp'
 regression.write_text(original.replace('#include "../firmware/esp32/RehberV11/NrfBoardController.h"','#include "NrfSystemController.h"').replace('#include "../firmware/esp32/RehberV11/NrfModelProbe.h"','#include "NrfModelProbe.h"').replace('NrfBoardController','NrfSystemController'))
 commands=[('nrf_system_regression',[regression]),('nrf_peripheral_session_test',[R/'tests/nrf/nrf_peripheral_session_test.cpp']),('system_camera_capture_test',[R/'tests/media/system_camera_capture_test.cpp',R/'firmware/esp32/RehberV11Assistive/CameraSccb.cpp']),('system_audio_i2s_test',[R/'tests/media/system_audio_i2s_test.cpp']),('nrf_assistive_sketch_test',[R/'tests/nrf/nrf_assistive_sketch_test.cpp',R/'firmware/esp32/RehberV11Assistive/CameraSccb.cpp'])]
 for name,sources in commands:
  cmd=['c++','-std=c++17','-Wall','-Wextra','-Werror','-Wno-misleading-indentation','-g','-O1','-fsanitize=address,undefined','-fno-omit-frame-pointer']
  if name=='nrf_system_regression':cmd+=['-Wno-error=range-loop-construct']
  for inc in ['tests/stubs/assistive_sketch_stubs','tests/stubs/peripheral_stubs','tests/stubs/nrf_esp32_stubs','tests/stubs/esp32_stubs','firmware/esp32/RehberV11Assistive','firmware/esp32/RehberV11Navigation','firmware/esp32/RehberV11','firmware/esp32/RehberV10','firmware/protocol']:cmd+=['-I',str(R/inc)]
  cmd+=['-DREHBER_CAMERA_MODEL=3660','-DREHBER_CAMERA_CORE_MV=1500','-DREHBER_AUDIO_GAIN_DB=6']
  exe=root/name;subprocess.run(cmd+[str(p) for p in sources]+['-o',str(exe)],check=True)
  run=subprocess.run([str(exe)],capture_output=True,text=True,env=os.environ|{'ASAN_OPTIONS':'detect_leaks=0'})
  (P/(name+'.log')).write_text(run.stdout+run.stderr);assert run.returncode==0,run.stderr
  tests.append(dict(name=name,output=run.stdout.strip(),sanitizers='ASan+UBSan; LeakSanitizer disabled in sandbox',physical=False))
android=(R/'apps/android/app/src/main/java/org/rehber/bileklik/UsbRouteTransfer.java').read_text();sketch=(R/'firmware/esp32/RehberV11Assistive/RehberV11Assistive.ino').read_text()
for marker in ['REHBER-V10-ROUTE/1','READY-V10-FLASH1','OK-V10-FLASH1']:assert marker in android and marker in sketch
result=dict(status='PASS',tests=tests,native_GPIO_net_bindings=bindings,camera_supply_profile_matches=True,audio_WLP_profile_matches=True,
 radio_state_machine_preserved_except_off_domain_start_interlock=True,one_expander_owner=True,shared_reset_waits_for_quiescence=True,
 prior_unique_hashed_files_preserved=len(prior),prior_sha256=prior,Android_markers_match=True,
 native_target_built=True,physical_test=False,complete_firmware=False,cellular_OCR_integrated=False,full_fit_proven=False)
(P/'check.json').write_text(json.dumps(result,indent=2)+'\n')
for test in tests:print(test['output'])
print('PASS:',len(bindings),'native camera/audio GPIO bindings;',len(prior),'previous hashed files preserved. No hardware execution.')
