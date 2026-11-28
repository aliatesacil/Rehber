import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Bundle full moving-camera KiCad project, frozen first attempt and source closure."""
from pathlib import Path
import os,json,hashlib,shutil,subprocess,tempfile,zipfile,math,re
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/front-socket-clearance-moving';M=R/'mechanical/v36-clearance-moving'
assert not(O/'review-manifest.json').exists();sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
scripts=['prepare_clearance_moving.py','apply_clearance_moving.py','check_clearance_moving.py','screen_clearance_moving.py','render_clearance_moving.py']
files={Path(__file__),R/'scripts/place_clearance_moving.py'}|{R/'scripts'/_script_path(n) for n in scripts}
names=['native-check.json','height-check.json','render-check.json'];reports={n:json.loads((O/n).read_text())for n in names}
parent=R/'hardware/v10/research/front-socket-moving-camera/review-manifest.json';files.add(parent)
for f,h in json.loads(parent.read_text())['files'].items():assert sha(R/f)==h,f;files.add(R/f)
for name in ['geometry.json','solver-check.json',*names]:
 for f,h in {**json.loads((O/name).read_text()).get('source_sha256',{}),**json.loads((O/name).read_text()).get('artifacts',{})}.items():assert sha(R/f)==h,f;files.add(R/f)
files|={f for folder in [O,M]for f in folder.rglob('*')if f.is_file()and f.suffix!='.kicad_prl'}
initial={str(f.relative_to(R)):sha(f)for f in sorted(files)}
env={**os.environ,'LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu','PYTHONPATH':'/tmp/rehber-build-tools/kicad/usr/lib/python3/dist-packages','KICAD9_SYMBOL_DIR':'/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols','QT_QPA_PLATFORM':'offscreen'};python=R/'.tools/placement-python/bin/python';logs=[]
def equal(a,b):
 if isinstance(a,float)and isinstance(b,(int,float)):return math.isclose(a,b,abs_tol=1e-8,rel_tol=0)
 if type(a)!=type(b):return False
 if isinstance(a,dict):return a.keys()==b.keys()and all(equal(a[k],b[k])for k in a)
 if isinstance(a,list):return len(a)==len(b)and all(equal(x,y)for x,y in zip(a,b))
 return a==b
def svg_hash(f):
 text=re.sub(r'<title>.*?</title>','',f.read_text(),flags=re.S)
 # Native Edge.Cuts UUIDs reorder unstyled straight strokes only. Preserve all
 # other XML and require exact raster identity as an independent visual check.
 pattern=r'<path d="M[-0-9.]+ [-0-9.]+\s+L[-0-9.]+ [-0-9.]+\s*" />'
 lines=re.findall(pattern,text);assert len(lines)>=5
 return hashlib.sha256((re.sub(pattern,'STRAIGHT_LINE',text)+'\n'+'\n'.join(sorted(lines))).encode()).hexdigest()
manifest=O/'review-manifest.json';manifest_text=json.dumps({'stage':'front_socket_native65_sampled_coil_keepout_and_case_clearance_candidate_NOT_fullfit_or_mating','parent_manifest':str(parent.relative_to(R)),'parent_manifest_SHA256':sha(parent),'files':initial,'physical_test':False,'goal_complete':False},indent=2)+'\n'
archive=R/'release/rehber-on-soketli-hareketli-kamera-kicad-inceleme.zip';pending=archive.with_suffix('.pending.zip');assert not archive.exists()and not pending.exists()
with zipfile.ZipFile(pending,'w',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
 for f in sorted(files):z.write(f,str(f.relative_to(R)))
 z.writestr(str(manifest.relative_to(R)),manifest_text)
with tempfile.TemporaryDirectory(prefix='rehber-moving-clearance-zip-')as tmp:
 root=Path(tmp);local=root/O.relative_to(R)
 with zipfile.ZipFile(pending)as z:assert z.testzip()is None;z.extractall(root)
 for f,h in initial.items():assert sha(root/f)==h,f
 (local/'review-manifest.json').unlink()
 for script in scripts:
  q=subprocess.run([str(python),str(root/'scripts'/_script_path(script))],cwd=root,env=env,capture_output=True,text=True,timeout=900)
  logs.append({'script':script,'returncode':q.returncode,'output':q.stdout+q.stderr});print(script,q.returncode,flush=True);assert q.returncode==0,logs[-1]
 for name in names:
  actual=json.loads((local/name).read_text())
  for f,h in {**actual.get('source_sha256',{}),**actual.get('artifacts',{})}.items():assert sha(root/f)==h,(name,f)
  a={k:v for k,v in actual.items()if k not in ['source_sha256','artifacts']};b={k:v for k,v in reports[name].items()if k not in ['source_sha256','artifacts']};assert equal(a,b),name
 assert sha(local/'preview/two-face-map.png')==sha(O/'preview/two-face-map.png')
 for face in ['F','B']:
  assert svg_hash(local/'preview'/(face+'.svg'))==svg_hash(O/'preview'/(face+'.svg'))
  assert sha(local/'preview'/(face+'.png'))==sha(O/'preview'/(face+'.png'))
assert all(sha(R/f)==h for f,h in initial.items())
manifest.write_text(manifest_text);pending.rename(archive)
proof={'status':'PASS_EXACT_ZIP_NATIVE65_SAVED_PLACEMENT_HEIGHT_AND_RENDER_REPLAY_NOT_FULL_FIT','archive':str(archive.relative_to(R)),'archive_SHA256':sha(archive),'files':len(files)+1,'manifest_SHA256':sha(manifest),'native65_refs270_pin_function_nodes_preserved':True,'same8_DRC_type_UUID_pairs_182_unrouted':True,'source_and_parent_hash_closure_verified':True,'saved_solver_solution_reapplied_NOT_new_optimizer_run':True,'all15_height_queries_replayed':True,'remaining_carrier_main_and_mating_conflicts_retained':True,'reference_map_and_both_native_layer_PNGs_exact_replay':True,'native_SVG_only_title_and_unstyled_straight_stroke_order_normalized':True,'native_UUIDs_timestamps_and_SVG_byte_identity_NOT_claimed':True,'numeric_absolute_tolerance':1e-8,'main_PCB_and_firmware_NOT_modified':True,'physical_test':False,'goal_complete':False,'replay_stdout':logs}
out=R/'release/rehber-on-soketli-kamera-paket-denetimi.json';out.write_text(json.dumps(proof,indent=2)+'\n');(O/'package-check.json').write_text(json.dumps({k:v for k,v in proof.items()if k!='replay_stdout'},indent=2)+'\n');print(json.dumps({k:proof[k]for k in ['status','files','archive_SHA256']}))
