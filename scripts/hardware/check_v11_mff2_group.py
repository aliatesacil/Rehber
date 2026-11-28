#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independently reconstruct native group pads/courtyards in all eight options."""
from pathlib import Path
import hashlib,json
import pcbnew as p
ROOT=Path(__file__).resolve().parents[2];SRC=ROOT/'hardware/v10/research/pico1-candidate';OUT=ROOT/'hardware/v10/research/esim-mff2-group/whole-board-cp'
d=json.loads((OUT/'problem.json').read_text());base=json.loads((ROOT/'hardware/v10/research/esim-mff2-placement/whole-board-cp/problem.json').read_text())
for name,sha in d['source_sha256'].items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==sha,name
es={a['ref']:a for a in d['entries']};old={a['ref']:a for a in base['entries']};refs={'U604','C614','C615'}
assert set(es)==set(old)-{'C614','C615'} and len(es)==189 and sum(a['mandatory'] for a in es.values())==55
for ref in set(es)-{'U604'}:assert es[ref]==old[ref],ref
for key in ['fixed','exclusions','functional_pairs','functional_gaps','candidate_only_refs','height_screen_U604']:assert d[key]==base[key],key
for key,point in d['functional_points'].items():
 if point['ref'] not in refs:assert point==base['functional_points'][key]
flat=[a['ref'] for a in d['fixed']]+[m['ref'] for a in d['entries'] for m in a['options'][0]['members']]
b=p.LoadBoard(str(SRC/'rehber-pico1.kicad_pcb'));fps={f.GetReference():f for f in b.GetFootprints()}
assert len(flat)==len(set(flat)) and set(flat)==set(fps)|{'CAM_BODY','CAM_NECK','CAM_TAIL'}
assert len(es['U604']['options'])==8 and es['U604']['mandatory'];counts=0;distances=[]
def overlap(a,z):return a[0]<z[2] and z[0]<a[2] and a[1]<z[3] and z[1]<a[3]
for i,o in enumerate(es['U604']['options']):
 assert not o['shadows'] and {v['ref'] for v in o['members']}==refs
 positions={}
 for m in o['members']:
  f=fps[m['ref']].Duplicate();b.Add(f)
  if ('B' if f.GetLayer()==p.B_Cu else 'F')!=m['side']:f.Flip(f.GetPosition(),False)
  f.SetOrientation(p.EDA_ANGLE(m['absolute_angle'],p.DEGREES_T));layer=p.B_CrtYd if f.GetLayer()==p.B_Cu else p.F_CrtYd
  bs=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==layer]
  c=[min(v.GetLeft() for v in bs)//1000,min(v.GetTop() for v in bs)//1000,-(-max(v.GetRight() for v in bs)//1000),-(-max(v.GetBottom() for v in bs)//1000)]
  r=m['rect'];assert r[2]-r[0]==c[2]-c[0]+4 and r[3]-r[1]==c[3]-c[1]+4
  assert 0<=r[0]<r[2]<=o['w'] and 0<=r[1]<r[3]<=o['h'] and m['side']==o['side']
  name=m['ref']+(':8' if m['ref']=='U604' else ':1');point=d['functional_points'][name];q=next(v for v in f.Pads() if v.GetNumber()==point['pin'])
  assert point['entry']=='U604' and q.GetNetname()==point['net']=='LTE_SIM_VDD'
  position=[q.GetPosition().x/1000-c[0]+r[0]+2,q.GetPosition().y/1000-c[1]+r[1]+2];export=point['options'][i]
  assert export['side']==int(o['side']=='B') and all(abs(v-z)<=.5 for v,z in zip(position,export['offset_um']))
  positions[name]=position;counts+=1;b.DeleteNative(f)
 for j,a in enumerate(o['members']):assert not any(overlap(a['rect'],z['rect']) for z in o['members'][j+1:])
 for rule in d['functional_pairs'][5:]:
  dist=sum(abs(v-z) for v,z in zip(positions[rule['from']],positions[rule['to']]))
  assert dist<=rule['max_L1_um']-2;distances.append(dict(option=i,to=rule['to'],actual_L1_um=dist,limit_um=rule['max_L1_um']))
r=dict(entries=189,mandatory_entries=55,native_refs_accounted_for=242,unchanged_entries=188,native_member_orientations_and_pad_offsets_checked=counts,functional_pairs_preserved=7,fixed_obstacles_and_other_groups_preserved=True,group_internal_pairs=distances,source_hashes_checked=True,problem_sha256=hashlib.sha256((OUT/'problem.json').read_bytes()).hexdigest(),full_fit_proven=False)
(OUT/'model-check.json').write_text(json.dumps(r,indent=2)+'\n');print('Rigid MFF2 model PASS:',counts,'native member orientations and pin offsets; all original constraints retained')
