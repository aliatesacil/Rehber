#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Check that UNSAT diagnostics are actual relaxations of the full parent."""
from pathlib import Path
import json,hashlib
from refine_v11_nrf9151_placement import project,CORE,BASE,OUT
from nrf_placement_audit import audit
R=Path(__file__).resolve().parents[2];read=lambda f:json.loads(f.read_text())
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
p=read(BASE/'problem.json');prior={}
for name in ['resistor-array-candidate','nrf9151-core','nrf9151-sequenced','nrf9151-radio','nrf9151-mainboard','nrf9151-placement']:
    manifest=read(OUT.parent/name/'validation.json')['source_sha256']
    for rel,h in manifest.items():assert sha(R/rel)==h,rel
    prior[name]=len(manifest)
records=[]
for label,refs in [('seven-core-compact',CORE),('seven-core-explicit',CORE)]+[('seven-minus-'+r,CORE-{r}) for r in sorted(CORE)]:
    j=read(OUT/'reports'/(label+'.json'))
    assert j['problem']==project(p,refs),label
    assert j['source_problem_sha256']==sha(BASE/'problem.json')
    for rel,h in j['source_sha256'].items():assert sha(R/rel)==h,rel
    assert set(j['free_refs'])==refs and not j['frozen_refs']
    if refs==CORE:assert j['status']=='INFEASIBLE'
    else:
        assert j['status'] in ['OPTIMAL','FEASIBLE']
        a=audit(j['problem'],j['solution']);assert not a['violations']
    records.append(dict(label=label,status=j['status'],wall_seconds=j['wall_seconds']))
assert len(project(p,CORE)['functional_pairs'])==5
n=read(OUT/'reports/native-core-check.json')
assert n['native_pcb_sha256']==sha(OUT/'rf-core-clearance.kicad_pcb')
assert n['parent_pcb_sha256']==sha(BASE/'rehber-nrf-controls-review.kicad_pcb')
assert n['footprints']==6 and n['native_pad_items_checked']==275 and n['numbered_copper_pad_net_checks']==134
assert len(n['native_functional_pairs'])==5 and n['tracks']==0
v=read(OUT/'reports/visual-review.json');assert v['reviewed'] and v['sha256']==sha(OUT/'preview/core-conflict.png')
paths=[f for f in OUT.rglob('*') if f.is_file() and f.name!='validation.json' and f.suffix not in ['.kicad_prl','.pyc']]
paths += [R/'scripts'/_script_path(f) for f in ['refine_v11_nrf9151_placement.py','build_v11_nrf_core_clearance.py',
    'preview_v11_nrf_core_clearance.py','validate_v11_nrf_refinement.py','check_v11_nrf_refinement_package.py']]
j=dict(parent_model_entries=len(p['entries']),parent_physical_parts=238,necessary_core=sorted(CORE),
    scope='Seven-entry UNSAT relaxation implies parent model is infeasible under its current geometry and project proximity rules. Not an impossibility proof for all hardware architectures.',
    parent_current_model_fit=False,parent_current_model_infeasible=True,
    deletion_minimal_at_entry_plus_incident_rule_level=True,records=records,
    native_diagnostic=n,prior_manifest_entries_verified=prior,
    full_fit_proven=False,production_ready=False,physical_test=False,firmware_application_integrated=False,
    source_sha256={str(f.relative_to(R)):sha(f) for f in sorted(set(paths))})
(OUT/'validation.json').write_text(json.dumps(j,indent=2,ensure_ascii=False)+'\n')
print('Exact subset projection and2UNSAT encodings,7feasible deletions,134native copper-pad nets verified;',sum(prior.values()),'prior manifest entries preserved.')
