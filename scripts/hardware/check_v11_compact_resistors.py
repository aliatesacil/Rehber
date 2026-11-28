#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent DC/part-number and footprint checks for the63 resistor proposal."""
from pathlib import Path
import hashlib,json,math
import pcbnew as p
root=Path(__file__).resolve().parents[2];out=root/'hardware/v10/research/compact-passives'
m=json.loads((out/'manifest.json').read_text());sources=json.loads((out/'sources.json').read_text());skus={a['mpn']:a for a in sources['parts']}
assert len(skus)==10
parts={a['ref']:a for a in json.loads((root/'hardware/v10/electrical/design.json').read_text())}
selected={a['ref']:a for a in m['selected']};excluded={a['ref']:a for a in m['excluded']}
assert len(selected)==63 and len(excluded)==37 and not(selected.keys()&excluded.keys())
assert set(selected)|set(excluded)=={r for r in parts if r.startswith('R')}
for path,key in [('hardware/v10/electrical/design.json','source_design_sha256'),('hardware/v10/electrical/rehber-v10-electrical.kicad_pcb','source_board_sha256')]:assert hashlib.sha256((root/path).read_bytes()).hexdigest()==m[key]
for ref,a in selected.items():
 sku=skus[a['mpn']];code=a['mpn'][7:-1];ohm=int(code[:3])*10**int(code[3]);assert ohm==sku['ohm']==a['nominal_ohm']
 assert a['pins']==parts[ref]['pins'] and a['value']==parts[ref]['value']
 assert float(parts[ref]['value'].split()[0][:-1])*1000==ohm and ohm>=1000
 low=ohm*.995*(1-50e-6*105);allowed=.05*40/55;worst=5.5**2/low
 assert math.isclose(a['worst_DC_power_mW'],worst*1000,abs_tol=1e-6) and worst<=allowed/2
 assert a['voltage_screen_V']==5.5 and a['ambient_derating_screen_C']==85 and a['working_voltage_limit_V']>=5.5
 assert not a['assembly_qualified'] and not a['pulse_or_fault_qualification']
assert {'R5','R11','R305','R304','R601','R211','R212'}<=set(excluded)
f=p.FootprintLoad(str(out/'RehberCompact.pretty'),'Panasonic_ERJ1RH_0201');pads={a.GetNumber():a for a in f.Pads()};assert set(pads)=={'1','2'}
for n,x in [('1',-.3),('2',.3)]:
 q=pads[n];assert abs(p.ToMM(q.GetPosition().x)-x)<1e-6
 assert abs(p.ToMM(q.GetPosition().y))<1e-6
 assert abs(p.ToMM(q.GetSize().x)-.25)<1e-6 and abs(p.ToMM(q.GetSize().y)-.3)<1e-6
 for layer in [p.F_Cu,p.F_Mask,p.F_Paste]:assert q.IsOnLayer(layer)
 assert abs(p.ToMM(q.GetLocalSolderMaskMargin())-.025)<1e-6
# Copper dimensions reconstructed from pads, independently checked against the
# manufacturer ranges a=.3..4,b=.8..9,c=.25..35 mm, not a generic0201 pattern.
a=p.ToMM(pads['2'].GetBoundingBox().GetLeft()-pads['1'].GetBoundingBox().GetRight())
b=p.ToMM(pads['2'].GetBoundingBox().GetRight()-pads['1'].GetBoundingBox().GetLeft())
c=p.ToMM(pads['1'].GetSize().y)
assert .3<=a<=.4 and .8<=b<=.9 and .25<=c<=.35
bbox=[s.GetBoundingBox() for s in f.GraphicalItems() if s.GetLayer()==p.F_CrtYd]
w=p.ToMM(max(q.GetRight() for q in bbox)-min(q.GetLeft() for q in bbox));h=p.ToMM(max(q.GetBottom() for q in bbox)-min(q.GetTop() for q in bbox))
assert abs(w-1.4)<1e-6 and abs(h-.9)<1e-6
# Verify each substituted footprint in the review PCB, including staged parts.
board=p.LoadBoard(str(out/'joint-placement/joint-xy-review.kicad_pcb'))
for fp in board.GetFootprints():
 ref=fp.GetReference()
 if ref not in selected:continue
 assert fp.GetFieldText('MPN')==selected[ref]['mpn']
 assert str(fp.GetFPID().GetLibItemName())=='Panasonic_ERJ1RH_0201'
 qs=list(fp.Pads());assert len(qs)==2
 dx=p.ToMM(qs[0].GetPosition().x-qs[1].GetPosition().x);dy=p.ToMM(qs[0].GetPosition().y-qs[1].GetPosition().y)
 assert abs(math.hypot(dx,dy)-.6)<1e-6
baseline=json.loads((root/'hardware/v10/research/joint-placement/joint-xy.json').read_text())
compact=json.loads((out/'joint-placement/joint-xy.json').read_text())
saving=baseline['area_screen']['movable_required_mm2']-compact['area_screen']['movable_required_mm2']
result=dict(passed=True,selected_resistors=63,verified_manufacturer_SKUs=10,excluded_resistors=37,manufacturer_copper_gap_mm=a,manufacturer_outer_span_mm=b,pad_width_mm=c,courtyard_bbox_mm=[w,h],worst_DC_mW=max(a['worst_DC_power_mW'] for a in selected.values()),derated_rating_mW=round(allowed*1000,6),all_pin_nets_unchanged=True,PCB_MPN_fields_checked=63,joint_model_area_saving_mm2=round(saving,4),physical_test=False,full_fit_proven=False,active_board_changed=False)
(out/'qualification-check.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
