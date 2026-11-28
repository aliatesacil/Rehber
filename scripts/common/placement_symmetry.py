import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Safe label symmetry for the current rectangular R/C packing model only.

Ordering identical independent entries removes label permutations, not parts.
Electrical routing, height and manufacturing are outside this model's proof.
"""
from collections import defaultdict
import copy,json

def interchangeable_rc(problem,free,domains):
    excluded={p['entry'] for p in problem.get('functional_points',{}).values() if 'entry' in p}
    excluded.update(r for pair in problem.get('hard_nonoverlap_pairs',[]) for r in pair)
    assert not problem.get('functional_gaps'), 'Gap endpoints must be modelled before grouping'
    groups=defaultdict(list)
    for e in problem['entries']:
        ref=e['ref']
        if ref not in free or ref in excluded or e.get('mandatory',False) or ref[:1] not in ('R','C'):
            continue
        # Avoid treating an electrical/mechanical group as interchangeable.
        if any(len(o['members'])!=1 or o['members'][0]['ref']!=ref or o['shadows'] for o in e['options']):
            continue
        options=copy.deepcopy(e['options'])
        for o in options:
            del o['members'][0]['ref']
        key=json.dumps(dict(region=e.get('region'),options=options,domains=domains[ref]),sort_keys=True)
        groups[key].append(ref)
    return sorted(sorted(g) for g in groups.values() if len(g)>1)

def canonical_hint(poses,groups,bounds):
    result=copy.deepcopy(poses);stride=bounds[2]-bounds[0]+1
    for group in groups:
        ordered=sorted((poses[r] for r in group),key=lambda p:(p['x']+stride*p['y'],p['option']))
        for ref,p in zip(group,ordered):
            result[ref]=dict(p,ref=ref)
    return result
