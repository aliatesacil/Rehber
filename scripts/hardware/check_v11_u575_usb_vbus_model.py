#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import json,copy,hashlib
import pcbnew as p
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-usb-vbus';F=O/'full-candidate';mf=O/'full252-problem.json';m=json.loads(mf.read_text());base=json.loads((B/'stm32u575-placement/full248-problem.json').read_text());canonical=lambda x:json.loads(json.dumps(x).replace('MCU_CORE_1V1','MCU_VDD11'))
expected=canonical(base)
for e in expected['entries']:
 for o in e['options']:
  for a in o['edge_copper_rects']:
   if a['ref']=='J201' and a['number']=='2':a['net']='USB_DOCK_VBUS'
   if a['ref']=='U201' and a['number']=='E11':a['net']='USB_VBUS_N'
assert m['entries'][:193]==expected['entries']
for k in ['fixed','exclusions','functional_gaps','hard_nonoverlap_pairs','functional_clusters','copper_edge_rules']:assert m[k]==expected[k],k
assert m['functional_pairs'][:len(base['functional_pairs'])]==expected['functional_pairs']
for name,point in expected['functional_points'].items():assert m['functional_points'][name]==point,name
assert len(m['entries'])==197 and len(m['functional_pairs'])==len(base['functional_pairs'])+5
b=p.LoadBoard(str(F/'rehber-v11-u575-usb-vbus.kicad_pcb'));fps={f.GetReference():f for f in b.GetFootprints()};refs={q['ref'] for e in m['entries'] for q in e['options'][0]['members']}|{'LS401','J2'};assert refs==set(fps) and len(refs)==252
checked=0;temps=[]
for e in m['entries'][193:]:
 assert e['mandatory'] and len(e['options'])==8
 for o in e['options']:
  temp=p.BOARD();f=fps[e['ref']].Duplicate();temp.Add(f);f.SetPosition(p.VECTOR2I(0,0));f.SetOrientationDegrees(0)
  if f.GetLayer()==p.B_Cu:f.Flip(p.VECTOR2I(0,0),False)
  if o['side']=='B':f.Flip(p.VECTOR2I(0,0),False)
  f.Rotate(p.VECTOR2I(0,0),p.EDA_ANGLE(o['rotation']*90,p.DEGREES_T));temps.append(temp)
  boxes=[q.GetBoundingBox() for q in f.GraphicalItems() if q.GetLayer()==(p.F_CrtYd if o['side']=='F' else p.B_CrtYd)];l=min(q.GetLeft() for q in boxes)//1000-2;t=min(q.GetTop() for q in boxes)//1000-2;r=-(-max(q.GetRight() for q in boxes)//1000)+2;h=-(-max(q.GetBottom() for q in boxes)//1000)+2
  assert [o['w'],o['h']]==[r-l,h-t] and o['members'][0]['rect']==[0,0,r-l,h-t]
  pads={a.GetNumber():a for a in f.Pads()}
  for item in o['edge_copper_rects']:
   a=pads[item['number']];q=a.GetBoundingBox();assert item['rect']==[q.GetLeft()//1000-l,q.GetTop()//1000-t,-(-q.GetRight()//1000)-l,-(-q.GetBottom()//1000)-t] and item['net']==a.GetNetname()
   index=e['options'].index(o);point=m['functional_points'][e['ref']+':'+item['number']]['options'][index];assert point['offset_um']==[round(a.GetPosition().x/1000)-l,round(a.GetPosition().y/1000)-t]
  checked+=1
files=[Path(__file__),mf,R/'scripts/hardware/build_v11_u575_usb_vbus_model.py',B/'stm32u575-placement/full248-problem.json',O/'candidate-check.json']
d=dict(status='FULL252_REQUIRED_MODEL_PRESERVATION_PASS',parts=252,entries=197,old_entries_retained=193,new_native_options_checked=checked,old_pairs_retained=len(base['functional_pairs']),new_pairs=5,old_gaps_retained=len(base['functional_gaps']),old_hard_pairs_retained=len(base['hard_nonoverlap_pairs']),all_previous_reserves_retained=True,all_parts_mandatory=True,full252_solver_run=False,full248_hint_usable_for_full252=False,full252_hint_available=False,full_fit_proven=False,physical_test=False,goal_complete=False,source_sha256={str(f.relative_to(R)):hashlib.sha256(f.read_bytes()).hexdigest() for f in files})
(O/'model-check.json').write_text(json.dumps(d,indent=2)+'\n');print('Model PASS:252mandatoryparts,197entries,32newnative options,all previous geometry/71pairs/7gaps/3hardpairs;not solved/full fit incomplete.')
