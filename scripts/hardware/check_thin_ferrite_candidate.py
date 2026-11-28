import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent exact copper, native pose/pad, XML and DRC check for MPN assignment."""
from pathlib import Path
import os,json,collections,xml.etree.ElementTree as E,math
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/check-ferrite-'+k.lower())
import pcbnew as p
from kicad_sexpr import parse,child,children
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/ferrite-floor-candidate';O=R/'hardware/v10/research/thin-ferrite-candidate'
assert not (O/'review-manifest.json').exists()
old=S/'rehber-v36-ferrite-floor.kicad_pcb';new=O/'rehber-v37-thin-ferrite.kicad_pcb'
spec=json.loads((O/'build-check.json').read_text());changed={spec['FB901_footprint_UUID']}
a,b=parse(old.read_text()),parse(new.read_text())
def uid(q):
    v=children(q,'uuid')if isinstance(q,list)else[];return v[0][1]if v else None
assert [q for q in a if uid(q)not in changed]==[q for q in b if uid(q)not in changed]
A=p.LoadBoard(str(old));B=p.LoadBoard(str(new));AA={f.GetReference():f for f in A.GetFootprints()};BB={f.GetReference():f for f in B.GetFootprints()}
assert len(BB)==297 and AA.keys()==BB.keys()
for ref in AA:
    f,g=AA[ref],BB[ref]
    assert (tuple(f.GetPosition()),f.GetOrientationDegrees(),f.GetLayer())==(tuple(g.GetPosition()),g.GetOrientationDegrees(),g.GetLayer())
    assert g.GetValue()==('26R@100MHz 6A 7mR'if ref=='FB901'else f.GetValue())
    pa={q.m_Uuid.AsString():q for q in f.Pads()};pb={q.m_Uuid.AsString():q for q in g.Pads()};assert pa.keys()==pb.keys()
    for u,q in pa.items():
        v=pb[u]
        def padtuple(w):return (w.GetNumber(),w.GetNetCode(),w.GetNetname(),w.GetPinFunction(),w.GetPinType(),tuple(w.GetPosition()),tuple(w.GetSize()),w.GetShape(),w.GetOrientationDegrees(),tuple(w.GetDrillSize()),w.GetAttribute())
        assert padtuple(q)==padtuple(v),(ref,q.GetNumber())
def xml(path):
    d=E.parse(path).getroot()
    return {q.get('ref'):q for q in d.findall('./components/comp')},{(q.get('ref'),q.get('pin')):(n.get('name'),q.get('pinfunction'),q.get('pintype'))for n in d.findall('./nets/net')for q in n.findall('node')}
x,nx=xml(S/'netlist.xml');y,ny=xml(O/'netlist.xml');assert nx==ny and x.keys()==y.keys()
for ref in x:
    assert y[ref].findtext('value')==('26R@100MHz 6A 7mR'if ref=='FB901'else x[ref].findtext('value'))
    assert x[ref].findtext('footprint')==y[ref].findtext('footprint')
    fx={q.get('name'):q.text or''for q in x[ref].findall('./fields/field')};fy={q.get('name'):q.text or''for q in y[ref].findall('./fields/field')}
    if ref=='FB901':fx.update({'MPN':spec['FB901_MPN'],'Manufacturer':'Murata','Datasheet':spec['reference_specification']})
    assert fx==fy,ref
    if ref!='FB901':assert x[ref].findtext('datasheet')==y[ref].findtext('datasheet')
    else:assert y[ref].findtext('datasheet')==spec['reference_specification']
f=BB['FB901']
assert f.GetFieldByName('MPN').GetText()==spec['FB901_MPN']
assert f.GetFieldByName('Manufacturer').GetText()=='Murata'
assert f.GetFieldByName('Datasheet').GetText()==spec['reference_specification']
for ref,fields in spec['PCB_metadata_reconciled_to_schematic'].items():
    for key,value in fields.items():assert BB[ref].GetFieldByName(key).GetText()==value,(ref,key)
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

D=json.loads((O/'drc.json').read_text());P=json.loads((S/'drc.json').read_text())
key=lambda q:(q['type'],tuple(sorted(v['uuid']for v in q.get('items',[]))))
assert collections.Counter(key(q)for q in D['violations'])==collections.Counter(key(q)for q in P['violations'])
assert not D['schematic_parity']
er=json.loads((O/'erc.json').read_text());viol=[q for s in er['sheets']for q in s.get('violations',[])]
assert len(viol)==4 and all(q['severity']=='warning'and q['type']=='global_label_dangling'for q in viol)
cn.RecalculateRatsnest();unrouted=cn.GetUnconnectedCount(False);assert unrouted==729
assert len(checks)==15 and len(returns)==10
report={'status':'PASS_FB901_MPN_FIELDS_ALL_COPPER_POSES_PADS_AND_NETS_PRESERVED',
        'main_refs':297,'main_health_camera_total_refs':407,'XML_pin_nodes':len(ny),
        'all_other296_footprint_blocks_and_all_copper_zone_blocks_identical':True,
        'all297_poses_pad_UUIDs_geometry_net_memberships_and_other_values_preserved':True,
        'FB901_identity_assigned_and4_capacitor_PCB_metadata_reconciled_to_schematic':True,
        'FB901_native_center_body_mm':[p.ToMM(v)-100 for v in f.GetPosition()],
        'FB901_native_orientation_deg':f.GetOrientationDegrees(),
        'FB901_candidate_MPN':spec['FB901_MPN'],'all_XML_pin_nodes_preserved_only_FB901_value_and_identity_changed':True,
        'signal_checks':checks,'ground_return_checks':returns,
        'copper_track_via_items':len(tracks),'DRC_violations':len(D['violations']),
        'DRC_pair_multiset_identical':True,'new_DRC_pair_types':0,
        'ERC_errors':0,'ERC_warnings':4,'schematic_parity_issues':0,'unrouted_edges':unrouted,
        'effective_capacitance_PI_footprint_mount_current_case_strength_and_fullfit_NOT_qualified':True,
        'physical_test':False,'goal_complete':False}
(O/'native-check.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'])


