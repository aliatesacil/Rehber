#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Audit saved KiCad views, original full geometry and hard-cluster evidence."""
from pathlib import Path
import hashlib,json,re
import pcbnew as p
from placement_rectangles import overlaps
from functional_placement import check_functional_solution
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/hard-functional-clusters';C=O/'whole-board-cp';S=R/'hardware/v10/research/lte-flexible-power/whole-board-cp'
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
d=json.loads((C/'problem.json').read_text());old=json.loads((S/'problem.json').read_text());es={e['ref']:e for e in d['entries']}
for key in ['entries','fixed','exclusions','functional_points','functional_pairs','functional_gaps']:assert d[key]==old[key],key
assert len(es)==183 and len(next(e for e in d['entries'] if e['ref']=='U2')['options'])==48
source=R/'hardware/v10/research/lte-inductor-2520/rehber-pico1.kicad_pcb';a=p.LoadBoard(str(source));netmap={f.GetReference():sorted((q.GetNumber(),q.GetNetname()) for q in f.Pads()) for f in a.GetFootprints()}
path=O/'mcu-cluster-review.kicad_pcb';b=p.LoadBoard(str(path));ids=re.findall(r'\(uuid "([^"]+)"\)',path.read_text());assert len(ids)==len(set(ids));assert len(b.GetFootprints())==9 and len(b.GetTracks())==0
files=[S/'initial-hint.json',C/'initial-hint.json',C/'full-hint.json'];views=[];stages=[]
for index,file in enumerate(files):
 h=json.loads(file.read_text());check_functional_solution(d,h);poses={v['ref']:v for v in h['placements']};refs=['U201','C201','C202'];chosen={r:poses[r] for r in refs};origin=(10000+index*18000-min(v['x'] for v in chosen.values()),10000-min(v['y'] for v in chosen.values()));group={f.GetReference():f for f in b.GetFootprints() if 9000+index*18000<=f.GetPosition().x/1000<27000+index*18000};assert set(group)==set(refs)
 for ref,f in group.items():
  assert sorted((q.GetNumber(),q.GetNetname()) for q in f.Pads())==netmap[ref]
  pose=poses[ref];option=es[ref]['options'][pose['option']];layer=p.B_CrtYd if option['side']=='B' else p.F_CrtYd;bs=[v.GetBoundingBox() for v in f.GraphicalItems() if v.GetLayer()==layer];court=[min(v.GetLeft() for v in bs)//1000-2,min(v.GetTop() for v in bs)//1000-2,-(-max(v.GetRight() for v in bs)//1000)+2,-(-max(v.GetBottom() for v in bs)//1000)+2];assert court==[pose['x']+origin[0],pose['y']+origin[1],pose['x']+origin[0]+option['w'],pose['y']+origin[1]+option['h']]
 for name,point in d['functional_points'].items():
  if point.get('entry') not in refs:continue
  f=group[point['ref']];pad=next(q for q in f.Pads() if q.GetNumber()==point['pin']);pose=poses[point['entry']];off=point['options'][pose['option']]['offset_um'];expected=[pose['x']+origin[0]+off[0],pose['y']+origin[1]+off[1]];actual=[pad.GetPosition().x/1000,pad.GetPosition().y/1000];assert all(abs(x-y)<=.5 for x,y in zip(expected,actual)),(name,expected,actual)
 boxes=[];violations=[];score=0
 for pose in h['placements']:
  e=es[pose['ref']];option=e['options'][pose['option']]
  for v in option['members']+option['shadows']:
   a,c,z,t=v['rect'];rect=[a+pose['x'],c+pose['y'],z+pose['x'],t+pose['y']]
   for other in boxes:
    if v['side']==other['side'] and overlaps(rect,other['rect']):
     dx=min(rect[2],other['rect'][2])-max(rect[0],other['rect'][0]);dy=min(rect[3],other['rect'][3])-max(rect[1],other['rect'][1]);violations.append(dict(entries=[pose['ref'],other['entry']],area_um2=dx*dy));score+=.25+dx*dy/1e6+min(dx,dy)/20000
   boxes.append(dict(entry=pose['ref'],side=v['side'],rect=rect))
 hard=[v for v in violations if any(set(v['entries'])==set(pair) for pair in d['hard_nonoverlap_pairs'])]
 assert (len(hard)==1 if index==0 else not hard)
 stages.append(dict(stage=['original_hint','hard_seed','search'][index],overlaps=len(violations),area_mm2=sum(v['area_um2'] for v in violations)/1e6,score=score,hard_pair_overlaps=len(hard)))
 views.append(dict(view=index,footprints=3,pin_nets_match=True,serialized_courts_match_full_model=True,functional_pad_offsets_match_within_half_um=True))
for reportfile in [O/'native-cluster-check.json',O/'seed-repair.json',C/'full-manifest.json',C/'full-hint.json']:
 for name,digest in json.loads(reportfile.read_text()).get('source_sha256',{}).items():assert sha(R/name)==digest,name
h=json.loads((C/'full-hint.json').read_text());assert not h['unplaced'] and len(h['placements'])==183 and h['hard_pairs_pass'];u2=next(v for v in h['placements'] if v['ref']=='U2');assert 'shape-' in es['U2']['options'][u2['option']]['local_shape']
assert (O/'projection-test.txt').read_text().strip()=='35280 discrete origin/projection checks PASS'
guard=json.loads((O/'input-guard-check.json').read_text());assert guard['negative_returncode']==4 and guard['positive_returncode']==0
files=[Path(__file__),R/'scripts/hardware/seed_v11_hard_clusters.py',R/'scripts/common/anneal_v11_hard_clusters.cpp',R/'tests/placement/hard_clusters.cpp',O/'projection-test.txt',O/'input-guard-check.json',O/'seed-repair.json',O/'native-cluster-check.json',path,C/'full-manifest.json',C/'problem.json',C/'initial-hint.json',C/'full-hint.json',C/'full-run.txt']
report=dict(status='PASS_LOCAL_AND_SEARCH_EVIDENCE_NOT_FULL_FIT',entries=183,required_independent_RC=128,geometry_and_pin_rules_unchanged=True,hard_pairs=d['hard_nonoverlap_pairs'],stages=stages,native_gallery=views,projection_oracle_cases=35280,negative_input_rejected=True,selected_U2_shape=es['U2']['options'][u2['option']]['local_shape'],functional_rules=8,full_fit_proven=False,applied_to_main_board=False,source_sha256={str(f.relative_to(R)):sha(f) for f in files})
(O/'validation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(stages,indent=2));print('Native gallery readback and hard search evidence PASS')
