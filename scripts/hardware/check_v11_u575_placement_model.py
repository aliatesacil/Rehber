#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent native option/pin audit and exact peripheral model conservation."""
from pathlib import Path
import copy,hashlib,json
import pcbnew as p
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-placement';S=B/'stm32u575-3v3-candidate';F=S/'full-candidate'
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
m=read(O/'full248-problem.json');old=read(B/'nrf9151-joint-layout/dtq-group-problem.json');d=read(S/'core-spec.json')
removed=set(d['removed_ESP_only_parts']);added={x['ref'] for x in d['added_parts']};newrefs=added|{'U201'}
entries={e['ref']:e for e in m['entries']};oe={e['ref']:e for e in old['entries']}
assert len(entries)==193 and len(entries)==len(m['entries'])
assert set(entries)==(set(oe)-removed)|added
for r in set(oe)-removed-{'U201','R203','J201','C211'}:assert entries[r]==oe[r],r
assert m['fixed']==old['fixed'] and m['exclusions']==old['exclusions']
assert m['functional_gaps']==old['functional_gaps'] and m['hard_nonoverlap_pairs']==old['hard_nonoverlap_pairs']
for ref in ['R203','J201']:
 restored=copy.deepcopy(entries[ref])
 for opt,oldopt in zip(restored['options'],oe[ref]['options']):
  for item,oi in zip(opt['edge_copper_rects'],oldopt['edge_copper_rects']):item['net']=oi['net']
 assert restored==oe[ref],ref
restored=copy.deepcopy(entries['C211']);restored['mandatory']=oe['C211']['mandatory'];assert restored==oe['C211']
oldpoints={k:v for k,v in old['functional_points'].items() if v.get('entry') not in removed|{'U201'}}
for key,v in oldpoints.items():assert m['functional_points'][key]==v,key
oldpairs=[q for q in old['functional_pairs'] if q['from'] in oldpoints and q['to'] in oldpoints]
assert m['functional_pairs'][:len(oldpairs)]==oldpairs
assert len(m['functional_pairs'])==len(oldpairs)+16
assert all(len(v['options'])==len(entries[v['entry']]['options']) for v in m['functional_points'].values() if 'entry' in v),'Functional point/options count mismatch'

native=p.LoadBoard(str(F/'rehber-v11-u575-3v3.kicad_pcb'));fps={f.GetReference():f for f in native.GetFootprints()}
actualrefs={r['ref'] for e in m['entries'] for r in e['options'][0]['members']}|{'LS401','J2'}
assert actualrefs==set(fps) and len(actualrefs)==248
temps=[];rows=[];pad_checks=0;anchor_checks=0
for ref in sorted(newrefs|{'C211'}):
 entry=entries[ref];assert len(entry['options'])==(4 if ref=='C211' else 8)
 for i,opt in enumerate(entry['options']):
  b=p.BOARD();f=fps[ref].Duplicate();b.Add(f);f.SetPosition(p.VECTOR2I(0,0))
  if f.GetLayer()==p.B_Cu:f.Flip(p.VECTOR2I(0,0),False)
  f.SetOrientation(p.EDA_ANGLE(0,p.DEGREES_T))
  if opt['side']=='B':f.Flip(p.VECTOR2I(0,0),False)
  f.Rotate(p.VECTOR2I(0,0),p.EDA_ANGLE(opt['rotation']*90,p.DEGREES_T));temps.append(b)
  court=p.F_CrtYd if opt['side']=='F' else p.B_CrtYd;boxes=[q.GetBoundingBox() for q in f.GraphicalItems() if q.GetLayer()==court]
  l=min(q.GetLeft() for q in boxes)//1000-2;t=min(q.GetTop() for q in boxes)//1000-2
  r=-(-max(q.GetRight() for q in boxes)//1000)+2;h=-(-max(q.GetBottom() for q in boxes)//1000)+2
  assert [opt['w'],opt['h']]==[r-l,h-t],(ref,i)
  pads={a.GetNumber():a for a in f.Pads() if a.GetNumber() and any(p.IsCopperLayer(z) for z in a.GetLayerSet().Seq())}
  for item in opt['edge_copper_rects']:
   a=pads[item['number']];v=a.GetBoundingBox()
   assert item['rect']==[v.GetLeft()//1000-l,v.GetTop()//1000-t,-(-v.GetRight()//1000)-l,-(-v.GetBottom()//1000)-t],(ref,i,item['number'])
   assert item['net']==a.GetNetname(),(ref,i,item['number']);pad_checks+=1
  for key,point in m['functional_points'].items():
   if point.get('entry')!=ref:continue
   pin=point.get('pin') or key.split(':')[1];a=pads[pin]
   # Existing C211 inherits rounded native capacitor anchors.
   expected=dict(offset_um=[round(a.GetPosition().x/1000)-l,round(a.GetPosition().y/1000)-t],side=int(opt['side']=='B'))
   assert point['options'][i]==expected,(key,i,point['options'][i],expected);anchor_checks+=1
  if ref.startswith('TP'):assert opt['shadows']==[dict(ref=ref,side='B' if opt['side']=='F' else 'F',rect=[0,0,r-l,h-t],kind='Opposite-face probe support reserve; project assumption, fixture unqualified')]
  elif ref!='C211':assert not opt['shadows']
  rows.append(dict(ref=ref,option=i,side=opt['side'],rotation=opt['rotation'],court_um=[r-l,h-t],native_copper_pads=len(pads)))
# Wiring cannot be accidentally ignored while constraining power geometry.
for rule in m['functional_pairs'][len(oldpairs):]:
 a=m['functional_points'][rule['from']];z=m['functional_points'][rule['to']]
 assert a['net']==z['net']==rule['net']
 assert rule['max_L1_um']==1500 and rule['same_face'] is False and rule['numeric_limit_is_project_assumption']
assert len(rows)==140 and pad_checks==968
sources=[Path(__file__),O/'full248-problem.json',O/'model-build-check.json',B/'nrf9151-joint-layout/dtq-group-problem.json',F/'rehber-v11-u575-3v3.kicad_pcb',S/'core-spec.json']
record=dict(status='NATIVE140_OPTIONS_968_PAD_BOXES_AND_EXACT_MODEL_CONSERVATION_PASS',checked_options=len(rows),native_copper_pad_boxes_checked=pad_checks,native_functional_anchor_checks=anchor_checks,
 total_physical_parts=248,entries=193,movable_members=246,unchanged_other_entries=173,all_fixed_flex_camera_antenna_reservations_preserved=True,prior_electrical_gaps_and_pairs_preserved=True,
 new_power_NRST_pairs=16,core_power_MPN_and_HDImicrovia_unqualified=True,full_height_audit_current=False,body_target_mm=[47,41,9.85],full_fit_proven=False,firmware_ported=False,physical_test=False,goal_complete=False,
 options=rows,source_sha256={str(f.relative_to(R)):sha(f) for f in sources})
(O/'model-native-check.json').write_text(json.dumps(record,indent=2)+'\n');print('Native140options/968padboxes/',anchor_checks,'anchors and173unchanged entries PASS; no routed/fullfit claim.')
