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
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/tactile-evpbb-candidate/whole-board-cp'
d=json.loads((O/'problem.json').read_text());es=[e for e in d['entries'] if e['mandatory']]
refs=[e['ref'] for e in es];ids={r:i for i,r in enumerate(refs)}
hint=json.loads((O/'insertion-essential-hint.json').read_text());poses={v['ref']:v for v in hint['placements']}
assert not d['functional_gaps'],'Extend heuristic for functional gaps before using this model'
def rotated_rect(rect,w,h,turns):
    a,b,c,z=rect
    for _ in range(turns):a,b,c,z,w,h=b,w-c,z,w-a,h,w
    return [a,b,c,z]
def rotation_maps(entry,index):
    o=entry['options'][index];result=[]
    points=[v for v in d['functional_points'].values() if v.get('entry')==entry['ref']]
    for turn in [1,2,3]:
        w,h=(o['h'],o['w']) if turn%2 else (o['w'],o['h'])
        boxes=sorted((m['ref'],m['side'],*rotated_rect(m['rect'],o['w'],o['h'],turn)) for m in o['members']+o['shadows'])
        matches=[]
        for j,v in enumerate(entry['options']):
            if (v['w'],v['h'])!=(w,h) or v['side']!=o['side']:continue
            if boxes!=sorted((m['ref'],m['side'],*m['rect']) for m in v['members']+v['shadows']):continue
            valid=True
            for point in points:
                a=point['options'][index];b=point['options'][j];x,y=a['offset_um'];ww,hh=o['w'],o['h']
                for _ in range(turn):x,y,ww,hh=y,ww-x,hh,ww
                if [x,y]!=b['offset_um'] or a['side']!=b['side']:valid=False
            if valid:matches.append(j)
        # Shape-only symmetry can admit several options; functional points above
        # disambiguate polarity when it affects a proximity constraint.
        result.append(matches[0] if matches else -1)
    return result
rotation_checks=[]
out=[str(len(es))]
for e in es:
    out.append(str(len(e['options'])))
    for index,o in enumerate(e['options']):
        maps=rotation_maps(e,index);rotation_checks.append(dict(ref=e['ref'],option=index,maps=maps))
        rs=o['members']+o['shadows'];cells=allowed_origins(d,e,o)
        out.append(' '.join(map(str,[len(rs),len(cells),o['w'],o['h'],*maps])))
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
(O/'rotating-input.txt').write_text('\n'.join(out)+'\n')
(O/'rotating-manifest.json').write_text(json.dumps(dict(refs=refs,scope='55mandatory groups only;128remainingR/C still required',problem_sha256=hashlib.sha256((O/'problem.json').read_bytes()).hexdigest(),source_sha256={str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [Path(__file__),R/'scripts/common/anneal_v11_rotating.cpp',R/'scripts/common/placement_origins.py',O/'rotating-input.txt']}),indent=2)+'\n')
(O/'rotation-maps.json').write_text(json.dumps(dict(checks=rotation_checks,scope='Exact original member/shadow rectangles and all model functional pad offsets; no tolerance relaxation'),indent=2)+'\n')
print('Exported',len(es),'groups with exact fixed-feasible origin cells and',len(d['functional_pairs']),'functional rules.')
