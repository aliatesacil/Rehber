import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import os,json,hashlib,collections,xml.etree.ElementTree as E,math
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/check-local-power-'+k.lower())
import pcbnew as p
from shapely.geometry import Polygon,Point,box
from shapely.ops import unary_union
from kicad_sexpr import parse,child,children
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/rear-rf-main';O=R/'hardware/v10/research/local-modem-power-route';assert not(O/'review-manifest.json').exists();sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();old=S/'rehber-v31-rear-rf-main.kicad_pcb';new=O/'rehber-v32-local-modem-power.kicad_pcb';spec=json.loads((O/'build-check.json').read_text());a,b=parse(old.read_text()),parse(new.read_text());newids=set(spec['new_object_UUIDs']);zones=set(spec['source_zones_refilled_UUIDs'])
def uid(q):
 v=children(q,'uuid')if isinstance(q,list)else[];return v[0][1]if v else None
assert [q for q in a if uid(q)not in zones]==[q for q in b if uid(q)not in zones|newids]
za={uid(q):q for q in children(a,'zone')};zb={uid(q):q for q in children(b,'zone')}
stripfill=lambda q:[v for v in q if not(isinstance(v,list)and v[0]in ['filled_polygon','fill_segments'])]
assert all(stripfill(za[u])==stripfill(zb[u])for u in za)
A=p.LoadBoard(str(old));B=p.LoadBoard(str(new));assert len(list(B.GetFootprints()))==295 and B.GetCopperLayerCount()==4 and B.GetDesignSettings().GetBoardThickness()==400000
AA={f.GetReference():f for f in A.GetFootprints()};BB={f.GetReference():f for f in B.GetFootprints()};assert AA.keys()==BB.keys()
for r in AA:
 x={q.m_Uuid.AsString():q for q in AA[r].Pads()};y={q.m_Uuid.AsString():q for q in BB[r].Pads()};assert x.keys()==y.keys()
 for u,v in x.items():assert(v.GetNumber(),v.GetNetCode(),v.GetNetname(),tuple(v.GetPosition()))==(y[u].GetNumber(),y[u].GetNetCode(),y[u].GetNetname(),tuple(y[u].GetPosition()))
def graph(path):
 d=E.parse(path).getroot();return {c.get('ref'):{tag:E.tostring(c.find(tag))if c.find(tag)is not None else None for tag in ['value','fields','footprint','datasheet']}for c in d.findall('./components/comp')},{(q.get('ref'),q.get('pin')):(n.get('name'),q.get('pinfunction'),q.get('pintype'))for n in d.findall('./nets/net')for q in n.findall('node')}
assert graph(S/'netlist.xml')==graph(O/'netlist.xml')
oldtracks={q.m_Uuid.AsString():q for q in A.GetTracks()};tracks={q.m_Uuid.AsString():q for q in B.GetTracks()};assert len(oldtracks)==60 and set(oldtracks)<=set(tracks)
B.BuildConnectivity();cn=B.GetConnectivity();items={q.m_Uuid.AsString():q for q in [v for f in B.GetFootprints()for v in f.Pads()]+list(B.GetTracks())};adj=collections.defaultdict(set)
for u,q in items.items():
 for v in [*cn.GetConnectedPads(q),*cn.GetConnectedTracks(q)]:
  V=v.m_Uuid.AsString()
  if v.GetNetCode()==q.GetNetCode():adj[u].add(V);adj[V].add(u)
def pad(ref,num):return next(q for q in BB[ref].Pads()if q.GetNumber()==num)
def reach(q):
 found=set();todo=[q.m_Uuid.AsString()]
 while todo:
  u=todo.pop()
  if u in found:continue
  found.add(u);todo.extend(adj[u]-found)
 return found
checks=[]
for r,n,t,N in [('U3','1','U3','2'),('C13','1','U3','2'),('U3','6','C18','1'),('C18','1','C17','1'),('C17','1','R11','2'),('U3','8','R12','1'),('U3','7','C14','1'),('U3','5','R11','1')]:
 q,v=pad(r,n),pad(t,N);assert q.GetNetname()==v.GetNetname();assert v.m_Uuid.AsString()in reach(q),(r,n,t,N);checks.append({'source':[r,n],'target':[t,N],'net':q.GetNetname(),'connected_by_native_pad_track_via_graph':True})
# Native integer filled-copper Boolean union preserves the exported fracture/
# hole semantics without a floating-point polygon repair or area tolerance.
copper=p.SHAPE_POLY_SET()
for z in B.Zones():
 if z.GetNetname()=='GND'and not z.GetIsRuleArea()and z.GetLayer()==p.In1_Cu:copper.BooleanAdd(z.GetFilledPolysList(p.In1_Cu))
proof=[];common=None;oldthermal=set(json.loads((S/'build-check.json').read_text())['moved_thermal_through_via_UUIDs']);target_old=next(tracks[u]for u in sorted(oldthermal))
def attached_components(v):
 center=v.GetPosition();radius=(v.GetWidth(p.In1_Cu)+v.GetDrillValue())/4;out=set()
 for i in range(copper.OutlineCount()):
  count=0
  for k in range(8):
   angle=math.pi*k/4;pt=p.VECTOR2I(round(center.x+radius*math.cos(angle)),round(center.y+radius*math.sin(angle)))
   if copper.Contains(pt,i):count+=1
  if count>=4:out.add(i)
 return out
for u,v in tracks.items():
 if isinstance(v,p.PCB_VIA)and v.GetNetname()=='GND'and v.IsOnLayer(p.In1_Cu):
  for i in attached_components(v):node='filled_In1_'+str(i);adj[u].add(node);adj[node].add(u)
for r,n in [('U3','4'),('C13','2'),('C18','2'),('C17','2'),('R12','2'),('C14','2')]:
 q=pad(r,n);found=reach(q);assert target_old.m_Uuid.AsString()in found,(r,'not connected to RF ground')
 which={int(u.split('_')[-1])for u in found if u.startswith('filled_In1_')};proof.append({'ref':r,'pin':n,'reached_filled_In1_components':sorted(which),'reached_GND_copper_items_and_component_nodes':len(found),'old_RF_ground_via_reached':True})
common=set.intersection(*(set(q['reached_filled_In1_components'])for q in proof));oldcomponents=attached_components(target_old);assert common&oldcomponents
# Native individual new via types, layers and manufacturable targets; no DRC waiver.
for row in spec['new_vias']:
 v=tracks[row['uuid']];assert isinstance(v,p.PCB_VIA)and v.GetViaType()==p.VIATYPE_MICROVIA and(v.TopLayer(),v.BottomLayer())==(p.F_Cu,p.In1_Cu);assert v.GetWidth(p.F_Cu)==p.FromMM(.3)and v.GetDrillValue()==p.FromMM(.1)
dr=json.loads((O/'drc.json').read_text());prior=json.loads((S/'drc.json').read_text());key=lambda q:(q['type'],tuple(sorted(v['uuid']for v in q.get('items',[]))));dc=collections.Counter(key(q)for q in dr['violations']);oc=collections.Counter(key(q)for q in prior['violations']);assert not dc-oc and not dr['schematic_parity'],list(dc-oc)
er=json.loads((O/'erc.json').read_text());viol=[q for s in er['sheets']for q in s.get('violations',[])];assert len(viol)==4 and all(q['type']=='global_label_dangling'and q['severity']=='warning'for q in viol)
cn.RecalculateRatsnest();unrouted=cn.GetUnconnectedCount(False);assert unrouted<750
sources=[Path(__file__),old,O/'build-check.json',S/'build-check.json',S/'netlist.xml',S/'drc.json',R/'scripts/common/kicad_sexpr.py']
report={'status':'PASS_LOCAL_POWER_PAD_PATHS_FILLED_GND_AND_NO_NEW_DRC','refs':295,'pin_nodes':len(graph(O/'netlist.xml')[1]),'all295_footprint_blocks_and_original60_copper_objects_preserved':True,'root_PCB_objects_except_zone_fill_and_new_items_equal':True,'all_five_source_zone_outlines_rules_and_parameters_preserved_except_refill':True,'all_XML_parts_fields_values_and_pin_nets_preserved':True,'native_signal_path_checks':checks,'local_GND_paths':proof,'common_filled_In1_component_indices':sorted(common&oldcomponents),'old_RF_ground_via_witness':target_old.m_Uuid.AsString(),'native_integer_Boolean_union_of_filled_In1_copper':True,'annular_witness_samples_required':4,'annular_witness_samples_total':8,'floating_point_polygon_repair_or_gap_closing_NOT_used':True,'new_vias':len(spec['new_vias']),'all_new_vias_F_In1_0p3_0p1_microvias':True,'new_copper_items':len(tracks)-60,'DRC_violations':len(dr['violations']),'new_DRC_pair_types':sum((dc-oc).values()),'ERC_errors':0,'ERC_warnings':4,'unrouted_edges':unrouted,'unrouted_reduction':750-unrouted,'filled_In1_component_count':copper.OutlineCount(),'surface_GND_bridge_connects_internal_islands':True,'single_unbroken_ground_plane_NOT_claimed':True,'native_topology_and_nominal_geometry_not_PI_RF_thermal_manufacturing_qualification':True,'source_converter_and_filtered_U901_VDD_feed_not_fully_routed':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):sha(f)for f in sources}}
(O/'native-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:report[k]for k in ['status','new_vias','new_copper_items','DRC_violations','unrouted_edges','unrouted_reduction']}))
