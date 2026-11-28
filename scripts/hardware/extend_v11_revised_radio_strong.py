#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Bounded LNA-orientation branches of the explicitly revised RF27 candidate."""
from pathlib import Path
import hashlib,json,time
from refine_v11_nrf9151_placement import project,rf_closure
from extend_v11_radio_solver import solve_subset
from nrf_placement_audit import audit
R=Path(__file__).resolve().parents[2]
B=R/'hardware/v10/research/nrf9151-packing-extension/spacing-candidate'
F=R/'hardware/v10/research/nrf9151-full-packing'
O=R/'hardware/v10/research/nrf9151-packing-extension/reports'
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
full=read(B/'problem.json');hint=read(B/'initial-hint.json')
seed=read(O/'gnss-steps-19-lna-bypass.json');revision=read(B/'spacing-revision.json')
assert hint['problem_sha256']==sha(B/'problem.json')
assert len(revision['changes'])==3 and seed['status']=='OPTIMAL' and not seed['audit']['violations']
frozen=read(F/'validation.json')['source_sha256'];assert all(sha(R/p)==h for p,h in frozen.items())
refs=rf_closure(full)|{'J701','SW201','SW202','M502'};assert len(refs)==27
p=project(full,refs);poses={v['ref']:v for v in hint['placements'] if v['ref'] in refs}
poses.update({v['ref']:v for v in seed['solution'] if v['ref'] in refs})
files=[Path(__file__),B/'problem.json',B/'initial-hint.json',B/'spacing-revision.json',F/'validation.json',
       O/'gnss-steps-19-lna-bypass.json',O/'revised-lna-side-proof.json']+[R/'scripts'/_script_path(n) for n in [
       'investigate_v11_radio_solver.py','investigate_v11_radio_sides.py',
       'extend_v11_radio_solver.py','extend_v11_lna_sides.py','extend_v11_lna_side_proof.py',
       'refine_v11_nrf9151_placement.py','nrf_placement_audit.py','placement_origins.py',
       'placement_intervals.py','placement_fixed_union.py','placement_symmetry.py',
       'audit_whole_placement.py','functional_placement.py']]
hashes={str(f.relative_to(R)):sha(f) for f in files};results=[]
for lna in [2,0,1,3]:
    branch_poses=dict(poses);branch_poses['U907']=dict(poses['U907'],option=lna)
    started=time.monotonic()
    solution,report=solve_subset(p,branch_poses,refs,seconds=20,workers=4,
        symmetry=False,compact=False,fixed_intervals=True,
        fixed_options={'U901':1,'J701':1,'U907':lna})
    assert all(sha(R/f)==h for f,h in hashes.items())
    assert all(sha(R/f)==h for f,h in frozen.items())
    report.update(entries=len(refs),physical_parts=27,omitted_physical_parts=211,problem=p,
        source_sha256=hashes,elapsed_including_build_seconds=time.monotonic()-started,
        model_revision='Explicit spacing-candidate: three documented3mm project budgets and additional DVP group rotations; other rules unchanged.',
        scope='Restricted original-option-index branch of revised necessary RF27, including original M502. All origins and unlisted options free. This is not the old contradictory model and does not prove whole-board fit.',
        source_seed='Nineteen-entry original-model SAT used only as a soft seed.',
        added_propagation='56 independently certified redundant U907 LNA side implications; reports/revised-lna-side-proof.json',
        full_fit_proven=False,applied=False,physical_test=False,
        RF_ESD_validated=False,prior_frozen_files_preserved=len(frozen))
    if solution:
        report['solution']=list(solution.values());report['audit']=audit(p,report['solution'])
        assert not report['audit']['violations']
    path=O/f'revised-radio27-strong-lna{lna}.json'
    path.write_text(json.dumps(report,indent=2)+'\n')
    results.append(dict(lna_option=lna,status=report['status'],wall_seconds=report.get('wall_seconds'),
        report=str(path.relative_to(R))))
    print('RF27 LNA',lna,report['status'],report.get('wall_seconds'),flush=True)
    if solution:break
(O/'revised-radio27-strong-summary.json').write_text(json.dumps(dict(results=results,source_sha256=hashes,
    full_fit_proven=False,applied=False),indent=2)+'\n')
