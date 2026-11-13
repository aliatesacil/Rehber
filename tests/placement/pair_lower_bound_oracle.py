"""Exhaustively enumerate disjoint rectangles, independently of the edge formula."""
from pathlib import Path
import itertools,json,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts'))
from extend_v11_pair_preflight import side_minima
cases=0
for aw,ah,bw,bh in itertools.product([1,2,4],repeat=4):
 for ax,ay,bx,by in [(0,0,0,0),(aw,ah,bw,bh),(aw//2,ah//2,bw//2,bh//2),(aw,0,0,bh),(0,ah,bw,0)]:
  distances=[]
  for x in range(-bw,aw+1):
   for y in range(-bh,ah+1):
    overlap=max(0,x)<min(aw,x+bw) and max(0,y)<min(ah,y+bh)
    if not overlap:distances.append(abs(ax-(x+bx))+abs(ay-(y+by)))
  expected=min(distances)
  got=min(side_minima([0,0,aw,ah],[ax,ay],[0,0,bw,bh],[bx,by]))
  assert expected==got,(aw,ah,bw,bh,ax,ay,bx,by,expected,got)
  cases+=1
print(json.dumps(dict(status='PASS',cases=cases,method='Independent exhaustive integer-origin/positive-area-overlap enumeration; boundary pad positions and asymmetric sizes included.'),indent=2))
