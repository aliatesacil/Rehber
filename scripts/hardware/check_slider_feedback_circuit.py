import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent native connectivity/geometry/rule and parent-preservation audit."""
from pathlib import Path
from collections import Counter
import os,json,math,subprocess,hashlib,xml.etree.ElementTree as E
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/rehber-slider-'+k.lower())
from kicad_sexpr import parse,child,children
from shapely.geometry import Polygon
import pcbnew as p
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/wrist-vitals/crystal';O=R/'hardware/v10/research/slider-feedback-circuit';name='rehber-v25-slider-feedback';old='rehber-v24-health-crystal';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def read(path):
 x=E.parse(path).getroot();return {c.get('ref'):c for c in x.findall('./components/comp')},{(n.get('ref'),n.get('pin')):(net.get('name'),n.get('pinfunction'),n.get('pintype'))for net in x.findall('./nets/net')for n in net.findall('node')}
cs,ns=read(O/'netlist.xml');bc,bn=read(S/'netlist.xml');assert len(cs)==358 and len(bc)==354
newrefs={'U1601','U1602','C1601','C1602'};assert set(cs)-set(bc)==newrefs
for ref,c in bc.items():
 assert cs[ref].findtext('value')==c.findtext('value')and cs[ref].findtext('footprint')==c.findtext('footprint'),ref
for key,value in bn.items():assert ns[key]==value,key
expected={'U1601':{'A1':'MCU_3V3','A2':'GND','B2':'GND','C1':'PWR_SDA','C2':'PWR_SCL'},'U1602':{'A1':'MCU_3V3','A2':'PWR_SCL','B2':'GND','C1':'PWR_SDA','C2':'PWR_SCL'},'C1601':{'1':'MCU_3V3','2':'GND'},'C1602':{'1':'MCU_3V3','2':'GND'}}
functions={'A1':'VCC','A2':'ADDR','B1':'INT','B2':'GND','C1':'SDA','C2':'SCL'}
for ref,pins in expected.items():
 for num,net in pins.items():assert ns[ref,num][0]==net,(ref,num,ns[ref,num])
 if ref.startswith('U'):
  for num,func in functions.items():assert ns[ref,num][1]==func
  assert ns[ref,'B1'][2]=='bidirectional+no_connect' and ns[ref,'B1'][0].startswith('unconnected-')
 fields={f.get('name'):f.text for f in cs[ref].findall('./fields/field')};assert fields['MPN']==('TMAG3001A1YBGR'if ref.startswith('U')else'C0603X5R1A104K030BC')
def fps(doc):return{next(v[2]for v in children(f,'property')if v[1]=='Reference'):f for f in children(doc,'footprint')}
bd=parse((O/(name+'.kicad_pcb')).read_text());pd=parse((S/(old+'.kicad_pcb')).read_text());bf,pf=fps(bd),fps(pd);assert len(bf)==358 and set(bf)==set(cs)
for ref,fp in pf.items():assert bf[ref]==fp,ref
for kind in {v[0]for v in pd if isinstance(v,list)}-{'footprint','net','gr_text'}:assert children(bd,kind)==children(pd,kind),kind
assert children(bd,'gr_text')[:-1]==children(pd,'gr_text')and 'v25 / 358refs / 358PCB' in children(bd,'gr_text')[-1][1]
oldnets={v[2]:v[1]for v in children(pd,'net')};newnets={v[2]:v[1]for v in children(bd,'net')}
for net,code in oldnets.items():assert newnets[net]==code,net
assert set(newnets)-set(oldnets)=={ns['U1601','B1'][0],ns['U1602','B1'][0]}
assert (O/(name+'.kicad_dru')).read_bytes()==(S/(old+'.kicad_dru')).read_bytes()
assert (O/(name+'.kicad_pro')).read_text()==(S/(old+'.kicad_pro')).read_text().replace(old,name)
board=p.LoadBoard(str(O/(name+'.kicad_pcb')));native={f.GetReference():f for f in board.GetFootprints()};paste=[]
for i,ref in enumerate(['U1601','U1602','C1601','C1602']):
 f=native[ref];assert f.GetPosition()==p.VECTOR2I(p.FromMM(325+5*(i%2)),p.FromMM(145+5*(i//2)))
 for q in f.Pads():assert q.GetNetname()==ns[ref,q.GetNumber()][0]
 if ref.startswith('C'):continue
 pads={q.GetNumber():q for q in f.Pads()};assert set(pads)==set(functions)
 for row,y in zip('ABC',[-.4,0,.4]):
  for col,x in [('1',-.2),('2',.2)]:
   q=pads[row+col];pos=q.GetPosition()-f.GetPosition();assert pos==p.VECTOR2I(p.FromMM(x),p.FromMM(y));assert q.GetSize()==p.VECTOR2I(p.FromMM(.23),p.FromMM(.23))
   assert q.GetShape()==p.PAD_SHAPE_CIRCLE and q.IsOnLayer(p.F_Cu)and q.IsOnLayer(p.F_Mask)and not q.IsOnLayer(p.F_Paste)
   assert q.GetSolderMaskExpansion(p.F_Mask)==p.FromMM(.025)
 polys=[v for v in children(bf[ref],'fp_poly')if child(v,'layer')[1]=='F.Paste'];assert len(polys)==6
 for v in polys:
  poly=Polygon([tuple(map(float,q[1:]))for q in children(child(v,'pts'),'xy')]);bounds=poly.bounds
  assert abs(bounds[2]-bounds[0]-.25)<1e-8 and abs(bounds[3]-bounds[1]-.25)<1e-8
  area=poly.area;ideal=.25**2-(4-math.pi)*.05**2;assert abs(area-ideal)<1.3e-5
  assert any(abs(poly.centroid.x-x)<1e-8 and abs(poly.centroid.y-y)<1e-8 for x in [-.2,.2]for y in [-.4,0,.4]);paste.append(area)
board.BuildConnectivity();board.GetConnectivity().RecalculateRatsnest();edges=board.GetConnectivity().GetUnconnectedCount(False)
cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli'
for kind,args,suffix in [('erc',['sch','erc'],'.kicad_sch'),('drc',['pcb','drc','--schematic-parity'],'.kicad_pcb')]:
 r=subprocess.run([cli,*args,'--format','json','-o',str(O/(kind+'.json')),str(O/(name+suffix))],capture_output=True,text=True);(O/(kind+'.log')).write_text(r.stdout+r.stderr);assert r.returncode==0,r.stderr
erc=json.loads((O/'erc.json').read_text());drc=json.loads((O/'drc.json').read_text());ev=[v for s in erc['sheets']for v in s.get('violations',[])];assert not ev,ev
identity=lambda v:(v['type'],v['description'],tuple(sorted(q['uuid']for q in v.get('items',[]))))
oldfind=Counter(map(identity,json.loads((S/'drc.json').read_text())['violations']));allfind=Counter(map(identity,drc['violations']));assert not(oldfind-allfind),'An old DRC finding disappeared unexpectedly'
newfind=allfind-oldfind;uuids={child(v,'uuid')[1]for ref in ['U1601','U1602']for v in children(bf[ref],'pad')}
extra=[]
for item in drc['violations']:
 if newfind[identity(item)]==0:continue
 assert item['type']=='clearance'and all(q['uuid']in uuids for q in item['items']),item
 assert '0.1700' in item['description'],item;extra.append(item)
assert len(extra)==13 and len(drc['violations'])==328
assert not drc.get('schematic_parity') and edges==931
# Native courtyard addition to the inherited necessary-area model. This is a
# scalar lower bound only; it grants no admissible face, height or placement.
rows=[]
for ref in sorted(newrefs):
 f=native[ref];boxes=[g.GetBoundingBox()for g in f.GraphicalItems()if g.GetLayer()==p.F_CrtYd];assert boxes
 left=min(q.GetLeft()for q in boxes)//1000;top=min(q.GetTop()for q in boxes)//1000;right=-(-max(q.GetRight()for q in boxes)//1000);bottom=-(-max(q.GetBottom()for q in boxes)//1000)
 w,h=right-left+4,bottom-top+4;rows.append({'ref':ref,'width_um':w,'height_um':h,'area_um2':w*h,'scope':'native courtyard stroke+outward1um+4um reserve;face/height constraints omitted'})
prior=json.loads((R/'hardware/v10/research/body-full354/screen.json').read_text());assert prior['necessary_area_deficit_mm2']==289.132764 and prior['remaining_deficit_even_with_free_upper_board_no_connector_cost_mm2']==142.803624
area=sum(v['area_um2']for v in rows)/1e6
area_report={'scope':'Inherited projected lower-board necessary area bound only;not all architectures','native_refs':358,'old354_preserved':True,'added_4_native_courtyard_rows':rows,'added_courtyard_area_mm2':area,'previous_deficit_mm2':289.132764,'new_deficit_mm2':289.132764+area,'old_free100_resistors_remaining_deficit_mm2':142.803624,'new_free100_resistors_remaining_deficit_mm2':142.803624+area,'full358_fit':False,'magnet_holder_FPC_and_wiring_not_budgeted':True,'no_parts_or_reservations_removed':True,'goal_complete':False}
(O/'body-area-increment.json').write_text(json.dumps(area_report,indent=2)+'\n')
report={'status':'FULL358_NATIVE_CANDIDATE_SENSORS_STAGED_NOT_ROUTED','schematic_refs':358,'PCB_footprints':358,'missing_footprints':[],'schematic_parity_findings':0,'old354_full_footprint_ASTs_and_pin_function_nets_preserved':True,'old_tracks_vias_zones_netIDs_edges_and_rules_preserved':True,'new_refs':sorted(newrefs),'new_refs_outside_body':True,'sensor_pad_pitch_mm':.4,'sensor_Cu_diameter_mm':.23,'sensor_min_Cu_gap_mm':.17,'project_mask_margin_mm':.025,'nominal_mask_web_mm':.12,'stencil_example_mm':[.25,.25,.05],'stencil_polygon_area_mm2_each':paste[0],'full_board_stencil_process_qualified':False,'ERC':0,'DRC':len(drc['violations']),'old_DRC_findings_retained':315,'new_internal_sensor_clearance_findings':13,'DRC_rules_waived':False,'reported_unconnected_items':len(drc.get('unconnected_items',[])),'whole_graph_unrouted_edges':edges,'added_area_bound_mm2':area,'inherited_model_area_deficit_mm2':289.132764+area,'supply_AND_bus_physical_qualification':False,'sensor_calibration_and_magnet_or_input_accuracy_verified':False,'firmware_changed':False,'physical_test':False,'full_fit':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):sha(f)for f in [Path(__file__),R/'scripts/hardware/build_slider_feedback_circuit.py',O/'netlist.xml',O/(name+'.kicad_pcb'),O/(name+'.kicad_sch'),O/'slider-feedback.kicad_sch',O/'RehberSlider.pretty/TI_YBG0006_0p4mm_REVIEW.kicad_mod',R/'hardware/v10/research/body-full354/screen.json']}}
(O/'native-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k!='source_sha256'}))
