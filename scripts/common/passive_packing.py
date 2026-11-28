import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Pure integer geometry helper for conservative R/C packing; no device rules."""
import random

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

def pack_pool(items, base, anchors, shadows, seed):
 """Return placements/unplaced for two-sided no-drill R/C items only.
 items contain ref,w,h,kind; axes/orientation refer to original input geometry.
 Caller owns height/side/drill eligibility checks and validates output separately.
 """
 free={s:list(base) for s in ('F','B')}
 for a in anchors+shadows:free[a['side']]=cut(free[a['side']],a['rect'])
 lookup={a['ref']:a for a in items};groups={}
 for a in sorted(items,key=lambda a:a['ref']):groups.setdefault(tuple(sorted((a['w'],a['h']))),[]).append(a['ref'])
 rng=random.Random(seed);ranks={sz:rng.random() for sz in groups};placed=[];mode=seed%6
 while groups:
  best=None
  for sz,refs in groups.items():
   for w,h in sorted(set([sz,sz[::-1]])):
    for side in ('F','B'):
     for fr in free[side]:
      fw,fh=fr[2]-fr[0],fr[3]-fr[1]
      if w>fw or h>fh:continue
      short=min(fw-w,fh-h);waste=fw*fh-w*h
      metrics=[(short,waste),(waste,short),(fw*fh,-w*h),(-w*h,short),(-max(w,h),short),(short,-w*h)][mode]
      for x in (fr[0],fr[2]-w):
       for y in (fr[1],fr[3]-h):
        tx=-x if seed%4>=2 else x;ty=-y if seed%8>=4 else y
        candidate=((*metrics,ranks[sz],ty,tx,side,w,h),sz,side,(x,y,x+w,y+h))
        if best is None or candidate<best:best=candidate
  if best is None:break
  _,sz,side,r=best;ref=groups[sz].pop(0)
  if not groups[sz]:del groups[sz]
  free[side]=cut(free[side],r);a=lookup[ref]
  placed.append(dict(ref=ref,rect=r,side=side,rotate_relative=(r[2]-r[0]!=a['w']),kind=a['kind'],fixed=False))
 return placed,sorted(ref for refs in groups.values() for ref in refs)
