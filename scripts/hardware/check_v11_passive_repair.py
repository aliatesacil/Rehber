#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent source/review comparison for passive placement repair experiments."""
import argparse, hashlib, json
from pathlib import Path
import pcbnew as p
root=Path(__file__).resolve().parents[2]
ap=argparse.ArgumentParser();ap.add_argument('--pool',action='store_true');args=ap.parse_args()
src=root/'hardware/v10/research/motor-egress/joint-placement';out=root/('hardware/v10/research/passive-pool/joint-placement' if args.pool else 'hardware/v10/research/passive-repack/joint-placement')
a=json.loads((src/'joint-xy.json').read_text());b=json.loads((out/'joint-xy.json').read_text())
boards=[p.LoadBoard(str(folder/'joint-xy-review.kicad_pcb')) for folder in (src,out)]
maps=[{f.GetReference():f for f in board.GetFootprints()} for board in boards];assert maps[0].keys()==maps[1].keys()
def signature(f):
 result=[]
 for q in f.Pads():
  # Flips/rotations change global axes; intrinsic pad dimensions do not.
  result.append((q.GetNumber(),q.GetNetname(),q.GetShape(),q.GetSize().x,q.GetSize().y,q.GetDrillSize().x,q.GetDrillSize().y,q.GetAttribute(),q.GetLayerSet().Contains(p.F_Paste) or q.GetLayerSet().Contains(p.B_Paste)))
 return sorted(result)
for ref in maps[0]:
 assert signature(maps[0][ref])==signature(maps[1][ref]),ref
 assert maps[0][ref].GetValue()==maps[1][ref].GetValue(),ref
for key in ('area_screen','assembly_constraints','motor_egress_constraints','candidate_only_refs','resistor_substitutions','translator_substitutions','speaker_substitution','required_inside_refs'):
 assert a[key]==b[key],key
assert not b['required_inside_missing']
assert len(b['unplaced_refs'])<=len(a['unplaced_refs'])
if not args.pool:
 repair=b['passive_repack'];assert repair['source_report_sha256']==hashlib.sha256((src/'joint-xy.json').read_bytes()).hexdigest()
 eligible=set(repair['eligible_refs']);old={v['ref']:v for v in a['placements']};new={v['ref']:v for v in b['placements']}
 for ref in old.keys()-eligible:assert old[ref]==new[ref],ref
 for key in ('crossface_RF_reservations','crossface_hole_reservations'):assert a[key]==b[key]
 assert repair['eligible_count']==len(eligible)==193
else:
 assert len(b['passive_pool_search']['eligible_refs'])==193
for f in ('fp-lib-table','joint-xy-review.kicad_pro'):assert (src/f).read_bytes()==(out/f).read_bytes()
report=dict(scope='Relative to motor-egress baseline; actual pad geometry/net/value signatures plus unchanged size/height/motor constraints',footprints_checked=len(maps[0]),pad_geometry_nets_values_preserved=True,required_non_RC_retained=True,area_and_component_constraints_unchanged=True,small_RC_pool_count=193,all_non_RC_positions_preserved=not args.pool,old_unplaced_RC=len(a['unplaced_refs']),new_unplaced_RC=len(b['unplaced_refs']),candidate_only_interfaces=3,decoupling_qualified=False,routing_qualified=False,full_fit_proven=False,physical_test=False)
(out.parent/'comparison-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
