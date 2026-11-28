import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independently instantiate and check the hypothetical16-cap XY plan. No adoption."""
from pathlib import Path
import json,math,itertools
import pcbnew as p
from shapely.geometry import box,Point,LineString,Polygon
from shapely.ops import unary_union,polygonize
from power_host_native_utils import sha,copper
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/host-mcu-inside';D=O/'cap-probes';plan=D/'mcu37p5-bypass0201.json';j=json.loads(plan.read_text());source=D/'mcu37p5-bypass0201-HYPOTHESIS.kicad_pcb';assert j['status']in['OPTIMAL','FEASIBLE']and all(sha(R/f)==h for f,h in j['source_sha256'].items());b=p.LoadBoard(str(source));fs={f.GetReference():f for f in b.GetFootprints()};pairs=[('A1','C202'),('B18','C1101'),('J1','C1102'),('K16','C1103'),('C1','C1104'),('A11','C1105'),('C17','C1106'),('J17','C1107'),('J17','C1108'),('H16','C1109'),('H16','C1110'),('A17','C1111'),('K2','C1112'),('A17','C1113'),('K2','C1114'),('G17','C211')];selected=j['selected_NOT_applied'];assert set(selected)=={r for pin,r in pairs};before=copper(b);xy=lambda v:(p.ToMM(v.x)-100,p.ToMM(v.y)-100)
for ref,s in selected.items():
 f=fs[ref]
 if f.GetLayer()==p.B_Cu:f.Flip(f.GetPosition(),False)
 f.SetOrientation(p.EDA_ANGLE(0,p.DEGREES_T))
 if s['side']=='B':f.Flip(f.GetPosition(),False)
 f.Rotate(f.GetPosition(),p.EDA_ANGLE(s['rotation_deg'],p.DEGREES_T));f.SetPosition(p.VECTOR2I(p.FromMM(100+s['body_XY_mm'][0]),p.FromMM(100+s['body_XY_mm'][1])))
assert copper(b)==before
board=unary_union(list(polygonize([LineString([xy(g.GetStart()),xy(g.GetEnd())])for g in b.GetDrawings()if g.GetLayer()==p.Edge_Cuts])));courts={}
for ref,f in fs.items():
 gs=[q.GetBoundingBox()for q in f.GraphicalItems()if q.GetLayer()==(p.F_CrtYd if f.GetLayer()==p.F_Cu else p.B_CrtYd)]or[f.GetBoundingBox(False,False)];courts[ref]=box(min(p.ToMM(q.GetLeft())-100 for q in gs),min(p.ToMM(q.GetTop())-100 for q in gs),max(p.ToMM(q.GetRight())-100 for q in gs),max(p.ToMM(q.GetBottom())-100 for q in gs))
gaps=[];clearance=[];distances=[]
for ref in selected:
 f=fs[ref];g=courts[ref];assert board.buffer(-.2).covers(g)
 if f.GetLayer()==p.F_Cu:assert g.distance(box(23.8,3.6,45,18.6))>=.04999
 for r,t in courts.items():
  if r!=ref and fs[r].GetLayer()==f.GetLayer():
   gap=g.distance(t);assert gap>=.04999,(ref,r,gap);gaps.append(gap)
 for z in [*b.Zones(),*[z for a in fs.values()for z in a.Zones()]]:
  if z.GetIsRuleArea()and z.IsOnLayer(f.GetLayer())and z.GetDoNotAllowPads():
   for i in range(z.Outline().OutlineCount()):
    r=z.Outline().COutline(i);q=Polygon([xy(r.CPoint(k))for k in range(r.PointCount())]);assert g.distance(q)>=.04999
 for q in f.Pads():
  zz=q.GetBoundingBox();a=box(p.ToMM(zz.GetLeft())-100,p.ToMM(zz.GetTop())-100,p.ToMM(zz.GetRight())-100,p.ToMM(zz.GetBottom())-100);obs=[]
  for ff in fs.values():
   if ff.GetReference()==ref:continue
   for pad in ff.Pads():
    if pad.IsOnLayer(f.GetLayer())and pad.GetNetname()!=q.GetNetname():
     z=pad.GetBoundingBox();obs.append(box(p.ToMM(z.GetLeft())-100,p.ToMM(z.GetTop())-100,p.ToMM(z.GetRight())-100,p.ToMM(z.GetBottom())-100))
  for t in b.GetTracks():
   if t.IsOnLayer(f.GetLayer())and t.GetNetname()!=q.GetNetname():obs.append(Point(xy(t.GetPosition())).buffer(p.ToMM(t.GetWidth(f.GetLayer()))/2)if isinstance(t,p.PCB_VIA)else LineString([xy(t.GetStart()),xy(t.GetEnd())]).buffer(p.ToMM(t.GetWidth())/2))
  d=a.distance(unary_union(obs));assert d>=.20099,(ref,q.GetNumber(),d);clearance.append(d)
for ball,ref in pairs:
 q=next(q for q in fs[ref].Pads()if q.GetNumber()=='1');ballpad=next(q for q in fs['U201'].Pads()if q.GetNumber()==ball);assert q.GetNetname()==ballpad.GetNetname();d=sum(abs(a-c)for a,c in zip(xy(q.GetPosition()),xy(ballpad.GetPosition())));assert d<=1.498001;distances.append({'ref':ref,'ball':ball,'net':q.GetNetname(),'projected_L1_mm':d})
target=D/'XY-ONLY-selected-0201-plan.kicad_pcb';p.SaveBoard(str(target),b);report={'status':'PASS_INDEPENDENT_XY_HYPOTHESIS_ONLY_NOT_NATIVE_SCH_LIBRARY_OR_3D_ACCEPTANCE','selected_capacitors':16,'MCU_body_XY_mm':xy(fs['U201'].GetPosition()),'new100nF0201_hypothesis_count':12,'new2p2uF0402_hypothesis_count':2,'old1uF0402_count':2,'min_same_face_courtyard_gap_mm':min(gaps),'min_foreign_native_pad_track_via_clearance_mm':min(clearance),'all16_projected_pairs_mm':distances,'all16_courtyards_inside_native_board_0p2_inset':True,'all16_avoid_source_pad_rule_areas_and_F_servo_XY':True,'source512_copper_unchanged':True,'whole_native_DRC_not_run_on_hypothesis':True,'FPIDs_Fab_schematics_BOM_PDN_HDI_effectiveC_height_process_qualification_NOT_done':True,'not_a_production_deliverable':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):sha(f)for f in[Path(__file__),plan,source,target,O/'bypass-cap-hypothesis.json',O/'core-cap-hypothesis.json']}};(O/'cap-plan-independent-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
