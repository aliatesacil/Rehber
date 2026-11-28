import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent local-circuit/clearance/body-hole checks and real missing-feed/return witnesses."""
from pathlib import Path
import json,math,heapq,collections,xml.etree.ElementTree as E
import pcbnew as p
from shapely.geometry import Point,LineString,Polygon,box
from shapely.ops import unary_union
from power_host_native_utils import sha,copper,erase_copper
from core_power_graph_v49 import uuid_groups,named_groups
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/core-power-routing';H=O/'host';S=R/'hardware/v10/research/host-core-cluster';assert not(O/'review-manifest.json').exists();source=S/'host/rehber-v48-core-cluster.kicad_pcb';target=H/'rehber-v49-core-power.kicad_pcb';a=p.LoadBoard(str(source));b=p.LoadBoard(str(target));af={f.GetReference():f for f in a.GetFootprints()};bf={f.GetReference():f for f in b.GetFootprints()};assert af.keys()==bf.keys()and len(bf)==284

def contract(f):return{q.m_Uuid.AsString():(q.GetNumber(),q.GetNetname(),q.GetPinFunction(),q.GetPinType(),q.GetPosition().x,q.GetPosition().y,q.GetOrientationDegrees(),q.GetShape(),q.GetSize().x,q.GetSize().y,tuple(q.GetLayerSet().Seq()))for q in f.Pads()}
for r,f in af.items():
 g=bf[r];assert f.m_Uuid.AsString()==g.m_Uuid.AsString()and contract(f)==contract(g)and f.GetPosition()==g.GetPosition()and f.GetOrientationDegrees()==g.GetOrientationDegrees()and f.GetLayer()==g.GetLayer()and f.GetFPID().GetUniStringLibId()==g.GetFPID().GetUniStringLibId()and{q.GetName():q.GetText()for q in f.GetFields()}=={q.GetName():q.GetText()for q in g.GetFields()}
def config(f):
 d=json.loads(f.read_text());d.get('meta',{}).pop('filename',None);return d
assert config(source.with_suffix('.kicad_pro'))==config(target.with_suffix('.kicad_pro'));assert source.with_suffix('.kicad_dru').read_text().replace('rehber-v48-core-cluster','rehber-v49-core-power')==target.with_suffix('.kicad_dru').read_text()
route=json.loads((O/'routing-check.json').read_text());old=copper(a);new=copper(b);ids=set(route['new_copper_UUIDs']);assert len(old)==512 and len(ids)==33 and len(new)==545 and set(new)-set(old)==ids and all(new[k]==v for k,v in old.items());drc=json.loads((O/'native-all-tracks.json').read_text());sdrc=json.loads((S/'native-all-tracks.json').read_text());key=lambda q:(q['type'],tuple(sorted(i['uuid']for i in q['items'])));assert{key(q)for q in drc['violations']}=={key(q)for q in sdrc['violations']}and not drc['schematic_parity'];assert not[q for q in drc['violations']if any(i['uuid']in ids for i in q['items'])]
def nodes(f):return{(q.get('ref'),q.get('pin')):(n.get('name'),q.get('pinfunction'),q.get('pintype'))for n in E.parse(f).getroot().findall('./nets/net')for q in n.findall('node')}
assert nodes(S/'host/netlist.xml')==nodes(H/'netlist.xml')
def comps(f):return{q.get('ref'):(q.findtext('value'),q.findtext('footprint'),q.findtext('datasheet'),{v.get('name'):v.text or''for v in q.findall('./fields/field')})for q in E.parse(f).getroot().findall('./components/comp')}
assert comps(S/'host/netlist.xml')==comps(H/'netlist.xml');e=json.loads((H/'erc.json').read_text());ev=e.get('violations',[])+[v for s in e.get('sheets',[])for v in s.get('violations',[])];assert len(ev)==4 and not[q for q in ev if q['severity']=='error']
pre=uuid_groups(a);post=uuid_groups(b);assert all(any(set(g)<=set(h)for h in post[n])for n,groups in pre.items()for g in groups)
xy=lambda v:(p.ToMM(v.x)-100,p.ToMM(v.y)-100);layers=[p.F_Cu,p.In1_Cu,p.In2_Cu,p.B_Cu];tracks=list(b.GetTracks());pads=[q for f in b.GetFootprints()for q in f.Pads()]
def disk(c,r):return Point(c).buffer(r/math.cos(math.pi/256),resolution=64) # circumscribed polygon contains actual circle

def shape(q,l):
 if isinstance(q,p.PAD):
  if q.GetShape()==p.PAD_SHAPE_CIRCLE:return disk(xy(q.GetPosition()),p.ToMM(q.GetSize().x)/2)
  z=q.GetBoundingBox();return box(p.ToMM(z.GetLeft())-100,p.ToMM(z.GetTop())-100,p.ToMM(z.GetRight())-100,p.ToMM(z.GetBottom())-100)
 if isinstance(q,p.PCB_VIA):return disk(xy(q.GetPosition()),p.ToMM(q.GetWidth(l))/2)
 r=p.ToMM(q.GetWidth())/2/math.cos(math.pi/256);return LineString([xy(q.GetStart()),xy(q.GetEnd())]).buffer(r,resolution=64)
clear=[];hole=[];keep=[];holebody=[];holepaste=[];oldcourts=[]
for f in b.GetFootprints():
 if f.GetReference()in{'U201',*[r for r in bf if r in['C202','C211']or r.startswith('C11')]}:continue
 gs=[q.GetBoundingBox()for q in f.GraphicalItems()if q.GetLayer()==(p.F_CrtYd if f.GetLayer()==p.F_Cu else p.B_CrtYd)]
 if gs:oldcourts.append((f.GetReference(),f.GetLayer(),box(min(p.ToMM(q.GetLeft())-100 for q in gs),min(p.ToMM(q.GetTop())-100 for q in gs),max(p.ToMM(q.GetRight())-100 for q in gs),max(p.ToMM(q.GetBottom())-100 for q in gs))))
# Manufacturer max MCU body (DS13737Rev10 Table157) plus0.05mm XY placement
# margin, rather than treating the pick-and-place courtyard as physical silicon.
body=json.loads((S/'mechanical-check.json').read_text())['parts'];m=bf['U201'];cx,cy=xy(m.GetPosition());body=[q for q in body if q['ref']!='U201']+[{'ref':'U201','side':'B','lo':[cx-4.21/2-.05,cy-3.97/2-.05,1.27],'hi':[cx+4.21/2+.05,cy+3.97/2+.05,2.04]}]
for t in tracks:
 if t.m_Uuid.AsString()not in ids:continue
 for l in layers:
  if not t.IsOnLayer(l):continue
  foreign=unary_union([shape(q,l)for q in[*pads,*tracks]if q.IsOnLayer(l)and q.GetNetname()!=t.GetNetname()]);d=shape(t,l).distance(foreign);assert d>=.19999,(t.GetNetname(),l,d);clear.append(d)
 for owner,zs in[('BOARD',b.Zones())]+[(f.GetReference(),f.Zones())for f in b.GetFootprints()]:
  for z in zs:
   if not z.GetIsRuleArea()or not(z.GetDoNotAllowVias()if isinstance(t,p.PCB_VIA)else z.GetDoNotAllowTracks()):continue
   for l in layers:
    if not(t.IsOnLayer(l)and z.IsOnLayer(l)):continue
    for k in range(z.Outline().OutlineCount()):
     r=z.Outline().COutline(k);q=Polygon([xy(r.CPoint(i))for i in range(r.PointCount())]);d=shape(t,l).distance(q);assert d>=.19999,(owner,d);keep.append(d)
 if not isinstance(t,p.PCB_VIA):continue
 for v in tracks:
  if isinstance(v,p.PCB_VIA)and v.m_Uuid.AsString()!=t.m_Uuid.AsString()and any(t.IsOnLayer(l)and v.IsOnLayer(l)for l in layers):d=math.dist(xy(t.GetPosition()),xy(v.GetPosition()))-(p.ToMM(t.GetDrillValue())+p.ToMM(v.GetDrillValue()))/2;assert d>=.24999,d;hole.append(d)
 for side,l,paste in[('F',p.F_Cu,p.F_Paste),('B',p.B_Cu,p.B_Paste)]:
  if not t.IsOnLayer(l):continue
  g=shape(t,l)
  for q in body:
   if q['side']==side:
    d=g.distance(box(q['lo'][0],q['lo'][1],q['hi'][0],q['hi'][1]));assert d>=.19999,(q['ref'],xy(t.GetPosition()),d);holebody.append(d)
  for r,ll,c in oldcourts:
   if ll==l:assert not g.intersects(c),(r,xy(t.GetPosition()))
  for q in pads:
   if q.IsOnLayer(paste):d=g.distance(shape(q,l));assert d>=.19999,('paste',q.GetParentFootprint().GetReference(),xy(t.GetPosition()),d);holepaste.append(d)
named=named_groups(b)
def together(gs,net,refs):return any(set(refs)<=set(g)for g in gs[net])
assert together(named,'MCU_VDD11',['U201.A17','U201.K2','C1111.1','C1112.1','C1113.1','C1114.1']);assert together(named,'GND',['C1111.2','C1112.2','C1113.2','C1114.2','U901.105'])
# Route-centerline graph. Vertical via length is explicitly omitted; this is
# not a parasitic or regulator-stability model. Long detours remain visible.
adj=collections.defaultdict(list)
def edge(u,v,w):adj[u].append((v,w));adj[v].append((u,w))
def node(l,v):return(l,round(v.x/1000),round(v.y/1000))
for t in tracks:
 if t.GetNetname()!='MCU_VDD11':continue
 if isinstance(t,p.PCB_VIA):
  ns=[node(l,t.GetPosition())for l in layers if t.IsOnLayer(l)]
  for u,v in zip(ns,ns[1:]):edge(u,v,0)
 else:edge(node(t.GetLayer(),t.GetStart()),node(t.GetLayer(),t.GetEnd()),math.dist(xy(t.GetStart()),xy(t.GetEnd())))
def pnode(r,n):
 q=next(q for q in bf[r].Pads()if q.GetNumber()==n);return node(next(l for l in layers if q.IsOnLayer(l)),q.GetPosition())
def distance(u,v):
 dist={u:0};todo=[(0,u)]
 while todo:
  d,q=heapq.heappop(todo)
  if q==v:return d
  if d>dist[q]:continue
  for z,w in adj[q]:
   if d+w<dist.get(z,float('inf')):dist[z]=d+w;heapq.heappush(todo,(d+w,z))
 raise AssertionError('No centerline path')
lengths=[{'ball':ball,'capacitor':cap,'planar_route_centerline_mm_via_length_omitted':distance(pnode('U201',ball),pnode(cap,'1'))}for ball in['A17','K2']for cap in['C1111','C1112','C1113','C1114']]
# A real missing-feed fault and a wrong-layer GND return, with refill.
feed=next(u for u,s in zip(route['new_copper_UUIDs'],route['new_geometry_specs'])if s[0]=='track'and s[1]=='MCU_VDD11'and s[2]==p.B_Cu and list(xy(next(q for q in bf['U201'].Pads()if q.GetNumber()=='A17').GetPosition()))in s[3]);D=O/'faults';D.mkdir(exist_ok=True);faults=[]
f=D/'A17-feed-open.kicad_pcb';f.write_text(erase_copper(target.read_text(),{feed}));bad=p.LoadBoard(str(f));p.ZONE_FILLER(bad).Fill(bad.Zones());gs=named_groups(bad);assert not together(gs,'MCU_VDD11',['U201.A17','C1111.1']);p.SaveBoard(str(f),bad);faults.append({'fault':'A17 feed removed','split_detected':True,'native_ratsnest':bad.GetConnectivity().GetUnconnectedCount(False),'board_sha256':sha(f)})
f=D/'ground-wrong-layer.kicad_pcb';bad=p.LoadBoard(str(target));v=next(t for t in bad.GetTracks()if isinstance(t,p.PCB_VIA)and t.GetNetname()=='GND'and math.dist(xy(t.GetPosition()),(36.1,18.1))<1e-6);v.SetViaType(p.VIATYPE_MICROVIA);v.SetLayerPair(p.In2_Cu,p.B_Cu);v.SetDrill(p.FromMM(.1))
for l in layers:v.SetWidth(l,p.FromMM(.3))
p.ZONE_FILLER(bad).Fill(bad.Zones());gs=named_groups(bad);assert not together(gs,'GND',['C1113.2','U901.105']);p.SaveBoard(str(f),bad);faults.append({'fault':'C1113 return through replaced by B-In2 laser only','split_detected':True,'native_ratsnest':bad.GetConnectivity().GetUnconnectedCount(False),'board_sha256':sha(f)})
report={'status':'PASS_LOCAL_VDD11_GROUND_CONNECTIVITY_AND_FAULTS_HDI_AND_PDN_NOT_QUALIFIED','native_refs_pads_copper':[284,1444,545],'unchanged_source_copper':512,'new_tracks_vias':[sum(not isinstance(t,p.PCB_VIA)and t.m_Uuid.AsString()in ids for t in tracks),sum(isinstance(t,p.PCB_VIA)and t.m_Uuid.AsString()in ids for t in tracks)],'all_footprint_poses_fields_and_pad_contracts_unchanged':True,'all_old_physical_pad_UUID_groups_NO_splits':True,'new_copper_all_track_DRC':0,'all334_original_DRC_signatures_unchanged':True,'ERC_errors_warnings':[0,4],'schematic_parity':0,'native_whole_DRC_ratsnest':[334,b.GetConnectivity().GetUnconnectedCount(False)],'min_new_foreign_copper_clearance_mm':min(clear),'min_hole_gap_mm':min(hole),'min_track_via_keepout_gap_mm':min(keep),'min_via_annulus_to_selected17_max_body_with_XYmargin_mm':min(holebody),'min_via_annulus_to_paste_mm':min(holepaste),'all_new_annuli_avoid_other_component_courtyards':True,'route_centerline_lengths':lengths,'centerline_graph_endpoint_quantum_um':1,'new_buried_core_vias':3,'faults':faults,'PDN_final_acceptance':False,'PDN_hold_reason':'Local buried-core transitions replace the long shared-hub detour. Manufacturer stack/buried-via process, loop impedance, effective capacitance and actual regulator stability remain unqualified.','HDI_effectiveC_ESR_loop_impedance_and_real_regulator_stability_NOT_qualified':True,'MCU_3V3_other_GND_NRST_REQ_PG_and_other_signals_NOT_finished':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):sha(f)for f in[Path(__file__),R/'scripts/common/core_power_graph_v49.py',R/'scripts/common/power_host_native_utils.py',R/'scripts/hardware/check_power_blade_native.py',source,target,source.with_suffix('.kicad_pro'),target.with_suffix('.kicad_pro'),source.with_suffix('.kicad_dru'),target.with_suffix('.kicad_dru'),O/'routing-check.json',O/'native-all-tracks.json',S/'native-all-tracks.json',S/'mechanical-check.json',S/'host/netlist.xml',H/'netlist.xml',H/'erc.json',*D.glob('*.kicad_pcb')]}};(O/'native-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k not in['source_sha256']},indent=2))
