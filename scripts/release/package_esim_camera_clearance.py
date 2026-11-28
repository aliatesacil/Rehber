import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze saved-pose relocation, retaining rejected case fit and failed first attempts."""
from pathlib import Path
import os,json,hashlib,shutil,subprocess,tempfile,zipfile,math
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/esim-camera-clearance'
assert not(O/'review-manifest.json').exists()
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
scripts=['build_esim_camera_clearance.py','check_esim_camera_clearance.py','audit_esim_clearance_connectivity.py','check_esim_clearance_height.py','audit_esim_case_floor.py','render_esim_clearance.py']
names=['placement.json','build-check.json','native-check.json','connectivity-audit.json','height-check.json','floor-audit.json','render-check.json'];reports={n:json.loads((O/n).read_text())for n in names}
files={Path(__file__),R/'scripts/solve_esim_camera_clearance.py'}|{R/'scripts'/_script_path(n) for n in scripts}
for report in reports.values():
 for f,h in {**report.get('source_sha256',{}),**report.get('artifacts',{})}.items():
  assert sha(R/f)==h,f;files.add(R/f)
files|={f for folder in [O,R/'mechanical/v39-esim-clearance']for f in folder.rglob('*')if f.is_file()and f.suffix!='.kicad_prl'}
initial={str(f.relative_to(R)):sha(f)for f in sorted(files)}
env={**os.environ,'LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu','PYTHONPATH':'/tmp/rehber-build-tools/kicad/usr/lib/python3/dist-packages','QT_QPA_PLATFORM':'offscreen','KICAD9_SYMBOL_DIR':'/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols'}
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
 assert (local/'preview/esim-before-after.svg').read_bytes()==(O/'preview/esim-before-after.svg').read_bytes()
 assert (local/'rehber-v40-esim-clearance.kicad_pcb').read_bytes()==(O/'rehber-v40-esim-clearance.kicad_pcb').read_bytes()
assert all(sha(R/f)==h for f,h in initial.items())
manifest=O/'review-manifest.json'
manifest_text=json.dumps({'stage':'native15_esim_relocation_CASE_HEIGHT_FAILURE_RETAINED_NOT_ADOPTED','scope':'native297 main KiCad relocation candidate plus required source inputs; height failure retained; NOT full system or accepted layout','files':initial,'physical_test':False,'goal_complete':False},indent=2)+'\n'
archive=R/'release/rehber-esim-kasa-yukseklik-kicad-inceleme.zip';pending=archive.with_suffix('.pending.zip')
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
proof={'status':'PASS_SAVED_NATIVE15_POSES_EXACT_ZIP_REPLAY_CASE_HEIGHT_REJECTION_RETAINED_NOT_ADOPTED','archive':str(archive.relative_to(R)),'archive_SHA256':sha(archive),'files':len(files)+1,'manifest_SHA256':sha(manifest),'report_numeric_abs_tolerance':1e-8,'source_hashes_validated_within_each_replay':True,'SVG_projection_and_layer_diagram_exact_replay':True,'PNG_byte_identity_NOT_claimed':True,'saved15_pose_application_NOT_new_optimization':True,'native15_no_selected_DRC_348total_and729unrouted_replayed':True,'common1466pad_graph_partitions_reaudited':True,'six_native_height_queries_one_case_overlap_and15_continuous_rigid_box_checks_replayed':True,'case_overlap12p658449mm3_and0p19mm_project_height_deficit_RETAINED':True,'all794_copper_items_and_unmoved_PCB_objects_preserved':True,'firmware_health_moving_PCB_NOT_modified':True,'physical_test':False,'goal_complete':False,'replay_stdout':logs}
out=R/'release/rehber-esim-kasa-yukseklik-paket-denetimi.json';out.write_text(json.dumps(proof,indent=2)+'\n')
(O/'package-check.json').write_text(json.dumps({k:v for k,v in proof.items()if k!='replay_stdout'},indent=2)+'\n')
print(json.dumps({k:proof[k]for k in ['status','archive','archive_SHA256','files']}))
