import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Derivative of frozen compact65. J701 generic label, same nets, front orientation."""
from pathlib import Path
import os,json,hashlib,shutil
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
from kicad_sexpr import parse,emit,children
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/compact-moving-camera';O=R/'hardware/v10/research/front-socket-moving-camera';O.mkdir(exist_ok=True)
assert not(O/'review-manifest.json').exists()
old='rehber-compact-moving-camera';name='rehber-front-socket-moving-camera';sources={Path(__file__),R/'scripts/common/kicad_sexpr.py',S/'geometry.json',S/'seed.kicad_pcb'}
for f in S.iterdir():
 if f.is_dir()and f.name in ['MovingBridge.pretty','symbols']:
  shutil.copytree(f,O/f.name,dirs_exist_ok=True);sources|={q for q in f.rglob('*')if q.is_file()}
 elif f.suffix in ['.kicad_sch','.kicad_pro','.kicad_dru','.kicad_sym']or f.name in ['fp-lib-table','sym-lib-table']:
  dest=O/f.name.replace(old,name);text=f.read_text().replace(old,name)
  if f.name=='camera_connector.kicad_sch':
   tree=parse(text);count=0
   for symbol in children(tree,'symbol'):
    props={q[1]:q for q in children(symbol,'property')}
    if props['Reference'][2]=='J701':props['Value'][2]='5034802400 / FLAT CAMERA REVIEW';count+=1
   assert count==1;text=emit(tree)+'\n'
  dest.write_text(text);sources.add(f)
shutil.copyfile(S/'seed.kicad_pcb',O/'seed.kicad_pcb')
d=json.loads((S/'geometry.json').read_text());j=next(e for e in d['entries']if e['ref']=='J701');j['allowed_faces']=['F']
d['source_sha256']={str(f.relative_to(R)):hashlib.sha256(f.read_bytes()).hexdigest()for f in sorted(sources)}
(O/'geometry.json').write_text(json.dumps(d,indent=2)+'\n');print('Prepared65; connector label only changes; native seed copper empty')
