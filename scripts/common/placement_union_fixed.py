import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Exact fixed-obstacle union coalescence; no physical reservation is changed."""
from placement_union_intervals import coalesce

def add_union_fixed_intervals(model,problem,bounds,intervals):
    count=0
    for side in ('F','B'):
        rects=problem['exclusions']+[q['rect'] for q in problem['fixed'] if q['side']==side]
        for i,(x,y,z,t) in enumerate(coalesce(rects,bounds)):
            intervals[side][0].append(model.new_fixed_size_interval_var(x,z-x,f'{side}_fixed_union{i}_x'))
            intervals[side][1].append(model.new_fixed_size_interval_var(y,t-y,f'{side}_fixed_union{i}_y'))
            count+=1
    return count
