#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Check battery polarity, manufacturer's lands and wire-dependent current budget."""
from pathlib import Path
import json
import pcbnew as p

root = Path(__file__).resolve().parents[2]
out = root / 'hardware/v10/electrical'
b = p.LoadBoard(str(out / 'rehber-v10-electrical.kicad_pcb'))
f = next(f for f in b.GetFootprints() if f.GetReference() == 'J2')
assert f.GetLayer() == p.F_Cu  # mated connector exceeds the 1.4mm bottom allowance
assert f.GetFPID().GetLibItemName() == 'Hirose_DF65_3P_1p7V_REVIEW'
mm = lambda v: round(p.ToMM(v), 5)
pads = {pad.GetNumber(): pad for pad in f.Pads() if pad.GetNumber()}
assert set(pads) == set('123')
for n, x, net in [('1', -1.7, 'BAT_PACK'), ('2', 0, 'GND'), ('3', 1.7, 'BAT_NTC')]:
    pad = pads[n]
    assert pad.GetNetname() == net
    assert tuple(mm(v) for v in pad.GetPosition() - f.GetPosition()) == (x, 0)
    assert tuple(mm(v) for v in pad.GetSize()) == (.6, 1)
    assert pad.GetShape() == p.PAD_SHAPE_RECT
anchors = [pad for pad in f.Pads() if not pad.GetNumber()]
assert len(anchors) == 2
assert sorted(tuple(mm(v) for v in pad.GetPosition() - f.GetPosition()) for pad in anchors) == [(-3.075, 5.05), (3.075, 5.05)]
for pad in anchors:
    assert not pad.GetNetname()
    assert tuple(mm(v) for v in pad.GetSize()) == (.7, 1.8)
for pad in f.Pads():
    assert pad.GetAttribute() == p.PAD_ATTRIB_SMD and pad.IsOnLayer(p.F_Paste)
power = json.loads((root / 'hardware/v10/power/reports/power-limits.json').read_text())
i = power['cell_current_estimate_A']
# This prevents a thinner-wire substitution being accepted just because the
# connector's headline says 4A. It is an arithmetic screen, not qualification.
assert 2.5 < i < 4
result = dict(passed=True, scope='J2 polarity/lands/import and catalog-current screening only',
    connector='DF65-3P-1.7V(21)', mate='DF65-3S-1.7C', contact='DF65-2428SCF',
    power_wire_AWG_required=24, current_rating_AWG24_A=4,
    rejected_AWG26_28_rating_A=2.5, estimated_cell_current_A=i,
    current_headroom_A=round(4-i, 3), current_headroom_fraction_of_rating=round((4-i)/4, 4),
    contact_pair_initial_10mOhm_each_drop_V=round(i*.020, 4),
    contact_pair_initial_dissipation_W=round(i*i*.020, 4),
    contact_pair_after_durability_20mOhm_each_drop_V=round(i*.040, 4),
    contact_pair_after_durability_dissipation_W=round(i*i*.040, 4),
    nominal_mated_height_mm=1.8, full_fit=False, thermal_qualified=False,
    wire_and_crimp_qualified=False, reference_PCB_thickness_mm=1, design_PCB_thickness_mm=.6)
(out / 'reports/battery-port.json').write_text(json.dumps(result, indent=2)+'\n')
print(json.dumps(result, indent=2))
