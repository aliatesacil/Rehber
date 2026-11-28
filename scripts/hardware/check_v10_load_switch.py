#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Audit local TPS22992 copper/packaging without claiming switched modem power."""
from pathlib import Path
import json
import pcbnew as p

root = Path(__file__).resolve().parents[2]
out = root / 'hardware/v10/electrical'
b = p.LoadBoard(str(out / 'rehber-v10-electrical.kicad_pcb'))
b.BuildConnectivity()
conn = b.GetConnectivity()
fps = {f.GetReference(): f for f in b.GetFootprints()}
parts = {a['ref']: a for a in json.loads((out / 'design.json').read_text())}
mm = lambda v: p.ToMM(v)

def pad(ref, pin):
    return next(a for a in fps[ref].Pads() if a.GetNumber() == str(pin))

def connected(ref, pin):
    todo, seen, result = [pad(ref, pin)], set(), set()
    while todo:
        a = todo.pop()
        uid = a.m_Uuid.AsString()
        if uid in seen:
            continue
        seen.add(uid)
        assert a.GetNetname() == pad(ref, pin).GetNetname()
        if isinstance(a, p.PAD):
            result.add((a.GetParentFootprint().GetReference(), a.GetNumber()))
        todo.extend(conn.GetConnectedPads(a))
        todo.extend(conn.GetConnectedTracks(a))
    return result

# TI SLVSFT0A pin table: VBIAS and VIN both follow the converter output.
for n, net in {1:'PRE_3V8',2:'PRE_3V8',3:'LTE_PG',4:'GND',5:'LTE_QOD',
               6:'LTE_3V8',7:'LTE_CT',8:'LTE_CONNECT'}.items():
    assert pad('U3', n).GetNetname() == net
assert {('U2','E2'),('U2','E3'),('C9','1'),('C10','1'),('C11','1'),
        ('C13','1'),('U3','1'),('U3','2')} <= connected('U3', 2)
assert ('U4','8') in connected('R13', 2)
for n, ref, rpin in [(3,'R13',1),(5,'R11',1),(6,'R11',2),(7,'C14',1),(8,'R12',1)]:
    expected = {('U3',str(n)),(ref,str(rpin))}
    if n == 3: expected.add(('U201','37'))
    if n == 8: expected.add(('U201','48'))
    if n == 6: expected.update({('C15','1'),('C16','1'),('C17','1'),('C18','1'),('C601','1'),('C602','1'),('C603','1'),('U601','42'),('U601','43'),('R19','1')})
    assert connected('U3', n) == expected
assert connected('U201',48) == {('U201','48'),('U3','8'),('R12','1')}
assert connected('U201',37) == {('U201','37'),('U3','3'),('R13','1')}
control_routes = {}
for net,inner in [('LTE_CONNECT',p.In1_Cu),('LTE_PG',p.In3_Cu)]:
    tracks=[t for t in b.GetTracks() if t.GetNetname()==net]
    vias=[t for t in tracks if isinstance(t,p.PCB_VIA)]
    segments=[t for t in tracks if not isinstance(t,p.PCB_VIA)]
    assert len(vias)==2
    assert {t.GetLayer() for t in segments} == {p.B_Cu,inner}
    assert all(abs(mm(t.GetWidth())-.15)<1e-6 for t in segments)
    control_routes[net]=dict(length_mm=round(sum(mm(t.GetLength()) for t in segments),3),vias=len(vias),inner_layer=b.GetLayerName(inner),width_mm=.15)
for ref in ('C15','C16','C17'): assert parts[ref]['value']=='47uF 6.3V'
assert parts['C18']['value']=='100nF 10V'
assert parts['C601']['value']=='100nF 10V'
assert parts['C602']['value']=='33pF C0G'
assert parts['C603']['value']=='10pF C0G'
power_tracks=[t for t in b.GetTracks() if t.GetNetname()=='LTE_3V8']
power_vias=[t for t in power_tracks if isinstance(t,p.PCB_VIA)]
power_segments=[t for t in power_tracks if not isinstance(t,p.PCB_VIA)]
assert len(power_vias)==4
assert all(abs(mm(v.GetWidth(p.F_Cu))-.5)<1e-6 and abs(mm(v.GetDrillValue())-.3)<1e-6 for v in power_vias)
assert {t.GetLayer() for t in power_segments}=={p.B_Cu,p.In2_Cu,p.In3_Cu,p.F_Cu}
wide=[t for t in power_segments if abs(mm(t.GetWidth())-2.0)<1e-6]
assert len(wide)==3 and all(t.GetLayer()==p.In2_Cu for t in wide)
def ends(t):return tuple(sorted((tuple(round(mm(v),3) for v in (t.GetStart().x,t.GetStart().y)),tuple(round(mm(v),3) for v in (t.GetEnd().x,t.GetEnd().y)))))
expected={tuple(sorted(pair)) for pair in [((131.2,120.0),(131.2,116.3)),((131.2,116.3),(125.5,116.3)),((125.5,116.3),(125.5,114.1))]}
assert {ends(t) for t in wide}==expected
wide_ids={t.m_Uuid.AsString() for t in wide}
for position in [(131.2,120.8),(124.8,113.65),(124.8,114.35)]:
 v=next(v for v in power_vias if abs(mm(v.GetPosition().x)-position[0])<1e-5 and abs(mm(v.GetPosition().y)-position[1])<1e-5)
 assert any(t.m_Uuid.AsString() in wide_ids for t in conn.GetConnectedTracks(v)), ('via not directly touching wide corridor',position)
power_geometry=dict(total_segment_length_mm=round(sum(mm(t.GetLength()) for t in power_segments),3),
                    widths_mm=sorted({round(mm(t.GetWidth()),3) for t in power_segments}),
                    through_vias=4,includes_low_current_ADC_sense_branch=True,current_rating_verified=False,transient_droop_measured=False,
                    manufacturer_VBAT_width_guidance_mm=2.0,VBAT_width_guidance_met=False,
                    main_corridor_width_mm=2.0,main_corridor_length_mm=round(sum(mm(t.GetLength()) for t in wide),3),
                    main_corridor_directly_touches_source_and_modem_vias=True,
                    source='https://quectel.com/content/uploads/2024/04/Quectel_EG800Q_Series_Hardware_Design_V1.1.pdf',
                    source_section='3.4.3, printed page27',requires_remaining_fanout_and_via_qualification=True)
assert parts['C13']['value'] == '1uF 10V'
assert parts['C14']['value'] == '4.7nF 50V C0G'
assert parts['R11']['value'] == '100R'
assert parts['R12']['value'] == '100k'
assert parts['R13']['value'] == '10k'
assert not json.loads((out / 'reports/drc.json').read_text())['violations']
ground = json.loads((out / 'reports/ground.json').read_text())
checked = {(a['ref'],a['pin']) for a in ground['connected_ground_pads']}
assert {('U3','4'),('C13','2'),('C14','2'),('R12','2'),('C15','2'),('C16','2'),('C17','2'),('C18','2'),('C601','2'),('C602','2'),('C603','2'),('U601','40'),('U601','41')} <= checked

modem_ground_pins=[1,10,27,34,36,37,40,41,45,46,47,48,70,71,72,73,88,89,90,91,92,93,94,95]
assert {('U601',str(n)) for n in modem_ground_pins} <= checked

for rev in ('v10','v11'):
    d = json.loads((root / f'mechanical/{rev}/interface.json').read_text())
    bodies = {a['ref']:a for a in d['items']}
    assert 'PWR' not in bodies
    for ref in ('U3','C13','C14','R11','R12','R13','C15','C16','C17','C18','C601','C602','C603'):
        a = bodies[('LTE_' if ref in ('C15','C16','C17','C18','C601','C602','C603') else 'LOAD_') + ref]
        x,y,z = a['origin']; sx,sy,sz = a['size']
        xy = fps[ref].GetPosition()
        assert fps[ref].GetLayer() == p.B_Cu
        assert abs(x+sx/2+100-mm(xy.x)) < 1e-5
        assert abs(y+sy/2+100-mm(xy.y)) < 1e-5
        assert z >= 1.2 and abs(z+sz-2.6) < 1e-5
    assert bodies['LOAD_U3']['size'] == [1.35,1.6,1.0]

report = dict(passed=True, scope='Load-switch local/input and MCU control copper, nominal envelopes only',
              input_from_converter_connected=True, VBIAS_follows_VIN=True,
              PG_pullup_to_3V3_connected=True, enable_pulldown_ohm=100000,
              local_input_nominal_uF=1, CT_nominal_nF=4.7, CT_rating_V=50,
              discharge_resistor_ohm=100, ground_pads_verified=35,
              local_control_and_discharge_connected=True,
              MCU_enable_connected=True, MCU_PG_connected=True, control_routes=control_routes,
              modem_output_connected=True, output_storage_placed=True,
              connected_storage_nominal_uF=141.1, power_geometry=power_geometry, modem_ground_pads_connected=modem_ground_pins,
              bypass_C601_C602_C603_connected=True,
              modem_bypass_and_ground_copper_connected=True,
              modem_RF_ground_qualified=False,
              effective_capacitance_verified=False, physical_reset_isolation_verified=False,
              physical_slew_discharge_and_temperature_verified=False,
              full_fit=False, complete_product=False,
              source='https://www.ti.com/lit/ds/symlink/tps22992.pdf',
              source_revision='SLVSFT0A; section11 nominal1uF guidance and RXP0008A max0.8mm height',
              limitations=['C13/C15-C18 effective capacitance and exact SKU unqualified',
                           'Bulk CAD height1.4mm uses full lower clearance including assumed solder; tolerance not qualified',
                           'R11 pulse rating depends on all modem capacitance, still unqualified',
                           'C14 ramp at3.8V VBIAS and MCU reset/default-off must be measured',
                           'Modem RF return impedance, ADC and transient checks remain incomplete',
                           'Main corridor2mm; narrower IC and module fanouts remain below2mm and are not qualified exceptions',
                           'Long PRE/switched feed and single input/output transition vias require transient/current/thermal review'])
(out / 'reports/load-switch-layout.json').write_text(json.dumps(report, indent=2)+'\n')
print(json.dumps(report, indent=2))
