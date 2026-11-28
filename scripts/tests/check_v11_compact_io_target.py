#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Test the isolated PCAL6416A port, full real READ sketch and legacy integrity."""
from pathlib import Path
import argparse, hashlib, json, os, subprocess, tempfile

R=Path(__file__).resolve().parents[2]
O=R/'hardware/v10/research/nrf9151-compact-io-target'
P=O/'reports';P.mkdir(parents=True,exist_ok=True)
parser=argparse.ArgumentParser()
parser.add_argument('--sdk',default='/tmp/rehber-compact-io-sdk-headers')
S=Path(parser.parse_args().sdk)
read=lambda f:json.loads(f.read_text())
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
old=read(R/'hardware/v10/research/nrf9151-compact-io-firmware/validation.json')
names=old['prior_manifest_names']+['nrf9151-compact-io-firmware']
prior={}
for name in names:
    for f,h in read(R/'hardware/v10/research'/name/'validation.json')['source_sha256'].items():
        if f in prior:assert prior[f]==h,f
        prior[f]=h
for f,h in prior.items():assert sha(R/f)==h,f
sdk=read(R/'hardware/v10/research/nrf9151-compact-io-firmware/sdk-headers.json')
for file in sdk['files']:assert sha(S/file['path'])==file['sha256'],file['path']

F=R/'firmware/esp32/RehberV11CompactTarget'
# Shared application logic remains byte-identical except the testable angle include.
app=(F/'RehberV11CompactTarget.ino').read_text()
assert app.replace('#include <Esp32NrfBoard.h>','#include "Esp32NrfBoard.h"',1)==(R/'firmware/esp32/RehberV11Idle/RehberV11Idle.ino').read_text()
changed={'NrfBoardPins.h','NrfBoardController.h','Esp32NrfBoard.h'}
origins={}
for folder in ['RehberV11Read','RehberV11Navigation','RehberV11Assistive','RehberV11Cellular','RehberV11Idle','RehberV11']:
    for f in (R/'firmware'/folder).glob('*.h'):origins[f.name]=f
assert set(f.name for f in F.glob('*.h'))==set(origins)
for name,f in origins.items():
    if name not in changed:
        original_guard=next(x['guard'] for x in read(O/'source-origins.json')['files'] if Path(x['variant']).name==name)
        text=(F/name).read_text().replace('#ifndef '+original_guard+'\n#define '+original_guard,'#pragma once',1)
        assert text.endswith('\n#endif // '+original_guard+'\n')
        text=text[:-len('\n#endif // '+original_guard+'\n')]
        assert text==f.read_text(),name
for name in ['CameraSccb.cpp','partitions.csv']:
    assert (F/name).read_bytes()==(R/'firmware/esp32/RehberV11Idle'/name).read_bytes(),name
assert 'ADDRESS = 0x20;' in (F/'NrfBoardPins.h').read_text()
assert all('0x74' not in (F/n).read_text() for n in changed)
mapping=read(R/'hardware/v10/research/nrf9151-compact-io/review.json')['pin_map']
assert next(p for p in mapping if p['signal']=='ADDR')['net']=='GND'

common=['-Wall','-Wextra','-Werror','-Wno-misleading-indentation','-g','-O1',
        '-fsanitize=address,undefined','-fno-omit-frame-pointer']
cpp=['c++','-std=c++17']+common
for folder in ['tests/stubs/compact_io_stubs','tests/stubs/idle_sketch_stubs','tests/stubs/read_sketch_stubs',
               'tests/stubs/assistive_sketch_stubs','tests/stubs/peripheral_stubs','tests/stubs/nrf_esp32_stubs',
               'tests/stubs/esp32_stubs','firmware/esp32/RehberV11CompactTarget','firmware/esp32/RehberV10','firmware/protocol']:
    cpp+=['-I',str(R/folder)]
cpp+=['-DREHBER_CAMERA_MODEL=3660','-DREHBER_CAMERA_CORE_MV=1500','-DREHBER_AUDIO_GAIN_DB=6']
c=['cc','-std=c11']+common+['-Wno-unused-function','-DCELL_BACKEND_LIBRARY',
    '-I',str(R/'tests/stubs/cell_stubs'),'-I',str(S/'nrfxlib/nrf_modem/include'),
    '-I',str(S/'nrf/include'),'-I',str(R/'firmware/protocol')]
env=os.environ|{'ASAN_OPTIONS':'detect_leaks=0'};tests=[]
def run(name,cmd):
    p=subprocess.run(cmd,capture_output=True,text=True,env=env)
    (P/(name+'.log')).write_text(p.stdout+p.stderr)
    assert p.returncode==0,(name,p.stdout,p.stderr)
    tests.append(dict(name=name,output=p.stdout.strip(),physical=False))
    print(p.stdout.strip(),flush=True)
modes=[['happy'],['no_utc'],['corrupt_gps'],['bad_id'],['bad_http'],['close_fail'],
       ['tls_fail'],['late_poll'],['aim_timeout'],['camera_bus_fault'],['audio_bus_fault'],
       ['camera_agile_fault'],['audio_agile_fault'],['input_fault'],['startup_fault'],['upload_busy']]
modes += [['stop',s] for s in ['clock','prompt','aim','capture','modem','probe','open','image','receive','close','speech']]
modes += [[m] for m in ['idle_usb_guard','idle_slow_fail','idle_readback_fail','idle_read','idle_stop',
                      'idle_usb','idle_input','idle_iox','idle_restore','idle_flow','idle_nav']]
modes += [["idle_agile",format(r,"02x")] for r in list(range(0x40,0x4c))+[0x4f]]
with tempfile.TemporaryDirectory(prefix='rehber-compact-') as tmp:
    T=Path(tmp);backend=T/'backend.o'
    subprocess.run(c+['-c',str(R/'tests/nrf/nrf_cell_backend_test.c'),'-o',str(backend)],check=True)
    for name in ['nrf_compact_target_controller_test','nrf_idle_policy_test','nrf_compact_target_sketch_test']:
        extra=[str(F/'CameraSccb.cpp'),str(backend)] if name=='nrf_compact_target_sketch_test' else []
        subprocess.run(cpp+[str(R/'tests/nrf'/(name+'.cpp'))]+extra+['-o',str(T/name)],check=True)
    subprocess.run(['c++','-std=c++17']+common+['-I',str(R/'tests/stubs/nrf_esp32_stubs'),
        str(R/'tests/esp32/esp32_compact_target_test.cpp'),'-o',str(T/'hal')],check=True)
    for name in ['nrf_compact_target_controller_test','nrf_idle_policy_test']:run(name,[str(T/name)])
    run('esp32_compact_target_test',[str(T/'hal')])
    for mode in modes:run('compact_sketch_'+'_'.join(mode),[str(T/'nrf_compact_target_sketch_test')]+mode)
android=(R/'apps/android/app/src/main/java/org/rehber/bileklik/UsbRouteTransfer.java').read_text()
for marker in ['REHBER-V10-ROUTE/1','READY-V10-FLASH1','OK-V10-FLASH1',
               'REHBER-V10-CONFIG/1 MAX=4366','READY-V10-CONFIG1','OK-V10-CONFIG1']:
    assert marker in android and marker in app,marker
apk=sha(R/'release/rehber-debug.apk')
assert apk==read(R/'hardware/v10/research/android-cellular-settings/reports/validation.json')['public_APK_sha256']
for f,h in prior.items():assert sha(R/f)==h,f
result=dict(status='DESKTOP_PASS',expander='PCAL6416AEX1Z',address_7bit=32,
    board_ADDR_grounded=True,static_Agile_registers_audited=13,tests=tests,application_scenarios=len(modes),
    shared_logic_unchanged=True,actual_Nordic_backend_linked=True,GPIO_GNSS_network_decoder_mocked=True,
    sanitizers='ASan+UBSan; LeakSanitizer disabled in sandbox',
    previous_unique_hashes_preserved=len(prior),Android_APK_sha256=apk,Android_protocol_unchanged=True,
    native_ESP32_build=read(P/'target-build.json')['status'],physical_test=False,live_TLS_OCR_test=False,
    light_sleep=False,measured_mass=None,measured_runtime=None,complete_firmware=False)
(P/'check.json').write_text(json.dumps(result,indent=2)+'\n')
print('DESKTOP PASS:',len(modes),'application scenarios;',len(prior),'prior hashes preserved; no hardware or target build claim.')
