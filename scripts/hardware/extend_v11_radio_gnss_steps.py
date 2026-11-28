#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Resolve GNSS matching geometry one coupled group at a time, original model."""
from pathlib import Path
import hashlib,json,time
from refine_v11_nrf9151_placement import project,rf_closure
from investigate_v11_radio_solver import solve_subset
from nrf_placement_audit import audit
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research/molex-camera-candidate'
F=R/'hardware/v10/research/nrf9151-full-packing'
O=R/'hardware/v10/research/nrf9151-packing-extension/reports'
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
full=read(B/'problem.json');hint=read(B/'initial-hint.json')
seed=read(O/'incremental-16-power-input.json');frozen=read(F/'validation.json')['source_sha256']
assert all(sha(R/p)==h for p,h in frozen.items())
assert seed['status']=='OPTIMAL' and not seed['audit']['violations']
files=[Path(__file__),B/'problem.json',B/'initial-hint.json',F/'validation.json',
    O/'incremental-16-power-input.json']+[R/'scripts'/_script_path(n) for n in [
    'investigate_v11_radio_solver.py','investigate_v11_radio_sides.py',
    'refine_v11_nrf9151_placement.py','nrf_placement_audit.py','placement_origins.py',
    'placement_intervals.py','placement_fixed_union.py','placement_symmetry.py',
    'audit_whole_placement.py','functional_placement.py']]
hashes={str(f.relative_to(R)):sha(f) for f in files}
refs=set(seed['free_refs']);poses={v['ref']:v for v in hint['placements']}
poses.update({v['ref']:v for v in seed['solution']})
# LNA option1 has pin8 facing above. Lift the candidate off the top edge so
# L901 can fit. This is a soft hint only; the solver can move/rotate every part.
poses['U907']=dict(poses['U907'],y=poses['U907']['y']+1500)
stages=[('lna-match',{'L901'},15),('lna-bypass',{'C923','C924'},20),
    ('lna-input',{'R918','C927'},25),('gnss-connector',{'J901','D901','C926'},30),
    ('lte-match',{'C928','C929'},20),('read-control',{'SW201'},15)]
target=rf_closure(full)|{'J701','SW201','SW202','M502'};assert len(target)==27
summary=[]
for label,added,seconds in stages:
    refs|=added;p=project(full,refs);started=time.monotonic()
    solution,report=solve_subset(p,{r:poses[r] for r in refs},refs,seconds=seconds,workers=4,
        symmetry=False,compact=False,fixed_intervals=True,fixed_options={'U901':1,'J701':1})
    assert all(sha(R/f)==h for f,h in hashes.items())
    assert all(sha(R/f)==h for f,h in frozen.items())
    report.update(stage=label,added_entries=sorted(added),entries=len(refs),physical_parts=len(refs),
        omitted_physical_parts=238-len(refs),problem=p,source_sha256=hashes,
        elapsed_including_build_seconds=time.monotonic()-started,
        scope='Restricted original module/camera option1 necessary subset. All origins and other options remain free. Original M502, electrical limits and geometry retained.',
        seed_scope='Original16 SAT plus a 1.5mm LNA soft displacement for the first stage; preceding SAT poses are soft hints thereafter.',
        full_fit_proven=False,applied=False,physical_test=False,
        original_motor_region_retained=True,prior_frozen_files_preserved=len(frozen))
    if solution:
        report['solution']=list(solution.values());report['audit']=audit(p,report['solution'])
        assert not report['audit']['violations'];poses.update(solution)
    path=O/f'gnss-steps-{len(refs):02d}-{label}.json'
    path.write_text(json.dumps(report,indent=2)+'\n')
    summary.append(dict(stage=label,entries=len(refs),status=report['status'],
        wall_seconds=report.get('wall_seconds'),report=str(path.relative_to(R))))
    print(label,len(refs),report['status'],report.get('wall_seconds'),flush=True)
    if not solution:break
if len(summary)==len(stages) and summary[-1]['status'] in ('OPTIMAL','FEASIBLE'):assert refs==target
(O/'gnss-steps-summary.json').write_text(json.dumps(dict(results=summary,source_sha256=hashes,
    target_entries=sorted(target),full_fit_proven=False,applied=False),indent=2)+'\n')
