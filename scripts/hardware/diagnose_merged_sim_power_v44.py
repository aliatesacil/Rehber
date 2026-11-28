import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Inspect the failed endpoint in a saved partial board; do not change the board."""
from pathlib import Path
import json,hashlib,ast,collections
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/merged-sim-power-routing';script=R/'scripts/hardware/route_merged_sim_power_v44.py';raw=script.read_text();digest=hashlib.sha256(raw.encode()).hexdigest();history=O/'diagnostics';history.mkdir(exist_ok=True);basis=history/('router-'+digest[:12]+'.py');basis.write_text(raw)
scope={'__file__':str(script)}
exec(compile(raw[:raw.index('# Check manual geometry')],str(basis),'exec'),scope)
p=scope['p'];b=p.LoadBoard(str(O/'attempt-last-partial.kicad_pcb'));scope['b']=b;scope['by']={f.GetReference():f for f in b.GetFootprints()};scope['existing_vias']={};scope['existing_via_layers']={}
for t in b.GetTracks():
 if isinstance(t,p.PCB_VIA):
  q=scope['xy'](t.GetPosition());key=(*[round(v/scope['STEP'])for v in q],t.GetNetname());scope['existing_vias'][key]=q;scope['existing_via_layers'].setdefault(key,set()).update(i for i,l in enumerate(scope['layers'])if t.IsOnLayer(l))
exec(compile(raw[raw.index('pads=[q for f'):raw.index('# Core transitions are under')],str(basis),'exec'),scope)
failure=json.loads((O/'attempt-last-failure.json').read_text());ref,pin=failure['target'].split('.');net=failure['net'];q=scope['Fpoints'].get((ref,pin),scope['Bpoints'].get((ref,pin)));L=3 if ref.startswith('J')else 4 if ref=='U910'or(ref,pin)in [('U3','2'),('U3','3'),('C908','1')]else 2;width=.25 if net in ['NRF_MAIN_3V8','PRE_3V8']else .2 if net=='SIM_1V8'else .15
m=scope['obstacles'](net,width);v=scope['obstacles'](net,width,True,True);step=scope['STEP'];x,y=[round(a/step)for a in q];seen={(x,y)};todo=collections.deque(seen)
while todo:
 X,Y=todo.popleft()
 for dx,dy in [(1,0),(-1,0),(0,1),(0,-1)]:
  a,c=X+dx,Y+dy
  if 0<=a<scope['NX']and 0<=c<scope['NY']and not m[L][a,c]and(a,c)not in seen:seen.add((a,c));todo.append((a,c))
landings=[(a*step,c*step)for a,c in sorted(seen)if not any(v[i][a,c]for i in [2,3])];own=[(a*step,c*step,sorted(scope['existing_via_layers'][a,c,net]))for a,c in sorted(seen)if(a,c,net)in scope['existing_vias']]
report={'status':'SAVED_PARTIAL_ENDPOINT_CUTSET_SCREEN','failure':failure,'endpoint_mm':q,'native_layer':b.GetLayerName(scope['layers'][L]),'source_layer_reachable_grid_cells':len(seen),'source_island_bounds_mm':[[min(a[k]for a in seen)*step for k in [0,1]],[max(a[k]for a in seen)*step for k in [0,1]]],'available_new_core_landing_count':len(landings),'first20_core_landings':landings[:20],'existing_same_net_layer_transitions_in_island':own,'candidate_CLK_4p275_4p35':{'trace_point_blocked':bool(m[L][171,174]),'core_point_blocked':bool(v[2][171,174]or v[3][171,174])},'source_sha256':{str(f.relative_to(R)):hashlib.sha256(f.read_bytes()).hexdigest()for f in [Path(__file__),basis,O/'attempt-last-partial.kicad_pcb',O/'attempt-last-failure.json']},'physical_test':False,'goal_complete':False};out=history/(net+'-'+ref+'-'+pin+'.json');out.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
