#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Local MCU repair seed; freeze unaffected groups, retain every BOM entry."""
from pathlib import Path
import json,hashlib,argparse
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'hardware/v10/research/mcu-bypass-placement/whole-board-cp'
ap=argparse.ArgumentParser();ap.add_argument('--wide',action='store_true');args=ap.parse_args()
d=json.loads((OUT/'problem.json').read_text());hint=json.loads((OUT/'initial-hint.json').read_text());es={e['ref']:e for e in d['entries']}
refs={'C202','C203','C204','C205','C206','C207','C208'}
rect=[27000,10000,45000,32000] if args.wide else [29000,14500,43500,28500]
def overlap(a,b):return a[0]<b[2] and b[0]<a[2] and a[1]<b[3] and b[1]<a[3]
frozen=[];released=[]
for c in hint['placements']:
 o=es[c['ref']]['options'][c['option']];touch=c['ref'] in refs
 for m in o['members']+o['shadows']:
  a,b,z,w=m['rect'];box=[a+c['x'],b+c['y'],z+c['x'],w+c['y']]
  if m['side']=='B' and overlap(box,rect):touch=True
 (released if touch else frozen).append(c)
# Bad coordinates for newly mandatory capacitors are not useful search hints.
hint['placements']=[c for c in hint['placements'] if c['ref'] not in refs]
hint['unplaced']=sorted(set(hint['unplaced'])|refs)
name='wide' if args.wide else 'local'
anchor=dict(problem_sha256=hashlib.sha256((OUT/'problem.json').read_bytes()).hexdigest(),placements=frozen,
            scope='Unchanged entries outside MCU repair neighborhood frozen; all functional rules stay hard',region_um=rect,
            released_refs=[c['ref'] for c in released],full_fit_proven=False)
(OUT/(name+'-anchor.json')).write_text(json.dumps(anchor,indent=2)+'\n')
(OUT/(name+'-hint.json')).write_text(json.dumps(hint,indent=2)+'\n')
print(name,len(frozen),'frozen',len(released),'released',len(refs),'MCU caps without coordinate hints')
