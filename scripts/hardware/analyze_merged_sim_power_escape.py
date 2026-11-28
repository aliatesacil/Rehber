import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Executed inside v44 router after native fanout creation; no parent writes."""
from collections import deque
import ast
parent=R/'hardware/v10/research/merged-sim-power-placement'
manual=b
b=p.LoadBoard(str(parent/'attempt-last-partial.kicad_pcb'))
existing_vias.clear();existing_via_layers.clear()
for t in b.GetTracks():
 if isinstance(t,p.PCB_VIA):
  q=xy(t.GetPosition());key=(*[round(v/STEP)for v in q],t.GetNetname());existing_vias[key]=q;existing_via_layers[key]=[i for i,l in enumerate(layers)if t.IsOnLayer(l)]
net='ESIM_RST';width=.15;point=Fpoints['C930','1'];start=(*[round(v/STEP)for v in point],1);root=hubs[net];goals={(*[round(v/STEP)for v in root],L)for L in [1,2,3,4]}
corrected=obstacles
tree=ast.parse((R/'scripts/hardware/route_merged_sim_power_v44.py').read_text());node=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='obstacles');text=ast.get_source_segment((R/'scripts/hardware/route_merged_sim_power_v44.py').read_text(),node).replace('def obstacles','def legacy_obstacles').replace('buffer(p.ToMM(t.GetDrillValue())/2+.15+.25+.006)','buffer(.556)');exec(text,globals())
rows=[]
for label,fn in [('legacy_uniform_hole_mask',legacy_obstacles),('drill_specific_hole_mask',corrected)]:
 obstacles=fn;m=fn(net,width);v=fn(net,width,True,True);x,y,L=start
 seen={(x,y)};todo=deque(seen)
 while todo:
  X,Y=todo.popleft()
  for dx,dy in [(1,0),(-1,0),(0,1),(0,-1)]:
   a,c=X+dx,Y+dy
   if 0<=a<NX and 0<=c<NY and not m[L][a,c]and(a,c)not in seen:seen.add((a,c));todo.append((a,c))
 landings=[(a*STEP,c*STEP)for a,c in seen if not any(v[i][a,c]for i in [1,2,3,4])]
 path,state=search(start,goals,net,width,True)
 row={'model':label,'source_layer_reachable_grid_cells':len(seen),'legal_new_core_landing_cells_in_source_island':len(landings),'source_island_xy_bounds_mm':[[min(q[k]for q in seen)*STEP for k in [0,1]],[max(q[k]for q in seen)*STEP for k in [0,1]]],'route_found':path is not None,'search_state':state,'first10_legal_core_points':landings[:10]};rows.append(row);print(row,flush=True)
obstacles=corrected
(O/'escape-analysis.json').write_text(json.dumps({'status':'LOCAL_CUTSET_SCREEN_NOT_GLOBAL_ROUTABILITY_PROOF','target':'C930.1','net':net,'point_mm':point,'comparisons':rows,'legacy_uniform_new_core_to_existing_hole_center_keepout_mm':.556,'corrected_core_to_micro_hole_center_keepout_mm':.456,'corrected_core_to_0p3_drill_center_keepout_mm':.556,'native_min_hole_to_hole_rule_mm':.25,'native_clearance_rules_NOT_relaxed':True,'source_sha256':{str(f.relative_to(R)):sha(f)for f in [R/'scripts/hardware/analyze_merged_sim_power_escape.py',R/'scripts/hardware/route_merged_sim_power_v44.py',parent/'attempt-last-partial.kicad_pcb',parent/'attempt-last-failure.json']},'physical_test':False,'goal_complete':False},indent=2)+'\n')
