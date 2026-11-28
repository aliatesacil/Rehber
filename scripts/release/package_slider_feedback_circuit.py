import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze full current KiCad source plus conditional feedback review inputs."""
from pathlib import Path
import hashlib,json,zipfile,csv
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/slider-feedback-circuit';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert not(O/'review-manifest.json').exists(),'Frozen stage: create a new revision'
mutable={'README.md','hardware/current-requirements.json','release/v10/completion-audit.json'};parents=[]
for folder in ['wrist-vitals/crystal','stm32u575-clutch-feedback','slider-magnetic-study']:
 path=R/'hardware/v10/research'/folder/'review-manifest.json';data=json.loads(path.read_text());n=0
 for f,h in data['files'].items():
  if f in mutable:continue
  assert sha(R/f)==h,f;n+=1
 parents.append({'manifest':str(path.relative_to(R)),'unchanged_files':n})
for name in ['native-check.json','source-review.json']:
 for f,h in json.loads((O/name).read_text())['source_sha256'].items():assert sha(R/f)==h,f
with (O/'bom.csv').open()as f:rows=list(csv.DictReader(f));assert len(rows)==358
assert next(v for v in rows if v['Reference']=='Y1501')['Manufacturer_Specification']=='STD-MUD-6'
for ref,address in [('U1601','0x34'),('U1602','0x37')]:
 row=next(v for v in rows if v['Reference']==ref);assert row['MPN']=='TMAG3001A1YBGR'and row['I2C_7bit']==address
files={p for p in O.rglob('*')if p.is_file()and p.name not in ['review-manifest.json','package-check.json']and p.suffix!='.kicad_prl'}
files|={R/'scripts'/_script_path(n) for n in ['build_slider_feedback_circuit.py','check_slider_feedback_circuit.py','render_slider_feedback_circuit.py','package_slider_feedback_circuit.py','kicad_sexpr.py','kicad_sheet_writer.py']}
study=R/'hardware/v10/research/slider-magnetic-study/review-manifest.json';sd=json.loads(study.read_text());files|={R/f for f in sd['files']}|{study}
report=json.loads((O/'native-check.json').read_text())
manifest={**report,'stage':'v25-full358-reference-independent-input-Hall-circuit-candidate','frozen_parents_verified':parents,'prior_stages_not_overwritten':True,'all_CAD_libraries_local':True,'generator_and_full_audit_require_parent_workspace':True,'full_firmware_and_manufacturing_qualified':False,'files':{str(p.relative_to(R)):sha(p)for p in sorted(files)}}
path=O/'review-manifest.json';path.write_text(json.dumps(manifest,indent=2)+'\n');files.add(path)
archive=R/'release/rehber-servo-konum-sensoru-devresi-inceleme.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
 for p in sorted(files):z.write(p,str(p.relative_to(R)))
with zipfile.ZipFile(archive)as z:
 assert z.testzip()is None and len(z.namelist())==len(files)
 for p in files:assert hashlib.sha256(z.read(str(p.relative_to(R)))).hexdigest()==sha(p)
(O/'package-check.json').write_text(json.dumps({'status':'PASS_NATIVE_FULL_BOM_PARENT_HASHES_AND_ARCHIVE','archive':str(archive.relative_to(R)),'ZIP_files':len(files),'ZIP_bytes':archive.stat().st_size,'SHA256':sha(archive),'frozen_parents_verified':parents,'physical_test':False,'production_ready':False,'goal_complete':False},indent=2)+'\n');print(archive,len(files),sha(archive))
