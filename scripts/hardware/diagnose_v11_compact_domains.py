#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Find checked poses whose release opens conservative domains for blocked groups."""
from pathlib import Path
import hashlib,itertools,json
from whole_placement_solver import rectangles
from edge_placement_constraints import allowed_origins
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'nrf9151-compact-complete'
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
source=B/'nrf9151-compact-io-escape/group-problem.json';seedfile=B/'nrf9151-compact-io-escape/reports/extend.json'
m=read(source);entries={e['ref']:e for e in m['entries']};poses={p['ref']:p for p in read(seedfile)['solution']}
blocked=['U501','U708'];records=[]
def domains(released):
    obstacles=dict(m);obstacles['fixed']=m['fixed']+rectangles(m,{r:p for r,p in poses.items() if r not in released})
    return {ref:[dict(option=i,cell=list(cell)) for i,opt in enumerate(entries[ref]['options'])
        for cell in allowed_origins(obstacles,entries[ref],opt)] for ref in blocked}
initial=domains(set());assert all(not initial[r] for r in blocked)
for ref in sorted(poses):
    d=domains({ref})
    if any(d.values()):records.append(dict(released=[ref],domain_cells={r:len(c) for r,c in d.items()},domains=d))
both=[r for r in records if all(r['domain_cells'].values())]
if not both:
    useful={r['released'][0] for r in records}
    for refs in itertools.combinations(sorted(useful),2):
        d=domains(set(refs))
        if all(d.values()):both.append(dict(released=list(refs),domain_cells={r:len(c) for r,c in d.items()},domains=d))
report=dict(status='DOMAIN_DIAGNOSIS',initial_empty_groups=blocked,checked_parts=82,
    single_release_records=records,simultaneous_openings=both,exact_geometry_unchanged=True,
    scope='Domain cells are necessary conservative possibilities, not a joint placement solution. No overlap, proximity and exact diagonal constraints still need solver/audit/nativeDRC.',
    full_fit_proven=False,applied=False,
    source_sha256={str(f.relative_to(R)):sha(f) for f in [Path(__file__),source,seedfile,
        R/'scripts/common/whole_placement_solver.py',R/'scripts/common/edge_placement_constraints.py',R/'scripts/common/placement_origins.py']})
(O/'domain-release.json').write_text(json.dumps(report,indent=2)+'\n')
print('Domain release:',len(records),'single releases affect blockers;',[(r['released'],r['domain_cells']) for r in both])
