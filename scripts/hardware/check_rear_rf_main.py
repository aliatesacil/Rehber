import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import os,json,hashlib,collections,xml.etree.ElementTree as E,math
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/rehber-rear-check-'+k.lower())
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
import pcbnew as p
from shapely.geometry import Polygon,box
from kicad_sexpr import parse,children,child
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/four-layer-thin-main';O=R/'hardware/v10/research/rear-rf-main';assert not(O/'review-manifest.json').exists();sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();spec=json.loads((O/'build-check.json').read_text());old=S/'rehber-v30-four-layer-main.kicad_pcb';new=O/'rehber-v31-rear-rf-main.kicad_pcb';a=parse(old.read_text());b=parse(new.read_text());moved=set(spec['changed_footprint_UUIDs'])|set(spec['moved_thermal_through_via_UUIDs'])|set(spec['moved_GND_zone_UUIDs']);removed=set(spec['obsolete_incident_tracks_removed_UUIDs'])
def idof(q):
 v=children(q,'uuid') if isinstance(q,list) else [];return v[0][1] if v else None
assert [q for q in a if idof(q) not in moved|removed]==[q for q in b if idof(q) not in moved|removed]
fa={idof(q):q for q in children(a,'footprint')};fb={idof(q):q for q in children(b,'footprint')};assert len(fa)==len(fb)==295 and fa.keys()==fb.keys();assert sum(fa[u]!=fb[u] for u in fa)==12
A=p.LoadBoard(str(old));B=p.LoadBoard(str(new));assert B.GetCopperLayerCount()==4 and B.GetDesignSettings().GetBoardThickness()==400000
AA={f.GetReference():f for f in A.GetFootprints()};BB={f.GetReference():f for f in B.GetFootprints()};assert AA.keys()==BB.keys()
for ref in AA:
 x,y=AA[ref],BB[ref];assert x.GetValue()==y.GetValue() and x.GetFPID().GetLibNickname()==y.GetFPID().GetLibNickname() and x.GetFPID().GetLibItemName()==y.GetFPID().GetLibItemName()
 pa={q.m_Uuid.AsString():q for q in x.Pads()};pb={q.m_Uuid.AsString():q for q in y.Pads()};assert pa.keys()==pb.keys()
 for u,q in pa.items():assert (q.GetNumber(),q.GetNetname(),q.GetShape(),q.GetSize())==(pb[u].GetNumber(),pb[u].GetNetname(),pb[u].GetShape(),pb[u].GetSize())
assert BB['U901'].GetLayer()==p.B_Cu and BB['U901'].GetOrientationDegrees()==0
# Independent reflection/quarter-turn coordinates for ALL226 RF pads and36vias.
def expected(pos):return (p.FromMM(132)-(pos.y-p.FromMM(111.046)),p.FromMM(111.5)-(pos.x-p.FromMM(130.151)))
padsold={q.m_Uuid.AsString():q for q in AA['U901'].Pads()};padsnew={q.m_Uuid.AsString():q for q in BB['U901'].Pads()}
for u,q in padsold.items():assert tuple(padsnew[u].GetPosition())==expected(q.GetPosition())
TA={q.m_Uuid.AsString():q for q in A.GetTracks()};TB={q.m_Uuid.AsString():q for q in B.GetTracks()};assert TA.keys()-removed==TB.keys()
for u in spec['moved_thermal_through_via_UUIDs']:
 assert tuple(TB[u].GetPosition())==expected(TA[u].GetPosition());assert TB[u].GetNetname()=='GND' and TB[u].GetViaType()==p.VIATYPE_THROUGH and TB[u].TopLayer()==p.F_Cu and TB[u].BottomLayer()==p.B_Cu
A.BuildConnectivity();B.BuildConnectivity();CA,CB=A.GetConnectivity(),B.GetConnectivity()
for u,q in padsold.items():assert sorted(t.m_Uuid.AsString() for t in CA.GetConnectedTracks(q))==sorted(t.m_Uuid.AsString() for t in CB.GetConnectedTracks(padsnew[u]))
# Every pad/track direct neighbour stays unchanged, not just thermal subset.
def neighbours(board,cn):return {q.m_Uuid.AsString():{'pads':sorted(v.m_Uuid.AsString() for v in cn.GetConnectedPads(q)),'tracks':sorted(v.m_Uuid.AsString() for v in cn.GetConnectedTracks(q))} for q in [v for f in board.GetFootprints() for v in f.Pads()]+list(board.GetTracks())}
NA,NB=neighbours(A,CA),neighbours(B,CB);neighbour_changes={u:{'before':NA[u],'after':NB[u]} for u in NA if NA[u]!=NB[u]}
allitems={q.m_Uuid.AsString():q for q in [v for f in B.GetFootprints() for v in f.Pads()]+list(B.GetTracks())}
assert len(neighbour_changes)==6 and all(allitems[u].GetNetname()=='GND' for u in neighbour_changes)
for u,v in neighbour_changes.items():
 assert v['before']['pads']==v['after']['pads']
 assert all(allitems[t].GetNetname()=='GND' for t in set(v['before']['tracks'])|set(v['after']['tracks']))
za={idof(q):q for q in children(a,'zone')};zb={idof(q):q for q in children(b,'zone')}
def xys(q):
 if not isinstance(q,list):return []
 if q and q[0]=='xy':return [(round(float(q[1])*1e6),round(float(q[2])*1e6))]
 return [p for v in q for p in xys(v)]
for u in spec['moved_GND_zone_UUIDs']:
 assert collections.Counter((132000000-(y-111046000),111500000-(x-130151000)) for x,y in xys(za[u]))==collections.Counter(xys(zb[u]))
 assert child(zb[u],'layer')[1]==child(za[u],'layer')[1]
# XML graph and all part fields are preserved despite project path/date metadata.
def graph(path):
 doc=E.parse(path).getroot();return {c.get('ref'):{t:E.tostring(c.find(t)) if c.find(t) is not None else None for t in ['value','fields','footprint','datasheet']} for c in doc.findall('./components/comp')},{(q.get('ref'),q.get('pin')):(n.get('name'),q.get('pinfunction'),q.get('pintype')) for n in doc.findall('./nets/net') for q in n.findall('node')}
assert graph(S/'netlist.xml')==graph(O/'netlist.xml')
# All native pad nets match source rather than overwriting inherited metadata.
for ref in BB:
 for q in BB[ref].Pads():
  oldpad=next(v for v in AA[ref].Pads() if v.m_Uuid.AsString()==q.m_Uuid.AsString());assert q.GetNetCode()==oldpad.GetNetCode()
# Geometric placement check includes courtyard stroke and every other same-face part.
def rect(f):
 layer=p.B_CrtYd if f.GetLayer()==p.B_Cu else p.F_CrtYd;qs=[q.GetBoundingBox() for q in f.GraphicalItems() if q.GetLayer()==layer];return box(min(p.ToMM(q.GetX()) for q in qs)-100,min(p.ToMM(q.GetY()) for q in qs)-100,max(p.ToMM(q.GetRight()) for q in qs)-100,max(p.ToMM(q.GetBottom()) for q in qs)-100)
parent=json.loads((R/'hardware/v10/research/health-host-main/native-check.json').read_text());outline=Polygon(parent['native_board_outline_unchanged_body_XY_mm']);servo=box(23.8,3.6,45,18.6);newrects=[]
for ref in ['U901',*spec['eleven_F_placements_body_mm_deg']]:
 f=BB[ref];r=rect(f);assert outline.buffer(-.6).covers(r),ref
 if ref=='U901':assert box(25,5,39,18).covers(r)
 else:assert f.GetLayer()==p.F_Cu and box(23.8,18.8,44.4,24.8).buffer(1e-6).covers(r) and r.distance(servo)>=.1
 distances=[r.distance(rect(other)) for other in BB.values() if other.GetReference()!=ref and other.GetLayer()==f.GetLayer()];assert min(distances)>=.1-2e-6,(ref,min(distances));newrects.append({'ref':ref,'face':'B' if f.GetLayer()==p.B_Cu else 'F','courtyard_body_XY_mm':list(r.bounds),'nearest_same_face_courtyard_gap_mm':min(distances)})
hall=[box(x-1.15,19.25,x+1.15,21.55)for x in [32.75,37.25]]+[box(x-.7,19.7,x+.7,21.1)for x in [30.5,39.5]]
for row in newrects:
 if row['face']=='F':assert box(*row['courtyard_body_XY_mm']).distance(box(24.85,23.35,32.05,25.0))>=.1-2e-6,row['ref']
 if row['face']=='F':assert min(box(*row['courtyard_body_XY_mm']).distance(v) for v in hall)>=.1-2e-6,row['ref']
def pad(ref,num):return next(q for q in BB[ref].Pads()if q.GetNumber()==num)
local=[]
for ref,pin,u,pin_u,limit in [('C13','1','U3','1',4.),('C18','1','U3','6',4.),('C14','1','U3','7',5.),('R12','1','U3','8',6.),('R11','1','U3','5',6.),('R502','1','Q501','1',4.)]:
 x,y=pad(ref,pin).GetPosition(),pad(u,pin_u).GetPosition();distance=p.ToMM(abs(x.x-y.x)+abs(x.y-y.y));assert distance<=limit,(ref,distance);local.append({'ref':ref,'pin':pin,'target':u,'target_pin':pin_u,'pin_L1_mm':distance,'project_limit_mm':limit,'trace_length_or_power_integrity_qualified':False})
# Compare DRC violation item UUID multisets: no newly introduced pair/type allowed.
dr=json.loads((O/'drc.json').read_text());oldr=json.loads((S/'drc.json').read_text());key=lambda q:(q['type'],tuple(sorted(v['uuid'] for v in q.get('items',[]))));oldcount=collections.Counter(key(q) for q in oldr['violations']);newcount=collections.Counter(key(q) for q in dr['violations']);assert not newcount-oldcount and not dr['schematic_parity']
er=json.loads((O/'erc.json').read_text());viol=[q for s in er['sheets'] for q in s.get('violations',[])];assert len(viol)==4 and all(q['severity']=='warning' and q['type']=='global_label_dangling' for q in viol)
CB.RecalculateRatsnest();unrouted=CB.GetUnconnectedCount(False);assert unrouted==750
sources=[Path(__file__),O/'build-check.json',old,S/'netlist.xml',S/'drc.json',R/'scripts/common/kicad_sexpr.py',R/'hardware/v10/research/health-host-main/native-check.json',R/'mechanical/v22-input-feedback/rehber_input_feedback.scad']
report={'status':'PASS_NATIVE_REAR_RF_AND11_F_RELOCATIONS_WITH_NO_NEW_DRC_PAIRS','refs':295,'XML_pin_nodes':len(graph(O/'netlist.xml')[1]),'native_RF_pads_affine_checked':len(padsold),'native_pad_track_neighbour_items_compared':len(NA),'native_pad_track_neighbour_items_unchanged':len(NA)-len(neighbour_changes),'six_GND_track_neighbour_changes':neighbour_changes,'global_filled_zone_connectivity_or_return_current_NOT_proven':True,'all_other283_footprint_blocks_and_unmodified_objects_equal':True,'all_pad_UUIDs_sizes_shapes_numbers_netnames_and_net_codes_preserved':True,'all295_part_values_fields_footprints_and_XML_graph_preserved':True,'thermal36_through_vias_follow_RF_pads':True,'local_two_ground_zones_follow_RF_inner_layers_retained':True,'obsolete_signal_tracks_removed_count':len(removed),'new_signal_routing_not_done':True,'native_filled_zone_RF_impedance_strength_not_qualified':True,'copper_layers':4,'thickness_mm':.4,'ERC_errors':0,'ERC_warnings':4,'DRC_violations':len(dr['violations']),'DRC_new_pair_type_multiset_count':sum((newcount-oldcount).values()),'DRC_old_pair_type_multiset_resolved_count':sum((oldcount-newcount).values()),'unrouted_edges':unrouted,'current_changed12_geometry':newrects,'Hall_reservations_kept':True,'local_pin_L1_project_checks':local,'component_heights_and_complete_body_fit_not_verified':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(q.relative_to(R)):sha(q) for q in sources}}
(O/'native-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:report[k] for k in ['status','native_RF_pads_affine_checked','native_pad_track_neighbour_items_unchanged','DRC_violations','DRC_new_pair_type_multiset_count','unrouted_edges']}))
