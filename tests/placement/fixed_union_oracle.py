#!/usr/bin/env python3
"""Independent occupied-cell union coverage and pairwise disjointness oracle."""
from pathlib import Path
import itertools,json,random,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts'))
from placement_fixed_union import disjoint_union

rng=random.Random(98547);bounds=(0,0,6,5)
for case in range(400):
    rs=[]
    for i in range(rng.randrange(8)):
        x,y=rng.randrange(-3,8),rng.randrange(-3,7)
        rs.append((x,y,x+rng.randrange(1,5),y+rng.randrange(1,5)))
    if case%4==0 and rs:rs.append(rs[0])
    boxes=disjoint_union(rs,bounds)
    source={(x,y) for x,y in itertools.product(range(6),range(5)) if any(a<=x<c and b<=y<d for a,b,c,d in rs)}
    covered=set()
    for a,b,c,d in boxes:
        cells={(x,y) for x in range(a,c) for y in range(b,d)}
        assert cells<=source and not cells&covered
        covered.update(cells)
    assert covered==source,(case,rs,boxes)
print(json.dumps(dict(cases=400,clipped_union_exact=True,rectangles_disjoint=True,duplicates_and_overlapping_frozen_reserves_supported=True)))
