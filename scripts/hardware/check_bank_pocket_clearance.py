import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent native topology/netlist/geometry checks; no RF or power qualification."""
from pathlib import Path
import os,json,hashlib,collections,xml.etree.ElementTree as E,math
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/check-parallel-'+k.lower())
import pcbnew as p
from shapely.geometry import box,Polygon,Point,LineString
import re
from kicad_sexpr import parse,child,children
R=Path(__file__).resolve().parents[2]
S=R/'hardware/v10/research/vdd-filter-route';O=R/'hardware/v10/research/bank-pocket-clearance'
assert not (O/'review-manifest.json').exists()
old=S/'rehber-v33-vdd-filter.kicad_pcb';new=O/'rehber-v35-bank-clearance.kicad_pcb'
spec=json.loads((O/'build-check.json').read_text())
a,b=parse(old.read_text()),parse(new.read_text())
def uid(q):
    v=children(q,'uuid') if isinstance(q,list) else []
    return v[0][1] if v else None
changed=set(spec['changed_footprints_UUIDs'])|set(spec['moved_RF_object_UUIDs'])
removed=set(spec['removed_v33_filter_object_UUIDs']);added=set(spec['new_filter_route_objects_UUIDs'])
oldzones={uid(q) for q in children(a,'zone')};newzones={uid(q) for q in children(b,'zone')}
assert [q for q in a if uid(q) not in changed|removed|oldzones]==[q for q in b if uid(q) not in changed|added|newzones]
A=p.LoadBoard(str(old));B=p.LoadBoard(str(new))
AA={f.GetReference():f for f in A.GetFootprints()};BB={f.GetReference():f for f in B.GetFootprints()}
assert len(BB)==297 and BB.keys()-AA.keys()=={'C934','C935'} and AA.keys()<=BB.keys()
assert B.GetCopperLayerCount()==4 and B.GetDesignSettings().GetBoardThickness()==400000
for ref in AA:
    pa={q.m_Uuid.AsString():q for q in AA[ref].Pads()};pb={q.m_Uuid.AsString():q for q in BB[ref].Pads()}
    assert pa.keys()==pb.keys(),ref
    for u,q in pa.items():
        v=pb[u]
        assert (q.GetNumber(),q.GetNetCode(),q.GetNetname(),q.GetPinFunction(),q.GetPinType())==(v.GetNumber(),v.GetNetCode(),v.GetNetname(),v.GetPinFunction(),v.GetPinType()),ref
def xml(path):
    d=E.parse(path).getroot()
    return {q.get('ref'):q for q in d.findall('./components/comp')},{(q.get('ref'),q.get('pin')):(n.get('name'),q.get('pinfunction'),q.get('pintype'))for n in d.findall('./nets/net')for q in n.findall('node')}
x,nx=xml(S/'netlist.xml');y,ny=xml(O/'netlist.xml')
assert set(ny)-set(nx)=={(r,n) for r in ['C934','C935'] for n in ['1','2']}
assert all(ny[k]==v for k,v in nx.items())
assert y.keys()-x.keys()=={'C934','C935'}
for ref in x:
    if ref=='C903':continue
    for tag in ['value','footprint','datasheet','fields']:
        v,w=x[ref].find(tag),y[ref].find(tag)
        assert (E.tostring(v) if v is not None else None)==(E.tostring(w) if w is not None else None),(ref,tag)
for ref in ['C903','C934','C935']:
    fp=BB[ref]
    assert fp.GetPosition().x==p.FromMM(125.545) and fp.GetLayer()==p.B_Cu and fp.GetOrientationDegrees()==90
    assert fp.GetPosition().y==p.FromMM(100+{'C903':11.3,'C934':13.3,'C935':15.3}[ref])
    assert y[ref].findtext('value')=='22uF 10V'
    assert y[ref].findtext('footprint')=='Capacitor_SMD:C_0402_1005Metric'
    assert y[ref].findtext('datasheet')==spec['catalog_reference']
    fields={q.get('name'):q.text for q in y[ref].findall('./fields/field')}
    assert fields['MPN']==spec['candidate_MPN'] and fields['Manufacturer']=='Murata'
    for n,net in [('1','NRF_VDD'),('2','GND')]:assert ny[(ref,n)][0]==net

B.BuildConnectivity();cn=B.GetConnectivity();tracks={q.m_Uuid.AsString():q for q in B.GetTracks()};oldtracks={q.m_Uuid.AsString():q for q in A.GetTracks()};items={q.m_Uuid.AsString():q for q in [v for f in B.GetFootprints()for v in f.Pads()]+list(B.GetTracks())};adj=collections.defaultdict(set)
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
for r,n,t,N in [('U3','6','FB901','1'),('C902','1','C17','1'),('FB901','2','C903','1'),('C903','1','C934','1'),('C934','1','C935','1'),('C903','1','C904','1'),('C904','1','U901','14'),('U3','1','U3','2'),('C13','1','U3','2'),('U3','6','C18','1'),('C18','1','C17','1'),('C17','1','R11','2'),('U3','8','R12','1'),('U3','7','C14','1'),('U3','5','R11','1')]:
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
for ref,num in [('U3','4'),('C13','2'),('C18','2'),('C17','2'),('R12','2'),('C14','2'),('C903','2'),('C934','2'),('C935','2'),('C904','2')]:
 seen=reach(pad(ref,num));assert RFvia in seen,(ref,'no RF ground return');returns.append({'ref':ref,'pin':num,'old_RF_ground_via_reached':True,'connected_copper_and_plane_nodes':len(seen)})

def court(fp):
    layer=p.B_CrtYd if fp.GetLayer()==p.B_Cu else p.F_CrtYd
    rs=[q.GetBoundingBox() for q in fp.GraphicalItems() if q.GetLayer()==layer]
    assert rs
    return box(min(p.ToMM(q.GetX())for q in rs)-100,min(p.ToMM(q.GetY())for q in rs)-100,
               max(p.ToMM(q.GetRight())for q in rs)-100,max(p.ToMM(q.GetBottom())for q in rs)-100)
refs=['U901','FB901','C903','C934','C935','C904']
cut=R/'mechanical/v26-lowered-main/lowered_main.scad'
ct=cut.read_text().split('module main26(){',1)[1].split('module uncut26(){',1)[0]
polys=[Polygon(json.loads(s))for s in re.findall(r'polygon\((\[\[.*?\]\])\);',ct)]
outline=polys[0]
for h in polys[1:]:outline=outline.difference(h)
gaps=[]
for i,ref in enumerate(refs):
    assert BB[ref].GetLayer()==p.B_Cu
    assert outline.buffer(-.6+1e-6).covers(court(BB[ref])),ref
    for other in refs[i+1:]:
        gap=court(BB[ref]).distance(court(BB[other]));assert gap>=.02-1e-6,(ref,other,gap)
        gaps.append({'a':ref,'b':other,'gap_mm':gap})
    for other,fp in BB.items():
        if other in refs or fp.GetLayer()!=p.B_Cu:continue
        assert court(BB[ref]).intersection(court(fp)).area<1e-9,(ref,other)
edge_gaps=[]
for q in B.GetTracks():
    if q.m_Uuid.AsString()not in added:continue
    if isinstance(q,p.PCB_VIA):
        at=q.GetPosition();shape=Point(p.ToMM(at.x)-100,p.ToMM(at.y)-100);radius=p.ToMM(q.GetWidth(q.TopLayer()))/2
    else:
        shape=LineString([(p.ToMM(v.x)-100,p.ToMM(v.y)-100)for v in [q.GetStart(),q.GetEnd()]]);radius=p.ToMM(q.GetWidth())/2
    gap=shape.distance(outline.boundary)-radius
    assert outline.covers(shape)and gap>=.5-1e-6,(q.m_Uuid.AsString(),gap)
    edge_gaps.append(gap)
D=json.loads((O/'drc.json').read_text());P=json.loads((S/'drc.json').read_text())
key=lambda q:(q['type'],tuple(sorted(v['uuid'] for v in q.get('items',[]))))
dc=collections.Counter(key(q)for q in D['violations']);oc=collections.Counter(key(q)for q in P['violations'])
assert not dc-oc and not D['schematic_parity'],list((dc-oc).items())
er=json.loads((O/'erc.json').read_text());viol=[q for s in er['sheets']for q in s.get('violations',[])]
assert len(viol)==4 and all(q['severity']=='warning' and q['type']=='global_label_dangling'for q in viol)
cn.RecalculateRatsnest();unrouted=cn.GetUnconnectedCount(False)
assert len(checks)==15 and len(returns)==10
assert unrouted<=729,unrouted
report={'status':'PASS_NATIVE_NETLIST_PATHS_RETURNS_AND_SCOPED_GEOMETRY_NOT_PI',
        'bank_actual_native_centers_mm':{r:[p.ToMM(v)-100 for v in BB[r].GetPosition()]for r in ['C903','C934','C935']},
        'RF_actual_native_center_mm':[p.ToMM(v)-100 for v in BB['U901'].GetPosition()],
        'main_refs':297,'main_health_camera_total_refs':407,'XML_pin_nodes':len(ny),
        'all_source_pin_nodes_preserved':True,'new_parallel_pin_nodes':4,
        'unmodified_source_objects_preserved':True,
        'signal_checks':checks,'ground_return_checks':returns,
        'courtyard_gaps':gaps,'minimum_local_courtyard_gap_mm':min(q['gap_mm']for q in gaps),
        'six_changed_courtyards_proposed_cut_inset_mm':.6,
        'new_copper_proposed_cut_min_clearance_mm':min(edge_gaps),
        'native_Edge_Cuts_NOT_changed':True,
        'native_copper_graph_and_inner_component_nodes_used':True,
        'DRC_violations':len(D['violations']),'new_DRC_pair_types':sum((dc-oc).values()),
        'schematic_parity_issues':0,'ERC_errors':0,'ERC_warnings':4,
        'unrouted_edges':unrouted,'new_copper_objects':len(added)-1,
        'removed_parent_filter_objects':len(removed),
        'DC_bias_PI_ferrite_height_case_strength_and_full_fit_NOT_qualified':True,
        'physical_test':False,'goal_complete':False}
(O/'native-check.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:report[k]for k in ['status','DRC_violations','new_DRC_pair_types','unrouted_edges','minimum_local_courtyard_gap_mm']}))

