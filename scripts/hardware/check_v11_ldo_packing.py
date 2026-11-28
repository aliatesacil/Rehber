#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Audit the passive placement step against its preserved native baseline, including anchors."""
from pathlib import Path
import json,hashlib,re,csv
import pcbnew as p
import argparse
ap=argparse.ArgumentParser();ap.add_argument('--lte-bypass',action='store_true');ap.add_argument('--power-groups',action='store_true');ap.add_argument('--compact-charger','--compact-power',dest='compact_charger',action='store_true');ap.add_argument('--result',default='solver-result.json',help='Result filename inside cp-sat');args=ap.parse_args();assert Path(args.result).name==args.result
if args.compact_charger:args.power_groups=True
if args.power_groups:args.lte_bypass=True
root=Path(__file__).resolve().parents[2];out=root/('hardware/v10/research/power-groups-compact' if args.compact_charger else 'hardware/v10/research/power-groups' if args.power_groups else 'hardware/v10/research/lte-bypass-packing' if args.lte_bypass else 'hardware/v10/research/camera-ldo-packing')
problem=json.loads((out/'cp-sat/problem.json').read_text());result=json.loads((out/'cp-sat'/args.result).read_text())
apply=json.loads((out/'cp-sat/apply-check.json').read_text());assert apply['applied']
before=out/'cp-sat/baseline/joint-xy-review.kicad_pcb';after=out/'joint-placement/joint-xy-review.kicad_pcb'
key=str((out/'joint-placement/joint-xy-review.kicad_pcb').relative_to(root))
assert hashlib.sha256(before.read_bytes()).hexdigest()==problem['source_sha256'][key]
key=key.replace('joint-xy-review.kicad_pcb','joint-xy.json')
assert hashlib.sha256((out/'cp-sat/baseline/joint-xy.json').read_bytes()).hexdigest()==problem['source_sha256'][key]
boards=[p.LoadBoard(str(f)) for f in [before,after]];fps=[{f.GetReference():f for f in b.GetFootprints()} for b in boards]
assert fps[0].keys()==fps[1].keys() and len(fps[1])==254
def logical(f):return sorted((q.GetNumber(),q.GetNetname(),q.GetSize().x,q.GetSize().y,q.GetShape(),q.GetAttribute(),q.GetLocalSolderMaskMargin(),q.GetLocalSolderPasteMargin()) for q in f.Pads())
def placed_signature(f):return (logical(f),f.GetLayer(),tuple(f.GetPosition()),f.GetOrientationDegrees(),sorted((q.GetNumber(),tuple(q.GetPosition()),q.GetOrientationDegrees()) for q in f.Pads()))
movable={a['ref'] for a in problem['items']};candidates={'J2','J701','U604'}
for ref in fps[0]:
 assert logical(fps[0][ref])==logical(fps[1][ref]),ref
 if ref not in movable|candidates:assert placed_signature(fps[0][ref])==placed_signature(fps[1][ref]),ref
old=json.loads((out/'cp-sat/baseline/joint-xy.json').read_text());new=json.loads((out/'joint-placement/joint-xy.json').read_text())
oldrows={a['ref']:a for a in old['placements'] if a['ref'] not in movable};newrows={a['ref']:a for a in new['placements'] if a['ref'] not in movable}
assert oldrows==newrows
if args.lte_bypass:assert old['lte_bypass_group']==new['lte_bypass_group']
if args.power_groups:assert old['power_cells']==new['power_cells']
for name in ['area_screen','assembly_constraints','motor_egress_constraints','crossface_hole_reservations','crossface_RF_reservations','camera_bypass_cells','modem_tolerance_courtyard']:
 assert old[name]==new[name],name
assert set(new['unplaced_refs'])==set(result['unplaced']) and all(r.startswith(('R','C')) for r in new['unplaced_refs'])
before_count=sum(a['ref'] in movable for a in old['placements'])
after_count=sum(a['ref'] in movable for a in new['placements'])
assert before_count==result['baseline_count'] and after_count==result['placed_count'] and after_count>before_count
rules=json.loads(((root/'hardware/v10/research/camera-ldo-packing' if args.lte_bypass else out)/'cells.json').read_text());assert len(rules['cells'])==8
assert sum(len(c['variants']) for c in rules['cells'])==32
assert sum(len(c['capacitors']) for c in rules['cells'])==16
paths=re.findall(r'\(uri "([^"]+)"\)',(out/'joint-placement/fp-lib-table').read_text())
for path in paths:assert Path(path.replace('${KIPRJMOD}',str(out/'joint-placement'))).resolve().is_dir()
with (out/'remaining-passives.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['reference','value','status'])
 for ref in new['unplaced_refs']:w.writerow([ref,fps[1][ref].GetValue(),'required; outside PCB'])
report=dict(scope='Independent before/after passive placement native readback and preserved obstacles',footprints_compared=254,
 movable_passive_refs=len(movable),unchanged_native_anchor_refs=len(set(fps[0])-movable-candidates),unchanged_obstacle_envelopes=len(oldrows),
 unchanged_crossface_RF_regions=3,unchanged_crossface_hole_regions=3,camera_supply_pairs=16,template_face_rotation_variants=32,
 all_pad_shapes_sizes_nets_preserved=True,source_library_paths_checked=len(paths),
 RCs_before=before_count,RCs_after=after_count,
 actual_footprints_inside=len(({a['ref'] for a in new['placements']}&set(fps[1]))-candidates),
 actual_footprints_outside=len(set(new['unplaced_refs'])|candidates),
 solver=result.get('solver','OR-Tools CP-SAT'),result_file=args.result,solver_status=result['status'],solver_optimality_proven=result['optimality_proven'],source_baseline_hashes_match=True,
 saved_board_sha256=hashlib.sha256(after.read_bytes()).hexdigest(),full_fit_proven=False,physical_test=False)
(out/'solver-readback-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
