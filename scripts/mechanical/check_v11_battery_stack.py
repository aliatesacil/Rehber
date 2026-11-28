#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent Decimal check of the reported necessary battery stack conditions."""
from pathlib import Path
from decimal import Decimal as D
import hashlib
import json

root = Path(__file__).resolve().parents[2]
folder = root / 'hardware/v10/research/battery-stack'
report = json.loads((folder / 'screen.json').read_text())
for name, digest in report['source_sha256'].items():
    assert hashlib.sha256((root / name).read_bytes()).hexdigest() == digest, name
model = json.loads((root / 'mechanical/v11/interface.json').read_text())
items = {item['ref']: item for item in model['items']}
top = D(str(items['LTE']['origin'][2])) + D(str(items['LTE']['size'][2]))
lid = D(str(model['cover']['split_z_mm']))
above = lid - top - D('.4')
bottom = lid - D('.2') - D(str(items['BAT']['size'][2]))
assert top == D('5.95') and above == D('2.50') and bottom == D('1.55')
def close(actual, expected):
    assert abs(D(str(actual)) - expected) < D('.000000001'), (actual, expected)
close(report['LTE_top_mm'], top)
close(report['max_complete_pack_above_LTE_mm'], above)
close(report['maximum_battery_bottom_mm'], bottom)
peak = json.loads((root / 'mechanical/v10/reports/power.json').read_text())['peak']
p = {k: D(str(v)) for k, v in peak.items() if type(v) in (int, float)}
current = (p['modem_rail_V'] * p['modem_rail_A'] + p['other_load_allowance_W']) / (p['assumed_cell_min_V'] * p['assumed_efficiency'])
close(report['required_cell_current_A'], current)
sources = json.loads((folder / 'sources.json').read_text())['cells']
assert len(sources) == len(report['candidates']) == 3
for source, row in zip(sources, report['candidates']):
    assert source['mpn'] == row['mpn']
    amps = D(str(source['capacity_mAh'])) * D(str(source['c_rate'])) / 1000
    thick = D(str(source['nominal_TWL_mm'][0]))
    close(row['catalog_current_A'], amps)
    close(row['thickness_excess_before_pack_allowance_mm'], thick - above)
    assert row['passes_catalog_current_screen'] == (amps >= current)
    assert row['passes_nominal_vertical_screen'] == (thick <= above)
    assert not row['approved']
assert len(report['under_battery_options']) == 6
for row in report['under_battery_options']:
    needed = D('1.2') + D(str(row['board_thickness_mm'])) + D(str(row['bottom_assembled_component_height_mm']))
    close(row['battery_bottom_required_mm'], needed)
    close(row['vertical_margin_mm'], bottom - needed)
    assert row['nominal_vertical_screen_pass'] == (needed <= bottom)
result = dict(arithmetic_checked=True, independent_decimal_stack_checked=True,
    source_hashes_match=True, catalog_variants=3, under_battery_configurations=6,
    LTE_top_mm=float(top), max_complete_pack_above_LTE_mm=float(above),
    component_bearing_options_passing=sum(r['nominal_vertical_screen_pass'] and r['bottom_assembled_component_height_mm'] > 0 for r in report['under_battery_options']),
    source_nominal_not_pack_maximum=True, physical_test=False, full_fit_proven=False,
    checked_input_sha256={str(path.relative_to(root)): hashlib.sha256(path.read_bytes()).hexdigest() for path in [folder/'screen.json', folder/'sources.json']})
(folder / 'check.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result, indent=2))
