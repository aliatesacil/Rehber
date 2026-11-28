#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent constraints, native MFF2/capacitor orientation and pad-offset audit."""
from pathlib import Path
import copy,hashlib,json
import pcbnew as p
ROOT=Path(__file__).resolve().parents[2];SRC=ROOT/'hardware/v10/research/pico1-candidate'
OUT=ROOT/'hardware/v10/research/esim-mff2-placement/whole-board-cp'
d=json.loads((OUT/'problem.json').read_text());base=json.loads((SRC/'whole-board-cp/problem.json').read_text())
for name,sha in d['source_sha256'].items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==sha,name
es={v['ref']:v for v in d['entries']};old={v['ref']:v for v in base['entries']}
assert len(es)==191 and set(es)==set(old)|{'U604'} and sum(v['mandatory'] for v in es.values())==57
assert d['fixed']==[v for v in base['fixed'] if v['ref']!='U604'] and d['candidate_only_refs']==['J2','J701']
assert d['exclusions']==base['exclusions'] and d['functional_gaps']==base['functional_gaps']
for ref in old:
 expected=copy.deepcopy(old[ref])
 if ref in ['C614','C615']:expected['mandatory']=True
 assert es[ref]==expected,ref
assert d['functional_pairs'][:5]==base['functional_pairs'] and len(d['functional_pairs'])==7
assert [(v['from'],v['to'],v['net'],v['max_L1_um']) for v in d['functional_pairs'][5:]]==[('U604:8','C614:1','LTE_SIM_VDD',1500),('U604:8','C615:1','LTE_SIM_VDD',2500)]
assert all(v['same_face'] and v['numeric_limit_is_project_assumption'] for v in d['functional_pairs'])
for name,point in base['functional_points'].items():assert d['functional_points'][name]==point
b=p.LoadBoard(str(SRC/'rehber-pico1.kicad_pcb'));fps={f.GetReference():f for f in b.GetFootprints()}
refs=[v['ref'] for v in d['fixed']]+[m['ref'] for a in d['entries'] for m in a['options'][0]['members']]
assert len(refs)==len(set(refs)) and set(refs)==set(fps)|{'CAM_BODY','CAM_NECK','CAM_TAIL'} and len(fps)==242
variants=points=0
for ref in ['U604','C614','C615']:
 assert es[ref]['mandatory'] and len(es[ref]['options'])==(8 if ref=='U604' else 4)
 for i,o in enumerate(es[ref]['options']):
  assert len(o['members'])==1 and not o['shadows'];m=o['members'][0];f=fps[ref].Duplicate();b.Add(f)
  if ('B' if f.GetLayer()==p.B_Cu else 'F')!=m['side']:f.Flip(f.GetPosition(),False)
  f.SetOrientation(p.EDA_ANGLE(m['absolute_angle'],p.DEGREES_T));layer=p.B_CrtYd if f.GetLayer()==p.B_Cu else p.F_CrtYd
  boxes=[v.GetBoundingBox() for v in f.GraphicalItems() if v.GetLayer()==layer]
  c=[min(v.GetLeft() for v in boxes)//1000,min(v.GetTop() for v in boxes)//1000,-(-max(v.GetRight() for v in boxes)//1000),-(-max(v.GetBottom() for v in boxes)//1000)]
  assert m['rect']==[0,0,o['w'],o['h']] and o['w']==c[2]-c[0]+4 and o['h']==c[3]-c[1]+4
  point=d['functional_points'][ref+(':8' if ref=='U604' else ':1')];q=next(v for v in f.Pads() if v.GetNumber()==point['pin']);opt=point['options'][i]
  assert q.GetNetname()==point['net']=='LTE_SIM_VDD' and opt['side']==int(f.GetLayer()==p.B_Cu)
  actual=[q.GetPosition().x/1000-c[0]+2,q.GetPosition().y/1000-c[1]+2]
  assert all(abs(a-z)<=.5 for a,z in zip(actual,opt['offset_um']));points+=1;variants+=1;b.DeleteNative(f)
region=[(23000,2000,43000,4000),(23000,4000,45000,31000),(2000,31000,45000,37000),(4000,37000,43000,39000)]
free={s:970000000 for s in ['F','B']}
for f in d['fixed']:
 a,b,c,e=f['rect'];free[f['side']]-=sum(max(0,min(c,x2)-max(a,x))*max(0,min(e,y2)-max(b,y)) for x,y,x2,y2 in region)
required=sum(min(sum((v['rect'][2]-v['rect'][0])*(v['rect'][3]-v['rect'][1]) for v in o['members']+o['shadows']) for o in a['options']) for a in d['entries'])
area=dict(scope='Necessary summed-area bound; does not prove fit or routability',available_after_fixed_mm2={s:v/1e6 for s,v in free.items()},all_movable_min_area_mm2=required/1e6,minimum_area_deficit_mm2=max(0,required-sum(free.values()))/1e6,full_fit_proven=False)
(OUT/'area-screen.json').write_text(json.dumps(area,indent=2)+'\n')
r=dict(entries=191,mandatory_entries=57,native_refs_accounted_for=242,unchanged_geometry_entries=190,native_orientations_checked=variants,pad_offsets_checked=points,original_five_functional_rules_preserved=True,fixed_obstacles_preserved_except_U604=True,esim_interface_electrically_changed=False,source_hashes_checked=True,problem_sha256=hashlib.sha256((OUT/'problem.json').read_bytes()).hexdigest(),full_fit_proven=False)
(OUT/'model-check.json').write_text(json.dumps(r,indent=2)+'\n');print('MFF2 model PASS:',r)
