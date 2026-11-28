#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Read actual drills and side assignments in old/new review PCBs."""
from pathlib import Path
import json, math, hashlib, shutil, argparse
import pcbnew as p
ROOT=Path(__file__).resolve().parents[2]
parser=argparse.ArgumentParser()
parser.add_argument('--search-corners',action='store_true')
parser.add_argument('--switch-clearance',action='store_true')
parser.add_argument('--motor-egress',action='store_true')
args=parser.parse_args()
if args.motor_egress:args.switch_clearance=True
if args.switch_clearance:args.search_corners=True
BASE=ROOT/'hardware/v10/research/assembly-clearance'
OUT=ROOT/'hardware/v10/research/corner-search' if args.search_corners else BASE
if args.switch_clearance:OUT=ROOT/'hardware/v10/research/switch-clearance'
if args.motor_egress:OUT=ROOT/'hardware/v10/research/motor-egress'
c=json.loads(((ROOT/'hardware/v10/research/switch-clearance' if args.switch_clearance else BASE)/'constraints.json').read_text())
m=json.loads((ROOT/'mechanical/v11/interface.json').read_text())
assert abs(m['board']['z']-c['board_lower_z_mm'])<1e-8
assert abs(c['board_lower_z_mm']-c['floor_top_z_mm']-c['minimum_assumed_floor_gap_mm']-c['max_lower_assembled_height_mm'])<1e-8
def circle_rect(cx,cy,r,box):
 x,y,x2,y2=box
 dx=max(x-cx,0,cx-x2);dy=max(y-cy,0,cy-y2)
 return dx*dx+dy*dy<r*r
def inspect(folder):
 b=p.LoadBoard(str(folder/'joint-xy-review.kicad_pcb'))
 report=json.loads((folder/'joint-xy.json').read_text())
 rows={v['ref']:v for v in report['placements']}
 fps={f.GetReference():f for f in b.GetFootprints()}
 defects=[];drills=[];height=[]
 for ref,f in fps.items():
  if ref not in rows or ref in report['candidate_only_refs']:continue
  side='B' if f.GetLayer()==p.B_Cu else 'F'
  for q in f.Pads():
   if not q.GetDrillSize().x:continue
   assert q.GetDrillSize().x==q.GetDrillSize().y
   cx=p.ToMM(q.GetPosition().x)-100;cy=p.ToMM(q.GetPosition().y)-100
   radius=p.ToMM(q.GetDrillSize().x)/2
   other='F' if side=='B' else 'B'
   hits=[v['ref'] for v in rows.values() if v['side']==other and circle_rect(cx,cy,radius+c['hole_clearance_mm'],v['rect_mm'])]
   drill=dict(ref=ref,center_mm=[cx,cy],diameter_mm=radius*2,opposite_side=other,circle_plus_clearance_conflicts=hits)
   drills.append(drill)
   defects.extend({'drill':ref,'center_mm':[cx,cy],'opposite_reservation':hit} for hit in hits)
 for rule in c['height_constraints']:
  ref=rule['ref'];f=fps[ref]
  placed=ref in rows
  side='B' if f.GetLayer()==p.B_Cu else 'F'
  height.append(dict(ref=ref,placed=placed,side=side,assembled_allocation_mm=rule['assembled_allocation_mm'],bottom_budget_mm=c['max_lower_assembled_height_mm'],violates=placed and side=='B' and rule['assembled_allocation_mm']>c['max_lower_assembled_height_mm']))
 return dict(drills=drills,opposite_reservation_conflicts=defects,height_checks=height,
  height_violations=[v['ref'] for v in height if v['violates']],
  all_BOM_heights_checked=False,probe_fixture_protrusion_checked=False)
before=BASE/'joint-placement' if args.search_corners else ROOT/'hardware/v10/research/ov3660-camera/joint-placement'
if args.motor_egress:before=ROOT/'hardware/v10/research/switch-clearance/joint-placement'
after=OUT/'joint-placement'
r=dict(previous=inspect(before),corrected=inspect(after),full_fit_proven=False,physical_test=False)
assert len(r['previous']['drills'])==len(r['corrected']['drills'])==3
if args.motor_egress:
 assert not r['previous']['opposite_reservation_conflicts']
 assert not r['previous']['height_violations']
elif args.switch_clearance:
 assert not r['previous']['opposite_reservation_conflicts']
 assert set(r['previous']['height_violations'])=={'SW1','SW201','SW202'}
elif args.search_corners:
 assert not r['previous']['opposite_reservation_conflicts']
 assert not r['previous']['height_violations']
else:
 assert r['previous']['opposite_reservation_conflicts']
 assert set(r['previous']['height_violations'])=={'U202','U501'}
assert not r['corrected']['opposite_reservation_conflicts']
assert not r['corrected']['height_violations']
assert all(v['placed'] and v['side']=='F' for v in r['corrected']['height_checks'])
r['active_board_sha256']=hashlib.sha256((ROOT/'hardware/v10/electrical/rehber-v10-electrical.kicad_pcb').read_bytes()).hexdigest()
(OUT/'before-after.json').write_text(json.dumps(r,indent=2)+'\n')
for name in ('joint-xy-review.kicad_pro','fp-lib-table'):
 shutil.copyfile(before/name,after/name)
print(json.dumps(dict(previous_hole_conflicts=len(r['previous']['opposite_reservation_conflicts']),previous_height_violations=r['previous']['height_violations'],corrected_hole_conflicts=0,corrected_height_violations=0,full_fit_proven=False),indent=2))
