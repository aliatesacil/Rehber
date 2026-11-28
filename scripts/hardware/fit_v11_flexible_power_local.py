#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Exact collision-free origin domains for U2 with all other entries held fixed."""
from pathlib import Path
import copy,hashlib,json,time
from placement_origins import allowed_origins
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/lte-flexible-power';cp=O/'whole-board-cp'
d=json.loads((cp/'problem.json').read_text());h=json.loads((cp/'initial-hint.json').read_text());es={e['ref']:e for e in d['entries']};local=copy.deepcopy(d)
assert not any(v.get('entry')=='U2' for v in d['functional_points'].values())
for pose in h['placements']:
 if pose['ref']=='U2':continue
 option=es[pose['ref']]['options'][pose['option']]
 for v in option['members']+option['shadows']:
  a,b,c,z=v['rect'];local['fixed'].append(dict(ref=v['ref'],side=v['side'],rect=[a+pose['x'],b+pose['y'],c+pose['x'],z+pose['y']]))
start=time.monotonic();domains=[]
for index,option in enumerate(es['U2']['options']):
 cells=allowed_origins(local,es['U2'],option)
 domains.append(dict(option=index,shape=option.get('local_shape','original'),origin_cells=cells))
report=dict(scope='Exact fixed-obstacle U2 origin domains only; all other182entries held at prior55overlap hint. Other mutual overlaps are not repaired.',options=domains,feasible_options=sum(bool(v['origin_cells']) for v in domains),elapsed_seconds=time.monotonic()-start,full_fit_proven=False,source_sha256={str(f.relative_to(R)):hashlib.sha256(f.read_bytes()).hexdigest() for f in [cp/'problem.json',cp/'initial-hint.json',Path(__file__),R/'scripts/common/placement_origins.py']})
(O/'fixed-neighbor-check.json').write_text(json.dumps(report,indent=2)+'\n');print(report['feasible_options'],'of48 U2 options have fixed-neighbor origins')
