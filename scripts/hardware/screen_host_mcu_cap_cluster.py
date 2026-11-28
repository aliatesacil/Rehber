import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Finite native-courtyard feasibility screen around fixed v47 MCU. No adoption."""
from pathlib import Path
import json,math,sys
import pcbnew as p,numpy as np,shapely
from shapely.geometry import box,Point,LineString,Polygon
from shapely.ops import unary_union,polygonize
from ortools.sat.python import cp_model
from power_host_native_utils import sha
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/host-mcu-inside';target=Path(sys.argv[1]).resolve()if len(sys.argv)>1 else O/'host/rehber-v47-mcu-inside.kicad_pcb';report_file=Path(sys.argv[2])if len(sys.argv)>2 else O/'cap-cluster-screen.json';b=p.LoadBoard(str(target));fs={f.GetReference():f for f in b.GetFootprints()};pairs=[('A1','C202'),('B18','C1101'),('J1','C1102'),('K16','C1103'),('C1','C1104'),('A11','C1105'),('C17','C1106'),('J17','C1107'),('J17','C1108'),('H16','C1109'),('H16','C1110'),('A17','C1111'),('K2','C1112'),('A17','C1113'),('K2','C1114'),('G17','C211')];refs={r for ball,r in pairs};xy=lambda v:(p.ToMM(v.x)-100,p.ToMM(v.y)-100);board=unary_union(list(polygonize([LineString([xy(q.GetStart()),xy(q.GetEnd())])for q in b.GetDrawings()if q.GetLayer()==p.Edge_Cuts]))).buffer(-.2)
obstacles={};foreign={}
for side in[p.F_Cu,p.B_Cu]:
 courts=[];cu=[]
 for f in b.GetFootprints():
  if f.GetReference()in refs:continue
  if f.GetLayer()==side:
   gs=[q.GetBoundingBox()for q in f.GraphicalItems()if q.GetLayer()in[p.F_CrtYd,p.B_CrtYd]]or[f.GetBoundingBox(False,False)];courts.append(box(min(p.ToMM(z.GetLeft())-100 for z in gs),min(p.ToMM(z.GetTop())-100 for z in gs),max(p.ToMM(z.GetRight())-100 for z in gs),max(p.ToMM(z.GetBottom())-100 for z in gs)))
  for q in f.Pads():
   if q.IsOnLayer(side):
    z=q.GetBoundingBox();cu.append((q.GetNetname(),box(p.ToMM(z.GetLeft())-100,p.ToMM(z.GetTop())-100,p.ToMM(z.GetRight())-100,p.ToMM(z.GetBottom())-100)))
 for q in b.GetTracks():
  if q.IsOnLayer(side):cu.append((q.GetNetname(),Point(xy(q.GetPosition())).buffer(p.ToMM(q.GetWidth(side))/2)if isinstance(q,p.PCB_VIA)else LineString([xy(q.GetStart()),xy(q.GetEnd())]).buffer(p.ToMM(q.GetWidth())/2)))
 for z in [*b.Zones(),*[z for f in b.GetFootprints()for z in f.Zones()]]:
  if z.GetIsRuleArea()and z.IsOnLayer(side)and z.GetDoNotAllowPads():
   for i in range(z.Outline().OutlineCount()):
    r=z.Outline().COutline(i);courts.append(Polygon([xy(r.CPoint(j))for j in range(r.PointCount())]))
 # Exclude the full servo XY on F: no new assumption that old unqualified
 # capacitor heights can squeeze between PCB top2.4 and servo bottom2.95.
 if side==p.F_Cu:courts.append(box(23.8,3.6,45,18.6))
 obstacles[side]=unary_union(courts).buffer(.05);foreign[side]=cu
model=cp_model.CpModel();ix={0:[],1:[]};iy={0:[],1:[]};choice={};counts={};tables={};temps=[]
for ball,ref in pairs:
 pin=next(q for q in fs['U201'].Pads()if q.GetNumber()==ball);px,py=xy(pin.GetPosition());points=np.array([(round(x,4),round(y,4))for x in np.arange(math.floor((px-2.6)*5)/5,px+2.61,.2)for y in np.arange(math.floor((py-2.6)*5)/5,py+2.61,.2)]);rows=[];specs=[]
 for side in[p.F_Cu,p.B_Cu]:
  for rot in range(4):
   temp=p.BOARD();f=fs[ref].Duplicate();temp.Add(f);f.SetPosition(p.VECTOR2I(0,0));
   if f.GetLayer()==p.B_Cu:f.Flip(p.VECTOR2I(0,0),False)
   f.SetOrientation(p.EDA_ANGLE(0,p.DEGREES_T))
   if side==p.B_Cu:f.Flip(p.VECTOR2I(0,0),False)
   f.Rotate(p.VECTOR2I(0,0),p.EDA_ANGLE(rot*90,p.DEGREES_T));temps.append(temp);gs=[q.GetBoundingBox()for q in f.GraphicalItems()if q.GetLayer()==(p.F_CrtYd if side==p.F_Cu else p.B_CrtYd)];bounds=[min(p.ToMM(q.GetLeft())for q in gs),min(p.ToMM(q.GetTop())for q in gs),max(p.ToMM(q.GetRight())for q in gs),max(p.ToMM(q.GetBottom())for q in gs)];a=next(q for q in f.Pads()if q.GetNumber()=='1');dx,dy=p.ToMM(a.GetPosition().x),p.ToMM(a.GetPosition().y);dist=np.abs(points[:,0]+dx-px)+np.abs(points[:,1]+dy-py);rects=shapely.box(points[:,0]+bounds[0],points[:,1]+bounds[1],points[:,0]+bounds[2],points[:,1]+bounds[3]);ok=(dist<=1.498)&shapely.covered_by(rects,board)&~shapely.intersects(rects,obstacles[side])
   for q in f.Pads():
    z=q.GetBoundingBox();r=shapely.box(points[:,0]+p.ToMM(z.GetLeft()),points[:,1]+p.ToMM(z.GetTop()),points[:,0]+p.ToMM(z.GetRight()),points[:,1]+p.ToMM(z.GetBottom()));obs=unary_union([g for net,g in foreign[side]if net!=q.GetNetname()]).buffer(.201);ok &= ~shapely.intersects(r,obs)
   for n in np.flatnonzero(ok):
    x,y=points[n];l,t,hx,hy=[round(v*1000)for v in[x+bounds[0]-.025,y+bounds[1]-.025,x+bounds[2]+.025,y+bounds[3]+.025]];rows.append([l,t,hx-l,hy-t,int(side==p.B_Cu),rot]);specs.append({'body_XY_mm':[x,y],'side':'B'if side==p.B_Cu else'F','rotation_deg':rot*90,'projected_L1_mm':float(dist[n])})
 counts[ref]=len(rows);tables[ref]=list(zip(rows,specs))
 if not rows:continue
 x=model.NewIntVar(2000,45000,ref+'x');y=model.NewIntVar(2000,39000,ref+'y');w=model.NewIntVar(500,4000,ref+'w');h=model.NewIntVar(500,4000,ref+'h');s=model.NewBoolVar(ref+'B');r=model.NewIntVar(0,3,ref+'rot');model.AddAllowedAssignments([x,y,w,h,s,r],rows);xe=model.NewIntVar(2000,49000,ref+'xe');ye=model.NewIntVar(2000,43000,ref+'ye');model.Add(xe==x+w);model.Add(ye==y+h);choice[ref]=[x,y,w,h,s,r]
 for side,flag in [(0,s.Not()),(1,s)]:ix[side].append(model.NewOptionalIntervalVar(x,w,xe,flag,ref+'xi'+str(side)));iy[side].append(model.NewOptionalIntervalVar(y,h,ye,flag,ref+'yi'+str(side)))
for side in[0,1]:model.AddNoOverlap2D(ix[side],iy[side])
solver=cp_model.CpSolver();solver.parameters.max_time_in_seconds=45;solver.parameters.num_search_workers=4;status=solver.Solve(model)if all(counts.values())else None;name=solver.StatusName(status)if status is not None else'EMPTY_CANDIDATE_SET';selected={}
if status in[cp_model.OPTIMAL,cp_model.FEASIBLE]:
 for ref,vs in choice.items():
  vals=[solver.Value(v)for v in vs];selected[ref]=next(s for row,s in tables[ref]if row==vals)
report={'status':name,'MCU_body_XY_mm':xy(fs['U201'].GetPosition()),'scope':'FixedMCU B;16nativecap footprints;0.2mm global anchor grid;4rotations,bothfaces;projectedL1<=1.498mm;0.05courtyardgap;nativeforeignCu>=0.201;FservoXYexcluded. Bcapacitor case/height and routing NOT checked. No production adoption.','candidate_counts':counts,'finite_grid_only_NOT_global_impossibility':True,'selected_NOT_applied':selected,'B_cap_height_case_clearance_NOT_qualified':True,'all_original_board_files_unchanged':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):sha(f)for f in[Path(__file__),target]}};report_file.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
