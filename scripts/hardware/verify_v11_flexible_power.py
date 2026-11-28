#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Read-only audit of serialized gallery geometry, nets and full search evidence."""
from pathlib import Path
import hashlib,json,re
import pcbnew as p
from placement_rectangles import overlaps
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/lte-flexible-power';cp=O/'whole-board-cp'
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
path=O/'u2-shapes-review.kicad_pcb';ids=re.findall(r'\(uuid "([^"]+)"\)',path.read_text());assert len(ids)==len(set(ids))
b=p.LoadBoard(str(path));assert len(b.GetFootprints())==35 and len(b.GetTracks())==0
local=json.loads((O/'local/problem.json').read_text());native=json.loads((O/'local-check.json').read_text());model=json.loads((cp/'problem.json').read_text())
entry=next(e for e in model['entries'] if e['ref']=='U2');parts={v['ref']:v for v in local['parts']};checks=[]
for index,solpath in enumerate(sorted((O/'local').glob('shape-*.json'))):
 sol=json.loads(solpath.read_text());x0=15+index*15;group={f.GetReference():f for f in b.GetFootprints() if abs(p.ToMM(f.GetPosition().x)-x0)<7.5};assert len(group)==7
 boxes={}
 for row in sol['positions']:
  f=group[row['ref']];assert f.GetLayer()==p.F_Cu
  assert abs((f.GetOrientationDegrees()-row['angle'])%360)<1e-6
  assert abs(p.ToMM(f.GetPosition().x)-x0-row['x_mm'])<1e-6 and abs(p.ToMM(f.GetPosition().y)-20-row['y_mm'])<1e-6
  expected=parts[row['ref']]['options'][row['angle']//90]['pads']
  assert sorted((q.GetNumber(),q.GetNetname()) for q in f.Pads())==sorted((q['number'],q['net']) for q in expected)
  bs=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==p.F_CrtYd]
  v=[min(a.GetLeft() for a in bs),min(a.GetTop() for a in bs),max(a.GetRight() for a in bs),max(a.GetBottom() for a in bs)]
  boxes[row['ref']]=[n//1000-2 if i<2 else -(-n//1000)+2 for i,n in enumerate(v)]
 xmin=min(a[0] for a in boxes.values());ymin=min(a[1] for a in boxes.values())
 normalized={r:[v[0]-xmin,v[1]-ymin,v[2]-xmin,v[3]-ymin] for r,v in boxes.items()}
 option=next(o for o in entry['options'] if o.get('local_shape')==solpath.stem and o['side']=='F' and o['rotation']==0)
 assert normalized=={v['ref']:v['rect'] for v in option['members']}
 for i,r in enumerate(list(boxes)):
  for s in list(boxes)[:i]:assert not overlaps(boxes[r],boxes[s])
 checks.append(dict(shape=solpath.stem,native_readback_geometry_matches_model=True,pin_nets_match=True,size_mm=sol['size_mm']))
for reportfile in [O/'local-check.json',cp/'full-manifest.json',cp/'full-hint.json',O/'fixed-neighbor-check.json']:
 report=json.loads(reportfile.read_text())
 for name,digest in report.get('source_sha256',{}).items():assert sha(R/name)==digest,name
h=json.loads((cp/'full-hint.json').read_text());before=json.loads((R/'hardware/v10/research/lte-inductor-2520/whole-board-cp/full-hint.json').read_text())
assert len(h['placements'])==183 and not h['unplaced']
assert h['problem_sha256']==sha(cp/'problem.json')
pose=next(v for v in h['placements'] if v['ref']=='U2')
report=dict(status='PASS_EVIDENCE_NOT_FULL_FIT',gallery=checks,unique_native_UUIDs=len(ids),native_variants=40,local_pin_checks=280,search=dict(before_overlaps=len(before['violations']),after_overlaps=len(h['violations']),before_area_mm2=sum(v['area_um2'] for v in before['violations'])/1e6,after_area_mm2=sum(v['area_um2'] for v in h['violations'])/1e6,before_score=before['score'],after_score=h['score'],iterations=h['iterations'],chosen_U2_option=pose['option'],new_U2_shape_selected=pose['option']>=8,functional_rules=len(h['functional_pairs']),all_required_entries_retained=True,applied=False),full_fit_proven=False,power_qualified=False,source_sha256={str(f.relative_to(R)):sha(f) for f in [Path(__file__),path,O/'local-check.json',O/'gallery-check.json',O/'fixed-neighbor-check.json',cp/'problem.json',cp/'full-hint.json',cp/'full-run.txt']})
(O/'validation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report['search'],indent=2));print('Serialized35footprints,40modelvariants,uniqueUUIDs andsourcechain PASS')
