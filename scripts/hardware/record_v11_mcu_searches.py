#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Record completed MCU search outcomes and their exact restricted scope."""
from pathlib import Path
import json,hashlib
ROOT=Path(__file__).resolve().parents[2];base=ROOT/'hardware/v10/research';folders=[base/n for n in ['mcu-bypass-placement','mcu-bypass-vdda2']]
inputs={}
for folder in folders:
 for path in (folder/'whole-board-cp').glob('*.json'):inputs[hashlib.sha256(path.read_bytes()).hexdigest()]=path
for folder in folders:
 rows=[]
 for path in sorted((folder/'whole-board-cp').glob('solution-*.json')):
  d=json.loads(path.read_text());problem=inputs[d['problem_sha256']];p=json.loads(problem.read_text())
  row={k:d.get(k) for k in ['status','elapsed_seconds','time_limit_seconds','essential_only','placement_grid_um','hint_options_locked','functional_pairs','placed_entries','problem_sha256','anchor_sha256','hint_sha256']}
  row.update(result_file=str(path.relative_to(ROOT)),result_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),problem_file=str(problem.relative_to(ROOT)),entries_in_model=len(p['entries']),model_scope=p['functional_scope'],full_fit_proven=False)
  for key in ['anchor_sha256','hint_sha256']:
   if d.get(key):assert d[key] in inputs,(path,key)
  row['interpretation']='Only the exported restricted model is infeasible; not a physical impossibility proof' if d['status']=='INFEASIBLE' else ('No conclusion within time limit' if d['status']=='UNKNOWN' else 'Coordinates found for the stated model only; essential-only constant objective is not full-board optimality')
  rows.append(row)
 (folder/'search-history.json').write_text(json.dumps(dict(scope='Completed recorded searches; no inferred running jobs or physical qualification',runs=rows,full_fit_proven=False),indent=2)+'\n')
 print(folder.name,len(rows),'completed results recorded')
