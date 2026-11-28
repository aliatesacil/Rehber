import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze candidate geometry and reproduce its portable dependency archive."""
from pathlib import Path
import json,hashlib,zipfile
R=Path(__file__).resolve().parents[2];M=R/'mechanical/v22-input-feedback';O=R/'hardware/v10/research/input-feedback-fit';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert not(O/'review-manifest.json').exists(),'Frozen stage: create a new revision'
mutable={'README.md','hardware/current-requirements.json','release/v10/completion-audit.json'};proof=[]
for n in ['slip-clutch','stm32u575-input-park','slider-feedback-circuit']:
 p=R/'hardware/v10/research'/n/'review-manifest.json';d=json.loads(p.read_text());count=0
 for f,h in d['files'].items():
  if f in mutable:continue
  assert sha(R/f)==h,f;count+=1
 proof.append({'manifest':str(p.relative_to(R)),'unchanged_files':count})
for n in ['check.json','independent-check.json','render-check.json']:
 for f,h in json.loads((O/n).read_text())['source_sha256'].items():assert sha(R/f)==h,f
check=json.loads((O/'check.json').read_text());assert check['native_checks']==40 and check['unexpected_material_intersections']==0
assert abs(check['project_magnetic_gap_mm']-2.5)<1e-6 and check['closed_outer_bounds_mm']==[[0.,0.,0.],[47.,41.,9.85]]
files={p for root in [M,O]for p in root.rglob('*')if p.is_file()and p.name not in ['review-manifest.json','package-check.json']}
parent=R/'hardware/v10/research/slip-clutch/review-manifest.json';files|={R/f for f in json.loads(parent.read_text())['files']if f not in mutable}|{parent}
files|={R/'scripts'/_script_path(n) for n in ['build_input_feedback_fit.py','check_input_feedback_fit.py','audit_input_feedback_fit.py','render_input_feedback_fit.py','package_input_feedback_fit.py']}
files|={R/'hardware/v10/research/body-full354/independent-check.json',R/'hardware/v10/research/slider-magnetic-study/part-source-facts.json'}
assert not any(p.suffix.lower()=='.pdf'for p in files),'Do not redistribute full vendor PDFs'
d={'stage':'v22-input-feedback-holder-and-conservative-reservations','native_checks':40,'unexpected_positive_intersections':0,'closed_bounds_mm':[47,41,9.85],'strap_battery':False,'all358_fitted':False,'KiCad_and_firmware_changed':False,'physical_test':False,'mass_verified':False,'goal_complete':False,'frozen_parents_verified':proof,'files':{str(p.relative_to(R)):sha(p)for p in sorted(files)}}
m=O/'review-manifest.json';m.write_text(json.dumps(d,indent=2)+'\n');files.add(m)
zpath=R/'release/rehber-govde-ici-konum-sensoru-yerlesimi-inceleme.zip'
with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
 for p in sorted(files):z.write(p,str(p.relative_to(R)))
with zipfile.ZipFile(zpath)as z:
 assert z.testzip()is None and len(z.namelist())==len(files)
 for p in files:assert hashlib.sha256(z.read(str(p.relative_to(R)))).hexdigest()==sha(p)
(O/'package-check.json').write_text(json.dumps({'status':'PASS_PARENTS_NATIVE_REPORT_HASHES_AND_ARCHIVE','archive':str(zpath.relative_to(R)),'ZIP_files':len(files),'ZIP_bytes':zpath.stat().st_size,'SHA256':sha(zpath),'frozen_parents_verified':proof,'physical_test':False,'goal_complete':False},indent=2)+'\n');print(zpath,len(files),sha(zpath))
