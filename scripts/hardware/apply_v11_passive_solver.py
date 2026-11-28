#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Validate solver coordinates independently before conditionally saving a PCB."""
from pathlib import Path
import copy,json,hashlib,shutil
import pcbnew as p
import argparse
ap=argparse.ArgumentParser();ap.add_argument('--lte-bypass',action='store_true');ap.add_argument('--power-groups',action='store_true');ap.add_argument('--compact-charger','--compact-power',dest='compact_charger',action='store_true');ap.add_argument('--result',default='solver-result.json',help='Result filename inside cp-sat');args=ap.parse_args();assert Path(args.result).name==args.result
if args.compact_charger:args.power_groups=True
if args.power_groups:args.lte_bypass=True
root=Path(__file__).resolve().parents[2];folder=root/('hardware/v10/research/power-groups-compact' if args.compact_charger else 'hardware/v10/research/power-groups' if args.power_groups else 'hardware/v10/research/lte-bypass-packing' if args.lte_bypass else 'hardware/v10/research/camera-ldo-packing')
src=folder/'joint-placement';out=folder/'cp-sat'
d=json.loads((out/'problem.json').read_text());r=json.loads((out/args.result).read_text())
assert r['problem_sha256']==hashlib.sha256((out/'problem.json').read_bytes()).hexdigest()
for name,digest in d['source_sha256'].items():assert hashlib.sha256((root/name).read_bytes()).hexdigest()==digest,name
def overlap(a,b):return a[0]<b[2] and b[0]<a[2] and a[1]<b[3] and b[1]<a[3]
report=dict(solver=r.get('solver','OR-Tools CP-SAT'),result_file=args.result,solver_status=r['status'],candidate_checked=False,applied=False,full_fit_proven=False)
if r['status'] not in ('FEASIBLE','OPTIMAL'):
 report['reason']='No returned solution; source board/report preserved.'
else:
 items={a['ref']:a for a in d['items']};placed=r['placements'];missing=r['unplaced']
 assert len({a['ref'] for a in placed})==len(placed)
 assert {a['ref'] for a in placed}|set(missing)==set(items)
 assert not {a['ref'] for a in placed}&set(missing)
 excluded=[(2000,2000,23000,31000),(43000,2000,45000,4000),(43000,37000,45000,39000),(2000,37000,4000,39000)]
 for i,a in enumerate(placed):
  rect=a['rect'];x,y,x2,y2=rect;item=items[a['ref']];w,h=item['w'],item['h']
  if a['rotate_relative']:w,h=h,w
  assert [x2-x,y2-y]==[w,h] and 2000<=x<x2<=45000 and 2000<=y<y2<=39000
  assert a['side'] in ('F','B')
  assert not any(overlap(rect,z) for z in excluded)
  assert not any(a['side']==z['side'] and overlap(rect,z['rect']) for z in d['obstacles'])
  assert not any(a['side']==z['side'] and overlap(rect,z['rect']) for z in placed[i+1:])
 report.update(candidate_checked=True,placed_RCs=len(placed),unplaced_RCs=len(missing),baseline_placed_RCs=r['baseline_count'])
 if len(placed)>r['baseline_count']:
  b=p.LoadBoard(str(src/'joint-xy-review.kicad_pcb'));fps={f.GetReference():f for f in b.GetFootprints()}
  def box(f):
   layer=p.B_CrtYd if f.GetLayer()==p.B_Cu else p.F_CrtYd
   bs=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==layer]
   v=[min(z.GetLeft() for z in bs),min(z.GetTop() for z in bs),max(z.GetRight() for z in bs),max(z.GetBottom() for z in bs)]
   return [n//1000 if i<2 else -(-n//1000) for i,n in enumerate(v)]
  data=json.loads((src/'joint-xy.json').read_text());eligible=set(items)
  for a in placed:
   f=fps[a['ref']]
   if ('B' if f.GetLayer()==p.B_Cu else 'F')!=a['side']:f.Flip(f.GetPosition(),False)
   if a['rotate_relative']:f.Rotate(f.GetPosition(),p.EDA_ANGLE(90,p.DEGREES_T))
   actual=box(f);v=a['rect'];f.Move(p.VECTOR2I((v[0]+100000+2-actual[0])*1000,(v[1]+100000+2-actual[1])*1000))
   actual=box(f);assert all(actual[i]>=v[i]+100000 if i<2 else actual[i]<=v[i]+100000 for i in range(4)),a['ref']
   a.update(rect_mm=[n/1000 for n in v],fixed=False,kind='conditional native courtyard',absolute_angle=f.GetOrientationDegrees())
  data['placements']=[a for a in data['placements'] if a['ref'] not in eligible]+placed
  data['unplaced_refs']=sorted((set(data['unplaced_refs'])-eligible)|set(missing))
  for i,ref in enumerate(sorted(set(data['unplaced_refs'])|set(data['candidate_only_refs']))):
   fps[ref].SetPosition(p.VECTOR2I(p.FromMM(160+(i%12)*12),p.FromMM(105+(i//12)*12)))
  data['full_XY_allocation']=not data['unplaced_refs'];data['passive_cp_sat']=dict(solver=r.get('solver','OR-Tools CP-SAT'),result_file=args.result,problem_sha256=r['problem_sha256'],solver_status=r['status'],baseline_RCs=r['baseline_count'],placed_RCs=len(placed),optimality_proven=r['optimality_proven'],scope=d['scope'])
  baseline=out/'baseline';baseline.mkdir(exist_ok=True)
  for name in ['joint-xy-review.kicad_pcb','joint-xy.json']:shutil.copyfile(src/name,baseline/name)
  p.SaveBoard(str(src/'joint-xy-review.kicad_pcb'),b);(src/'joint-xy.json').write_text(json.dumps(data,indent=2)+'\n')
  report['applied']=True
 else:report['reason']='No count improvement; source PCB/report preserved.'
(out/'apply-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
