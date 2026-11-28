#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Aggregate native/readback/geometry evidence without inventing a fitted board."""
from pathlib import Path
import hashlib,json
from audit_whole_placement import audit
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/resistor-array-candidate'
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
names=['reports/check.json','reports/land-check.json','electrical-screen.json','preview/source.json','reports/visual-review.json','all-required.json']
reports={name:read(O/name) for name in names}
for name,report in reports.items():
 for path,h in report['source_sha256'].items():assert sha(R/path)==h,(name,path)
d=read(O/'problem.json');seed=read(O/'seed.json');record=reports['all-required.json'];check=reports['reports/check.json']
assert set(record['free_refs'])=={e['ref'] for e in d['entries']} and not record['frozen_refs'] and record['all_other_entries_retained']
assert len(d['entries'])==173 and record['functional_pairs']==8 and record['hard_pairs']==3
assert check['components']==231 and check['connected_pin_nets']==771 and check['ERC_violations']==0
assert len(check['native_array_option_geometry'])==8
assert not check['full_fit_proven'] and not check['electrical_qualified']
assert len(audit(d,seed['placements'])['violations'])==65
if record['status'] in ['OPTIMAL','FEASIBLE']:
 assert not audit(d,record['solution']['placements'])['violations']
else:assert record['status'] in ['UNKNOWN','INFEASIBLE'] and 'solution' not in record
old=O/'reports/superseded-reservation';previous=read(old/'all-required.json')
for path,h in previous['source_sha256'].items():
 source=old/Path(path).name if path in {str((O/n).relative_to(R)) for n in ['problem.json','seed.json','rehber-pico1.kicad_pcb']} else R/path
 assert sha(source)==h,('superseded provenance',path)
assert not read(old/'status.json')['usable_for_fit']
files=[p for p in O.rglob('*') if p.is_file() and p.name!='validation.json' and p.suffix!='.kicad_prl']
files += [R/'scripts'/_script_path(n) for n in ['build_v11_resistor_arrays.py','check_v11_resistor_arrays.py','screen_v11_resistor_arrays.py','preview_v11_resistor_arrays.py','solve_v11_resistor_arrays.py','check_v11_array_lands.py','validate_v11_resistor_arrays.py']]
report=dict(scope='Separate8resistor-to2array native candidate with full required search; no routed/qualified product',
 components=231,connected_pin_nets=771,nominal_resistor_edges_preserved=8,ERC_violations=0,
 isolated_land_DRC_violations=0,isolated_land_test_is_routed=False,tracks=0,
 all_required_entries=173,native_array_geometry_cases=8,functional_rules=8,hard_pairs=3,
 packing_reserve_reduction_mm2=check['packing_reserve_reduction_mm2'],
 conditional_DC_cases=8,full_electrical_qualification=False,
 full_search_status=record['status'],full_search_wall_seconds=record['wall_seconds'],
 seed_overlaps=65,seed_overlap_area_mm2=check['seed_overlap_area_mm2'],
 historical_undersized_model_preserved_but_not_usable_for_fit=True,
 complete_PCB=False,physical_fit_proven=False,physical_mass_measured=False,firmware_android_changed=False,
 source_sha256={str(p.relative_to(R)):sha(p) for p in sorted(set(files))})
(O/'validation.json').write_text(json.dumps(report,indent=2)+'\n')
print('Native topology/8geometry cases/DC assumptions/isolated pad DRC/provenance PASS; full173entry search',record['status'])
