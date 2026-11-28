#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Audit retained constraints and every rebuilt native orientation before search."""
from pathlib import Path
import hashlib,json
import pcbnew as p
ROOT=Path(__file__).resolve().parents[2];SRC=ROOT/'hardware/v10/research/pico1-candidate';OUT=SRC/'whole-board-cp'
d=json.loads((OUT/'problem.json').read_text());base=json.loads((ROOT/'hardware/v10/research/mcu-bypass-vdda2/whole-board-cp/problem.json').read_text())
for name,sha in d['source_sha256'].items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==sha,name
manifest=json.loads((SRC/'manifest.json').read_text());removed=set(manifest['removed_refs']);changed={'U201','C201','C202','L203'}
es={a['ref']:a for a in d['entries']};old={a['ref']:a for a in base['entries']}
assert set(es)==set(old)-removed and len(es)==190
assert d['fixed']==base['fixed'] and d['exclusions']==base['exclusions'] and d['candidate_only_refs']==base['candidate_only_refs']
for ref in set(es)-changed:assert es[ref]==old[ref],ref
assert sum(v['mandatory'] for v in es.values())==54
assert d['functional_gaps']==[]
assert d['functional_pairs'][:2]==[r for r in base['functional_pairs'] if r['from'].startswith('U301:')]
expected=[('U201:2','C202:1',1500),('U201:3','C202:1',1500),('C202:1','C201:1',3000)]
assert [(r['from'],r['to'],r['max_L1_um']) for r in d['functional_pairs'][2:]]==expected
assert all(r['same_face'] and r['numeric_limit_is_project_assumption'] for r in d['functional_pairs'])
b=p.LoadBoard(str(SRC/'rehber-pico1.kicad_pcb'));fps={f.GetReference():f for f in b.GetFootprints()}
refs=[m['ref'] for a in d['entries'] for m in a['options'][0]['members']]+[a['ref'] for a in d['fixed']]
assert len(refs)==len(set(refs)) and set(refs)-set(fps)=={'CAM_BODY','CAM_NECK','CAM_TAIL'} and set(fps)<=set(refs)
variants=0;pointchecks=0
for ref in changed:
 assert es[ref]['mandatory'] and len(es[ref]['options'])==8
 for index,o in enumerate(es[ref]['options']):
  assert len(o['members'])==1 and not o['shadows']
  m=o['members'][0];f=fps[ref].Duplicate();b.Add(f)
  if ('B' if f.GetLayer()==p.B_Cu else 'F')!=m['side']:f.Flip(f.GetPosition(),False)
  f.SetOrientation(p.EDA_ANGLE(m['absolute_angle'],p.DEGREES_T))
  layer=p.B_CrtYd if f.GetLayer()==p.B_Cu else p.F_CrtYd
  boxes=[v.GetBoundingBox() for v in f.GraphicalItems() if v.GetLayer()==layer]
  c=[min(v.GetLeft() for v in boxes)//1000,min(v.GetTop() for v in boxes)//1000,-(-max(v.GetRight() for v in boxes)//1000),-(-max(v.GetBottom() for v in boxes)//1000)]
  assert m['rect']==[0,0,o['w'],o['h']] and o['w']==c[2]-c[0]+4 and o['h']==c[3]-c[1]+4
  for name,point in d['functional_points'].items():
   if point.get('entry')!=ref:continue
   q=next(v for v in f.Pads() if v.GetNumber()==point['pin']);opt=point['options'][index]
   assert q.GetNetname()==point['net'] and opt['side']==int(f.GetLayer()==p.B_Cu)
   actual=[q.GetPosition().x/1000-c[0]+2,q.GetPosition().y/1000-c[1]+2]
   assert all(abs(a-z)<=.5 for a,z in zip(actual,opt['offset_um']));pointchecks+=1
  b.DeleteNative(f);variants+=1
# Necessary area bound only. The four disjoint rectangles equal the allowed
# conservative L-board subset; fixed obstacles are nonoverlapping in this model.
region=[(23000,2000,43000,4000),(23000,4000,45000,31000),(2000,31000,45000,37000),(4000,37000,43000,39000)]
assert sum((c-a)*(e-b) for a,b,c,e in region)==970000000
free={s:970000000 for s in ['F','B']}
for f in d['fixed']:
 a,b,c,e=f['rect'];free[f['side']]-=sum(max(0,min(c,x2)-max(a,x))*max(0,min(e,y2)-max(b,y)) for x,y,x2,y2 in region)
required=sum(min(sum((v['rect'][2]-v['rect'][0])*(v['rect'][3]-v['rect'][1]) for v in o['members']+o['shadows']) for o in a['options']) for a in d['entries'])
area=dict(scope='Necessary summed-area bound of current nonoverlapping box model; not physical impossibility or routability',available_after_fixed_mm2={s:v/1e6 for s,v in free.items()},all_movable_min_area_mm2=required/1e6,minimum_area_deficit_mm2=max(0,required-sum(free.values()))/1e6,full_fit_proven=False)
(OUT/'area-screen.json').write_text(json.dumps(area,indent=2)+'\n')
result=dict(native_refs_accounted_for=242,entries=190,mandatory_entries=54,unchanged_entries=186,removed_entries=12,new_native_orientations_checked=variants,new_pad_offsets_checked=pointchecks,fixed_and_exclusions_preserved=True,GNSS_rules_preserved=2,SiP_project_rules=3,old_external_clock_and_bypass_rules_removed=True,other_group_and_shadow_options_unchanged=True,source_hashes_checked=True,problem_sha256=hashlib.sha256((OUT/'problem.json').read_bytes()).hexdigest(),full_fit_proven=False)
(OUT/'model-check.json').write_text(json.dumps(result,indent=2)+'\n');print('Model audit PASS:',result)
