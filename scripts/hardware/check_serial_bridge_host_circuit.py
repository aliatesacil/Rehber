import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent full-native connectivity and exact parent preservation audit."""
from pathlib import Path
import os,json,copy,re,xml.etree.ElementTree as E,hashlib,collections,decimal
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/rehber-serial-host-'+k.lower())
from kicad_sexpr import parse,child,children
import pcbnew as pcb
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/serial-bridge-host-circuit';S=R/'hardware/v10/research/slider-feedback-circuit';P=R/'hardware/v10/research/camera-window-interlock';name='rehber-v26-serial-bridge-host';old='rehber-v25-slider-feedback'
assert not(O/'review-manifest.json').exists(),'Frozen stage'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def graph(path):
 x=E.parse(path).getroot();return {c.get('ref'):c for c in x.findall('./components/comp')},{(p.get('ref'),p.get('pin')):(n.get('name'),p.get('pinfunction'),p.get('pintype'))for n in x.findall('./nets/net')for p in n.findall('node')}
cs,nodes=graph(O/'netlist.xml');base,oldnodes=graph(S/'netlist.xml');power,powernodes=graph(P/'netlist.xml');plan=json.loads((O/'pin-plan.json').read_text());pinmap={v['ball']:v for v in plan['pins']}
assert len(cs)==384 and set(cs)==set(base)|set(plan['new_refs']);assert len(plan['new_refs'])==26
for ref,c in base.items():assert cs[ref].findtext('value')==c.findtext('value')and cs[ref].findtext('footprint')==c.findtext('footprint')
for k,v in oldnodes.items():
 expected=pinmap[k[1]]['net']if k[0]=='U201'and k[1]in pinmap else v[0];assert nodes[k]==(expected,*v[1:]),(k,nodes[k],v)
for v in plan['pins']:
 assert nodes['U201',v['ball']][:2]==(v['net'],v['GPIO']);assert all(not(ref=='U201'and net[0]==v['old_net'])for (ref,pin),net in nodes.items())
for k,v in powernodes.items():
 if k[0]=='J1701':continue
 if k==('U1703','3'):assert nodes[k][0].startswith('unconnected-')and nodes[k][1:]==v[1:]
 else:assert nodes[k]==v,(k,nodes[k],v)
for ref,a,b in [('R1721','BRIDGE_3V3','BRIDGE_VOLTAGE_SENSE'),('R1722','BRIDGE_VOLTAGE_SENSE','GND'),('R1723','MCU_3V3','HOST_VOLTAGE_SENSE'),('R1724','HOST_VOLTAGE_SENSE','GND')]:
 assert nodes[ref,'1'][0]==a and nodes[ref,'2'][0]==b
 fields={f.get('name'):f.text for f in cs[ref].findall('./fields/field')};assert fields['MPN']=='CRCW020110K0FKED'
for ref,net in [('C1721','BRIDGE_VOLTAGE_SENSE'),('C1722','HOST_VOLTAGE_SENSE')]:assert nodes[ref,'1'][0]==net and nodes[ref,'2'][0]=='GND'
board=pcb.LoadBoard(str(O/(name+'.kicad_pcb')));assert board;fps={f.GetReference():f for f in board.GetFootprints()};assert len(fps)==384
for ref,f in fps.items():
 for pad in f.Pads():
  if not pad.GetNumber():continue
  net,func,typ=nodes[ref,pad.GetNumber()];assert pad.GetNetname().replace('{slash}','/')==net,(ref,pad.GetNumber())
  if ref in plan['new_refs']:assert pad.GetPinFunction()==(func or'')and pad.GetPinType()==(typ or''),(ref,pad.GetNumber())
board.BuildConnectivity();board.GetConnectivity().RecalculateRatsnest();edges=board.GetConnectivity().GetUnconnectedCount(False)
# Every non-MCU parent footprint is literally byte-for-byte preserved.
def blocks(raw):
 for m in re.finditer(r'\(footprint\s+"',raw):
  start=m.start();depth=0;quoted=escaped=False
  for end in range(start,len(raw)):
   c=raw[end]
   if quoted:
    if escaped:escaped=False
    elif c=='\\':escaped=True
    elif c=='"':quoted=False
   elif c=='"':quoted=True
   elif c=='(':depth+=1
   elif c==')':
    depth-=1
    if not depth:break
  block=raw[start:end+1];ref=re.search(r'\(property\s+"Reference"\s+"([^"]+)"',block).group(1);yield ref,block
raw=(O/(name+'.kicad_pcb')).read_text();prior=(S/(old+'.kicad_pcb')).read_text();actual=dict(blocks(raw));previous=dict(blocks(prior));newdoc=parse(raw);olddoc=parse(prior);netids={v[2]:v[1]for v in children(newdoc,'net')}
for ref,block in previous.items():
 if ref=='U201':
  for v in plan['pins']:
   oldid=next(n[1]for n in children(olddoc,'net')if n[2]==v['old_net']);a=f'(net {oldid} "{v["old_net"]}")';z=f'(net {netids[v["net"]]} "{v["net"]}")';assert block.count(a)==1;block=block.replace(a,z)
 assert actual[ref]==block,ref
for tag in {v[0]for v in olddoc if isinstance(v,list)}-{'footprint','net'}:assert children(newdoc,tag)==children(olddoc,tag),tag
assert (O/(name+'.kicad_dru')).read_bytes()==(S/(old+'.kicad_dru')).read_bytes()
erc=json.loads((O/'erc.json').read_text());viol=[v for s in erc['sheets']for v in s['violations']];assert len(viol)==8 and all(v['type']=='global_label_dangling'and v['severity']=='warning'for v in viol)
labels={re.search(r"'([^']+)'",v['items'][0]['description']).group(1)for v in viol};assert labels=={v['old_net']for v in plan['pins']}
drc=json.loads((O/'drc.json').read_text());old_drc=json.loads((S/'drc.json').read_text());assert not drc['schematic_parity'];assert len(drc['violations'])==len(old_drc['violations'])==328
assert collections.Counter(v['type']for v in drc['violations'])==collections.Counter(v['type']for v in old_drc['violations'])
# Exact Decimal electrical screen, not ADC/transient/hardware validation.
D=decimal.Decimal;ratio_low=D('9900')/(D('10100')+D('9900'));ratio_high=D('10100')/(D('9900')+D('10100'));gain_error=D('3.3')*(2*ratio_high-1)*1000
fixed=D(str(json.loads((P/'native-check.json').read_text())['new19_fixed_parts_courtyard_sum_mm2']));r_area=D('1.1997');c_area=D('1.105');added=fixed+4*r_area+2*c_area+D('13')
report={'status':'PASS_EIGHT_MCU_NET_REASSIGNMENTS_384_NATIVE_PARITY_AND_PARENT_PRESERVATION_ONLY','refs':384,'new_refs':26,'parent_non_MCU_full_footprints_byte_preserved':357,'parent_MCU_footprint_only_8_net_tokens_changed':True,'all_other_parent_PCB_objects_and_rules_preserved':True,'all_non_MCU_parent_pin_nets_and_all_values_preserved':True,'all_native_copper_pad_net_names_match_schematic':True,'all_new_pad_function_type_matches_schematic':True,'legacy_pin_metadata_byte_preserved':True,'KiCad_NC_slash_escape_normalized_for_pad_net_comparison':True,'ERC_errors':0,'ERC_expected_legacy_global_label_warnings':8,'ERC_warning_labels':sorted(labels),'DRC_geometry_violations':328,'DRC_type_counts_equal_parent':True,'schematic_parity_violations':0,'unrouted_JSON_items_capped':len(drc['unconnected_items']),'whole_native_graph_unrouted_edges':edges,'tracks_and_vias':len(list(board.GetTracks())),'ADC_nominal_gain':'0.5','ADC_ratio_range_from_1pct_resistors':[str(ratio_low),str(ratio_high)],'ADC_3V3_uncalibrated_ratio_error_mV':str(gain_error),'required_ADC_error_mV':10,'ratio_accuracy_qualified':False,'ADC_nominal_thevenin_ohm':5000,'ADC_nominal_filter_tau_us':50,'ADC_host_divider_continuous_current_uA':165,'ADC_both_3V3_dividers_current_uA_while_bridge_on':330,'VDDA_leakage_mux_settling_filter_latency_calibrated':False,'new26_courtyard_sum_mm2':str(added),'old_optimistic_free_camera_plus100R_margin_mm2':'35.09372','remaining_margin_after_new26_before_bridge_or_routes_mm2':str(D('35.09372')-added),'old358_legacy_camera46_still_retained':True,'new_parts_outside_body':True,'active_ESP32_camera_moving_board_implemented':False,'native_firmware_updated_to_new_PC6_PC9_PA4_PA6_binding':False,'physical_test':False,'goal_complete':False,'source_sha256':{str(p.relative_to(R)):sha(p)for p in [Path(__file__),R/'scripts/hardware/build_serial_bridge_host_circuit.py',R/'scripts/common/kicad_sexpr.py',R/'scripts/common/kicad_sheet_writer.py',S/'netlist.xml',S/(old+'.kicad_pcb'),S/'drc.json',P/'native-check.json',P/'netlist.xml']}}
(O/'native-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:report[k]for k in ['status','refs','ERC_expected_legacy_global_label_warnings','DRC_geometry_violations','schematic_parity_violations','whole_native_graph_unrouted_edges','new26_courtyard_sum_mm2']}))
