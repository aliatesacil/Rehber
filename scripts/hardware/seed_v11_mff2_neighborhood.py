#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Open a concrete MFF2/capacitor pocket and release intersecting native groups."""
from pathlib import Path
import argparse,hashlib,json
ap=argparse.ArgumentParser();ap.add_argument("--margin-um",type=int,default=0);args=ap.parse_args();assert 0<=args.margin_um<=10000
from passive_packing import overlap
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'hardware/v10/research/esim-mff2-placement/whole-board-cp'
p=OUT/'problem.json';d=json.loads(p.read_text());es={a['ref']:a for a in d['entries']};digest=hashlib.sha256(p.read_bytes()).hexdigest()
seed=json.loads((OUT/'initial-hint.json').read_text())
new=[dict(ref='U604',x=29500,y=19000,option=6),dict(ref='C614',x=28526,y=19565,option=3),dict(ref='C615',x=27552,y=19565,option=3)]
def boxes(v):
 o=es[v['ref']]['options'][v['option']]
 return [dict(side=m['side'],rect=[m['rect'][0]+v['x'],m['rect'][1]+v['y'],m['rect'][2]+v['x'],m['rect'][3]+v['y']]) for m in o['members']+o['shadows']]
newboxes=[q for v in new for q in boxes(v)]
for q in newboxes:
 assert not any(overlap(q['rect'],z) for z in d['exclusions'])
 assert not any(q['side']==z['side'] and overlap(q['rect'],z['rect']) for z in d['fixed'])
for i,q in enumerate(newboxes):assert not any(q['side']==z['side'] and overlap(q['rect'],z['rect']) for z in newboxes[i+1:])
releaseboxes=[dict(side=z['side'],rect=[z['rect'][0]-args.margin_um,z['rect'][1]-args.margin_um,z['rect'][2]+args.margin_um,z['rect'][3]+args.margin_um]) for z in newboxes]
released={v['ref'] for v in seed['placements'] if any(q['side']==z['side'] and overlap(q['rect'],z['rect']) for q in boxes(v) for z in releaseboxes)}
# Release both ends of independent SiP/GNSS constraints if either side moves.
while True:
 before=set(released)
 for rule in d['functional_pairs'][:5]:
  entries={d['functional_points'][rule[k]].get('entry') for k in ['from','to']}-{None}
  if entries&released:released|=entries
 if before==released:break
kept=[v for v in seed['placements'] if v['ref'] not in released]
anchors=[v for v in kept if es[v['ref']]['mandatory']]+new
prefix='neighborhood'+(f'-margin{args.margin_um}' if args.margin_um else '')
for filename,placements in [(prefix+'-anchor.json',anchors),(prefix+'-hint.json',kept+new)]:
 r=dict(problem_sha256=digest,placements=placements,unplaced=sorted(set(es)-{v['ref'] for v in placements}),scope='Specified native MFF2/cap pocket; intersecting groups and coupled functional entries released; restricted search, not feasible until missing mandatory entries placed',release_margin_um=args.margin_um,released_entries=sorted(released),all_mandatory_present=False,full_fit_proven=False)
 (OUT/filename).write_text(json.dumps(r,indent=2)+'\n')
print('Released',sorted(released),'; anchors',len(anchors))
