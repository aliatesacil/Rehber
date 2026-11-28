import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import os,json,hashlib,shutil,subprocess,tempfile,zipfile,math
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/rear-rf-main';assert not(O/'review-manifest.json').exists();sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();files={Path(__file__)};names=['build-check.json','native-check.json','height-check.json','cut-support-check.json','render-check.json'];reports={n:json.loads((O/n).read_text()) for n in names};parent=R/'hardware/v10/research/lowered-main-datum/review-manifest.json';skip={'README.md','hardware/current-requirements.json','release/v10/completion-audit.json'}
for f,h in json.loads(parent.read_text())['files'].items():
 if f in skip:continue
 assert sha(R/f)==h,f;files.add(R/f)
files.add(parent)
for report in reports.values():
 for f,h in {**report.get('source_sha256',{}),**report.get('artifacts',{})}.items():assert sha(R/f)==h,f;files.add(R/f)
files|={f for f in O.rglob('*')if f.is_file() and f.suffix!='.kicad_prl'}
env={**os.environ,'LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu','PYTHONPATH':'/tmp/rehber-build-tools/kicad/usr/lib/python3/dist-packages','QT_QPA_PLATFORM':'offscreen','KICAD9_SYMBOL_DIR':'/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols'};venv=R/'.tools/placement-python/bin/python';logs=[]
def equal(a,b):
 if isinstance(a,float) and isinstance(b,(float,int)):return math.isclose(a,b,rel_tol=0,abs_tol=1e-8)
 if type(a)!=type(b):return False
 if isinstance(a,dict):return a.keys()==b.keys()and all(equal(a[k],b[k])for k in a)
 if isinstance(a,list):return len(a)==len(b)and all(equal(x,y)for x,y in zip(a,b))
 return a==b
def replay(root):
 local=root/O.relative_to(R);m=local/'review-manifest.json'
 if m.exists():m.unlink()
 for script in ['build_rear_rf_main.py','check_rear_rf_main.py','check_rear_rf_cut_support.py','screen_rear_rf_height.py','render_rear_rf_main.py']:
  python='/usr/bin/python3'if script.startswith('build')else str(venv)
  p=subprocess.run([python,'-X','faulthandler',str(root/'scripts'/_script_path(script))],cwd=root,env=env,capture_output=True,text=True,timeout=600);logs.append({'script':script,'returncode':p.returncode,'output':p.stdout+p.stderr});assert p.returncode==0,logs[-1]
 for n in ['build-check.json','native-check.json','cut-support-check.json','height-check.json']:
  actual=json.loads((local/n).read_text());assert equal(actual,reports[n]),{'report':n,'keys':[k for k in actual if not equal(actual.get(k),reports[n].get(k))]}
 actual=json.loads((local/'render-check.json').read_text());assert actual['source_sha256']==reports['render-check.json']['source_sha256'];assert actual['normalized_cropped_svg_geometry_hash']==reports['render-check.json']['normalized_cropped_svg_geometry_hash']
with tempfile.TemporaryDirectory(prefix='rehber-rear-source-')as tmp:
 root=Path(tmp)
 for f in sorted(files):q=root/f.relative_to(R);q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(f,q)
 replay(root)
manifest=O/'review-manifest.json';manifest.write_text(json.dumps({'stage':'v31_native295_rear_RF_11F_local_relocations_NOT_full_assembly_or_route','parent_manifest':str(parent.relative_to(R)),'parent_manifest_SHA256':sha(parent),'physical_test':False,'goal_complete':False,'files':{str(f.relative_to(R)):sha(f)for f in sorted(files)}},indent=2)+'\n');files.add(manifest)
archive=R/'release/rehber-v31-arka-rf-kicad-inceleme.zip';assert not archive.exists()
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
 for f in sorted(files):z.write(f,str(f.relative_to(R)))
with tempfile.TemporaryDirectory(prefix='rehber-rear-zip-')as tmp:
 root=Path(tmp)
 with zipfile.ZipFile(archive)as z:assert z.testzip()is None;z.extractall(root)
 for f,h in json.loads((root/manifest.relative_to(R)).read_text())['files'].items():assert sha(root/f)==h,f
 replay(root)
proof={'status':'PASS_SOURCE_AND_EXACT_ZIP_NATIVE_REAR_RF_HEIGHT_AND_RENDER_REPLAY','archive':str(archive.relative_to(R)),'archive_SHA256':sha(archive),'files':len(files),'source_exact_build_and_native_reports_replayed':True,'height_numeric_abs_tolerance':1e-8,'native_svg_body_crops_normalized_geometry_hash_same':True,'full_native_SVG_timestamp_and_PNG_byte_identity_not_claimed':True,'eight_conditional_MCAD_height_probes_replayed':True,'original_parents_and_firmware_not_rebuilt':True,'native_existing295_new0_parts':True,'no_mass_full_fit_power_return_current_safety_health_or_manufacturing_proof':True,'physical_test':False,'goal_complete':False,'replay_stdout':logs};out=R/'release/rehber-v31-arka-rf-paket-denetimi.json';out.write_text(json.dumps(proof,indent=2)+'\n');(O/'package-check.json').write_text(json.dumps({**{k:v for k,v in proof.items()if k!='replay_stdout'},'proof':str(out.relative_to(R)),'proof_SHA256':sha(out)},indent=2)+'\n');print(json.dumps({k:proof[k]for k in ['status','archive','archive_SHA256','files']}))
