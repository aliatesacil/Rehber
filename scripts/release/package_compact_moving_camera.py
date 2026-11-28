import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze after isolated recorded-placement replay; then replay exact ZIP."""
from pathlib import Path
import os,json,hashlib,shutil,subprocess,tempfile,zipfile,math
R=Path(__file__).resolve().parents[2]
O=R/'hardware/v10/research/compact-moving-camera'
assert not (O/'review-manifest.json').exists(),'Frozen stage'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
names=['geometry.json','solver-check.json','placement.json','native-check.json','access-check.json','height-check.json','render-check.json','visual-check.json']
reports={n:json.loads((O/n).read_text()) for n in names}
files={Path(__file__),R/'scripts/check_compact_moving_camera.py',R/'scripts/check_compact_access.py',R/'scripts/screen_compact_moving_height.py',R/'scripts/render_compact_moving_camera.py'}
parents=[]
for rel in ['hardware/v10/research/moving-camera-circuit/review-manifest.json','hardware/v10/research/serial-bridge-host-circuit/review-manifest.json']:
 p=R/rel;m=json.loads(p.read_text());count=0
 for f,h in m['files'].items():
  if f in ['README.md','hardware/current-requirements.json','release/v10/completion-audit.json']:continue
  assert sha(R/f)==h,f;count+=1
 parents.append({'manifest':rel,'SHA256':sha(p),'verified_files':count});files.add(p)
for report in reports.values():
 for f,h in {**report.get('source_sha256',{}),**report.get('artifacts',{})}.items():
  assert sha(R/f)==h,f;files.add(R/f)
files|={p for p in O.rglob('*') if p.is_file() and p.suffix not in ['.kicad_prl']}
env={**os.environ,'LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu','PYTHONPATH':'/tmp/rehber-build-tools/kicad/usr/lib/python3/dist-packages','QT_QPA_PLATFORM':'offscreen','KICAD9_SYMBOL_DIR':'/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols','KICAD_STOCK_DATA_HOME':'/tmp/rehber-build-tools/kicad/usr/share/kicad'}
venv=R/'.tools/placement-python/bin/python';logs=[]
def replay(root):
 local=root/O.relative_to(R);manifest=local/'review-manifest.json'
 if manifest.exists():manifest.unlink()
 for name in ['prepare_compact_moving_native.py','apply_compact_moving_native.py','check_compact_moving_camera.py','check_compact_access.py','screen_compact_moving_height.py']:
  python=str(venv) if name.startswith('screen_') else '/usr/bin/python3'
  p=subprocess.run([python,str(root/'scripts'/_script_path(name))],cwd=root,env=env,capture_output=True,text=True,timeout=300)
  logs.append({'script':name,'output':p.stdout+p.stderr});assert p.returncode==0,logs[-1]
 for name in ['native-check.json','access-check.json']:
  assert json.loads((local/name).read_text())==reports[name],name
 actual=json.loads((local/'height-check.json').read_text());expected=reports['height-check.json']
 assert actual['source_sha256']==expected['source_sha256']
 assert len(actual['results'])==len(expected['results'])==8
 for a,b in zip(actual['results'],expected['results']):
  assert math.isclose(a['volume_mm3'],b['volume_mm3'],abs_tol=1e-5),a
  assert {k:v for k,v in a.items() if k!='volume_mm3'}=={k:v for k,v in b.items() if k!='volume_mm3'}
 assert json.loads((local/'geometry.json').read_text())==reports['geometry.json']
def copy(root):
 for p in sorted(files):
  dst=root/p.relative_to(R);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dst)
with tempfile.TemporaryDirectory(prefix='rehber-compact-preflight-') as tmp:
 root=Path(tmp);copy(root);replay(root)
manifest=O/'review-manifest.json'
manifest.write_text(json.dumps({'stage':'compact65ref_two_face_XY_candidate_WITH_UNRESOLVED_HEIGHT_CONFLICTS','not_adopted_into_main_body':True,'frozen_parents_verified':parents,'physical_test':False,'goal_complete':False,'files':{str(p.relative_to(R)):sha(p) for p in sorted(files)}},indent=2)+'\n');files.add(manifest)
archive=R/'release/rehber-kompakt-hareketli-kamera-kicad-inceleme.zip';assert not archive.exists()
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for p in sorted(files):z.write(p,str(p.relative_to(R)))
with tempfile.TemporaryDirectory(prefix='rehber-compact-zip-') as tmp:
 root=Path(tmp)
 with zipfile.ZipFile(archive) as z:assert z.testzip() is None;z.extractall(root)
 for f,h in json.loads((root/manifest.relative_to(R)).read_text())['files'].items():assert sha(root/f)==h,f
 replay(root)
proof={'status':'PASS_ISOLATED_SOURCE_AND_EXACT_ZIP_RECORDED_PLACEMENT_NATIVE_ACCESS_HEIGHT_REPLAY','archive':str(archive.relative_to(R)),'ZIP_files':len(files),'ZIP_SHA256':sha(archive),'native_and_access_reports_identical':True,'height_8_results_match_with_volume_abs_tolerance_mm3':1e-5,'search_not_repeated_recorded_solver_coordinates_reapplied':True,'native_file_UUID_byte_identity_not_claimed':True,'original_native_renders_reviewed_PNG_replay_not_claimed':True,'external_tools':['KiCad9.0.2 CLI/pcbnew','OpenSCAD','Python/trimesh','ORTools only for new search'],'unresolved_height_conflicts_preserved':True,'body_fit':False,'physical_test':False,'goal_complete':False,'replay_stdout':logs}
out=R/'release/rehber-kompakt-hareketli-kamera-paket-denetimi.json';out.write_text(json.dumps(proof,indent=2)+'\n')
(O/'package-check.json').write_text(json.dumps({**{k:v for k,v in proof.items() if k!='replay_stdout'},'replay':str(out.relative_to(R)),'replay_SHA256':sha(out),'frozen_parents_verified':parents},indent=2)+'\n')
print(json.dumps({k:proof[k] for k in ['status','archive','ZIP_files','ZIP_SHA256']}))
