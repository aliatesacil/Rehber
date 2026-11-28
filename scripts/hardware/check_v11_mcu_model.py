#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Audit full-BOM model preservation and rejection of invalid MCU placements."""
from pathlib import Path
import json,hashlib,copy
from functional_placement import check_functional_solution
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'hardware/v10/research/mcu-bypass-placement';P=OUT/'whole-board-cp'
a=json.loads((ROOT/'hardware/v10/research/functional-neighborhood/whole-board-cp/problem.json').read_text());b=json.loads((P/'problem.json').read_text())
assert len(a['entries'])==len(b['entries'])==202
old={e['ref']:e for e in a['entries']};new={e['ref']:e for e in b['entries']};assert old.keys()==new.keys()
changed=[]
for ref,e in new.items():
 q=copy.deepcopy(e);q['mandatory']=old[ref]['mandatory'];assert q==old[ref],ref
 if e['mandatory']!=old[ref]['mandatory']:assert e['mandatory'];changed.append(ref)
assert set(changed)=={'C202','C203','C204','C205','C206','C207','C208'}
for key in ['fixed','exclusions','functional_gaps']:assert a[key]==b[key],key
assert b['functional_pairs'][:7]==a['functional_pairs'] and len(b['functional_pairs'])==16
assert all(b['functional_points'][k]==v for k,v in a['functional_points'].items())
for rel,sha in b['source_sha256'].items():assert hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()==sha,rel
cluster=json.loads((P/'cluster-problem.json').read_text());r=json.loads((P/'solution-cluster.json').read_text());check_functional_solution(cluster,r)
assert len(r['placements'])==8 and not r['unplaced']
def rejected(result):
 try:check_functional_solution(cluster,result)
 except (AssertionError,KeyError):return True
 return False
bad=copy.deepcopy(r);next(c for c in bad['placements'] if c['ref']=='C202')['x']+=5000;assert rejected(bad)
bad=copy.deepcopy(r);c=next(c for c in bad['placements'] if c['ref']=='C203');point=cluster['functional_points']['C203:1'];side=point['options'][c['option']]['side'];c['option']=next(i for i,o in enumerate(point['options']) if o['side']!=side);assert rejected(bad)
bad=copy.deepcopy(r);bad['placements']=[c for c in bad['placements'] if c['ref']!='C208'];assert rejected(bad)
report=dict(scope='Full problem preservation plus isolated MCU geometry fault injection; not full placement or physical test',entries_preserved=202,newly_mandatory_caps=sorted(changed),mandatory_entries=sum(e['mandatory'] for e in b['entries']),functional_pairs=16,old_seven_pairs_and_gap_unchanged=True,all_native_options_fixed_obstacles_and_exclusions_unchanged=True,source_hashes_match=True,isolated_negative_cases=['C202 moved5mm away','C203 wrong face','C208 missing'],rejected_cases=3,problem_sha256=hashlib.sha256((P/'problem.json').read_bytes()).hexdigest(),full_fit_proven=False)
(OUT/'model-check.json').write_text(json.dumps(report,indent=2)+'\n');print('202entries preserved;64mandatory;16pairs;3invalid MCU placements rejected')
