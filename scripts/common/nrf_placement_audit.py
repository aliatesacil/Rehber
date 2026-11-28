import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent native-model audit including cross-face signal proximity."""
from audit_whole_placement import audit as geometry_audit
from placement_neighborhood import face_code

def audit(problem,placements):
    base=dict(problem)
    base['functional_pairs']=[r for r in problem['functional_pairs'] if r.get('same_face',True)]
    result=geometry_audit(base,placements)
    poses={p['ref']:p for p in placements}
    def point(name):
        v=problem['functional_points'][name]
        if 'fixed_um' in v:return *v['fixed_um'],face_code(v['side'])
        pose=poses[v['entry']];o=v['options'][pose['option']]
        return pose['x']+o['offset_um'][0],pose['y']+o['offset_um'][1],face_code(o['side'])
    pairs=[]
    for rule in problem['functional_pairs']:
        ax,ay,sa=point(rule['from']);bx,by,sb=point(rule['to']);distance=abs(ax-bx)+abs(ay-by)
        assert not rule.get('same_face',True) or sa==sb,(rule,sa,sb)
        assert distance<=rule['max_L1_um']-2,(rule,distance)
        pairs.append(dict(rule,actual_L1_um=distance,actual_faces=[sa,sb]))
    result['functional_pairs']=pairs
    result['minimum_separations_checked']=len(problem.get('functional_gaps',[]))
    return result
