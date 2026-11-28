#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Check exact model delta and all eight native DTQ option pad locations."""
from pathlib import Path
import copy,hashlib,json
import pcbnew as p
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'nrf9151-joint-layout';T=B/'nrf9151-ground-capacity/dtq-reference'
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
old=read(B/'nrf9151-compact-complete/ground-group-problem.json');new=read(O/'dtq-group-problem.json');restored=copy.deepcopy(new)
e=next(e for e in new['entries'] if e['ref']=='U909');oe=next(e for e in old['entries'] if e['ref']=='U909')
next(x for x in restored['entries'] if x['ref']=='U909').update(copy.deepcopy(oe))
for op,np in [('3','1'),('7','6')]:
 restored['functional_points'].pop('U909:'+np);restored['functional_points']['U909:'+op]=copy.deepcopy(old['functional_points']['U909:'+op])
 for pair in restored['functional_pairs']:
  for key in ['from','to']:
   if pair[key]=='U909:'+np:pair[key]='U909:'+op
assert restored==old
assert len(new['entries'])==183 and sum(len(e['options'][0]['members']) for e in new['entries'])==236
plug=p.PCB_IO_MGR.PluginFind(p.PCB_IO_MGR.KICAD_SEXP);rows=[]
for index,opt in enumerate(e['options']):
 b=p.BOARD();g=plug.FootprintLoad(str(T/'RehberDtq.pretty'),'TI_DTQ0006A_TXU0101_SOURCE_REVIEW');b.Add(g);g.SetPosition(p.VECTOR2I(0,0))
 if opt['side']=='B':g.Flip(g.GetPosition(),False)
 g.Rotate(g.GetPosition(),p.EDA_ANGLE(opt['rotation']*90,p.DEGREES_T))
 boxes=[x.GetBoundingBox() for x in g.GraphicalItems() if x.GetLayer()==(p.F_CrtYd if opt['side']=='F' else p.B_CrtYd)]
 l=min(v.GetLeft() for v in boxes)//1000-2;t=min(v.GetTop() for v in boxes)//1000-2
 pads={a.GetNumber():a for a in g.Pads() if a.GetNumber()}
 assert len(pads)==6
 for q in opt['edge_copper_rects']:
  a=pads[q['number']];v=a.GetBoundingBox();assert q['rect']==[v.GetLeft()//1000-l,v.GetTop()//1000-t,-(-v.GetRight()//1000)-l,-(-v.GetBottom()//1000)-t]
 for n in ['1','6']:
  a=pads[n];point=new['functional_points']['U909:'+n];assert point['pin']==n
  assert point['options'][index]==dict(offset_um=[a.GetPosition().x//1000-l,a.GetPosition().y//1000-t],side=0 if opt['side']=='F' else 1)
 rows.append(dict(option=index,face=opt['side'],rotation=opt['rotation'],native_pad_boxes=6,native_supply_anchor_checks=2))
files=[Path(__file__),O/'dtq-group-problem.json',B/'nrf9151-compact-complete/ground-group-problem.json',T/'RehberDtq.pretty/TI_DTQ0006A_TXU0101_SOURCE_REVIEW.kicad_mod']
area=lambda e:e['options'][0]['w']*e['options'][0]['h']/1e6
record=dict(status='DTQ_NATIVE_8_OPTIONS_AND_EXACT_DELTA_PASS',options=rows,other_model_data_equivalent=True,old_courtyard_reserve_mm2=area(oe),new_courtyard_reserve_mm2=area(e),conditional_local_reserve_difference_mm2=area(oe)-area(e),
 scope='Only U909 footprint/courtyard/pads and two supply pin anchors/identifiers differ. Other182entries, fixed reservations, all electrical proximity budgets and gaps unchanged. Local courtyard reserve difference is not whole-board free area or weight/runtime benefit; no routing/assembly qualification.',full_fit_proven=False,selected_for_production=False,source_sha256={str(f.relative_to(R)):sha(f) for f in files})
(O/'dtq-model-check.json').write_text(json.dumps(record,indent=2)+'\n');print('Native8 options/48pad boxes/16anchors/exact delta PASS; localreserve difference',record['conditional_local_reserve_difference_mm2'])
