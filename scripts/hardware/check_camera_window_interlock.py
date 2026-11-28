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
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/camera-window-interlock'
assert not(O/'review-manifest.json').exists(),'Frozen stage'
x=E.parse(O/'netlist.xml').getroot();comps={c.get('ref'):c for c in x.findall('./components/comp')}
nodes={(n.get('ref'),n.get('pin')):(net.get('name'),n.get('pinfunction'),n.get('pintype'))for net in x.findall('./nets/net')for n in net.findall('node')}
expected={
'U1701':{'A1':('BRIDGE_POWER_EN','ON'),'A2':('BRIDGE_FAULT_N','FLT_N'),'B1':('MCU_3V3','VIN'),'B2':('BRIDGE_3V3','VOUT'),'C1':('GND','GND'),'C2':('BRIDGE_ILIM','ILIM')},
'U1702':{'1':('BRIDGE_UART_TX','B2'),'2':('GND','GND'),'3':('MCU_3V3','VCCA'),'4':('UART_RX_RAW','A2Y'),'5':('HOST_UART_TX','A1'),'6':('BRIDGE_IO_READY','OE'),'7':('BRIDGE_3V3','VCCB'),'8':('UART_TX_RAW','B1Y')},
'R1701':{'1':('BRIDGE_POWER_EN','1'),'2':('GND','2')},
'R1703':{'1':('UART_TX_RAW','1'),'2':('BRIDGE_UART_RX','2')},'R1704':{'1':('UART_RX_RAW','1'),'2':('HOST_UART_RX','2')},
'R1705':{'1':('HOST_UART_RX','1'),'2':('MCU_3V3','2')},'R1706':{'1':('BRIDGE_UART_TX','1'),'2':('BRIDGE_3V3','2')},
'R1707':{'1':('BRIDGE_3V3','1'),'2':('GND','2')},'R1708':{'1':('BRIDGE_UART_RX','1'),'2':('BRIDGE_3V3','2')},
'R1709':{'1':('BRIDGE_ILIM','1'),'2':('GND','2')},'R1710':{'1':('BRIDGE_FAULT_N','1'),'2':('MCU_3V3','2')},
'U1703':{'1':('BRIDGE_3V3','SENSE'),'2':('MCU_3V3','VDD'),'3':('UNCONNECTED','CT'),'4':('BRIDGE_IO_READY','RESET_N'),'5':('GND','GND'),'6':('BRIDGE_IO_REQUEST','MR_N')},
'R1711':{'1':('BRIDGE_IO_READY','1'),'2':('MCU_3V3','2')},'R1712':{'1':('BRIDGE_IO_REQUEST','1'),'2':('GND','2')},
'C1705':{'1':('MCU_3V3','1'),'2':('GND','2')},
'C1701':{'1':('MCU_3V3','1'),'2':('GND','2')},'C1702':{'1':('BRIDGE_3V3','1'),'2':('GND','2')},
'C1703':{'1':('MCU_3V3','1'),'2':('GND','2')},'C1704':{'1':('BRIDGE_3V3','1'),'2':('GND','2')},
'J1701':{str(i):(net,func)for i,(net,func)in enumerate([('MCU_3V3','MCU_3V3'),('GND','GND'),('HOST_UART_TX','HOST_TX'),('HOST_UART_RX','HOST_RX'),('BRIDGE_POWER_EN','POWER_EN'),('BRIDGE_IO_REQUEST','IO_REQ'),('BRIDGE_FAULT_N','FAULT_N'),('BRIDGE_IO_READY','IO_READY')],1)},
'J1702':{str(i):(net,func)for i,(net,func)in enumerate([('BRIDGE_3V3','BRIDGE_3V3'),('GND','GND'),('BRIDGE_UART_RX','BRIDGE_RX'),('BRIDGE_UART_TX','BRIDGE_TX')],1)}}
assert set(comps)==set(expected)and len(comps)==21
assert nodes['U1703','3'][0].startswith('unconnected-')
expected['U1703']['3']=(nodes['U1703','3'][0],'CT')
assert {k:v[:2]for k,v in nodes.items()}=={(ref,pin):v for ref,pins in expected.items()for pin,v in pins.items()}
assert comps['U1701'].findtext('value')=='TPS22950YBHR' and comps['U1702'].findtext('value')=='TXU0202DTTR'
assert all(comps['R'+str(i)].findtext('value')=='100k'for i in [1701,1705,1706,1707,1708])
assert comps['R1703'].findtext('value')==comps['R1704'].findtext('value')=='33R'
assert comps['R1709'].findtext('value')=='2.21k 1% / provisional ILIM'
assert comps['R1710'].findtext('value')=='100k / fault pullup'
assert comps['R1711'].findtext('value')=='100k / READY pullup'and comps['R1712'].findtext('value')=='1k / provisional MR pulldown'
# Compare EVERY copper pad to native XML; no synthetic functional netlist.
board=parse((O/'rehber-camera-window-interlock.kicad_pcb').read_text());pads={};areas={};D=decimal.Decimal
for f in children(board,'footprint'):
 ref=next(v[2]for v in children(f,'property')if v[1]=='Reference');assert ref in comps
 for pad in children(f,'pad'):
  if not pad[1]:continue
  pads[ref,pad[1]]=child(pad,'net')[2]
  assert child(pad,'pinfunction')[1]==nodes[ref,pad[1]][1]
 if ref=='U1701':
  coords={v[1]:(list(map(float,child(v,'at')[1:3])),list(map(float,child(v,'size')[1:3])))for v in children(f,'pad')if v[1]}
  assert coords=={r+c:([x,y],[.2,.2])for r,y in zip('ABC',[-.4,0,.4])for c,x in [('1',-.2),('2',.2)]}
 if ref=='U1702':
  coords={v[1]:list(map(float,child(v,'at')[1:3]))for v in children(f,'pad')if v[1]}
  assert coords=={'1':[-.275,-.75],'2':[-.3,-.25],'3':[-.3,.25],'4':[-.3,.75],'5':[.3,.75],'6':[.3,.25],'7':[.3,-.25],'8':[.3,-.75]}
 rects=[v for v in children(f,'fp_rect')if child(v,'layer')[1]=='F.CrtYd'];assert len(rects)==1
 a,z=child(rects[0],'start'),child(rects[0],'end');areas[ref]=abs((D(z[1])-D(a[1]))*(D(z[2])-D(a[2])))
assert pads=={k:v[0]for k,v in nodes.items()};assert len(children(board,'segment'))==0 and len(children(board,'via'))==0
geo=sum(v for k,v in areas.items()if not k.startswith('J'));contacts=sum(v for k,v in areas.items()if k.startswith('J'));assert geo==D('32.6217')and contacts==38
# No waiver of the49unrouteditems; geometry/parity checks have a narrower scope.
e=json.loads((O/'erc.json').read_text());d=json.loads((O/'drc.json').read_text());erc=[v for s in e['sheets']for v in s['violations']]
assert not erc and not d['violations'] and not d['schematic_parity'] and len(d['unconnected_items'])==49
pro=json.loads((O/'rehber-camera-window-interlock.kicad_pro').read_text());assert not pro['board']['design_settings'].get('drc_exclusions',[])and pro['net_settings']['classes'][0]['clearance']==.2
assert comps['U1703'].findtext('value')=='TPS3703A5330DSER'
assert {pin for(ref,pin)in pads if ref=='U1703'}==set('123456') # no exposed-pad terminal
assert {ref for(ref,pin),v in nodes.items()if v[0]=='BRIDGE_IO_READY'}=={'U1702','U1703','R1711','J1701'}
assert 'R1702'not in comps and 'U1704'not in comps and 'C1706'not in comps
assert nodes['U1703','6'][0]==nodes['J1701','6'][0]=='BRIDGE_IO_REQUEST'
assert '(rule' not in (O/'rehber-camera-window-interlock.kicad_dru').read_text()
monitor=next(f for f in children(board,'footprint')if any(v[:3]==['property','Reference','U1703']for v in children(f,'property')))
for pad in children(monitor,'pad'):
 n=pad[1];assert n in '123456'and len(n)==1
 assert list(map(float,child(pad,'at')[1:3]))=={'1':[-.55,-.5],'2':[-.6,0],'3':[-.6,.5],'4':[.6,.5],'5':[.6,0],'6':[.6,-.5]}[n]
 assert list(map(float,child(pad,'size')[1:3]))==([.8,.25]if n=='1'else[.7,.25])
 assert float(child(pad,'solder_mask_margin')[1])==(-.025 if n in '123'else.025)
b=json.loads((O/'build-check.json').read_text())
for f,h in b['source_sha256'].items():
 if f.endswith('.pdf'):continue # external manufacturer PDFs: packaging host verifies; not needed by native terminal audit
 assert hashlib.sha256((R/f).read_bytes()).hexdigest()==h,f
primary={'TPS22950':{'url':'https://www.ti.com/lit/ds/symlink/tps22950.pdf','document':'SLVSFJ2B RevB','visually_reviewed_printed_pages':[4,21,22,23],'max_body_mm':[.726,1.126,.4],'drawing':'YBH0006-C02/4226594A03/2021','Cu_diameter_mm':.2,'pitch_mm':.4,'paste_roundsquare_mm':.21,'paste_corner_radius_mm':.05,'mask_radial_expansion_mm_project_choice':.025,'current_limit_row_test_R_kohm':2.21,'current_limit_row_min_typ_max_mA':[380,500,620],'current_limit_row_condition':'VIN-VOUT=0.5V,-40..125C; resistor tolerance not separately characterized','auto_retry_not_latch_off':True,'FLT_is_not_PG_or_direct_current_limit_alarm':True,'physical_test':False}}
primary['TPS3703A5330']={'url':'https://www.ti.com/lit/ds/symlink/tps3703.pdf','document':'SBVS249B/November2020','local_pdf_pages_visually_reviewed':[37,38,39],'pin_and_threshold_timing_MR_tables_text_reviewed_pages':[4,6,7,16,28,29],'six_pin_DSE_not_DRV_no_center_EP':True,'pins':{'1':'SENSE','2':'VDD','3':'CT','4':'RESET_N','5':'GND','6':'MR_N'},'max_body_mm':[1.55,1.55,.8],'drawing':'DSE0006A4200552B01_2024','land1_mm':[.8,.25],'other5lands_mm':[.7,.25],'row_span_mm':1.2,'pitch_mm':.5,'left_SMD_mask_shrink_project_mm':.025,'right_NSMD_mask_expansion_project_mm':.025,'CT_open_delay_ms_min_typ_max':[7,10,13],'tPD_detect_max_us_conditioned':[30,'5percent overdrive,Rpull10k,Cload10pF;actual100kboardnotqualified'],'MR_pullup_ohm_typ_only':100000,'threshold_window_nominal_V':[3.135,3.465],'threshold_accuracy_percent_max':.7,'hysteresis_percent_min_typ_max':[.3,.55,.8]}
(O/'primary-source-review.json').write_text(json.dumps(primary,indent=2)+'\n')
report={'status':'PASS_NATIVE_TERMINALS_AND_STAGING_PARITY_ONLY_NOT_ROUTED_OR_QUALIFIED','refs':21,'electrical_copper_terminals':len(pads),'ERC_violations':0,'DRC_geometry_violations':0,'schematic_parity_violations':0,'unrouted_items':49,'tracks':0,'two_explicit_external_input_power_assumptions':True,'independent_IC_pin_map_matches_primary_text':True,'all_copper_pad_net_and_function_matches':True,'default_on_and_oe_pulldowns':True,'bridge_pulls_use_only_switched_supply':True,'local_host_RX_pullup_uses_only_host_supply':True,'default_netclass_clearance_mm':.2,'local_clearance_exceptions':False,'separateAND_OE_pulldown_and_AND_cap_removed':True,'excluded_DRC_items':0,'source_reused_courtyard_area_mm2':{k:float(v)for k,v in areas.items()},'new19_fixed_parts_courtyard_sum_mm2':float(geo),'project_contact_reservations_area_mm2':float(contacts),'old_optimistic_camera_upper_counterfactual_margin_mm2':35.09372,'illustrative_margin_after19_new_parts_only_mm2':float(D('35.09372')-geo),'bridge_SiP_moving_board_interfaces_routing_costs_still_omitted':True,'not_main_board_area_or_full_fit_proof':True,'power_current_limit_present':True,'nominal_500mA_not_guaranteed_output_or_protected_main_capacity':True,'upstream_capacity_transients_ADC_or_PG_monitor_qualified':False,'off_backfeed_discharge_sequence_or_2Mbaud_measured':False,'parent_TPS22950_pin_outline_land_paste_PDF_review_retained':True,'external_primary_PDF_hashes_declared_in_build_report_not_reopened_by_native_audit':True,'physical_test':False,'goal_complete':False,'hardware_OE_direct_from_window_RESET_N':True,'MR_internal_pullup_typ_only_default_pulldown_not_qualified':True,'CT_intentionally_NC_for7to13ms_release_delay':True,'UV_and_OV_monitor_not_remote_rail_monitor':True,'latched_power_cut_not_implemented':True,'source_sha256':{str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest()for p in [Path(__file__),O/'netlist.xml',O/'rehber-camera-window-interlock.kicad_pcb',O/'rehber-camera-window-interlock.kicad_pro',O/'erc.json',O/'drc.json',O/'build-check.json']}}
(O/'native-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:report[k]for k in ['refs','electrical_copper_terminals','ERC_violations','DRC_geometry_violations','unrouted_items','new19_fixed_parts_courtyard_sum_mm2']}))
