#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Explicit provisional motor-lead mechanical variant; never edits the baseline."""
from pathlib import Path
import argparse,copy,hashlib,json
from refine_v11_nrf9151_placement import project,rf_closure
from nrf_rf_strong_solver import solve_subset
from nrf_placement_audit import audit
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research/molex-camera-candidate'
O=R/'hardware/v10/research/nrf9151-full-packing'
a=argparse.ArgumentParser();a.add_argument('--seconds',type=float,default=60)
a.add_argument('--mode',choices=['core','radio','constrained'],default='core')
a.add_argument('--free-radio',action='store_true');args=a.parse_args()
p=json.loads((B/'problem.json').read_text());old=copy.deepcopy(p)
e=next(e for e in p['entries'] if e['ref']=='M502')
e['region']=[40000,27000,43854,31854]
# Deliberately conservative XY allocation at the underside. The lead diameter,
# solder bend, corner bend radius, insulation and vertical stack are UNQUALIFIED.
# The model does not assert these two rectangles constitute a buildable harness.
p['fixed'] += [dict(ref='M502_WIRE_HORIZONTAL',side='B',rect=[43854,27000,45000,31854],
                   kind='Provisional two-lead transition allocation; not a qualified wire path',fixed=True),
               dict(ref='M502_WIRE_VERTICAL',side='B',rect=[44100,20000,45000,31854],
                   kind='Provisional 0.9mm-wide allocation toward existing right wall passage',fixed=True)]
refs={'U901','C903','C904','C905','C907','U907','C925','R919','J902','J701','M502','SW202'}
if args.mode=='radio':refs=rf_closure(p)|{'J701','M502','SW201','SW202'}
if args.mode=='constrained':
 refs={e['ref'] for e in p['entries'] if e.get('mandatory')}
 refs|={q['entry'] for q in p['functional_points'].values() if 'entry' in q}
 refs|={r for q in p['functional_gaps'] for r in q['entries']}
p=project(p,refs)
poses={v['ref']:v for v in json.loads((B/'initial-hint.json').read_text())['placements'] if v['ref'] in refs}
anchors={'U901':dict(ref='U901',option=0,x=31250,y=9404),
 'J701':dict(ref='J701',option=0,x=23000,y=2000),
 'M502':dict(ref='M502',option=0,x=40000,y=27000)}
poses.update(anchors);frozen={'M502'} if args.free_radio else set(anchors)
inputs=[Path(__file__),B/'problem.json',B/'initial-hint.json']+[R/'scripts'/_script_path(n) for n in [
 'nrf_rf_strong_solver.py','refine_v11_nrf9151_placement.py','nrf_placement_audit.py',
 'placement_origins.py','placement_intervals.py','placement_fixed_union.py','placement_symmetry.py',
 'audit_whole_placement.py','functional_placement.py']]
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();hashes={str(f.relative_to(R)):sha(f) for f in inputs}
s,r=solve_subset(p,poses,refs-frozen,seconds=args.seconds,workers=4,symmetry=False,compact=False,fixed_intervals=True)
assert all(sha(R/f)==h for f,h in hashes.items())
r.update(problem=p,entries=len(refs),variant=True,baseline_changed=False,source_sha256=hashes,
 original_M502_region_um=next(e['region'] for e in old['entries'] if e['ref']=='M502'),
 new_M502_region_um=next(e['region'] for e in p['entries'] if e['ref']=='M502'),
 scope='Explicit relocated right motor termination and provisional wire rectangles; restricted subset only',
 wire_path_qualified=False,wire_diameter_qualified=False,vertical_stack_qualified=False,
 full_fit_proven=False,applied=False,physical_test=False)
if s:
 r['solution']=list(s.values());r['audit']=audit(p,r['solution']);assert not r['audit']['violations']
label='lower-motor-'+args.mode+('-free-radio' if args.free_radio else '-anchors')
(O/'reports'/(label+'.json')).write_text(json.dumps(r,indent=2)+'\n')
print(label,r['status'],len(refs),'entries',r.get('wall_seconds'),flush=True)
