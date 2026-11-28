import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Finite-grid joint packing of original15 parts; no host migration or routing."""
from pathlib import Path
import os,json,math,hashlib,shutil,copy,subprocess
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/merged-packing-'+k.lower())
import pcbnew as p
from ortools.sat.python import cp_model
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/merged-sim-power-placement';D=O/'card';assert not(O/'review-manifest.json').exists();D.mkdir(parents=True,exist_ok=True);SIM=R/'hardware/v10/research/vertical-esim/card/rehber-vertical-esim.kicad_pcb';POWER=R/'hardware/v10/research/power-blade-prototype/card/rehber-power-blade.kicad_pcb';HOST=R/'hardware/v10/research/sim-host-routing/host/rehber-v42-sim-host.kicad_pcb';STEP=5000;W=3200;H=1200;GAP=10;name='rehber-merged-sim-power-placement';sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
boards=[p.LoadBoard(str(f))for f in [SIM,POWER]];source={f.GetReference():(j,f)for j,b in enumerate(boards)for f in b.GetFootprints()};selected=set(source)-{'J2002','J2102'};assert len(selected)==15
heights={ref:(1.05 if ref=='U910'else .85 if ref=='U3'else 1.35)for ref in selected};measure={}
def bounds(f,layer):
 gs=[g.GetBoundingBox()for g in f.GraphicalItems()if g.GetLayer()==layer]or[f.GetBoundingBox(False,False)]
 return[min(q.GetLeft()for q in gs),min(q.GetTop()for q in gs),max(q.GetRight()for q in gs),max(q.GetBottom()for q in gs)]
for ref in selected|{'J2002'}:
 f=source[ref][1];measure[ref]={}
 for angle in ([0]if ref in ['U910','J2002']else[0,90]):
  f.SetOrientationDegrees(angle);f.SetPosition(p.VECTOR2I(100000000,100000000));cr=[v-100000000 for v in bounds(f,p.F_CrtYd)];bs=[q.GetBoundingBox()for q in f.Pads()];pb=[min(q.GetLeft()for q in bs)-100000000,min(q.GetTop()for q in bs)-100000000,max(q.GetRight()for q in bs)-100000000,max(q.GetBottom()for q in bs)-100000000];measure[ref][angle]=(cr,pb)
hb=p.LoadBoard(str(HOST));hostrows=[]
for f in hb.GetFootprints():
 if f.GetLayer()!=p.F_Cu:continue
 x,y,X,Y=[v/1e6-100 for v in bounds(f,p.F_CrtYd)]
 if X<20 or x>24 or Y<1 or y>19:continue
 hostrows.append({'ref':f.GetReference(),'xy':[x,y,X,Y],'Z':[2.26,2.71]if f.GetReference()=='J2001'else[2.26,7.54]})
attempts=[];solution=None
for side in ['F','B']:
 model=cp_model.CpModel();refs=sorted(selected|({'J2002'}if side=='F'else set()));vars={};xs=[];ys=[]
 for ref in refs:
  x=model.NewIntVar(0,W,'x_'+ref);y=model.NewIntVar(0,H,'y_'+ref);opts=[]
  for angle,(cr,pb)in measure[ref].items():
   w=math.ceil((cr[2]-cr[0])/STEP);h=math.ceil((cr[3]-cr[1])/STEP);active=model.NewBoolVar(ref+'_'+str(angle));opts.append((angle,active,w,h,cr,pb));xs.append(model.NewOptionalFixedSizeIntervalVar(x,w+GAP,active,'ix_'+ref+str(angle)));ys.append(model.NewOptionalFixedSizeIntervalVar(y,h+GAP,active,'iy_'+ref+str(angle)))
   model.Add(x>=max(0,math.ceil((500000+cr[0]-pb[0])/STEP))).OnlyEnforceIf(active);model.Add(x<=min(W-w,math.floor((16000000-500000+cr[0]-pb[2])/STEP))).OnlyEnforceIf(active)
   model.Add(y>=max(0,math.ceil((500000+cr[1]-pb[1])/STEP))).OnlyEnforceIf(active);model.Add(y<=min(H-h,math.floor((6000000-500000+cr[1]-pb[3])/STEP))).OnlyEnforceIf(active)
   # Reserve the unchanged front holder's F-side strip, with 0.05mm gap.
   model.Add(x>=250).OnlyEnforceIf(active)
   if ref in ['U910','J2002']:
    cx,cy=(12.1,3.0)if ref=='U910'else(3.175,1.6);model.Add(x==round((cx*1e6+cr[0])/STEP)).OnlyEnforceIf(active);model.Add(y==round((cy*1e6+cr[1])/STEP)).OnlyEnforceIf(active)
   hpart=.17 if ref=='J2002'else heights[ref]
   for j,row in enumerate(hostrows):
    bx,by,bX,bY=row['xy'];zlo,zhi=row['Z']
    if 22.05+hpart<=bx-.2 or 22.05>=bX+.2:continue
    lo=math.floor((by-2-.2)*200);hi=math.ceil((bY-2+.2)*200);bottom=math.floor((zlo-3-.2)*200);top=math.ceil((zhi-3+.2)*200);choice=[model.NewBoolVar(f'avoid_{ref}_{angle}_{j}_{k}')for k in range(4)]
    model.Add(x+w<=lo).OnlyEnforceIf(choice[0]);model.Add(x>=hi).OnlyEnforceIf(choice[1]);model.Add(y+h<=bottom).OnlyEnforceIf(choice[2]);model.Add(y>=top).OnlyEnforceIf(choice[3]);model.AddBoolOr(choice).OnlyEnforceIf(active)
  model.AddExactlyOne(q[1]for q in opts);vars[ref]=(x,y,opts)
 model.AddNoOverlap2D(xs,ys);solver=cp_model.CpSolver();solver.parameters.max_time_in_seconds=35;solver.parameters.num_search_workers=1;solver.parameters.random_seed=7;status=solver.Solve(model);attempts.append({'SIM_port_side':side,'status':solver.StatusName(status),'time_s':solver.WallTime(),'finite_5um_grid_no_global_infeasibility_claim':True});print(attempts[-1],flush=True)
 if status in [cp_model.OPTIMAL,cp_model.FEASIBLE]:
  poses={}
  for ref,(x,y,opts)in vars.items():
   angle,active,w,h,cr,pb=next(q for q in opts if solver.Value(q[1]));poses[ref]=[(solver.Value(x)*STEP-cr[0])/1e6,(solver.Value(y)*STEP-cr[1])/1e6,angle]
  if side=='B':poses['J2002']=[3.175,4.2,0]
  poses['J2102']=[8,1.2,0];solution={'SIM_port_side':side,'poses':poses};break
assert solution,attempts
# Use fresh native source objects, preserving source component/pad identities.
board=p.BOARD();board.SetCopperLayerCount(4);board.GetDesignSettings().SetBoardThickness(p.FromMM(.4));fresh=[p.LoadBoard(str(f))for f in [SIM,POWER]];by={f.GetReference():(j,f)for j,b in enumerate(fresh)for f in b.GetFootprints()}
for net in sorted({q.GetNetname()for j,f in by.values()for q in f.Pads()}):board.Add(p.NETINFO_ITEM(board,net))
for ref,(x,y,angle)in solution['poses'].items():
 j,f=by[ref];nets={q.GetNumber():q.GetNetname()for q in f.Pads()};fresh[j].Remove(f);board.Add(f);wantB=ref=='J2102'or(ref=='J2002'and solution['SIM_port_side']=='B')
 if wantB:f.Flip(f.GetPosition(),p.FLIP_DIRECTION_LEFT_RIGHT)
 f.SetOrientationDegrees(angle);f.SetPosition(p.VECTOR2I(round((100+x)*1e6),round((100+y)*1e6)))
 if wantB:
  # Keep the row's pin numbers increasing with native U, independent of mirror API.
  ps=sorted(f.Pads(),key=lambda q:int(q.GetNumber()))
  if ps[0].GetPosition().x>ps[-1].GetPosition().x:f.SetOrientationDegrees((angle+180)%360)
 for q in f.Pads():q.SetNet(board.FindNet(nets[q.GetNumber()]))
for i,(x,y,X,Y)in enumerate([(0,0,16,0),(16,0,16,6),(16,6,0,6),(0,6,0,0)]):
 q=p.PCB_SHAPE();q.SetShape(p.SHAPE_T_SEGMENT);q.SetLayer(p.Edge_Cuts);q.SetStart(p.VECTOR2I(p.FromMM(100+x),p.FromMM(100+y)));q.SetEnd(p.VECTOR2I(p.FromMM(100+X),p.FromMM(100+Y)));board.Add(q)
p.SaveBoard(str(D/(name+'.kicad_pcb')),board)
# Local libs/project open independently. No combined schematic/routing yet.
P=POWER.parent
for f in P.iterdir():
 if f.is_dir()and(f.name.endswith('.pretty')or f.name=='project-libraries'):shutil.copytree(f,D/f.name,dirs_exist_ok=True)
 elif f.suffix=='.kicad_sym'or f.name in ['fp-lib-table','sym-lib-table','rehber-power-blade.kicad_pro']:(D/f.name.replace('rehber-power-blade',name)).write_text(f.read_text().replace('rehber-power-blade',name))
report={'status':'FINITE_GRID_17_REF_NATIVE_PLACEMENT_PILOT_NOT_ROUTED_OR_HOST_MIGRATED','attempts':attempts,'solution':solution,'source_F_courtyard_gap_mm':.05,'source_pin_copper_edge_clearance_mm':.5,'host_broad_reservation_gap_mm':.2,'body_card_mm':[16,6,.4],'world_transform':'[21.65+z,2.0+u,3.0+v]','heights_mm':heights,'height_source_U3':'Existing TPS22992RXPR RXP0008A max0.8mm + assumed0.05mm solder; official TI datasheet recorded in parent height-research.json','height_source_U910':'Retained previous1.05mm project screen','all_other_component_height_screens_retained_mm':1.35,'port_height_screen_mm':.17,'front_holder_F_strip_native_U_mm':[.8,1.2],'host_reservation_rows':hostrows,'combined_schematic_and_routes_NOT_done':True,'source_main_and_parent_candidates_NOT_changed':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):sha(f)for f in [Path(__file__),SIM,POWER,HOST]}}
(O/'placement-solution.json').write_text(json.dumps(report,indent=2)+'\n');print('Saved native merged-card placement pilot')
