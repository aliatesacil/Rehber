#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Compare native full boards and constraints before/after group relocation."""
from pathlib import Path
import argparse, csv, hashlib, json
import pcbnew as p
from review_folder import select_review_folder

ap=argparse.ArgumentParser()
ap.add_argument('--baseline',default='power-groups-compact')
ap.add_argument('--review-folder',default='power-groups-refined')
args=ap.parse_args()
root=Path(__file__).resolve().parents[2]
folders=[select_review_folder(root,None,name) for name in (args.baseline,args.review_folder)]
paths=[f/'joint-placement/joint-xy-review.kicad_pcb' for f in folders]
boards=[p.LoadBoard(str(f)) for f in paths]
fps=[{f.GetReference():f for f in b.GetFootprints()} for b in boards]
reports=[json.loads((f/'joint-placement/joint-xy.json').read_text()) for f in folders]
assert fps[0].keys()==fps[1].keys() and len(fps[1])==254
def normalized(f):
    f=f.Duplicate()
    if f.GetLayer()==p.B_Cu:f.Flip(f.GetPosition(),False)
    f.SetOrientation(p.EDA_ANGLE(0,p.DEGREES_T));f.SetPosition(p.VECTOR2I(0,0))
    pads=sorted((q.GetNumber(),q.GetNetname(),tuple(q.GetPosition()),tuple(q.GetSize()),q.GetOrientationDegrees(),q.GetShape(),q.GetAttribute(),tuple(q.GetDrillSize()),q.GetLocalSolderMaskMargin(),q.GetLocalSolderPasteMargin()) for q in f.Pads())
    courts=sorted((g.GetShape(),tuple(g.GetStart()),tuple(g.GetEnd()),g.GetWidth()) for g in f.GraphicalItems() if g.GetLayer()==p.F_CrtYd)
    return f.GetValue(),f.GetFPID().GetLibNickname(),f.GetFPID().GetLibItemName(),pads,courts
for ref in fps[0]:assert normalized(fps[0][ref])==normalized(fps[1][ref]),ref
for key in ['camera_bypass_cells','power_cells','assembly_constraints','motor_egress_constraints','lte_bypass_group','modem_tolerance_courtyard','candidate_only_refs']:
    assert reports[0][key]==reports[1][key],key
problem=json.loads((folders[1]/'whole-board-cp/problem.json').read_text())
fixed_native=[]
candidates=set(reports[1]['candidate_only_refs'])
for a in problem['fixed']:
    ref=a['ref']
    if ref not in fps[0] or ref in candidates:continue
    f,g=fps[0][ref],fps[1][ref]
    assert tuple(f.GetPosition())==tuple(g.GetPosition()) and f.GetLayer()==g.GetLayer() and f.GetOrientationDegrees()==g.GetOrientationDegrees(),ref
    assert sorted((q.GetNumber(),tuple(q.GetPosition())) for q in f.Pads())==sorted((q.GetNumber(),tuple(q.GetPosition())) for q in g.Pads()),ref
    fixed_native.append(ref)
assert len(boards[1].GetTracks())==0 and len(boards[1].Zones())==0
candidates=set(reports[1]['candidate_only_refs'])
inside=[{a['ref'] for a in d['placements']}&set(fps[1])-candidates for d in reports]
# Stronger functional constraints may trade count for a usable subcircuit.
# Compare and report that tradeoff; count alone is not proof of improvement.
missing=set(fps[1])-inside[1]
assert missing==set(reports[1]['unplaced_refs'])|candidates
assert all(ref.startswith(('R','C')) for ref in missing-candidates)
with (folders[1]/'remaining-parts.csv').open('w',newline='') as f:
    writer=csv.writer(f);writer.writerow(['reference','value','status'])
    for ref in sorted(missing):writer.writerow([ref,fps[1][ref].GetValue(),'candidate envelope only; real footprint outside' if ref in candidates else 'required R/C; outside'])
r=dict(scope='Native geometry preservation and relocation comparison; not electrical/routing qualification',
    footprints_compared=254,pad_local_positions_shapes_sizes_nets_and_courtyards_preserved=True,
    unchanged_fixed_native_refs=sorted(fixed_native),power_pair_rules_unchanged=30,camera_pair_rules_unchanged=16,LTE_caps_unchanged=6,
    before_inside=len(inside[0]),after_inside=len(inside[1]),after_outside=len(missing),inside_count_change=len(inside[1])-len(inside[0]),
    newly_inside=sorted(inside[1]-inside[0]),newly_outside=sorted(inside[0]-inside[1]),
    relocated_native_refs=sorted(ref for ref in inside[0]&inside[1] if (tuple(fps[0][ref].GetPosition()),fps[0][ref].GetLayer(),fps[0][ref].GetOrientationDegrees())!=(tuple(fps[1][ref].GetPosition()),fps[1][ref].GetLayer(),fps[1][ref].GetOrientationDegrees())),
    source_sha256={str(f.relative_to(root)):hashlib.sha256(f.read_bytes()).hexdigest() for f in paths},
    full_fit_proven=False,full_height_qualified=False,physical_test=False)
(folders[1]/'refinement-check.json').write_text(json.dumps(r,indent=2)+'\n')
print(f"254 native geometries preserved; {len(inside[0])} -> {len(inside[1])} inside; {len(missing)} outside")
