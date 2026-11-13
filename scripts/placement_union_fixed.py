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
