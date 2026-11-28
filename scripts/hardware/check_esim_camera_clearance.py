import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Read back moved pads, native obstacles, ERC/DRC and original electrical identity."""
from pathlib import Path
import os,json,hashlib,math,collections,xml.etree.ElementTree as E
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/check-esim-clear-'+k.lower())
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
import pcbnew as p
from shapely.geometry import box,shape,Polygon
from kicad_sexpr import parse,children,child
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/main-camera-reservation';O=R/'hardware/v10/research/esim-camera-clearance';assert not(O/'review-manifest.json').exists();sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();build=json.loads((O/'build-check.json').read_text());poses=json.loads((O/'placement.json').read_text());old=S/'rehber-v39-camera-motion-reservation.kicad_pcb';new=O/'rehber-v40-esim-clearance.kicad_pcb';A=p.LoadBoard(str(old));B=p.LoadBoard(str(new));aa={f.GetReference():f for f in A.GetFootprints()};bb={f.GetReference():f for f in B.GetFootprints()};assert aa.keys()==bb.keys()and len(bb)==297
changed={c['uuid']for c in build['changes']};uid=lambda q:child(q,'uuid')[1]if isinstance(q,list)and children(q,'uuid')else None
assert [q for q in parse(old.read_text())if uid(q)not in changed]==[q for q in parse(new.read_text())if uid(q)not in changed]
# Native UUIDs, named and anonymous pads and net/function metadata all survive.
def meta(f):
 return {'uuid':f.m_Uuid.AsString(),'value':f.GetValue(),'fpid':f.GetFPID().GetUniStringLibId(),'fields':{q.GetName():q.GetText()for q in f.GetFields()},'pads':{q.m_Uuid.AsString():[q.GetNumber(),q.GetNetname(),q.GetPinFunction(),q.GetPinType()]for q in f.Pads()}}
assert all(meta(aa[r])==meta(bb[r])for r in aa)
def rect(f):
 gs=[g.GetBoundingBox()for g in f.GraphicalItems()if g.GetLayer()==p.B_CrtYd];assert gs,f.GetReference()
 return box(min(p.ToMM(q.GetLeft())-100 for q in gs),min(p.ToMM(q.GetTop())-100 for q in gs),max(p.ToMM(q.GetRight())-100 for q in gs),max(p.ToMM(q.GetBottom())-100 for q in gs))
main=shape(json.loads((S/'build-check.json').read_text())['native_main_outline_XY_mm']);reserve=shape(json.loads((S/'build-check.json').read_text())['native_reservation_XY_mm']);world=[];moved={r['ref']for r in poses['placements']}
for row in poses['placements']:
 f=bb[row['ref']];assert f.GetLayer()==p.B_Cu;assert abs((f.GetOrientationDegrees()-row['angle_deg'])%360)<1e-6
 r=rect(f);assert main.covers(r)and not reserve.intersects(r)
 padded=box(*[v/1000 for v in row['padded_rect_um']]);assert padded.buffer(2e-6,join_style=2).covers(r.buffer(.05,join_style=2))
 option=next(q for q in poses['options'][row['ref']]if q['angle_deg']==row['angle_deg']);x,y=row['padded_rect_um'][:2]
 for pad in f.Pads():
  if not pad.GetNumber():continue
  exp=option['pads_from_padded_origin_um'][pad.GetNumber()];got=[p.ToMM(pad.GetPosition().x)-100,p.ToMM(pad.GetPosition().y)-100];assert max(abs(got[i]-(exp[i]+[x,y][i])/1000)for i in range(2))<=2e-6,(row['ref'],pad.GetNumber())
  pr=pad.GetBoundingBox();q=box(p.ToMM(pr.GetLeft())-100,p.ToMM(pr.GetTop())-100,p.ToMM(pr.GetRight())-100,p.ToMM(pr.GetBottom())-100)
  for owner,of in bb.items():
   for z in of.Zones():
    if z.GetIsRuleArea()and z.IsOnLayer(p.B_Cu)and z.GetDoNotAllowPads():
     outline=z.Outline()
     for n in range(outline.OutlineCount()):
      ring=outline.COutline(n);zone=Polygon([(p.ToMM(ring.CPoint(j).x)-100,p.ToMM(ring.CPoint(j).y)-100)for j in range(ring.PointCount())]);assert not q.intersects(zone),(row['ref'],pad.GetNumber(),owner)
 world.append({'ref':row['ref'],'courtyard_XY_mm':list(r.bounds),'native_anchor_body_mm':[p.ToMM(v)-100 for v in f.GetPosition()],'face':'B','angle_deg':f.GetOrientationDegrees()})
# Fixed-fixed conflicts remain outside this selected-group proof.
minimum=1e9
for row in world:
 f=bb[row['ref']];r=rect(f)
 for ref,v in bb.items():
  if ref==row['ref']or v.GetLayer()!=p.B_Cu:continue
  # Use native graphical bbox, with explicit fallback on missing courtyard.
  gs=[g.GetBoundingBox()for g in v.GraphicalItems()if g.GetLayer()==p.B_CrtYd]
  if gs:q=rect(v)
  else:
   g=v.GetBoundingBox(False,False);q=box(p.ToMM(g.GetLeft())-100,p.ToMM(g.GetTop())-100,p.ToMM(g.GetRight())-100,p.ToMM(g.GetBottom())-100)
  minimum=min(minimum,r.distance(q));assert r.distance(q)>=.099-1e-6,(row['ref'],ref,r.distance(q))
def netdata(path):
 r=E.parse(path).getroot();return {(n.get('name'),q.get('ref'),q.get('pin'),q.get('pinfunction'),q.get('pintype'))for n in r.findall('./nets/net')for q in n.findall('node')},{c.get('ref'):{k:E.tostring(c.find(k)).decode()if c.find(k)is not None else None for k in ['value','footprint','datasheet','fields']}for c in r.findall('./components/comp')}
assert netdata(S/'netlist.xml')==netdata(O/'netlist.xml')
D=json.loads((O/'drc.json').read_text());P=json.loads((S/'drc.json').read_text());all_moved_ids={i for ref in moved for i in [bb[ref].m_Uuid.AsString(),*[a.m_Uuid.AsString()for a in bb[ref].Pads()]]};selected_issues=[q for group in ['violations','schematic_parity']for q in D[group]if any(i['uuid']in all_moved_ids for i in q.get('items',[]))];assert not selected_issues,selected_issues
key=lambda q:(q['type'],tuple(sorted(i['uuid']for i in q.get('items',[]))));oldissues=collections.Counter(key(q)for q in P['violations']);newissues=collections.Counter(key(q)for q in D['violations']);added=newissues-oldissues;removed=oldissues-newissues
# The report chooses different U1 pad witnesses although those pad objects
# and the named main rule are byte-for-byte unchanged. Mechanism not assumed.
for q in D['violations']:
 if key(q)in added:assert q['type']=='items_not_allowed'and'CAMERA_MOTION'in q['description']and all(i['uuid']not in all_moved_ids for i in q['items']),q
unrouted=[]
for b in [A,B]:b.BuildConnectivity();c=b.GetConnectivity();c.RecalculateRatsnest();unrouted.append(c.GetUnconnectedCount(False))
assert unrouted==[729,729],unrouted
assert len(list(A.GetTracks()))==len(list(B.GetTracks()))==794
Erc=json.loads((O/'erc.json').read_text());erc=collections.Counter(q['severity']for sheet in Erc['sheets']for q in sheet['violations']);assert erc=={'warning':4};assert not D['schematic_parity']
outside=lambda b:sum(not main.covers(__import__('shapely').geometry.Point(p.ToMM(f.GetPosition().x)-100,p.ToMM(f.GetPosition().y)-100))for f in b.GetFootprints())
report={'status':'PASS_NATIVE15_JOINT_POSES_PADS_RULES_IDENTITY_AND_NO_SELECTED_DRC_NOT_WHOLE_BODY_FIT','world':world,'native_refs':297,'moved_refs':sorted(moved),'all794_tracks_vias_and_all_other_raw_objects_exact':True,'all_footprint_pad_UUID_net_function_metadata_and_XML_values_fields_preserved':True,'native_moved_pad_positions_match_selected_options_within_mm':2e-6,'native_moved_pads_avoid_all_embedded_rule_polygons_including_own':True,'minimum_moved_vs_all_B_courtyard_or_explicit_bbox_gap_mm':minimum,'DRC_before_after':[len(P['violations']),len(D['violations'])],'DRC_selected_footprints_or_pads_violations':0,'DRC_non_keepout_types_before':dict(collections.Counter(q['type']for q in P['violations']if q['type']!='items_not_allowed')),'DRC_non_keepout_types_after':dict(collections.Counter(q['type']for q in D['violations']if q['type']!='items_not_allowed')),'additional_reported_main_keepout_witnesses_on_unchanged_items_NOT_new_geometry':sum(added.values()),'removed_report_records_by_type':dict(collections.Counter(k[0]for k in removed.elements())),'unrouted_edges_before_after':unrouted,'ERC_errors':0,'ERC_warnings':4,'schematic_parity':0,'footprint_centers_outside_main_outline_before_after':[outside(A),outside(B)],'all_old_zone_fills_still_cached_NOT_regenerated':True,'placement_is_conditional_on_unqualified_heights_and_assembly':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):sha(f)for f in [Path(__file__),R/'scripts/common/kicad_sexpr.py',O/'placement.json',O/'build-check.json',old,new,S/'build-check.json',*[d/f for d in [S,O]for f in ['netlist.xml','drc.json','erc.json']]]}}
(O/'native-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:report[k]for k in ['status','DRC_before_after','DRC_selected_footprints_or_pads_violations','unrouted_edges_before_after','footprint_centers_outside_main_outline_before_after']}))
