#!/usr/bin/env python3
"""A backside reservation must block a moving part even with a free front."""
from pathlib import Path
import copy,json,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts'))
from placement_neighborhood import solve_subset

base=dict(entries=[
 dict(ref='A',options=[dict(w=1,h=1,members=[dict(ref='A',side='F',rect=[0,0,1,1])],shadows=[dict(ref='A-shadow',side='B',rect=[0,0,1,1])])]),
 dict(ref='B',options=[dict(w=1,h=1,members=[dict(ref='B',side='B',rect=[0,0,1,1])],shadows=[])])],
 fixed=[],exclusions=[],functional_points={},functional_pairs=[],functional_gaps=[],hard_nonoverlap_pairs=[])
poses={r:dict(ref=r,x=0,y=0,option=0) for r in ['A','B']};records=[]
for compact in [False,True]:
    d=copy.deepcopy(base)
    result,record=solve_subset(d,poses,set(poses),bounds=(0,0,1,1),workers=1,compact=compact)
    assert result is None and record['status']=='INFEASIBLE'
    # Presence changes with the option. Its omitted shadow cannot linger.
    d['entries'][0]['options'].append(copy.deepcopy(d['entries'][0]['options'][0]))
    d['entries'][0]['options'][1]['shadows']=[]
    result,record=solve_subset(d,poses,set(poses),bounds=(0,0,1,1),workers=1,compact=compact)
    assert result and result['A']['option']==1
    # A body has moved to the back; absence of a shadow does not free its body.
    d['entries'][0]['options'][1]['members'][0]['side']='B'
    result,record=solve_subset(d,poses,set(poses),bounds=(0,0,1,1),workers=1,compact=compact)
    assert result is None and record['status']=='INFEASIBLE'
    records.append(dict(compact=compact,shadow_blocks=True,absent_shadow_frees=True,changed_body_face_blocks=True))
print(json.dumps(dict(scenarios=6,both_encodings_agree=True,results=records)))
