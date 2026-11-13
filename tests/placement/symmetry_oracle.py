#!/usr/bin/env python3
"""Exhaustive occupied-cell oracle: symmetry preserves feasible tiny layouts."""
from pathlib import Path
import copy,itertools,json,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts'))
from placement_neighborhood import solve_subset
from functools import partial
if "--compact" in sys.argv:
    solve_subset=partial(solve_subset,compact=True)
if "--fixed-intervals" in sys.argv:
    solve_subset=partial(solve_subset,fixed_intervals=True)
from placement_origins import allowed_origins
from placement_symmetry import interchangeable_rc,canonical_hint

bounds=(0,0,3,2)
def entry(ref):
    return dict(ref=ref,mandatory=False,region=None,options=[dict(w=w,h=h,side=s,rotation=i,members=[dict(ref=ref,side=s,rect=[0,0,w,h])],shadows=[]) for s in ['F','B'] for i,(w,h) in enumerate([(2,1),(1,2)])])
def occupied(e,pose):
    o=e['options'][pose['option']];x,y=pose['x'],pose['y']
    return {(m['side'],x+i,y+j) for m in o['members']+o['shadows'] for i in range(m['rect'][0],m['rect'][2]) for j in range(m['rect'][1],m['rect'][3])}

records=[];checked=0;feasible_count=0
for case in range(5):
    d=dict(entries=[entry(r) for r in ['R1','R2','R3']],fixed=[],exclusions=[],functional_points={},functional_pairs=[],functional_gaps=[],hard_nonoverlap_pairs=[])
    if case==1:d['fixed']=[dict(ref='fixture',side='F',rect=[0,0,3,1])]
    if case==2:d['entries'][0]['region']=[0,0,2,2]
    if case==3:d['exclusions']=[[1,0,2,2]]
    if case==4:
        # A numeric fixed-face electrical rule excludes R1 from symmetry.
        d['functional_points']={'anchor':dict(fixed_um=[0,0],side=1),'r':dict(entry='R1',options=[dict(offset_um=[0,0],side=int(o['side']=='B')) for o in d['entries'][0]['options']])}
        d['functional_pairs']=[{'from':'anchor','to':'r','max_L1_um':3,'same_face':True}]
    entries={e['ref']:e for e in d['entries']};poses={r:dict(ref=r,option=0,x=0,y=0) for r in entries}
    ds={r:[[i,*cell] for i,o in enumerate(e['options']) for cell in allowed_origins(d,e,o,bounds)] for r,e in entries.items()}
    classes=interchangeable_rc(d,set(entries),ds)
    if case in (2,4):assert all('R1' not in g for g in classes)
    obstacles={(q['side'],x,y) for q in d['fixed'] for x in range(q['rect'][0],q['rect'][2]) for y in range(q['rect'][1],q['rect'][3])}
    obstacles.update((s,x,y) for a,b,c,t in d['exclusions'] for s in ['F','B'] for x in range(a,c) for y in range(b,t))
    choices=[]
    for r,e in entries.items():
        ps=[]
        for i,o in enumerate(e['options']):
            for x,y in itertools.product(range(4-o['w']),range(3-o['h'])):
                if e['region'] and x+o['w']>e['region'][2]:continue
                pose=dict(ref=r,option=i,x=x,y=y)
                if not occupied(e,pose)&obstacles:ps.append(pose)
        choices.append(ps)
    def feasible(ps):
        seen=set()
        for pose in ps:
            cells=occupied(entries[pose['ref']],pose)
            if cells & (seen|obstacles):return False
            seen.update(cells)
        if case==4:
            a=next(p for p in ps if p['ref']=='R1');o=entries['R1']['options'][a['option']]
            if o['side']!='B' or a['x']+a['y']>1:return False
        return True
    count=0
    for ps in itertools.product(*choices):
        checked+=1
        if not feasible(ps):continue
        count+=1
        canonical=canonical_hint({p['ref']:p for p in ps},classes,bounds)
        assert feasible(list(canonical.values())),(case,ps,canonical)
        for g in classes:
            values=[canonical[r]['x']+4*canonical[r]['y'] for r in g]
            assert values==sorted(values)
    for enabled in [False,True]:
        result,record=solve_subset(d,poses,set(entries),seconds=3,workers=1,bounds=bounds,symmetry=enabled)
        assert record['status']!='UNKNOWN'
        assert bool(result)==bool(count),(case,enabled,record,count)
        if result:assert feasible(list(result.values()))
    records.append(dict(case=case,feasible_layouts=count,classes=classes))
    feasible_count+=count
# Identical bounding boxes alone do not qualify entries with shadows or rules.
d['hard_nonoverlap_pairs']=[['R2','R3']]
assert interchangeable_rc(d,set(entries),ds)==[]
print(json.dumps(dict(cases=5,grid_layouts=checked,feasible_layouts=feasible_count,every_feasible_orbit_retains_canonical_member=True,solver_with_without_symmetry_agrees=True,hard_and_functional_endpoints_excluded=True,results=records)))
