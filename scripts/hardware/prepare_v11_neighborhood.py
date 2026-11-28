#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze outside a chosen neighborhood while preserving the full problem."""
from pathlib import Path
import argparse,hashlib,json,shutil
from functional_placement import check_functional_solution
ap=argparse.ArgumentParser()
ap.add_argument('--hint',type=Path,default=Path('hardware/v10/research/clock-gnss-placement/whole-board-cp/verified-feasible-hint.json'))
ap.add_argument('--name',default='bottom')
ap.add_argument('--side',choices=['F','B','both'],default='both')
ap.add_argument('--rect',nargs=4,type=int,default=[2000,31000,45000,39000])
args=ap.parse_args();assert args.name.replace('-','').isalnum()
ROOT=Path(__file__).resolve().parents[2];BASE=ROOT/'hardware/v10/research/clock-gnss-placement'
OUT=ROOT/'hardware/v10/research/functional-neighborhood/whole-board-cp';OUT.mkdir(parents=True,exist_ok=True)
source=BASE/'whole-board-cp/problem.json';d=json.loads(source.read_text());es={e['ref']:e for e in d['entries']}
hintpath=args.hint.resolve();hint=json.loads(hintpath.read_text());digest=hashlib.sha256(source.read_bytes()).hexdigest()
assert hint['problem_sha256']==digest
check_functional_solution(d,hint)
if 'source_report_sha256' in hint:
 assert hint['source_report_sha256']==hashlib.sha256((BASE/'joint-placement/joint-xy.json').read_bytes()).hexdigest()
def overlap(a,b):return a[0]<b[2] and b[0]<a[2] and a[1]<b[3] and b[1]<a[3]
frozen=[];released=[]
for c in hint['placements']:
 o=es[c['ref']]['options'][c['option']];touch=False
 for m in o['members']+o['shadows']:
  r=m['rect'];r=[r[0]+c['x'],r[1]+c['y'],r[2]+c['x'],r[3]+c['y']]
  if (args.side=='both' or m['side']==args.side) and overlap(r,args.rect):touch=True
 (released if touch else frozen).append(c)
assert frozen and released
anchor=dict(problem_sha256=digest,placements=frozen,scope='Freeze outside geometric neighborhood; released entries may move anywhere allowed by unchanged constraints',
            region_um=args.rect,side=args.side,released_refs=sorted(c['ref'] for c in released),
            hint_source_sha256=hashlib.sha256(hintpath.read_bytes()).hexdigest(),
            original_native_board_sha256=hashlib.sha256((BASE/'joint-placement/joint-xy-review.kicad_pcb').read_bytes()).hexdigest(),
            existing_optional_count=sum(not es[c['ref']]['mandatory'] for c in hint['placements']),full_fit_proven=False)
shutil.copyfile(source,OUT/'problem.json')
(OUT/(args.name+'-anchor.json')).write_text(json.dumps(anchor,indent=2)+'\n')
shutil.copyfile(hintpath,OUT/(args.name+'-hint.json'))
print(args.name,len(frozen),'frozen,',len(released),'released,',len(hint['unplaced']),'missing; rules unchanged')
