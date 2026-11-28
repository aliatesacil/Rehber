import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Audit native area activation, original objects and half-degree sweep coverage."""
from pathlib import Path
import os,json,hashlib,math,collections,xml.etree.ElementTree as E
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/check-camera-reserve-'+k.lower())
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
import pcbnew as p
from shapely.geometry import Polygon,box,shape,MultiPoint
from shapely.ops import unary_union
from kicad_sexpr import parse,children,child
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/wider-modem-power';O=R/'hardware/v10/research/main-camera-reservation';assert not(O/'review-manifest.json').exists();sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
spec=json.loads((O/'build-check.json').read_text());old=S/'rehber-v38-wider-modem-power.kicad_pcb';new=O/'rehber-v39-camera-motion-reservation.kicad_pcb';a=parse(old.read_text());b=parse(new.read_text());uid=spec['new_rule_area_uuid'];rule=next(q for q in children(b,'zone')if child(q,'uuid')[1]==uid);assert [q for q in b if q is not rule]==a
B=p.LoadBoard(str(new));zones=[q for q in B.Zones()if q.m_Uuid.AsString()==uid];assert len(zones)==1;z=zones[0];assert z.GetIsRuleArea()
assert all(getattr(z,m)()for m in ['GetDoNotAllowTracks','GetDoNotAllowVias','GetDoNotAllowPads','GetDoNotAllowFootprints','GetDoNotAllowCopperPour'])
assert [B.GetLayerName(n)for n in [p.F_Cu,p.In1_Cu,p.In2_Cu,p.B_Cu]if z.IsOnLayer(n)]==spec['native_rule_layers']
poly=child(child(rule,'polygon'),'pts');native=Polygon([(float(q[1])-100,float(q[2])-100)for q in children(poly,'xy')]);main=shape(spec['native_main_outline_XY_mm']);assert native.symmetric_difference(shape(spec['native_reservation_XY_mm'])).area<1e-9
# Independent per-pose rectangle clipping, read back from the actual native zone.
# This audits serialization, axes, PCB translation and reservation coverage. The
# analytic sag bound in the builder, not finite sampling, supplies interval cover.
def clip(points,bound,lower):
 out=[]
 for P,Q in zip(points,points[1:]+points[:1]):
  inp=P[1]>=bound if lower else P[1]<=bound;inq=Q[1]>=bound if lower else Q[1]<=bound
  if inp:out.append(P)
  if inp!=inq:
   t=(bound-P[1])/(Q[1]-P[1]);out.append((P[0]+t*(Q[0]-P[0]),bound))
 return out
checks=0;nonempty=0;largest_uncovered=0.
for i in range(91):
 angle=i*.5;c=math.cos(math.radians(angle));s=math.sin(math.radians(angle))
 for row in spec['prisms']:
  x,y,z0=row['lo'];X,Y,Z=row['hi'];corners=[]
  for yy,zz in [(y,z0),(y,Z),(Y,Z),(Y,z0)]:
   u=25.1+(yy-25.1)*c-(zz-6.35)*s;v=6.35+(yy-25.1)*s+(zz-6.35)*c
   corners += [(u+dy,v+dz)for dy in [-.2,.2]for dz in [-.2,.2]]
  hull=list(MultiPoint(corners).convex_hull.exterior.coords)[:-1];pts=clip(clip(hull,1.96,True),2.54,False);checks+=1
  if not pts:continue
  q=box(x-.2,min(v[0]for v in pts),X+.2,max(v[0]for v in pts)).intersection(main)
  if q.area<=1e-12:continue
  nonempty+=1;uncovered=q.difference(native).area;largest_uncovered=max(largest_uncovered,uncovered);assert uncovered<1e-8,(row['label'],angle,uncovered)
# Compare native netlist electrical metadata, ignoring project filenames/timestamps.
def netdata(path):
 r=E.parse(path).getroot();return {(n.get('name'),q.get('ref'),q.get('pin'),q.get('pinfunction'),q.get('pintype'))for n in r.findall('./nets/net')for q in n.findall('node')},{c.get('ref'):{k:E.tostring(c.find(k)).decode()if c.find(k)is not None else None for k in ['value','footprint','datasheet','fields']}for c in r.findall('./components/comp')}
assert netdata(S/'netlist.xml')==netdata(O/'netlist.xml')
D=json.loads((O/'drc.json').read_text());P=json.loads((S/'drc.json').read_text());key=lambda q:(q['type'],tuple(sorted(i['uuid']for i in q.get('items',[]))))
prev=collections.Counter(key(q)for q in P['violations']);now=collections.Counter(key(q)for q in D['violations']);assert not(prev-now),'old violations disappeared without copper changes'
added=now-prev;newv=[q for q in D['violations']if key(q)in added];assert newv and all(q['type']=='items_not_allowed'for q in newv),collections.Counter(q['type']for q in newv)
assert all(z.GetZoneName()in q['description']for q in newv)
# Exact native footprint IDs causing the newly active clearance rule to fire.
refby={f.m_Uuid.AsString():f.GetReference()for f in B.GetFootprints()};padby={pad.m_Uuid.AsString():(f.GetReference(),pad.GetNumber())for f in B.GetFootprints()for pad in f.Pads()};trackby={q.m_Uuid.AsString():q for q in B.GetTracks()}
foot_refs=sorted({refby[i['uuid']]for q in newv for i in q['items']if i['uuid']in refby});pad_refs=sorted({padby[i['uuid']][0]for q in newv for i in q['items']if i['uuid']in padby});track_hits=sorted({i['uuid']for q in newv for i in q['items']if i['uuid']in trackby})
# Placement screening uses courtyard where available, explicit bbox fallback.
placement=[]
for f in B.GetFootprints():
 f.BuildCourtyardCaches()
 shapes=[]
 for layer in [p.F_CrtYd,p.B_CrtYd]:
  ps=f.GetCourtyard(layer)
  for n in range(ps.OutlineCount()):
   ring=ps.COutline(n);shapes.append(Polygon([(p.ToMM(ring.CPoint(j).x)-100,p.ToMM(ring.CPoint(j).y)-100)for j in range(ring.PointCount())]))
 kind='native_courtyard'
 if not shapes:
  bb=f.GetBoundingBox(False,False);shapes=[box(p.ToMM(bb.GetLeft())-100,p.ToMM(bb.GetTop())-100,p.ToMM(bb.GetRight())-100,p.ToMM(bb.GetBottom())-100)];kind='fallback_graphic_bbox_NOT_body'
 q=unary_union(shapes);hit=q.intersection(native).area
 if hit>1e-9:placement.append({'ref':f.GetReference(),'envelope':kind,'overlap_XY_mm2':hit})
def counts(d):return {'violations':len(d['violations']),'unconnected':len(d['unconnected_items']),'schematic_parity':len(d.get('schematic_parity',[])),'types':dict(collections.Counter(q['type']for q in d['violations']))}
assert len(list(B.GetFootprints()))==297 and len(list(B.GetTracks()))==794
A=p.LoadBoard(str(old));unrouted=[]
for board in [A,B]:
 board.BuildConnectivity();cn=board.GetConnectivity();cn.RecalculateRatsnest();unrouted.append(cn.GetUnconnectedCount(False))
assert unrouted==[729,729],unrouted
def erc(path):
 d=json.loads(path.read_text());return collections.Counter(q['severity']for sheet in d['sheets']for q in sheet['violations'])
assert erc(S/'erc.json')==erc(O/'erc.json')=={'warning':4}
zone_ids={z.m_Uuid.AsString()for z in B.Zones()if not z.GetIsRuleArea()}
classified=collections.Counter('footprint'if i['uuid']in refby else'pad'if i['uuid']in padby else'track_or_via'if i['uuid']in trackby else'copper_zone'if i['uuid']in zone_ids else'other'for q in newv for i in q['items'])
assert not classified['other']
sources=[Path(__file__),R/'scripts/common/kicad_sexpr.py',O/'build-check.json',old,new,*[d/f for d in [S,O]for f in ['netlist.xml','drc.json','erc.json']]]
report={'status':'PASS_NATIVE_RULE_ACTIVE_AND_PARENT_ELECTRICAL_OBJECTS_PRESERVED_NOT_INTEGRATED_FIT','native_refs':297,'native_tracks_vias':794,'exact_original_PCB_objects_preserved':True,'netlist_component_values_fields_and_pin_function_nodes_unchanged':True,'native_rule_all_four_layers_all_five_prohibitions_verified':True,'sweep_readback_checks':checks,'sampled_nonempty_intersections_covered':nonempty,'largest_sample_uncovered_XY_mm2':largest_uncovered,'analytic_interval_bound_applies_to_proxy_boxes_NOT_qualified_real_hardware':True,'baseline_drc':counts(P),'candidate_drc':counts(D),'unrouted_ratsnest_edges_before_after':unrouted,'ERC_errors':0,'ERC_warnings':4,'new_rule_item_classes':dict(classified),'new_rule_violations':len(newv),'new_rule_footprint_refs':foot_refs,'new_rule_pad_parent_refs':pad_refs,'new_rule_affected_component_refs':sorted(set(foot_refs)|set(pad_refs)),'new_rule_track_via_UUIDs':track_hits,'placement_envelope_hits':sorted(placement,key=lambda q:q['ref']),'PCB_slab_still_uncut_and_all_old_copper_in_reserved_area_still_present':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):sha(f)for f in sources}}
(O/'native-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:report[k]for k in ['status','sweep_readback_checks','baseline_drc','candidate_drc','new_rule_violations','new_rule_footprint_refs']}))
