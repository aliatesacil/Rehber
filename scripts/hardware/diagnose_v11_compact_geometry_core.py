#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Find irredundant sufficient frozen-obstacle cores for empty origin domains."""
from pathlib import Path
import hashlib,json
from whole_placement_solver import rectangles
from edge_placement_constraints import allowed_origins
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'nrf9151-compact-complete'
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
mf=B/'nrf9151-compact-io-escape/group-problem.json';sf=B/'nrf9151-compact-io-escape/reports/extend.json'
m=read(mf);entries={e['ref']:e for e in m['entries']};seed={p['ref']:p for p in read(sf)['solution']}
def domain(ref,held):
    q=dict(m);q['fixed']=m['fixed']+rectangles(m,{r:seed[r] for r in held})
    return [dict(option=i,cell=list(c)) for i,o in enumerate(entries[ref]['options']) for c in allowed_origins(q,entries[ref],o)]
cores=[]
for ref in ['U501','U708']:
    held=set(seed);assert not domain(ref,held)
    for r in sorted(seed):
        if not domain(ref,held-{r}):held.remove(r)
    assert not domain(ref,held)
    removals={r:domain(ref,held-{r}) for r in sorted(held)}
    assert all(removals.values()),ref
    cores.append(dict(blocked_group=ref,sufficient_held_entries=sorted(held),
        necessary_to_release_at_least_one=True,core_empty_domains=True,
        single_removal_open_domains=removals,irredundant_in_this_deletion_order=True,
        minimum_cardinality_claim=False))
report=dict(status='IRREDUNDANT_GEOMETRIC_CORES',cores=cores,
    original_fixed_camera_battery_speaker_and_all_edge_rules_retained=True,
    physical_geometry_unchanged=True,complete_board_solution=False,applied=False,
    scope='Empty conservative origin domains give a sufficient geometric conflict certificate under these held exact poses. Each core single-removal opens possible domains; joint placement, functional proximity and nativeDRC still required. No unrestricted design infeasibility claim.',
    source_sha256={str(f.relative_to(R)):sha(f) for f in [Path(__file__),mf,sf,
        R/'scripts/common/whole_placement_solver.py',R/'scripts/common/edge_placement_constraints.py',R/'scripts/common/placement_origins.py']})
(O/'geometry-core.json').write_text(json.dumps(report,indent=2)+'\n')
print('Geometry cores:',[(c['blocked_group'],c['sufficient_held_entries']) for c in cores],flush=True)
