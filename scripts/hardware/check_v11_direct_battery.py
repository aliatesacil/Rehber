#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Quantify a rejected substitution without changing its PCB or firmware."""
from pathlib import Path
import hashlib
import json
import re
from placement_capacity import union_area

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'hardware/v10/research/direct-battery-screen'
MODEL = ROOT / 'hardware/v10/research/aligned-controls/whole-board-cp/problem.json'
DESIGN = ROOT / 'hardware/v10/research/camera3660-coherent-candidate/design.json'
MECHANICAL = ROOT / 'mechanical/v11/components.scad'
FIRMWARE = ROOT / 'firmware/esp32/RehberV10/ModemPower.h'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
d = json.loads((OUT / 'inputs.json').read_text())
model = json.loads(MODEL.read_text())
design = {p['ref']: p for p in json.loads(DESIGN.read_text())}
bay = [float(x) for x in re.search(r'cube\(\[([^]]+)\]\); // BAT\n', MECHANICAL.read_text())[1].split(',')]
assert bay == d['battery_bay_xyz_mm']
assert design['U2']['value'] == 'TPS63811YFFR'
assert design['U3']['pins']['1'] == design['U3']['pins']['2'] == 'PRE_3V8'
assert design['U2']['pins']['A2'] == 'SYS'
assert design['U601']['pins']['42'] == design['U601']['pins']['43'] == 'LTE_3V8'
assert design['J2']['pins']['1'] == 'BAT_PACK'
assert 'pre > 3950' in FIRMWARE.read_text() and 'address = 0x75' in FIRMWARE.read_text()

group = next(e for e in model['entries'] if e['ref'] == 'U2')
expected = {'U2', 'L2', 'C8', 'C9', 'C10', 'C11', 'C12'}
areas = []
for o in group['options']:
    assert {m['ref'] for m in o['members']} == expected and not o['shadows']
    area = sum(union_area([m['rect'] for m in o['members'] if m['side'] == s]) for s in ['F', 'B'])
    areas.append(area / 1e6)
assert max(areas) - min(areas) < 1e-8
per_part = {m['ref']: (m['rect'][2]-m['rect'][0])*(m['rect'][3]-m['rect'][1])/1e6 for m in group['options'][0]['members']}
# The whole group is an upper bound only. Capacitors may have to stay or be replaced.
area_report = {
    'group_members': sorted(expected), 'group_reserved_area_mm2': areas[0],
    'reserved_area_by_part_mm2': per_part,
    'U2_and_L2_only_reserved_area_mm2': per_part['U2'] + per_part['L2'],
    'whole_group_removal_is_upper_bound_only': True,
    'net_area_saving_mm2': None, 'full_fit_proven': False,
}

m, c, a = d['modem'], d['hypothetical_charger'], d['assumptions']
charge_hi = c['set_V'] * (1 + c['accuracy_percent']/100)
current = m['source_capacity_A'] + a['other_battery_power_W']/a['other_current_calculation_V']
voltage = {
    'existing_cell_excess_above_modem_max_V': d['existing_cell_max_V'] - m['max_V'],
    'hypothetical_charge_regulation_hi_V': charge_hi,
    'static_BAT_margin_V': m['max_V']-charge_hi,
    'static_BAT_margin_excludes_transients': True,
    'SYS_with_typical_offset_V': charge_hi+c['SYS_offset_typ_V'],
    'SYS_guaranteed_max_V': None,
    'direct_BAT_at_4p2V_compatible_with_current_firmware': False,
    'other_load_current_assumed_A': current-m['source_capacity_A'],
    'total_battery_current_screen_A': current,
    'battery_C_rate_screen_does_not_bound_voltage_sag': True,
}
droop = []
for r in a['common_cell_PCM_flex_resistance_ohm']:
    drop = current*r + m['source_capacity_A']*(d['switch']['RON_screen_ohm']+a['branch_resistance_excluding_switch_ohm'])
    droop.append({'common_resistance_ohm': r, 'DC_drop_V': drop,
                  'minimum_cell_open_circuit_V_in_scenario': m['min_V']+drop+a['transient_and_measurement_reserve_V'],
                  'threshold_qualified': False})

rows = d['catalogue']['rows']
tol = d['catalogue']['dimension_positive_tolerance_twl_mm']
batteries = []
for row in rows:
    t, w, length = [x+y for x,y in zip(row['nominal_twl_mm'],tol)]
    fits = w <= bay[0] and length <= bay[1] and t <= bay[2]
    rotated = length <= bay[0] and w <= bay[1] and t <= bay[2]
    capacities = sorted({v['capacity_mAh'] for v in rows if v['part'] == row['part']})
    batteries.append({**row, 'max_cell_xyz_mm': [w, length, t],
        'bare_cell_axis_aligned_screen_pass': fits or rotated,
        'unrotated_unused_bay_xyz_mm': [bay[0]-w,bay[1]-length,bay[2]-t],
        'catalogue_current_A': row['capacity_mAh']/1000*row['C_rate'],
        'nominal_current_margin_A': row['capacity_mAh']/1000*row['C_rate']-current,
        'conflicting_catalogue_capacities_mAh': capacities if len(capacities)>1 else [],
        'nominal_energy_Wh': row['capacity_mAh']/1000*d['catalogue']['nominal_V'],
        'qualified_pack_fit': False, 'selected': False})

files = [OUT/'inputs.json', MODEL, DESIGN, MECHANICAL, FIRMWARE, Path(__file__),
         ROOT/'hardware/v10/research/aligned-controls/rehber-controls-review.kicad_pcb']
out = {'scope': d['scope'], 'decision': d['decision'], 'source_sha256': {str(p.relative_to(ROOT)):sha(p) for p in files},
       'voltage_screen': voltage, 'assumed_DC_droop_scenarios': droop,
       'cell_screen': batteries, 'area_screen': area_report,
       'charge_path_inference': 'A BAT-connected LTE load shares charger BAT current with the cell; charge current/termination no longer represent cell current alone. It also bypasses the SYS BATFET disconnect. These are circuit inferences, not demonstrated hardware results.',
       'runtime_hours': None, 'usable_energy_fraction': None,
       'native_PCB_modified': False, 'firmware_modified': False,
       'complete_power_design': False, 'required_before_candidate': d['required_before_candidate']}
(OUT/'report.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print('NOT ELIGIBLE: 4.35 V cell exceeds modem limit; no qualified 4.2 V pack or replacement path.')
print(f'Group upper bound {areas[0]:.6f} mm2; total current scenario {current:.6f} A.')
for r in batteries:
    print(r['row'], r['part'], 'bare cell', r['bare_cell_axis_aligned_screen_pass'], 'current margin', round(r['nominal_current_margin_A'],6), 'A')
