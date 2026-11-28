#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Check actual LTE sense copper and nominal RC math, not ADC accuracy."""
from pathlib import Path
import json, math, re
import pcbnew as p

root = Path(__file__).resolve().parents[2]
out = root / 'hardware/v10/electrical'
b = p.LoadBoard(str(out / 'rehber-v10-electrical.kicad_pcb'))
b.BuildConnectivity()
c = b.GetConnectivity()
fps = {f.GetReference(): f for f in b.GetFootprints()}
parts = {a['ref']: a for a in json.loads((out / 'design.json').read_text())}
placements = json.loads((out / 'placement.json').read_text())['placements']
mm = p.ToMM

def pad(ref, n):
    return next(a for a in fps[ref].Pads() if a.GetNumber() == str(n))

def connected(start):
    todo, seen, pads = [start], set(), set()
    while todo:
        a = todo.pop()
        uid = a.m_Uuid.AsString()
        if uid in seen:
            continue
        seen.add(uid)
        assert a.GetNetname() == start.GetNetname()
        if isinstance(a, p.PAD):
            pads.add((a.GetParentFootprint().GetReference(), a.GetNumber()))
        todo.extend(c.GetConnectedPads(a))
        todo.extend(c.GetConnectedTracks(a))
    return pads

assert parts['R19']['pins'] == {'1': 'LTE_3V8', '2': 'ADC_LTE'}
assert parts['R20']['pins'] == {'1': 'ADC_LTE', '2': 'GND'}
assert parts['C23']['pins'] == {'1': 'ADC_LTE', '2': 'GND'}
assert parts['R19']['value'] == parts['R20']['value'] == '47k 1%'
assert parts['C23']['value'] == '100nF 10V'
assert connected(pad('U201', 7)) == {('U201','7'),('R19','2'),('R20','1'),('C23','1')}
assert {('U3','6'),('U601','42'),('U601','43')} <= connected(pad('R19', 1))
assert re.search(r'ADC_LTE\s*=\s*2\s*;', (root/'firmware/esp32/RehberV10/BoardPins.h').read_text())
ground = json.loads((out/'reports/ground.json').read_text())
assert ground['passed']
assert {('R20','2'),('C23','2')} <= {(a['ref'],a['pin']) for a in ground['connected_ground_pads']}
assert not json.loads((out/'reports/drc.json').read_text())['violations']

segments = [t for t in b.GetTracks() if not isinstance(t,p.PCB_VIA) and t.GetNetname()=='ADC_LTE']
vias = [t for t in b.GetTracks() if isinstance(t,p.PCB_VIA) and t.GetNetname()=='ADC_LTE']
assert len(vias)==3 and all(abs(mm(t.GetWidth())-.15)<1e-6 for t in segments)
assert {t.GetLayer() for t in segments} == {p.F_Cu,p.B_Cu,p.In1_Cu,p.In2_Cu}
for v in vias:
    assert abs(mm(v.GetWidth(p.F_Cu))-.5)<1e-6 and abs(mm(v.GetDrillValue())-.3)<1e-6
for rev in ('v10','v11'):
    items = {a['ref']:a for a in json.loads((root/f'mechanical/{rev}/interface.json').read_text())['items']}
    for ref in ('R19','R20','C23'):
        a=items['ADC_'+ref]; x,y,z=a['origin']; sx,sy,sz=a['size']
        assert fps[ref].GetLayer()==p.F_Cu and z==3.2
        assert abs(x+sx/2+100-mm(fps[ref].GetPosition().x))<1e-5
        assert abs(y+sy/2+100-mm(fps[ref].GetPosition().y))<1e-5
        assert sz == (1.0 if ref=='C23' else .6)

# These are ideal circuit calculations, not measured ADC/filter limits.
resistance=47000.0; capacitance=100e-9
tau=resistance/2*capacitance
ratio_min=.99/(1.01+.99); ratio_max=1.01/(.99+1.01)
report=dict(passed=True,scope='ADC_LTE copper continuity and provisional envelope/ideal RC only',
            placed_parts=['R19','R20','C23'], MCU_package_pin=7, MCU_GPIO=2,
            analog_track_length_mm=round(sum(mm(t.GetLength()) for t in segments),3),
            analog_track_width_mm=.15, analog_vias=len(vias),
            rail_pickup='LTE_OUT_A / switched LTE_3V8; sense branch only, not modem load current',
            nominal_divider_ratio=.5, resistor_only_ratio_range=[ratio_min,ratio_max],
            nominal_RC_time_constant_ms=round(tau*1000,3),
            nominal_1percent_settling_ms=round(-math.log(.01)*tau*1000,3),
            nominal_DC_current_at3p8V_uA=round(3.8/(2*resistance)*1e6,3),
            nominal_ADC_input_at3p8V_V=1.9,
            remaining_unplaced_ADC_parts=[r for r in ('R17','R18','C22','R21','R22','C24') if r not in placements],
            physical_ADC_calibration=False, switching_noise_qualified=False,
            power_off_backfeed_qualified=False, capacitor_SKU_qualified=False,
            complete_three_channel_monitor=False, complete_product=False,
            limitations=['RC and divider calculations exclude capacitor tolerance/DC bias, ADC loading, leakage and temperature',
                         'Filter is separated from the MCU by routed copper; noise pickup and acquisition accuracy require review and measurement',
                         'Analog route shares the compact power region; continuity/DRC do not prove measurement quality',
                         'Both remaining ADC channels, exact resistor/capacitor ordering codes and physical startup behavior are unfinished'])
(out/'reports/adc-layout.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
