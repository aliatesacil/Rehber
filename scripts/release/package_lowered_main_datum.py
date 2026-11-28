import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze lowered datum with explicit source and exact archive replay."""
from pathlib import Path
import os,json,hashlib,shutil,subprocess,tempfile,zipfile,math
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/lowered-main-datum';assert not(O/'review-manifest.json').exists();sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();files={Path(__file__)};reports={n:json.loads((O/n).read_text()) for n in ['datum-check.json','probe-check.json']};parent=R/'hardware/v10/research/four-layer-thin-main/review-manifest.json';frozen=json.loads(parent.read_text());skip={'README.md','hardware/current-requirements.json','release/v10/completion-audit.json'}
for name,h in frozen['files'].items():
 if name in skip:continue
 assert sha(R/name)==h,name;files.add(R/name)
files.add(parent)
for stage in ['health-host-main','compact-moving-camera']:
 m=R/'hardware/v10/research'/stage/'review-manifest.json';files.add(m)
 for name,h in json.loads(m.read_text())['files'].items():
  if name in skip:continue
  assert sha(R/name)==h,name;files.add(R/name)
for rep in reports.values():
 for name,h in {**rep['source_sha256'],**rep.get('artifacts',{})}.items():assert sha(R/name)==h,name;files.add(R/name)
files|={p for p in O.rglob('*') if p.is_file()};files.add(R/'mechanical/v26-lowered-main/lowered_main.scad')
venv=R/'.tools/placement-python/bin/python';logs=[]
def equal(a,b):
 if isinstance(a,float) and isinstance(b,(float,int)):return math.isclose(a,b,rel_tol=0,abs_tol=1e-8)
 if type(a)!=type(b):return False
 if isinstance(a,dict):return a.keys()==b.keys() and all(equal(a[k],b[k]) for k in a)
 if isinstance(a,list):return len(a)==len(b) and all(equal(x,y) for x,y in zip(a,b))
 return a==b
def replay(root):
 local=root/O.relative_to(R);m=local/'review-manifest.json'
 if m.exists():m.unlink()
 for script in ['screen_lowered_main_datum.py','probe_lowered_main_datum.py']:
  p=subprocess.run([str(venv),str(root/'scripts'/_script_path(script))],cwd=root,env=os.environ.copy(),capture_output=True,text=True,timeout=300);logs.append({'script':script,'returncode':p.returncode,'output':p.stdout+p.stderr});assert p.returncode==0,logs[-1]
 for name,expected in reports.items():assert equal(json.loads((local/name).read_text()),expected),name
 assert sha(local/'datum-comparison.png')==sha(O/'datum-comparison.png')
with tempfile.TemporaryDirectory(prefix='rehber-lowered-source-') as tmp:
 root=Path(tmp)
 for f in sorted(files):q=root/f.relative_to(R);q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(f,q)
 replay(root)
manifest=O/'review-manifest.json';manifest.write_text(json.dumps({'stage':'lowered_main_Z_datum_and_cut_MCAD_reservation_NOT_native_relayout_or_full_fit','parent_manifest':str(parent.relative_to(R)),'parent_manifest_SHA256':sha(parent),'physical_test':False,'goal_complete':False,'files':{str(f.relative_to(R)):sha(f) for f in sorted(files)}},indent=2)+'\n');files.add(manifest)
archive=R/'release/rehber-alcaltilmis-ana-kart-mekanik-inceleme.zip';assert not archive.exists()
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for f in sorted(files):z.write(f,str(f.relative_to(R)))
with tempfile.TemporaryDirectory(prefix='rehber-lowered-zip-') as tmp:
 root=Path(tmp)
 with zipfile.ZipFile(archive) as z:assert z.testzip() is None;z.extractall(root)
 for name,h in json.loads((root/manifest.relative_to(R)).read_text())['files'].items():assert sha(root/name)==h,name
 replay(root)
proof={'status':'PASS_SOURCE_AND_EXACT_ZIP_LOWERED_DATUM_MCAD_REPLAY','archive':str(archive.relative_to(R)),'archive_SHA256':sha(archive),'files':len(files),'parent_files_verified_not_rebuilt':True,'six_Z_J701_scenarios_replayed':True,'eleven_OpenSCAD_intersections_replayed':True,'reports_numeric_tolerance_mm_or_mm3_or_mm2':1e-8,'projection_PNG_hash_same':True,'native_PCB_not_changed':True,'no_full_fit_manufacturing_safety_mass_or_health_validation':True,'physical_test':False,'goal_complete':False,'replay_stdout':logs};proofpath=R/'release/rehber-alcaltilmis-ana-kart-paket-denetimi.json';proofpath.write_text(json.dumps(proof,indent=2)+'\n');(O/'package-check.json').write_text(json.dumps({**{k:v for k,v in proof.items() if k!='replay_stdout'},'proof':str(proofpath.relative_to(R)),'proof_SHA256':sha(proofpath)},indent=2)+'\n');print(json.dumps({k:proof[k] for k in ['status','archive','archive_SHA256','files']}))
