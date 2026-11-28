#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Necessary pair-distance screen before spending time on board packing."""
from pathlib import Path
import hashlib,json

def side_minima(rect_a,pad_a,rect_b,pad_b):
 """Unbounded-board minima for B left/right/above/below A, in common units."""
 for r,p in [(rect_a,pad_a),(rect_b,pad_b)]:
  assert r[0]<=p[0]<=r[2] and r[1]<=p[1]<=r[3]
 return [pad_a[0]-rect_a[0]+rect_b[2]-pad_b[0],
         rect_a[2]-pad_a[0]+pad_b[0]-rect_b[0],
         pad_a[1]-rect_a[1]+rect_b[3]-pad_b[1],
         rect_a[3]-pad_a[1]+pad_b[1]-rect_b[1]]

def screen(problem):
 entries={e['ref']:e for e in problem['entries']};points=problem['functional_points'];rows=[];skipped=[]
 for rule in problem['functional_pairs']:
  a,b=points[rule['from']],points[rule['to']]
  if not rule.get('same_face',True) or 'entry' not in a or 'entry' not in b or a['entry']==b['entry']:
   skipped.append(dict(rule=rule,reason='Cross-face, fixed, or same rigid entry; no claim from this screen.'));continue
  ra,rb=rule['from'].split(':')[0],rule['to'].split(':')[0];pairs=[]
  for ia,oa in enumerate(entries[a['entry']]['options']):
   ma=next(m for m in oa['members'] if m['ref']==ra)
   for ib,ob in enumerate(entries[b['entry']]['options']):
    mb=next(m for m in ob['members'] if m['ref']==rb)
    if ma['side']!=mb['side']:continue
    pa,pb=a['options'][ia],b['options'][ib]
    assert int(ma['side']=='B')==pa['side']==pb['side']
    values=side_minima(ma['rect'],pa['offset_um'],mb['rect'],pb['offset_um'])
    pairs.append(dict(options=[ia,ib],side=ma['side'],bounds_um=values,minimum_um=min(values)))
  assert pairs
  best=min(q['minimum_um'] for q in pairs);limit=rule['max_L1_um']-2
  rows.append(dict(rule=rule,minimum_L1_um=best,guarded_limit_um=limit,
                   contradiction=best>limit,compatible_option_pairs=pairs))
 conflicts=[q for q in rows if q['contradiction']]
 return dict(status='INFEASIBLE' if conflicts else 'NO_PAIR_CONTRADICTION',
  checked_rules=len(rows),skipped_rules=skipped,contradictions=[dict(pair=[q['rule']['from'],q['rule']['to']],minimum_L1_um=q['minimum_L1_um'],guarded_limit_um=q['guarded_limit_um']) for q in conflicts],
  rules=rows,scope='Necessary rectangular-model screen only: ignores board boundaries, other components and routing. Passing is not a placement or an RF result.',full_fit_proven=False)

if __name__=='__main__':
 R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/nrf9151-packing-extension'
 sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
 for label,path in [('original',R/'hardware/v10/research/molex-camera-candidate/problem.json'),('revised',O/'spacing-candidate/problem.json')]:
  result=screen(json.loads(path.read_text()));result['source_sha256']={str(f.relative_to(R)):sha(f) for f in [path,Path(__file__)]}
  (O/'reports'/('pair-preflight-'+label+'.json')).write_text(json.dumps(result,indent=2)+'\n')
  print(label,result['status'],result['checked_rules'],'rules;',len(result['contradictions']),'contradictions')
