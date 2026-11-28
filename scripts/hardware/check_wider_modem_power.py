import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Exact source invariants plus native connectivity, DRC and future-cut checks."""
from pathlib import Path
import os,json,collections,xml.etree.ElementTree as E,math,re
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/check-wide-power-'+k.lower())
import pcbnew as p
from shapely.geometry import Polygon,LineString
from kicad_sexpr import parse,child,children
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/thin-ferrite-candidate';O=R/'hardware/v10/research/wider-modem-power'
assert not(O/'review-manifest.json').exists()
old=S/'rehber-v37-thin-ferrite.kicad_pcb';new=O/'rehber-v38-wider-modem-power.kicad_pcb'
spec=json.loads((O/'build-check.json').read_text());changed={q['uuid']for q in spec['changed_tracks']};zones=set(spec['refilled_source_zone_UUIDs'])
a,b=parse(old.read_text()),parse(new.read_text())
def uid(q):
 v=children(q,'uuid')if isinstance(q,list)else[];return v[0][1]if v else None
assert [q for q in a if uid(q)not in changed|zones]==[q for q in b if uid(q)not in changed|zones]
oldobj={uid(q):q for q in a if uid(q)};newobj={uid(q):q for q in b if uid(q)}
for u in changed:
 assert oldobj[u][0]==newobj[u][0]=='segment'
 assert [q for q in oldobj[u]if not(isinstance(q,list)and q[0]=='width')]==[q for q in newobj[u]if not(isinstance(q,list)and q[0]=='width')]
 assert float(child(newobj[u],'width')[1])>float(child(oldobj[u],'width')[1])
stripfill=lambda q:[v for v in q if not(isinstance(v,list)and v[0]in ['filled_polygon','fill_segments'])]
assert all(stripfill(oldobj[u])==stripfill(newobj[u])for u in zones)
def xml(path):
 d=E.parse(path).getroot()
 return {q.get('ref'):q for q in d.findall('./components/comp')},{(q.get('ref'),q.get('pin')):(n.get('name'),q.get('pinfunction'),q.get('pintype'))for n in d.findall('./nets/net')for q in n.findall('node')}
x,nx=xml(S/'netlist.xml');y,ny=xml(O/'netlist.xml');assert nx==ny and x.keys()==y.keys()
for ref in x:
 for tag in ['value','footprint','datasheet','fields']:
  v,w=x[ref].find(tag),y[ref].find(tag)
  assert(E.tostring(v)if v is not None else None)==(E.tostring(w)if w is not None else None),(ref,tag)
A=p.LoadBoard(str(old));B=p.LoadBoard(str(new));AA={f.GetReference():f for f in A.GetFootprints()};BB={f.GetReference():f for f in B.GetFootprints()}
assert len(BB)==297 and AA.keys()==BB.keys()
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

assert len(tracks)==len(oldtracks)==794 and tracks.keys()==oldtracks.keys()
cut=R/'mechanical/v26-lowered-main/lowered_main.scad';ct=cut.read_text().split('module main26(){',1)[1].split('module uncut26(){',1)[0]
polys=[Polygon(json.loads(s))for s in re.findall(r'polygon\((\[\[.*?\]\])\);',ct)];outline=polys[0]
for h in polys[1:]:outline=outline.difference(h)
gaps=[]
for u in changed:
 q=tracks[u];line=LineString([(p.ToMM(v.x)-100,p.ToMM(v.y)-100)for v in [q.GetStart(),q.GetEnd()]])
 gap=line.distance(outline.boundary)-p.ToMM(q.GetWidth())/2
 assert outline.covers(line)and gap>=.5-1e-8,(u,gap)
 gaps.append(gap)
D=json.loads((O/'drc.json').read_text());P=json.loads((S/'drc.json').read_text())
key=lambda q:(q['type'],tuple(sorted(v['uuid']for v in q.get('items',[]))))
assert collections.Counter(key(q)for q in D['violations'])==collections.Counter(key(q)for q in P['violations'])
assert not D['schematic_parity']
er=json.loads((O/'erc.json').read_text());viol=[q for s in er['sheets']for q in s.get('violations',[])]
assert len(viol)==4 and all(q['severity']=='warning'and q['type']=='global_label_dangling'for q in viol)
cn.RecalculateRatsnest();unrouted=cn.GetUnconnectedCount(False);assert unrouted<=729
assert len(checks)==15 and len(returns)==10
report={'status':'PASS_SELECTED_WIDTH_INCREASES_FOOTPRINTS_PATHS_RETURNS_AND_DRC',
 'main_refs':297,'main_health_camera_total_refs':407,'XML_pin_nodes':len(ny),
 'all297_footprint_blocks_poses_and_metadata_unchanged':True,'all_XML_pin_nodes_values_and_component_fields_unchanged':True,
 'all794_copper_item_UUIDs_centerlines_via_geometry_and_nets_preserved':True,
 'only_selected_track_widths_and_zone_fills_changed':True,'source_zone_outlines_and_rules_preserved':True,
 'widened_tracks':len(changed),'kept_selected_tracks':len(spec['selected_tracks_kept_at_source_width_UUIDs']),
 'widened_track_proposed_cut_min_clearance_mm':min(gaps),'native_Edge_Cuts_NOT_changed':True,
 'signal_checks':checks,'ground_return_checks':returns,
 'DRC_violations':len(D['violations']),'DRC_pair_multiset_identical':True,'new_DRC_pair_types':0,
 'ERC_errors':0,'ERC_warnings':4,'schematic_parity_issues':0,'unrouted_edges':unrouted,
 'PDN_AC_return_current_thermal_fullfit_and_manufacturing_NOT_qualified':True,
 'physical_test':False,'goal_complete':False}
(O/'native-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:report[k]for k in ['status','widened_tracks','DRC_violations','unrouted_edges']}))


