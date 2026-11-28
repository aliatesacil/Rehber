#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Necessary-subset diagnosis; never substitute it for a full-board solution."""
from pathlib import Path
import argparse,copy,hashlib,json
from nrf_placement_solver import solve_subset
from nrf_placement_audit import audit
R=Path(__file__).resolve().parents[2]
BASE=R/'hardware/v10/research/nrf9151-placement/relocated-stop'
OUT=R/'hardware/v10/research/nrf9151-placement-refinement'
read=lambda p:json.loads(p.read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
CORE={'C904','C925','J701','J902','R919','U901','U907'}

def project(problem,refs):
    q=copy.deepcopy(problem)
    q['entries']=[e for e in problem['entries'] if e['ref'] in refs]
    q['functional_points']={k:v for k,v in problem['functional_points'].items()
                            if v.get('entry') in refs or 'fixed_um' in v}
    q['functional_pairs']=[a for a in problem['functional_pairs']
                           if a['from'] in q['functional_points'] and a['to'] in q['functional_points']]
    q['functional_gaps']=[a for a in problem['functional_gaps'] if set(a['entries'])<=refs]
    q['hard_nonoverlap_pairs']=[a for a in problem['hard_nonoverlap_pairs'] if set(a)<=refs]
    q['functional_clusters']=[a for a in problem.get('functional_clusters',[]) if set(a)<=refs]
    return q

def rf_closure(problem):
    refs={'U901'}
    while True:
        before=set(refs)
        for rule in problem['functional_pairs']:
            a=problem['functional_points'][rule['from']].get('entry')
            b=problem['functional_points'][rule['to']].get('entry')
            if rule.get('same_face',True) and (a in refs or b in refs):refs|={a,b}
        if before==refs:return refs

def run(problem,hint,refs,label,seconds=30,compact=True,workers=8):
    q=project(problem,refs);poses={a['ref']:a for a in hint['placements'] if a['ref'] in refs}
    result,record=solve_subset(q,poses,refs,seconds=seconds,symmetry=False,
                               compact=compact,fixed_intervals=True,workers=workers)
    record.update(problem=q,scope='Necessary subset only; omitted other entries. A valid UNSAT subset excludes the full parent model, not every possible hardware design.',
        source_problem_sha256=sha(BASE/'problem.json'),full_fit_proven=False,applied=False,
        source_sha256={str(p.relative_to(R)):sha(p) for p in [Path(__file__),BASE/'problem.json',BASE/'initial-hint.json',
            R/'scripts/common/nrf_placement_solver.py',R/'scripts/common/nrf_placement_audit.py']})
    if result:
        record['solution']=list(result.values());record['audit']=audit(q,record['solution'])
        assert not record['audit']['violations']
    (OUT/'reports'/(label+'.json')).write_text(json.dumps(record,indent=2)+'\n')
    print(label,record['status'],record.get('wall_seconds'),flush=True)
    return record

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--mode',choices=['core','radio'],required=True)
    args=parser.parse_args();p=read(BASE/'problem.json');h=read(BASE/'initial-hint.json')
    assert h['problem_sha256']==sha(BASE/'problem.json');(OUT/'reports').mkdir(parents=True,exist_ok=True)
    if args.mode=='core':
        run(p,h,CORE,'seven-core-compact',30,True)
        run(p,h,CORE,'seven-core-explicit',30,False)
        for ref in sorted(CORE):run(p,h,CORE-{ref},'seven-minus-'+ref,15,True)
    else:
        refs=rf_closure(p)|{'SW201','SW202'};assert len(refs)==25
        run(p,h,refs,'radio-cell',90,True)
