#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Repair full-model collision components jointly, then nearby entries.

Every accepted move removes ALL collisions involving its free subset, keeps all
183 entries, preserves8 functional rules and3 hard MCU pairs. Existing frozen
collisions remain explicitly INVALID_HINT, never a completed PCB.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import time
from placement_neighborhood import rectangles,solve_subset
from placement_rectangles import overlaps
from functional_placement import check_functional_solution

ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/'hardware/v10/research/charger-flexible-bootstrap/whole-board-cp'
OUT=ROOT/'hardware/v10/research/neighborhood-repair'
OUT.mkdir(exist_ok=True)
parser=argparse.ArgumentParser()
parser.add_argument('--seconds',type=float,default=3)
parser.add_argument('--expand-um',type=int,default=0)
parser.add_argument('--max-free',type=int,default=60)
parser.add_argument('--input',default='seed.json')
parser.add_argument('--name',default='components')
args=parser.parse_args()
assert Path(args.input).name==args.input and Path(args.name).name==args.name
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
problem=SOURCE/'problem.json'
d=json.loads(problem.read_text())
seed=OUT/args.input
if args.input=='seed.json' and not seed.exists():seed.write_bytes((SOURCE/'joint-hint.json').read_bytes())
h=json.loads(seed.read_text());assert h['problem_sha256']==sha(problem)
es={e['ref']:e for e in d['entries']};state={p['ref']:p for p in h['placements']}
assert len(state)==183 and set(state)==set(es) and sum(not e['mandatory'] for e in d['entries'])==128

def audit(poses):
    assert set(poses)==set(es)
    boxes=rectangles(d,poses);violations=[];cost=0
    for ref,pose in poses.items():
        o=es[ref]['options'][pose['option']];x,y=pose['x'],pose['y']
        for a,b,c,z in [[2000,2000,45000,39000]]+([es[ref]['region']] if es[ref].get('region') else []):
            assert a<=x and b<=y and x+o['w']<=c and y+o['h']<=z,ref
    for i,box in enumerate(boxes):
        r=box['rect'];s=box['side']
        assert not any(overlaps(r,q) for q in d['exclusions'])
        assert not any(s==q['side'] and overlaps(r,q['rect']) for q in d['fixed'])
        for other in boxes[:i]:
            if s==other['side'] and overlaps(r,other['rect']):
                assert box['entry']!=other['entry'],'Internal group conflict'
                q=other['rect'];dx=min(r[2],q[2])-max(r[0],q[0]);dy=min(r[3],q[3])-max(r[1],q[1])
                violations.append(dict(kind='overlap',entries=[box['entry'],other['entry']],members=[box['ref'],other['ref']],area_um2=dx*dy))
                cost+=.25+dx*dy/1e6+min(dx,dy)/20000
    for a,b in d['hard_nonoverlap_pairs']:
        assert not any(set(v['entries'])=={a,b} for v in violations)
    pairs=check_functional_solution(d,dict(placements=list(poses.values())))
    return violations,cost,pairs

def closure(free):
    free=set(free)
    while True:
        before=set(free)
        for pair in d['functional_pairs']:
            refs={d['functional_points'][pair[k]].get('entry') for k in ['from','to']}-{None}
            if free&refs:free|=refs
        for a,b in d['hard_nonoverlap_pairs']:
            if a in free or b in free:free.update([a,b])
        if free==before:return free

initial,_,_=audit(state)
adj={r:set() for r in es}
for v in initial:
    a,b=v['entries'];adj[a].add(b);adj[b].add(a)
for a in adj:adj[a]|=closure([a])-{a}
groups=[];seen=set()
for a in adj:
    if a in seen:continue
    group={a};pending=[a]
    while pending:
        for b in adj[pending.pop()]-group:group.add(b);pending.append(b)
    seen|=group
    violations=[v for v in initial if v['entries'][0] in group]
    if violations:groups.append((len(violations),sum(v['area_um2'] for v in violations),group))
groups.sort(key=lambda q:(q[0],q[1]),reverse=True)
attempts=[];history=[]
start=time.monotonic()
for _,_,original in groups:
    before,beforecost,_=audit(state)
    if not any(set(v['entries'])&original for v in before):continue
    free=closure(original)
    if args.expand_um>0:
        boxes=rectangles(d,state);targets=[b for b in boxes if b['entry'] in free]
        neighbors=set()
        for box in boxes:
            if box['entry'] in free:continue
            a=box['rect']
            for target in targets:
                b=target['rect']
                if box['side']==target['side'] and max(a[0]-b[2],b[0]-a[2],a[1]-b[3],b[1]-a[3])<=args.expand_um:
                    neighbors.add(box['entry']);break
        free=closure(free|neighbors)
    if len(free)>args.max_free:
        attempts.append(dict(status='SKIPPED_SUBSET_CAP',original_refs=sorted(original),free_refs=sorted(free)));continue
    result,record=solve_subset(d,state,free,args.seconds)
    record.update(original_refs=sorted(original),expand_um=args.expand_um,
                  starting_whole_board_conflicts=len(before),starting_whole_board_score=beforecost)
    if result:
        after,score,_=audit(result)
        assert not any(set(v['entries'])&free for v in after)
        assert all(result[r]==state[r] for r in state if r not in free)
        assert len(after)<len(before) and score<beforecost
        moved=[r for r in state if state[r]!=result[r]]
        history.append(dict(free_refs=sorted(free),before=[state[r] for r in moved],after=[result[r] for r in moved],
                            old_conflicts=len(before),new_conflicts=len(after),old_score=beforecost,new_score=score))
        state=result;record.update(accepted=True,remaining_whole_board_conflicts=len(after),moved_refs=moved)
    else:record['accepted']=False
    attempts.append(record)
    print(args.name, len(attempts),'free',len(free),record['status'],'remaining',len(audit(state)[0]),flush=True)
    # Write a checkpoint only after independently auditing the complete state.
    violations,score,pairs=audit(state)
    report=dict(solver='Joint CP-SAT collision component / neighbor repair',status='INVALID_HINT' if violations else 'FEASIBLE',
                problem_sha256=sha(problem),problem_path=str(problem.relative_to(ROOT)),placements=list(state.values()),
                unplaced=[],essential_only=False,violations=violations,score=score,functional_pairs=pairs,
                hard_nonoverlap_pairs=d['hard_nonoverlap_pairs'],hard_pairs_pass=True,
                attempts=attempts,moves=history,initial_conflicts=len(initial),full_fit_proven=False,
                applied=False,global_optimality_proven=False,elapsed_seconds=time.monotonic()-start,
                source_sha256={str(p.relative_to(ROOT)):sha(p) for p in [seed,problem,Path(__file__),ROOT/'scripts/common/placement_neighborhood.py',ROOT/'scripts/common/placement_origins.py']})
    (OUT/(args.name+'.json')).write_text(json.dumps(report,indent=2)+'\n')
print('Completed',args.name,':',len(initial),'->',len(audit(state)[0]),'conflicts;',len(history),'accepted subsets',flush=True)
