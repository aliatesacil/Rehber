import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Equivalent rectangle-union encoding; physical model and all native members stay intact."""
from collections import defaultdict
from placement_fixed_union import disjoint_union
from placement_intervals import add_compact_intervals

def coalesce(rectangles,bounds):
    rs=disjoint_union(rectangles,bounds)
    while True:
        before=len(rs)
        for axis in [0,1]:
            groups=defaultdict(list)
            for a,b,c,d in rs:
                if axis==0:groups[(b,d)].append((a,c))
                else:groups[(a,c)].append((b,d))
            out=[]
            for (lo,hi),spans in sorted(groups.items()):
                merged=[]
                for start,end in sorted(spans):
                    if merged and start==merged[-1][1]:merged[-1][1]=end
                    else:merged.append([start,end])
                for start,end in merged:
                    out.append((start,lo,end,hi) if axis==0 else (lo,start,hi,end))
            rs=out
        if len(rs)==before:return sorted(rs)

def union_entry(entry):
    options=[]
    for o in entry['options']:
        members=[]
        for side in ['F','B']:
            rects=[m['rect'] for m in o['members']+o['shadows'] if m['side']==side]
            bounds=(0,0,o['w'],o['h'])
            assert all(0<=a<c<=o['w'] and 0<=b<d<=o['h'] for a,b,c,d in rects)
            original_area=sum((c-a)*(d-b) for a,b,c,d in rects)
            merged=coalesce(rects,bounds)
            assert sum((c-a)*(d-b) for a,b,c,d in merged)==original_area,'Internal model rectangles must be disjoint'
            members += [dict(ref='UNION_'+side+'_'+str(i),side=side,rect=list(r)) for i,r in enumerate(merged)]
        options.append(dict(members=members,shadows=[]))
    return dict(ref=entry['ref'],options=options)

def add_union_intervals(model,entry,valid,x,y,opt,bounds,intervals):
    # Only interval geometry is substituted. Native court/edge/proximity/audits
    # still receive the original untouched entry and pad/net assignments.
    return add_compact_intervals(model,union_entry(entry),valid,x,y,opt,bounds,intervals)
