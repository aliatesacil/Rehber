#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Pin/net binding + sanitizers on actual host controller and IDF adapter."""
from pathlib import Path
import hashlib,json,re,subprocess,os
from kicad_sexpr import parse,children,child
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/nrf9151-host-firmware';P=O/'reports'
BASE=R/'hardware/v10/research/molex-camera-candidate'
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
v=read(BASE/'validation.json')
for rel,h in v['source_sha256'].items():assert sha(R/rel)==h,rel
design={q['ref']:q for q in read(BASE/'design.json')}
tree=parse((BASE/'mcu_core.kicad_sch').read_text())
s=next(s for ls in children(tree,'lib_symbols') for s in children(ls,'symbol') if s[1]==design['U201']['lib'])
gpio={child(pin,'number')[1]:int(re.search(r'(?:GPIO|IO)(\d+)',child(pin,'name')[1])[1])
      for u in children(s,'symbol') for pin in children(u,'pin') if re.search(r'(?:GPIO|IO)(\d+)',child(pin,'name')[1])}
header=(R/'firmware/esp32/RehberV11/NrfBoardPins.h').read_text()
decls={a:int(b) for a,b in re.findall(r'constexpr uint8_t (\w+) = (\d+);',header)}
bindings={'NRF_UART_TX':('HOST_TX',43),'NRF_UART_RX':('HOST_RX',44),'NRF_UART_RTS':('HOST_RTS',37),'NRF_UART_CTS':('HOST_CTS',36),
          'NRF_BUCK_EN':('BB_EN',41),'NRF_MAIN_REQ':('NRF_MAIN_REQ',42),'NRF_MAIN_PG':('NRF_MAIN_PG',47),'ADC_NRF_VDD':('ADC_NRF_VDD',2),
          'IOX_RESET_N':('IOX_RESET_N',48),'PWR_SDA':('PWR_SDA',5),'PWR_SCL':('PWR_SCL',6)}
records=[]
for name,(net,number) in bindings.items():
    pin=next(pin for pin,n in design['U201']['pins'].items() if n==net)
    assert gpio[pin]==decls[name]==number
    records.append(dict(name=name,net=net,GPIO=number,package_pin=pin))
for net,g in [('ADC_SYS',4),('ADC_PRE',1),('BUTTON_STOP',10)]:
    pins=[pin for pin,n in design['U201']['pins'].items() if n==net]
    assert len(pins)==1 and gpio[pins[0]]==g,(net,pins)
for pin in ['10','12','16']:assert design['U101']['pins'][pin] is None
iox={5:('6','NRF_GPIO_REQ'),7:('8','NRF_UART_OE'),9:('11','NRF_RESET_CMD'),11:('13','NRF_FLOW_OE'),15:('17','NRF_GPIO_PG')}
for bit,(pin,net) in iox.items():assert design['U101']['pins'][pin]==net
assert design['R19']['pins']=={'1':'NRF_VDD','2':'ADC_NRF_VDD'}
assert design['R20']['pins']=={'1':'ADC_NRF_VDD','2':'GND'}
assert '47k' in design['R19']['value'] and '47k' in design['R20']['value']
tests=[]
for name,includes in [('nrf_board_controller_test',[]),('esp32_nrf_board_test',['-I',str(R/'tests/stubs/nrf_esp32_stubs')]),('nrf_sample_clock_regression',[])]:
    exe=Path('/tmp')/('rehber-'+name)
    subprocess.run(['c++','-std=c++17','-g','-O1','-fsanitize=address,undefined','-fno-omit-frame-pointer',*includes,str(R/('tests/esp32' if name=='esp32_nrf_board_test' else 'tests/nrf')/(name+'.cpp')),'-o',str(exe)],check=True)
    env=dict(os.environ,ASAN_OPTIONS='detect_leaks=0')
    run=subprocess.run([str(exe)],capture_output=True,text=True,env=env)
    (P/(name+'.log')).write_text(run.stdout+run.stderr);assert run.returncode==0,(name,run.stdout,run.stderr)
    tests.append(dict(name=name,output=run.stdout.strip(),sanitizers='ASan/UBSan; LeakSanitizer disabled under sandbox'))
build=read(P/'target-build.json')
for rel,h in build['source_sha256'].items():assert sha(R/rel)==h,rel
for rel,h in build['old_firmware_files_preserved'].items():assert sha(R/rel)==h,rel
result=dict(status='PASS',GPIO_native_symbol_net_checks=records,extra_GPIO_net_checks=3,IOX_bit_checks=5,
    unused_IOX_output_low_bits=[8,10,14],ADC_post_ferrite_divider_checked=True,tests=tests,
    build_report='reports/target-build.json',physical_test=False,complete_firmware=False,Nordic_application_built=False,
    source_sha256={str(f.relative_to(R)):sha(f) for f in [BASE/'design.json',BASE/'mcu_core.kicad_sch',BASE/'validation.json',R/'firmware/esp32/RehberV11/NrfBoardPins.h',Path(__file__)]})
(P/'check.json').write_text(json.dumps(result,indent=2)+'\n')
print('PASS:11nativeGPIO bindings,3extra pins,5IOX roles,ADC divider; controller/HAL/probe/regression suites; native target build. No physical or full application claim.')
