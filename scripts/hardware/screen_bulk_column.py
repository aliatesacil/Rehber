import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Conditional rear-column study; never modifies a KiCad board or frozen stage."""
from pathlib import Path
import hashlib, json
import pcbnew as p
from shapely.geometry import box
from shapely.affinity import translate

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'hardware/v10/research/bulk-column-screen'
OUT.mkdir(exist_ok=True)
assert not (OUT / 'review-manifest.json').exists(), 'Frozen output'
SOURCE = ROOT / 'hardware/v10/research/vdd-filter-route/rehber-v33-vdd-filter.kicad_pcb'
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
before = sha(SOURCE)
b = p.LoadBoard(str(SOURCE))
fps = {fp.GetReference(): fp for fp in b.GetFootprints()}
def courtyard(fp):
    layer = p.B_CrtYd if fp.GetLayer() == p.B_Cu else p.F_CrtYd
    boxes = [g.GetBoundingBox() for g in fp.GraphicalItems() if g.GetLayer() == layer]
    assert boxes, fp.GetReference()
    return box(min(p.ToMM(q.GetX()) for q in boxes)-100,
               min(p.ToMM(q.GetY()) for q in boxes)-100,
               max(p.ToMM(q.GetRight()) for q in boxes)-100,
               max(p.ToMM(q.GetBottom()) for q in boxes)-100)

# Real library courtyard, rotated to the intended vertical orientation.
lib = ROOT / 'hardware/v10/research/vdd-filter-route/project-libraries'
paths = sorted(lib.rglob('C_0603_1608Metric.kicad_mod'))
if not paths:
    paths = sorted((ROOT / 'hardware').rglob('C_0603_1608Metric.kicad_mod'))
assert paths
assert 'C934' not in fps, 'Proposed additional reference already used'
cap = p.FootprintLoad(str(paths[0].parent), paths[0].stem)
cap.SetPosition(p.VECTOR2I(p.FromMM(100), p.FromMM(100)))
cap.SetOrientationDegrees(90)
c = courtyard(cap)
cx, cy = c.centroid.coords[0]
candidate = {
    'U901_shifted': translate(courtyard(fps['U901']), xoff=.65),
    'C904_existing': courtyard(fps['C904']),
    'C903_22uF_proposal': translate(c, xoff=25.445-cx, yoff=11.84-cy),
    'C934_22uF_proposal': translate(c, xoff=25.445-cx, yoff=14.95-cy),
}
# Ferrite courtyard comes from the actual existing footprint, not a new MPN.
f = courtyard(fps['FB901'])
fcx, fcy = f.centroid.coords[0]
f = translate(f, xoff=-fcx, yoff=-fcy)
from shapely.affinity import rotate
candidate['FB901_vertical_proposal'] = translate(rotate(f, 90, origin=(0,0)), xoff=25.445, yoff=7.4)
pair_gaps = []
for i, (name, shape) in enumerate(candidate.items()):
    for other, shape2 in list(candidate.items())[i+1:]:
        pair_gaps.append({'a': name, 'b': other, 'gap_mm': shape.distance(shape2),
                          'overlap_mm2': shape.intersection(shape2).area})
foreign = []
for name, shape in candidate.items():
    for ref, fp in fps.items():
        if ref in {'U901', 'C903', 'C904', 'FB901'} or fp.GetLayer() != p.B_Cu:
            continue
        area = shape.intersection(courtyard(fp)).area
        if area > 1e-9:
            foreign.append({'proposal': name, 'existing': ref, 'overlap_mm2': area})
assert all(q['overlap_mm2'] < 1e-9 for q in pair_gaps)
assert not foreign, foreign

# Height and lateral bounds explicitly retain project (not supplier) allowances.
bottom_min, solder, insulation_top = 1.96, .15, .37
old47_height = 1.45
new22_height = 1.0
old47_gap = bottom_min-old47_height-solder-insulation_top
new22_gap = bottom_min-new22_height-solder-insulation_top
left, old_left, right, top, lower = 24.75, 25., 39., 5., 18.
body_left = 25.445-1.0/2-.04
left_gap = body_left-(left+.04)
assert old47_gap < 0 and new22_gap > .4 and left_gap > .1
report = {
    'status': 'CONDITIONAL_XY_COLUMN_AND_CATALOG_HEIGHT_STUDY_ONLY',
    'parent_board_sha256': before,
    'script_sha256': sha(Path(__file__)),
    '0603_library_source': str(paths[0].relative_to(ROOT)),
    '0603_library_sha256': sha(paths[0]),
    'body_limit_mm': [47,41,9.85], 'battery_servo_closed_camera_all_in_main_body': True,
    'native_board_modified': False, 'candidate_is_routed': False,
    'courtyards_mm': {name: list(shape.bounds) for name, shape in candidate.items()},
    'pair_gaps': pair_gaps, 'foreign_B_courtyard_overlaps': foreign,
    'existing_F_servo_shadow_mm2': {ref: courtyard(fps[ref]).intersection(box(23.8,3.6,45,18.6)).area for ref in ['C903','FB901']},
    'U901_required_shift_mm': [.65,0],
    'RF_thermal_vias_zones_and_VDD_route_must_follow_shift': True,
    '47uF_0805_reference_height_max_mm': old47_height,
    '47uF_calculated_gap_to_existing_RF_insulation_mm': old47_gap,
    '22uF_0603_reference_part': 'GRM188R61A226ME15D',
    '22uF_reference_dimensions_upper_mm': [1.8,1.,1.],
    '22uF_calculated_gap_to_existing_RF_insulation_mm': new22_gap,
    'solder_height_project_allowance_mm': solder,
    'XY_each_part_and_pocket_project_allowance_mm': .04,
    'proposed_pocket_left_mm': left,
    'cap_body_left_gap_with_project_XY_allowances_mm': left_gap,
    'left_bond_flange_before_after_mm': [2.,1.75],
    'additional_rectangular_pocket_cut_area_mm2': (old_left-left)*(lower-top),
    'bond_corner_shape_strength_and_sealing_NOT_verified': True,
    'two22_nominal_total_uF': 44,
    'two22_tolerance_only_interval_uF': [35.2,52.8],
    'old47_tolerance_only_interval_uF': [37.6,56.4],
    'nominal_tolerance_overlap_is_NOT_electrical_equivalence': True,
    'DC_bias_ESR_temperature_aging_supply_impedance_NOT_verified': True,
    'ferrite_height_MPN_and_mount_NOT_verified': True,
    'full_fit_mass_runtime_safe_motion_health_and_fabrication_NOT_verified': True,
    'physical_test': False, 'goal_complete': False,
    'sources': [
      'https://search.murata.co.jp/Ceramy/image/img/A01X/G101/ENG/GRM188R61A226ME15-02A.pdf',
      'https://search.murata.co.jp/Ceramy/image/img/A01X/G101/ENG/GRM21BR61A476ME15-01A.pdf',
      'https://docs.nordicsemi.com/r/bundle/nwp_056/page/wp/nwp_056/vdd.html'
    ]
}
assert sha(SOURCE) == before
(OUT/'screen.json').write_text(json.dumps(report,indent=2)+'\n')
# Engineering XY diagram, drawn from the exact checked courtyard bounds.
svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="960" height="760" viewBox="0 0 960 760">',
       '<rect width="960" height="760" fill="#fff"/>',
       '<g font-family="sans-serif" fill="#152738">',
       '<text x="35" y="38" font-size="24">Arka RF kolonu — koşullu yerleşim araştırması</text>',
       '<text x="35" y="66" font-size="16">XY üstten görünüm; montaj görünümü değildir. Ölçüler mm.</text>']
def rect_svg(bounds, fill, stroke, label, dashed=False):
    x1,y1,x2,y2=bounds
    x,y=65+(x1-22)*34,100+(y1-3)*34
    dash=' stroke-dasharray="7 4"' if dashed else ''
    return f'<rect x="{x}" y="{y}" width="{(x2-x1)*34}" height="{(y2-y1)*34}" fill="{fill}" stroke="{stroke}" stroke-width="2"{dash}/><text x="{x+5}" y="{y+18}" font-size="12">{label}</text>'
svg.append(rect_svg([23,3,41,20],'#eee','#555','Çelik arka plaka'))
svg.append(rect_svg([left,top,right,lower],'#fff','#ab6400','Önerilen cep',True))
for name, shape in candidate.items():
    svg.append(rect_svg(shape.bounds,'#b9e3d9' if name.startswith('U') else '#d2e5ff','#185a72',name.split('_')[0]))
svg.extend(['<text x="780" y="150" font-size="16">U901: +0,65 X</text>',
 '<text x="780" y="180" font-size="16">En az 0,10</text>',
 '<text x="780" y="201" font-size="16">courtyard aralığı</text>',
 '<text x="35" y="706" font-size="17">2 × 22 µF değişikliği elektriksel olarak kabul edilmedi; ferrit yüksekliği açık.</text>',
 '<text x="35" y="734" font-size="17">Tam sığma, hatlar, yapışma dayanımı ve üretim uygunluğu doğrulanmadı.</text>',
 '</g></svg>'])
(OUT/'column.svg').write_text('\n'.join(svg)+'\n')
print(json.dumps({'minimum_candidate_courtyard_gap_mm': min(q['gap_mm'] for q in pair_gaps),
                  'foreign_overlaps': len(foreign), 'old47_gap_mm': old47_gap,
                  'new22_gap_mm': new22_gap}, indent=2))
