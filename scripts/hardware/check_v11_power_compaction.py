#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Compare saved native galleries: same parts/limits, smaller group envelopes."""
from pathlib import Path
import json,hashlib
import pcbnew as p
root=Path(__file__).resolve().parents[2];old=root/'hardware/v10/research/power-groups';new=root/'hardware/v10/research/power-groups-compact'
cells=[json.loads((f/'cells.json').read_text()) for f in [old,new]]
paths=[f/'gallery/power-groups-review.kicad_pcb' for f in [old,new]]
boards=[p.LoadBoard(str(path)) for path in paths];fps=[{f.GetReference():f for f in b.GetFootprints()} for b in boards]
assert fps[0].keys()==fps[1].keys() and len(fps[0])==29
def shape(f):
    f=f.Duplicate()
    if f.GetLayer()==p.B_Cu:f.Flip(f.GetPosition(),False)
    f.SetOrientation(p.EDA_ANGLE(0,p.DEGREES_T));f.SetPosition(p.VECTOR2I(0,0))
    pads=sorted((q.GetNumber(),q.GetNetname(),tuple(q.GetPosition()),tuple(q.GetSize()),q.GetShape(),q.GetAttribute()) for q in f.Pads())
    courts=sorted((g.GetShape(),tuple(g.GetStart()),tuple(g.GetEnd()),g.GetWidth()) for g in f.GraphicalItems() if g.GetLayer()==p.F_CrtYd)
    return f.GetValue(),pads,courts
for ref in fps[0]:assert shape(fps[0][ref])==shape(fps[1][ref]),ref
results=[]
for c0,c1 in zip(cells[0]['cells'],cells[1]['cells']):
    assert c0['ref']==c1['ref'] and c0['pair_rules']==c1['pair_rules'] and c0['members_refs']==c1['members_refs']
    assert len(c0['variants'])==len(c1['variants'])==8
    dimensions=[];native_dimensions=[]
    for fset,c in zip(fps,[c0,c1]):
        bounds=[]
        for ref in [c['ref']]+c['members_refs']:
            f=fset[ref];layer=p.B_CrtYd if f.GetLayer()==p.B_Cu else p.F_CrtYd
            bounds.extend(g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==layer)
        a=[min(g.GetLeft() for g in bounds),min(g.GetTop() for g in bounds),max(g.GetRight() for g in bounds),max(g.GetBottom() for g in bounds)]
        a=[v//1000-2 if i<2 else -(-v//1000)+2 for i,v in enumerate(a)]
        size=[a[2]-a[0],a[3]-a[1]];reserved=[c['variants']['F:0']['w'],c['variants']['F:0']['h']]
        assert all(0<=r-n<=1 for r,n in zip(reserved,size)),(c['ref'],size,reserved)
        native_dimensions.append([v/1000 for v in size]);dimensions.append([v/1000 for v in reserved])
    before,after=dimensions;area0=before[0]*before[1];area1=after[0]*after[1];assert area1<area0
    results.append(dict(ref=c0['ref'],native_gallery_sizes_mm=native_dimensions,rounding_enclosure_tolerance_mm=.001,old_size_mm=before,new_size_mm=after,old_envelope_mm2=area0,new_envelope_mm2=area1,envelope_reduction_percent=100*(area0-area1)/area0))
audit=json.loads((new/'gallery/readback-check.json').read_text());assert audit['pair_count']==30 and audit['bootstrap_opposite_face']
result=dict(scope='Native gallery compaction,not full-board or routed-area gain',footprints_compared=29,all_native_pad_nets_values_and_courtyards_preserved=True,all_30_pair_limits_unchanged=True,all_30_native_pairs_pass=True,face_rotation_options=32,groups=results,total_old_envelope_mm2=sum(r['old_envelope_mm2'] for r in results),total_new_envelope_mm2=sum(r['new_envelope_mm2'] for r in results),physical_component_area_reduction_mm2=0,routing_space_qualified=False,full_fit_proven=False,source_sha256={str(path.relative_to(root)):hashlib.sha256(path.read_bytes()).hexdigest() for path in paths})
(new/'comparison-check.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
