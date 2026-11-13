"""Compare new gap/cross-face constraints against exhaustive small grids."""
from pathlib import Path
import copy,itertools,json,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts'))
from nrf_grid_placement_solver import solve_subset

def option(w,h,side):
    return dict(side=side,w=w,h=h,members=[dict(ref='body',side=side,rect=[0,0,w,h])],shadows=[])
def exhaustive(problem,bounds,frozen,grid=1):
    domains=[]
    for e in problem['entries']:
        options=[]
        for oi,o in enumerate(e['options']):
            for x in range(bounds[0],bounds[2]-o['w']+1):
                for y in range(bounds[1],bounds[3]-o['h']+1):
                    if e['ref'] not in frozen and not e.get('region') and (x%grid or y%grid):continue
                    pose=dict(ref=e['ref'],option=oi,x=x,y=y)
                    if e['ref'] not in frozen or pose==frozen[e['ref']]:options.append(pose)
        domains.append(options)
    for a,b in itertools.product(*domains):
        ae,be=problem['entries'];ao=ae['options'][a['option']];bo=be['options'][b['option']]
        gap=max(b['x']-a['x']-ao['w'],a['x']-b['x']-bo['w'],b['y']-a['y']-ao['h'],a['y']-b['y']-bo['h'])
        if ao['side']==bo['side'] and gap<0:continue
        if any(gap<r['min_um'] for r in problem['functional_gaps']):continue
        ok=True
        for rule in problem['functional_pairs']:
            if rule.get('same_face',True) and ao['side']!=bo['side']:ok=False
            if abs(a['x']-b['x'])+abs(a['y']-b['y'])>rule['max_L1_um']-2:ok=False
        if ok:return True
    return False

records=[];bounds=(2000,2000,2006,2005)
for grid in [1,2,3]:
 for same in [True,False]:
  for gap in [0,1,2,4]:
   for limit in [3,5,9]:
    for frozen_b in [False,True]:
     entries=[dict(ref='A',mandatory=True,region=None,options=[option(2,3,'F'),option(3,2,'F')]),
              dict(ref='B',mandatory=True,region=None,options=[option(2,2,'B'),option(3,2,'F')])]
     points={n+':1':dict(entry=n,options=[dict(offset_um=[0,0],side=int(o['side']=='B')) for o in e['options']]) for n,e in zip(['A','B'],entries)}
     problem=dict(entries=entries,exclusions=[],fixed=[],functional_points=points,
         functional_pairs=[{'from':'A:1','to':'B:1','same_face':same,'max_L1_um':limit}],
         functional_gaps=[dict(entries=['A','B'],min_um=gap)])
     poses={n:dict(ref=n,option=0,x=2000,y=2000) for n in ['A','B']};poses['B']['x']=2004
     frozen={'B':poses['B']} if frozen_b else {}
     expected=exhaustive(problem,bounds,frozen,grid)
     result,status=solve_subset(problem,poses,set(poses)-set(frozen),seconds=3,workers=1,bounds=bounds,compact=True,symmetry=True,fixed_intervals=True,origin_grid_um=grid)
     assert status['status'] in ['OPTIMAL','FEASIBLE','INFEASIBLE','INFEASIBLE_EMPTY_DOMAIN'],status
     assert bool(result)==expected,(same,gap,limit,frozen_b,status)
     if result:
         # Freeze the returned candidate and verify the same independent oracle.
         assert exhaustive(problem,bounds,result,grid)
     records.append(dict(grid=grid,same_face=same,gap=gap,limit=limit,frozen_b=frozen_b,expected=expected,status=status['status']))
print(json.dumps(dict(cases=len(records),passed=True,cases_detail=records),indent=2))
