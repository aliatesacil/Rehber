#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Saved native power-group pin and face checks; not a routed-loop simulation."""
from pathlib import Path
from review_folder import select_review_folder
import json,hashlib,math
import pcbnew as p
import argparse
ap=argparse.ArgumentParser();ap.add_argument('--gallery',action='store_true');ap.add_argument('--compact-charger','--compact-power',dest='compact_charger',action='store_true');ap.add_argument('--review-folder');args=ap.parse_args()
root=Path(__file__).resolve().parents[2];folder=root/('hardware/v10/research/power-groups-compact' if args.compact_charger else 'hardware/v10/research/power-groups')
folder=select_review_folder(root,folder,args.review_folder)
rules=json.loads((folder/'cells.json').read_text())
source=root/rules['source_board'];assert hashlib.sha256(source.read_bytes()).hexdigest()==rules['source_board_sha256']
boardpath=folder/('gallery/power-groups-review.kicad_pcb' if args.gallery else 'joint-placement/joint-xy-review.kicad_pcb')
boards=[p.LoadBoard(str(f)) for f in [source,boardpath]]
fps=[{f.GetReference():f for f in b.GetFootprints()} for b in boards]
d=json.loads((folder/('gallery/layout.json' if args.gallery else 'joint-placement/joint-xy.json')).read_text());assert d['power_cells']==rules
rows={r['ref']:r for r in d['placements']}
assert set(fps[1])<=set(fps[0]) and len(fps[1])==(29 if args.gallery else 254)
def signature(f):
 return (f.GetValue(),f.GetFPID().GetLibNickname(),f.GetFPID().GetLibItemName(),sorted((q.GetNumber(),q.GetNetname(),q.GetShape(),q.GetSize().x,q.GetSize().y,q.GetDrillSize().x,q.GetDrillSize().y,q.GetAttribute(),q.GetLocalSolderMaskMargin(),q.GetLocalSolderPasteMargin()) for q in f.Pads()))
for ref in fps[1]:assert signature(fps[0][ref])==signature(fps[1][ref]),ref
expected={'U1':{'L1','C1','C2','C3','C4','C5','C6','C7','C25'},
          'U2':{'L2','C8','C9','C10','C11','C12'},
          'U3':{'C13','C14','C18','R11','R12'},
          'U4':{'L3','C19','C20','C21','R14'}}
def distance(a,c):return math.hypot(p.ToMM(a.GetPosition().x-c.GetPosition().x),p.ToMM(a.GetPosition().y-c.GetPosition().y))
results=[]
for cell in rules['cells']:
 parent=cell['ref'];assert set(cell['members_refs'])==expected[parent]
 assert len(cell['variants'])==8
 for ref in {parent}|expected[parent]:
  assert ref in rows and rows[ref]['cell_parent']==parent
  # Independent manufacturer-required bootstrap face relationship.
  assert (fps[1][ref].GetLayer()!=fps[1][parent].GetLayer())==(ref=='C1')
 for rule in cell['pair_rules']:
  af=fps[1][rule['from_ref']];cf=fps[1][rule['to_ref']]
  aps=[q for q in af.Pads() if q.GetNumber() in rule['from_pins']]
  cps=[q for q in cf.Pads() if q.GetNumber()==rule['to_pin']]
  assert aps and cps and all(q.GetNetname()==rule['net'] for q in aps+cps)
  value=min(distance(a,c) for a in aps for c in cps)
  assert value<=rule['XY_limit_mm']+1e-6,(rule,value)
  assert (af.GetLayer()!=cf.GetLayer())==rule['opposite_face']
  results.append(dict(**rule,actual_distance_mm=value))
assert len(results)==30
by_to={(r['to_ref'],r['to_pin']):r['actual_distance_mm'] for r in results}
assert by_to[('C25','1')]<by_to[('C4','1')]
assert by_to[('C12','1')]<min(by_to[(ref,'1')] for ref in ['C9','C10','C11'])
assert not list(boards[1].GetTracks()) and not list(boards[1].Zones())
report=dict(scope='Independent saved KiCad native pad/face audit of four power groups',footprints_compared=len(fps[1]),gallery_only=args.gallery,
            footprints_values_pad_shapes_nets_preserved=True,groups=4,group_members=29,pair_count=30,pairs=results,
            bootstrap_opposite_face=True,smallest_PMID_and_converter_output_caps_closest=True,
            numeric_targets_from_manufacturer=False,all_ground_returns_or_loop_impedances_qualified=False,
            effective_capacitance_or_ESR_qualified=False,inductor_current_or_thermal_qualified=False,
            via_and_route_feasibility_proven=False,full_height_qualified=False,full_fit_proven=False,
            physical_test=False,source_sha256=hashlib.sha256(boardpath.read_bytes()).hexdigest())
(folder/('gallery/readback-check.json' if args.gallery else 'power-pair-check.json')).write_text(json.dumps(report,indent=2)+'\n')
print('4groups/29parts/30pair rules;',len(fps[1]),'nativefootprints PASS')
