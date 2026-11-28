#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Read actual baseline pins against the nine proposed MCU supply rules."""
from pathlib import Path
import json,hashlib,argparse
import pcbnew as p
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'hardware/v10/research/mcu-bypass-placement'
ap=argparse.ArgumentParser();ap.add_argument('--baseline',default='functional-neighborhood');args=ap.parse_args()
from review_folder import select_review_folder
BASE=select_review_folder(ROOT,None,args.baseline)
d=json.loads((OUT/'whole-board-cp/problem.json').read_text())
bp=BASE/'joint-placement/joint-xy-review.kicad_pcb';b=p.LoadBoard(str(bp));fps={f.GetReference():f for f in b.GetFootprints()}
inside={r['ref'] for r in json.loads((BASE/'joint-placement/joint-xy.json').read_text())['placements']}
rows=[]
for rule in d['functional_pairs'][7:]:
 ar,an=rule['from'].split(':');zr,zn=rule['to'].split(':')
 a=next(q for q in fps[ar].Pads() if q.GetNumber()==an);z=next(q for q in fps[zr].Pads() if q.GetNumber()==zn)
 assert a.GetNetname()==z.GetNetname()==rule['net']
 distance=(abs(a.GetPosition().x-z.GetPosition().x)+abs(a.GetPosition().y-z.GetPosition().y))/1e6
 present=ar in inside and zr in inside;same=fps[ar].GetLayer()==fps[zr].GetLayer()
 rows.append(dict(rule,both_inside=present,same_face=same,actual_L1_mm=distance,passes=present and same and distance<=rule['max_L1_um']/1000))
r=dict(scope='Screen against project-assumed proximity limits; not a physical/electrical test',baseline=args.baseline,board_sha256=hashlib.sha256(bp.read_bytes()).hexdigest(),rows=rows,pass_count=sum(v['passes'] for v in rows),total_pairs=len(rows),full_fit_proven=False)
(OUT/('screen-'+args.baseline+'.json')).write_text(json.dumps(r,indent=2)+'\n');print(args.baseline,r['pass_count'],'/',len(rows),'MCU pairs pass')
