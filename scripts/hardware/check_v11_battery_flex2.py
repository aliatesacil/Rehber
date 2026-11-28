#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native readback and dimensional screen of the separate battery flex study."""
from pathlib import Path
import hashlib,json,math
import pcbnew as p
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/battery-flex-2layer'
d=json.loads((O/'design.json').read_text());c=d['circuit'];f=d['formed'];a=d['project_assumptions']
b=p.LoadBoard(str(O/'battery-flex-study.kicad_pcb'))
drc=json.loads((O/'reports/drc.json').read_text())
assert not drc['violations'] and not drc['unconnected_items']
assert b.GetCopperLayerCount()==2 and abs(p.ToMM(b.GetDesignSettings().GetBoardThickness())-.2)<1e-6
assert len(b.GetFootprints())==2 and len(b.Zones())==4
for fp in b.GetFootprints():
 assert fp.GetReference() in c['contacts']
 assert fp.GetPadCount()==3
 for pad in fp.Pads():
  pin=pad.GetNumber();assert pad.GetNetname()==c['pinout'][pin]
  assert pad.IsOnLayer(p.B_Cu) and pad.IsOnLayer(p.B_Mask)
  assert not pad.IsOnLayer(p.F_Cu) and not pad.IsOnLayer(p.B_Paste)
  x,y=c['contacts'][fp.GetReference()][pin]
  assert abs(p.ToMM(pad.GetPosition().x)-100-x)<1e-6
  assert abs(p.ToMM(pad.GetPosition().y)-100-y)<1e-6
  assert x+1<=6 or x-1>=c['native_flat_length_mm']-6
vias=[v for v in b.GetTracks() if isinstance(v,p.PCB_VIA)]
assert len(vias)==12
for v in vias:
 x=p.ToMM(v.GetPosition().x)-100
 assert x+.25<=6 or x-.25>=c['native_flat_length_mm']-6
 assert v.GetNetname()=='BAT_PACK' and v.IsTented(p.F_Cu) and v.IsTented(p.B_Cu)
 assert abs(p.ToMM(v.GetDrill())-.2)<1e-6
tracks=[v for v in b.GetTracks() if not isinstance(v,p.PCB_VIA)]
assert len(tracks)==1 and tracks[0].GetNetname()=='BAT_NTC'
assert abs(p.ToMM(tracks[0].GetWidth())-.3)<1e-6
lap=p.FootprintLoad(str(O/'RehberBatteryFlex.pretty'),'BatteryFlex_Lap_3Net_REVIEW')
assert lap and lap.GetPadCount()==3
for q in lap.Pads():
 assert q.IsOnLayer(p.F_Cu) and q.IsOnLayer(p.F_Mask) and not q.IsOnLayer(p.F_Paste)
 # Facing surfaces are viewed in the same board coordinates, not mirrored pin numbers.
 x,y=c['contacts']['J_MAIN'][q.GetNumber()]
 assert abs(p.ToMM(q.GetPosition().x)-(x-(c['native_flat_length_mm']-5.5)))<1e-6
 assert abs(p.ToMM(q.GetPosition().y)-y)<1e-6
t=a['screened_maximum_thickness_mm'];r=f['centerline_radius_mm']
assert f['inside_radius_mm']>=12*t
assert abs(2*r*(1-math.cos(f['angle_each_rad']))-5)<1e-8
assert abs(2*r*math.sin(f['angle_each_rad'])-f['horizontal_bend_run_mm'])<1e-8
assert abs(c['native_flat_length_mm']-(12+f['developed_bend_length_mm']))<1e-6
web=(1.825-.2-.025)-(-.3+1.65+.025)
assert web>=8*.0254
required=a['flex_width_mm']+2*(a['placement_tolerance_each_axis_mm']+a['outline_width_tolerance_each_edge_mm'])
gap=25.975-21.125
assert required>gap  # Must not accidentally promote nominal fit to toleranced fit.
baseline={'hardware/v10/electrical/rehber-v10-electrical.kicad_pcb':'fdd5f4afc81329ca4d9bbb750a959f8e02075012c02f7e700ddc1b595535e3fe','hardware/v10/research/pico1-candidate/joint-placement/rehber-pico1-placement.kicad_pcb':'e34ca11ab19b288d177555921d4fbea9db4b8443bf37ccecafa23ce3cbfb98cd'}
for path,digest in baseline.items():assert hashlib.sha256((R/path).read_bytes()).hexdigest()==digest
files=['battery-flex-study.kicad_pcb','battery-flex-study.kicad_pro','design.json','formed-flex-review.scad','RehberBatteryFlex.pretty/BatteryFlex_Lap_3Net_REVIEW.kicad_mod','reports/drc.json']
report=dict(native_readback_pass=True,DRC_violations=0,unconnected_items=0,three_original_nets_preserved=True,contacts=6,tented_flat_region_vias=12,no_vias_or_pads_in_bend=True,coverlay_contact_web_mm=web,screened_min_inside_bend_mm=12*t,chosen_inside_bend_mm=3,wire_5854_max_OD_mm=(.0445+.0045)*25.4,wire_5854_min_bend_at_max_OD_mm=10*(.0445+.0045)*25.4,nominal_width_reduction_percent=100*(1-4.6/8),required_toleranced_corridor_mm=required,existing_corridor_mm=gap,deficit_mm=required-gap,current_corridor_accepted=False,full_board_fit_proven=False,thermal_current_rating_proven=False,physical_test=False,baseline_SHA256=baseline,source_SHA256={n:hashlib.sha256((O/n).read_bytes()).hexdigest() for n in files})
(O/'reports/check.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if 'SHA256' not in k},indent=2))
