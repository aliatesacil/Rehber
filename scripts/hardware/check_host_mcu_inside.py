import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent placement identity, native boundary, clearance and continuous camera box checks."""
from pathlib import Path
import json,math,ast
import pcbnew as p
from shapely.geometry import box,Point,LineString,Polygon
from shapely.ops import unary_union,polygonize
from power_host_native_utils import sha,copper,partition
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/host-mcu-inside';assert not(O/'review-manifest.json').exists();source=R/'hardware/v10/research/power-host-routing/host/rehber-v46-power-host.kicad_pcb';target=O/'host/rehber-v47-mcu-inside.kicad_pcb';old=p.LoadBoard(str(source));b=p.LoadBoard(str(target));aa={f.GetReference():f for f in old.GetFootprints()};bb={f.GetReference():f for f in b.GetFootprints()};assert aa.keys()==bb.keys()and len(bb)==284
xy=lambda v:(p.ToMM(v.x)-100,p.ToMM(v.y)-100)
def contract(f):return{q.m_Uuid.AsString():(q.GetNumber(),q.GetNetname(),q.GetPinFunction(),q.GetPinType(),q.GetShape(),q.GetSize().x,q.GetSize().y)for q in f.Pads()}
def poses(f):return{q.m_Uuid.AsString():(q.GetPosition().x,q.GetPosition().y,q.GetOrientationDegrees(),list(q.GetLayerSet().Seq()))for q in f.Pads()}
for ref,f in aa.items():
 g=bb[ref];assert f.m_Uuid.AsString()==g.m_Uuid.AsString()and f.GetFPID().GetUniStringLibId()==g.GetFPID().GetUniStringLibId()and contract(f)==contract(g);assert{q.GetName():q.GetText()for q in f.GetFields()}=={q.GetName():q.GetText()for q in g.GetFields()}
 if ref!='U201':assert f.GetPosition()==g.GetPosition()and f.GetOrientationDegrees()==g.GetOrientationDegrees()and f.GetLayer()==g.GetLayer()and poses(f)==poses(g)
assert copper(old)==copper(b)and len(b.GetTracks())==512
def config(f):
 d=json.loads(f.read_text());d.get('meta',{}).pop('filename',None);return d
assert config(source.with_suffix('.kicad_pro'))==config(target.with_suffix('.kicad_pro'))
assert source.with_suffix('.kicad_dru').read_text().replace('rehber-v46-power-host','rehber-v47-mcu-inside')==target.with_suffix('.kicad_dru').read_text()
helper=R/'scripts/hardware/check_merged_power_host.py';tree=ast.parse(helper.read_text());exec(compile(ast.Module(body=[q for q in tree.body if isinstance(q,ast.FunctionDef)and q.name=='zone_contract'],type_ignores=[]),str(helper),'exec'));assert zone_contract(old)==zone_contract(b)
assert b.GetCopperLayerCount()==old.GetCopperLayerCount()==4 and b.GetDesignSettings().GetBoardThickness()==old.GetDesignSettings().GetBoardThickness()

# Independent mirror about old F anchor followed by translation to B anchor.
oldm=aa['U201'];newm=bb['U201'];op={q.m_Uuid.AsString():q for q in oldm.Pads()}
for q in newm.Pads():
 a=op[q.m_Uuid.AsString()];assert abs(q.GetPosition().x-(newm.GetPosition().x-(a.GetPosition().x-oldm.GetPosition().x)))<=1;assert abs(q.GetPosition().y-(newm.GetPosition().y+(a.GetPosition().y-oldm.GetPosition().y)))<=1

f=bb['U201'];assert f.GetLayer()==p.B_Cu;gs=[q.GetBoundingBox()for q in f.GraphicalItems()if q.GetLayer()==p.B_CrtYd];bounds=[min(p.ToMM(q.GetLeft())-100 for q in gs),min(p.ToMM(q.GetTop())-100 for q in gs),max(p.ToMM(q.GetRight())-100 for q in gs),max(p.ToMM(q.GetBottom())-100 for q in gs)];court=box(*bounds)
edges=lambda board:sorted((q.m_Uuid.AsString(),q.GetShape(),q.GetStart().x,q.GetStart().y,q.GetEnd().x,q.GetEnd().y,q.GetWidth())for q in board.GetDrawings()if q.GetLayer()==p.Edge_Cuts);assert edges(old)==edges(b)
board=unary_union(list(polygonize([LineString([xy(q.GetStart()),xy(q.GetEnd())])for q in b.GetDrawings()if q.GetLayer()==p.Edge_Cuts])));assert board.buffer(-.2).covers(court)
others=[]
for g in b.GetFootprints():
 if g.GetReference()=='U201'or g.GetLayer()!=p.B_Cu:continue
 gs=[q.GetBoundingBox()for q in g.GraphicalItems()if q.GetLayer()==p.B_CrtYd]or[g.GetBoundingBox(False,False)];others.append((g.GetReference(),box(min(p.ToMM(q.GetLeft())-100 for q in gs),min(p.ToMM(q.GetTop())-100 for q in gs),max(p.ToMM(q.GetRight())-100 for q in gs),max(p.ToMM(q.GetBottom())-100 for q in gs))))
gaps=[(court.distance(g),ref)for ref,g in others];assert min(gaps)[0]>=.05,min(gaps)
pads=[q for g in b.GetFootprints()if g.GetReference()!='U201'for q in g.Pads()if q.IsOnLayer(p.B_Cu)];cu=[]
for q in pads:
 z=q.GetBoundingBox();cu.append(box(p.ToMM(z.GetLeft())-100,p.ToMM(z.GetTop())-100,p.ToMM(z.GetRight())-100,p.ToMM(z.GetBottom())-100))
for q in b.GetTracks():
 if q.IsOnLayer(p.B_Cu):cu.append(Point(xy(q.GetPosition())).buffer(p.ToMM(q.GetWidth(p.B_Cu))/2)if isinstance(q,p.PCB_VIA)else LineString([xy(q.GetStart()),xy(q.GetEnd())]).buffer(p.ToMM(q.GetWidth())/2))
foreign=unary_union(cu);padgaps=[Point(xy(q.GetPosition())).buffer(p.ToMM(q.GetSize().x)/2).distance(foreign)for q in f.Pads()if q.IsOnLayer(p.B_Cu)];assert min(padgaps)>=.2
kos=[]
for z in [*b.Zones(),*[z for g in b.GetFootprints()for z in g.Zones()]]:
 if not(z.GetIsRuleArea()and z.IsOnLayer(p.B_Cu)and z.GetDoNotAllowPads()):continue
 ps=z.Outline()
 for i in range(ps.OutlineCount()):
  r=ps.COutline(i);kos.append(Polygon([xy(r.CPoint(j))for j in range(r.PointCount())]))
assert all(not court.intersects(g)for g in kos)
# Exact extrema of a*cos(t)+b*sin(t), not angle sampling. Each source prism is
# transformed about X (Y25.1,Z6.35); a disjoint continuous AABB is conservative.
def extrema(a,c):
 ts=[0,math.pi/4]+[math.atan2(c,a)+k*math.pi for k in range(-2,3)if 0<=math.atan2(c,a)+k*math.pi<=math.pi/4];vs=[a*math.cos(t)+c*math.sin(t)for t in ts];return min(vs),max(vs)
motion=R/'hardware/v10/research/main-camera-reservation/build-check.json';rows=[];lo=[bounds[0],bounds[1],1.27];hi=[bounds[2],bounds[3],2.04]
for q in json.loads(motion.read_text())['prisms']:
 ys=[];zs=[]
 for y in[q['lo'][1],q['hi'][1]]:
  for z in[q['lo'][2],q['hi'][2]]:
   a,c=y-25.1,z-6.35;ys.extend(extrema(a,-c));zs.extend(extrema(c,a))
 l=[q['lo'][0],25.1+min(ys),6.35+min(zs)];h=[q['hi'][0],25.1+max(ys),6.35+max(zs)];gap=max(max(l[i]-hi[i],lo[i]-h[i])for i in range(3));assert gap>.2,(q['label'],gap);rows.append({'label':q['label'],'continuous_AABB_mm':[l,h],'separating_axis_gap_mm':gap})
pre=partition(old);post=partition(b);assert all(any(set(g)<=set(h)for h in post[n])for n,groups in pre.items()for g in groups)
m=json.loads((O/'mechanical-check.json').read_text());assert m['all4_queries_empty']and all(sha(R/f)==h for f,h in m['source_sha256'].items())
drc=json.loads((O/'native-all-tracks.json').read_text());assert not drc['schematic_parity']and json.loads((O/'selected-MCU-violations.json').read_text())==[]
report={'status':'PASS_MCU_INSIDE_NATIVE_XY_AND_CONSERVATIVE_NOMINAL_RESERVATION_NOT_ROUTED_CORE','unchanged_other_footprints':283,'MCU_moved_B_body_XY_mm':[37.5,21.2],'MCU_courtyard_mm':bounds,'MCU_native_ball_count':90,'all1444_pad_contracts_and512_copper_preserved':True,'all_source_zone_outlines_keepouts_native_rules_stack_and_edges_unchanged':True,'old_pad_groups_NO_splits':True,'native_all_track_DRC_MCU':0,'native_whole_DRC':len(drc['violations']),'native_ratsnest':b.GetConnectivity().GetUnconnectedCount(False),'MCU_min_same_face_courtyard_gap_mm':min(gaps),'MCU_min_B_foreign_copper_gap_mm':min(padgaps),'MCU_courtyard_inside_actual_native_board_with_0p2_inset':True,'MCU_avoids_all_applicable_pad_keepouts':True,'all4_fixed_CAD_queries_empty':True,'continuous_camera_0to45deg_prisms':rows,'minimum_continuous_camera_axis_separation_mm':min(q['separating_axis_gap_mm']for q in rows),'MCU_supply_capacitor_cluster_and_HDI_escape_NOT_done':True,'REQ_PG_lower_feed_flex_NOT_done':True,'full_fit_mass_force_life_runtime_vitals_NOT_proven':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):sha(f)for f in[Path(__file__),helper,source.with_suffix('.kicad_pro'),target.with_suffix('.kicad_pro'),source.with_suffix('.kicad_dru'),target.with_suffix('.kicad_dru'),R/'scripts/common/power_host_native_utils.py',R/'scripts/hardware/place_host_mcu_inside.py',source,target,motion,O/'mechanical-check.json',O/'native-all-tracks.json',O/'selected-MCU-violations.json']}};(O/'independent-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k not in['source_sha256','continuous_camera_0to45deg_prisms']},indent=2))
