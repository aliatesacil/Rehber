import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Package the CAD pilot with source dependencies and verified frozen parents."""
from pathlib import Path
import json,hashlib,zipfile
R=Path(__file__).resolve().parents[2];M=R/'mechanical/v20-helical-drive';O=R/'hardware/v10/research/helical-drive';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
mutable={'README.md','hardware/current-requirements.json','release/v10/completion-audit.json'};proof=[]
for manifest,key in [(R/'hardware/v10/research/servo-collar-flanges/independent-check.json','source_sha256'),(R/'hardware/v10/research/wrist-vitals/crystal/review-manifest.json','files'),(R/'hardware/v10/research/stm32u575-logic-power/review-manifest.json','files')]:
 d=json.loads(manifest.read_text());count=0
 for f,h in d[key].items():
  if f in mutable:continue
  assert sha(R/f)==h,f;count+=1
 proof.append({'manifest':str(manifest.relative_to(R)),'unchanged_files':count})
audit=json.loads((O/'independent-check.json').read_text());pilot=json.loads((O/'pilot-check.json').read_text());repair=json.loads((O/'STL-cleanup.json').read_text())
for d in [audit,pilot]:
 for f,h in d['source_sha256'].items():assert sha(R/f)==h,f
assert sha(M/'stl/carrier-final.stl')==repair['output_SHA256']
files={f for folder in [M,O]for f in folder.rglob('*')if f.is_file()and 'sources'not in f.relative_to(folder).parts and f.name not in ['review-manifest.json','package-check.json']}
files|={R/f for f in pilot['source_sha256']}|{R/f for f in audit['source_sha256']}
files|={R/'mechanical'/f for f in ['v11/rehber_mini.scad','v11/components.scad','v16-servo-spec/rehber_servo_spec.scad','v19-collar-flanges/rehber_collar_flanges.scad']}
files|={R/'scripts'/_script_path(f) for f in ['clean_helical_carrier_stl.py','export_helical_drive.py','render_helical_drive.py','package_helical_drive.py']}
m=O/'review-manifest.json';m.write_text(json.dumps({'stage':'helical-cam-linear-servo-mechanical-pilot','pilot_checks':55,'positive_collisions':0,'unqualified_servo_datum_surface_contacts':5,'closed_envelope_mm':[47,41,9.85],'force_limiter_slider_attachment_unpowered_hold_and_retention_qualified':False,'physical_test':False,'full354_fit':False,'goal_complete':False,'frozen_parents_verified':proof,'files':{str(f.relative_to(R)):sha(f)for f in sorted(files)}},indent=2)+'\n');files.add(m)
zpath=R/'release/rehber-helisel-kam-aktarimi-inceleme.zip'
with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED)as z:
 for f in sorted(files):z.write(f,str(f.relative_to(R)))
with zipfile.ZipFile(zpath)as z:
 assert z.testzip()is None and len(z.namelist())==len(files)
 for f in files:assert hashlib.sha256(z.read(str(f.relative_to(R)))).hexdigest()==sha(f)
(O/'package-check.json').write_text(json.dumps({'status':'PARENTS_NATIVE_CAD_AND_ARCHIVE_HASHES_VERIFIED','ZIP_files':len(files),'ZIP_bytes':zpath.stat().st_size,'archive':str(zpath.relative_to(R)),'SHA256':sha(zpath),'frozen_parents_verified':proof,'goal_complete':False},indent=2)+'\n');print(zpath,len(files),sha(zpath))
