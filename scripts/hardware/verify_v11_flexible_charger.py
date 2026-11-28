#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Read-only audit of serialized gallery geometry, nets and full search evidence."""
from pathlib import Path
import hashlib,json,re,math
import pcbnew as p
from placement_rectangles import overlaps
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/charger-flexible-bootstrap';cp=O/'whole-board-cp'
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
path=O/'u1-shapes-review.kicad_pcb';ids=re.findall(r'\(uuid "([^"]+)"\)',path.read_text());assert len(ids)==len(set(ids))
b=p.LoadBoard(str(path));assert len(b.GetFootprints())==50 and len(b.GetTracks())==0
local=json.loads((O/'local/problem.json').read_text());native=json.loads((O/'local-check.json').read_text());model=json.loads((cp/'problem.json').read_text())
entry=next(e for e in model['entries'] if e['ref']=='U1');parts={v['ref']:v for v in local['parts']};checks=[]
for index,solpath in enumerate(sorted(f for f in (O/'local').glob('shape-*.json') if json.loads(f.read_text())['status'] in ['OPTIMAL','FEASIBLE'])):
 sol=json.loads(solpath.read_text());x0=15+index*20;group={f.GetReference():f for f in b.GetFootprints() if abs(p.ToMM(f.GetPosition().x)-x0)<9.5};assert len(group)==10
 boxes={}
 for row in sol['positions']:
  f=group[row['ref']];assert f.GetLayer()==(p.B_Cu if row['side']=='B' else p.F_Cu)
  assert abs((f.GetOrientationDegrees()-row['angle'])%360)<1e-6
  assert abs(p.ToMM(f.GetPosition().x)-x0-row['x_mm'])<1e-6 and abs(p.ToMM(f.GetPosition().y)-20-row['y_mm'])<1e-6
  expected=parts[row['ref']]['options'][row['angle']//90]['pads']
  assert sorted((q.GetNumber(),q.GetNetname()) for q in f.Pads())==sorted((q['number'],q['net']) for q in expected)
  bs=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==(p.B_CrtYd if row['side']=='B' else p.F_CrtYd)]
  v=[min(a.GetLeft() for a in bs),min(a.GetTop() for a in bs),max(a.GetRight() for a in bs),max(a.GetBottom() for a in bs)]
  boxes[row['ref']]=[n//1000-2 if i<2 else -(-n//1000)+2 for i,n in enumerate(v)]
 xmin=min(a[0] for a in boxes.values());ymin=min(a[1] for a in boxes.values())
 normalized={r:[v[0]-xmin,v[1]-ymin,v[2]-xmin,v[3]-ymin] for r,v in boxes.items()}
 option=next(o for o in entry['options'] if o.get('local_shape')==solpath.stem and o['side']=='F' and o['rotation']==0)
 assert normalized=={v['ref']:v['rect'] for v in option['members']}
 for i,r in enumerate(list(boxes)):
  for s in list(boxes)[:i]:assert group[r].GetLayer()!=group[s].GetLayer() or not overlaps(boxes[r],boxes[s])
 pair_checks=[]
 for rule in local['pairs']:
  a=group[rule['from_ref']];c=group[rule['to_ref']];aps=[q for q in a.Pads() if q.GetNumber() in rule['from_pins']];cap_pin=next(q for q in c.Pads() if q.GetNumber()==rule['to_pin']);assert all(q.GetNetname()==cap_pin.GetNetname()==rule['net'] for q in aps)
  assert (a.GetLayer()!=c.GetLayer())==rule['opposite_face']
  dist=min(math.hypot(p.ToMM(q.GetPosition().x-cap_pin.GetPosition().x),p.ToMM(q.GetPosition().y-cap_pin.GetPosition().y)) for q in aps);assert dist<=rule['XY_limit_mm'];pair_checks.append(dict(rule=rule,distance_mm=dist))
 assert next(v['distance_mm'] for v in pair_checks if v['rule']['to_ref']=='C25' and v['rule']['to_pin']=='1') < next(v['distance_mm'] for v in pair_checks if v['rule']['to_ref']=='C4')
 checks.append(dict(native_pair_checks=pair_checks,shape=solpath.stem,native_readback_geometry_matches_model=True,pin_nets_match=True,size_mm=sol['size_mm']))
for reportfile in [O/'local-check.json',cp/'full-manifest.json',cp/'full-hint.json',cp/'polish-hint.json',cp/'joint-hint.json']:
 report=json.loads(reportfile.read_text())
 for name,digest in report.get('source_sha256',{}).items():assert sha(R/name)==digest,name
h=json.loads((cp/'full-hint.json').read_text());before=json.loads((R/'hardware/v10/research/hard-functional-clusters/whole-board-cp/full-hint.json').read_text())
assert len(h['placements'])==183 and not h['unplaced']
assert h['problem_sha256']==sha(cp/'problem.json')
assert h['hard_pairs_pass'] and len(h['hard_nonoverlap_pairs'])==3
old=json.loads((R/'hardware/v10/research/hard-functional-clusters/whole-board-cp/problem.json').read_text())
for key in ['fixed','exclusions','functional_points','functional_pairs','functional_gaps','hard_nonoverlap_pairs']:assert model[key]==old[key]
assert [e for e in model['entries'] if e['ref']!='U1']==[e for e in old['entries'] if e['ref']!='U1']
assert entry['options'][:8]==next(e for e in old['entries'] if e['ref']=='U1')['options']
pose=next(v for v in h['placements'] if v['ref']=='U1')
report=dict(status='PASS_EVIDENCE_NOT_FULL_FIT',gallery=checks,unique_native_UUIDs=len(ids),native_variants=40,local_pin_checks=480,C1_opposite_U1_preserved=True,search=dict(before_overlaps=len(before['violations']),after_overlaps=len(h['violations']),before_area_mm2=sum(v['area_um2'] for v in before['violations'])/1e6,after_area_mm2=sum(v['area_um2'] for v in h['violations'])/1e6,before_score=before['score'],after_score=h['score'],iterations=h['iterations'],chosen_U1_option=pose['option'],new_U1_shape_selected=pose['option']>=8,functional_rules=len(h['functional_pairs']),all_required_entries_retained=True,applied=False),full_fit_proven=False,power_qualified=False,source_sha256={str(f.relative_to(R)):sha(f) for f in [Path(__file__),path,O/'local-check.json',cp/'problem.json',cp/'full-hint.json',cp/'full-run.txt']})
for name in ['polish','joint']:
 q=json.loads((cp/(name+'-hint.json')).read_text());assert q['placements']==h['placements'],name
 report[name]=dict(status=q['status'],changed_entries=q['changed_entries'],candidate_evaluations=q['candidate_evaluations'],score=q['score'],unchanged_full_placement=True,scope='single-entry exhausted critical edges' if name=='polish' else 'bounded20jointproposals;notexhaustive')
 if name=='polish':assert q['exhausted_all_critical_candidates']
 for f in [cp/(name+'-hint.json'),cp/(name+'-run.txt')]:report['source_sha256'][str(f.relative_to(R))]=sha(f)
from placement_origins import allowed_origins
report['U1_options_with_static_feasible_origins']=sum(bool(allowed_origins(model,entry,o)) for o in entry['options'])
report['U1_old_options_with_static_feasible_origins']=sum(bool(allowed_origins(model,entry,o)) for o in entry['options'][:8])
report['source_sha256'][str((O/'source.json').relative_to(R))]=sha(O/'source.json')
(O/'validation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report['search'],indent=2));print('Serialized50footprints,40modelvariants,uniqueUUIDs andsourcechain PASS')
