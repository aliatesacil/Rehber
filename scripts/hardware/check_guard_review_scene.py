import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import os,json,hashlib,re,subprocess,tempfile
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/guard-fit-mount';assert not(O/'review-manifest.json').exists();sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();scad=R/'mechanical/v38-guard-fit-mount/assembly_review.scad';sources={Path(__file__),scad};pending=[scad]
while pending:
 f=pending.pop()
 for rel in re.findall(r'(?:use|include)\s*<([^>]+)>',f.read_text())+re.findall(r'import\("([^"\n]+)"',f.read_text()):
  v=(f.parent/rel).resolve();assert v.is_file(),v
  if v not in sources:sources.add(v);pending.append(v)if v.suffix=='.scad'else None
initial={str(f.relative_to(R)):sha(f)for f in sorted(sources)};logs=[];env={**os.environ,'LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu','QT_QPA_PLATFORM':'offscreen'}
with tempfile.TemporaryDirectory(prefix='rehber-guard-scene-')as tmp:
 for a in [0.,22.5,45.]:
  output=Path(tmp)/('scene_'+str(a)+'.csg');q=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/openscad','-o',str(output),'-D',f'angle={a}',str(scad)],env=env,capture_output=True,text=True,timeout=60);log=q.stdout+q.stderr;assert not q.returncode and'WARNING:'not in log and'ERROR:'not in log and output.stat().st_size>1000,log;logs.append({'angle_deg':a,'nonempty_CSG_compiled_without_warnings':True})
assert all(sha(R/f)==h for f,h in initial.items())
(O/'scene-check.json').write_text(json.dumps({'status':'CSG_REVIEW_SCENE_COMPILES_WITHOUT_WARNINGS_NOT_GEOMETRY_OR_PHYSICAL_APPROVAL','assembly_scene':str(scad.relative_to(R)),'results':logs,'main_slab_red_and_remaining_interference_NOT_hidden':True,'PCB_parts_are_height_proxies_other_main_parts_and_straps_NOT_fully_modelled':True,'source_sha256':initial,'physical_test':False,'goal_complete':False},indent=2)+'\n');print('CSG review scene compile checks passed')
