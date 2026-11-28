#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import json,math
from shapely.geometry import box
from shapely.ops import unary_union
from ortools.sat.python import cp_model
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/servo-full310';p=json.loads((O/'full310-problem.json').read_text())
outer=box(2000,2000,45000,39000)
available={side:round(outer.difference(unary_union([box(*q)for q in p['exclusions']]+[box(*q['rect'])for q in p['fixed']if q['side']==side])).area)for side in ['F','B']}
areas={};model=cp_model.CpModel();fvars=[];bvars=[]
for e in p['entries']:
 rows=[]
 for i,opt in enumerate(e['options']):
  vals=[]
  for side in ['F','B']:
   shapes=[box(*q['rect'])for q in opt['members']+opt['shadows']if q['side']==side];vals.append(round(unary_union(shapes).area)if shapes else 0)
  rows.append([i,*vals])
 option=model.new_int_var(0,len(rows)-1,e['ref']+'_opt');a=model.new_int_var(0,max(v[1]for v in rows),e['ref']+'_F');b=model.new_int_var(0,max(v[2]for v in rows),e['ref']+'_B');model.add_allowed_assignments([option,a,b],rows);fvars.append(a);bvars.append(b)
 areas[e['ref']]=dict(min_total_mm2=min(v[1]+v[2]for v in rows)/1e6,options_area_um2=rows)
model.add(sum(fvars)<=available['F']);model.add(sum(bvars)<=available['B']);solver=cp_model.CpSolver();solver.parameters.max_time_in_seconds=10;solver.parameters.num_search_workers=2;status=solver.solve(model)
minimum_total=sum(v['min_total_mm2']for v in areas.values());upper=(available['F']+available['B'])/1e6
def collision(a,b):
 ext=[max(0,min(a[i+3],b[i+3])-max(a[i],b[i]))for i in range(3)];return math.prod(ext),ext
battery=[3.2,2,1.2,22.2,30,8.3];servo=[2.8,2.4,3,24,17.4,9];vol,extent=collision(battery,servo)
report=dict(status='NECESSARY_2D_AREA_AND_CURRENT_3D_CONFLICT_AUDIT',native_PCB_parts=310,entries=255,available_optimistic_area_mm2={k:v/1e6 for k,v in available.items()},minimum_total_member_shadow_area_mm2=minimum_total,combined_optimistic_available_area_mm2=upper,minimum_area_excess_mm2=minimum_total-upper,area_relaxation_status=solver.status_name(status),area_proof_scope='Fixed historical PCB bounds/exclusions/reservations and currentservoFbay. Option area only, ignores coordinate packing/proximity/copper diagonal constraints, so FEASIBLE is not a fit proof. INFEASIBLE proves this fixed2D model cannot fit; not global device impossibility.',battery_source='mechanical/v11/interface.json BAT:19x28x7.1 catalog+unqualifiedpack allowance; not latest fullBOM3D proof',battery_bounds_mm=[battery[:3],battery[3:]],current_servo_bounds_mm=[servo[:3],servo[3:]],current_servo_battery_overlap_mm3=vol,current_servo_battery_overlap_extents_mm=extent,lowered_board_back_allowance_mm=1,old_back_allowance_mm=1.4,complete_height_audit=False,wire_lead_height_unknown=True,actual_mass_g=None,full_fit_proven=False,manufacturing_ready=False,goal_achieved=False,entry_areas=areas)
(O/'volume-area-audit.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k!='entry_areas'}),flush=True)
