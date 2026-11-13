"""Disjoint exact union of the existing fixed reservations for NoOverlap2D."""
def disjoint_union(rectangles,bounds):
    a,b,c,d=bounds
    rs=[(max(a,x),max(b,y),min(c,z),min(d,t)) for x,y,z,t in rectangles]
    rs=[r for r in rs if r[0]<r[2] and r[1]<r[3]]
    xs=sorted({v for r in rs for v in (r[0],r[2])});out=[]
    for x,z in zip(xs,xs[1:]):
        spans=sorted((q[1],q[3]) for q in rs if q[0]<z and q[2]>x);merged=[]
        for y,t in spans:
            if merged and y<=merged[-1][1]:merged[-1][1]=max(t,merged[-1][1])
            else:merged.append([y,t])
        out.extend((x,y,z,t) for y,t in merged)
    return out


def add_fixed_intervals(model,problem,bounds,intervals):
    count=0
    for side in ('F','B'):
        rects=problem['exclusions']+[q['rect'] for q in problem['fixed'] if q['side']==side]
        for i,(x,y,z,t) in enumerate(disjoint_union(rects,bounds)):
            intervals[side][0].append(model.new_fixed_size_interval_var(x,z-x,f'{side}_fixed{i}_x'))
            intervals[side][1].append(model.new_fixed_size_interval_var(y,t-y,f'{side}_fixed{i}_y'))
            count+=1
    return count
