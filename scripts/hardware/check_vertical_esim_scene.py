import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import os,json,hashlib,re,subprocess,tempfile
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/vertical-esim';assert not(O/'review-manifest.json').exists();S=R/'mechanical/v40-vertical-esim/assembly_review.scad';sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();sources={Path(__file__),S};pending=[S]
while pending:
 f=pending.pop()
 for rel in re.findall(r'(?:use|include)\s*<([^>]+)>',f.read_text())+re.findall(r'import\("([^"\n]+)"',f.read_text()):
  v=(f.parent/rel).resolve();assert v.is_file(),v
  if v not in sources:sources.add(v);pending.append(v)if v.suffix=='.scad'else None
results=[];env={**os.environ,'LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu','QT_QPA_PLATFORM':'offscreen'}
with tempfile.TemporaryDirectory(prefix='vertical-esim-scene-')as td:
 for angle in [0,22.5,45]:
  file=Path(td)/'scene.csg';q=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/openscad','-o',str(file),'-D',f'angle={angle}',str(S)],env=env,capture_output=True,text=True,timeout=60);log=q.stdout+q.stderr;assert q.returncode==0 and'WARNING:'not in log and'ERROR:'not in log and file.stat().st_size>1000,log;results.append({'angle_deg':angle,'CSG_compiled_without_warnings':True})
report={'status':'SCENE_SYNTAX_CHECK_ONLY_NOT_SOLID_OR_PHYSICAL_ASSEMBLY_APPROVAL','results':results,'uncut_main_slab_red_known_collisions_visible':True,'all_other_host_parts_NOT_fully_3D_modelled':True,'source_sha256':{str(f.relative_to(R)):sha(f)for f in sorted(sources)},'physical_test':False,'goal_complete':False};(O/'scene-check.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'])
