#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Convert a verified partial heuristic placement into optional solver hints."""
from pathlib import Path
import sys,json,hashlib
import argparse
ap=argparse.ArgumentParser();ap.add_argument('--compact-power',action='store_true');ap.add_argument('--seed',type=int,default=148);ap.add_argument('--charger-first',action='store_true');args=ap.parse_args()
root=Path(__file__).resolve().parents[2];folder=root/('hardware/v10/research/power-groups-compact/whole-board-cp' if args.compact_power else 'hardware/v10/research/power-groups/whole-board-cp')
problem=folder/'problem.json';d=json.loads(problem.read_text());path=root/'scripts/hardware/pack_v11_joint.py'
sys.argv=[str(path),'--compact-power' if args.compact_power else '--power-groups'];ns={'__file__':str(path)}
text=path.read_text().split('best=None\nrequired_inside=')[0]
# Reproduce the recorded seed148 partial layout before charger-first ordering.
line="  if args.power_groups and a['ref']=='U1':return -1 # bootstrap consumes a narrow opposite-face slot\n"
assert line in text
if not args.charger_first:text=text.replace(line,'')
exec(compile(text,str(path),'exec'),ns)
placed,missing=ns['run'](args.seed);rows={r['ref']:r for r in placed};hints=[]
for a in d['entries']:
 ref=a['ref']
 if not a['mandatory'] or ref not in rows:continue
 matches=[]
 for i,o in enumerate(a['options']):
  parent=next(m for m in o['members'] if m['ref']==ref);actual=rows[ref]
  x=actual['rect'][0]-parent['rect'][0];y=actual['rect'][1]-parent['rect'][1]
  valid=True
  for member in o['members']:
   rr=rows.get(member['ref']);box=member['rect'];expected=[x+box[0],y+box[1],x+box[2],y+box[3]]
   if rr is None or list(rr['rect'])!=expected or rr['side']!=member['side']:valid=False;break
   if 'absolute_angle' in rr and abs(rr['absolute_angle']-member['absolute_angle'])>1e-6:valid=False;break
   if 'cell_parent' not in rr and rr.get('rotate_relative',False)!=member['rotate_relative']:valid=False;break
  if valid:matches.append(dict(ref=ref,x=x,y=y,option=i))
 assert matches,ref
 hints.append(matches[0])
mandatory={a['ref'] for a in d['entries'] if a['mandatory']}
r=dict(problem_sha256=hashlib.sha256(problem.read_bytes()).hexdigest(),scope='Partial mandatory-group start only; no full placement claim',seed=args.seed,charger_first_priority=args.charger_first,placements=hints,missing_mandatory=sorted(mandatory-{a['ref'] for a in hints}),complete=False)
(folder/'partial-hint.json').write_text(json.dumps(r,indent=2)+'\n');print(len(hints),'mandatory hints;',r['missing_mandatory'],'missing')
