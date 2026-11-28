import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze only after isolated native build/check preflight; replay actual ZIP."""
from pathlib import Path
import os,hashlib,json,shutil,subprocess,tempfile,zipfile
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/moving-camera-circuit';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();assert not(O/'review-manifest.json').exists(),'Frozen stage'
reports={n:json.loads((O/n).read_text())for n in ['build-check.json','native-check.json','render-check.json','visual-check.json']};files={Path(__file__)};parents=[]
for rel in ['hardware/v10/research/serial-bridge-host-circuit/review-manifest.json','hardware/v10/research/esp32s3-serial-bridge/review-manifest.json']:
 p=R/rel;m=json.loads(p.read_text());count=0
 for f,h in m['files'].items():
  if f in ['README.md','hardware/current-requirements.json','release/v10/completion-audit.json']:continue
  assert sha(R/f)==h,f;count+=1
 parents.append({'manifest':rel,'SHA256':sha(p),'verified_files':count})
for report in reports.values():
 for f,h in {**report['source_sha256'],**report.get('artifacts',{})}.items():assert sha(R/f)==h,f;files.add(R/f)
files|={p for p in O.rglob('*')if p.is_file()};logs=[]
env={**os.environ,'LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu','PYTHONPATH':'/tmp/rehber-build-tools/kicad/usr/lib/python3/dist-packages','QT_QPA_PLATFORM':'offscreen','KICAD9_SYMBOL_DIR':'/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols','KICAD_STOCK_DATA_HOME':'/tmp/rehber-build-tools/kicad/usr/share/kicad'}
def replay(root):
 local=root/'hardware/v10/research/moving-camera-circuit';m=local/'review-manifest.json'
 if m.exists():m.unlink()
 for name in ['build_moving_camera_circuit.py','check_moving_camera_circuit.py']:
  p=subprocess.run(['/usr/bin/python3',str(root/'scripts'/_script_path(name))],cwd=root,text=True,capture_output=True,env=env);logs.append(p.stdout+p.stderr);assert not p.returncode,logs[-1]
 assert json.loads((local/'native-check.json').read_text())==reports['native-check.json']
 assert json.loads((local/'build-check.json').read_text())['source_sha256']==reports['build-check.json']['source_sha256']
with tempfile.TemporaryDirectory(prefix='rehber-moving-camera-preflight-')as tmp:
 root=Path(tmp)
 for p in sorted(files):dst=root/p.relative_to(R);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dst)
 replay(root)
manifest=O/'review-manifest.json';manifest.write_text(json.dumps({'stage':'standalone65ref_moving_camera_circuit_46retained19new','main_v26_unchanged':True,'physical_test':False,'goal_complete':False,'frozen_parents_verified':parents,'files':{str(p.relative_to(R)):sha(p)for p in sorted(files)}},indent=2)+'\n');files.add(manifest)
zpath=R/'release/rehber-hareketli-kamera-65-parca-kicad-inceleme.zip';assert not zpath.exists()
with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
 for p in sorted(files):z.write(p,str(p.relative_to(R)))
with tempfile.TemporaryDirectory(prefix='rehber-moving-camera-zip-')as tmp:
 root=Path(tmp)
 with zipfile.ZipFile(zpath)as z:assert z.testzip()is None;z.extractall(root)
 for f,h in json.loads((root/'hardware/v10/research/moving-camera-circuit/review-manifest.json').read_text())['files'].items():assert sha(root/f)==h,f
 replay(root)
proof={'status':'PASS_PREFLIGHT_AND_EXACT_ZIP_NATIVE_KICAD_BUILD_CONTRACT_AND_AREA_REPLAY','archive':str(zpath.relative_to(R)),'ZIP_files':len(files),'ZIP_SHA256':sha(zpath),'native_check_reports_identical':True,'builder_source_hashes_identical':True,'native_UUID_dates_and_file_byte_identity_not_claimed':True,'KiCad_CLI_pcbnew_external':True,'PNG_replay_not_claimed_original_native_renders_visually_reviewed':True,'schema_refs':65,'retained_camera_refs':46,'new_bridge_refs':19,'ERC_errors':0,'ERC_warnings':0,'DRC_geometry_violations':8,'unrouted_edges':182,'whole_body_fit':False,'physical_test':False,'goal_complete':False,'replay_stdout':logs};out=R/'release/rehber-hareketli-kamera-65-parca-kicad-paket-denetimi.json';out.write_text(json.dumps(proof,indent=2)+'\n');(O/'package-check.json').write_text(json.dumps({**{k:v for k,v in proof.items()if k!='replay_stdout'},'replay':str(out.relative_to(R)),'replay_SHA256':sha(out),'frozen_parents_verified':parents},indent=2)+'\n');print(json.dumps({k:proof[k]for k in ['status','archive','ZIP_files','ZIP_SHA256']}))
