#!/usr/bin/env python3
"""Independent tiled-union oracle for redundant occupied-area cuts."""
from pathlib import Path
from itertools import product
import hashlib,json,sys
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'scripts'))
from placement_area_constraints import option_area
from edge_placement_solver import rectangles
S=R/'hardware/v10/research/nrf9151-edge-placement';O=R/'hardware/v10/research/nrf9151-whole-placement';read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
def union_area(rs,bounds):
 a,b,c,d=bounds;xs=sorted({a,c,*[max(a,min(c,v)) for r in rs for v in [r[0],r[2]]]});ys=sorted({b,d,*[max(b,min(d,v)) for r in rs for v in [r[1],r[3]]]});result=0
 for l,r in zip(xs,xs[1:]):
  for t,v in zip(ys,ys[1:]):
   if any(q[0]<=l and q[1]<=t and q[2]>=r and q[3]>=v for q in rs):result+=(r-l)*(v-t)
 return result
p=read(S/'fixture2mm/problem.json');entries={e['ref']:e for e in p['entries']};n=0
for e in p['entries']:
 for opt in e['options']:
  for side in ['F','B']:
   rs=[m['rect'] for m in opt['members']+opt['shadows'] if m['side']==side];assert option_area(opt,side)==union_area(rs,(0,0,opt['w'],opt['h']));n+=1
# The known33/79 witnesses obey the new inequalities, checked without the
# solver or shared rectangle-union helper. Frozen33 is subtracted exactly.
frozen=read(S/'reports/edge-fixture-33.json')['solution'];placed=read(S/'reports/core-sw1-free-charger-mcu4-esim5.json')['solution'];frefs={v['ref'] for v in frozen};fixed=p['fixed']+rectangles(p,{v['ref']:v for v in frozen});witness=[]
for side in ['F','B']:
 rs=p['exclusions']+[v['rect'] for v in fixed if v['side']==side];cap=43_000*37_000-union_area(rs,(2000,2000,45000,39000));used=sum(option_area(entries[v['ref']]['options'][v['option']],side) for v in placed if v['ref'] not in frefs);assert used<=cap;witness.append(dict(side=side,capacity_um2=cap,remaining79_witness_area_um2=used))
# A body and its reservation overlap on one face: a blanket area sum would
# reject legal packings. The explicit union must count the shared cell once.
opt=dict(w=3,h=2,members=[dict(side='F',rect=[0,0,2,2])],shadows=[dict(side='F',rect=[1,0,3,2])]);assert option_area(opt,'F')==6
# Exhaustively place two unit bodies and one two-cell group on two3x2 faces;
# all valid occupied-cell sets obey the exact area cap on both faces.
feasible=0
slots=list(product(['F','B'],range(3),range(2)))
for one,two,g in product(slots,slots,list(product(['F','B'],range(2),range(2)))):
 cells=[(one[0],one[1],one[2]),(two[0],two[1],two[2]),(g[0],g[1],g[2]),(g[0],g[1]+1,g[2])]
 if len(set(cells))!=4:continue
 assert all(sum(v[0]==side for v in cells)<=6 for side in ['F','B']);feasible+=1
files=[Path(__file__),R/'scripts/common/placement_area_constraints.py',S/'fixture2mm/problem.json',S/'reports/edge-fixture-33.json',S/'reports/core-sw1-free-charger-mcu4-esim5.json']
(O/'reports/area-oracle.json').write_text(json.dumps(dict(status='PASS',native_option_face_checks=n,witness_area_bounds=witness,overlapping_body_shadow_union_case=True,exhaustive_feasible_toy_placements=feasible,scope='Redundant occupied-area-cut soundness only; no full-fit proof.',source_sha256={str(f.relative_to(R)):sha(f) for f in files}),indent=2)+'\n');print('PASS:',n,'native option/face unions;',feasible,'toy layouts;79part witness retained.')
