#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Audit TPS63811 local copper and catalog envelopes, not an operating supply."""
from pathlib import Path
import json
import pcbnew as p

root = Path(__file__).resolve().parents[2]
out = root / 'hardware/v10/electrical'
b = p.LoadBoard(str(out / 'rehber-v10-electrical.kicad_pcb'))
b.BuildConnectivity()
conn = b.GetConnectivity()
fps = {f.GetReference(): f for f in b.GetFootprints()}
mm = lambda v: round(p.ToMM(v), 6)

def pad(ref, pin):
    return next(a for a in fps[ref].Pads() if a.GetNumber() == pin)

def copper(start):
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
        todo.extend(conn.GetConnectedTracks(a))
        todo.extend(conn.GetConnectedPads(a))
    return pads

groups = [
    [('U2', 'A2'), ('U2', 'A3'), ('C8', '1')],
    [('U2', 'B2'), ('U2', 'B3'), ('L2', '1')],
    [('U2', 'D2'), ('U2', 'D3'), ('L2', '2')],
    [('U2', 'E2'), ('U2', 'E3'), ('C12', '1'),('C9','1'),('C10','1'),('C11','1'),('U3','1'),('U3','2'),('C13','1')],
]
for group in groups:
    assert (set(group) <= copper(pad(*group[0])) if group[0] == ('U2','A2') else copper(pad(*group[0])) == set(group)), group
for ref in ('U2', 'L2', 'C8', 'C12', 'R10'):
    assert fps[ref].GetLayer() == p.B_Cu
assert copper(pad('U2','A1')) == {('U2','A1'),('R10','1'),('U201','47')}
for pin, mcu in [('D1','11'),('E1','10')]:
    assert ('U201',mcu) in copper(pad('U2',pin))
assert sum(isinstance(t,p.PCB_VIA) and t.GetNetname()=='BB_EN' for t in b.GetTracks()) == 3
parts = {a['ref']:a for a in json.loads((out/'design.json').read_text())}
assert parts['R10']['value']=='100k' and parts['R10']['pins']=={'1':'BB_EN','2':'GND'}
placement = json.loads((out / 'placement.json').read_text())['placements']
assert 'U3' in placement
assert all(fps[r].GetLayer()==p.F_Cu for r in ('C9','C10','C11'))
assert ('U1','9') in copper(pad('U2','A2'))
assert sum(isinstance(t,p.PCB_VIA) and t.GetNetname()=='SYS' and 139<=mm(t.GetPosition().x)<=141 and 118<=mm(t.GetPosition().y)<=119 for t in b.GetTracks())==2

switching = {}
for net in ('BB_LX1', 'BB_LX2'):
    tracks = [t for t in b.GetTracks() if t.GetNetname() == net]
    assert tracks and all(not isinstance(t, p.PCB_VIA) and t.GetLayer() == p.B_Cu for t in tracks)
    widths = sorted({mm(t.GetWidth()) for t in tracks})
    assert widths == [.2, .635]
    neck = sum(mm(t.GetLength()) for t in tracks if mm(t.GetWidth()) == .2)
    assert neck <= .901, (net, neck)
    switching[net] = dict(total_track_length_mm=round(sum(mm(t.GetLength()) for t in tracks), 3),
                          narrow_total_length_mm=round(neck, 3), widths_mm=widths,
                          layers=['B.Cu'], vias=0)

zone = next(z for z in b.Zones() if z.GetZoneName() == 'CONVERTER_LOCAL_GND_DRAFT')
plane = next(z for z in b.Zones() if z.GetZoneName() == 'L5_GND_REFERENCE_DRAFT')
assert zone.IsFilled() and plane.IsFilled()
ground_pads = []
for ref in ('U2', 'C8', 'C12'):
    for a in fps[ref].Pads():
        if a.GetNetname() == 'GND':
            assert zone.HitTestFilledArea(p.B_Cu, a.GetPosition()), (ref, a.GetNumber())
            ground_pads.append([ref, a.GetNumber()])
assert len(ground_pads) == 6
# check_v10_ground.py independently merges all filled B.Cu polygons and proves
# that each resulting island has a plated via into the continuous L5 plane.
ground = json.loads((out / 'reports/ground.json').read_text())
assert ground['passed'] and ground['ground_vias'] == 68
assert not json.loads((out / 'reports/drc.json').read_text())['violations']

envelopes = {}
for revision in ('v10', 'v11'):
    d = json.loads((root / f'mechanical/{revision}/interface.json').read_text())
    items = {a['ref']: a for a in d['items']}
    for ref in ('U2', 'L2', 'C8', 'C12', 'R10','C9','C10','C11'):
        a = items['CONVERTER_' + ref]
        x, y, z = a['origin']
        sx, sy, sz = a['size']
        xy = fps[ref].GetPosition()
        assert abs(x + sx / 2 + 100 - mm(xy.x)) < 1e-5, ref
        assert abs(y + sy / 2 + 100 - mm(xy.y)) < 1e-5, ref
        assert (abs(z-3.2)<1e-5 if ref in ('C9','C10','C11') else abs(z+sz-d['board']['z'])<1e-5), ref
        assert z >= 1.2
    a=items['MCU_C203']
    xy=fps['C203'].GetPosition()
    assert abs(a['origin'][0]+a['size'][0]/2+100-mm(xy.x))<1e-5
    assert abs(a['origin'][1]+a['size'][1]/2+100-mm(xy.y))<1e-5
    assert items['CONVERTER_U2']['size'] == [1.374, 2.285, .825]
    assert items['CONVERTER_L2']['size'] == [4.3, 4.3, 1.4]
    assert items['BATCONN']['origin']==[36.0,22.05,3.2]
    assert all(items['CONVERTER_'+r]['origin'][0] >= 42.35 for r in ('C9','C10','C11'))
    envelopes[revision] = {ref: items['CONVERTER_' + ref] for ref in ('U2', 'L2', 'C8', 'C12', 'R10','C9','C10','C11')}

report = dict(passed=True, scope='Local power, MCU enable/pulldown, I2C copper and nominal body alignment only',
              switching_nets=switching, local_ground_pads=ground_pads, enable_pulldown_ohm=100000, physical_reset_default_off_verified=False,
              local_power_groups=groups, envelopes=envelopes,
              input_connected_to_charger=True, bulk_output_connected=True,
              enable_connected=True, I2C_connected=True, load_switch_connected=True, load_switch_input_connected=True, load_switch_local_network_connected=True,
              total_unconnected_ratsnest=conn.GetUnconnectedCount(False),
              nominal_output_bulk_schematic_uF=66, effective_output_capacitance_verified=False,
              output_bulk_trace_total_mm=round(sum(mm(t.GetLength()) for t in b.GetTracks() if not isinstance(t,p.PCB_VIA) and t.GetNetname()=='PRE_3V8'),3),
              physical_operation_verified=False, full_fit_proven=False,
              limitations=[
                  'U3 local network and input placed; MCU control and output-to-modem copper connected; 2mm main corridor added; modem ground continuity verified; narrow pin/via fanout and RF return qualification remain unfinished; physical operation unqualified',
                  'Output bulk capacitance is nominal66uF only; effective >=16uF is not verified',
                  'Right-strip bulk caps clear the current nominal FPC after BATCONN shift; connector footprint/assembly not yet qualified',
                  'Long output path and single0.5/0.3mm via at the converter require transient/current/thermal validation',
                  'C8/C9/C10/C11/C12 exact SKU, body maximum, voltage bias and effective capacitance remain open',
                  'U2 ground via overlaps BGA GND lands: resin filling/copper capping and stencil process require assembly approval',
                  '0.2mm ball escapes and 0.635mm switch traces require current/thermal validation',
                  'L2 uses the entire 1.4mm bottom allowance with assumed 0.2mm solder; no tolerance margin',
                  'Inductor saturation, converter efficiency, load transients and wrist temperatures unqualified',
                  'RF reservation retained, but ground under switch nodes and antenna coupling need EMC review',
              ])
(out / 'reports/converter-layout.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps({k: v for k, v in report.items() if k != 'envelopes'}, indent=2))
