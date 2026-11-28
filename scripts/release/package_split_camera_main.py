import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze v27 partition and sweep evidence after isolated source/ZIP replay."""
from pathlib import Path
import os,json,hashlib,shutil,subprocess,tempfile,zipfile,math
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/split-camera-main';M=R/'hardware/v10/research/compact-moving-camera';assert not(O/'review-manifest.json').exists(),'Frozen stage'
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
names=['build-check.json','native-check.json','sweep-check.json','visual-check.json'];reports={n:json.loads((O/n).read_text()) for n in names};files={Path(__file__)};parents=[]
for rel in ['hardware/v10/research/serial-bridge-host-circuit/review-manifest.json','hardware/v10/research/compact-moving-camera/review-manifest.json']:
 p=R/rel;m=json.loads(p.read_text());count=0
 for f,h in m['files'].items():
  if f in ['README.md','hardware/current-requirements.json','release/v10/completion-audit.json']:continue
  assert sha(R/f)==h,f;count+=1
 parents.append({'manifest':rel,'SHA256':sha(p),'verified_files':count});files.add(p)
for report in reports.values():
 for f,h in {**report.get('source_sha256',{}),**report.get('artifacts',{})}.items():assert sha(R/f)==h,f;files.add(R/f)
# Both independent KiCad projects/libraries are delivered. Only v27 builder,
# checker and swept-window screen are replayed, not the old moving solver.
for stage in [O,M]:files|={f for f in stage.rglob('*') if f.is_file() and f.suffix not in ['.kicad_prl']}
env={**os.environ,'LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu','PYTHONPATH':'/tmp/rehber-build-tools/kicad/usr/lib/python3/dist-packages','QT_QPA_PLATFORM':'offscreen','KICAD9_SYMBOL_DIR':'/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols','KICAD_STOCK_DATA_HOME':'/tmp/rehber-build-tools/kicad/usr/share/kicad'}
venv=R/'.tools/placement-python/bin/python';logs=[]
def equivalent(a,b):
 if isinstance(a,float) and isinstance(b,(int,float)):return math.isclose(a,b,rel_tol=0,abs_tol=1e-8)
 if type(a)!=type(b):return False
 if isinstance(a,dict):return a.keys()==b.keys() and all(equivalent(a[k],b[k]) for k in a)
 if isinstance(a,list):return len(a)==len(b) and all(equivalent(x,y) for x,y in zip(a,b))
 return a==b
def replay(root):
 local=root/O.relative_to(R);manifest=local/'review-manifest.json'
 if manifest.exists():manifest.unlink()
 for script in ['build_split_camera_main.py','check_split_camera_main.py','screen_split_camera_sweep.py']:
  python=str(venv) if script.startswith('screen') else '/usr/bin/python3'
  p=subprocess.run([python,str(root/'scripts'/_script_path(script))],cwd=root,env=env,text=True,capture_output=True,timeout=300);logs.append({'script':script,'output':p.stdout+p.stderr});assert p.returncode==0,logs[-1]
 for name in ['build-check.json','native-check.json']:assert json.loads((local/name).read_text())==reports[name],name
 assert equivalent(json.loads((local/'sweep-check.json').read_text()),reports['sweep-check.json'])
 assert sha(local/'preview/main-window-impact.png')==reports['sweep-check.json']['artifacts'][str((O/'preview/main-window-impact.png').relative_to(R))]
with tempfile.TemporaryDirectory(prefix='rehber-split-preflight-') as tmp:
 root=Path(tmp)
 for p in sorted(files):dst=root/p.relative_to(R);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dst)
 replay(root)
manifest=O/'review-manifest.json';manifest.write_text(json.dumps({'stage':'v27_338fixed65moving_partition_and_continuous_window_impact_NOT_FIT','frozen_parents_verified':parents,'physical_test':False,'goal_complete':False,'files':{str(p.relative_to(R)):sha(p) for p in sorted(files)}},indent=2)+'\n');files.add(manifest)
archive=R/'release/rehber-v27-sabit-hareketli-kart-ayrimi-inceleme.zip';assert not archive.exists()
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for p in sorted(files):z.write(p,str(p.relative_to(R)))
with tempfile.TemporaryDirectory(prefix='rehber-split-zip-') as tmp:
 root=Path(tmp)
 with zipfile.ZipFile(archive) as z:assert z.testzip() is None;z.extractall(root)
 for f,h in json.loads((root/manifest.relative_to(R)).read_text())['files'].items():assert sha(root/f)==h,f
 replay(root)
proof={'status':'PASS_ISOLATED_SOURCE_AND_EXACT_ZIP_NATIVE338_PARTITION_AND_CONTINUOUS_SWEEP_REPLAY','archive':str(archive.relative_to(R)),'ZIP_files':len(files),'ZIP_SHA256':sha(archive),'build_native_reports_identical':True,'sweep_numeric_absolute_tolerance':1e-8,'map_PNG_hash_identical':True,'moving65_parent_not_rebuilt_in_this_replay':True,'two_KiCad_projects_included':True,'toolchain_and_font_external':True,'no_window_cut_or_fixed_relocation_or_full_fit':True,'physical_test':False,'goal_complete':False,'replay_stdout':logs};out=R/'release/rehber-v27-kart-ayrimi-paket-denetimi.json';out.write_text(json.dumps(proof,indent=2)+'\n');(O/'package-check.json').write_text(json.dumps({**{k:v for k,v in proof.items() if k!='replay_stdout'},'replay':str(out.relative_to(R)),'replay_SHA256':sha(out),'frozen_parents_verified':parents},indent=2)+'\n');print(json.dumps({k:proof[k] for k in ['status','archive','ZIP_files','ZIP_SHA256']}))
