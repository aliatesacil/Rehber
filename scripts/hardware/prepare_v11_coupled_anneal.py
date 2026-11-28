#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Export the current mandatory circuit groups and exact fixed-feasible domains."""
from pathlib import Path
import hashlib,json
from placement_origins import allowed_origins
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/precision-probe-candidate/whole-board-cp'
d=json.loads((O/'problem.json').read_text());es=[e for e in d['entries'] if e['mandatory']]
refs=[e['ref'] for e in es];ids={r:i for i,r in enumerate(refs)}
hint=json.loads((O/'insertion-essential-hint.json').read_text());poses={v['ref']:v for v in hint['placements']}
assert not d['functional_gaps'],'Extend heuristic for functional gaps before using this model'
out=[str(len(es))]
for e in es:
    out.append(str(len(e['options'])))
    for o in e['options']:
        rs=o['members']+o['shadows'];cells=allowed_origins(d,e,o)
        out.append(f'{len(rs)} {len(cells)}')
        out.extend(' '.join(map(str,[int(v['side']=='B'),*v['rect']])) for v in rs)
        out.extend(' '.join(map(str,v)) for v in cells)
    pose=poses.get(e['ref'],dict(option=-1,x=0,y=0))
    out.append(f"{pose['option']} {pose['x']} {pose['y']}")
points=d['functional_points'];names=list(points);out.append(str(len(names)))
for point in points.values():
    if 'fixed_um' in point:
        out.extend(['-1 1',' '.join(map(str,[*point['fixed_um'],point['side']]))])
    else:
        assert point['entry'] in ids
        out.append(f"{ids[point['entry']]} {len(point['options'])}")
        out.extend(' '.join(map(str,[*v['offset_um'],v['side']])) for v in point['options'])
out.append(str(len(d['functional_pairs'])))
for pair in d['functional_pairs']:out.append(f"{names.index(pair['from'])} {names.index(pair['to'])} {pair['max_L1_um']-2}")
(O/'coupled-input.txt').write_text('\n'.join(out)+'\n')
(O/'coupled-manifest.json').write_text(json.dumps(dict(refs=refs,scope='55mandatory groups only;128remainingR/C still required',problem_sha256=hashlib.sha256((O/'problem.json').read_bytes()).hexdigest(),source_sha256={str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [Path(__file__),R/'scripts/common/anneal_v11_coupled.cpp',R/'scripts/common/placement_origins.py',O/'coupled-input.txt']}),indent=2)+'\n')
print('Exported',len(es),'groups with exact fixed-feasible origin cells and',len(d['functional_pairs']),'functional rules.')
