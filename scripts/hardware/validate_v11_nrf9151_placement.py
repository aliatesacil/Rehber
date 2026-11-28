#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze placement/control evidence, keeping necessary checks distinct from fit."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/nrf9151-placement'
M=R/'mechanical/v11/nrf9151-controls'
read=lambda p:json.loads(p.read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
prior={}
for name in ['resistor-array-candidate','nrf9151-core','nrf9151-sequenced','nrf9151-radio','nrf9151-mainboard']:
    hashes=read(O.parent/name/'validation.json')['source_sha256']
    for rel,h in hashes.items():assert sha(R/rel)==h,rel
    prior[name]=len(hashes)
model=read(O/'reports/model-check.json');controls=read(O/'relocated-stop/reports/controls-check.json')
oracle=read(O/'reports/solver-oracle.json');proof=read(O/'reports/stop-conflict-proof.json')
assert model['physical_parts']==238 and model['placement_entries']==185
assert model['all_entry_options_checked']==1142 and model['native_pad_net_checks']==7760
assert model['native_functional_pin_checks']==624 and model['complete_part_coverage']
assert model['native_camera_connector_corrected'] and not model['full_fit_proven']
assert oracle['cases']==48 and oracle['passed']
assert controls['changed_native_refs']==['SW202'] and controls['unchanged_native_refs']==237
assert controls['body_unchanged_mm']==[47,41,9.85] and controls['controls_axes_match']
assert len(controls['empty_CSG_queries'])==8 and len(controls['mesh'])==6
assert not controls['full_fit_proven'] and not controls['actuator_return_and_retention_qualified']
for prefix,key,expected in [('', 'old_stop', 'INFEASIBLE'),('relocated-stop/', 'relocated_stop', 'UNKNOWN')]:
    p=O/(prefix+'problem.json');search=read(O/(prefix+'all-required.json'))
    assert search['status']==expected and len(search['free_refs'])==185
    assert not search['frozen_refs'] and search['interval_rectangles']==592
    assert not search['applied'] and not search['full_fit_proven']
    for item in [read(p),search]:
        for rel,h in item['source_sha256'].items():assert sha(R/rel)==h,rel
    assert read(O/(prefix+'initial-hint.json'))['problem_sha256']==sha(p)
    assert proof[key]['problem_sha256']==sha(p)
assert proof['old_stop']['feasible_cell_pairs']==0
assert proof['relocated_stop']['feasible_cell_pairs']==8
visual=read(O/'reports/visual-review.json')
assert visual['reviewed'] and visual['image_sha256']==sha(O/'preview/controls-comparison.png')
scripts=['prepare_v11_nrf9151_placement.py','nrf_placement_solver.py','nrf_placement_audit.py',
    'solve_v11_nrf9151_placement.py','solve_v11_nrf9151_stop.py','check_v11_nrf9151_placement.py',
    'build_v11_nrf9151_stop.py','check_v11_nrf9151_stop.py','prove_v11_nrf_stop_conflict.py',
    'preview_v11_nrf9151_stop.py','validate_v11_nrf9151_placement.py','audit_whole_placement.py',
    'placement_origins.py','placement_intervals.py','placement_fixed_union.py','placement_symmetry.py',
    'check_v11_nrf9151_placement_package.py']
files=[f for folder in [O,M] for f in folder.rglob('*') if f.is_file() and f.name!='validation.json' and f.suffix not in ['.kicad_prl','.pyc']]
files += [R/'scripts'/_script_path(name) for name in scripts]+[R/'tests/placement/nrf_constraints_oracle.py']
result=dict(model_checks=model,controls_checks=controls,prior_source_hashes_verified=prior,
    old_stop_full_search='INFEASIBLE',new_stop_full_search='UNKNOWN',
    new_stop_search_wall_seconds=read(O/'relocated-stop/all-required.json')['wall_seconds'],
    independent_three_entry_proof=True,full_fit_proven=False,physical_test=False,
    firmware_application_integrated=False,production_ready=False,
    source_sha256={str(f.relative_to(R)):sha(f) for f in sorted(set(files))})
(O/'validation.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
print('Placement/control evidence:',len(result['source_sha256']),'files;',sum(prior.values()),'prior hashes preserved. Full fit remains unresolved.')
