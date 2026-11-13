#!/usr/bin/env python3
"""Physical-face regression using the integer encoding in the real PCB model."""
from pathlib import Path
import copy,json,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts'))
from placement_neighborhood import solve_subset
from functools import partial
if "--compact" in sys.argv:
    solve_subset=partial(solve_subset,compact=True)
if "--fixed-intervals" in sys.argv:
    solve_subset=partial(solve_subset,fixed_intervals=True)

def entry(ref,side):
    return dict(ref=ref,options=[dict(w=1,h=1,members=[dict(ref=ref,side=side,rect=[0,0,1,1])],shadows=[])])

cases=[]
# Coincident 1x1 parts on opposite copper faces have enough geometric space,
# but cannot meet a same-face electrical constraint. Test numeric, textual and
# mixed source encodings for moving, frozen and fixed electrical endpoints.
for encoding in ['numeric','text','mixed']:
    sf,sb={'numeric':(0,1),'text':('F','B'),'mixed':(0,'B')}[encoding]
    for endpoint in ['moving','frozen','fixed']:
        d=dict(entries=[entry('A','F'),entry('B','B')],fixed=[],exclusions=[],functional_gaps=[],functional_pairs=[],functional_points={})
        poses={r:dict(ref=r,x=0,y=0,option=0) for r in ['A','B']}
        d['functional_points']['a']=dict(entry='A',options=[dict(offset_um=[0,0],side=sf)])
        d['functional_points']['b']=(dict(fixed_um=[0,0],side=sb) if endpoint=='fixed' else dict(entry='B',options=[dict(offset_um=[0,0],side=sb)]))
        free={'A','B'} if endpoint=='moving' else {'A'}
        result,record=solve_subset(d,poses,free,workers=1,bounds=(0,0,1,1))
        assert result,(encoding,endpoint,'Opposite faces must be geometrically legal')
        d['functional_pairs']=[{'from':'a','to':'b','max_L1_um':2,'same_face':True}]
        result,record=solve_subset(d,poses,free,workers=1,bounds=(0,0,1,1))
        assert result is None and record['status']=='INFEASIBLE',(encoding,endpoint,'Cross-face electrical relation incorrectly accepted',result)
        # Same-face positive control uses a fixed electrical point; the other
        # physical part remains on B and cannot create a geometric collision.
        d['functional_points']['b']=dict(fixed_um=[0,0],side=sf)
        result,record=solve_subset(d,poses,free,workers=1,bounds=(0,0,1,1))
        assert result,(encoding,endpoint,'Same-face point should remain legal')
        cases.append(dict(encoding=encoding,endpoint=endpoint,positive_and_negative_pass=True))
print(json.dumps(dict(scenarios=27,cases=cases,real_numeric_face_encoding_covered=True)))
