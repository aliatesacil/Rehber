#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Convert a heuristic hint; independently check original geometry and rules."""
from pathlib import Path
import hashlib,json,math
from placement_rectangles import overlaps
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/charger-flexible-bootstrap/whole-board-cp'
d=json.loads((O/'problem.json').read_text());manifest=json.loads((O/'full-manifest.json').read_text())
sha=hashlib.sha256((O/'problem.json').read_bytes()).hexdigest();assert manifest['problem_sha256']==sha
for path,digest in manifest['source_sha256'].items():assert hashlib.sha256((R/path).read_bytes()).hexdigest()==digest
lines=(O/'polish-raw.txt').read_text().splitlines();score,iterations=lines[0].split();score=float(score)
assert len(lines)==len(manifest['refs'])+1
placements=[dict(ref=ref,option=v[0],x=v[1],y=v[2]) for ref,line in zip(manifest['refs'],lines[1:]) for v in [[int(x) for x in line.split()]]]
assert len({p['ref'] for p in placements})==len(placements)
assert set(v['ref'] for v in placements)==set(e['ref'] for e in d['entries']) and len(placements)==183, 'Every required entry must remain in the output'
es={e['ref']:e for e in d['entries']};chosen={v['ref']:v for v in placements};boxes=[];errors=[];energy=0
for pose in placements:
    e=es[pose['ref']];o=e['options'][pose['option']];x,y=pose['x'],pose['y']
    envelope=(x,y,x+o['w'],y+o['h'])
    for boundary in [[2000,2000,45000,39000]]+([e['region']] if e.get('region') else []):
        assert boundary[0]<=x and boundary[1]<=y and envelope[2]<=boundary[2] and envelope[3]<=boundary[3]
    for member in o['members']+o['shadows']:
        a,b,c,t=member['rect'];rect=[a+x,b+y,c+x,t+y]
        assert not any(overlaps(rect,v) for v in d['exclusions'])
        assert not any(member['side']==v['side'] and overlaps(rect,v['rect']) for v in d['fixed'])
        for other in boxes:
            if member['side']==other['side'] and overlaps(rect,other['rect']):
                dx=min(rect[2],other['rect'][2])-max(rect[0],other['rect'][0]);dy=min(rect[3],other['rect'][3])-max(rect[1],other['rect'][1])
                assert pose['ref']!=other['entry'],'Internal group collision was not included in heuristic energy'
                errors.append(dict(kind='overlap',entries=[pose['ref'],other['entry']],members=[member['ref'],other['ref']],area_um2=dx*dy))
                energy+=manifest.get("collision_count_penalty",0)+dx*dy/1e6+min(dx,dy)/20000
        boxes.append(dict(entry=pose['ref'],ref=member['ref'],side=member['side'],rect=rect))
for a,b in d['hard_nonoverlap_pairs']:
    assert not any(v['kind']=='overlap' and set(v['entries'])=={a,b} for v in errors), ('Hard cluster collision',a,b)
points={}
for name,v in d['functional_points'].items():
    if 'fixed_um' in v:points[name]=[*v['fixed_um'],v['side']]
    else:
        c=chosen[v['entry']];o=v['options'][c['option']];points[name]=[c['x']+o['offset_um'][0],c['y']+o['offset_um'][1],o['side']]
pairs=[]
for rule in d['functional_pairs']:
    a,b=points[rule['from']],points[rule['to']];distance=abs(a[0]-b[0])+abs(a[1]-b[1]);excess=max(0,distance-(rule['max_L1_um']-2))
    energy+=excess/1000+excess*excess/1e6+(100 if a[2]!=b[2] else 0)
    pairs.append(dict(rule,actual_L1_um=distance,same_face=a[2]==b[2]))
    if excess or a[2]!=b[2]:errors.append(dict(kind='functional_pair',rule=rule,actual_L1_um=distance,same_face=a[2]==b[2]))
assert not d['functional_gaps']
assert math.isclose(energy,score,abs_tol=1e-8),(energy,score)
assert (score==0)==(not errors)
result=dict(solver='Single-entry finite critical-edge search; independent original-model check',status='FEASIBLE' if not errors else 'INVALID_HINT',problem_sha256=sha,placements=placements,unplaced=sorted(set(es)-set(chosen)),candidate_evaluations=int(iterations),score=score,violations=errors,functional_pairs=pairs,hard_nonoverlap_pairs=d['hard_nonoverlap_pairs'],hard_pairs_pass=True,essential_only=False,full_fit_proven=False,applied=False,optimality_proven=False,source_sha256={str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [O/'polish-raw.txt',O/'full-manifest.json',O/'polish-run.txt',Path(__file__),R/'scripts/common/polish_v11_charger.cpp',R/'tests/placement/charger_critical_sweep.cpp',O.parent/'critical-sweep-test.txt']})
seed=json.loads((O/'full-seed.json').read_text());before={p['ref']:p for p in seed['placements']};after={p['ref']:p for p in placements}
assert all(after[r]==before[r] for r in before if r!='U1')
result['changed_entries']=[r for r in before if before[r]!=after[r]]
result['exhausted_all_critical_candidates']='exhausted=1' in (O/'polish-run.txt').read_text()
(O/'polish-hint.json').write_text(json.dumps(result,indent=2)+'\n')
print(result['status'],len(placements),'groups;',len(errors),'violations;score',score,'candidate evaluations',iterations)
