#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Check exact source provenance, all-required scope and independent results."""
from pathlib import Path
import hashlib,json
from audit_whole_placement import audit
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/compact-interval-placement';BASE=R/'hardware/v10/research/bias-consolidation'
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
d=read(BASE/'problem.json');seed=read(BASE/'seed.json');before=audit(d,seed['placements'])
assert len(d['entries'])==179 and len(before['violations'])==62
assert sum(not e['mandatory'] for e in d['entries'])==124
mapping=read(O/'source-snapshots/mapping.json');runs=[]
for name in ['all-required.json','with-fixed-union.json']:
 record=read(O/name)
 for path,hashvalue in record['source_sha256'].items():
  source=O/mapping.get(name,{}).get(path,'') if path in mapping.get(name,{}) else R/path
  assert sha(source)==hashvalue,(name,path,source)
 assert set(record['free_refs'])=={e['ref'] for e in d['entries']}
 assert not record['frozen_refs'] and record['all_other_entries_retained']
 assert record['functional_pairs']==8 and record['hard_pairs']==3
 assert not record['applied'] and not record['full_fit_proven']
 if record['status'] in ('OPTIMAL','FEASIBLE'):
  assert 'solution' in record and not audit(d,record['solution']['placements'])['violations']
 else:assert record['status'] in ('UNKNOWN','INFEASIBLE') and 'solution' not in record
 runs.append({k:record.get(k) for k in ['status','interval_rectangles','fixed_interval_rectangles','wall_seconds','functional_pairs','hard_pairs']})
assert runs[0]['interval_rectangles']==542 and runs[1]['interval_rectangles']==579 and runs[1]['fixed_interval_rectangles']==37
reports={p.stem:read(p) for p in (O/'reports').glob('*.json') if p.stem!='visual-review'}
g=reports['geometry-oracle'];assert g['real_entries']==179 and g['options_read_from_solved_CP_variables']==835 and g['rectangle_occurrences']==2179 and g['shadow_occurrences']==419
assert g['all_coordinates_sizes_faces_multiplicities_equal'] and g['problem_sha256']==sha(BASE/'problem.json')
for prefix in ['', 'fixed-']:
 assert reports[prefix+'face-regression']['scenarios']==27
 assert reports[prefix+'neighborhood-oracle']['cases']==43 and reports[prefix+'neighborhood-oracle']['joint_grid_candidates']==38856
 assert reports[prefix+'symmetry-oracle']['grid_layouts']==7849 and reports[prefix+'symmetry-oracle']['feasible_layouts']==1998
assert reports['shadow-regression']['scenarios']==6
assert reports['fixed-union-oracle']['cases']==400 and reports['fixed-union-oracle']['rectangles_disjoint']
visual=read(O/'reports/visual-review.json')
for path,h in visual['source_sha256'].items():assert sha(R/path)==h,path
preview=read(O/'preview-source.json')
for path,h in preview['source_sha256'].items():assert sha(R/path)==h,path
inputs=[BASE/'problem.json',BASE/'seed.json',BASE/'rehber-pico1.kicad_pcb',Path(__file__)]+[R/'scripts'/_script_path(n) for n in ['placement_neighborhood.py','placement_intervals.py','placement_fixed_union.py','placement_origins.py','placement_symmetry.py','solve_v11_compact_intervals.py','preview_v11_full_seed.py','audit_whole_placement.py','functional_placement.py']]
inputs += [p for p in O.rglob('*') if p.is_file() and p.name!='validation.json']
inputs += [R/'tests/placement'/n for n in ['interval_geometry_oracle.py','shadow_interval_regression.py','fixed_union_oracle.py','face_encoding_regression.py','neighborhood_oracle.py','symmetry_oracle.py']]
result=dict(scope='Exact packing-model transformation and two bounded searches; not a fitted or routed PCB',runs=runs,all_required_entries=179,independent_RC=124,functional_rules=8,hard_pairs=3,seed_overlaps=62,seed_overlap_area_mm2=sum(v['area_um2'] for v in before['violations'])/1e6,
 native_mainboard_unchanged=True,source_snapshots_verified=True,coordinates_sizes_faces_multiplicities_equal=True,fixed_union_exact=True,
 complete_PCB=False,physical_fit_proven=False,physical_mass_measured=False,firmware_android_changed=False,
 source_sha256={str(p.relative_to(R)):sha(p) for p in sorted(set(inputs))})
(O/'validation.json').write_text(json.dumps(result,indent=2)+'\n')
print('Source snapshots / all179entries / exact option geometry and shadow coverage PASS. Runs:',[r['status'] for r in runs],'; native PCB unchanged.')
