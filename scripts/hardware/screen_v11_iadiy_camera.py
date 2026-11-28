#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Screen an orderable camera family against current design; never approve a module."""
from pathlib import Path
import hashlib
import json
import math

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'hardware/v10/research/iadiy-camera'


def read(path):
    return json.loads((ROOT / path).read_text())


source = read('hardware/v10/research/iadiy-camera/source.json')
old = read('hardware/v10/research/ov3660-camera/source.json')
design = read('hardware/v10/electrical/design.json')
mechanical = read('mechanical/v11/reports/feasibility.json')
host = read('hardware/v10/research/ov3660-profile/reports/host-check.json')
connector = next(p for p in design if p['ref'] == 'J701')
assert set(source['pin_signals']) == {str(i) for i in range(1, 25)}
pins = []
for pin, signal in source['pin_signals'].items():
    # Compare functions, not advertised supply voltages or physical contact order.
    assert signal == old['pin_signals'][pin], (pin, signal)
    net = old['proposed_pin_nets'][pin]
    assert connector['pins'][pin] == net
    pins.append(dict(pin=pin, signal=signal, project_net=net))

# Preserve the distinction between a catalog height and an allocated mechanical limit.
board_top = mechanical['parts']['board']['bounds_mm'][1][2]
lid_bottom = mechanical['parts']['base']['bounds_mm'][1][2]
mount_allowance = 0.20  # project assumption; not a supplier adhesive specification
lid_clearance = 0.30   # proposed design allowance; not tolerance qualification
max_height = lid_bottom - board_top - mount_allowance - lid_clearance
assert mechanical['body_mm'] == [47, 41, 9.85]
body_rect = next(r['rect'] for r in old['allocation_rectangles_mm'] if r['ref'] == 'CAM_BODY')
old_body_space = min(body_rect[2] - body_rect[0], body_rect[3] - body_rect[1])
body_nominal = source['product_page']['body_xy_mm'][0]
assumed_body_tolerance = 0.10
xy_mount_each = 0.25
required_body_space = body_nominal + assumed_body_tolerance + 2 * xy_mount_each

# 4:3 rectilinear full-frame approximation. The 80deg figure is DIAGONAL.
diag = math.radians(source['pdf_text']['diagonal_fov_deg'])
hfov = 2 * math.atan(0.8 * math.tan(diag / 2))
vfov = 2 * math.atan(0.6 * math.tan(diag / 2))
optics = []
for distance in (100, 150, 200, 250):
    width = 2 * distance * math.tan(hfov / 2)
    optics.append(dict(distance_mm=distance, field_width_mm=width,
                       example_3mm_feature_pixels_at_1600=3 * 1600 / width))
hashes = {}
for path, expected in host['source_sha256'].items():
    actual = hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
    assert actual == expected, f'Stale profile evidence: {path}'
    hashes[path] = actual
for path in ('hardware/v10/research/iadiy-camera/source.json',
             'hardware/v10/research/ov3660-camera/source.json',
             'hardware/v10/electrical/design.json',
             'mechanical/v11/reports/feasibility.json',
             'hardware/v10/electrical/rehber-v10-electrical.kicad_pcb',
             'hardware/v10/research/power-groups-refined/joint-placement/joint-xy-review.kicad_pcb'):
    hashes[path] = hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
report = dict(
    scope='Catalog family and conditional engineering screen; parsed PDF drawing not visually verified',
    family=source['family'], order_variant_fully_resolved=False,
    logical_pin_matches=pins, logical_pin_match_count=len(pins),
    physical_connector_qualified=False, internal_regulator_mode_qualified=False,
    io_voltage_qualified=False, active_hardware_changed=False,
    mechanical=dict(board_top_mm=board_top, lid_underside_mm=lid_bottom,
                    assumed_mount_mm=mount_allowance, proposed_clearance_mm=lid_clearance,
                    requested_module_max_height_mm=round(max_height, 6),
                    old_body_reservation_mm=round(old_body_space, 6),
                    conservative_new_body_reservation_mm=round(required_body_space, 6),
                    assumed_body_tolerance_mm=assumed_body_tolerance,
                    assumed_xy_mount_each_side_mm=xy_mount_each,
                    old_body_reservation_reusable=required_body_space <= old_body_space,
                    supplier_height_accepted=False, actual_fit_proven=False),
    optical_model=dict(diagonal_fov_deg=math.degrees(diag),
                       horizontal_fov_deg=math.degrees(hfov), vertical_fov_deg=math.degrees(vfov),
                       cases=optics, focus_or_OCR_test=False,
                       scope='Pinhole 4:3 assumption; no crop, distortion, focus, motion or window effects'),
    firmware=dict(default_model=2640, experimental_model=3660,
                  experimental_core_mV=1500, profile_sources_match_host_report=True,
                  module_qualified=False),
    source_sha256=hashes, candidate_approved=False, full_fit_proven=False, physical_test=False)
(OUT / 'screen.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps({k: report[k] for k in ('family', 'logical_pin_match_count', 'mechanical', 'candidate_approved')}, indent=2))
