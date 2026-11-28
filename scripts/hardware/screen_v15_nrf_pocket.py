import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Typed shadow/physical obstacle screen; no physical reservation is shrunk.
Ground copper may share the servo's component-only bay; full opposite-face
shadow is retained against all physical components and all other reservations.
"""
from pathlib import Path
import copy,hashlib,json,math
from ortools.sat.python import cp_model
from placement_origins import allowed_origins
from placement_fixed_union import disjoint_union
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'servo-nrf-pocket';read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
p=read(O/'all310-rear-options.json');e=next(e for e in p['entries']if e['ref']=='U901');bd=(2000,2000,45000,39000)
area=lambda rs,b:sum((c-a)*(d-c1)for a,c1,c,d in disjoint_union(rs,b))
cap={s:43000*37000-area(p['exclusions']+[v['rect']for v in p['fixed']if v['side']==s],bd)for s in ['F','B']}
# Native servo keepout permits copper. Preserve that exact distinction rather
# than removing module ground shadow or treating a metal servo as a component.
source=B/'servo-camera-circuit/full-candidate/rehber-v12-servo.kicad_pcb';native=source.read_text();token='(tracks allowed)\n\t\t\t(vias allowed)\n\t\t\t(pads allowed)\n\t\t\t(copperpour allowed)\n\t\t\t(footprints not_allowed)';assert token in native
counts=[]
for i,o in enumerate(e['options']):
 m=copy.deepcopy(p);ent=copy.deepcopy(e)
 if o['side']=='B':
  ent['region']=o['option_region_um'];m['fixed']=[v for v in m['fixed']if v['ref']!='SERVO_BAY_F']
 cells=allowed_origins(m,ent,o)
 # U901's B physical member is still constrained by everyB reservation and
 # both-face PCB hole; only its F copper-ground shadow is allowed in bay.
 counts.append(dict(option=i,side=o['side'],cells=cells))
assert all(not d['cells']for d in counts[:4]) and all(d['cells']for d in counts[4:])
servo=next(v for v in p['fixed']if v['ref']=='SERVO_BAY_F')['rect'];credit=e['options'][4]['w']*e['options'][4]['h'];assert credit==148687616
for row in counts[4:]:
 o=e['options'][row['option']]
 for a,b,c,d in row['cells']:
  assert a>=servo[0]and c+o['w']<=servo[2]and b>=servo[1]and d+o['h']<=servo[3]
 # Every admissible backside pocket pose keeps the entireFshadow in the bay;
 # thus subtracting its full area in a relaxation does not remove the shadow.
model=cp_model.CpModel();sums={s:[]for s in ['F','B']};min_total=0;nrfback=None;tables={}
for v in p['entries']:
 rows=[]
 for i,o in enumerate(v['options']):
  vals=[area([q['rect']for q in o['members']+o['shadows']if q['side']==s],(0,0,o['w'],o['h']))for s in ['F','B']];rows.append([i,*vals,int(v['ref']=='U901'and o['side']=='B')])
 tables[v['ref']]=rows;min_total+=min(r[1]+r[2]for r in rows)
 opt=model.new_int_var(0,len(rows)-1,v['ref']+'_opt');a=[model.new_int_var(0,max(r[i]for r in rows),v['ref']+'_'+str(i))for i in [1,2]];back=model.new_bool_var(v['ref']+'_back_credit')
 model.add_allowed_assignments([opt,*a,back],rows)
 if v['ref']=='U901':
  model.add_allowed_assignments([opt],[[r['option']]for r in counts if r['cells']]);nrfback=back
 for s,x in zip(['F','B'],a):sums[s].append(x)
model.add(sum(sums['F'])-credit*nrfback<=cap['F']);model.add(sum(sums['B'])<=cap['B'])
solver=cp_model.CpSolver();solver.parameters.max_time_in_seconds=10;solver.parameters.num_search_workers=2;status=solver.solve(model)
assert solver.status_name(status)=='INFEASIBLE' and min_total-sum(cap.values())-credit==161328440
# Conservative graph-closure check on an unimplemented upperFPC option:
# retain every same-face pair on the SAME board plane, never disguise upper
# and lower surfaces with the same F letter or ignore the5.65mm vertical step.
refs={v['ref']for v in p['entries']};adj={r:set()for r in refs}
for rule in p['functional_pairs']:
 if rule['same_face']:
  a,b=[p['functional_points'][rule[k]]['entry']for k in ['from','to']]
  if a in refs and b in refs:adj[a].add(b);adj[b].add(a)
upper_candidates={v['ref']for v in p['entries']if v['ref'].startswith('R')and len(v['options'][0]['members'])==1 and not v['options'][0]['shadows']}
seen=set();eligible=set();rejected=[]
for r in refs:
 if r in seen:continue
 stack=[r];group=set()
 while stack:
  q=stack.pop()
  if q in group:continue
  group.add(q);stack.extend(adj[q]-group)
 seen|=group
 if group<=upper_candidates:eligible|=group
 elif group&upper_candidates:rejected.append(sorted(group))
# This only bounds possiblearea; exactresistor height/SKU/FPC support and all
# interconnectbanks are unqualified and no placement credit is taken here.
upper_area=sum(min(t[1]+t[2]for t in tables[r])for r in eligible)/1e6
upper_stack=dict(battery_top_mm=8.3,clearance_allocation_mm=.1,FPC_nominal_mm=.11,stiffener_nominal_mm=.1,manufacturer_combined_positive_tolerance_mm=.05,max_board_top_mm=8.66,roof_underside_mm=9.25,required_roof_clearance_mm=.1,max_assembled_part_height_mm=.49,exact_resistor_capacitor_SKUs_qualified=False,interconnect_and_board_support_reserved=False,architecture_applied=False)
files=[Path(__file__),O/'all310-rear-options.json',O/'native-option-check.json',source,R/'scripts/common/placement_origins.py',R/'scripts/common/placement_fixed_union.py']
d=dict(status='NATIVE_REAR_DOMAIN_OPENED_BUT_SINGLE_BOARD_STILL_INFEASIBLE',all310_preserved=True,all104proximity_7gap_3hard_rules_preserved=True,nrf_domains_with_typed_copper_shadow=counts,all4originalFdomains_empty=True,all4newBdomains_nonempty=True,full_ground_shadow_area_each_option_mm2=credit/1e6,full_ground_shadow_not_removed=True,ground_shadow_Cu_only_overlap_servo_comp_only_keepout=True,minimum_required_member_shadow_mm2=min_total/1e6,base_available_mm2={s:x/1e6 for s,x in cap.items()},conditional_ground_shadow_overlap_credit_mm2=credit/1e6,remaining_necessary_area_deficit_mm2=161.32844,typed_area_relaxation_status=solver.status_name(status),full_coordinate_solver_not_run=True,J701_old_F_domain_still_empty=True,upper_FPC_resistor_only_graph_eligible_refs=sorted(eligible),upper_FPC_resistor_only_optimistic_liftable_area_mm2=upper_area,upper_FPC_rejected_connected_groups=rejected,upper_FPC_stack_screen=upper_stack,upper_FPC_full_BOM_mating_current_signal_return_RF_and_assembly_qualified=False,all_component_height_audit_complete=False,native_full_candidate_changed=False,full_fit=False,actual_mass_g=None,physical_test=False,goal_complete=False,source_sha256={str(f.relative_to(R)):sha(f)for f in files})
(O/'typed-area-domain-check.json').write_text(json.dumps(d,indent=2)+'\n');print('PASS4Bdomains opened;fullshadow kept;singleboard deficit161.32844mm2;optimistic same-board-closure resistor lift',upper_area,'mm2;upperFPC unqualified/notapplied.',flush=True)
