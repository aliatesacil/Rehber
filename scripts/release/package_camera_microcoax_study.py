import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze a SMALL, explicitly rejected camera cable study with isolated replay."""
from pathlib import Path
import os,json,hashlib,shutil,subprocess,tempfile,zipfile,math
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/camera-microcoax-study';M=R/'mechanical/v33-camera-microcoax'
assert not(O/'review-manifest.json').exists()
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
scripts=['build_camera_microcoax_study.py','check_camera_microcoax_envelope.py','render_camera_microcoax_study.py']
names=['study.json','native-check.json','render-check.json'];reports={n:json.loads((O/n).read_text())for n in names}
files={Path(__file__)}|{R/'scripts'/_script_path(n) for n in scripts}
for report in reports.values():
 for f,h in {**report.get('source_sha256',{}),**report.get('artifacts',{})}.items():
  assert sha(R/f)==h,f;files.add(R/f)
files|={f for folder in [O,M]for f in folder.rglob('*')if f.is_file()}
initial={str(f.relative_to(R)):sha(f)for f in sorted(files)}
env={**os.environ,'LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu','PYTHONPATH':'/tmp/rehber-build-tools/kicad/usr/lib/python3/dist-packages','QT_QPA_PLATFORM':'offscreen'}
logs=[];venv=R/'.tools/placement-python/bin/python'
def equal(a,b):
 if isinstance(a,float)and isinstance(b,(float,int)):return math.isclose(a,b,rel_tol=0,abs_tol=1e-8)
 if type(a)!=type(b):return False
 if isinstance(a,dict):return a.keys()==b.keys()and all(equal(a[k],b[k])for k in a)
 if isinstance(a,list):return len(a)==len(b)and all(equal(x,y)for x,y in zip(a,b))
 return a==b
def replay(root,label):
 local=root/O.relative_to(R);manifest=local/'review-manifest.json'
 if manifest.exists():manifest.unlink()
 for script in scripts:
  q=subprocess.run([str(venv),str(root/'scripts'/_script_path(script))],cwd=root,env=env,capture_output=True,text=True,timeout=600)
  logs.append({'replay':label,'script':script,'returncode':q.returncode,'output':q.stdout+q.stderr})
  print(label,script,q.returncode,flush=True);assert q.returncode==0,logs[-1]
 for name in names:
  actual=json.loads((local/name).read_text())
  for f,h in actual['source_sha256'].items():assert sha(root/f)==h,(label,name,f)
  for f,h in actual.get('artifacts',{}).items():assert sha(root/f)==h,(label,name,f)
  # Generated report hashes can reflect numeric serialization: validate them locally,
  # compare all substantive data numerically and compare the visible SVG exactly.
  aa={k:v for k,v in actual.items()if k not in ['source_sha256','artifacts']}
  bb={k:v for k,v in reports[name].items()if k not in ['source_sha256','artifacts']}
  assert equal(aa,bb),(label,name)
 assert (local/'core-map.csv').read_bytes()==(O/'core-map.csv').read_bytes()
 assert (local/'preview/routing-study.svg').read_bytes()==(O/'preview/routing-study.svg').read_bytes()
with tempfile.TemporaryDirectory(prefix='rehber-microcoax-source-')as tmp:
 root=Path(tmp)
 for f in sorted(files):q=root/f.relative_to(R);q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(f,q)
 replay(root,'source_closure')
assert all(sha(R/f)==h for f,h in initial.items())
manifest=O/'review-manifest.json'
manifest_text=json.dumps({'stage':'camera_microcoax_REJECTED_reserved_camera_collision_and_actual_host_port_outside_body','scope':'small study source closure; NOT full KiCad project or parent archive','files':initial,'physical_test':False,'goal_complete':False},indent=2)+'\n'
archive=R/'release/rehber-kamera-mikrokoaks-arastirma.zip';pending=archive.with_suffix('.pending.zip')
assert not archive.exists()and not pending.exists()
with zipfile.ZipFile(pending,'w',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
 for f in sorted(files):z.write(f,str(f.relative_to(R)))
 z.writestr(str(manifest.relative_to(R)),manifest_text)
with tempfile.TemporaryDirectory(prefix='rehber-microcoax-zip-')as tmp:
 root=Path(tmp)
 with zipfile.ZipFile(pending)as z:assert z.testzip()is None;z.extractall(root)
 for f,h in json.loads((root/manifest.relative_to(R)).read_text())['files'].items():assert sha(root/f)==h,f
 replay(root,'exact_zip')
assert all(sha(R/f)==h for f,h in initial.items())
manifest.write_text(manifest_text);pending.rename(archive)
proof={'status':'PASS_SMALL_STUDY_SOURCE_CLOSURE_AND_EXACT_ZIP_REPLAY_NOT_DESIGN_ACCEPTANCE','archive':str(archive.relative_to(R)),'archive_SHA256':sha(archive),'files':len(files)+1,'manifest_SHA256':sha(manifest),'report_numeric_abs_tolerance':1e-8,'source_hashes_validated_within_each_replay':True,'SVG_and_core_map_exact_replay':True,'PNG_byte_identity_NOT_claimed':True,'all10_native_queries_replayed_with5_reserved_camera_collisions_and5_empty_case_intersections':True,'main_KiCad_and_firmware_NOT_modified':True,'physical_test':False,'goal_complete':False,'replay_stdout':logs}
out=R/'release/rehber-kamera-mikrokoaks-paket-denetimi.json';out.write_text(json.dumps(proof,indent=2)+'\n')
(O/'package-check.json').write_text(json.dumps({k:v for k,v in proof.items()if k!='replay_stdout'},indent=2)+'\n')
print(json.dumps({k:proof[k]for k in ['status','archive','archive_SHA256','files']}))
