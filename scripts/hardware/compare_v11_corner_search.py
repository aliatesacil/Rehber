#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Verify that a placement improvement did not shrink parts or drop constraints."""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[2]
OLD = ROOT / 'hardware/v10/research/assembly-clearance/joint-placement'
OUT = ROOT / 'hardware/v10/research/corner-search'
NEW = OUT / 'joint-placement'
old = json.loads((OLD / 'joint-xy.json').read_text())
new = json.loads((NEW / 'joint-xy.json').read_text())
check = json.loads((NEW / 'readback-check.json').read_text())
old_check = json.loads((OLD / 'readback-check.json').read_text())
for key in ('board_sha256', 'body_mm', 'candidate_only_refs', 'assembly_constraints',
            'resistor_substitutions', 'rf_substitutions', 'translator_substitutions',
            'speaker_substitution', 'camera_outline_candidate', 'BOM_footprints_accounted_for'):
    assert old[key] == new[key], key
before = {r['ref']: r for r in old['placements']}
after = {r['ref']: r for r in new['placements']}
for ref in before.keys() & after.keys():
    a, b = before[ref], after[ref]
    def dimensions(row):
        x, y, x2, y2 = row['rect']
        return sorted((x2-x, y2-y))
    assert dimensions(a) == dimensions(b), ref
    if a['fixed']:
        assert a['rect'] == b['rect'] and a['side'] == b['side'], ref
for side in ('F', 'B'):
    assert old['area_screen']['available_after_fixed_mm2'][side] == new['area_screen']['available_after_fixed_mm2'][side]
assert abs(old['area_screen']['movable_required_mm2'] - new['area_screen']['movable_required_mm2']) < .01
assert check['geometry_scope_passed'] and check['net_mapping_preserved']
assert check['opposite_face_drill_boxes_checked'] == 3
assert check['opposite_face_RF_keepouts_checked'] == 3
assert not new['required_inside_missing']
assert all(ref.startswith(('R', 'C')) for ref in new['unplaced_refs'])
assert not new['full_fit_proven']
design = {r['ref']: r for r in json.loads((ROOT / 'hardware/v10/electrical/design.json').read_text())}
report = dict(
    scope='Placement-search comparison; no change to part sizes or physical constraints',
    before_actual_placed=old_check['placed_actual_footprints'],
    after_actual_placed=check['placed_actual_footprints'],
    before_staged=old_check['staged_actual_footprints'],
    after_staged=check['staged_actual_footprints'],
    newly_allocated=sorted(after.keys()-before.keys()),
    newly_unallocated=sorted(before.keys()-after.keys()),
    unallocated_passives=[dict(ref=ref, value=design[ref]['value'], group=design[ref].get('group')) for ref in new['unplaced_refs']],
    non_electrical_placeholders=new['candidate_only_refs'],
    unchanged_source_and_constraints=True,
    common_reservation_dimensions_unchanged=True,
    fixed_reservations_unchanged=True,
    full_fit_proven=False,
    physical_test=False
)
(OUT / 'comparison.json').write_text(json.dumps(report, indent=2)+'\n')
print(json.dumps({k: report[k] for k in ('before_actual_placed','after_actual_placed','before_staged','after_staged','full_fit_proven')},indent=2))
