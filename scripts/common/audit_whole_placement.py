import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Original-model audit independent of OR-Tools and frozen-neighbor subtraction."""
from functional_placement import check_functional_solution


def audit(problem, placements):
    es={e['ref']:e for e in problem['entries']}
    assert len(placements)==len(es) and len({p['ref'] for p in placements})==len(es)
    assert {p['ref'] for p in placements}==set(es)
    boxes=[];errors=[];area={'F':0,'B':0};cost=0.
    def hit(a,b):return a[0]<b[2] and b[0]<a[2] and a[1]<b[3] and b[1]<a[3]
    for pose in placements:
        entry=es[pose['ref']];assert 0<=pose['option']<len(entry['options'])
        option=entry['options'][pose['option']];x,y=pose['x'],pose['y']
        assert isinstance(x,int) and isinstance(y,int)
        for a,b,c,z in [[2000,2000,45000,39000]]+([entry['region']] if entry.get('region') else []):
            assert a<=x and b<=y and x+option['w']<=c and y+option['h']<=z,pose
        for member in option['members']+option['shadows']:
            a,b,c,z=member['rect'];r=[a+x,b+y,c+x,z+y];s=member['side']
            assert not any(hit(r,q) for q in problem['exclusions'])
            assert not any(s==q['side'] and hit(r,q['rect']) for q in problem['fixed'])
            area[s]+=(r[2]-r[0])*(r[3]-r[1])/1e6
            for other in boxes:
                if s!=other['side'] or not hit(r,other['rect']):continue
                assert pose['ref']!=other['entry'],'Internal option collision'
                q=other['rect'];dx=min(r[2],q[2])-max(r[0],q[0]);dy=min(r[3],q[3])-max(r[1],q[1])
                errors.append(dict(kind='overlap',entries=[pose['ref'],other['entry']],members=[member['ref'],other['ref']],area_um2=dx*dy))
                cost+=.25+dx*dy/1e6+min(dx,dy)/20000
            boxes.append(dict(entry=pose['ref'],ref=member['ref'],side=s,rect=r))
    for a,b in problem.get('hard_nonoverlap_pairs',[]):
        assert not any(set(v['entries'])=={a,b} for v in errors)
    pairs=check_functional_solution(problem,dict(placements=placements))
    return dict(entries=len(es),violations=errors,score=cost,functional_pairs=pairs,
                hard_pairs_pass=True,member_and_shadow_area_mm2=area,
                status='INVALID_HINT' if errors else 'FEASIBLE',full_fit_proven=False,applied=False)
