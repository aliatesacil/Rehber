#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Exact single-group free-space reinsertion with functional diamond bounds.

This repairs a hint without shrinking reservations or moving omitted passives
into the device. Every accepted step must reduce original-model conflicts.
"""
from pathlib import Path
import argparse,copy,hashlib,json,math,random,time
from placement_origins import allowed_origins
from placement_rectangles import overlaps
R=Path(__file__).resolve().parents[2]
ap=argparse.ArgumentParser();ap.add_argument('--candidate',choices=['aligned-controls'],default='aligned-controls');ap.add_argument('--hint',default='full-hint.json');ap.add_argument('--output',default='full-repaired.json');ap.add_argument('--pairs',action='store_true');ap.add_argument('--seconds',type=float,default=90);args=ap.parse_args()
O=R/'hardware/v10/research'/args.candidate/'whole-board-cp'
assert all(Path(v).name==v for v in [args.hint,args.output])
d=json.loads((O/'problem.json').read_text());initial=json.loads((O/args.hint).read_text());sha=hashlib.sha256((O/'problem.json').read_bytes()).hexdigest();assert initial['problem_sha256']==sha
es={e['ref']:e for e in d['entries']};state={v['ref']:copy.deepcopy(v) for v in initial['placements']}
assert set(state)==set(es) and len(state)==183, 'Full required-part repair must not omit any entry'
assert not d['functional_gaps']
from functional_placement import check_functional_solution
# This monotone geometry repair preserves already satisfied functional pairs.
# Reject a functional-invalid hint before spending time or writing any result.
check_functional_solution(d,dict(placements=list(state.values())))
def boxes(ref,pose=None):
    v=pose or state[ref];o=es[ref]['options'][v['option']];x,y=v['x'],v['y']
    return [dict(ref=m['ref'],entry=ref,side=m['side'],rect=[m['rect'][0]+x,m['rect'][1]+y,m['rect'][2]+x,m['rect'][3]+y]) for m in o['members']+o['shadows']]
def conflicts():
    result=[];prior=[]
    for ref in state:
        for m in boxes(ref):
            for other in prior:
                if m['side']==other['side'] and overlaps(m['rect'],other['rect']):
                    a,b=m['rect'],other['rect'];area=(min(a[2],b[2])-max(a[0],b[0]))*(min(a[3],b[3])-max(a[1],b[1]))
                    result.append(dict(entries=[ref,other['entry']],members=[m['ref'],other['ref']],area_um2=area))
            prior.append(m)
    return result
def point(name):
    p=d['functional_points'][name]
    if 'fixed_um' in p:return [*p['fixed_um'],p['side']]
    v=state[p['entry']];o=p['options'][v['option']];return [v['x']+o['offset_um'][0],v['y']+o['offset_um'][1],o['side']]
def diamonds(ref,option):
    ulo,vlo=-1000000,-1000000;uhi,vhi=1000000,1000000
    for rule in d['functional_pairs']:
        pa,pb=[d['functional_points'][rule[k]] for k in ['from','to']]
        aa=pa.get('entry')==ref;bb=pb.get('entry')==ref;limit=rule['max_L1_um']-2
        if not aa and not bb:continue
        if aa and bb:
            a,b=pa['options'][option],pb['options'][option]
            if a['side']!=b['side'] or sum(abs(x-y) for x,y in zip(a['offset_um'],b['offset_um']))>limit:return None
            continue
        p=pa if aa else pb;other=point(rule['to'] if aa else rule['from']);v=p['options'][option]
        if other[2]!=v['side']:return None
        x,y=other[0]-v['offset_um'][0],other[1]-v['offset_um'][1]
        ulo=max(ulo,x+y-limit);uhi=min(uhi,x+y+limit)
        vlo=max(vlo,x-y-limit);vhi=min(vhi,x-y+limit)
    return (ulo,uhi,vlo,vhi) if ulo<=uhi and vlo<=vhi else None
def cell_point(cell,diamond,preferred):
    a,b,c,z=cell;ulo,uhi,vlo,vhi=diamond
    left=max(a,ulo-z,vlo+b,math.ceil((ulo+vlo)/2));right=min(c,uhi-b,vhi+z,math.floor((uhi+vhi)/2))
    if left>right:return None
    x=min(right,max(left,preferred[0]));lower=max(b,ulo-x,x-vhi);upper=min(z,uhi-x,x-vlo)
    assert lower<=upper
    return x,min(upper,max(lower,preferred[1]))
def free_candidates(ref,ignored=(),varied=False):
    fixed=copy.deepcopy(d);fixed['fixed']=list(d['fixed'])+[m for r in state if r!=ref and r not in ignored for m in boxes(r)]
    candidates=[];old=state[ref]
    for index,option in enumerate(es[ref]['options']):
        bounds=diamonds(ref,index)
        if bounds is None:continue
        for cell in allowed_origins(fixed,es[ref],option):
            a,b,c,z=cell;preferred=[(old['x'],old['y'])]
            if varied:preferred.extend([(a,b),(a,z),(c,b),(c,z),((a+c)//2,(b+z)//2)])
            for pref in preferred:
                xy=cell_point(cell,bounds,pref)
                if xy is not None:
                    distance=abs(xy[0]-old['x'])+abs(xy[1]-old['y'])+(100 if index!=old['option'] else 0)
                    candidates.append((distance,index,*xy))
    return sorted(set(candidates))
history=[];start=conflicts()
for sweep in range(20):
    current=conflicts()
    if not current:break
    scores={ref:sum(v['area_um2'] for v in current if ref in v['entries']) for ref in state}
    changed=False
    for ref in sorted(scores,key=scores.get,reverse=True):
        if not any(ref in v['entries'] for v in conflicts()):continue
        candidates=free_candidates(ref);old=state[ref]
        if not candidates:continue
        _,index,x,y=min(candidates);before=conflicts();state[ref]=dict(ref=ref,option=index,x=x,y=y);after=conflicts()
        assert len(after)<len(before),(ref,len(before),len(after))
        history.append(dict(ref=ref,before=old,after=state[ref],remaining_conflicts=len(after)));changed=True
    if not changed:break
pair_attempts=0;deadline=time.monotonic()+args.seconds
if args.pairs:
    for sweep in range(10):
        pending=sorted({tuple(v['entries']) for v in conflicts()});changed=False
        for aa,bb in pending:
            if time.monotonic()>=deadline:break
            for ref,other in [(aa,bb),(bb,aa)]:
                before=conflicts()
                if not any(ref in v['entries'] or other in v['entries'] for v in before):continue
                saved=copy.deepcopy(state);candidates=free_candidates(ref,[other],True);accepted=False
                # Every cell contributes corners/nearest points; this is a bounded
                # sample of pair placements, NOT an exhaustive infeasibility proof.
                for _,index,x,y in candidates[:100]:
                    if time.monotonic()>=deadline:break
                    state[ref]=dict(ref=ref,option=index,x=x,y=y);state[other]=copy.deepcopy(saved[other])
                    second=free_candidates(other);pair_attempts+=1
                    if not second:continue
                    _,oi,ox,oy=second[0];state[other]=dict(ref=other,option=oi,x=ox,y=oy)
                    after=conflicts()
                    from functional_placement import check_functional_solution
                    try:check_functional_solution(d,dict(placements=list(state.values())))
                    except AssertionError:continue
                    assert len(after)<len(before)
                    history.append(dict(refs=[ref,other],before=[saved[ref],saved[other]],after=[state[ref],state[other]],remaining_conflicts=len(after)))
                    changed=True;accepted=True;break
                else:
                    state=saved;continue
                # A timeout break must not promote a partially moved pair.
                if not accepted:state=saved
                else:break
        if not changed or time.monotonic()>=deadline:break
violations=conflicts()
from functional_placement import check_functional_solution
pairs=check_functional_solution(d,dict(placements=list(state.values())))
report=dict(solver='Exact single-group free-space reinsertion; bounded pair samples if enabled',status='FEASIBLE' if not violations else 'INVALID_HINT',problem_sha256=sha,placements=list(state.values()),unplaced=sorted(set(es)-set(state)),essential_only=False,full_fit_proven=False,applied=False,optimality_proven=False,initial_conflicts=len(start),violations=violations,functional_pairs=pairs,moves=history,pair_attempts=pair_attempts,pair_search_seconds=args.seconds if args.pairs else 0,source_sha256={str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [O/args.hint,O/'problem.json',Path(__file__),R/'scripts/common/placement_origins.py']})
(O/args.output).write_text(json.dumps(report,indent=2)+'\n')
print(report['status'],'conflicts',len(start),'->',len(violations),'accepted moves',len(history),'functional rules',len(pairs))
