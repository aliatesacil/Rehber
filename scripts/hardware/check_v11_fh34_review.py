#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent numeric catalog-land readback and former J701 envelope screen."""
from pathlib import Path
import hashlib,json,csv
import pcbnew as p
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/fh34-camera-interface'
s=json.loads((O/'source.json').read_text());assert hashlib.sha256((O/'sources/fh34-catalog.pdf').read_bytes()).hexdigest()==s['catalog']['sha256']
b=p.LoadBoard(str(O/'fh34-gallery.kicad_pcb'));fps={f.GetReference():f for f in b.GetFootprints()};assert set(fps)=={'J_REVIEW_F','J_REVIEW_B'}
def mm(v):return round(p.ToMM(v),6)
boxes={}
for ref,f in fps.items():
 bottom=ref.endswith('_B');cu=p.B_Cu if bottom else p.F_Cu;mask=p.B_Mask if bottom else p.F_Mask;paste=p.B_Paste if bottom else p.F_Paste
 assert f.GetLayer()==cu
 assert f.GetPadCount()==50
 pads=list(f.Pads());signal={q.GetNumber():q for q in pads if q.GetNumber()};assert set(signal)=={str(i) for i in range(1,25)}
 separate=[q for q in pads if not q.GetNumber() and not q.IsOnLayer(cu)];tabs=[q for q in pads if not q.GetNumber() and q.IsOnLayer(cu)]
 assert len(separate)==24 and len(tabs)==2
 def xy(q):
  x,y=mm(q.GetPosition().x-f.GetPosition().x),mm(q.GetPosition().y-f.GetPosition().y)
  return (-x if bottom else x,y)
 for i in range(1,25):
  q=signal[str(i)];x=5.75-(i-1)*.5;assert xy(q)==(x,0)
  assert (mm(q.GetSize().x),mm(q.GetSize().y))==(.3,.8)
  assert q.IsOnLayer(cu) and q.IsOnLayer(mask) and not q.IsOnLayer(paste)
  a=[a for a in separate if xy(a)==(x,-.075)];assert len(a)==1
  assert a[0].IsOnLayer(paste) and not a[0].IsOnLayer(mask)
  assert (mm(a[0].GetSize().x),mm(a[0].GetSize().y))==(.25,.65)
  assert abs(xy(a[0])[1]-.65/2-(xy(q)[1]-.8/2))<1e-9
 assert {xy(q) for q in tabs}=={(-6.75,2.5),(6.75,2.5)}
 for q in tabs:assert (mm(q.GetSize().x),mm(q.GetSize().y))==(.4,.8) and q.IsOnLayer(paste) and q.IsOnLayer(mask)
 for q in pads:assert not q.GetNetname() and tuple(q.GetDrillSize())==(0,0)
 # All copper tabs/lands, matching E(inner) and F(outer) reference dimensions.
 assert 2*(6.75-.4/2)==13.1 and 2*(6.75+.4/2)==13.9
 assert 2.5+.8/2-(-.8/2)==3.3
 layer=p.B_CrtYd if bottom else p.F_CrtYd;bs=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==layer]
 assert len(bs)==1
 box=bs[0];boxes[ref]=[mm(box.GetWidth()),mm(box.GetHeight())]
 assert boxes[ref]==[14.85,4.55]
base_path=R/'hardware/v10/research/flex-lap-candidate/whole-board-cp/problem.json';base=json.loads(base_path.read_text());e=next(v for v in base['entries'] if v['ref']=='J701');old=[e['options'][0]['w']/1000,e['options'][0]['h']/1000]
# Preserve old2.5mm access placeholder; actual cable/tool path still missing.
required=[boxes['J_REVIEW_F'][0]+.004,boxes['J_REVIEW_F'][1]+.004+2.5]
delta=required[0]*required[1]-old[0]*old[1]
assert required[0]>old[0] and required[1]>old[1]
oldcheck=json.loads((R/'hardware/v10/research/flex-lap-candidate/reports/candidate-check.json').read_text());remaining=oldcheck['area_only_margin_mm2']-delta
with (O/'pin-order-hypotheses.csv').open() as f:
 rows=list(csv.DictReader(f));assert len(rows)==24
 for i,row in enumerate(rows,1):assert int(row['camera_logical_pin'])==i and int(row['socket_pin_same_order'])==i and int(row['socket_pin_reversed_order'])==25-i and row['selected'].startswith('NO')
unchanged={'hardware/v10/electrical/rehber-v10-electrical.kicad_pcb':'fdd5f4afc81329ca4d9bbb750a959f8e02075012c02f7e700ddc1b595535e3fe','hardware/v10/research/flex-lap-candidate/rehber-pico1.kicad_pcb':'29bf571cd9abb04a68e98e60d5c6c09492c813d740130d33d94dcde59d392620'}
for path,h in unchanged.items():assert hashlib.sha256((R/path).read_bytes()).hexdigest()==h,path
files=['source.json','fh34-gallery.kicad_pcb','RehberCameraReview.pretty/FH34SRJ_24_CATALOG_REVIEW.kicad_mod','pin-order-hypotheses.csv']
report=dict(native_views_checked=2,numbered_copper_lands_per_view=24,unnumbered_mechanical_lands_per_view=2,separate_signal_paste_apertures_per_view=24,signal_pitch_mm=.5,pin1_in_catalog_PCB_view='rightmost',paste_copper_top_edges_aligned=True,copper_extent_mm=[13.9,3.3],native_courtyard_including_stroke_mm=boxes,former_J701_envelope_mm=old,review_envelope_with_existing_access_and_4um_guard_mm=required,former_envelope_accepted=False,conditional_extra_area_mm2=delta,conditional_remaining_area_only_mm2=remaining,mating_pin_order_selected=False,current_customer_drawing_verified=False,active_J701_changed=False,full_fit_proven=False,physical_test=False,base_problem_sha256=hashlib.sha256(base_path.read_bytes()).hexdigest(),source_SHA256={n:hashlib.sha256((O/n).read_bytes()).hexdigest() for n in files},unchanged_PCB_SHA256=unchanged)
(O/'reports/native-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if 'SHA256' not in k},indent=2))
