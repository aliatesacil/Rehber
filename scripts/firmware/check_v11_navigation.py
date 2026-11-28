#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Validate native paired images, CAD GPIO mappings and actual new application tests."""
from pathlib import Path
import hashlib,json,os,pickle,re,subprocess,sys
from kicad_sexpr import parse,children,child
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/nrf9151-navigation';P=O/'reports';S=Path('/tmp/rehber-ncs-sdk')
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
prior={}
names=['resistor-array-candidate','nrf9151-core','nrf9151-sequenced','nrf9151-radio','nrf9151-mainboard','nrf9151-placement','nrf9151-placement-refinement','molex-camera-candidate','nrf9151-host-firmware','nrf9151-application']
for name in names:
 for f,h in read(R/'hardware/v10/research'/name/'validation.json')['source_sha256'].items():assert sha(R/f)==h,f;prior[f]=h
for report in [P/'target-build.json',P/'esp32/target-build.json']:
 for f,h in read(report)['source_sha256'].items():assert sha(R/f)==h,f
sys.path.insert(0,str(S/'zephyr/scripts/dts/python-devicetree/src'))
e=pickle.load((R/'.tools/build-nrf9151-navigation/RehberNrf91Nav/zephyr/edt.pickle').open('rb'))
g=e.label2node['rehber_uart0'].children['group1'];assert g.props['psels'].val==[0,0x1000001,0x2000002,0x3000003]
assert g.props['bias-disable'].val and not g.props['bias-pull-up'].val and not g.props['bias-pull-down'].val
assert e.label2node['uart0'].props['hw-flow-control'].val and e.label2node['uart0'].props['current-speed'].val==115200 and e.label2node['uart1'].status=='disabled'
C=R/'hardware/v10/research/molex-camera-candidate';d={q['ref']:q for q in read(C/'design.json')}
t=parse((C/'mcu_core.kicad_sch').read_text());s=next(s for ls in children(t,'lib_symbols') for s in children(ls,'symbol') if s[1]==d['U201']['lib'])
gpio={child(p,'number')[1]:int(re.search(r'(?:GPIO|IO)(\d+)',child(p,'name')[1])[1]) for unit in children(s,'symbol') for p in children(unit,'pin') if re.search(r'(?:GPIO|IO)(\d+)',child(p,'name')[1])}
bindings=[]
for net,number in [('MOTOR_L_PWM',7),('MOTOR_R_PWM',8),('BUTTON_READ',9),('BUTTON_STOP',10),('HOST_TX',43),('HOST_RX',44),('HOST_RTS',37),('HOST_CTS',36)]:
 pin=next(p for p,n in d['U201']['pins'].items() if n==net);assert gpio[pin]==number;bindings.append(dict(net=net,GPIO=number,SiP_pin=pin))
assert d['R501']['pins']=={'1':'MOTOR_L_PWM','2':'MOTOR_L_GATE'} and d['Q501']['pins']['1']=='MOTOR_L_GATE'
assert d['R503']['pins']=={'1':'MOTOR_R_PWM','2':'MOTOR_R_GATE'} and d['Q502']['pins']['1']=='MOTOR_R_GATE'
assert d['U901']['pins']['52']=='GNSS_LNA_EN'
# Native application header asserts compile against the real SDK in the ARM build.
tests=[]
commands=[
 ('nrf_position_client_test','c++','c++17',['firmware/esp32/RehberV11Navigation','firmware/esp32/RehberV11','firmware/esp32/RehberV10','firmware/protocol'],['tests/nrf/nrf_position_client_test.cpp']),
 ('nrf91_nav_application_test','cc','c11',['tests/stubs/nrf91_nav_stubs','tests/stubs/nrf91_stubs','firmware/nrf91/RehberNrf91/src','firmware/protocol'],['tests/nrf/nrf91_nav_application_test.c','firmware/nrf91/RehberNrf91/src/protocol.c']),
 ('nrf_navigation_sketch_test','c++','c++17',['tests/stubs/navigation_sketch_stubs','tests/stubs/nrf_esp32_stubs','tests/stubs/esp32_stubs','firmware/esp32/RehberV11','firmware/esp32/RehberV10','firmware/protocol'],['tests/nrf/nrf_navigation_sketch_test.cpp'])]
for name,compiler,std,includes,sources in commands:
 out=Path('/tmp')/('rehber-'+name)
 cmd=[compiler,'-std='+std,'-Wall','-Wextra','-Werror','-g','-O1','-fsanitize=address,undefined','-fno-omit-frame-pointer']
 for inc in includes:cmd+=['-I',str(R/inc)]
 cmd+=[str(R/f) for f in sources]+['-lm','-o',str(out)];subprocess.run(cmd,check=True)
 run=subprocess.run([str(out)],capture_output=True,text=True,env=os.environ|{'ASAN_OPTIONS':'detect_leaks=0'})
 (P/(name+'.log')).write_text(run.stdout+run.stderr);assert run.returncode==0,run.stderr
 tests.append(dict(name=name,output=run.stdout.strip(),sanitizers='ASan+UBSan; LeakSanitizer disabled in sandbox'))
# Route upload markers must remain identical to the existing Android implementation.
java=next((R/'apps/android').rglob('UsbRouteTransfer.java'));android=java.read_text()
for marker in ['REHBER-V10-ROUTE/1','READY-V10-FLASH1','OK-V10-FLASH1']:
 assert marker in android and marker in (R/'firmware/esp32/RehberV11Navigation/RehberV11Navigation.ino').read_text()
result=dict(status='PASS',paired_native_targets_built=True,shared_C_Cpp_wire='RPOS2 + correlated request id + CRC32/ISO-HDLC',
 native_GPIO_net_bindings=bindings,compiled_Nordic_pins_checked=True,COEX0_net_checked=True,tests=tests,
 prior_unique_hashed_files_preserved=len(prior),prior_sha256=prior,Android_markers_match=True,
 physical_test=False,physical_USB_Android_test=False,full_fit_proven=False,complete_firmware=False)
(P/'check.json').write_text(json.dumps(result,indent=2)+'\n')
print('PASS: paired native targets, pin/net checks, new client/Nordic/sketch tests;',len(prior),'prior hashed files preserved.')
