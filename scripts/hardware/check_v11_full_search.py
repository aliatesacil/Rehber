#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independently audit every required entry, original geometry, rules and run provenance."""
from pathlib import Path
import hashlib,json,math
from placement_rectangles import overlaps
from functional_placement import check_functional_solution
from placement_origins import clipped_obstacles,allowed_origins
from placement_capacity import union_area
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/aligned-controls/whole-board-cp'
d=json.loads((O/'problem.json').read_text());es={e['ref']:e for e in d['entries']};sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();problem_sha=sha(O/'problem.json')
assert len(es)==183 and sum(not e['mandatory'] for e in es.values())==128
for name,h in d['source_sha256'].items():assert sha(R/name)==h,name
def hashes(data):
 for name,h in data.get('source_sha256',{}).items():assert sha(R/name)==h,name
for filename in [O/'full-manifest.json',O/'full-hint.json',O/'full-repaired.json',O/'full-repair-anchors.json',O/'full-neighbor-anchors.json',O/'runs/area-only/full-manifest.json',O/'runs/area-only/full-hint.json']:hashes(json.loads(filename.read_text()))
def check(filename):
 h=json.loads(filename.read_text());assert h['problem_sha256']==problem_sha
 placements=h['placements'];assert len(placements)==183 and {v['ref'] for v in placements}==set(es) and not h.get('unplaced',[])
 boxes=[];count=0;area=0;linear=0
 for v in placements:
  e=es[v['ref']];assert type(v['option']) is int and 0<=v['option']<len(e['options'])
  o=e['options'][v['option']];x,y=v['x'],v['y'];assert type(x) is int and type(y) is int
  for a,b,c,z in [[2000,2000,45000,39000]]+([e['region']] if e.get('region') else []):assert a<=x and b<=y and x+o['w']<=c and y+o['h']<=z
  for q in o['members']+o['shadows']:
   a,b,c,z=q['rect'];r=[x+a,y+b,x+c,y+z]
   assert not any(overlaps(r,z) for z in d['exclusions'])
   assert not any(q['side']==z['side'] and overlaps(r,z['rect']) for z in d['fixed'])
   for before in boxes:
    if q['side']==before['side'] and overlaps(r,before['rect']):
     assert v['ref']!=before['entry']
     t=before['rect'];dx=min(r[2],t[2])-max(r[0],t[0]);dy=min(r[3],t[3])-max(r[1],t[1]);count+=1;area+=dx*dy;linear+=min(dx,dy)/20000
   boxes.append({'entry':v['ref'],'side':q['side'],'rect':r})
 pairs=check_functional_solution(d,h);assert len(pairs)==8
 if 'violations' in h:assert len(h['violations'])==count and all(v.get('kind','overlap')=='overlap' for v in h['violations'])
 return {'file':str(filename.relative_to(R)),'required_entries':183,'independent_required_RCs':128,'unplaced_entries':0,'functional_rules_passed':8,'overlap_count':count,'overlap_area_mm2':area/1e6,'area_score':area/1e6+linear,'valid_XY_placement':count==0}
initial=check(O/'runs/area-only/full-seed.json');first=check(O/'runs/area-only/full-hint.json');second=check(O/'full-hint.json');repaired=check(O/'full-repaired.json')
assert math.isclose(first['area_score'],json.loads((O/'runs/area-only/full-hint.json').read_text())['score'],abs_tol=1e-8)
assert math.isclose(second['area_score']+.25*second['overlap_count'],json.loads((O/'full-hint.json').read_text())['score'],abs_tol=1e-8)
searches=[]
for name,anchor in [('full-repair-cp.json','full-repair-anchors.json'),('full-neighbor-cp.json','full-neighbor-anchors.json')]:
 h=json.loads((O/name).read_text());a=json.loads((O/anchor).read_text());assert h['problem_sha256']==problem_sha and h['anchor_sha256']==sha(O/anchor) and h['hint_sha256']==sha(O/'full-repaired.json') and h['minimum_optional_passives']==128 and not h['essential_only']
 searches.append({'file':name,'status':h['status'],'elapsed_seconds':h['elapsed_seconds'],'free_entries':len(a['free_refs']),'anchored_entries':len(a['placements']),'scope':'restricted by these anchors; not global infeasibility evidence'})
capacity={s:43*37-union_area(clipped_obstacles(d,s))/1e6 for s in ['F','B']}
minimum=0
for e in es.values():
 options=[o for o in e['options'] if allowed_origins(d,e,o)];assert options
 minimum+=min(sum((r['rect'][2]-r['rect'][0])*(r['rect'][3]-r['rect'][1]) for r in o['members']+o['shadows']) for o in options)/1e6
out={'scope':'All-required183entry packing diagnostics, not a native PCB placement or full product validation','initial_seed':initial,'area_only_run':first,'count_weighted_run':second,'monotone_repair':repaired,'restricted_CP_repairs':searches,'free_area_mm2':capacity,'minimum_required_reservation_area_mm2':minimum,'area_only_spare_mm2':sum(capacity.values())-minimum,'area_bound_does_not_prove_fit':True,'first_run_log_note':'Legacy initial_score field in archived first stderr actually reports terminal current-state energy; use independently recomputed seed metrics above. Current runner distinguishes initial/terminal energies.','native_PCB_applied':False,'full_fit_proven':False,'source_sha256':{str(p.relative_to(R)):sha(p) for p in [Path(__file__),O/'problem.json',O/'full-hint.json',O/'full-repaired.json',O/'full-repair-cp.json',O/'full-neighbor-cp.json']}}
(O/'full-search-check.json').write_text(json.dumps(out,indent=2)+'\n')
print('All183requiredentries checked; conflicts',initial['overlap_count'],'->',first['overlap_count'],'->',second['overlap_count'],'->',repaired['overlap_count']);print(searches)
