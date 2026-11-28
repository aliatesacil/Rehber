#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Repack small R/C courtyards around unchanged motor-egress anchors.
This does not qualify bypass proximity, routing, heights or manufacture.
"""
import argparse, copy, hashlib, json, random, shutil
from pathlib import Path
import pcbnew as p
root=Path(__file__).resolve().parents[2]
ap=argparse.ArgumentParser();ap.add_argument('--trials',type=int,default=48);ap.add_argument('--max-area',type=float,default=8);ap.add_argument('--output',type=Path);args=ap.parse_args();assert args.trials>0 and args.max_area>0
src=root/'hardware/v10/research/motor-egress/joint-placement'
out=args.output or root/'hardware/v10/research/passive-repack/joint-placement';out.mkdir(parents=True,exist_ok=True)
d=json.loads((src/'joint-xy.json').read_text());b=p.LoadBoard(str(src/'joint-xy-review.kicad_pcb'));fps={f.GetReference():f for f in b.GetFootprints()}
byref={a['ref']:a for a in d['placements']};S=1000

def box(f):
 layer=p.B_CrtYd if f.GetLayer()==p.B_Cu else p.F_CrtYd
 bs=[s.GetBoundingBox() for s in f.GraphicalItems() if s.GetLayer()==layer]
 vals=[min(v.GetLeft() for v in bs),min(v.GetTop() for v in bs),max(v.GetRight() for v in bs),max(v.GetBottom() for v in bs)]
 return tuple(v//1000 if i<2 else -(-v//1000) for i,v in enumerate(vals))
def contains(a,c):return a[0]<=c[0] and a[1]<=c[1] and a[2]>=c[2] and a[3]>=c[3]
def overlap(a,c):return a[0]<c[2] and c[0]<a[2] and a[1]<c[3] and c[1]<a[3]
def cut(free,r):
 new=[]
 for a in free:
  if not overlap(a,r):new.append(a);continue
  if a[0]<r[0]<a[2]:new.append((a[0],a[1],r[0],a[3]))
  if a[0]<r[2]<a[2]:new.append((r[2],a[1],a[2],a[3]))
  if a[1]<r[1]<a[3]:new.append((a[0],a[1],a[2],r[1]))
  if a[1]<r[3]<a[3]:new.append((a[0],r[3],a[2],a[3]))
 new=list(dict.fromkeys(new))
 return [a for i,a in enumerate(new) if not any(i!=j and contains(c,a) for j,c in enumerate(new))]
items={}
for ref,f in fps.items():
 if not ref.startswith(('R','C')):continue
 c=box(f);w,h=c[2]-c[0]+4,c[3]-c[1]+4
 if ref in byref:
  r=byref[ref]['rect'];w,h=r[2]-r[0],r[3]-r[1]
 if w*h>args.max_area*S*S:continue
 items[ref]=(w,h)
anchors=[copy.deepcopy(a) for a in d['placements'] if a['ref'] not in items]
free0={s:[(2000,2000,45000,39000)] for s in ('F','B')}
for s in free0:
 for r in [(2000,2000,23000,31000),(43000,2000,45000,4000),(43000,37000,45000,39000),(2000,37000,4000,39000)]:free0[s]=cut(free0[s],r)
for a in anchors+d['crossface_RF_reservations']+d['crossface_hole_reservations']:free0[a['side']]=cut(free0[a['side']],a['rect'])
# Group identical geometry: evaluate each shape once, retain every electrical ref.
groups={}
for ref,sz in sorted(items.items()):groups.setdefault(tuple(sorted(sz)),[]).append(ref)

def run(seed):
 rng=random.Random(seed);free=copy.deepcopy(free0);remaining=copy.deepcopy(groups);placed=[];mode=seed%6
 ranks={sz:rng.random() for sz in remaining}
 while remaining:
  candidates=[]
  for sz,refs in remaining.items():
   for w,h in sorted(set([sz,sz[::-1]])):
    for side in ('F','B'):
     for fr in free[side]:
      fw,fh=fr[2]-fr[0],fr[3]-fr[1]
      if w>fw or h>fh:continue
      short,long=min(fw-w,fh-h),max(fw-w,fh-h);waste=fw*fh-w*h
      metrics=[(short,waste),(waste,short),(fw*fh,-w*h),(-w*h,short),(-max(w,h),short),(short,-w*h)][mode]
      for x in (fr[0],fr[2]-w):
       for y in (fr[1],fr[3]-h):
        tx=-x if seed%4>=2 else x;ty=-y if seed%8>=4 else y
        # Small seeded shape tie changes remain deterministic.
        candidates.append(((*metrics,ranks[sz],ty,tx,side,w,h),sz,side,(x,y,x+w,y+h)))
  if not candidates:break
  _,sz,side,r=min(candidates);ref=remaining[sz].pop(0)
  if not remaining[sz]:del remaining[sz]
  free[side]=cut(free[side],r)
  old=byref.get(ref,{});placed.append(dict(ref=ref,rect=r,rect_mm=[v/S for v in r],side=side,fixed=False,kind=old.get('kind','active courtyard'),rotate_relative=False))
 return placed,sorted(ref for refs in remaining.values() for ref in refs)
oldmissing=sorted(set(d['unplaced_refs'])&set(items));heldmissing=sorted(set(d['unplaced_refs'])-set(items))
key=lambda missing:(len(missing),sum(items[r][0]*items[r][1] for r in missing))
best=(key(oldmissing),None,[copy.deepcopy(a) for a in d['placements'] if a['ref'] in items],oldmissing)
history=[]
for seed in range(args.trials):
 placed,missing=run(seed);history.append(dict(seed=seed,unplaced=len(missing)))
 if key(missing)<best[0]:best=(key(missing),seed,placed,missing);print('seed',seed,'small R/C outside',len(missing),flush=True)
 if not missing:break
_,seed,placed,missing=best
for a in placed:
 if seed is None:continue
 f=fps[a['ref']];r=a['rect'];side='B' if f.GetLayer()==p.B_Cu else 'F'
 if side!=a['side']:f.Flip(f.GetPosition(),False)
 c=box(f);cw,ch=c[2]-c[0],c[3]-c[1]
 if abs(cw-(r[2]-r[0]-4))>2:
  f.Rotate(f.GetPosition(),p.EDA_ANGLE(90,p.DEGREES_T));c=box(f)
 dx=r[0]+100*S+2-c[0];dy=r[1]+100*S+2-c[1]
 f.Move(p.VECTOR2I(p.FromMM(dx/S),p.FromMM(dy/S)))
 actual=box(f);assert contains(tuple(v+100*S for v in r),actual),(a['ref'],r,actual)
for i,ref in enumerate(sorted(set(missing+heldmissing+d['candidate_only_refs']))):fps[ref].SetPosition(p.VECTOR2I(p.FromMM(160+(i%12)*12),p.FromMM(105+(i//12)*12)))
d['placements']=anchors+placed;d['unplaced_refs']=missing+heldmissing
for i,a in enumerate(d['placements']):
 for c in d['placements'][i+1:]:assert a['side']!=c['side'] or not overlap(a['rect'],c['rect']),(a['ref'],c['ref'])
d['passive_repack']=dict(source_report_sha256=hashlib.sha256((src/'joint-xy.json').read_bytes()).hexdigest(),source_board_sha256=hashlib.sha256((src/'joint-xy-review.kicad_pcb').read_bytes()).hexdigest(),max_courtyard_area_mm2=args.max_area,eligible_refs=sorted(items),eligible_count=len(items),preserved_anchor_refs=sorted(a['ref'] for a in anchors),before_unplaced=len(oldmissing),after_unplaced=len(missing),selected_seed=seed,trials=history,unchanged_pad_geometries=True,unchanged_mounting_boxes=True,method='Remove small R/C; grouped global best-fit shape selection at four free-box corners; six scoring modes. Keep baseline if no improvement.')
d['full_XY_allocation']=not d['unplaced_refs'];d['limitations'].append('Small-R/C repair does not qualify electrical grouping, decoupling distance, high-current loops or routing. Non-R/C placements and all cross-face reservations remain unchanged.')
p.SaveBoard(str(out/'joint-xy-review.kicad_pcb'),b)
(out/'joint-xy.json').write_text(json.dumps(d,indent=2)+'\n')
for name in ('joint-xy-review.kicad_pro','fp-lib-table'):shutil.copyfile(src/name,out/name)
print('Result:',len(oldmissing),'->',len(missing),'small R/C outside;',len(d['unplaced_refs'])+len(d['candidate_only_refs']),'actual footprints outside; active board unchanged')
