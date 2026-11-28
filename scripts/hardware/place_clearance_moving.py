import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import json,os,hashlib,subprocess
from ortools.sat.python import cp_model
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/front-socket-clearance-moving';assert not(O/'review-manifest.json').exists(),'Frozen stage'
env={**os.environ,'LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu','PYTHONPATH':'/tmp/rehber-build-tools/kicad/usr/lib/python3/dist-packages','QT_QPA_PLATFORM':'offscreen'}
subprocess.run([str(R/'.tools/placement-python/bin/python'),str(R/'scripts/hardware/prepare_clearance_moving.py')],env=env,check=True)
geometry=json.loads((O/'geometry.json').read_text());entries=geometry['entries']
W,H,edge=21700,15200,300;m=cp_model.CpModel();rectangles={'F':([],[]),'B':([],[])};choices={}
for e in entries:
 opts=[]
 for side in e['allowed_faces']:
  for rot in ([1]if e['ref']=='J701'else range(4)if e['ref']in ['U1801','C1801','C1802']else [0,1]):
   margin=350 if e['ref'].startswith('R')else edge
   w,h=(e['width_um'],e['height_um'])if rot%2==0 else(e['height_um'],e['width_um'])
   if w>W-2*margin or h>H-2*margin:continue
   v=m.new_bool_var(e['ref']+side+str(rot));x=m.new_int_var(margin,W-margin-w,e['ref']+side+str(rot)+'x');y=m.new_int_var(margin,H-margin-h,e['ref']+side+str(rot)+'y')
   m.add(x+y+w+h<=W+H-2000-(495 if margin==350 else 425)).only_enforce_if(v)
   if side=='B':m.add(y+h<=14550).only_enforce_if(v)
   if e['ref']=='J701':m.add(x==300).only_enforce_if(v);m.add(y==325).only_enforce_if(v)
   ix=m.new_optional_fixed_size_interval_var(x,w,v,'x');iy=m.new_optional_fixed_size_interval_var(y,h,v,'y');rectangles[side][0].append(ix);rectangles[side][1].append(iy);opts.append((v,x,y,side,rot,w,h))
 m.add_exactly_one(o[0]for o in opts);choices[e['ref']]=opts
# Conservative nominal 2.5mm entry/tool strip; not full mating proof.
rectangles['F'][0].append(m.new_fixed_size_interval_var(5204,2500,'entryX'))
rectangles['F'][1].append(m.new_fixed_size_interval_var(325,14554,'entryY'))
l,t,r,b=geometry['motion_keepout_um'];coilX=m.new_fixed_size_interval_var(l,r-l,'coilKeepX');coilY=m.new_fixed_size_interval_var(t,b-t,'coilKeepY')
# Obstacles may overlap one another; compare each with component intervals only.
m.add_no_overlap_2d([*rectangles['F'][0][:-1],coilX],[*rectangles['F'][1][:-1],coilY])
for xx,yy in rectangles.values():m.add_no_overlap_2d(xx,yy)
# Put the two tallest known geometry reservations on B; keep their relation stable.
# Their nominal/unknown assembled heights are NOT established by this XY model.
m.add(sum(v for v,x,y,s,rot,w,h in choices['U1801']if s=='B')==1)
padWorld={}
for ref,numbers in [('U1801',['2','3']),('C1801',['1']),('C1802',['1'])]:
 for number in numbers:
  xx=m.new_int_var(0,W,ref+number+'padX');yy=m.new_int_var(0,H,ref+number+'padY');padWorld[ref,number]=(xx,yy)
  for v,x,y,side,rot,w,h in choices[ref]:
   off=geometry['power_pad_options_um'][ref][side+str(rot)][number];m.add(xx==x+off[0]).only_enforce_if(v);m.add(yy==y+off[1]).only_enforce_if(v)
 if ref=='C1801':m.add(sum(v for v,x,y,s,rot,w,h in choices[ref]if s=='B')==1)
 if ref=='C1802':m.add(sum(v for v,x,y,s,rot,w,h in choices[ref]if s=='F')==1)
for ref in ['C1801','C1802']:
 alternatives=[]
 for number in ['2','3']:
  dx=m.new_int_var(0,W,'dx');dy=m.new_int_var(0,H,'dy');m.add_abs_equality(dx,padWorld[ref,'1'][0]-padWorld['U1801',number][0]);m.add_abs_equality(dy,padWorld[ref,'1'][1]-padWorld['U1801',number][1]);selected=m.new_bool_var('near'+ref+number);m.add(dx+dy<=1498).only_enforce_if(selected);alternatives.append(selected)
 m.add_bool_or(alternatives)
# Concrete short-connection candidate: bulk on B, bypass on F; a via path is
# required and is NOT qualified by these XY constraints. Retain old strict
# same-face target outcome separately, do not call it satisfied.
fixedPower={'U1801':('B',0,11800,6446),'C1801':('B',2,9146,11896),'C1802':('F',0,11500,12221)}
for ref,(side,rotation,px,py)in fixedPower.items():
 for v,x,y,s,rot,w,h in choices[ref]:
  keep=s==side and rot==rotation;m.add(v==int(keep))
  if keep:m.add(x==px);m.add(y==py)
solver=cp_model.CpSolver();solver.parameters.max_time_in_seconds=50;solver.parameters.num_search_workers=4;solver.parameters.random_seed=7
status=solver.status_name(solver.solve(m));result={'status':status,'board_mm':[21.7,15.2],'board_rear_right_chamfer_mm':2.0,'sampled_front_coil_keepout_um':geometry['motion_keepout_um'],'B_rear_courtyard_limit_um':14550,'J701_F_front_side_rot90_with_nominal_entry_strip':True,'proposed_global_board_origin_mm':[23.25,24.6,2.85],'edge_reservation_um':edge,'resistor_edge_reservation_um':350,'rectangle_extra_um':4,'entries':entries,'SiP_bulk_B_bypass_F_pin2_or3_L1_target_um':1500,'bypass_via_path_required_and_unqualified':True,'pad_rounding_solver_guard_um':2,'three_dimensional_height_constraints_in_solver':False,'connector_lead_access_strip_in_solver':True,'entry_strip_um':[5204,325,7704,14879],'physical_test':False,'goal_complete':False}
assert status in ['FEASIBLE','OPTIMAL'],status
result['solver_placements']=[{'ref':ref,'x':solver.value(x),'y':solver.value(y),'side':side,'rot':rot,'w':w,'h':h}for ref,opts in choices.items()for v,x,y,side,rot,w,h in opts if solver.value(v)]

result['changed_capacitors']=[];result['source_cap_substitutions_retained']=['C'+str(i)for i in [703,706,709,*range(710,720)]];result['new_capacitor_MPN']='C0603X5R1A104K030BC';result['supplier_thickness_max_mm']=.33;result['source_sha256']=geometry['source_sha256']
for f in ['place_clearance_moving.py','apply_clearance_moving.py']:result['source_sha256']['scripts/'+f]=hashlib.sha256((R/'scripts'/_script_path(f)).read_bytes()).hexdigest()
(O/'solver-check.json').write_text(json.dumps(result,indent=2)+'\n');subprocess.run([str(R/'.tools/placement-python/bin/python'),str(R/'scripts/hardware/apply_clearance_moving.py')],env=env,check=True)
