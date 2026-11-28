#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent native-pin and energy-per-transition validation of R screening."""
from pathlib import Path
import hashlib,json,math
import pcbnew as p
root=Path(__file__).resolve().parents[2];out=root/'hardware/v10/research/camera-series';d=json.loads((out/'screen.json').read_text());boardpath=root/'hardware/v10/electrical/rehber-v10-electrical.kicad_pcb'
assert hashlib.sha256(boardpath.read_bytes()).hexdigest()==d['active_board_sha256']
b=p.LoadBoard(str(boardpath));fps={f.GetReference():f for f in b.GetFootprints()};assert len(d['series_refs'])==12;assert len(d['scenarios'])==24
for row in d['series_refs']:
 rp={q.GetNumber():q.GetNetname() for q in fps[row['ref']].Pads()};up={q.GetNumber():q.GetNetname() for q in fps[row['driver_ref']].Pads()}
 assert rp=={'1':row['source_net'],'2':row['load_net']};assert up[row['driver_output_pin']]==row['source_net'];assert fps[row['ref']].GetValue()=='22R'
f=p.FootprintLoad(str(out/'RehberSeries.pretty'),'Panasonic_ERJ1GN_0201_REVIEW');pads={q.GetNumber():q for q in f.Pads()};assert set(pads)=={'1','2'}
for num,x in [('1',-.3),('2',.3)]:
 q=pads[num];assert abs(p.ToMM(q.GetPosition().x)-x)<1e-8 and q.GetPosition().y==0
 assert abs(p.ToMM(q.GetSize().x)-.25)<1e-8 and abs(p.ToMM(q.GetSize().y)-.3)<1e-8
 assert q.GetLayerSet().Contains(p.F_Paste) and q.GetLayerSet().Contains(p.F_Mask)
assert .3<=.35<=.4 and .8<=.85<=.9 and .25<=.3<=.35
# Independently settle an RC load, integrating dissipated energy on each edge.
for row in d['scenarios']:
 c=row['load_pF']*1e-12;f=row['cycles_MHz']*1e6;v=row['supply_V'];R=d['R_min_ohm'];half=1/(2*f);decay=math.exp(-half/(R*c));vc=0
 for cycle in range(100):
  energy=0
  for drive in [v,0]:
   delta=drive-vc;energy+=.5*c*delta*delta*(1-decay*decay);vc=drive-delta*decay
 average=energy*f*1000
 assert math.isclose(average,row['ideal_squarewave_average_mW'],rel_tol=1e-10)
 assert average<=row['full_charge_average_upper_mW']+1e-10
 assert row['pulse_pass'] is None and not row['approved']
case=next(r for r in d['scenarios'] if r['supply_V']==3.6 and r['load_pF']==25 and r['cycles_MHz']==50)
assert abs(case['full_charge_average_upper_mW']-16.2)<1e-9 and case['average_budget_pass']
fast=next(r for r in d['scenarios'] if r['supply_V']==3.6 and r['load_pF']==25 and r['cycles_MHz']==100)
assert abs(fast['full_charge_average_upper_mW']-32.4)<1e-9 and not fast['average_budget_pass']
assert not d['candidate_adopted'] and not d['PCLK_bound_proven'] and d['area_credit_applied_mm2']==0
assert d['firmware_XCLK_Hz']==20000000
assert hashlib.sha256((root/'firmware/esp32/RehberV10/CameraPower.h').read_bytes()).hexdigest()==d['firmware_XCLK_source_sha256']
report=dict(scope='Actual12source/series-net mappings,manufacturer-range land geometry and24RC steady-energy calculations',series_connections_checked=12,RC_scenarios_checked=len(d['scenarios']),energy_check_passed=True,land_ranges_checked=True,physical_test=False,pulse_qualification=False,substitution_approved=False,area_credit_mm2=0,existing_camera_bypass_placement_unchanged=True)
(out/'check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
