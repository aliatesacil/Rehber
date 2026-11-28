#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Deliberate WSON remap/EP/CT and placement failures must be rejected."""
from pathlib import Path
import hashlib,json,re,subprocess,sys,tempfile
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/supervisor-drv-candidate';bp=O/'rehber-pico1.kicad_pcb';problem=O/'whole-board-cp/problem.json'
before={str(f.relative_to(R)):hashlib.sha256(f.read_bytes()).hexdigest() for f in [bp,problem]};results=[]
with tempfile.TemporaryDirectory(prefix='rehber-drv-negative-') as tmp:
 for case in ['RESET_wrong_net','EP_missing','CT_connected','front_face_option','bypass_removed']:
  if case in ['front_face_option','bypass_removed']:
   d=json.loads(problem.read_text());entry=next(v for v in d['entries'] if v['ref']=='U202')
   if case=='front_face_option':entry['options'][0]['side']='F'
   else:entry['options'][0]['members']=[v for v in entry['options'][0]['members'] if v['ref']!='C210']
   path=Path(tmp)/(case+'.json');path.write_text(json.dumps(d));cmd=[sys.executable,str(R/'scripts/hardware/check_v11_supervisor_model.py'),'--problem',str(path),'--output',str(Path(tmp)/'result.json')]
  else:
   original=bp.read_text();matches=list(re.finditer(r'\t\(footprint "RehberSupervisor:[\s\S]*?\n\t\)',original));assert len(matches)==1
   match=matches[0];foot=match.group();assert '(property "Reference" "U202"' in foot
   pin={'RESET_wrong_net':'6','EP_missing':'7','CT_connected':'3'}[case]
   pad=re.search(r'\n\t\t\(pad "'+pin+r'"[\s\S]*?\n\t\t\)',foot);assert pad;text=pad.group()
   if case=='RESET_wrong_net':
    ground=re.search(r'\(net \d+ "GND"\)',foot);assert ground
    changed,n=re.subn(r'\(net \d+ "MCU_EN"\)',lambda _:ground.group(),text);assert n==1
   elif case=='EP_missing':changed=''
   else:
    rail=re.search(r'\(net \d+ "MCU_3V3"\)',foot);assert rail and '(net ' not in text
    changed=text[:-1]+'\n\t\t\t'+rail.group()+'\n\t\t)'
   foot=foot[:pad.start()]+changed+foot[pad.end():];path=Path(tmp)/(case+'.kicad_pcb');path.write_text(original[:match.start()]+foot+original[match.end():])
   cmd=[sys.executable,str(R/'scripts/hardware/check_v11_supervisor_candidate.py'),'--board',str(path),'--output',str(Path(tmp)/'result.json')]
  run=subprocess.run(cmd,capture_output=True,text=True);assert run.returncode!=0 and 'AssertionError' in run.stderr,(case,run.stdout,run.stderr)
  results.append(dict(case=case,rejected=True,last_error=run.stderr.strip().splitlines()[-1]))
for f,h in before.items():assert hashlib.sha256((R/f).read_bytes()).hexdigest()==h
(O/'reports/negative-check.json').write_text(json.dumps(dict(scope='Five deliberately corrupted WSON circuit/placement inputs rejected; originals unchanged',cases=results,source_sha256=before,physical_test=False),indent=2)+'\n');print('5 deliberate WSON faults rejected; source files unchanged')
