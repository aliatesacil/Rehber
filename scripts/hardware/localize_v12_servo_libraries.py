#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Local copies of referenced libraries for review portability; source libraries remain frozen."""
from pathlib import Path
import hashlib,json,shutil
from kicad_sexpr import parse,child,children,emit
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/servo-camera-circuit';F=O/'full-candidate';dest=F/'project-libraries';dest.mkdir(exist_ok=True);records=[]
for name in ['fp-lib-table','sym-lib-table']:
 table=parse((F/name).read_text())
 for lib in children(table,'lib'):
  uri=child(lib,'uri');path=Path(uri[1].replace('${KIPRJMOD}',str(F))).resolve()
  if path.is_relative_to(F):continue
  assert path.exists(),(name,path)
  target=dest/path.name
  if path.is_dir():shutil.copytree(path,target,dirs_exist_ok=True)
  else:shutil.copyfile(path,target)
  uri[1]='${KIPRJMOD}/'+target.relative_to(F).as_posix()
  files=sorted(path.rglob('*'))if path.is_dir()else[path]
  records.append(dict(library=child(lib,'name')[1],source=str(path.relative_to(R)),local=target.relative_to(F).as_posix(),files=sum(f.is_file()for f in files)))
 (F/name).write_text(emit(table)+'\n')
(O/'library-portability.json').write_text(json.dumps(dict(status='REFERENCED_LIBRARIES_LOCALIZED',libraries=records,external_3D_models_bundled=False,original_libraries_modified=False),indent=2)+'\n');print(len(records),'referenced libraries localized; 3D models not bundled.')
