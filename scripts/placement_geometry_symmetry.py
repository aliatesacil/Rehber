"""Label symmetry for electrically unconstrained, geometrically equal groups.

This applies to the rectangular placement model, not electrical interchange of
parts. The option index keeps every member, copper envelope and opposite-face
reservation. Any endpoint of an external constraint is excluded. Native output
still uses each original reference and its original pad/net mapping.
"""
from collections import defaultdict
import json

def interchangeable_geometry(problem,free,domains,fixed_options=None):
 excluded={v['entry'] for v in problem.get('functional_points',{}).values() if 'entry' in v}
 excluded.update(r for v in problem.get('functional_gaps',[]) for r in v['entries'])
 excluded.update(r for pair in problem.get('hard_nonoverlap_pairs',[]) for r in pair)
 excluded.update(problem.get('native_centered_refs',[]))
 excluded.update(fixed_options or {})
 groups=defaultdict(list)
 for e in problem['entries']:
  ref=e['ref']
  if ref not in free or ref in excluded:continue
  options=[]
  for o in e['options']:
   # These are all fields consumed by origin bounds, member/shadow collision,
   # gap-free geometry and the copper-edge inequalities for eligible entries.
   bodies={role:sorted((m['side'],tuple(m['rect'])) for m in o[role]) for role in ['members','shadows']}
   copper=sorted(tuple(v['rect']) for v in o.get('edge_copper_rects',[]))
   options.append(dict(w=o['w'],h=o['h'],bodies=bodies,copper=copper))
  signature=json.dumps(dict(region=e.get('region'),options=options,domains=sorted(domains[ref])),sort_keys=True)
  groups[signature].append(ref)
 return sorted(sorted(g) for g in groups.values() if len(g)>1)
