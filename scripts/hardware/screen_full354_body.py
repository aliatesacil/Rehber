import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Extend the inherited necessary-area bound to the actual354-ref circuit.

This is a relaxation, not a routed or physical-fit proof. All old reservations,
proximity rules and module ground shadows remain. New health shadows/placement
constraints are optimistically omitted; that cannot invalidate a negative bound.
"""
from pathlib import Path
import os,json,copy,csv,hashlib,xml.etree.ElementTree as E
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/rehber-full354-'+k.lower())
from placement_fixed_union import disjoint_union
from shapely.geometry import box
from shapely.ops import unary_union
from ortools.sat.python import cp_model
import pcbnew as p
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';S=B/'servo-nrf-pocket';N=B/'wrist-vitals/crystal';O=B/'body-full354';O.mkdir(exist_ok=True)
source=S/'all310-rear-options.json';problem=json.loads(source.read_text());prior=json.loads((S/'typed-area-domain-check.json').read_text());model=copy.deepcopy(problem)
nl=E.parse(N/'netlist.xml').getroot();components={c.get('ref'):c for c in nl.findall('./components/comp')};board=p.LoadBoard(str(N/'rehber-v24-health-crystal.kicad_pcb'));fps={f.GetReference():f for f in board.GetFootprints()};assert set(fps)==set(components) and len(fps)==354
base_refs={v['ref'] for e in problem['entries'] for v in e['options'][0]['members']}|{'J2','LS401'}
assert len(base_refs)==310 and base_refs<=set(fps)
rows=[]
for ref in sorted(set(fps)-base_refs):
 f=fps[ref];bounds=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==p.F_CrtYd];assert bounds,ref
 # Native line stroke is part of the reservation; outward rounding to microns.
 left=min(q.GetLeft() for q in bounds)//1000;top=min(q.GetTop() for q in bounds)//1000
 right=-(-max(q.GetRight() for q in bounds)//1000);bottom=-(-max(q.GetBottom() for q in bounds)//1000)
 w,h=right-left+4,bottom-top+4
 row={'ref':ref,'value':components[ref].findtext('value'),'width_um':w,'height_um':h,'area_um2':w*h,'native_source':'F.CrtYd stroke included, outward1um rounding +4um search reserve','body_height_or_assembly_fit_not_implied':True};rows.append(row)
 opts=[]
 for side in ['F','B']:
  for rot in [0,1]:
   x,y=(w,h) if not rot else (h,w)
   opts.append({'side':side,'rotation':rot,'w':x,'h':y,'members':[{'ref':ref,'rect':[0,0,x,y],'side':side,'kind':'health courtyard only; optimistic area relaxation'}],'shadows':[]})
 model['entries'].append({'ref':ref,'mandatory':True,'region':None,'options':opts,'scope':'NEW_RELAXATION_ONLY; not a qualified height/face choice'})
assert len(rows)==44 and len(model['entries'])==299
for key in ['fixed','exclusions','functional_points','functional_pairs','functional_gaps','hard_nonoverlap_pairs','functional_clusters']:assert model[key]==problem[key]
assert model['entries'][:255]==problem['entries']
model.update(scope='Current354 circuit mapped to inherited310 projected-reservation area relaxation; not final camera-flex/3D geometry or full coordinate problem',native_candidate_folder=str(N.relative_to(R)),all354_native_placement_applied=False,full_fit_proven=False,complete_height_audit=False,new_health_constraints_optimistically_omitted=True)
(O/'all354-area-relaxation.json').write_text(json.dumps(model,indent=2)+'\n')
domain=(2000,2000,45000,39000)
def area(rects,bounds):
 exact=sum((x1-x0)*(y1-y0) for x0,y0,x1,y1 in disjoint_union(rects,bounds))
 geometric=round(unary_union([box(*q) for q in rects]).intersection(box(*bounds)).area) if rects else 0
 assert exact==geometric
 return exact
available={s:43000*37000-area(problem['exclusions']+[v['rect'] for v in problem['fixed'] if v['side']==s],domain) for s in ['F','B']}
solver_model=cp_model.CpModel();sums={s:[] for s in ['F','B']};minimum=0;back=None
for e in model['entries']:
 table=[]
 for i,opt in enumerate(e['options']):
  vals=[area([v['rect'] for v in opt['members']+opt['shadows'] if v['side']==s],(0,0,opt['w'],opt['h'])) for s in ['F','B']]
  table.append([i,*vals,int(e['ref']=='U901' and opt['side']=='B')])
 minimum+=min(v[1]+v[2] for v in table)
 var=solver_model.new_int_var(0,len(table)-1,e['ref']+'_option');a=[solver_model.new_int_var(0,max(v[i] for v in table),e['ref']+'_'+str(i)) for i in [1,2]];b=solver_model.new_bool_var(e['ref']+'_nrfback');solver_model.add_allowed_assignments([var,*a,b],table)
 if e['ref']=='U901':
  solver_model.add_allowed_assignments([var],[[v['option']] for v in prior['nrf_domains_with_typed_copper_shadow'] if v['cells']]);back=b
 for side,value in zip(['F','B'],a):sums[side].append(value)
credit=round(prior['full_ground_shadow_area_each_option_mm2']*1e6);assert credit==148687616
solver_model.add(sum(sums['F'])-credit*back<=available['F']);solver_model.add(sum(sums['B'])<=available['B'])
solver=cp_model.CpSolver();solver.parameters.max_time_in_seconds=10;solver.parameters.num_search_workers=2;status=solver.status_name(solver.solve(solver_model))
added=sum(v['area_um2'] for v in rows);deficit=minimum-sum(available.values())-credit
assert minimum==round(prior['minimum_required_member_shadow_mm2']*1e6)+added
assert deficit==161328440+added and status=='INFEASIBLE'
# Exact netlist cut for the prior optimistic100-resistor upper-FPC study.
# A graph-eligible resistor is NOT thereby electrically suitable to relocate.
moved=set(prior['upper_FPC_resistor_only_graph_eligible_refs']);assert len(moved)==100 and moved<=set(components)
boundary=[]
for net in nl.findall('./nets/net'):
 nodes=[{'ref':n.get('ref'),'pin':n.get('pin')} for n in net.findall('node')];upper=[n for n in nodes if n['ref'] in moved];lower=[n for n in nodes if n['ref'] not in moved]
 if upper and lower:boundary.append({'net':net.get('name'),'upper_nodes':upper,'lower_nodes':lower})
boundary.sort(key=lambda x:x['net'])
(O/'upper-resistor-netlist-cut.json').write_text(json.dumps({'candidate_refs':sorted(moved),'dedicated_galvanic_nets_crossing_boundary':len(boundary),'nets':boundary,'minimum_distinct_conductors_without_extra_mux_or_isolation':len(boundary),'ground_current_redundant_contacts_not_budgeted':True,'connectors_flex_support_return_paths_not_selected':True,'high_speed_bias_precision_and_signal_integrity_not_qualified':True,'placement_applied':False},indent=2)+'\n')
lift=round(prior['upper_FPC_resistor_only_optimistic_liftable_area_mm2']*1e6)
report={'status':'INHERITED_PROJECTION_MODEL_REMAINS_INFEASIBLE_FOR_CURRENT354','schematic_and_native_refs':354,'base_physical_refs':310,'new_health_refs':44,'all_old_entries_and_rules_preserved':True,'new_health_courtyard_only_area_mm2':added/1e6,'minimum_required_member_shadow_area_mm2':minimum/1e6,'available_inherited_lower_board_mm2':{s:v/1e6 for s,v in available.items()},'conditional_retained_nrf_shadow_credit_mm2':credit/1e6,'necessary_area_deficit_mm2':deficit/1e6,'area_relaxation_status':status,'optimistic100_resistor_upper_transfer_area_mm2':lift/1e6,'remaining_deficit_even_with_free_upper_board_no_connector_cost_mm2':(deficit-lift)/1e6,'upper_resistor_boundary_nets':len(boundary),'all354_3D_fit':False,'complete_current_3D_reservation_model':False,'new_health_faces_heights_shadows_optimistically_unrestricted':True,'infeasibility_scope':'Inherited projected lower-board reservations; not proof that every alternative inside-body architecture is impossible. Moving camera cable/fold/stack require current physical geometry.','native_electrical_mechanical_or_firmware_changed':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):hashlib.sha256(f.read_bytes()).hexdigest() for f in [Path(__file__),source,S/'typed-area-domain-check.json',N/'netlist.xml',N/'rehber-v24-health-crystal.kicad_pcb',R/'scripts/common/placement_fixed_union.py']}}
assert report['remaining_deficit_even_with_free_upper_board_no_connector_cost_mm2']>0
(O/'screen.json').write_text(json.dumps(report,indent=2)+'\n')
with (O/'health-reservations.csv').open('w',newline='') as f:
 out=csv.writer(f);out.writerow(['Reference','Value','CourtyardWidth_mm','CourtyardHeight_mm','Area_mm2'])
 for row in rows:out.writerow([row['ref'],row['value'],row['width_um']/1000,row['height_um']/1000,row['area_um2']/1e6])
print(json.dumps({k:report[k] for k in ['new_health_courtyard_only_area_mm2','necessary_area_deficit_mm2','area_relaxation_status','remaining_deficit_even_with_free_upper_board_no_connector_cost_mm2','upper_resistor_boundary_nets']}))
