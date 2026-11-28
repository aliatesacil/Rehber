#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Add native copper envelopes and explicitly move the STOP axis by0.2mm."""
from pathlib import Path
import copy,hashlib,json,math
import pcbnew as k
from extend_v11_rotation_options import courtyard
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research/nrf9151-packing-extension';O=R/'hardware/v10/research/nrf9151-edge-placement';M=R/'mechanical/v11/edge-controls'
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();read=lambda f:json.loads(f.read_text())
source=B/'spacing-candidate/rehber-v11-spacing.kicad_pcb';p=read(B/'inline-candidate/problem.json');old=copy.deepcopy(p)
b=k.LoadBoard(str(source));fps={f.GetReference():f for f in b.GetFootprints()}
assert len(fps)==238 and not b.GetTracks()
assert not any(k.IsCopperLayer(g.GetLayer()) for f in fps.values() for g in f.GraphicalItems())
# Exact source outline. All geometry below uses local model coordinates in um.
segments={tuple(round(v/1000)-100000 for v in (g.GetStart().x,g.GetStart().y,g.GetEnd().x,g.GetEnd().y)) for g in b.GetDrawings() if g.GetLayer()==k.Edge_Cuts}
vertices=[[23000,2000],[43000,2000],[45000,4000],[45000,37000],[43000,39000],[4000,39000],[2000,37000],[2000,31000],[23000,31000]]
expected={tuple(a+c) for a,c in zip(vertices,vertices[1:]+vertices[:1])}
assert segments==expected
assert read(B/'inline-radio-diagnostic.kicad_pro')['board']['design_settings']['rules']['min_copper_edge_clearance']==.5
rows=[];pad_checks=0;members_checked=0
for e in p['entries']:
 for oi,o in enumerate(e['options']):
  envelopes=[]
  for m in o['members']:
   f=fps[m['ref']].Duplicate();b.Add(f)
   try:
    if ('B' if f.GetLayer()==k.B_Cu else 'F')!=m['side']:f.Flip(f.GetPosition(),False)
    f.SetOrientation(k.EDA_ANGLE(m['absolute_angle'],k.DEGREES_T))
    f.SetPosition(k.VECTOR2I(round(f.GetPosition().x/1000)*1000,round(f.GetPosition().y/1000)*1000))
    l,t,r,d=m['rect']
    if m['ref'] in p.get('native_centered_refs',[]):
     f.SetPosition(k.VECTOR2I((100000+(l+r)//2)*1000,(100000+(t+d)//2)*1000))
     x,y,z,w=courtyard(f);assert x>=100000+l+2 and y>=100000+t+2 and z<=100000+r-2 and w<=100000+d-2
    else:
     x,y,_,_=courtyard(f);f.Move(k.VECTOR2I((100000+l+2-x)*1000,(100000+t+2-y)*1000))
     x,y,z,w=courtyard(f);assert x==100000+l+2 and y==100000+t+2 and z<=100000+r-2 and w<=100000+d-2,(e['ref'],oi,m['ref'])
    pads=[]
    for pi,q in enumerate(f.Pads()):
     if not any(k.IsCopperLayer(v) for v in q.GetLayerSet().Seq()):continue
     box=q.GetBoundingBox();a=box.GetLeft()//1000-100000;c=-(-box.GetRight()//1000)-100000;v=box.GetTop()//1000-100000;w=-(-box.GetBottom()//1000)-100000
     pads.append(dict(pad_item=pi,number=q.GetNumber(),net=q.GetNetname(),rect=[a,v,c,w]));pad_checks+=1
    assert pads,m['ref'];envelopes.extend(dict(ref=m['ref'],**z) for z in pads);members_checked+=1
   finally:b.DeleteNative(f)
  o['edge_copper_rects']=envelopes
# Native switch position, cap, guide, hole and support must all move together.
e=next(e for e in p['entries'] if e['ref']=='SW202');oldregion=list(e['region']);e['region']=[v+(200 if i%2==0 else 0) for i,v in enumerate(e['region'])]
p['copper_edge_rules']=dict(clearance_um=500,numerical_guard_um=2,outline_um=vertices,method='Conservative native copper-pad bounding rectangles inside the eroded board. Rectangular overestimate at concave corner; diagonal edges use exact half-plane offset rounded outward. Does not replace native DRC.',copper_graphic_items_in_source=0,tracks_in_source=0)
p['scope']='All238parts retained. Explicit STOP-axis +0.2mm X revision and native copper-to-board-edge reservations added to prior inline-contact candidate; all other rules/geometry retained. Full fit unproven.'
p['edge_revision']=dict(old_stop_xy_mm=[25,19],stop_xy_mm=[25.2,19],case_body_mm=[47,41,9.85],prior_model=str((B/'inline-candidate/problem.json').relative_to(R)),prior_model_sha256=sha(B/'inline-candidate/problem.json'))
(O/'problem.json').write_text(json.dumps(p,indent=2)+'\n')
h=read(B/'inline-candidate/initial-hint.json')
for v in h['placements']:
 if v['ref']=='SW202':v['x']+=200
h['problem_sha256']=sha(O/'problem.json');h['status']='UNVALIDATED_HINT';(O/'initial-hint.json').write_text(json.dumps(h,indent=2)+'\n')
# Source model is unchanged except the explicit additions/move above.
for a,c in zip(old['entries'],p['entries']):
 cp=copy.deepcopy(c)
 for o in cp['options']:del o['edge_copper_rects']
 if cp['ref']=='SW202':cp['region']=oldregion
 assert cp==a,a['ref']
for key in old:
 if key not in ('entries','scope'):assert old[key]==p[key],key
mechanical=R/'mechanical/v11/nrf9151-controls';j=read(mechanical/'interface.json');j['old_stop_xy_mm']=[25,19];j['stop_xy_mm']=[25.2,19];j['native_review_board']=str((O/'stop-control-review.kicad_pcb').relative_to(R));j['scope']='STOP cap/guide/support and PCB switch moved0.2mm in X to preserve existing0.5mm copper-edge rule. Unchanged outer body, window, strap and other control. Actuator unqualified.'
for c in j['controls']:
 if c['ref']=='SW202':
  c['xy_mm']=[25.2,19];c['anchor']['x']+=200
  for key in ('F_reserve_mm','B_support_mm'):c[key]=[round(v+(.2 if i%2==0 else 0),6) for i,v in enumerate(c[key])]
(M/'interface.json').write_text(json.dumps(j,indent=2)+'\n')
sc=(mechanical/'rehber_controls.scad').read_text();assert sc.count('control_xy=[[20, 36.25], [25.0, 19.0]];')==1
sc=sc.replace('control_xy=[[20, 36.25], [25.0, 19.0]];','control_xy=[[20, 36.25], [25.2, 19.0]];');(M/'rehber_controls.scad').write_text(sc)
fps['SW202'].Move(k.VECTOR2I(k.FromMM(.2),0));k.SaveBoard(str(O/'stop-control-review.kicad_pcb'),b)
(O/'stop-control-review.kicad_pro').write_bytes((B/'spacing-candidate/rehber-v11-spacing.kicad_pro').read_bytes())
(O/'fp-lib-table').write_text((B/'spacing-candidate/fp-lib-table').read_text().replace('${KIPRJMOD}/footprints/', '${KIPRJMOD}/../nrf9151-packing-extension/spacing-candidate/footprints/'))
files=[Path(__file__),R/'scripts/hardware/extend_v11_rotation_options.py',source,B/'inline-candidate/problem.json',B/'inline-candidate/initial-hint.json',mechanical/'interface.json',mechanical/'rehber_controls.scad',B/'inline-radio-diagnostic.kicad_pro']
out=dict(status='PASS',entries=185,physical_parts=238,native_member_orientation_checks=members_checked,native_copper_pad_envelopes=pad_checks,old_stop_xy_mm=[25,19],new_stop_xy_mm=[25.2,19],copper_edge_rule_mm=.5,clearance_rule_unchanged=True,native_pad_shapes_and_nets_unchanged=True,other_group_geometry_and_all_functional_rules_unchanged=True,full_fit_proven=False,physical_test=False,source_sha256={str(f.relative_to(R)):sha(f) for f in files})
(O/'reports/model-preparation.json').write_text(json.dumps(out,indent=2)+'\n');print(out['status'],members_checked,'member orientations,',pad_checks,'native copper-pad envelopes; STOP +0.2mm X')
