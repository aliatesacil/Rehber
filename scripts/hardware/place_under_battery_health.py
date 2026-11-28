import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import json,hashlib
from ortools.sat.python import cp_model
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/under-battery-health';assert not(O/'review-manifest.json').exists(),'Frozen stage';geometry=json.loads((O/'geometry.json').read_text());m=cp_model.CpModel();W,H,edge=17000,25000,350;choices={};xx=[];yy=[]
fixed={'J1902':(4350,400,0),'D1552':(400,4500,0),'D1551':(7250,5100,0),'D1553':(11150,4500,0),'U1501':(6000,9200,0),'U1502':(9400,12600,0),'U1561':(2500,15500,0),'U1506':(13000,15500,0)}
centers={}
for e in geometry['entries']:
 ref=e['ref'];opts=[];cx=m.new_int_var(0,2*W,'cx'+ref);cy=m.new_int_var(0,2*H,'cy'+ref);centers[ref]=(cx,cy)
 for rot in [0,1]:
  w,h=(e['width_um'],e['height_um']) if not rot else(e['height_um'],e['width_um']);v=m.new_bool_var(ref+str(rot));x=m.new_int_var(edge,W-edge-w,'x');y=m.new_int_var(edge,H-edge-h,'y')
  xx.append(m.new_optional_fixed_size_interval_var(x,w,v,'x'));yy.append(m.new_optional_fixed_size_interval_var(y,h,v,'y'));m.add(cx==2*x+w).only_enforce_if(v);m.add(cy==2*y+h).only_enforce_if(v);opts.append((v,x,y,rot,w,h))
  if ref not in ['J1902','D1551','D1552','D1553']:m.add(y>=9000).only_enforce_if(v)
  if ref in fixed:
   fx,fy,fr=fixed[ref];m.add(v==int(rot==fr))
   if rot==fr:m.add(x==fx);m.add(y==fy)
 m.add_exactly_one(q[0] for q in opts);choices[ref]=opts
for px,py in [(0,0),(15700,0),(0,23700),(15700,23700)]:xx.append(m.new_fixed_size_interval_var(px,1300,'postX'));yy.append(m.new_fixed_size_interval_var(py,1300,'postY'))
m.add_no_overlap_2d(xx,yy)
near={'U1501':['C1501','C1503','C1505'],'U1502':['C1511','C1512','C1513','Y1501'],'U1561':['C1561','C1562','C1563'],'U1506':['C1520','C1521']}
for ref,caps in near.items():
 for cap in caps:
  dx=m.new_int_var(0,2*W,'dx');dy=m.new_int_var(0,2*H,'dy');m.add_abs_equality(dx,centers[ref][0]-centers[cap][0]);m.add_abs_equality(dy,centers[ref][1]-centers[cap][1]);m.add(dx+dy<=8000)
s=cp_model.CpSolver();s.parameters.max_time_in_seconds=45;s.parameters.num_search_workers=4;s.parameters.random_seed=19;status=s.status_name(s.solve(m));assert status in ['OPTIMAL','FEASIBLE'],status
report={'status':status,'board_mm':[17,25,.3],'face':'B','fixed_optics_not_algorithm_qualified':True,'max_selected_component_center_L1_proximity_mm':4,'proximity_pairs':near,'not_trace_length_or_power_integrity_qualification':True,'placements':[{'ref':ref,'x':s.value(x),'y':s.value(y),'rotation_deg':rot*90,'width_um':w,'height_um':h} for ref,opts in choices.items() for v,x,y,rot,w,h in opts if s.value(v)],'source_sha256':{str(Path(__file__).relative_to(R)):hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),str((O/'geometry.json').relative_to(R)):hashlib.sha256((O/'geometry.json').read_bytes()).hexdigest()},'physical_test':False,'goal_complete':False}
(O/'placement.json').write_text(json.dumps(report,indent=2)+'\n');print('PLACED45_B_NATIVE_COORDINATES_RECORDED')
