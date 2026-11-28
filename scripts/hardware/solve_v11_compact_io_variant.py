#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Conditional exact3-part IO group; all original238 physical parts retained."""
from pathlib import Path
import argparse,hashlib,json,time
from refine_v11_nrf9151_placement import project
from whole_placement_solver import solve_subset
from nrf_placement_audit import audit
from edge_placement_constraints import edge_audit

ROOT=Path(__file__).resolve().parents[2];BASE=ROOT/'hardware/v10/research'
OUT=BASE/'nrf9151-compact-io-escape';(OUT/'reports').mkdir(exist_ok=True)
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
ap=argparse.ArgumentParser();ap.add_argument('--mode',choices=['extend','all','mandatory'],default='extend');ap.add_argument('--seconds',type=int,default=120);args=ap.parse_args()
problemfile=OUT/'group-problem.json';model=read(problemfile)
seedfile=BASE/'nrf9151-edge-placement/reports/core-sw1-free-charger-mcu4-esim5.json';seed=read(seedfile)
hintfile=BASE/'nrf9151-edge-placement/fixture2mm/initial-hint.json';hints=read(hintfile)
if args.mode=='extend':refs={s['ref'] for s in seed['solution']}|{'U101'}
else:refs={e['ref'] for e in model['entries'] if args.mode=='all' or e['mandatory']}
q=project(model,refs);poses={v['ref']:v for v in hints['placements'] if v['ref'] in refs}
poses.update({v['ref']:v for v in seed['solution'] if v['ref'] in refs})
poses['U101']=dict(ref='U101',x=24000,y=3000,option=0)
free={'U101'} if args.mode=='extend' else refs
options={} if args.mode=='extend' else {'U901':1,'J701':1}
files=[Path(__file__),problemfile,seedfile,hintfile]+[ROOT/'scripts'/_script_path(n) for n in ['whole_placement_solver.py','refine_v11_nrf9151_placement.py','placement_geometry_symmetry.py','placement_symmetry.py','edge_placement_constraints.py','nrf_placement_audit.py','placement_intervals.py','placement_origins.py','placement_fixed_union.py','investigate_v11_radio_sides.py','extend_v11_lna_sides.py']]
hashes={str(f.relative_to(ROOT)):sha(f) for f in files};started=time.monotonic()
solution,d=solve_subset(q,poses,free,seconds=args.seconds,workers=4,symmetry=args.mode!='extend',compact=True,fixed_intervals=True,fixed_options=options)
d.update(problem=q,variant=True,entries=len(q['entries']),physical_members=sum(len(e['options'][0]['members']) for e in q['entries']),
 source_sha256=hashes,elapsed_including_build_seconds=time.monotonic()-started,applied=False,full_fit_proven=False,firmware_changed=False,manufacturing_qualified=False,
 scope='Conditional EX1 +2retained decouplers. Extend mode freezes validated79-part subset; all mode selects complete183entries/236members+2fixedparts. Large module/socket orientation branch explicit. Capacitor proximity/native-edge rules retained. Local escape not a full routability proof.')
if solution:
 d['solution']=list(solution.values());d['audit']=audit(q,d['solution']);d['edge_audit']=edge_audit(q,d['solution'])
 assert not d['audit']['violations'] and not d['edge_audit']['violations']
assert all(sha(ROOT/f)==h for f,h in hashes.items())
(OUT/'reports'/(args.mode+'.json')).write_text(json.dumps(d,indent=2)+'\n')
print(args.mode,d['status'],'physical members',d['physical_members'],'seconds',d.get('wall_seconds'),flush=True)
