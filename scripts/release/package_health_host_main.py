import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Three native projects; replay new295 host/system/capacity from exact ZIP."""
from pathlib import Path
import os,json,hashlib,shutil,subprocess,tempfile,zipfile,math
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/health-host-main';A=R/'hardware/v10/research/under-battery-health';C=R/'hardware/v10/research/compact-moving-camera';assert not(O/'review-manifest.json').exists(),'Frozen stage';sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();names=['build-check.json','native-check.json','capacity-check.json','visual-check.json'];reports={n:json.loads((O/n).read_text()) for n in names};files={Path(__file__)};parents=[];mutable={'README.md','hardware/current-requirements.json','release/v10/completion-audit.json'}
for stage in [R/'hardware/v10/research/split-camera-main',A,C]:
 manifest=stage/'review-manifest.json';m=json.loads(manifest.read_text());count=0
 for f,h in m['files'].items():
  if f in mutable:continue
  assert sha(R/f)==h,f;count+=1
  if stage in [A,C]:files.add(R/f)
 parents.append({'manifest':str(manifest.relative_to(R)),'SHA256':sha(manifest),'verified_files':count});files.add(manifest)
for report in reports.values():
 for f,h in {**report.get('source_sha256',{}),**report.get('artifacts',{})}.items():assert sha(R/f)==h,f;files.add(R/f)
for stage in [O,A,C]:files|={f for f in stage.rglob('*') if f.is_file() and f.suffix!='.kicad_prl'}
env={**os.environ,'LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu','PYTHONPATH':'/tmp/rehber-build-tools/kicad/usr/lib/python3/dist-packages','QT_QPA_PLATFORM':'offscreen','KICAD9_SYMBOL_DIR':'/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols'};venv=R/'.tools/placement-python/bin/python';logs=[]
def equal(a,b):
 if isinstance(a,float) and isinstance(b,(float,int)):return math.isclose(a,b,rel_tol=0,abs_tol=1e-8)
 if type(a)!=type(b):return False
 if isinstance(a,dict):return a.keys()==b.keys() and all(equal(a[k],b[k]) for k in a)
 if isinstance(a,list):return len(a)==len(b) and all(equal(x,y) for x,y in zip(a,b))
 return a==b
def replay(root):
 local=root/O.relative_to(R);manifest=local/'review-manifest.json'
 if manifest.exists():manifest.unlink()
 for script in ['build_health_host_main.py','check_health_host_main.py','screen_health_host_main.py']:
  python=str(venv) if script.startswith('screen') else '/usr/bin/python3'
  p=subprocess.run([python,str(root/'scripts'/_script_path(script))],cwd=root,env=env,capture_output=True,text=True,timeout=300);logs.append({'script':script,'output':p.stdout+p.stderr});assert p.returncode==0,logs[-1]
 for name in ['build-check.json','native-check.json']:assert json.loads((local/name).read_text())==reports[name],name
 assert equal(json.loads((local/'capacity-check.json').read_text()),reports['capacity-check.json'])
 png=O/'preview/system-partition-and-port.png';assert sha(root/png.relative_to(R))==sha(png)
with tempfile.TemporaryDirectory(prefix='rehber-health-host-preflight-') as tmp:
 root=Path(tmp)
 for f in sorted(files):dst=root/f.relative_to(R);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(f,dst)
 replay(root)
manifest=O/'review-manifest.json';manifest.write_text(json.dumps({'stage':'v28_main295_health45_camera65_logical_partition_NOT_ROUTED_FULL_FIT','frozen_parents_verified':parents,'physical_test':False,'goal_complete':False,'files':{str(f.relative_to(R)):sha(f) for f in sorted(files)}},indent=2)+'\n');files.add(manifest)
archive=R/'release/rehber-v28-uc-kart-saglik-kamera-kicad-inceleme.zip';assert not archive.exists()
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for f in sorted(files):z.write(f,str(f.relative_to(R)))
with tempfile.TemporaryDirectory(prefix='rehber-health-host-zip-') as tmp:
 root=Path(tmp)
 with zipfile.ZipFile(archive) as z:assert z.testzip() is None;z.extractall(root)
 for f,h in json.loads((root/manifest.relative_to(R)).read_text())['files'].items():assert sha(root/f)==h,f
 replay(root)
proof={'status':'PASS_ISOLATED_SOURCE_AND_EXACT_THREE_PROJECT_ZIP_MAIN295_SYSTEM_GRAPH_CAPACITY_REPLAY','archive':str(archive.relative_to(R)),'ZIP_files':len(files),'ZIP_SHA256':sha(archive),'main_build_and_native_reports_identical':True,'capacity_numeric_abs_tolerance':1e-8,'projection_PNG_hash_identical':True,'old403ref1447pin387netgroups_equivalent_assuming_explicit_port_links':True,'136_port_mutation_cases_cover_net_topology_not_contact_current_or_parasitics':True,'three_native_projects_included':True,'aux45_and_camera65_frozen_inputs_not_rebuilt_in_this_replay':True,'native_UUID_file_byte_identity_not_claimed':True,'toolchain_and_font_external':True,'full_fit_routing_static_flex_mass_safety_not_proven':True,'physical_test':False,'goal_complete':False,'replay_stdout':logs};out=R/'release/rehber-v28-uc-kart-paket-denetimi.json';out.write_text(json.dumps(proof,indent=2)+'\n');(O/'package-check.json').write_text(json.dumps({**{k:v for k,v in proof.items() if k!='replay_stdout'},'replay':str(out.relative_to(R)),'replay_SHA256':sha(out),'frozen_parents_verified':parents},indent=2)+'\n');print(json.dumps({k:proof[k] for k in ['status','archive','ZIP_files','ZIP_SHA256']}))
