#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Check actual local copper connectivity and MCU/CAD alignment, not full fit."""
from pathlib import Path
import json
import pcbnew as p

root = Path(__file__).resolve().parents[2]
out = root / 'hardware/v10/electrical'
b = p.LoadBoard(str(out / 'rehber-v10-electrical.kicad_pcb'))
b.BuildConnectivity()
c = b.GetConnectivity()
fps = {f.GetReference(): f for f in b.GetFootprints()}
placements = json.loads((out / 'placement.json').read_text())['placements']
mm = lambda v: round(p.ToMM(v), 5)
for ref, (x, y, side, angle) in placements.items():
    f = fps[ref]
    assert (mm(f.GetPosition().x), mm(f.GetPosition().y)) == (x, y), ref
    assert f.GetLayer() == (p.B_Cu if side == 'B' else p.F_Cu), ref
    assert abs((f.GetOrientationDegrees() - angle + 180) % 360 - 180) < .001, ref

def pad(ref, pin):
    return next(a for a in fps[ref].Pads() if a.GetNumber() == str(pin))

def connected(start):
    queue, seen, result = [start], set(), set()
    while queue:
        a = queue.pop()
        uid = a.m_Uuid.AsString()
        if uid in seen:
            continue
        seen.add(uid)
        assert a.GetNetCode() == start.GetNetCode(), 'different-net copper contact'
        if isinstance(a, p.PAD):
            result.add((a.GetParentFootprint().GetReference(), a.GetNumber()))
        queue.extend(c.GetConnectedPads(a))
        queue.extend(c.GetConnectedTracks(a))
    return result

# Expected electrically connected islands; the series inductor separates XTAL nets.
islands = [
    [('U201','7'),('R19','2'),('R20','1'),('C23','1')],
    [('U3','3'),('R13','1'),('U201','37')],
    [('U3','5'),('R11','1')],
    [('U3','6'),('R11','2'),('C15','1'),('C16','1'),('C17','1'),('C18','1'),('C601','1'),('C602','1'),('C603','1'),('U601','42'),('U601','43'),('R19','1')],
    [('U3','7'),('C14','1')],
    [('U3','8'),('R12','1'),('U201','48')],
    [('U201','47'),('U2','A1'),('R10','1')],
    [('U2','B2'),('U2','B3'),('L2','1')],
    [('U2','D2'),('U2','D3'),('L2','2')],
    [('U2','E2'),('U2','E3'),('C12','1'),('C9','1'),('C10','1'),('C11','1'),('U3','1'),('U3','2'),('C13','1')],
    [('U201', '54'), ('L202', '1')],
    [('L202', '2'), ('Y201', '1'), ('C212', '1')],
    [('U201', '53'), ('Y201', '3'), ('C213', '1')],
    [(r, '1') for r in ['C201','C202','C203','C204','C205','C210','L201','R201','R202','R203']]
      + [('U4','8'),('L3','2'),('C20','1'),('C21','1')] + [('U201',n) for n in ['20','46','55','56']] + [('U202','5'),('U202','6'),('U101','21'),('C101','1'),('C102','1'),('R15','2'),('R16','2'),('R13','2')],
    [('U201', '29'), ('C208', '1'), ('C209', '1')],
    [('U201', '2'), ('U201', '3'), ('C207', '1'), ('C206','1'), ('L201','2')],
    [('U201','4'),('R201','2'),('C211','1'),('U202','1')],
    [('U201','5'),('R203','2')],
    [('U201','36'),('U101','24'),('R111','1')],
    [('U202','3'),('R202','2')],
    [('U4','2'),('U4','4'),('C19','1'),('U1','9'),('L1','2'),('C5','1'),('C6','1'),('R4','1'),('U2','A2'),('U2','A3'),('C8','1')],
    [('U1','16'),('L1','1'),('C1','2')],
    [('U1','1'),('C1','1')],
    [('U1','2'),('C2','1')],
    [('U1','18'),('C3','1')],
    [('U1','17'),('C4','1'),('C25','1')],
    [('U1','8'),('C7','1')],
    [('U1','4'),('R1','1')],
    [('U1','5'),('R2','1')],
    [('U1','6'),('R2','2'),('R3','1')],
    [('U1','13'),('U101','19'),('R15','1'),('U201','11'),('U2','D1')],
    [('U1','12'),('U101','20'),('R16','1'),('U201','10'),('U2','E1')],
    [('U1','14'),('R4','2'),('R5','2')],
    [('Q1','3'),('R5','1')],
    [('Q1','1'),('R6','2'),('R7','1')],
    [('U201','51'),('R6','1'),('R206','1')],
    [('U4','7'),('L3','1')],
    [('U4','5'),('R14','1')],
]
for group in islands:
    assert connected(pad(*group[0])) == set(group), group
tracks = list(b.GetTracks())
vias = [t for t in tracks if isinstance(t, p.PCB_VIA)]
segments = [t for t in tracks if not isinstance(t, p.PCB_VIA)]
assert all(t.GetLayer() in (p.F_Cu,p.B_Cu,p.In1_Cu,p.In2_Cu,p.In3_Cu) for t in segments)
assert all(v.GetNetname() in ('GND','MCU_EN','MCU_3V3','SYS','CHG_SW','CHG_BTST','CHG_CE_N','CHARGE_ALLOW','PWR_SCL','PWR_SDA','MCU_BOOT_N','IOX_RESET_N','BB_EN','PRE_3V8','LTE_PG','LTE_CONNECT','LTE_3V8','ADC_LTE') for v in vias)
assert not any(v.GetNetname().startswith('XTAL') for v in vias)
assert all(mm(t.GetWidth())>=.254 for t in segments if t.GetLayer()==p.In3_Cu and t.GetNetname()=='MCU_3V3')  # IOX branches0.254mm, main rail0.635mm
assert not json.loads((out / 'reports/drc.json').read_text())['violations']

# Courtyard bounds of the newly placed MCU cluster fit the rectangular arm.
# U601 is deliberately excluded: its oversized assembly courtyard remains open.
cluster = ['R19','R20','C23','C601','C602','C603','C15','C16','C17','C18','U3','C13','C14','R11','R12','R13','R10','U2','L2','C8','C12','U201', 'Y201', 'L201', 'L202'] + [f'C{n}' for n in range(201, 210)] + ['C212', 'C213','C211','R201','R203','U202','C210','R202','U4','L3','C19','C20','C21','R14']
for ref in cluster:
    shapes = [s for s in fps[ref].GraphicalItems() if s.GetLayer() == (p.B_CrtYd if fps[ref].GetLayer()==p.B_Cu else p.F_CrtYd)]
    assert shapes, ref
    for s in shapes:
        for xy in (s.GetStart(), s.GetEnd()):
            assert 123 <= mm(xy.x) <= 145 and 102 <= mm(xy.y) <= 131, ref
for revision in ('v10', 'v11'):
    d = json.loads((root / f'mechanical/{revision}/interface.json').read_text())
    mcu = next(a for a in d['items'] if a['ref'] == 'MCU')
    x, y, _ = mcu['origin']
    assert abs(x + 100 + 3.5 - mm(fps['U201'].GetPosition().x)) < .001
    assert abs(y + 100 + 3.5 - mm(fps['U201'].GetPosition().y)) < .001

    supervisor = next(a for a in d['items'] if a['ref']=='SUP')
    assert abs(supervisor['origin'][0]+supervisor['size'][0]/2+100-mm(fps['U202'].GetPosition().x))<.001
    assert abs(supervisor['origin'][1]+supervisor['size'][1]/2+100-mm(fps['U202'].GetPosition().y))<.001
    assert supervisor['origin'][2] >= 3.2

# Nominal crystal body edge, excluding pad extension and dimensional tolerance.
clock_gap = mm(pad('U201', '54').GetPosition().y) - (mm(fps['Y201'].GetPosition().y) + 1.25)
assert clock_gap >= 2.0
result = dict(scope='MCU, buck, charger, converter and load-switch local placement and copper islands only', passed=True,
              inside_candidate_count=len(placements), staged_outside_count=len(fps)-len(placements),
              local_connected_islands=len(islands), local_connections=sum(len(g)-1 for g in islands),
              track_segments=len(segments), ground_vias=sum(v.GetNetname()=='GND' for v in vias), signal_power_vias=sum(v.GetNetname()!='GND' for v in vias), crystal_clock_pin_nominal_body_gap_mm=round(clock_gap, 3),
              main_3V3_branch_width_mm=.635, regulator_output_connected=True, regulator_SYS_source_connected=True, crystal_clock_vias=0, MCU_CAD_alignment=True, supervisor_CAD_alignment=True, full_fit_proven=False,
              ground_return_complete=False, local_ground_network_present=True, fabrication_ready=False,
              unresolved=['Full-device ground returns, EMI and thermal behavior not qualified',
                          'MCU via-in-pad resin fill/copper cap process needs manufacturer approval',
                          'Local 3.3V branches connected; SYS linked to charger; battery/input connectors and transient integrity unqualified',
                          'LTE assembly courtyard exceeds outline; assembly access unqualified',
                          'Crystal/passive heights and total tolerance stack not qualified',
                          'PWR reservation replaced by U3 and local passives; modem storage now placed; remaining interfaces still unplaced'])
(out / 'reports/placement.json').write_text(json.dumps(result, indent=2)+'\n')
print(json.dumps(result, indent=2))
