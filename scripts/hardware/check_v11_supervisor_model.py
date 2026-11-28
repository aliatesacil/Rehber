#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Read native WSON/bypass geometry for each B-side option; preserve prior rules."""
from pathlib import Path
import argparse,hashlib,json
import pcbnew as p
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/supervisor-drv-candidate';O=S/'whole-board-cp'
ap=argparse.ArgumentParser();ap.add_argument('--problem',type=Path);ap.add_argument('--output',type=Path);args=ap.parse_args();path=args.problem or O/'problem.json'
d=json.loads(path.read_text());base=json.loads((R/'hardware/v10/research/service-pad-candidate/whole-board-cp/problem.json').read_text());entries={v['ref']:v for v in d['entries']};old={v['ref']:v for v in base['entries']}
for f,h in d['source_sha256'].items():assert hashlib.sha256((R/f).read_bytes()).hexdigest()==h,f
assert len(entries)==188 and sum(v['mandatory'] for v in entries.values())==55 and set(entries)==set(old)-{'C210'}
for ref in set(entries)-{'U202'}:assert entries[ref]==old[ref],ref
for key in ['fixed','exclusions','functional_gaps','candidate_only_refs']:assert d[key]==base[key],key
assert d['functional_pairs'][:7]==base['functional_pairs'] and len(d['functional_pairs'])==8
for key,value in base['functional_points'].items():assert d['functional_points'][key]==value
assert d['functional_pairs'][-1]==dict(**{'from':'U202:1','to':'C210:1'},net='MCU_3V3',max_L1_um=1200,same_face=True,numeric_limit_is_project_assumption=True)
assert d['supervisor_height_screen']['allowed_sides']==['B'] and d['supervisor_height_screen']['max_package_mm']==.8 and d['supervisor_height_screen']['solder_assumed_mm']==.15
b=p.LoadBoard(str(S/'rehber-pico1.kicad_pcb'));fps={f.GetReference():f for f in b.GetFootprints()}
flat=[v['ref'] for v in d['fixed']]+[m['ref'] for e in d['entries'] for m in e['options'][0]['members']]
assert len(fps)==242 and len(flat)==len(set(flat)) and set(flat)==set(fps)|{'CAM_BODY','CAM_NECK','CAM_TAIL'}
def court(f):
 bs=[v.GetBoundingBox() for v in f.GraphicalItems() if v.GetLayer()==(p.B_CrtYd if f.GetLayer()==p.B_Cu else p.F_CrtYd)]
 return [min(v.GetLeft() for v in bs)//1000,min(v.GetTop() for v in bs)//1000,-(-max(v.GetRight() for v in bs)//1000),-(-max(v.GetBottom() for v in bs)//1000)]
e=entries['U202'];assert e['mandatory'] and len(e['options'])==4;distances=[]
for i,o in enumerate(e['options']):
 assert o['side']=='B' and len(o['members'])==2 and not o['shadows'] and {m['ref'] for m in o['members']}=={'U202','C210'}
 positions={};rects=[];copies=[]
 for m in o['members']:
  assert m['side']=='B';f=fps[m['ref']].Duplicate();b.Add(f);copies.append(f)
  if f.GetLayer()!=p.B_Cu:f.Flip(f.GetPosition(),False)
  f.SetOrientation(p.EDA_ANGLE(m['absolute_angle'],p.DEGREES_T));c=court(f);a=m['rect'];assert [c[2]-c[0]+4,c[3]-c[1]+4]==[a[2]-a[0],a[3]-a[1]]
  f.Move(p.VECTOR2I((a[0]+2-c[0])*1000,(a[1]+2-c[1])*1000));assert 0<=a[0]<a[2]<=o['w'] and 0<=a[1]<a[3]<=o['h'];rects.append(a)
  q=next(v for v in f.Pads() if v.GetNumber()=='1');assert q.GetNetname()=='MCU_3V3'
  point=d['functional_points'][m['ref']+':1'];assert point['ref']==m['ref'] and point['pin']=='1' and point['entry']=='U202' and point['net']=='MCU_3V3' and len(point['options'])==4
  expected=point['options'][i];actual=[round(q.GetPosition().x/1000),round(q.GetPosition().y/1000)];assert actual==expected['offset_um'] and expected['side']==1;positions[m['ref']]=actual
  if m['ref']=='U202':assert next(v for v in f.Pads() if v.GetNumber()=='7').GetNetname()=='GND'
  else:assert next(v for v in f.Pads() if v.GetNumber()=='2').GetNetname()=='GND'
 a,z=rects;assert a[2]<=z[0] or z[2]<=a[0] or a[3]<=z[1] or z[3]<=a[1]
 delta=sum(abs(a-z) for a,z in zip(positions['U202'],positions['C210']));assert delta<=1200;distances.append(delta/1000)
 for f in copies:b.DeleteNative(f)
r=dict(entries=188,mandatory_entries=55,unchanged_entries=187,native_refs_accounted_for=242,supervisor_member_variants_checked=8,B_side_only=True,mandatory_C210=True,bypass_L1_distance_mm=distances,prior_functional_pairs_preserved=7,new_functional_pairs=1,other_geometry_and_service_support_preserved=True,group_box_mm=[e['options'][0]['w']/1000,e['options'][0]['h']/1000],U202_courtyard_with_guard_mm=[2.904,2.604],source_hashes_checked=True,problem_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),battery_flex_fully_reserved=False,full_fit_proven=False,physical_test=False)
(args.output or O/'model-check.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
