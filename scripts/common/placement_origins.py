import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Exact fixed-obstacle subtraction for integer-micrometre group origins.

Cells use inclusive integer bounds. Touching reserved rectangle edges is legal,
just as in NoOverlap2D. No physical reservations or group geometry are altered.
"""
BOUNDS=(2000,2000,45000,39000)

def origin_bounds(entry,option,bounds=BOUNDS):
    a,b,c,d=bounds
    if entry.get('region'):
        x,y,z,t=entry['region'];a=max(a,x);b=max(b,y);c=min(c,z);d=min(d,t)
    return a,b,c-option['w'],d-option['h']

def clipped_obstacles(problem,side,bounds=BOUNDS):
    a,b,c,d=bounds
    rs=problem['exclusions']+[r['rect'] for r in problem['fixed'] if r['side']==side]
    return [(max(x,a),max(y,b),min(z,c),min(t,d)) for x,y,z,t in rs
            if max(x,a)<min(z,c) and max(y,b)<min(t,d)]

def forbidden_origins(problem,entry,option,bounds=BOUNDS):
    a,b,c,d=origin_bounds(entry,option,bounds)
    if a>c or b>d:return []
    rs=[]
    for member in option['members']+option['shadows']:
        l,t,r,v=member['rect']
        for x,y,z,w in clipped_obstacles(problem,member['side'],bounds):
            # Positive-area intersection: origin+l < z AND origin+r > x.
            # At integer origins this means [x-r+1, z-l-1] inclusively.
            q=(max(a,x-r+1),max(b,y-v+1),min(c,z-l-1),min(d,w-t-1))
            if q[0]<=q[2] and q[1]<=q[3]:rs.append(q)
    return sorted(set(rs))

def allowed_origins(problem,entry,option,bounds=BOUNDS):
    a,b,c,d=origin_bounds(entry,option,bounds)
    if a>c or b>d:return []
    forbidden=forbidden_origins(problem,entry,option,bounds)
    xs=sorted({a,c+1,*[v for r in forbidden for v in (r[0],r[2]+1)]})
    cells=[];previous={}
    for x,x2 in zip(xs,xs[1:]):
        spans=sorted((y,t+1) for l,y,r,t in forbidden if l<x2 and r>=x)
        merged=[]
        for y,t in spans:
            if merged and y<=merged[-1][1]:merged[-1][1]=max(merged[-1][1],t)
            else:merged.append([y,t])
        free=[];cursor=b
        for y,t in merged:
            if cursor<y:free.append((cursor,y-1))
            cursor=max(cursor,t)
        if cursor<=d:free.append((cursor,d))
        current={}
        for y,t in free:
            key=(y,t);index=previous.get(key)
            if index is not None and cells[index][2]+1==x:
                cells[index]=(cells[index][0],y,x2-1,t)
            else:index=len(cells);cells.append((x,y,x2-1,t))
            current[key]=index
        previous=current
    return cells
