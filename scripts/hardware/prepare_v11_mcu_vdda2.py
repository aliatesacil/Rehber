#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Separate project-limit variant: two VDDA caps within2mm, unchanged native parts."""
from pathlib import Path
import hashlib,json,copy
ROOT=Path(__file__).resolve().parents[2];BASE=ROOT/'hardware/v10/research/mcu-bypass-placement/whole-board-cp';OUT=ROOT/'hardware/v10/research/mcu-bypass-vdda2/whole-board-cp';OUT.mkdir(parents=True,exist_ok=True)
source=BASE/'problem.json';d=json.loads(source.read_text());changed=[]
for rule in d['functional_pairs']:
 if rule['to'] in ['C204:1','C205:1']:
  assert rule['max_L1_um']==1500;rule['max_L1_um']=2000;changed.append(rule['to'])
assert len(changed)==2
d['functional_scope']='Clock/GNSS plus MCU proximity; C204/C205 project L1 targets2mm, other limits unchanged. No routing, ground, RF, effective capacitance or physical qualification.'
d['design_variant']='Only two project-assumed VDDA proximity limits changed1500->2000um; not a manufacturer limit or approval'
for f in [source,Path(__file__)]:d['source_sha256'][str(f.relative_to(ROOT))]=hashlib.sha256(f.read_bytes()).hexdigest()
problem=OUT/'problem.json';problem.write_text(json.dumps(d,indent=2)+'\n');sha=hashlib.sha256(problem.read_bytes()).hexdigest()
cluster=json.loads((BASE/'solution-clock-vdda2-fixed.json').read_text());assert cluster['status'] in ['FEASIBLE','OPTIMAL']
h=json.loads((BASE/'essential-hint.json').read_text());chosen={c['ref']:c for c in h['placements']};chosen.update({c['ref']:c for c in cluster['placements']});h['placements']=list(chosen.values());h['unplaced']=sorted({e['ref'] for e in d['entries']}-set(chosen));h['problem_sha256']=sha;h['scope']='64mandatory hints with12partMCUclock cluster; overlaps withothergroupsnotexcluded, not a full feasible result';(OUT/'initial-hint.json').write_text(json.dumps(h,indent=2)+'\n')
a=json.loads((BASE/'essential-anchor.json').read_text());a['problem_sha256']=sha;(OUT/'essential-anchor.json').write_text(json.dumps(a,indent=2)+'\n')
print('Separate2mm VDDA variant;64mandatory,16pairs;allfootprintsunchanged')
