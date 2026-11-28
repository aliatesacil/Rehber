import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Necessary area screen and an explicitly unselected strap-battery PCB study.

No native PCB, mechanical model, battery capacity or accepted architecture is
changed. All 310 native physical parts and all electrical rules are retained.
"""
from pathlib import Path
import copy, hashlib, json
from shapely.geometry import box
from shapely.ops import unary_union
from ortools.sat.python import cp_model
from servo_study_edge_constraints import allowed_origins

R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/servo-full310'
read=lambda p:json.loads(p.read_text())
p=read(O/'full310-problem.json')
areas=read(O/'volume-area-audit.json')['entry_areas']
outer=box(2000,2000,45000,39000)
rows=[]
models={}
models['current_internal_battery_and_servo']=p
models['historical_internal_battery_without_any_servo_bay']=copy.deepcopy(p)
models['historical_internal_battery_without_any_servo_bay']['fixed']=p['fixed'][:-1]
study=copy.deepcopy(p)
study['fixed']=p['fixed'][:-1]
study['exclusions']=[[2000,2000,24500,17300]]+p['exclusions'][1:]
study['edge_revision']='UNSELECTED_STRAP_BATTERY_SERVO_CUTOUT'
study['scope']='UNSELECTED STRAP-BATTERY architecture study only: no native PCB or mechanical assembly changed; battery relocation, exit/FPC/PCM/NTC/strap enclosure and extra mass unresolved. All310 parts and104proximity/7gap/3hard rules retained. Existing battery FPC reservation retained conservatively, not claimed compatible with strap routing.'
study['architecture_selected']=False
study['servo_origin_nominal_study_mm']=[2.8,1.8,3]
study['servo_bay_nominal_study_mm']=[[2.3,1.3,3],[24.5,17.3,9]]
study['servo_shift_y_mm']=-0.6
study['servo_bay_clearance_to_historical_STOP_reserve_mm']=0.098
study['servo_to_wall_and_linkage_qualified']=False
study['battery_inside_main_body']=False
study['main_body_outer_target_mm']=[47,41,9.85]
study['source_sha256'].update({str(f.relative_to(R)):hashlib.sha256(f.read_bytes()).hexdigest() for f in [Path(__file__),R/'scripts/common/servo_study_edge_constraints.py',O/'full310-problem.json']})
models['unselected_strap_battery_study']=study
for name,m in models.items():
    available={s:round(outer.difference(unary_union([box(*q) for q in m['exclusions']]+[box(*q['rect']) for q in m['fixed'] if q['side']==s])).area) for s in ['F','B']}
    model=cp_model.CpModel();summands={s:[] for s in ['F','B']}
    for e in m['entries']:
        table=areas[e['ref']]['options_area_um2']
        opt=model.new_int_var(0,len(table)-1,e['ref']+'_opt')
        vs=[model.new_int_var(0,max(t[i] for t in table),e['ref']+'_'+str(i)) for i in [1,2]]
        model.add_allowed_assignments([opt,*vs],table)
        for s,v in zip(['F','B'],vs):summands[s].append(v)
    for s in ['F','B']:model.add(sum(summands[s])<=available[s])
    solver=cp_model.CpSolver();solver.parameters.max_time_in_seconds=10;solver.parameters.num_search_workers=2
    result=solver.solve(model)
    minarea=sum(min(v[1]+v[2] for v in areas[e['ref']]['options_area_um2']) for e in m['entries'])
    rows.append(dict(name=name,area_relaxation_status=solver.status_name(result),minimum_required_mm2=minarea/1e6,optimistic_available_mm2={s:v/1e6 for s,v in available.items()},total_mm2=sum(available.values())/1e6,necessary_area_margin_mm2=(sum(available.values())-minarea)/1e6,full_fit=False,manufacturing_ready=False))
assert rows[0]['area_relaxation_status']=='INFEASIBLE'
assert rows[1]['area_relaxation_status']=='INFEASIBLE'
assert study['entries']==p['entries'] and study['functional_points']==p['functional_points']
for key in ['functional_pairs','functional_gaps','hard_nonoverlap_pairs']:assert study[key]==p[key]
assert study['fixed']==p['fixed'][:-1]
domains={e['ref']:[len(allowed_origins(study,e,o)) for o in e['options']] for e in study['entries']}
report=dict(status='ARCHITECTURE_NECESSARY_SCREEN_NOT_SELECTED',variants=rows,all_310_parts_retained=True,all_104_functional_pairs_retained=True,all_7_gaps_and_3_hard_pairs_retained=True,all_prior_fixed_reservations_retained_in_study=True,nrf_F_only_and_full_ground_shadow_retained=True,study_domain_empty_refs=[r for r,v in domains.items() if not any(v)],study_option_domain_cells=domains,complete_height_audit=False,missing_entry_height_count=sum('height_max_mm' not in e or e['height_max_mm'] is None for e in p['entries']),unknown_new_lead_heights=['J1401','J1402'],architecture_selected=False,native_board_changed=False,battery_capacity_changed=False,closed_body_target_mm=[47,41,9.85],existing_mass_budget_g=56,additional_strap_enclosure_mass_g=None,total_mass_measured_g=None,pinch_or_durability_proven=False,goal_complete=False)
(O/'unselected-strap-battery-problem.json').write_text(json.dumps(study,indent=2)+'\n')
(O/'architecture-screen.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k!='study_option_domain_cells'}),flush=True)
