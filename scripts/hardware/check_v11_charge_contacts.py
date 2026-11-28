#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Read actual KiCad lands and check contact reach, tolerance and net preservation."""
from pathlib import Path
import hashlib,json,math
import pcbnew as p
root=Path(__file__).resolve().parents[2];out=root/'hardware/v10/research/charge-contacts'
m=json.loads((out/'manifest.json').read_text());active=root/'hardware/v10/electrical/rehber-v10-electrical.kicad_pcb'
assert hashlib.sha256(active.read_bytes()).hexdigest()==m['active_board_sha256']
a=p.LoadBoard(str(active));b=p.LoadBoard(str(out/'electrical-with-J1-review.kicad_pcb'));c=p.LoadBoard(str(out/'contact-coupon.kicad_pcb'))
af={f.GetReference():f for f in a.GetFootprints()};bf={f.GetReference():f for f in b.GetFootprints()}
assert set(bf)==set(af)|{'J1'}
netmap=lambda f: sorted((q.GetNumber(),q.GetNetname()) for q in f.Pads())
for ref,f in af.items():
 g=bf[ref];assert netmap(f)==netmap(g) and f.GetPosition()==g.GetPosition() and f.GetOrientationDegrees()==g.GetOrientationDegrees() and f.GetLayer()==g.GetLayer(),ref
assert len(list(a.GetTracks()))==len(list(b.GetTracks())) and len(list(a.Zones()))==len(list(b.Zones()))
for board in (b,c):
 f=next(f for f in board.GetFootprints() if f.GetReference()=='J1');pads=list(f.Pads());assert f.GetLayer()==p.B_Cu and len(pads)==2
 assert set(netmap(f))=={('1','CHARGE_5V'),('2','GND')}
 for q in pads:
  assert q.GetShape()==p.PAD_SHAPE_CIRCLE and abs(p.ToMM(q.GetSize().x)-2.2)<1e-6 and q.GetSize().x==q.GetSize().y
  assert q.GetLayerSet().Contains(p.B_Cu) and q.GetLayerSet().Contains(p.B_Mask)
  assert not q.GetLayerSet().Contains(p.B_Paste) and not q.GetLayerSet().Contains(p.F_Paste)
 assert abs(math.hypot(p.ToMM(pads[0].GetPosition().x-pads[1].GetPosition().x),p.ToMM(pads[0].GetPosition().y-pads[1].GetPosition().y))-3.2)<1e-6
 court=[s.GetBoundingBox() for s in f.GraphicalItems() if s.GetLayer()==p.B_CrtYd];assert len(court)==1
 assert abs(p.ToMM(court[0].GetWidth())-7)<1e-6 and abs(p.ToMM(court[0].GetHeight())-4)<1e-6
pr=m['probe'];v=m['assumptions'];working_projection=pr['free_projection_mm']-pr['nominal_compression_mm']
tip_radius_max=(pr['head_diameter_mm']+pr['head_diameter_tolerance_mm'])/2
pad_margin=m['pad_diameter_mm']/2-v['pad_radius_loss_mm']-tip_radius_max-v['radial_alignment_budget_mm']
hole_margin=m['case_hole_diameter_mm']/2-v['case_hole_radius_loss_mm']-tip_radius_max-v['radial_alignment_budget_mm']
compression_error=pr['projection_tolerance_mm']+v['board_z_tolerance_mm']+v['fixture_stop_tolerance_mm']
low=pr['nominal_compression_mm']-compression_error;high=pr['nominal_compression_mm']+compression_error
assert 0<low<high<pr['travel_mm']-pr['travel_tolerance_mm'] and pad_margin>0 and hole_margin>0
pair_R=2*pr['contact_resistance_max_ohm'];I=v['charger_input_limit_max_A']
result=dict(preserved_existing_footprints=len(af),review_footprints=len(bf),new_pad_nets_checked=True,no_solder_paste=True,wearable_location_approved=False,
 active_board_unchanged=True,contact_radial_margin_mm=round(pad_margin,6),case_hole_radial_margin_mm=round(hole_margin,6),nominal_sleeve_mouth_z_mm=round(m['pad_z_mm']-working_projection,6),
 compression_range_mm=[round(low,6),round(high,6)],travel_margin_at_max_compression_mm=round(pr['travel_mm']-pr['travel_tolerance_mm']-high,6),
 pair_nominal_force_N=2*pr['force_N'],pair_force_upper_at_catalog_workpoint_N=round(2*(pr['force_N']+pr['force_tolerance_N']),6),
 pair_resistance_limit_at_catalog_workpoint_ohm=pair_R,pair_drop_at_input_limit_V=round(I*pair_R,6),pair_heat_at_input_limit_W=round(I*I*pair_R,6),
 J1_face_area_increase_vs_previous_placeholder_mm2=4,complete_mounting_area_known=False,contact_resistance_over_tolerance_range_qualified=False,
 statement='Geometric reach screen only. Force/resistance numbers apply at manufacturer 2/3-travel point, not guaranteed across our tolerance range. Upper PCB restraint, fixture key and sealing unresolved.',
 physical_test=False,full_fit_proven=False)
(out/'check.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
