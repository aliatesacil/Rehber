import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""v54 packing plus host SW1 (ship/wake, B3U-1000P) moved onto the card F face.

SW201 moves to the host beside SW202 instead (see screen_host_button_relocation_v56).
SW1 only uses CHG_QON/GND; CHG_QON becomes card-internal (13 crossing nets).
SW1 is required, every other part optional, and the solver maximises placed parts.
Scenario argv[1]: b3u (native B3U-1000P) or evpbb (EVPBB1AAE000-size reserve, not a netlist change)."""
import sys
from pathlib import Path
from collections import defaultdict
import json,math,hashlib,xml.etree.ElementTree as E
import pcbnew as p
from ortools.sat.python import cp_model
ceil=lambda v:math.ceil(v-1e-8)
floor=lambda v:math.floor(v+1e-8)
SCENARIO=sys.argv[1]if len(sys.argv)>1 else'b3u';assert SCENARIO in('b3u','evpbb')
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/host-button-relocation';O.mkdir(exist_ok=True)
S=R/'hardware/v10/research/upper-flex-clearance';cp=json.loads((S/'checkpoint-check.json').read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
for f,h in cp['deliverables_sha256'].items():assert sha(R/f)==h,f
source=S/'host/rehber-v53-upper-flex.kicad_pcb';xml=S/'host/netlist.xml';doc=E.parse(xml).getroot();pages=defaultdict(set)
for c in doc.findall('./components/comp'):pages[c.find('sheetpath').get('names')].add(c.get('ref'))
refs=(pages['/power_charger/']-{'R8','R9','J1','J2'})|(pages['/power_modem_rail/']-{'C15','C16','R13'})|{'U501','C501','C502','C503'}
assert len(refs)==31 and 'SW1'in refs
allrefs={c.get('ref')for c in doc.findall('./components/comp')};nets={n.get('name'):[{'ref':q.get('ref'),'pin':q.get('pin')}for q in n.findall('node')]for n in doc.findall('./nets/net')}
cross={n:{'energy': [q for q in v if q['ref']in refs],'host':[q for q in v if q['ref']not in refs]}for n,v in nets.items()if any(q['ref']in refs for q in v)and any(q['ref']not in refs for q in v)}
assert len(cross)==13 and 'CHG_QON' not in cross
partition={'status':'FUNCTIONAL_PROPOSAL_NOT_HOST_MIGRATION','source':str(xml.relative_to(R)),'energy_refs':sorted(refs),'host_refs':sorted(allrefs-refs),'source_refs':len(allrefs),'disjoint_complete_partition':not(refs&(allrefs-refs))and refs|(allrefs-refs)==allrefs,'crossing_nets':cross,'interfaces':{'upper_logic_power':['BB_EN','CHARGE_ALLOW','CHG_INT','CHG_STAT','GND','MOTOR_3V0','PRE_3V8','PWR_SCL','PWR_SDA','SYS'],'local_charge_wake':['CHARGE_5V','BAT_PACK','BAT_NTC','GND']},'local_contacts_NOT_moved_to_high_card':['J1','J2'],'SW1_on_card_F_face':True,'upper_load_decoupling_and_pullups_NOT_on_energy_card':['C15','C16','R13','R8','R9'],'source_sha256':{str(xml.relative_to(R)):sha(xml)}}
(O/'partition-plan.json').write_text(json.dumps(partition,indent=2)+'\n')
b=p.LoadBoard(str(source));fps={f.GetReference():f for f in b.GetFootprints()};STEP=50000;scale=1e6/STEP;X0=2;Y0=31.35;W=20.8;H=8.05;GAP=.05
measure={}
for ref in sorted(refs):
 f=fps[ref];measure[ref]=[]
 for side in ['F','B']:
  want=p.F_Cu if side=='F'else p.B_Cu
  if f.GetLayer()!=want:f.Flip(f.GetPosition(),False)
  for angle in[0,90]:
   f.SetOrientationDegrees(angle);f.SetPosition(p.VECTOR2I(100000000,100000000));gs=[q.GetBoundingBox()for q in f.GraphicalItems()if q.GetLayer()==(p.F_CrtYd if side=='F'else p.B_CrtYd)];assert gs,ref
   cr=[(min(q.GetLeft()for q in gs)-100000000)/1e6,(min(q.GetTop()for q in gs)-100000000)/1e6,(max(q.GetRight()for q in gs)-100000000)/1e6,(max(q.GetBottom()for q in gs)-100000000)/1e6]
   ps=[q.GetBoundingBox()for q in f.Pads()if q.GetNumber()];pb=[(min(q.GetLeft()for q in ps)-100000000)/1e6,(min(q.GetTop()for q in ps)-100000000)/1e6,(max(q.GetRight()for q in ps)-100000000)/1e6,(max(q.GetBottom()for q in ps)-100000000)/1e6]
   measure[ref].append({'side':side,'angle':angle,'court':cr,'pad':pb})
fixed_blocks={'L1':('F',90,2.5,31.65),'U1':('F',0,6.8,31.65),'Q1':('B',0,18.35,35.3),'R7':('B',0,16.85,36.4),'L2':('F',0,14.85,31.65),'U2':('F',0,18.25,31.65)}
model=cp_model.CpModel();variables={};intervals={s:([],[])for s in['F','B']}
# World obstacles: untouched v52 vertical FPC notch, conservative whole speaker
# courtyard under the B face, and port space with no selected connector/padmap.
obstacles={'F':[('upper_port',[11.6,35.2,20.1,38.7])], 'B':[('local_port',[8.0,34.0,10.0,37.4]),]}
for side,obs in obstacles.items():
 for label,(a,c,z,t)in obs:
  x=round((a-X0)*scale);y=round((c-Y0)*scale);w=ceil((z-a)*scale);h=ceil((t-c)*scale);intervals[side][0].append(model.NewFixedSizeIntervalVar(x,w,'obsx'+side+label));intervals[side][1].append(model.NewFixedSizeIntervalVar(y,h,'obsy'+side+label))
regions=[(2,31.35,20.55,39.4),(2,35,22.8,39.4)]
low_B_refs={'C1','C12','C2','C25','C3','C503','R1','R10','R2','R3','R4','R7','R5','R6','U501'}
# B3U-1000P is top-actuated: F face only (body 1.2 within the F bound, actuator tip 0.4 enters the case opening).
measure['SW1']=[m for m in measure['SW1']if m['side']=='F']
if SCENARIO=='evpbb':
 # tactile-evpbb-candidate reserve 3.754x2.454; pads +/-1.325 x +/-0.375 with 0.55 squares.
 for m in measure['SW1']:
  w=(1.877,1.227)if m['angle']==0 else(1.227,1.877);m['court']=[-w[0],-w[1],w[0],w[1]];m['pad']=[-1.6,-.65,1.6,.65]if m['angle']==0 else[-.65,-1.6,.65,1.6]
for ref,opts in measure.items():
 x=model.NewIntVar(0,round(W*scale),'x'+ref);y=model.NewIntVar(0,round(H*scale),'y'+ref);sel=[]
 for k,m in enumerate(opts):
  cr,pb=m['court'],m['pad'];w=ceil((cr[2]-cr[0])*scale);h=ceil((cr[3]-cr[1])*scale);active=model.NewBoolVar(ref+str(k));sel.append(active)
  if ref in fixed_blocks:
   side,angle,xx,yy=fixed_blocks[ref]
   if m['side']==side and m['angle']==angle:
    model.Add(active==1);model.Add(x==round((xx-X0)*scale));model.Add(y==round((yy-Y0)*scale))
   else:model.Add(active==0)
  if m['side']=='B'and ref not in low_B_refs:
   ox0,oy0,ox1,oy1=4.9,30.,18.3,38.2
   away=[model.NewBoolVar(ref+str(k)+'speaker'+str(j))for j in range(4)]
   for a in away:model.Add(a<=active)
   model.Add(x+w+ceil(GAP*scale)<=floor((ox0-X0)*scale)).OnlyEnforceIf(away[0]);model.Add(x>=ceil((ox1-X0+GAP)*scale)).OnlyEnforceIf(away[1])
   model.Add(y+h+ceil(GAP*scale)<=floor((oy0-Y0)*scale)).OnlyEnforceIf(away[2]);model.Add(y>=ceil((oy1-Y0+GAP)*scale)).OnlyEnforceIf(away[3])
   model.AddBoolOr(away).OnlyEnforceIf(active)
  regionsel=[]
  for ri,(a0,b0,c0,d0)in enumerate(regions):
   inside=model.NewBoolVar(ref+str(k)+'region'+str(ri));regionsel.append(inside);model.Add(inside<=active)
   model.Add(x>=ceil((a0-X0+max(.3,.5+cr[0]-pb[0]))*scale)).OnlyEnforceIf(inside)
   model.Add(y>=ceil((b0-Y0+max(.3,.5+cr[1]-pb[1]))*scale)).OnlyEnforceIf(inside)
   model.Add(x<=floor((c0-X0-max(.3+w/scale,.5-cr[0]+pb[2]))*scale)).OnlyEnforceIf(inside)
   model.Add(y<=floor((d0-Y0-max(.3+h/scale,.5-cr[1]+pb[3]))*scale)).OnlyEnforceIf(inside)
  model.Add(sum(regionsel)==active)
  model.Add(x>=ceil(max(.3,.5+cr[0]-pb[0])*scale)).OnlyEnforceIf(active);model.Add(y>=ceil(max(.3,.5+cr[1]-pb[1])*scale)).OnlyEnforceIf(active)
  model.Add(x<=floor(min(W-.3-w/scale,W-.5+cr[0]-pb[2])*scale)).OnlyEnforceIf(active);model.Add(y<=floor(min(H-.3-h/scale,H-.5+cr[1]-pb[3])*scale)).OnlyEnforceIf(active)
  # Original lower-left chamfer: world y-x<=35. The rectangle's worst corner
  # and actual pad rectangle both remain inside required edge margins.
  model.Add(y+h-x<=floor((35+X0-Y0-.3*math.sqrt(2))*scale)).OnlyEnforceIf(active)
  model.Add(y-x<=floor((35+X0-Y0-.5*math.sqrt(2)+cr[1]-cr[0]-pb[3]+pb[0])*scale)).OnlyEnforceIf(active)
  for axis,size,iv in[(x,w,intervals[m['side']][0]),(y,h,intervals[m['side']][1])]:iv.append(model.NewOptionalFixedSizeIntervalVar(axis,size+ceil(GAP*scale),active,ref+m['side']+str(k)+str(size)))
 model.Add(sum(sel)==1 if ref=='SW1'else sum(sel)<=1);variables[ref]=(x,y,sel)
for side,(xs,ys)in intervals.items():model.AddNoOverlap2D(xs,ys)
# Interchangeable SHAPES only: a 2D packing symmetry rule, not an electrical
# proximity/stability claim. Every component retains its original value/nets.
shape_groups=defaultdict(list)
low_B_refs={'C1','C12','C2','C25','C3','C503','R1','R10','R2','R3','R4','R7','R5','R6','U501'}
for ref,opts in measure.items():
 if ref in fixed_blocks:continue
 key=(ref in low_B_refs,tuple((q['side'],q['angle'],tuple(round(v,5)for v in q['court']),tuple(round(v,5)for v in q['pad']))for q in opts))
 shape_groups[key].append(ref)
for group in shape_groups.values():
 if len(group)<2:continue
 def rank(ref):
  x,y,sel=variables[ref];return x+round(W*scale+1)*y+1000000*sum(a for a,q in zip(sel,measure[ref])if q['side']=='B')
 pass  # ordering needs reification once placement is optional

model.Maximize(sum(sum(v[2])for v in variables.values()));solver=cp_model.CpSolver();solver.parameters.max_time_in_seconds=45;solver.parameters.num_search_workers=4;solver.parameters.random_seed=54
status=solver.Solve(model);label=solver.StatusName(status);placements={}
if status in[cp_model.FEASIBLE,cp_model.OPTIMAL]:
 for ref,(x,y,sel)in variables.items():
  if not any(solver.Value(a)for a in sel):continue
  m=next(q for q,a in zip(measure[ref],sel)if solver.Value(a));cx=X0+solver.Value(x)/scale-m['court'][0];cy=Y0+solver.Value(y)/scale-m['court'][1];placements[ref]={'XY_mm':[cx,cy],'side':m['side'],'angle':m['angle'],'court_mm':[X0+solver.Value(x)/scale,Y0+solver.Value(y)/scale,X0+solver.Value(x)/scale+m['court'][2]-m['court'][0],Y0+solver.Value(y)/scale+m['court'][3]-m['court'][1]]}
report={'scenario':SCENARIO,'status':label,'placed':len(placements),'unplaced':sorted(set(refs)-set(placements)),'finite_grid_mm':.05,'solve_limit_seconds':45,'wall_time_seconds':solver.WallTime(),'refs':sorted(refs),'placements':placements,'nominal_B_F_Z_mm':[7.05,7.65],'B_plane_screen_mm':[7.01,7.09],'F_plane_screen_mm':[7.51,7.79],'low_B_under_speaker_refs':sorted(low_B_refs),'low_B_height_bound_mm':.6,'F_height_bound_mm':1.2,'height_bounds_are_project_constraints_NOT_vendor_qualification':True,'speaker_body_max_plus_mount_Z_mm':6.14,'local_port_assembled_height_limit_mm':.65,'local_port_height_is_constraint_NOT_selected_mating_part':True,'board_outline_world_mm':[[2,31.35],[20.55,31.35],[20.55,35.0],[22.8,35.0],[22.8,39.4],[4.4,39.4],[2,37]],'board_mm_thickness':.6,'obstacles_world_mm':obstacles,'fixed_switching_blocks_court_origins_world_mm':fixed_blocks,'same_face_court_gap_mm':.05,'pad_edge_mm':.5,'court_edge_mm':.3,'source_court_total_area_mm2':sum((v[0]['court'][2]-v[0]['court'][0])*(v[0]['court'][3]-v[0]['court'][1])for v in measure.values()),'native_or_mechanical_adopted':False,'not_a_proof_all_partitions_impossible_if_infeasible':True,'source_sha256':{str(q.relative_to(R)):sha(q)for q in[source,xml,Path(__file__).resolve(),O/'partition-plan.json']},'goal_complete':False};(O/('card-SW1-'+SCENARIO+'.json')).write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k not in['placements','source_sha256','refs','obstacles_world_mm']},indent=2))
