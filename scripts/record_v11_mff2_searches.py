#!/usr/bin/env python3
"""Record finished searches with exact model/hint/anchor provenance."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'hardware/v10/research/esim-mff2-placement/whole-board-cp'
p=OUT/'problem.json';digest=hashlib.sha256(p.read_bytes()).hexdigest();rows=[]
for filename,hint,anchor in [
 ('solution-anchored.json','initial-hint.json','essential-anchor.json'),
 ('solution-free.json','initial-hint.json',None),
 ('solution-essential.json',None,None),
 ('solution-neighborhood.json','neighborhood-hint.json','neighborhood-anchor.json'),
 ('solution-neighborhood-margin5000.json','neighborhood-margin5000-hint.json','neighborhood-margin5000-anchor.json')]:
 path=OUT/filename;d=json.loads(path.read_text());assert d['problem_sha256']==digest
 for k,f in [('hint',hint),('anchor',anchor)]:assert d[k+'_sha256']==(hashlib.sha256((OUT/f).read_bytes()).hexdigest() if f else None)
 row={k:v for k,v in d.items() if k not in ['placements','unplaced']}
 row.update(file=filename,file_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),hint_file=hint,anchor_file=anchor,terminal=True)
 rows.append(row)
r=dict(scope='Recorded terminal searches; UNKNOWN is no proof; INFEASIBLE applies only to its restrictions; no claim of global impossibility',problem_sha256=digest,searches=rows,full_fit_proven=False)
(OUT/'search-history.json').write_text(json.dumps(r,indent=2)+'\n');print([(v['file'],v['status'],v.get('placed_entries')) for v in rows])
