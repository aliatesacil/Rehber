#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Exact two-rectangle domain proof with a fixed STOP; independent of CP-SAT."""
from pathlib import Path
import copy,hashlib,json
from placement_origins import allowed_origins
from placement_capacity import union_area
R=Path(__file__).resolve().parents[2];BASE=R/'hardware/v10/research/nrf9151-placement'
def prove(folder):
    d=json.loads((folder/'problem.json').read_text());es={e['ref']:e for e in d['entries']}
    stop=es['SW202'];anchors=[]
    for index,o in enumerate(stop['options']):
        for cell in allowed_origins(d,stop,o):
            assert cell[0]==cell[2] and cell[1]==cell[3]
            anchors.append((index,cell[0],cell[1]))
    assert len(anchors)==1
    index,x,y=anchors[0];s=copy.deepcopy(d)
    for r in stop['options'][index]['members']+stop['options'][index]['shadows']:
        a,b,c,z=r['rect'];s['fixed'].append(dict(ref=r['ref'],side=r['side'],rect=[x+a,y+b,x+c,y+z]))
    pair_cells=0;orientation_pairs=0;witnesses=[]
    for ai,ao in enumerate(es['U901']['options']):
        for bi,bo in enumerate(es['J701']['options']):
            orientation_pairs+=1
            for o in [ao,bo]:
                assert union_area([r['rect'] for r in o['members']+o['shadows'] if r['side']=='F'])==o['w']*o['h']
            # Camera has no B-side reservation, so full F bounding rectangles
            # are the only moving-moving collision pair. Fixed B reserves were
            # already subtracted when finding module origins.
            assert not any(r['side']=='B' for r in bo['members']+bo['shadows'])
            for a in allowed_origins(s,es['U901'],ao):
                for b in allowed_origins(s,es['J701'],bo):
                    pair_cells+=1;pose=None
                    if a[0]+ao['w']<=b[2]:pose=(a[0],a[1],b[2],b[1])
                    elif b[0]+bo['w']<=a[2]:pose=(a[2],a[1],b[0],b[1])
                    elif a[1]+ao['h']<=b[3]:pose=(a[0],a[1],b[0],b[3])
                    elif b[1]+bo['h']<=a[3]:pose=(a[0],a[3],b[0],b[1])
                    if pose:
                        ax,ay,bx,by=pose
                        assert not(ax<bx+bo['w'] and bx<ax+ao['w'] and ay<by+bo['h'] and by<ay+ao['h'])
                        witnesses.append([dict(ref='U901',option=ai,x=ax,y=ay),dict(ref='J701',option=bi,x=bx,y=by),dict(ref='SW202',option=index,x=x,y=y)])
    return dict(problem_sha256=hashlib.sha256((folder/'problem.json').read_bytes()).hexdigest(),
        fixed_stop_anchors=len(anchors),orientation_pairs=orientation_pairs,origin_cell_pairs_checked=pair_cells,
        feasible_cell_pairs=len(witnesses),feasible=bool(witnesses),example_placements=witnesses[:1])
old=prove(BASE);new=prove(BASE/'relocated-stop')
assert not old['feasible'] and new['feasible']
result=dict(scope='Exact necessary three-entry geometry check only: U901,J701,SW202 plus all unchanged fixed/excluded areas. Original full F rectangles tile their reservation boxes; pair-cell extreme inequalities exhaust nonoverlap. No CP-SAT used. Other235physical parts and functional/RF/thermal/routing qualification remain outside this proof.',
    old_stop=old,relocated_stop=new,full_fit_proven=False,physical_test=False)
(BASE/'reports/stop-conflict-proof.json').write_text(json.dumps(result,indent=2)+'\n')
print('OriginalSTOP: no compatible module/camera cell pair. RelocatedSTOP:',new['feasible_cell_pairs'],'compatible cell pairs; full-board fit not proven.')
