#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Prepare bounded MCU diagnostic models/hints without changing full constraints."""
from pathlib import Path
import argparse,hashlib,json
ROOT=Path(__file__).resolve().parents[2];p=ROOT/'hardware/v10/research/mcu-bypass-placement/whole-board-cp'
ap=argparse.ArgumentParser();ap.add_argument('stage',choices=['essential','cluster','global','clock-cluster','clock-vdda2']);args=ap.parse_args()
def read(name):return json.loads((p/name).read_text())
def write(name,data):
 content=json.dumps(data,indent=2)+'\n'
 # Diagnostic inputs referenced by completed search hashes are immutable.
 if (p/name).exists():assert (p/name).read_text()==content,(name,'existing input differs')
 else:(p/name).write_text(content)
d=read('problem.json')
if args.stage=='essential':
 h=read('wide-hint.json');a=read('wide-anchor.json');mandatory={e['ref'] for e in d['entries'] if e['mandatory']}
 a['placements']=[c for c in a['placements'] if c['ref'] in mandatory];a['scope']='Only unaffected mandatory entries frozen for an essential-only scaffold; all BOM entries retained in problem'
 h['placements']=[c for c in h['placements'] if c['ref'] in mandatory];h['unplaced']=sorted({e['ref'] for e in d['entries']}-{c['ref'] for c in h['placements']})
 write('essential-anchor.json',a);write('essential-hint.json',h)
elif args.stage=='cluster':
 d['functional_pairs']=d['functional_pairs'][7:];needed={r[k] for r in d['functional_pairs'] for k in ['from','to']};d['functional_points']={k:v for k,v in d['functional_points'].items() if k in needed};refs={v['entry'] for v in d['functional_points'].values()};d['entries']=[e for e in d['entries'] if e['ref'] in refs];d['fixed']=[];d['exclusions']=[];d['functional_gaps']=[];d['functional_scope']='Isolated8-part MCU decoupling geometry; excludes remaining246nativeparts, clock and board obstructions. Never full fit.'
 write('cluster-problem.json',d)
 h=read('essential-hint.json');c=next(c for c in h['placements'] if c['ref']=='U201');a={'problem_sha256':hashlib.sha256((p/'cluster-problem.json').read_bytes()).hexdigest(),'placements':[c],'scope':'MCU pose frozen for isolated8partgeometrydiagnostic only'};write('cluster-anchor.json',a)
elif args.stage=='global':
 h=read('essential-hint.json');r=read('solution-cluster.json');assert r['status'] in ['OPTIMAL','FEASIBLE']
 chosen={c['ref']:c for c in h['placements']};chosen.update({c['ref']:c for c in r['placements']});h['placements']=list(chosen.values());h['unplaced']=sorted({e['ref'] for e in d['entries']}-set(chosen));h['scope']='Full mandatory hint with isolatedMCUcluster coordinates; inter-group collisions possible, not feasible proof';write('global-hint.json',h)
elif args.stage=='clock-cluster':
 d['functional_pairs']=[r for r in d['functional_pairs'] if not r['from'].startswith('U301:')];needed={r[k] for r in d['functional_pairs'] for k in ['from','to']};d['functional_points']={k:v for k,v in d['functional_points'].items() if k in needed};refs={v['entry'] for v in d['functional_points'].values()};d['entries']=[e for e in d['entries'] if e['ref'] in refs];d['fixed']=[];d['exclusions']=[];d['functional_scope']='Isolated12-part MCU+clock geometry; excludes242othernativeparts and board obstructions. Never full fit.'
 write('clock-cluster-problem.json',d)
 h=read('essential-hint.json');c=next(c for c in h['placements'] if c['ref']=='U201');a={'problem_sha256':hashlib.sha256((p/'clock-cluster-problem.json').read_bytes()).hexdigest(),'placements':[c],'scope':'MCU pose frozen for isolated12partgeometrydiagnostic only'};write('clock-cluster-anchor.json',a)
else:
 d=read('clock-cluster-problem.json')
 for r in d['functional_pairs']:
  if r['to'] in ['C204:1','C205:1']:r['max_L1_um']=2000
 d['functional_scope']='Isolated12partdiagnostic with VDDA caps C204/C205 project limit2mm; all originalclock and other MCU limits retained, not a qualified design.'
 write('clock-vdda2-problem.json',d)
 a=read('clock-cluster-anchor.json');a['problem_sha256']=hashlib.sha256((p/'clock-vdda2-problem.json').read_bytes()).hexdigest();write('clock-vdda2-anchor.json',a)
print(args.stage,'diagnostic inputs verified/generated')
