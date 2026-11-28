#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independently check the saved conditional KiCad variant and numeric screening."""
from pathlib import Path
from decimal import Decimal as D
import json,hashlib,math,re
import pcbnew as p
root=Path(__file__).resolve().parents[2];out=root/'hardware/v10/research/camera-ldo-caps'
src=root/'hardware/v10/research/modem-tolerance/joint-placement/joint-xy-review.kicad_pcb'
dst=out/'joint-placement/joint-xy-review.kicad_pcb'
s=json.loads((out/'sources.json').read_text());m=json.loads((out/'manifest.json').read_text())
assert hashlib.sha256(src.read_bytes()).hexdigest()==m['source_board_sha256']
assert hashlib.sha256((out/'sources.json').read_bytes()).hexdigest()==m['sources_sha256']
old=p.LoadBoard(str(src));new=p.LoadBoard(str(dst))
before={f.GetReference():f for f in old.GetFootprints()};after={f.GetReference():f for f in new.GetFootprints()}
changed={'C702','C705','C708'}
assert set(before)==set(after) and len(after)==254
def box(f):
 layer=p.F_CrtYd if f.GetLayer()==p.F_Cu else p.B_CrtYd
 bb=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==layer]
 return [min(b.GetLeft() for b in bb),min(b.GetTop() for b in bb),max(b.GetRight() for b in bb),max(b.GetBottom() for b in bb)]
def signature(f):
 return (f.GetValue(),f.GetFPID().GetLibNickname(),f.GetFPID().GetLibItemName(),f.GetLayer(),tuple(f.GetPosition()),f.GetOrientationDegrees(),box(f),
 sorted((q.GetNumber(),q.GetNetname(),tuple(q.GetPosition()),tuple(q.GetSize()),q.GetShape(),q.GetOrientationDegrees(),q.GetLayerSet().FmtHex(),q.GetLocalSolderMaskMargin(),q.GetLocalSolderPasteMargin(),q.GetLocalSolderPasteMarginRatio()) for q in f.Pads()))
for ref in before:
 a={q.GetNumber():q.GetNetname() for q in before[ref].Pads()};b={q.GetNumber():q.GetNetname() for q in after[ref].Pads()}
 assert a==b,(ref,a,b)
 if ref not in changed:assert signature(before[ref])==signature(after[ref]),ref
rows=[]
for row in m['applications']:
 ref=row['ref'];a=before[ref];b=after[ref];ba=box(a);bb=box(b)
 assert all(bb[i]>=ba[i] if i<2 else bb[i]<=ba[i] for i in range(4)),(ref,ba,bb)
 op={q.GetNumber():q for q in a.Pads()};np={q.GetNumber():q for q in b.Pads()}
 assert op['1'].GetPosition()==np['1'].GetPosition()
 assert a.GetLayer()==b.GetLayer()==after[row['regulator']].GetLayer()
 assert b.GetFieldByName('MPN').GetText()==s['mpn']
 for pad in np.values():
  assert abs(p.ToMM(pad.GetSize().x)-.4)<1e-6 and abs(p.ToMM(pad.GetSize().y)-.5)<1e-6
  assert abs(p.ToMM(pad.GetLocalSolderMaskMargin())-.025)<1e-6
 gap=p.ToMM((np['1'].GetPosition()-np['2'].GetPosition()).EuclideanNorm())-.4
 assert abs(gap-.4)<1e-6
 u=next(q for q in after[row['regulator']].Pads() if q.GetNumber()=='1')
 assert u.GetNetname()==np['1'].GetNetname()==row['nets']['1']
 distance=p.ToMM((u.GetPosition()-np['1'].GetPosition()).EuclideanNorm());assert distance<1.35
 curve=next(g for g in s['graph_readings'] if g['V']==row['graph_screen_V'])
 factor=math.prod(s['sensitivity_factors'].values())
 illustrative=[float(D(str(v))*D('.9')*D('.85')*D('.9')) for v in curve['approximate_uF']]
 assert illustrative[0]>.5>.47
 maxrail=D(str(row['nominal_rail_V']))*(D('1.015')) if row['nominal_rail_V']>=1.85 else D(str(row['nominal_rail_V']))+D('.030')
 assert maxrail<D(str(row['graph_screen_V']))
 area=lambda r:(r[2]-r[0])*(r[3]-r[1])/1e12
 rows.append(dict(**row,rail_max_from_LDO_spec_V=float(maxrail),illustrative_uF_interval=illustrative,
  output_pad_distance_mm=distance,old_courtyard_mm=[p.ToMM(v) for v in ba],new_courtyard_mm=[p.ToMM(v) for v in bb],
  conditional_area_difference_mm2=area(ba)-area(bb),new_court_inside_old=True,effective_C_guaranteed=False))
# No copper routing is added; this remains the prior placement with three smaller candidates.
assert len(list(old.GetTracks()))==len(list(new.GetTracks()))==0
assert old.GetAreaCount()==new.GetAreaCount()==0
assert len(list(old.GetDrawings()))==len(list(new.GetDrawings()))
for uri in re.findall(r'\(uri "([^"]+)"\)',(out/'joint-placement/fp-lib-table').read_text()):
 assert Path(uri.replace('${KIPRJMOD}',str(out/'joint-placement'))).resolve().is_dir(),uri
active=root/'hardware/v10/electrical/rehber-v10-electrical.kicad_pcb'
assert hashlib.sha256(active.read_bytes()).hexdigest()=='fdd5f4afc81329ca4d9bbb750a959f8e02075012c02f7e700ddc1b595535e3fe'
report=dict(scope='Native saved variant comparison and conditional electrical screen; no global repack or physical approval',
 references_checked=254,other_footprint_signatures_unchanged=251,pin_net_mappings_preserved=True,
 unchanged_input_caps=m['unchanged_input_caps'],applications=rows,
 conditional_courtyard_area_difference_mm2=sum(r['conditional_area_difference_mm2'] for r in rows),
 count_change=0,baseline_placed=226,baseline_outside=28,source_library_paths_checked=True,
 input_3p6V_sensitivity_uF=[float(D(str(v))*D('.9')*D('.85')*D('.9')) for v in s['graph_readings'][-1]['approximate_uF']],
 active_board_unchanged=True,production_area_credit_mm2=0,effective_C_guaranteed=False,
 complete_routing=False,physical_test=False,full_fit_proven=False,
 source_sha256={str(f.relative_to(root)):hashlib.sha256(f.read_bytes()).hexdigest() for f in [src,dst,out/'sources.json',out/'manifest.json']})
(out/'check.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
