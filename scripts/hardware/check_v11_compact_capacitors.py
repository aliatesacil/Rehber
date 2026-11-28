#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Check candidate geometry and screening coverage, NOT circuit qualification."""
from pathlib import Path
import hashlib
import json
import math
import pcbnew as p

root=Path(__file__).resolve().parents[2]
out=root/'hardware/v10/research/compact-passives'
screen=json.loads((out/'capacitor-screen.json').read_text())
resistors=json.loads((out/'manifest.json').read_text())
design=root/'hardware/v10/electrical/design.json'
board=root/'hardware/v10/electrical/rehber-v10-electrical.kicad_pcb'
for path,key in [(design,'source_design_sha256'),(board,'source_board_sha256')]:
    assert hashlib.sha256(path.read_bytes()).hexdigest()==screen[key]==resistors[key]
parts={a['ref']:a for a in json.loads(design.read_text()) if a['ref'].startswith('C')}
rows={a['ref']:a for a in screen['applications']}
other={a['ref']:a for a in screen['other_capacitors']}
assert not rows.keys() & other.keys()
assert rows.keys() | other.keys() == parts.keys()
assert set(rows)=={k for k,v in parts.items() if v['value'].split()[0]=='100nF'}
for ref,row in rows.items():
    assert row['pins']==parts[ref]['pins'] and row['value']==parts[ref]['value']
    assert row['original_footprint']==parts[ref]['footprint']
    assert row['selected_mpn'] is None and not row['electrical_qualified']
assert {a['ref'] for a in screen['ADC_illustrations']}=={'C22','C23','C24'}
for a in screen['ADC_illustrations']:
    assert a['thevenin_ohm']==23500
    assert math.isclose(a['nominal_tau_ms'],2.35)
    assert math.isclose(a['nominal_pole_Hz'],67.72550769867887)
    assert not a['actual_rail_or_temperature_bound']
assert screen['capacitor_substitutions']==screen['credited_area_saving_mm2']==0
assert not screen['active_board_changed'] and not screen['full_fit_proven']

fp=p.FootprintLoad(str(out/'RehberCompact.pretty'),'TDK_C0603_0201_REVIEW')
pads={a.GetNumber():a for a in fp.Pads()}
assert set(pads)=={'1','2'}
for pad in pads.values():
    assert abs(p.ToMM(pad.GetPosition().y))<1e-6
    assert all(pad.IsOnLayer(layer) for layer in [p.F_Cu,p.F_Paste,p.F_Mask])
    assert abs(p.ToMM(pad.GetLocalSolderMaskMargin())-.025)<1e-6
gap=p.ToMM(pads['2'].GetBoundingBox().GetLeft()-pads['1'].GetBoundingBox().GetRight())
length=p.ToMM(pads['1'].GetSize().x)
width=p.ToMM(pads['1'].GetSize().y)
assert .25<=gap<=.35 and .20<=length<=.30 and .25<=width<=.35
boxes=[a.GetBoundingBox() for a in fp.GraphicalItems() if a.GetLayer()==p.F_CrtYd]
cw=p.ToMM(max(a.GetRight() for a in boxes)-min(a.GetLeft() for a in boxes))
ch=p.ToMM(max(a.GetBottom() for a in boxes)-min(a.GetTop() for a in boxes))
assert abs(cw-1.35)<1e-6 and abs(ch-.9)<1e-6
result=dict(screening_consistency_passed=True, geometry_readback_passed=True,
            nominal_100nF_reviewed=len(rows), other_capacitors_preserved=len(other),
            copper_gap_mm=gap,pad_length_mm=length,pad_width_mm=width,
            courtyard_bbox_mm=[cw,ch], capacitors_substituted=0, credited_area_saving_mm2=0,
            primary_curves_numeric_exported=False, effective_C_guaranteed=False,
            active_design_unchanged=True, physical_test=False, full_fit_proven=False)
(out/'capacitor-check.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
