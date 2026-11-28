import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Exact union area and one-axis strip occupancy lower bounds."""

def union_area(rs):
    xs=sorted({v for r in rs for v in (r[0],r[2])});area=0
    for x,z in zip(xs,xs[1:]):
        spans=sorted((y,t) for l,y,r,t in rs if l<z and r>x);end=None;height=0
        for y,t in spans:
            height+=t-y if end is None else max(0,t-max(y,end))
            end=t if end is None else max(end,t)
        area+=(z-x)*height
    return area

def intersect(a,b):
    q=(max(a[0],b[0]),max(a[1],b[1]),min(a[2],b[2]),min(a[3],b[3]))
    return q if q[0]<q[2] and q[1]<q[3] else None

def minimum(o,cell,cut):
    axis=cut['axis'];lo,hi=cut['lo'],cut['hi'];start,end=cell[axis],cell[axis+2]
    members=[v['rect'] for v in o['members']+o['shadows'] if v['side']==cut['side']]
    points={start,end}
    for r in members:
        points.update(v for edge in [lo,hi] for v in [edge-r[axis],edge-r[axis+2]] if start<=v<=end)
    # Area is continuous piecewise linear in this single origin coordinate;
    # these are all slope changes, so its minimum occurs at a listed point.
    def value(q):
        return sum(max(0,min(hi,q+r[axis+2])-max(lo,q+r[axis]))*(r[3-axis]-r[1-axis]) for r in members)
    return min(value(q) for q in points)
