#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Search mandatory or whole circuit with unchanged physical model and all parts."""
from pathlib import Path
import argparse,hashlib,json,time
from refine_v11_nrf9151_placement import project
from capacity_placement_solver import solve_subset
from nrf_placement_audit import audit
from edge_placement_constraints import edge_audit
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/nrf9151-edge-placement';O=R/'hardware/v10/research/nrf9151-whole-placement'
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
a=argparse.ArgumentParser();a.add_argument('--mode',choices=['mandatory','all'],default='mandatory');a.add_argument('--seconds',type=int,default=120);a.add_argument('--freeze-radio',action='store_true');a.add_argument('--label',required=True);args=a.parse_args()
p=read(S/'fixture2mm/problem.json');h=read(S/'fixture2mm/initial-hint.json');seed=read(S/'reports/core-sw1-free-charger-mcu4-esim5.json');radio=read(S/'reports/edge-fixture-33.json')
refs={e['ref'] for e in p['entries'] if args.mode=='all' or e['mandatory']};q=project(p,refs)
poses={v['ref']:v for v in h['placements'] if v['ref'] in refs};poses.update({v['ref']:v for v in seed['solution'] if v['ref'] in refs})
frozen={v['ref'] for v in radio['solution']} if args.freeze_radio else set();free=refs-frozen
# Only retain the two already-explored large-body orientations; positions free
# unless the explicitly requested RF-seed branch freezes them.
options={r:i for r,i in {'U901':1,'J701':1}.items() if r in free}
files=[Path(__file__),S/'fixture2mm/problem.json',S/'fixture2mm/initial-hint.json',S/'reports/core-sw1-free-charger-mcu4-esim5.json',S/'reports/edge-fixture-33.json']+[R/'scripts'/_script_path(n) for n in ['capacity_placement_solver.py','placement_area_constraints.py','placement_geometry_symmetry.py','placement_symmetry.py','refine_v11_nrf9151_placement.py','edge_placement_constraints.py','placement_origins.py','placement_intervals.py','placement_fixed_union.py','nrf_placement_audit.py','audit_whole_placement.py','functional_placement.py','investigate_v11_radio_sides.py','extend_v11_lna_sides.py']]
hashes={str(f.relative_to(R)):sha(f) for f in files};started=time.monotonic()
sol,d=solve_subset(q,poses,free,seconds=args.seconds,workers=4,symmetry=True,compact=True,fixed_intervals=True,fixed_options=options)
d.update(source_sha256=hashes,problem=q,entries=len(q['entries']),physical_members=sum(len(e['options'][0]['members']) for e in q['entries']),elapsed_including_build_seconds=time.monotonic()-started,model_unchanged=True,scope='All selected entries compulsory; geometry symmetry only for equal unconstrained groups. Two orientation branches are explicit. Diagnostic mandatory mode is not whole-circuit placement.',all_185_entries=args.mode=='all',full_fit_proven=False,physical_test=False,applied=False)
if sol:
 d['solution']=list(sol.values());d['audit']=audit(q,d['solution']);d['edge_audit']=edge_audit(q,d['solution']);assert not d['audit']['violations'] and not d['edge_audit']['violations']
assert all(sha(R/f)==h for f,h in hashes.items())
(O/'reports'/(args.label+'.json')).write_text(json.dumps(d,indent=2)+'\n');print(args.label,d['status'],d.get('wall_seconds'),'symmetry',d.get('symmetry_classes'),flush=True)
