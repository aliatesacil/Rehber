import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import os,json,hashlib,collections,xml.etree.ElementTree as E,math
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/check-vdd-filter-'+k.lower())
import pcbnew as p
from kicad_sexpr import parse,child,children
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/local-modem-power-route';O=R/'hardware/v10/research/vdd-filter-route';assert not(O/'review-manifest.json').exists();sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();old=S/'rehber-v32-local-modem-power.kicad_pcb';new=O/'rehber-v33-vdd-filter.kicad_pcb';spec=json.loads((O/'build-check.json').read_text());a,b=parse(old.read_text()),parse(new.read_text());newids=set(spec['new_object_UUIDs']);zones=set(spec['source_zones_refilled_UUIDs']);fpuid=spec['C904_footprint_UUID']
def uid(q):
 v=children(q,'uuid')if isinstance(q,list)else[];return v[0][1]if v else None
assert [q for q in a if uid(q)not in zones|{fpuid}]==[q for q in b if uid(q)not in zones|{fpuid}|newids]
za={uid(q):q for q in children(a,'zone')};zb={uid(q):q for q in children(b,'zone')};stripfill=lambda q:[v for v in q if not(isinstance(v,list)and v[0]in ['filled_polygon','fill_segments'])];assert all(stripfill(za[u])==stripfill(zb[u])for u in za)
A=p.LoadBoard(str(old));B=p.LoadBoard(str(new));AA={f.GetReference():f for f in A.GetFootprints()};BB={f.GetReference():f for f in B.GetFootprints()};assert len(BB)==295 and AA.keys()==BB.keys()and B.GetCopperLayerCount()==4 and B.GetDesignSettings().GetBoardThickness()==400000
for ref in AA:
 pa={q.m_Uuid.AsString():q for q in AA[ref].Pads()};pb={q.m_Uuid.AsString():q for q in BB[ref].Pads()};assert pa.keys()==pb.keys()
 for u,q in pa.items():assert(q.GetNumber(),q.GetNetCode(),q.GetNetname(),q.GetPinFunction(),q.GetPinType())==(pb[u].GetNumber(),pb[u].GetNetCode(),pb[u].GetNetname(),pb[u].GetPinFunction(),pb[u].GetPinType())
def data(path):
 d=E.parse(path).getroot();return {q.get('ref'):q for q in d.findall('./components/comp')},{(q.get('ref'),q.get('pin')):(n.get('name'),q.get('pinfunction'),q.get('pintype'))for n in d.findall('./nets/net')for q in n.findall('node')}
x,nx=data(S/'netlist.xml');y,ny=data(O/'netlist.xml');assert nx==ny and x.keys()==y.keys()
for ref in x:
 assert x[ref].findtext('value')==y[ref].findtext('value')
 if ref!='C904':
  for tag in ['fields','footprint','datasheet']:
   oldfield,newfield=x[ref].find(tag),y[ref].find(tag);assert(E.tostring(oldfield)if oldfield is not None else None)==(E.tostring(newfield)if newfield is not None else None)
 else:
  expected={q.get('name'):q.text or''for q in x[ref].findall('./fields/field')};expected.update({'Footprint':spec['C904_footprint'],'Datasheet':spec['C904_reference_datasheet'],'MPN':spec['C904_candidate_MPN'],'Manufacturer':'Murata'});actual={q.get('name'):q.text or''for q in y[ref].findall('./fields/field')};assert expected==actual;assert y[ref].findtext('footprint')==spec['C904_footprint']and y[ref].findtext('datasheet')==spec['C904_reference_datasheet']
f=BB['C904'];assert f.GetLayer()==p.B_Cu and f.GetOrientationDegrees()==180 and tuple(f.GetPosition())==(p.FromMM(124.6),p.FromMM(109.75))
B.BuildConnectivity();cn=B.GetConnectivity();tracks={q.m_Uuid.AsString():q for q in B.GetTracks()};oldtracks={q.m_Uuid.AsString():q for q in A.GetTracks()};assert len(oldtracks)==438 and oldtracks.keys()<=tracks.keys();items={q.m_Uuid.AsString():q for q in [v for f in B.GetFootprints()for v in f.Pads()]+list(B.GetTracks())};adj=collections.defaultdict(set)
for u,q in items.items():
 for v in [*cn.GetConnectedPads(q),*cn.GetConnectedTracks(q)]:
  if q.GetNetCode()==v.GetNetCode():V=v.m_Uuid.AsString();adj[u].add(V);adj[V].add(u)
def pad(ref,num):return next(q for q in BB[ref].Pads()if q.GetNumber()==num)
def reach(q):
 seen=set();todo=[q.m_Uuid.AsString()]
 while todo:
  u=todo.pop()
  if u in seen:continue
  seen.add(u);todo.extend(adj[u]-seen)
 return seen
checks=[]
for r,n,t,N in [('U3','6','FB901','1'),('FB901','2','C903','1'),('C903','1','C904','1'),('C904','1','U901','14'),('U3','1','U3','2'),('C13','1','U3','2'),('U3','6','C18','1'),('C18','1','C17','1'),('C17','1','R11','2'),('U3','8','R12','1'),('U3','7','C14','1'),('U3','5','R11','1')]:
 q,v=pad(r,n),pad(t,N);assert q.GetNetname()==v.GetNetname()and v.m_Uuid.AsString()in reach(q),(r,n,t,N);checks.append({'source':[r,n],'target':[t,N],'net':q.GetNetname(),'connected_by_native_copper_graph':True})
# Native filled-copper component nodes join the two inner planes through GNDvias.
plane_count={}
for layer in [p.In1_Cu,p.In2_Cu]:
 copper=p.SHAPE_POLY_SET()
 for z in B.Zones():
  if z.GetNetname()=='GND'and not z.GetIsRuleArea()and z.GetLayer()==layer:copper.BooleanAdd(z.GetFilledPolysList(layer))
 plane_count[B.GetLayerName(layer)]=copper.OutlineCount()
 for u,v in tracks.items():
  if not isinstance(v,p.PCB_VIA)or v.GetNetname()!='GND'or not v.IsOnLayer(layer):continue
  center=v.GetPosition();radius=(v.GetWidth(layer)+v.GetDrillValue())/4
  for i in range(copper.OutlineCount()):
   count=0
   for k in range(8):
    ang=math.pi*k/4;pt=p.VECTOR2I(round(center.x+radius*math.cos(ang)),round(center.y+radius*math.sin(ang)));count+=bool(copper.Contains(pt,i))
   if count>=4:node='filled_'+B.GetLayerName(layer)+'_'+str(i);adj[u].add(node);adj[node].add(u)
RFvia=sorted(json.loads((R/'hardware/v10/research/rear-rf-main/build-check.json').read_text())['moved_thermal_through_via_UUIDs'])[0];returns=[]
for ref,num in [('U3','4'),('C13','2'),('C18','2'),('C17','2'),('R12','2'),('C14','2'),('C903','2'),('C904','2')]:
 seen=reach(pad(ref,num));assert RFvia in seen,(ref,'no RF ground return');returns.append({'ref':ref,'pin':num,'old_RF_ground_via_reached':True,'connected_copper_and_plane_nodes':len(seen)})
for row in spec['new_vias']:
 v=tracks[row['uuid']];assert v.GetDrillValue()==p.FromMM(row['drill_mm'])and v.GetWidth(v.TopLayer())==p.FromMM(row['diameter_mm'])
 expected={'THROUGH_F_B':(p.VIATYPE_THROUGH,p.F_Cu,p.B_Cu),'MICROVIA_F_In1':(p.VIATYPE_MICROVIA,p.F_Cu,p.In1_Cu),'MICROVIA_In2_B':(p.VIATYPE_MICROVIA,p.In2_Cu,p.B_Cu)}[row['type']];assert (v.GetViaType(),v.TopLayer(),v.BottomLayer())==expected
D=json.loads((O/'drc.json').read_text());P=json.loads((S/'drc.json').read_text());key=lambda q:(q['type'],tuple(sorted(v['uuid']for v in q.get('items',[]))));dc=collections.Counter(key(q)for q in D['violations']);oc=collections.Counter(key(q)for q in P['violations']);assert not dc-oc and not D['schematic_parity']
er=json.loads((O/'erc.json').read_text());viol=[q for s in er['sheets']for q in s.get('violations',[])];assert len(viol)==4 and all(q['severity']=='warning'and q['type']=='global_label_dangling'for q in viol);cn.RecalculateRatsnest();unrouted=cn.GetUnconnectedCount(False);assert unrouted<736
sources=[Path(__file__),old,O/'build-check.json',S/'netlist.xml',S/'drc.json',R/'scripts/common/kicad_sexpr.py',R/'hardware/v10/research/rear-rf-main/build-check.json']
report={'status':'PASS_FILTERED_VDD_PATH_C904_CANDIDATE_AND_GROUND_RETURNS','refs':295,'XML_pin_nodes':len(ny),'all_other294_footprint_blocks_and438_original_copper_items_preserved':True,'all_source_zone_outline_rule_parameters_preserved_except_fill':True,'all_pad_UUIDs_numbers_netcodes_names_functions_types_preserved':True,'only_C904_value_preserved_new0402_footprint_MPN_manufacturer_datasheet_fields':True,'new_candidate_MPN':spec['C904_candidate_MPN'],'native_signal_checks':checks,'GND_return_checks':returns,'filled_inner_component_count':plane_count,'native_integer_Boolean_union_and_4of8_annular_samples_used':True,'native_copper_connectivity_not_RF_PI_or_manufacturing_approval':True,'new_vias':len(spec['new_vias']),'new_copper_items':len(tracks)-len(oldtracks),'DRC_violations':len(D['violations']),'new_DRC_pair_types':sum((dc-oc).values()),'ERC_errors':0,'ERC_warnings':4,'unrouted_edges':unrouted,'unrouted_reduction':736-unrouted,'full_supply_source_and_PG_not_routed':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):sha(f)for f in sources}}
(O/'native-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:report[k]for k in ['status','new_vias','new_copper_items','DRC_violations','unrouted_edges','unrouted_reduction']}))
