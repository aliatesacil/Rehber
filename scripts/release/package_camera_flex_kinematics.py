import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze endpoint geometry evidence without redistributing the vendor PDF."""
from pathlib import Path
import json,hashlib,zipfile
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/camera-flex-kinematics';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert not(O/'review-manifest.json').exists(),'Frozen stage: create a new revision'
mutable={'README.md','hardware/current-requirements.json','release/v10/completion-audit.json'};parents=[]
for name in ['input-feedback-fit','slider-feedback-circuit','stm32u575-input-raw']:
 p=R/'hardware/v10/research'/name/'review-manifest.json';d=json.loads(p.read_text());count=0
 for f,h in d['files'].items():
  if f in mutable:continue
  assert sha(R/f)==h,f;count+=1
 parents.append({'manifest':str(p.relative_to(R)),'unchanged_files':count})
files={Path(__file__)}
for n in ['screen.json','render-check.json']:
 d=json.loads((O/n).read_text())
 for f,h in d['source_sha256'].items():assert sha(R/f)==h,f
 files|={R/f for f in d['source_sha256']}
files|={p for p in O.rglob('*')if p.is_file()and p.name not in ['review-manifest.json','package-check.json']}
assert not any(p.suffix=='.pdf'for p in files)
d=json.loads((O/'screen.json').read_text());m=O/'review-manifest.json';m.write_text(json.dumps({'stage':'camera_flat_neck_fixed_tail_continuous_chord_counterexample','checked_on':'2026-10-25','conditional_endpoint_geometry_only':True,'continuous0_to45_formula':True,'logical_pin_nets_checked':24,'dynamic_flex_selected':False,'area_credit_applied_mm2':0,'active_circuit_firmware_mechanics_changed':False,'full_vendor_PDF_redistributed':False,'physical_test':False,'goal_complete':False,'frozen_parents_verified':parents,'files':{str(p.relative_to(R)):sha(p)for p in sorted(files)}},indent=2)+'\n');files.add(m)
zpath=R/'release/rehber-kamera-esnek-baglanti-hareket-hesabi.zip'
with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
 for p in sorted(files):z.write(p,str(p.relative_to(R)))
with zipfile.ZipFile(zpath)as z:
 assert z.testzip()is None and len(z.namelist())==len(files)
 for p in files:assert hashlib.sha256(z.read(str(p.relative_to(R)))).hexdigest()==sha(p)
(O/'package-check.json').write_text(json.dumps({'status':'PASS_FROZEN_PARENTS_GEOMETRY_NETS_AND_ARCHIVE','archive':str(zpath.relative_to(R)),'ZIP_files':len(files),'ZIP_bytes':zpath.stat().st_size,'SHA256':sha(zpath),'frozen_parents_verified':parents,'physical_test':False,'goal_complete':False},indent=2)+'\n');print(zpath,len(files),sha(zpath))
