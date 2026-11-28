#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Read KiCad geometry back against I-PEX drawing 20449 rev22 p4.
Checks nominal land/stencil dimensions and retention, not RF qualification.
"""
from pathlib import Path
import hashlib, json
import pcbnew as p
root=Path(__file__).resolve().parents[2]
out=root/'hardware/v10/research/compact-interfaces'
f=p.FootprintLoad(str(out/'RehberCompactRF.pretty'),'IPEX_20449_MHF4_Mated_REVIEW')
def xy(v):return (round(p.ToMM(v.x),6),round(p.ToMM(v.y),6))
def vertices(poly):return [xy(poly.CVertex(i)) for i in range(poly.TotalVertices())]
cu=[q for q in f.Pads() if q.GetNumber()]
paste=[q for q in f.Pads() if not q.GetNumber()]
assert sorted(q.GetNumber() for q in cu)==['1','2','2','2'] and len(paste)==4
for q in cu:
 assert q.IsOnLayer(p.F_Cu) and q.IsOnLayer(p.F_Mask) and not q.IsOnLayer(p.F_Paste)
 assert q.GetLocalSolderMaskMargin()==0
rects={q.GetNumber():(xy(q.GetPosition()),xy(q.GetSize())) for q in cu if q.GetShape()==p.PAD_SHAPE_RECT}
assert rects=={'1':((0,.9),(.6,.7)),'2':((0,-.875),(.5,.75))}
ground=[]
for q in cu:
 if q.GetShape()!=p.PAD_SHAPE_CUSTOM:continue
 ox,oy=xy(q.GetPosition());poly=q.GetCustomShapeAsPolygon()
 pts={(round(x+ox,6),round(y+oy,6)) for x,y in vertices(poly)}
 # Drawing gives outer span2.50, rail height1.58, inner spans1.34/1.50,
 # and stepped throat0.54/0.38. Check both mirrored copper rails.
 sign=1 if ox>0 else -1
 normalized={(round(sign*x,6),y) for x,y in pts}
 assert normalized=={(1.25,-.79),(.67,-.79),(.67,-.27),(.75,-.19),(.75,.19),(.67,.27),(.67,.79),(1.25,.79)}
 ground.append(pts)
assert len(ground)==2
apertures=set()
for q in paste:
 assert q.IsOnLayer(p.F_Paste) and not q.IsOnLayer(p.F_Cu) and not q.IsOnLayer(p.F_Mask)
 apertures.add((xy(q.GetPosition()),xy(q.GetSize())))
assert apertures=={((-1,0),(.5,.9)),((1,0),(.5,.9)),((0,-1.01),(.38,.38)),((0,1.02),(.36,.36))}
zones=list(f.Zones());assert len(zones)==1
z=zones[0];assert z.GetIsRuleArea()
assert set(z.GetLayerSet().Seq())=={p.F_Cu,p.In1_Cu,p.In2_Cu,p.In3_Cu,p.In4_Cu,p.B_Cu}
mask=[s for s in f.GraphicalItems() if s.GetLayer()==p.F_Mask];assert len(mask)==1
clear=vertices(z.Outline());maskpoly=mask[0].GetPolyShape()
assert set(clear)==set(vertices(maskpoly))
assert (max(x for x,y in clear)-min(x for x,y in clear),max(y for x,y in clear)-min(y for x,y in clear))==(1.5,1.58)
assert len(clear)==20
raw=(out/'RehberCompactRF.pretty/IPEX_20449_MHF4_Mated_REVIEW.kicad_mod').read_text()
for kind in ['tracks','vias','pads','copperpour']:assert f'({kind} not_allowed)' in raw
b=p.LoadBoard(str(out/'joint-placement/joint-xy-review.kicad_pcb'))
active=p.LoadBoard(str(root/'hardware/v10/electrical/rehber-v10-electrical.kicad_pcb'))
old={a.GetReference():a for a in active.GetFootprints()};new={a.GetReference():a for a in b.GetFootprints()}
for ref in ['J202','J301','J601']:
 q=new[ref];assert q.GetValue()==q.GetFieldText('MPN')=='20449-001E-03'
 assert str(q.GetFPID().GetLibItemName())=='IPEX_20449_MHF4_Mated_REVIEW'
 # Exact net names are obtained from the authoritative design, independently
 # of the geometry manifest (GNSS signal name may differ from this label).
 design=next(a for a in json.loads((root/'hardware/v10/electrical/design.json').read_text()) if a['ref']==ref)
 expected={str(k):v for k,v in design['pins'].items()}
 assert {(a.GetNumber(),a.GetNetname()) for a in q.Pads() if a.GetNumber()}==set(expected.items())
 assert len(list(q.Zones()))==1
caps=[r for r in old if r.startswith('C')];assert len(caps)==93
def signature(fp):return (fp.GetValue(),str(fp.GetFPID().GetLibNickname()),str(fp.GetFPID().GetLibItemName()),sorted((q.GetNumber(),q.GetNetname(),xy(q.GetSize())) for q in fp.Pads()))
for ref in caps:assert signature(old[ref])==signature(new[ref]),ref
previous=json.loads((root/'hardware/v10/research/compact-passives/manifest.json').read_text())
assert hashlib.sha256((root/'hardware/v10/electrical/rehber-v10-electrical.kicad_pcb').read_bytes()).hexdigest()==previous['source_board_sha256']
check=json.loads((out/'joint-placement/readback-check.json').read_text())
assert check['opposite_face_RF_keepouts_checked']==3 and check['geometry_scope_passed']
base=json.loads((root/'hardware/v10/research/compact-passives/joint-placement/joint-xy.json').read_text())
now=json.loads((out/'joint-placement/joint-xy.json').read_text())
result=dict(nominal_land_and_paste_readback_passed=True,numbered_copper_pads_per_port=4,paste_apertures_per_port=4,
 no_copper_layers=6,mask_opening_matches_keepout=True,opposite_face_reservations=3,
 verified_RF_ports=3,capacitors_unchanged=93,active_board_unchanged=True,
 additional_model_area_saving_mm2=round(base['area_screen']['movable_required_mm2']-now['area_screen']['movable_required_mm2'],4),
 physical_test=False,RF_qualified=False,assembly_qualified=False,full_fit_proven=False)
(out/'geometry-check.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
