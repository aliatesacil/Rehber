#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent native KiCad check of modem max-body court and pad invariance."""
from pathlib import Path
import json,hashlib,math,argparse
import pcbnew as p
ap=argparse.ArgumentParser();ap.add_argument('--ldo-caps',action='store_true');args=ap.parse_args()
root=Path(__file__).resolve().parents[2];out=root/('hardware/v10/research/camera-ldo-packing' if args.ldo_caps else 'hardware/v10/research/modem-tolerance');folder=out/'joint-placement'
active=root/'hardware/v10/electrical/rehber-v10-electrical.kicad_pcb';previous=root/'hardware/v10/research/camera-power-groups/joint-placement/joint-xy-review.kicad_pcb'
boards=[p.LoadBoard(str(v)) for v in [active,previous,folder/'joint-xy-review.kicad_pcb']]
fs=[next(f for f in b.GetFootprints() if f.GetReference()=='U601') for b in boards]
def pad_signature(f):
 return sorted((q.GetNumber(),q.GetNetname(),q.GetPosition().x,q.GetPosition().y,q.GetSize().x,q.GetSize().y,q.GetOrientationDegrees(),int(q.GetShape()),q.GetLocalSolderMaskMargin(),q.GetLocalSolderPasteMargin(),q.GetLayerSet().FmtHex()) for q in f.Pads())
assert pad_signature(fs[0])==pad_signature(fs[1])==pad_signature(fs[2])
assert len(list(fs[2].Pads()))==109
for f in fs:assert f.GetLayer()==p.F_Cu and abs(f.GetOrientationDegrees()-90)<1e-6
f=fs[2];a=[s for s in f.GraphicalItems() if s.GetLayer()==p.F_CrtYd];assert len(a)==1 and a[0].GetShape()==p.SHAPE_T_RECT
s=a[0];ends=[s.GetStart(),s.GetEnd()];line=[min(p.ToMM(v.x) for v in ends)-100,min(p.ToMM(v.y) for v in ends)-100,max(p.ToMM(v.x) for v in ends)-100,max(p.ToMM(v.y) for v in ends)-100]
assert all(abs(a-b)<1e-6 for a,b in zip(line,[21.9,-.9,45.8,21.1]))
# Package is rotated90: maximum17.9 spans X; maximum16.0 spans Y.
cx=p.ToMM(f.GetPosition().x)-100;cy=p.ToMM(f.GetPosition().y)-100
body=[cx-17.9/2,cy-16/2,cx+17.9/2,cy+16/2]
clear=[body[0]-line[0],body[1]-line[1],line[2]-body[2],line[3]-body[3]]
assert all(abs(v-3)<1e-6 for v in clear)
bbox=s.GetBoundingBox();outer=[p.ToMM(v)-100 for v in [bbox.GetLeft(),bbox.GetTop(),bbox.GetRight(),bbox.GetBottom()]]
assert all(abs(a-b)<1e-6 for a,b in zip(outer,[21.875,-.925,45.825,21.125]))
# Confirm the independent reference library contains the same court,109originalpads.
lib=p.FootprintLoad(str(root/'hardware/v10/research/modem-tolerance/RehberTolerance.pretty'),'EG800Q_LGA109_MAX_BODY_COURTYARD_REVIEW')
orig=p.FootprintLoad(str(root/'hardware/v10/electrical/footprints/RehberLTE.pretty'),'EG800Q_LGA109_15p8x17p7')
assert pad_signature(lib)==pad_signature(orig)
assert str(f.GetFPID().GetLibItemName())=='EG800Q_LGA109_MAX_BODY_COURTYARD_REVIEW'
lib.SetOrientation(p.EDA_ANGLE(90,p.DEGREES_T));lib.SetPosition(f.GetPosition())
lc=next(s for s in lib.GraphicalItems() if s.GetLayer()==p.F_CrtYd).GetBoundingBox()
assert [lc.GetLeft(),lc.GetTop(),lc.GetRight(),lc.GetBottom()]==[bbox.GetLeft(),bbox.GetTop(),bbox.GetRight(),bbox.GetBottom()]
d=json.loads((folder/'joint-xy.json').read_text());before=json.loads((previous.parent/'joint-xy.json').read_text())
oldrows={v['ref']:v for v in before['placements']};rows={v['ref']:v for v in d['placements']}
changes=[]
for ref in ['L3','R403','R404','R405']:
 assert ref in rows
 changes.append(dict(ref=ref,old_side=oldrows[ref]['side'],old_rect_mm=oldrows[ref]['rect_mm'],new_side=rows[ref]['side'],new_rect_mm=rows[ref]['rect_mm']))
assert hashlib.sha256(active.read_bytes()).hexdigest()=='fdd5f4afc81329ca4d9bbb750a959f8e02075012c02f7e700ddc1b595535e3fe'
m=json.loads((root/'mechanical/v11/interface.json').read_text());top=m['board']['z']+m['board']['thickness']+2.6+.15
assert abs(top-5.95)<1e-6
report=dict(scope='Modem court plus unchanged native pads;complete assembly not qualified',pads_compared=109,absolute_pad_positions_nets_mask_paste_preserved=True,library_pad_geometry_preserved=True,courtyard_centerline_mm=line,courtyard_stroked_bounds_mm=outer,maximum_body_XY_mm=body,each_edge_clearance_mm=clear,affected_refs_now_placed=changes,maximum_body_height_mm=2.6,assumed_solder_height_mm=.15,conditional_top_z_mm=round(top,6),full_height_assembly_check=False,active_board_unchanged=True,source_sha256=hashlib.sha256((root/'hardware/v10/research/raised-board/sources.json').read_bytes()).hexdigest(),physical_test=False,full_fit_proven=False)
(out/'tolerance-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
