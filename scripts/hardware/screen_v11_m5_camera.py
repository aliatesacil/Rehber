#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Source-grounded camera migration screen. Never changes active hardware."""
from pathlib import Path
import csv
import hashlib
import json
import math

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'hardware/v10/research/m5-a182-camera'
source = json.loads((OUT / 'source.json').read_text())
active = ROOT / 'hardware/v10/electrical/rehber-v10-electrical.kicad_pcb'
before = hashlib.sha256(active.read_bytes()).hexdigest()
power_path = ROOT / 'hardware/v10/power/reports/power-limits.json'
power = json.loads(power_path.read_text())
sys_low = power['charger_inductor_XGL3512_102']['sensitivity_assumptions']['SYS_min_V']
rows = []
for camera_pin, signal in enumerate(source['camera_pin_signals'], 1):
    # INFERRED pairing reconciles two independently published pin tables.
    # This is not permission to assign footprint pin numbers by visual guess.
    board_pin = camera_pin + (1 if camera_pin % 2 else -1)
    camera_gpio = source['camera_pin_reference_board_signals'][camera_pin - 1]
    board_gpio = source['reference_board_pin_signals'][board_pin - 1]
    assert camera_gpio == board_gpio, (camera_pin, board_pin)
    if signal in source['reference_firmware_GPIO']:
        assert camera_gpio == f"G{source['reference_firmware_GPIO'][signal]}"
    rows.append(dict(camera_document_pin=camera_pin, camera_signal=signal,
                     inferred_baseboard_document_pin=board_pin,
                     reference_board_signal=board_gpio,
                     physical_custom_footprint_pin='UNQUALIFIED'))
assert len({row['inferred_baseboard_document_pin'] for row in rows}) == 24
with (OUT / 'pin-reconciliation.csv').open('w', newline='') as handle:
    writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)

optics = []
for distance in (150, 200, 250, 300, 400, 800):
    for axis in ('horizontal_assumption', 'diagonal_assumption'):
        horizontal_tan_half = math.tan(math.radians(60 / 2))
        if axis == 'diagonal_assumption':
            horizontal_tan_half *= 4 / 5  # 4:3 full sensor, rectilinear model
        width = 2 * distance * horizontal_tan_half
        optics.append(dict(distance_mm=distance, FOV_interpretation=axis,
                           inside_catalog_range=distance >= 200,
                           field_width_mm=round(width, 3),
                           pixels_per_3mm_at_2048=round(3 * 2048 / width, 3),
                           pixels_per_3mm_at_1600=round(3 * 1600 / width, 3)))

reconciliation = {
    'scope': 'Document reconciliation and necessary-condition screens; no PCB swap',
    'source_sha256': hashlib.sha256((OUT / 'source.json').read_bytes()).hexdigest(),
    'active_board_sha256': before,
    'pin_table_comparisons_passed': 24,
    'reference_firmware_GPIO_comparisons_passed': len(source['reference_firmware_GPIO']),
    'inferred_document_permutation': 'adjacent odd/even pairs swapped',
    'physical_pin_orientation_qualified': False,
    'power_check': {
        'existing_SYS_low_sensitivity_assumption_V': sys_low,
        'existing_SYS_operating_envelope_qualified': False,
        'existing_power_evidence': str(power_path.relative_to(ROOT)),
        'existing_power_evidence_sha256': hashlib.sha256(power_path.read_bytes()).hexdigest(),
        'required_module_SYS_VBUS_V': source['supply']['SYS_VBUS_range_V'],
        'existing_SYS_direct_connection_qualified': False,
        'low_sensitivity_case_below_required_minimum': sys_low < source['supply']['SYS_VBUS_range_V'][0],
        'existing_camera_core_1V3_is_not_module_power_input': True,
        'existing_1V8_signal_translation_compatible': None,
        'regulators_or_translators_removed': 0,
        'camera_current_budget_qualified': False
    },
    'mechanical_check': {
        'body_limit_mm': [47, 41, 9.85],
        'inside_wall_rectangular_screen_mm': [45, 39],
        'unfolded_module_bounding_rectangle_mm': source['nominal_overall_mm'][:2],
        'rectangle_fits_empty_case_axis_aligned': True,
        'module_rectangle_fits_previous_camera_reservation': False,
        'reason': '37.4x16.3 does not fit 21x12.5 in either orthogonal orientation; L outline and stack remain unqualified',
        'assembly_clearance_study_replaced': False,
        'additional_footprints_placed': 0,
        'claimed_area_saving_mm2': 0
    },
    'optics_model': optics,
    'optics_scope': 'Pinhole sensitivity to unspecified FOV axis. Neither interpretation is confirmed. No defocus, MTF, window, motion, crop or OCR model. 3mm is an example feature, not a readable-font promise.',
    'current_firmware_compatible': False,
    'active_hardware_changed': False,
    'active_firmware_changed': False,
    'full_fit_proven': False,
    'physical_test': False
}
assert all(not (37.4 <= w and 16.3 <= h) for w, h in ((21, 12.5), (12.5, 21)))
assert 37.4 <= 45 and 16.3 <= 39
assert hashlib.sha256(active.read_bytes()).hexdigest() == before
(OUT / 'screen.json').write_text(json.dumps(reconciliation, indent=2) + '\n')

# Original illustration of the calculated geometry, not a manufacturer image.
svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="580" viewBox="0 0 1000 580">',
       '<rect width="1000" height="580" fill="#f6f8fc"/>',
       '<g font-family="sans-serif" fill="#192735">',
       '<text x="35" y="42" font-size="24">A182 kamera: alan ve optik ön inceleme</text>',
       '<text x="35" y="72" font-size="15">47 × 41 × 9,85 mm hedef • Aktif kamera değişmedi</text>']
scale = 8
def rect(x, y, w, h, fill, stroke):
    svg.append(f'<rect x="{x}" y="{y}" width="{w*scale}" height="{h*scale}" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')
rect(35, 105, 47, 41, '#fff', '#314a62')
rect(43, 113, 45, 39, 'none', '#c3cdda')
rect(58, 142, 37.4, 16.3, '#dfedf9', '#347fbc')
svg.append('<text x="68" y="174" font-size="17">37,4 × 16,3 mm</text>')
svg.append('<text x="68" y="197" font-size="13">Tüm modülün katalog sınır kutusu</text>')
svg.append('<text x="68" y="220" font-size="13">L biçiminin gerçek çizgisi değildir</text>')
rect(210, 307, 21, 12.5, '#fae4d5', '#bf7037')
svg.append('<text x="218" y="337" font-size="14">21 × 12,5 mm</text>')
svg.append('<text x="218" y="361" font-size="13">Eski kamera kutusu</text>')
svg.append('<text x="35" y="463" font-size="14">Kutular bağımsız karşılaştırmadır; bu bir yerleşim önerisi değildir.</text>')
svg.append('<text x="460" y="125" font-size="19">20 cm mesafede 3 mm örnek ayrıntı</text>')
svg.append('<text x="460" y="151" font-size="14">2048 yatay piksel; ideal iğne deliği modeli</text>')
for y, axis, label in ((192, 'horizontal_assumption', '60° yatay varsayımı'), (267, 'diagonal_assumption', '60° köşegen varsayımı')):
    row = next(r for r in optics if r['distance_mm'] == 200 and r['FOV_interpretation'] == axis)
    svg.append(f'<text x="460" y="{y}" font-size="16">{label}</text>')
    svg.append(f'<rect x="460" y="{y+12}" width="{row["pixels_per_3mm_at_2048"]*8}" height="24" fill="#347fbc"/>')
    svg.append(f'<text x="{470+row["pixels_per_3mm_at_2048"]*8}" y="{y+30}" font-size="16">{row["pixels_per_3mm_at_2048"]:.1f} px</text>')
svg.extend(['<text x="460" y="355" font-size="14">Üretici görüş açısının eksenini belirtmiyor.</text>',
            '<text x="460" y="382" font-size="14">Netlik ve yazı okuma başarısı ölçülmedi.</text>',
            '<text x="460" y="409" font-size="14">15 cm, belirtilen çekim aralığının dışındadır.</text>',
            '<text x="35" y="511" font-size="15">Soket, besleme, montaj ve firmware geçişi henüz onaylanmadı.</text>',
            '<text x="35" y="541" font-size="14">Kaynak bağlantıları ve 24 uç eşlemesi: source.json / pin-reconciliation.csv</text>',
            '</g></svg>'])
(OUT / 'screen.svg').write_text('\n'.join(svg) + '\n')
print(json.dumps({k: reconciliation[k] for k in ('pin_table_comparisons_passed', 'reference_firmware_GPIO_comparisons_passed', 'active_hardware_changed', 'full_fit_proven')}, indent=2))
