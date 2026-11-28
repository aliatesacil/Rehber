#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Extend the revised RF witness; preserve every parent reservation and rule."""
import argparse,hashlib,json,time
from pathlib import Path
from refine_v11_nrf9151_placement import project
from edge_placement_solver import solve_subset
from edge_placement_constraints import edge_audit
from nrf_placement_audit import audit
R=Path(__file__).resolve().parents[2]
B=R/'hardware/v10/research/nrf9151-edge-placement'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda p:json.loads(p.read_text())
a=argparse.ArgumentParser();a.add_argument('--mode',choices=['debug','mandatory','all'],default='debug');a.add_argument('--seconds',type=int,default=60);a.add_argument('--seed',default='edge-fixture-33.json');a.add_argument('--label');a.add_argument('--freeze-radio',action='store_true');args=a.parse_args()
p=read(B/'fixture2mm/problem.json');hint=read(B/'fixture2mm/initial-hint.json')
seedfile=B/'reports'/args.seed;seed=read(seedfile)
assert seed['solution'] and not seed['audit']['violations']
refs={v['ref'] for v in seed['solution']}|{'NRF_DEBUG'}
if args.mode=='mandatory':refs|={e['ref'] for e in p['entries'] if e['mandatory']}
if args.mode=='all':refs={e['ref'] for e in p['entries']}
q=project(p,refs);poses={v['ref']:v for v in hint['placements'] if v['ref'] in refs}
poses.update({v['ref']:v for v in seed['solution'] if v['ref'] in refs})
poses['SW202']=dict(ref='SW202',option=0,x=23323,y=17398)
free=refs-({v['ref'] for v in seed['solution']} if args.freeze_radio else set())
files=[Path(__file__),seedfile,B/'fixture2mm/problem.json',B/'fixture2mm/initial-hint.json']+[R/'scripts'/_script_path(n) for n in ['refine_v11_nrf9151_placement.py','edge_placement_solver.py','edge_placement_constraints.py','extend_v11_lna_sides.py','investigate_v11_radio_sides.py','nrf_placement_audit.py','placement_origins.py','placement_intervals.py','placement_fixed_union.py','placement_symmetry.py','audit_whole_placement.py','functional_placement.py']]
hashes={str(f.relative_to(R)):sha(f) for f in files}
started=time.monotonic()
sol,rep=solve_subset(q,poses,free,seconds=args.seconds,workers=4,symmetry=True,compact=True,fixed_intervals=True,fixed_options={r:i for r,i in {'U901':1,'J701':1}.items() if r in free})
rep.update(problem=q,source_sha256=hashes,entries=len(refs),physical_parts=sum(len(e['options'][0]['members']) for e in q['entries']),full_fit_proven=False,applied=False,physical_test=False,RF_ESD_validated=False,elapsed_including_build_seconds=time.monotonic()-started,scope='Revised model with explicitly recorded frozen poses/orientation branches; a restricted search cannot exclude unrestricted full-board feasibility.')
if sol:
 rep['solution']=list(sol.values());rep['audit']=audit(q,rep['solution']);assert not rep['audit']['violations'],rep['audit']['violations']
 rep['edge_audit']=edge_audit(q,rep['solution']);assert not rep['edge_audit']['violations'],rep['edge_audit']['violations']
 rep['all_238_modeled_bodies_fit']=len(refs)==len(p['entries'])
assert all(sha(R/f)==h for f,h in hashes.items())
label=args.label or f'edge-fixture-{args.mode}-{len(refs)}'
(B/'reports'/(label+'.json')).write_text(json.dumps(rep,indent=2)+'\n')
print(label,rep['status'],rep.get('wall_seconds'),rep.get('domain_empty_refs'),flush=True)
