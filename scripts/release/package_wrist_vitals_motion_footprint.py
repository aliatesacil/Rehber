import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Package v23 source and native findings; exclude vendor PDFs and transient caches."""
from pathlib import Path
import json,hashlib,zipfile,shutil
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/wrist-vitals/motion-footprint'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
mutable={'README.md','hardware/current-requirements.json','release/v10/completion-audit.json'}
proof=[]
for parent in [O.parent/'rail-sense',R/'hardware/v10/research/stm32u575-logic-power']:
 m=json.loads((parent/'review-manifest.json').read_text());count=0;skipped=[]
 for name,digest in m['files'].items():
  if name in mutable:skipped.append(name);continue
  assert sha(R/name)==digest,name
  count+=1
 proof.append({'stage':str(parent.relative_to(R)),'unchanged_manifest_files':count,'mutable_files_excluded':skipped})
files=[f for f in O.rglob('*') if f.is_file() and 'sources' not in f.relative_to(O).parts and f.name not in ['review-manifest.json','package-check.json'] and f.suffix!='.kicad_prl']
files += [R/'scripts'/_script_path(n) for n in ['build_wrist_vitals_motion_footprint.py','check_wrist_vitals_motion_footprint.py','package_wrist_vitals_motion_footprint.py']]
report=json.loads((O/'native-check.json').read_text())
manifest={**report,'frozen_parents_verified':proof,'files':{str(f.relative_to(R)):sha(f) for f in sorted(files)}}
m=O/'review-manifest.json';m.write_text(json.dumps(manifest,indent=2)+'\n');files.append(m)
archive=R/'release/rehber-ivmeolcer-pcb-ayak-izi-inceleme.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
 for f in sorted(files):z.write(f,str(f.relative_to(R)))
with zipfile.ZipFile(archive) as z:
 assert z.testzip() is None and len(z.namelist())==len(files)
 for f in files:assert hashlib.sha256(z.read(str(f.relative_to(R)))).hexdigest()==sha(f)
(O/'package-check.json').write_text(json.dumps({'status':'SOURCE_NATIVE_AND_ARCHIVE_HASHES_VERIFIED','archive':str(archive.relative_to(R)),'sha256':sha(archive),'ZIP_files':len(files),'ZIP_bytes':archive.stat().st_size,'frozen_parents_verified':proof,'production_ready':False,'goal_complete':False},indent=2)+'\n')
print(archive, len(files), sha(archive))
