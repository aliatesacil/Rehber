#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Reject changed service nets/paste and missing or wrong-face mechanical support."""
from pathlib import Path
import hashlib,json,re,subprocess,sys,tempfile
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'hardware/v10/research/service-pad-candidate';bp=OUT/'rehber-pico1.kicad_pcb';problem=OUT/'whole-board-cp/problem.json'
before={str(v):hashlib.sha256(v.read_bytes()).hexdigest() for v in [bp,problem]};results=[]
with tempfile.TemporaryDirectory(prefix='rehber-service-negative-') as tmp:
 for case in ['wrong_sense_net','missing_GND_pad','paste_added','support_missing','support_same_face']:
  if case.startswith('support'):
   d=json.loads(problem.read_text());entry=next(a for a in d['entries'] if a['ref']=='J201')
   if case=='support_missing':entry['options'][0]['shadows']=[]
   else:entry['options'][0]['shadows'][0]['side']=entry['options'][0]['side']
   path=Path(tmp)/(case+'.json');path.write_text(json.dumps(d))
   cmd=[sys.executable,str(ROOT/'scripts/hardware/check_v11_service_model.py'),'--problem',str(path),'--output',str(Path(tmp)/'result.json')]
  else:
   # Mutate the serialized native file; checkers reopen it through pcbnew.
   # This avoids SWIG ownership of removed pads during Python interpreter teardown.
   original=bp.read_text()
   matches=list(re.finditer(r'\t\(footprint "RehberService:[\s\S]*?\n\t\)',original));assert len(matches)==1
   match=matches[0];foot=match.group();assert '(property "Reference" "J201"' in foot
   pin={'wrong_sense_net':'2','missing_GND_pad':'1','paste_added':'3'}[case]
   pad=re.search(r'\n\t\t\(pad "'+pin+r'"[\s\S]*?\n\t\t\)',foot);assert pad
   text=pad.group()
   if case=='wrong_sense_net':
    ground=re.search(r'\(net \d+ "GND"\)',foot);assert ground
    changed,n=re.subn(r'\(net \d+ "MCU_3V3"\)',lambda _:ground.group(),text);assert n==1
   elif case=='missing_GND_pad':changed=''
   else:
    assert text.count('(layers "F.Cu" "F.Mask")')==1
    changed=text.replace('(layers "F.Cu" "F.Mask")','(layers "F.Cu" "F.Mask" "F.Paste")')
   foot=foot[:pad.start()]+changed+foot[pad.end():]
   path=Path(tmp)/(case+'.kicad_pcb');path.write_text(original[:match.start()]+foot+original[match.end():])
   cmd=[sys.executable,str(ROOT/'scripts/hardware/check_v11_service_candidate.py'),'--board',str(path),'--output',str(Path(tmp)/'result.json')]
  run=subprocess.run(cmd,capture_output=True,text=True);assert run.returncode!=0 and 'AssertionError' in run.stderr,(case,run.stdout,run.stderr)
  results.append(dict(case=case,rejected=True,last_error=run.stderr.strip().splitlines()[-1]))
for v,sha in before.items():assert hashlib.sha256(Path(v).read_bytes()).hexdigest()==sha
(OUT/'reports/negative-check.json').write_text(json.dumps(dict(scope='Five deliberate electrical/contact/support corruptions rejected; original candidate and model unchanged',cases=results,source_sha256=before,physical_test=False),indent=2)+'\n');print('5 deliberate service faults rejected; original sources unchanged')
