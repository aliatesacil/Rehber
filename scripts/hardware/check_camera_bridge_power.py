import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent terminal/pad topology audit; not an analog or physical isolation test."""
from pathlib import Path
import os,json,hashlib,xml.etree.ElementTree as E,collections,decimal
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
from kicad_sexpr import parse,child,children
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/camera-bridge-power'
assert not(O/'review-manifest.json').exists(),'Frozen stage'
x=E.parse(O/'netlist.xml').getroot();comps={c.get('ref'):c for c in x.findall('./components/comp')}
nodes={(n.get('ref'),n.get('pin')):(net.get('name'),n.get('pinfunction'),n.get('pintype'))for net in x.findall('./nets/net')for n in net.findall('node')}
expected={
'U1701':{'A1':('BRIDGE_3V3','VOUT'),'A2':('MCU_3V3','VIN'),'B1':('GND','GND'),'B2':('BRIDGE_POWER_EN','ON')},
'U1702':{'1':('BRIDGE_UART_TX','B2'),'2':('GND','GND'),'3':('MCU_3V3','VCCA'),'4':('UART_RX_RAW','A2Y'),'5':('HOST_UART_TX','A1'),'6':('BRIDGE_IO_EN','OE'),'7':('BRIDGE_3V3','VCCB'),'8':('UART_TX_RAW','B1Y')},
'R1701':{'1':('BRIDGE_POWER_EN','1'),'2':('GND','2')},'R1702':{'1':('BRIDGE_IO_EN','1'),'2':('GND','2')},
'R1703':{'1':('UART_TX_RAW','1'),'2':('BRIDGE_UART_RX','2')},'R1704':{'1':('UART_RX_RAW','1'),'2':('HOST_UART_RX','2')},
'R1705':{'1':('HOST_UART_RX','1'),'2':('MCU_3V3','2')},'R1706':{'1':('BRIDGE_UART_TX','1'),'2':('BRIDGE_3V3','2')},
'R1707':{'1':('BRIDGE_3V3','1'),'2':('GND','2')},'R1708':{'1':('BRIDGE_UART_RX','1'),'2':('BRIDGE_3V3','2')},
'C1701':{'1':('MCU_3V3','1'),'2':('GND','2')},'C1702':{'1':('BRIDGE_3V3','1'),'2':('GND','2')},
'C1703':{'1':('MCU_3V3','1'),'2':('GND','2')},'C1704':{'1':('BRIDGE_3V3','1'),'2':('GND','2')},
'J1701':{str(i):(net,func)for i,(net,func)in enumerate([('MCU_3V3','MCU_3V3'),('GND','GND'),('HOST_UART_TX','HOST_TX'),('HOST_UART_RX','HOST_RX'),('BRIDGE_POWER_EN','POWER_EN'),('BRIDGE_IO_EN','IO_EN')],1)},
'J1702':{str(i):(net,func)for i,(net,func)in enumerate([('BRIDGE_3V3','BRIDGE_3V3'),('GND','GND'),('BRIDGE_UART_RX','BRIDGE_RX'),('BRIDGE_UART_TX','BRIDGE_TX')],1)}}
assert set(comps)==set(expected)and len(comps)==16
assert {k:v[:2]for k,v in nodes.items()}=={(ref,pin):v for ref,pins in expected.items()for pin,v in pins.items()}
assert comps['U1701'].findtext('value')=='TPS22916CYFPR' and comps['U1702'].findtext('value')=='TXU0202DTTR'
assert all(comps['R'+str(i)].findtext('value')=='100k'for i in [1701,1702,1705,1706,1707,1708])
assert comps['R1703'].findtext('value')==comps['R1704'].findtext('value')=='33R'
# Compare EVERY copper pad to native XML; no synthetic functional netlist.
board=parse((O/'rehber-camera-bridge-power.kicad_pcb').read_text());pads={};areas={};D=decimal.Decimal
for f in children(board,'footprint'):
 ref=next(v[2]for v in children(f,'property')if v[1]=='Reference');assert ref in comps
 for pad in children(f,'pad'):
  if not pad[1]:continue
  pads[ref,pad[1]]=child(pad,'net')[2]
  assert child(pad,'pinfunction')[1]==nodes[ref,pad[1]][1]
 if ref=='U1701':
  coords={v[1]:(list(map(float,child(v,'at')[1:3])),list(map(float,child(v,'size')[1:3])))for v in children(f,'pad')if v[1]}
  assert coords=={'A1':([-.2,-.2],[.23,.23]),'A2':([.2,-.2],[.23,.23]),'B1':([-.2,.2],[.23,.23]),'B2':([.2,.2],[.23,.23])}
 if ref=='U1702':
  coords={v[1]:list(map(float,child(v,'at')[1:3]))for v in children(f,'pad')if v[1]}
  assert coords=={'1':[-.275,-.75],'2':[-.3,-.25],'3':[-.3,.25],'4':[-.3,.75],'5':[.3,.75],'6':[.3,.25],'7':[.3,-.25],'8':[.3,-.75]}
 rects=[v for v in children(f,'fp_rect')if child(v,'layer')[1]=='F.CrtYd'];assert len(rects)==1
 a,z=child(rects[0],'start'),child(rects[0],'end');areas[ref]=abs((D(z[1])-D(a[1]))*(D(z[2])-D(a[2])))
assert pads=={k:v[0]for k,v in nodes.items()};assert len(children(board,'segment'))==0 and len(children(board,'via'))==0
geo=sum(v for k,v in areas.items()if not k.startswith('J'));contacts=sum(v for k,v in areas.items()if k.startswith('J'));assert geo==D('22.6276')and contacts==32
# No waiver of the35unrouteditems; geometry/parity checks have a narrower scope.
e=json.loads((O/'erc.json').read_text());d=json.loads((O/'drc.json').read_text());erc=[v for s in e['sheets']for v in s['violations']]
assert not erc and not d['violations'] and not d['schematic_parity'] and len(d['unconnected_items'])==35
pro=json.loads((O/'rehber-camera-bridge-power.kicad_pro').read_text());assert not pro['board']['design_settings'].get('drc_exclusions',[])and pro['net_settings']['classes'][0]['clearance']==.2
b=json.loads((O/'build-check.json').read_text())
for f,h in b['source_sha256'].items():assert hashlib.sha256((R/f).read_bytes()).hexdigest()==h,f
primary={'TXU0202':{'url':'https://www.ti.com/lit/ds/symlink/txu0202.pdf','document':'SCES942A RevA','pins':'Table6-1,p4','isolation':'9.3.3/9.3.4,pp21-22','footprint':'DTT0008A4226960/B08/2021,pp38-40','max_body_mm':[1.05,2,.5],'pin_map_text_reviewed':True,'new_local_PDF_visual_review':False},'TPS22916C':{'url':'https://www.ti.com/lit/ds/symlink/tps22916.pdf','document':'SLVSDO5F RevF','pins':'Table5-1,p3','mode':'Table8-1/8-2,p17','footprint':'YFP0004/4223507A01/2017,pp24-26','max_body_mm':[.81,.81,.5],'pin_map_text_reviewed':True,'new_local_PDF_visual_review':False}}
(O/'primary-source-review.json').write_text(json.dumps(primary,indent=2)+'\n')
report={'status':'PASS_NATIVE_TERMINALS_AND_STAGING_PARITY_ONLY_NOT_ROUTED_OR_QUALIFIED','refs':16,'electrical_copper_terminals':len(pads),'ERC_violations':0,'DRC_geometry_violations':0,'schematic_parity_violations':0,'unrouted_items':35,'tracks':0,'two_explicit_external_input_power_assumptions':True,'independent_IC_pin_map_matches_primary_text':True,'all_copper_pad_net_and_function_matches':True,'default_on_and_oe_pulldowns':True,'bridge_pulls_use_only_switched_supply':True,'local_host_RX_pullup_uses_only_host_supply':True,'default_netclass_clearance_mm':.2,'intra_U1701_only_conditional_clearance_mm':.15,'excluded_DRC_items':0,'source_reused_courtyard_area_mm2':{k:float(v)for k,v in areas.items()},'new14_fixed_parts_courtyard_sum_mm2':float(geo),'project_contact_reservations_area_mm2':float(contacts),'old_optimistic_camera_upper_counterfactual_margin_mm2':35.09372,'illustrative_margin_after14_new_parts_only_mm2':float(D('35.09372')-geo),'bridge_SiP_moving_board_interfaces_routing_costs_still_omitted':True,'not_main_board_area_or_full_fit_proof':True,'power_current_limit_present':False,'upstream_capacity_transients_ADC_or_PG_monitor_qualified':False,'off_backfeed_discharge_sequence_or_2Mbaud_measured':False,'footprint_local_PDF_visual_review_not_achieved':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest()for p in [Path(__file__),O/'netlist.xml',O/'rehber-camera-bridge-power.kicad_pcb',O/'rehber-camera-bridge-power.kicad_pro',O/'erc.json',O/'drc.json',O/'build-check.json']}}
(O/'native-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:report[k]for k in ['refs','electrical_copper_terminals','ERC_violations','DRC_geometry_violations','unrouted_items','new14_fixed_parts_courtyard_sum_mm2']}))
