#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent lower-bound certificate and exact two-entry connector checks."""
from pathlib import Path
import hashlib,json,time
from refine_v11_nrf9151_placement import project
from nrf_rf_strong_solver import solve_subset
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research/molex-camera-candidate'
F=R/'hardware/v10/research/nrf9151-full-packing'
O=R/'hardware/v10/research/nrf9151-packing-extension/reports'
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
full=read(B/'problem.json');hint=read(B/'initial-hint.json')
entries={e['ref']:e for e in full['entries']};points=full['functional_points']
frozen=read(F/'validation.json')['source_sha256']
assert all(sha(R/p)==h for p,h in frozen.items())
files=[Path(__file__),B/'problem.json',B/'initial-hint.json',F/'validation.json']+[
    R/'scripts'/_script_path(n) for n in ['nrf_rf_strong_solver.py','refine_v11_nrf9151_placement.py',
    'nrf_placement_audit.py','placement_origins.py','placement_intervals.py',
    'placement_fixed_union.py','placement_symmetry.py','audit_whole_placement.py',
    'functional_placement.py']]
hashes={str(f.relative_to(R)):sha(f) for f in files};records=[]
for connector,partner in [('J901','D901'),('J901','C926'),('J902','C929')]:
    aname=connector+':1';bname=partner+':1'
    matches=[r for r in full['functional_pairs'] if {r['from'],r['to']}=={aname,bname}]
    assert len(matches)==1;rule=matches[0];assert rule.get('same_face',True)
    ae=entries[connector];be=entries[partner];ap=points[aname];bp=points[bname]
    rows=[]
    for ai,ao in enumerate(ae['options']):
        assert len(ao['members'])==1 and ao['members'][0]['rect']==[0,0,ao['w'],ao['h']]
        ax,ay=ap['options'][ai]['offset_um'];assert 0<=ax<=ao['w'] and 0<=ay<=ao['h']
        for bi,bo in enumerate(be['options']):
            if ap['options'][ai]['side']!=bp['options'][bi]['side']:continue
            assert len(bo['members'])==1 and bo['members'][0]['rect']==[0,0,bo['w'],bo['h']]
            bx,by=bp['options'][bi]['offset_um'];assert 0<=bx<=bo['w'] and 0<=by<=bo['h']
            # Translate connector to the origin. Same-face nonoverlap forces
            # at least one of these separations. Dropping the other axis and
            # all other obstacles can only decrease the minimum L1 distance.
            lower=[ax+bo['w']-bx,ao['w']-ax+bx,ay+bo['h']-by,ao['h']-ay+by]
            rows.append(dict(connector_option=ai,partner_option=bi,face=ap['options'][ai]['side'],
                minimum_L1_by_partner_side_um=dict(zip(['left','right','above','below'],lower)),
                minimum_L1_um=min(lower)))
    minimum=min(r['minimum_L1_um'] for r in rows);limit=rule['max_L1_um']-2
    assert len(rows)==32 and minimum>limit
    refs={connector,partner};p=project(full,refs)
    poses={v['ref']:v for v in hint['placements'] if v['ref'] in refs}
    started=time.monotonic()
    solution,report=solve_subset(p,poses,refs,seconds=5,workers=4,
        symmetry=False,compact=False,fixed_intervals=True)
    assert solution is None
    report.update(entries=2,physical_parts=2,omitted_physical_parts=236,problem=p,
        original_rule=rule,analytic_global_minimum_L1_um=minimum,required_maximum_L1_um=limit,
        original_option_pair_table=rows,all_original_options_retained=True,all_poses_free=True,
        analytic_status='INFEASIBLE',
        proof='Same-face nonoverlap requires a separating rectangle side. Enumerating all32 compatible original option pairs and all4 sides yields a lower bound greater than the original L1 limit, even when board bounds, fixed obstacles and every other component are omitted.',
        source_sha256=hashes,elapsed_including_build_seconds=time.monotonic()-started,
        scope='Exact necessary pair of the original placement model. The unchanged parent is infeasible due to this project proximity rule versus original occupied courtyard. This does not establish hardware impossibility or authorize a rule change.',
        full_fit_proven=False,applied=False,physical_test=False,
        prior_frozen_files_preserved=len(frozen))
    path=O/f'connector-pair-{connector}-{partner}.json'
    path.write_text(json.dumps(report,indent=2)+'\n')
    records.append(dict(connector=connector,partner=partner,solver_status=report['status'],
        analytic_status='INFEASIBLE',minimum_L1_um=minimum,required_max_L1_um=limit,
        report=str(path.relative_to(R))))
    print(connector,partner,report['status'],minimum,'>',limit,flush=True)
assert all(sha(R/f)==h for f,h in hashes.items())
assert all(sha(R/f)==h for f,h in frozen.items())
(O/'connector-pair-proof-summary.json').write_text(json.dumps(dict(results=records,
    source_sha256=hashes,original_placement_model_status='INFEASIBLE',
    scope='Original model only; numeric limits are project assumptions, not established hardware physical limits.',
    full_fit_proven=False,applied=False),indent=2)+'\n')
