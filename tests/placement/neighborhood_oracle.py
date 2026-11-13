#!/usr/bin/env python3
"""Independent tiny-grid oracle for multi-entry repair, including frozen overlap.

Enumeration does not use allowed_origins or the CP interval/domain model.
"""
import itertools
import json
from pathlib import Path
import random
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts'))
from placement_neighborhood import solve_subset
from functools import partial
if "--compact" in sys.argv:
    solve_subset=partial(solve_subset,compact=True)
if "--fixed-intervals" in sys.argv:
    solve_subset=partial(solve_subset,fixed_intervals=True)

rng=random.Random(47041985)
evaluated=0
statuses={}
def rects(entry,pose):
    option=entry['options'][pose['option']]
    return [(q['side'],[q['rect'][0]+pose['x'],q['rect'][1]+pose['y'],q['rect'][2]+pose['x'],q['rect'][3]+pose['y']])
            for q in option['members']+option['shadows']]
def hits(a,b):
    # A separate half-open occupancy-cell oracle on this integer unit grid.
    def cells(box):return {(x,y) for x in range(box[0],box[2]) for y in range(box[1],box[3])}
    return bool(cells(a)&cells(b))
def options(ref):
    w,h=rng.choice([(1,1),(1,2),(2,1),(2,2)])
    return [dict(w=w,h=h,side=side,rotation=0,members=[dict(ref=ref,side=side,rect=[0,0,w,h])],shadows=[])
            for side in ('F','B')]

for case in range(40):
    entries=[dict(ref=r,region=([0,0,3,5] if r=='A' and case%3==0 else None),options=options(r)) for r in ['A','B','C','D']]
    es={e['ref']:e for e in entries}
    poses={r:dict(ref=r,option=0,x=0,y=0) for r in es}
    # Deliberate frozen-frozen intersection must not make the local model
    # infeasible, nor may its existence be silently called full-board success.
    d=dict(entries=entries,exclusions=[[2,2,3,3]] if case%2 else [],
           fixed=[dict(ref='FIXED',side='F',rect=[4,4,5,5])],
           functional_points={},functional_pairs=[],functional_gaps=[],hard_nonoverlap_pairs=[['A','B']])
    if case%4:
        d['functional_points']={r:dict(entry=r,options=[dict(offset_um=[0,0],side=q['side']) for q in es[r]['options']]) for r in ['A','B']}
        d['functional_pairs']=[dict(**{'from':'A','to':'B'},max_L1_um=2+(case%4),same_face=True)]
    frozen=[q for r in ['C','D'] for q in rects(es[r],poses[r])]+[(q['side'],q['rect']) for q in d['fixed']]
    candidates={}
    for r in ['A','B']:
        candidates[r]=[]
        for oi,o in enumerate(es[r]['options']):
            for x,y in itertools.product(range(6-o['w']),range(6-o['h'])):
                if es[r]['region'] and x+o['w']>3:continue
                p=dict(ref=r,option=oi,x=x,y=y);rs=rects(es[r],p)
                if any(hits(a,z) for side,a in rs for z in d['exclusions']):continue
                if any(sa==sb and hits(a,b) for sa,a in rs for sb,b in frozen):continue
                candidates[r].append(p)
    possible=[]
    for a,b in itertools.product(candidates['A'],candidates['B']):
        evaluated+=1
        if any(sa==sb and hits(aa,bb) for sa,aa in rects(es['A'],a) for sb,bb in rects(es['B'],b)):continue
        if d['functional_pairs']:
            if a['option']!=b['option'] or abs(a['x']-b['x'])+abs(a['y']-b['y'])>case%4:continue
        possible.append((a['option'],a['x'],a['y'],b['option'],b['x'],b['y']))
    result,record=solve_subset(d,poses,{'A','B'},seconds=1,workers=1,bounds=(0,0,5,5))
    statuses[record['status']]=statuses.get(record['status'],0)+1
    assert record['status']!='UNKNOWN',case
    assert bool(result)==bool(possible),(case,record,possible)
    if result:
        a,b=result['A'],result['B']
        assert (a['option'],a['x'],a['y'],b['option'],b['x'],b['y']) in possible
        assert result['C']==poses['C'] and result['D']==poses['D']
# Two1x1 pieces in a1x1 domain can fit on opposite faces, but cannot satisfy
# same-face functional coupling. Both individual domains stay nonempty.
tiny=dict(entries=[dict(ref=r,region=None,options=[dict(w=1,h=1,members=[dict(ref=r,side=s,rect=[0,0,1,1])],shadows=[]) for s in ['F','B']]) for r in ['A','B']],
          fixed=[],exclusions=[],functional_points={},functional_pairs=[],functional_gaps=[],hard_nonoverlap_pairs=[['A','B']])
poses={r:dict(ref=r,option=0,x=0,y=0) for r in ['A','B']}
result,record=solve_subset(tiny,poses,{'A','B'},workers=1,bounds=(0,0,1,1))
assert result and result['A']['option']!=result['B']['option']
tiny['functional_points']={r:dict(entry=r,options=[dict(offset_um=[0,0],side=s) for s in ['F','B']]) for r in ['A','B']}
tiny['functional_pairs']=[dict(**{'from':'A','to':'B'},max_L1_um=2,same_face=True)]
result,record=solve_subset(tiny,poses,{'A','B'},workers=1,bounds=(0,0,1,1))
assert result is None and record['status']=='INFEASIBLE' and not record['domain_empty_refs']
tiny['exclusions']=[[0,0,1,1]]
result,record=solve_subset(tiny,poses,{'A','B'},workers=1,bounds=(0,0,1,1))
assert result is None and record['status']=='INFEASIBLE_EMPTY_DOMAIN' and not record['solver_run']
print(json.dumps(dict(cases=43,joint_grid_candidates=evaluated,random_case_statuses=statuses,
                     exact_oracle_match=True,frozen_overlap_regression_pass=True,
                     different_face_positive=True,coupled_face_negative=True,empty_domain_negative=True)))
