#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Same full model; staged seed or full search with an optional stricter lattice."""
from pathlib import Path
import argparse,hashlib,json,time
from nrf_energy_placement_solver import solve_subset
from nrf_placement_audit import audit
from refine_v11_nrf9151_placement import project,rf_closure
R=Path(__file__).resolve().parents[2]
B=R/'hardware/v10/research/molex-camera-candidate'
O=R/'hardware/v10/research/nrf9151-full-packing'
read=lambda f:json.loads(f.read_text())
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
a=argparse.ArgumentParser()
a.add_argument('--label',required=True);a.add_argument('--mode',choices=['radio','constrained','all','extend'],required=True)
a.add_argument('--seconds',type=float,default=120);a.add_argument('--grid',type=int,default=1)
a.add_argument('--workers',type=int,default=4);a.add_argument('--seed',type=int,default=47041985)
a.add_argument('--seed-file',type=Path);a.add_argument('--explicit',action='store_true')
args=a.parse_args();assert args.grid>=1 and '/' not in args.label
p=read(B/'problem.json');poses={v['ref']:v for v in read(B/'initial-hint.json')['placements']}
inputs=[B/'problem.json',B/'initial-hint.json',Path(__file__)]+[R/'scripts'/_script_path(n) for n in ['nrf_energy_placement_solver.py','nrf_placement_audit.py','refine_v11_nrf9151_placement.py','placement_origins.py','placement_intervals.py','placement_fixed_union.py','placement_symmetry.py','audit_whole_placement.py','functional_placement.py']]
fixed=set()
if args.seed_file:
 s=read(args.seed_file);assert s['status'] in ['FEASIBLE','OPTIMAL']
 items=s['solution'];refs={v['ref'] for v in items}
 check=audit(project(p,refs),items);assert not check['violations']
 poses.update({v['ref']:v for v in items});inputs.append(args.seed_file.resolve())
 if args.mode=='extend':fixed=refs
if args.mode=='radio':p=project(p,rf_closure(p)|{'SW201','SW202','J701'})
if args.mode=='constrained':
 refs={q['entry'] for q in p['functional_points'].values() if 'entry' in q}
 refs|={r for q in p['functional_gaps'] for r in q['entries']}
 refs|={e['ref'] for e in p['entries'] if e.get('mandatory')}
 p=project(p,refs)
poses={r:v for r,v in poses.items() if r in {e['ref'] for e in p['entries']}}
hashes={str(f.relative_to(R)):sha(f) for f in inputs};start=time.monotonic()
result,record=solve_subset(p,poses,set(poses)-fixed,seconds=args.seconds,workers=args.workers,
 symmetry=True,compact=not args.explicit,fixed_intervals=True,origin_grid_um=args.grid,seed=args.seed)
assert all(sha(R/f)==h for f,h in hashes.items())
record.update(mode=args.mode,entries=len(poses),full_model_entries=185,full_physical_parts=238,
 scope='All185entries/238parts retained' if args.mode in ['all','extend'] else 'Necessary subset used only for seed; omitted other entries',
 restricted_search=args.grid>1 or bool(fixed),frozen_seed_refs=sorted(fixed),source_sha256=hashes,
 full_fit_proven=False,camera_mating_verified=False,full_FPC_path_reserved=False,applied=False,physical_test=False,
 elapsed_total_seconds=time.monotonic()-start)
if result:
 record['solution']=list(result.values());record['audit']=audit(p,record['solution']);assert not record['audit']['violations']
(O/'reports'/(args.label+'.json')).write_text(json.dumps(record,indent=2)+'\n')
print(args.label,record['status'],len(poses),'entries',record.get('wall_seconds'),flush=True)
