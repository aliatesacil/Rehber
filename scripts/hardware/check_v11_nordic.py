#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Verify compiled board pins against native KiCad pins, and run actual C tests."""
from pathlib import Path
import hashlib,json,os,pickle,re,subprocess,sys
from kicad_sexpr import parse,children,child
R=Path(__file__).resolve().parents[2];S=Path(os.environ.get('REHBER_NCS_SDK','/tmp/rehber-ncs-sdk'))
O=R/'hardware/v10/research/nrf9151-application';P=O/'reports';B=R/'.tools/build-nrf9151-sysbuild/RehberNrf91'
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();read=lambda f:json.loads(f.read_text())
prior={}
for name in ['resistor-array-candidate','nrf9151-core','nrf9151-sequenced','nrf9151-radio','nrf9151-mainboard','nrf9151-placement','nrf9151-placement-refinement','molex-camera-candidate','nrf9151-host-firmware']:
    manifest=R/'hardware/v10/research'/name/'validation.json'
    for f,h in read(manifest)['source_sha256'].items():assert sha(R/f)==h,f;prior[f]=h
build=read(P/'target-build.json')
for f,h in build['source_sha256'].items():assert sha(R/f)==h,f
sys.path.insert(0,str(S/'zephyr/scripts/dts/python-devicetree/src'))
edt=pickle.load((B/'zephyr/edt.pickle').open('rb'))
u=edt.label2node['uart0'];g=edt.label2node['rehber_uart0'].children['group1']
assert u.status=='okay' and u.props['current-speed'].val==115200 and u.props['hw-flow-control'].val
assert g.props['psels'].val==[0,0x1000001,0x2000002,0x3000003]
assert g.props['bias-disable'].val and not g.props['bias-pull-up'].val and not g.props['bias-pull-down'].val
assert edt.label2node['uart1'].status=='disabled'
# Native schematic symbol pin names plus the full candidate's actual net assignments.
C=R/'hardware/v10/research/molex-camera-candidate';design={d['ref']:d for d in read(C/'design.json')}
core=next(f for f in C.glob('*.kicad_sch') if design['U901']['lib'] in f.read_text() and '(lib_symbols' in f.read_text())
tree=parse(core.read_text());symbol=next(s for ls in children(tree,'lib_symbols') for s in children(ls,'symbol') if s[1]==design['U901']['lib'])
pins={child(p,'number')[1]:child(p,'name')[1] for unit in children(symbol,'symbol') for p in children(unit,'pin')}
bindings=[]
for pad,name,net,encoded in [('56','P0.00','NRF_TX_TO_HOST',0),('57','P0.01','NRF_RX_FROM_HOST',0x1000001),
 ('58','P0.02','NRF_RTS_TO_HOST_CTS',0x2000002),('59','P0.03','NRF_CTS_FROM_HOST_RTS',0x3000003)]:
    assert pins[pad]==name and design['U901']['pins'][pad]==net and encoded in g.props['psels'].val
    bindings.append(dict(SiP_pin=pad,GPIO=name,net=net,compiled_PSEL=encoded))
assert pins['52']=='COEX0' and design['U901']['pins']['52']=='GNSS_LNA_EN'
config=(P/'application.config').read_text()
for key in ['CONFIG_BUILD_WITH_TFM=y','CONFIG_UART_ASYNC_API=y','CONFIG_UART_0_ASYNC=y','CONFIG_CLOCK_CONTROL_NRF_K32SRC_RC=y',
 '# CONFIG_CONSOLE is not set','# CONFIG_TFM_SECURE_UART is not set','CONFIG_TFM_LOG_LEVEL_SILENCE=y',
 'CONFIG_NRF_MODEM_LIB_ON_FAULT_APPLICATION_SPECIFIC=y','# CONFIG_NETWORKING is not set']:
    assert key in config,key
assert not re.search(r'^CONFIG_UART_CONSOLE=y$',config,re.M)
assert 'PLATFORM_DEFAULT_UART_STDOUT:BOOL=OFF' in (P/'tfm-cache.txt').read_text()
tests=[]
for name,extra in [('nrf91_protocol_test',[]),('nrf91_application_test',['-I',str(R/'tests/stubs/nrf91_stubs')])]:
    out=Path('/tmp')/('rehber-'+name)
    command=['cc','-std=c11','-Wall','-Wextra','-Werror','-g','-O1','-fsanitize=address,undefined','-fno-omit-frame-pointer',
      '-I',str(R/'firmware/nrf91/RehberNrf91/src'),*extra,str(R/'tests/nrf'/(name+'.c')),
      str(R/'firmware/nrf91/RehberNrf91/src/protocol.c'),'-lm','-o',str(out)]
    subprocess.run(command,check=True)
    result=subprocess.run([str(out)],env=os.environ|{'ASAN_OPTIONS':'detect_leaks=0'},text=True,capture_output=True)
    (P/(name+'.log')).write_text(result.stdout+result.stderr);assert result.returncode==0,result.stderr
    tests.append(dict(name=name,output=result.stdout.strip(),sanitizers='ASan/UBSan; LeakSanitizer disabled in sandbox',physical=False))
report=dict(status='PASS',UART_native_KiCad_bindings=bindings,COEX0_pin52_checked=True,compiled_internal_pulls_disabled=True,
 UART1_disabled=True,no_external_LF_crystal_required=True,secure_UART_disabled=True,tests=tests,
 prior_unique_hashed_files_preserved=len(prior),prior_sha256=prior,physical_test=False,complete_firmware=False)
(P/'check.json').write_text(json.dumps(report,indent=2)+'\n')
print('PASS: native UART/COEX bindings, compiled board/config, C test suites;',len(prior),'prior hashed files preserved.')
