#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Incremental exact RF placement; original motor included at every stage."""
from pathlib import Path
import hashlib,json,time
from refine_v11_nrf9151_placement import project,rf_closure
from investigate_v11_radio_solver import solve_subset
from nrf_placement_audit import audit
R=Path(__file__).resolve().parents[2]
B=R/'hardware/v10/research/molex-camera-candidate'
F=R/'hardware/v10/research/nrf9151-full-packing'
O=R/'hardware/v10/research/nrf9151-packing-extension/reports'
O.mkdir(parents=True,exist_ok=True)
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
full=read(B/'problem.json');hint=read(B/'initial-hint.json')
seed=read(F/'reports/investigate-radio-module1-camera1.json')
frozen=read(F/'validation.json')['source_sha256']
assert all(sha(R/p)==h for p,h in frozen.items())
assert hint['problem_sha256']==sha(B/'problem.json')
assert seed['status']=='OPTIMAL' and not seed['audit']['violations']
files=[Path(__file__),B/'problem.json',B/'initial-hint.json',F/'validation.json',
    F/'reports/investigate-radio-module1-camera1.json']+[R/'scripts'/_script_path(n) for n in [
    'investigate_v11_radio_solver.py','investigate_v11_radio_sides.py',
    'refine_v11_nrf9151_placement.py','nrf_placement_audit.py','placement_origins.py',
    'placement_intervals.py','placement_fixed_union.py','placement_symmetry.py',
    'audit_whole_placement.py','functional_placement.py']]
hashes={str(f.relative_to(R)):sha(f) for f in files}
refs=set(seed['free_refs']);poses={v['ref']:v for v in hint['placements']}
poses.update({v['ref']:v for v in seed['solution']})
stages=[('c906',{'C906'},15),('power-input',{'C901','C902','FB901'},25),
    ('gnss-input',{'C923','C924','L901','R918','J901','D901','C926','C927'},40),
    ('lte-match',{'C928','C929'},30),('read-control',{'SW201'},30)]
target=rf_closure(full)|{'J701','SW201','SW202','M502'}
assert len(target)==27
summary=[]
for label,added,seconds in stages:
    refs|=added;assert 'M502' in refs
    p=project(full,refs);start=time.monotonic()
    solution,report=solve_subset(p,{r:poses[r] for r in refs},refs,
        seconds=seconds,workers=4,symmetry=False,compact=False,fixed_intervals=True,
        fixed_options={'U901':1,'J701':1})
    assert all(sha(R/f)==h for f,h in hashes.items())
    assert all(sha(R/f)==h for f,h in frozen.items())
    report.update(stage=label,added_entries=sorted(added),entries=len(refs),
        physical_parts=len(refs),omitted_physical_parts=238-len(refs),problem=p,
        source_sha256=hashes,elapsed_including_build_seconds=time.monotonic()-start,
        source_seed='Original twelve-entry SAT and preceding successful stage supply soft poses only.',
        scope='Restricted original U901/J701 option1 necessary-subset search. All selected origins and remaining options free. Original M502 included. Geometry, proximity limits and fixed reservations unchanged.',
        full_fit_proven=False,applied=False,physical_test=False,
        original_motor_region_retained=True,prior_frozen_files_preserved=len(frozen))
    if solution:
        report['solution']=list(solution.values());report['audit']=audit(p,report['solution'])
        assert not report['audit']['violations']
        poses.update(solution)
    path=O/f'incremental-{len(refs):02d}-{label}.json'
    path.write_text(json.dumps(report,indent=2)+'\n')
    summary.append(dict(stage=label,entries=len(refs),status=report['status'],
        wall_seconds=report.get('wall_seconds'),report=str(path.relative_to(R))))
    print(label,len(refs),report['status'],report.get('wall_seconds'),flush=True)
    if not solution:break
if len(summary)==len(stages) and summary[-1]['status'] in ('OPTIMAL','FEASIBLE'):
    assert refs==target
(O/'incremental-summary.json').write_text(json.dumps(dict(results=summary,source_sha256=hashes,
    target_entries=sorted(target),full_fit_proven=False,applied=False),indent=2)+'\n')
