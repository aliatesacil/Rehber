#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent native service option/support and preserved-constraint audit."""
from pathlib import Path
import argparse,hashlib,json
import pcbnew as p
ROOT=Path(__file__).resolve().parents[2];SRC=ROOT/'hardware/v10/research/service-pad-candidate';OUT=SRC/'whole-board-cp'
ap=argparse.ArgumentParser();ap.add_argument('--problem',type=Path);ap.add_argument('--output',type=Path);args=ap.parse_args()
problem=args.problem or OUT/'problem.json'
d=json.loads(problem.read_text());base=json.loads((ROOT/'hardware/v10/research/esim-mff2-group/whole-board-cp/problem.json').read_text());es={a['ref']:a for a in d['entries']};old={a['ref']:a for a in base['entries']}
for name,sha in d['source_sha256'].items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==sha,name
assert set(es)==set(old) and len(es)==189 and sum(v['mandatory'] for v in es.values())==55
for ref in set(es)-{'J201'}:assert es[ref]==old[ref],ref
for key in ['fixed','exclusions','functional_pairs','functional_points','functional_gaps','candidate_only_refs']:assert d[key]==base[key],key
b=p.LoadBoard(str(SRC/'rehber-pico1.kicad_pcb'));fps={f.GetReference():f for f in b.GetFootprints()};flat=[v['ref'] for v in d['fixed']]+[m['ref'] for a in d['entries'] for m in a['options'][0]['members']]
assert len(fps)==242 and len(flat)==len(set(flat)) and set(flat)==set(fps)|{'CAM_BODY','CAM_NECK','CAM_TAIL'}
assert len(es['J201']['options'])==8 and es['J201']['mandatory']
for o in es['J201']['options']:
 assert len(o['members'])==len(o['shadows'])==1
 a=o['members'][0];z=o['shadows'][0];assert a['ref']==z['ref']=='J201' and z['kind']=='fixture_support'
 assert a['side']==o['side'] and z['side']==('F' if o['side']=='B' else 'B') and a['rect']==z['rect']==[0,0,o['w'],o['h']]
 f=fps['J201'].Duplicate();b.Add(f)
 if ('B' if f.GetLayer()==p.B_Cu else 'F')!=a['side']:f.Flip(f.GetPosition(),False)
 f.SetOrientation(p.EDA_ANGLE(a['absolute_angle'],p.DEGREES_T));layer=p.B_CrtYd if f.GetLayer()==p.B_Cu else p.F_CrtYd
 bs=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==layer]
 w=-(-max(v.GetRight() for v in bs)//1000)-min(v.GetLeft() for v in bs)//1000+4;h=-(-max(v.GetBottom() for v in bs)//1000)-min(v.GetTop() for v in bs)//1000+4
 assert (w,h)==(o['w'],o['h'])
 assert len(list(f.Pads()))==6
 for q in f.Pads():assert tuple(q.GetDrillSize())==(0,0) and not q.GetLayerSet().Contains(p.F_Paste) and not q.GetLayerSet().Contains(p.B_Paste)
 b.DeleteNative(f)
r=dict(entries=189,mandatory_entries=55,unchanged_entries=188,native_refs_accounted_for=242,service_orientations_checked=8,service_support_shadows_checked=8,original_functional_pairs_preserved=7,all_other_geometry_and_shadow_options_preserved=True,service_drill_shadows_replaced_by_full_backing=True,source_hashes_checked=True,problem_sha256=hashlib.sha256(problem.read_bytes()).hexdigest(),fixture_qualified=False,full_fit_proven=False)
(args.output or OUT/'model-check.json').write_text(json.dumps(r,indent=2)+'\n');print('Service model PASS:8native orientations/support shadows;188other entries and7functional rules preserved')
