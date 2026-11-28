#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Logical interlock model derived from exported schematic nets, NOT a silicon simulation."""
from pathlib import Path
import hashlib,itertools,json,math,re,subprocess,xml.etree.ElementTree as E
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/servo-camera-circuit';F=O/'full-candidate';spec=json.loads((O/'circuit-spec.json').read_text());root=E.parse(F/'netlist.xml').getroot();nets={}
for n in root.findall('./nets/net'):
 for q in n.findall('node'):nets[q.get('ref'),q.get('pin')]=n.get('name')
def n(ref,pin):return nets[ref,str(pin)]
checks=0;cases=0
def check(value):
 global checks;checks+=1;assert value
for k,expected in {'1':'LID_RUN_REQ','3':'LID_EDGE_OK','6':'BUTTON_STOP','4':'LID_COMMAND_OK'}.items():check(n('U1404',k)==expected)
for k,expected in {'1':'LID_COMMAND_OK','2':'LID_HEALTH_N','4':'LID_CLEAR_N'}.items():check(n('U1405',k)==expected)
check(n('U1406',6)==n('U1405',4));check(n('U1406',1)=='LID_ARM_CLK');check(n('U1406',2)==n('U1406',7)=='MCU_3V3')
check(n('U1406',5)==n('U1402',3)=='LID_LATCH_Q');check(n('U1406',3)==n('U1407',1)=='LID_LATCH_N')
check(n('U1401',5)==n('U1403',7)==n('U1403',8)==n('U1408',6)=='LID_HEALTH_N')
check(n('U1403',3)=='LID_RUN_REQ' and n('U1403',6)=='LID_WDI')
check(n('J1402',1)=='MCU_3V3' and n('J1402',2)=='LID_EDGE_OK')
# Evaluate two real gate pin sets from the netlist, then async clear and positive-edge DFF.
def tick(env,q,previous_clock):
 env=env.copy()
 for ref,pins,out in [('U1404',[1,3,6],4),('U1405',[1,2],4)]:env[n(ref,out)]=all(env[n(ref,p)] for p in pins)
 clock=env[n('U1406',1)]
 if not env[n('U1406',6)]:q=False
 elif clock and not previous_clock:q=env[n('U1406',2)]
 return q,clock,env[n('U1406',6)]
base={'MCU_3V3':True,'LID_RUN_REQ':True,'LID_EDGE_OK':True,'BUTTON_STOP':True,'LID_HEALTH_N':True,'LID_ARM_CLK':False}
for values in itertools.product([False,True],repeat=5):
 cases+=1;env=base.copy()
 for key,val in zip(['LID_RUN_REQ','LID_EDGE_OK','BUTTON_STOP','LID_HEALTH_N','LID_ARM_CLK'],values):env[key]=val
 for oldq,oldclock in itertools.product([False,True],repeat=2):
  q,_,clear=tick(env,oldq,oldclock)
  if not all(values[:4]):check(not q and not clear)
  elif values[4]and not oldclock:check(q)
  else:check(q==oldq)
# Each fault while energized cuts the latch; clearing fault without a new clock cannot restart it.
for fault in ['LID_RUN_REQ','LID_EDGE_OK','BUTTON_STOP','LID_HEALTH_N']:
 for clock_at_fault in [False,True]:
  cases+=1;e=base.copy();q,c,_=tick(e,False,False);check(not q)
  e['LID_ARM_CLK']=True;q,c,_=tick(e,q,c);check(q)
  e[fault]=False;e['LID_ARM_CLK']=clock_at_fault;q,c,_=tick(e,q,c);check(not q)
  e[fault]=True;q,c,_=tick(e,q,c);check(not q)
  e['LID_ARM_CLK']=False;q,c,_=tick(e,q,c);check(not q)
  e['LID_ARM_CLK']=True;q,c,_=tick(e,q,c);check(q)
# Watchdog ENOUT holds HEALTH low during enable delay; a clock edge during this delay does not arm.
for delay in [170,200,230]:
 cases+=1;e=base.copy();e['LID_HEALTH_N']=False;q=False;c=False
 for now in range(delay):
  e['LID_ARM_CLK']=bool((now//10)%2);q,c,_=tick(e,q,c);check(not q)
 e['LID_ARM_CLK']=False;q,c,_=tick(e,q,c);check(not q)
 e['LID_HEALTH_N']=True;q,c,_=tick(e,q,c);check(not q)
 e['LID_ARM_CLK']=False;q,c,_=tick(e,q,c);e['LID_ARM_CLK']=True;q,c,_=tick(e,q,c);check(q)
# Vendor timing model only: CPU stops producing WDI edges after an armed session.
# WDO assertion cuts Q, then WDO recovery cannot rearm without a fresh ARM edge.
for timeout in [57,63,math.ceil(spec['watchdog_max_ms_with_cap_5pct'])]:
 cases+=1;e=base.copy();e['LID_ARM_CLK']=True;q,c,_=tick(e,False,False);check(q)
 e['LID_ARM_CLK']=False
 for now in range(timeout+231):
  e['LID_HEALTH_N']=not(timeout<=now<timeout+230)
  q,c,_=tick(e,q,c);check(q if now<timeout else not q)
for pin,net in [(2,'LID_CURRENT_DIV'),(3,'ADC_LID_CURRENT'),(5,'LID_REG_DIV'),(6,'ADC_LID_REG'),(10,'LID_POST_DIV'),(9,'ADC_LID_POST')]:check(n('U1410',pin)==net)
check(n('U1410',16)=='MCU_3V3')
for pin in [1,4,11]:check(n('U1410',pin)=='LID_ADC_EN')
# Verify the source pin contract against all twelve exported U201 connections.
h=R/'firmware/mechanics/servo-circuit/LidPinContract.h';s=h.read_text();pins=re.findall(r'constexpr Pin \w+\{\'([A-Z])\',(\d+),"([A-Z]\d+)","([A-Z0-9_]+)"\}',s)
for port,bit,ball,net in pins:
 check(n('U201',ball)==net)
 if ball in spec['MCU_allocation']:check(spec['MCU_allocation'][ball]['GPIO']=='P'+port+bit)
check(len(pins)==15)
# Preserve source calculations, including the MCU-side 1M pull-down's divider loading.
check(abs(spec['regulator_output_nominal_V']-4.200274725274726)<1e-9)
check(abs(spec['provisional_current_trip_A']-.3992)<1e-9)
check(spec['watchdog_max_ms_with_cap_5pct']<70 and spec['watchdog_enable_ready_delay_ms']==[170,230])
obj=O/'lid-pin-contract-arm.o';subprocess.run(['/tmp/rehber-stm32-arm/bin/arm-none-eabi-g++','-std=c++17','-mcpu=cortex-m33','-mthumb','-mfpu=fpv5-sp-d16','-mfloat-abi=hard','-fno-exceptions','-fno-rtti','-Os','-c',str(R/'firmware/mechanics/servo-circuit/LidPinCompileCheck.cpp'),'-o',str(obj)],check=True)
sources=[Path(__file__),h,R/'firmware/mechanics/servo-circuit/LidPinCompileCheck.cpp',F/'netlist.xml',O/'circuit-spec.json']
d=dict(status='PASS',logical_guard_cases=cases,assertions=checks,actual_exported_netlist_used=True,chip_behavior_modeled=True,physical_behavior_measured=False,CPU_hardware_driver_integrated=False,ARM_pin_contract_object_compiled=True,source_sha256={str(f.relative_to(R)):hashlib.sha256(f.read_bytes()).hexdigest()for f in sources})
(O/'guard-test.json').write_text(json.dumps(d,indent=2)+'\n');print(json.dumps({k:v for k,v in d.items()if k!='source_sha256'}),flush=True)
