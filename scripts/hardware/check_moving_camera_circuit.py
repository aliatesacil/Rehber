import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import os,json,hashlib,copy,re,xml.etree.ElementTree as E,decimal,collections
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/rehber-moving-check-'+k.lower())
from kicad_sexpr import parse,child,children
import pcbnew as pcb
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/moving-camera-circuit';S=R/'hardware/v10/research/serial-bridge-host-circuit';assert not(O/'review-manifest.json').exists(),'Frozen stage';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def graph(p):
 x=E.parse(p).getroot();return {c.get('ref'):c for c in x.findall('./components/comp')},{(v.get('ref'),v.get('pin')):(n.get('name'),v.get('pinfunction'),v.get('pintype'))for n in x.findall('./nets/net')for v in n.findall('node')}
cs,nodes=graph(O/'netlist.xml');old,prior=graph(S/'netlist.xml');retained={r for r,c in old.items()if c.find('sheetpath').get('names').startswith('/camera_')};assert len(retained)==46
new={'U1801','C1801','C1802','C1803','J1801','J1802'}|{'R'+str(i)for i in range(1801,1814)};assert len(new)==19 and set(cs)==retained|new
boundary={'MCU_3V3':'BRIDGE_3V3','PWR_SDA':'BRIDGE_CAM_SDA','PWR_SCL':'BRIDGE_CAM_SCL'}
# Independent pad-number expectations, not copied from generated pin-plan.json.
expected={str(9+i):'CAM_D'+str(i)for i in range(8)}
expected.update({'17':'CAM_XCLK','18':'CAM_PCLK','19':'CAM_VSYNC','21':'CAM_HREF','22':'BRIDGE_CAM_SDA','23':'BRIDGE_CAM_SCL','24':'CAM_RESET_N_CMD','27':'CAM_PWDN_CMD','43':'BRIDGE_UART_TX','44':'BRIDGE_UART_RX','45':'CAM_CORE_EN','47':'CAM_ANALOG_EN','48':'CAM_IO_EN','4':'BRIDGE_CHIP_PU','5':'BRIDGE_BOOT_N','8':'BRIDGE_STRAP3','25':'BRIDGE_USB_DM','26':'BRIDGE_USB_DP','49':'BRIDGE_ROM_TX','50':'BRIDGE_ROM_RX','51':'BRIDGE_STRAP45','52':'BRIDGE_STRAP46','57':'GND'})
for n in [2,3,20,46,55,56]:expected[str(n)]='BRIDGE_3V3'
ports={str(i):net for i,net in enumerate(['BRIDGE_3V3','GND','BRIDGE_UART_RX','BRIDGE_UART_TX'],1)}
res=[('10k','BRIDGE_3V3','BRIDGE_CHIP_PU'),('10k','BRIDGE_3V3','BRIDGE_BOOT_N'),('10k','BRIDGE_STRAP3','GND'),('10k','BRIDGE_STRAP45','GND'),('10k','BRIDGE_STRAP46','GND'),('100k','CAM_CORE_EN','GND'),('100k','CAM_ANALOG_EN','GND'),('100k','CAM_IO_EN','GND'),('100k','CAM_RESET_N_CMD','GND'),('100k','BRIDGE_3V3','CAM_PWDN_CMD'),('100k','CAM_XCLK','GND'),('2.2k','BRIDGE_3V3','BRIDGE_CAM_SDA'),('2.2k','BRIDGE_3V3','BRIDGE_CAM_SCL')]
def contract(n):
 for pad in map(str,range(1,58)):
  if pad in expected:assert n['U1801',pad][0]==expected[pad],('U1801',pad)
  else:assert n['U1801',pad][0].startswith('unconnected-'),('SiP NC',pad)
 for pad,net in ports.items():assert n['J1801',pad][0]==net
 for i,(value,a,b)in enumerate(res,1801):assert n['R'+str(i),'1'][0]==a and n['R'+str(i),'2'][0]==b
 for (ref,pad),v in prior.items():
  if ref not in retained:continue
  assert n[ref,pad]==(boundary.get(v[0],v[0]),*v[1:]),(ref,pad)
contract(nodes)
for ref in retained:assert cs[ref].findtext('value')==old[ref].findtext('value')
for i,(value,a,b)in enumerate(res,1801):assert cs['R'+str(i)].findtext('value')==value
for ref,value in [('C1801','C1608X5R1A226M080AC'),('C1802','C0603X5R1A104K030BC'),('C1803','C1005X5R1E105K050BC'),('U1801','ESP32-S3-PICO-1-N8R2')]:assert next(f.text for f in cs[ref].findall('./fields/field')if f.get('name')=='MPN')==value
for pad in map(str,range(1,5)):assert nodes['J1801',pad][0]==prior['J1702',pad][0]
# Native stage and native firmware are compatible only on the two fixed UART GPIOs.
fw=R/'firmware/esp32/RehberSerialBridge';text=(fw/'EspUart.h').read_text();assert 'txPin=GPIO_NUM_38,rxPin=GPIO_NUM_39' in text and 'c.baud_rate=2000000' in text
assert nodes['U1801','43'][0]==nodes['J1801','4'][0]=='BRIDGE_UART_TX';assert nodes['U1801','44'][0]==nodes['J1801','3'][0]=='BRIDGE_UART_RX'
# Source libraries must differ ONLY in the first footprint name token.
provenance=json.loads((O/'footprint-provenance.json').read_text())
for name,p in provenance.items():
 src=R/p['source'];assert sha(src)==p['source_SHA256'];dest=O/'MovingBridge.pretty'/(name+'.kicad_mod');assert sha(dest)==p['copied_SHA256']
 strip=lambda s:re.sub(r'^(\(footprint\s+)("(?:\\.|[^"\\])*"|[^\s()]+)',r'\1"NORMALIZED_NAME"',s,count=1)
 assert strip(src.read_text())==strip(dest.read_text())
board=pcb.LoadBoard(str(O/'rehber-moving-camera.kicad_pcb'));fps={f.GetReference():f for f in board.GetFootprints()};assert set(fps)==set(cs) and not list(board.GetTracks())
for ref,f in fps.items():
 for pad in f.Pads():
  if not pad.GetNumber():continue
  net,func,typ=nodes[ref,pad.GetNumber()];assert pad.GetNetname().replace('{slash}','/')==net and pad.GetPinFunction()==(func or'')and pad.GetPinType()==(typ or''),(ref,pad.GetNumber(),pad.GetNetname(),net,pad.GetPinFunction(),func,pad.GetPinType(),typ)
board.BuildConnectivity();board.GetConnectivity().RecalculateRatsnest();unrouted=board.GetConnectivity().GetUnconnectedCount(False)
erc=json.loads((O/'erc.json').read_text());drc=json.loads((O/'drc.json').read_text());viol=[v for s in erc['sheets']for v in s.get('violations',[])];assert not viol and not drc['schematic_parity']
assert len(drc['violations'])==8 and all(v['type']=='clearance'for v in drc['violations']);assert {re.search(r'of (U\d+)',i['description'])[1]for v in drc['violations']for i in v['items']}=={'U704','U705','U706','U707'}
pro=json.loads((O/'rehber-moving-camera.kicad_pro').read_text());assert not pro.get('erc',{}).get('erc_exclusions',[])and not pro['board']['design_settings'].get('drc_exclusions',[])and pro['net_settings']['classes'][0]['clearance']==.2
# Necessary area only: stroke-bounded courtyard rectangles; no placement proof.
D=decimal.Decimal;b=parse((O/'rehber-moving-camera.kicad_pcb').read_text());areas={}
for f in children(b,'footprint'):
 ref=next(v[2]for v in children(f,'property')if v[1]=='Reference');points=[]
 for v in f:
  if not isinstance(v,list)or not v or v[0]not in ['fp_line','fp_rect']:continue
  if child(v,'layer')[1]!='F.CrtYd':continue
  half=D(child(child(v,'stroke'),'width')[1])/2
  for key in ['start','end']:
   p=child(v,key);x,y=D(p[1]),D(p[2]);points +=[(x-half,y-half),(x+half,y+half)]
 assert points,ref;xs,ys=zip(*points);areas[ref]=(max(xs)-min(xs))*(max(ys)-min(ys))
oldArea=sum(v for ref,v in areas.items()if ref in retained);newArea=sum(v for ref,v in areas.items()if ref in new);total=oldArea+newArea;window=D('21.2')*D('12.5')
# Mutations must be rejected by the actual independent contract, not the builder.
mutants=[('U1801',pad)for pad in expected]+[('J1801',pad)for pad in ports]+[('R'+str(i),'1')for i in range(1806,1814)]+[('J701','14')];rejected=0
for key in mutants:
 n=copy.deepcopy(nodes);n[key]=('BROKEN',*n[key][1:])
 try:contract(n)
 except AssertionError:rejected+=1
assert rejected==len(mutants)
report={'status':'PASS_65REF_CAMERA_PRESERVATION_NATIVE_PINS_UART_AND_NEGATIVE_CONTRACT_AUDIT','refs':65,'retained_camera_refs':46,'new_bridge_refs':19,'pin_net_nodes':len(nodes),'ERC_errors':0,'ERC_warnings':0,'schematic_parity_violations':0,'geometry_DRC_violations':8,'geometry_DRC_scope':'Eight inherited TXU0104 U704..707 internal pad gaps0.1741mm vs0.2mm;not waived','whole_graph_unrouted_edges':unrouted,'JSON_unconnected_items':len(drc['unconnected_items']),'tracks_and_vias':0,'source_footprint_geometry_preserved_except_name':True,'source_camera_pin_function_type_values_preserved_except_three_boundary_nets':True,'UART_native_GPIO38_TX_GPIO39_RX_and_fixed_J1702_port_match':True,'camera_and_power_pin_defaults_not_yet_bound_to_native_firmware':True,'negative_mutations_rejected':rejected,'camera46_courtyard_stroke_bbox_sum_mm2':str(oldArea),'bridge19_courtyard_stroke_bbox_sum_mm2':str(newArea),'all65_courtyard_stroke_bbox_sum_mm2':str(total),'old_camera_macro_projection_mm':[21.2,12.5],'old_macro_rect_area_mm2':str(window),'conditional_single_face_shortfall_mm2':str(total-window),'area_comparison_is_not_full_3D_fit_or_universal_impossibility_proof':True,'main_v26_and_firmware_unchanged':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(p.relative_to(R)):sha(p)for p in [Path(__file__),S/'netlist.xml',S/'rehber-v26-serial-bridge-host.kicad_pcb',fw/'EspUart.h']}}
(O/'native-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:report[k]for k in ['status','refs','whole_graph_unrouted_edges','all65_courtyard_stroke_bbox_sum_mm2','conditional_single_face_shortfall_mm2']}))
