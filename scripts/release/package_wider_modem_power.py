import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import os,json,hashlib,shutil,subprocess,tempfile,zipfile,math
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/wider-modem-power';assert not(O/'review-manifest.json').exists();sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();files={Path(__file__)}|{R/'scripts'/_script_path(name) for name in ['build_wider_modem_power.py','check_wider_modem_power.py','audit_wider_modem_connectivity.py','screen_wider_modem_resistance.py','render_wider_modem_power.py']};names=['build-check.json','native-check.json','connectivity-audit.json','resistance-screen.json','render-check.json'];reports={n:json.loads((O/n).read_text()) for n in names};parent=R/'hardware/v10/research/thin-ferrite-candidate/review-manifest.json';skip={'README.md','hardware/current-requirements.json','release/v10/completion-audit.json'}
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
 for script in ['build_wider_modem_power.py','check_wider_modem_power.py','audit_wider_modem_connectivity.py','screen_wider_modem_resistance.py','render_wider_modem_power.py']:
  python=str(venv)
  p=subprocess.run([python,'-X','faulthandler',str(root/'scripts'/_script_path(script))],cwd=root,env=env,capture_output=True,text=True,timeout=600);logs.append({'script':script,'returncode':p.returncode,'output':p.stdout+p.stderr});assert p.returncode==0,logs[-1]
 for n in ['build-check.json','native-check.json','connectivity-audit.json','resistance-screen.json']:
  actual=json.loads((local/n).read_text());assert equal(actual,reports[n]),{'report':n,'keys':[k for k in actual if not equal(actual.get(k),reports[n].get(k))]}
 actual=json.loads((local/'render-check.json').read_text());assert actual['source_sha256']==reports['render-check.json']['source_sha256'],{'render_source_hash_differences':{k:[reports['render-check.json']['source_sha256'].get(k),v]for k,v in actual['source_sha256'].items()if reports['render-check.json']['source_sha256'].get(k)!=v}};assert actual['normalized_cropped_svg_geometry_hash']==reports['render-check.json']['normalized_cropped_svg_geometry_hash']
with tempfile.TemporaryDirectory(prefix='rehber-rear-source-')as tmp:
 root=Path(tmp)
 for f in sorted(files):q=root/f.relative_to(R);q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(f,q)
 replay(root)
manifest=O/'review-manifest.json';manifest_text=json.dumps({'stage':'v38_selected_power_widths_and_lower_trace_R_NOT_PI_fullfit_or_manufacturing_approval','parent_manifest':str(parent.relative_to(R)),'parent_manifest_SHA256':sha(parent),'physical_test':False,'goal_complete':False,'files':{str(f.relative_to(R)):sha(f)for f in sorted(files)}},indent=2)+'\n';files.add(manifest)
archive=R/'release/rehber-v38-genis-besleme-izleri-kicad-inceleme.zip';assert not archive.exists()
pending_archive=archive.with_suffix('.pending.zip');assert not pending_archive.exists()
with zipfile.ZipFile(pending_archive,'w',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
 for f in sorted(files):
  if f==manifest:z.writestr(str(f.relative_to(R)),manifest_text)
  else:z.write(f,str(f.relative_to(R)))
with tempfile.TemporaryDirectory(prefix='rehber-rear-zip-')as tmp:
 root=Path(tmp)
 with zipfile.ZipFile(pending_archive)as z:assert z.testzip()is None;z.extractall(root)
 for f,h in json.loads((root/manifest.relative_to(R)).read_text())['files'].items():assert sha(root/f)==h,f
 replay(root)
manifest.write_text(manifest_text);pending_archive.rename(archive)
proof={'status':'PASS_SOURCE_AND_EXACT_ZIP_WIDER_POWER_CONNECTIVITY_RESISTANCE_REPLAY','archive':str(archive.relative_to(R)),'archive_SHA256':sha(archive),'files':len(files),'source_exact_build_and_native_reports_replayed':True,'report_numeric_abs_tolerance':1e-8,'native_svg_body_crops_normalized_geometry_hash_same':True,'full_native_SVG_timestamp_and_PNG_byte_identity_not_claimed':True,'all15signal_pairs_10ground_returns_common1466pad_partitions_and_source_poses_preservation_replayed':True,'no_new_copper_items_or_pose_change_existing_selected_widths_increased':True,'all794_copper_UUIDs_centerlines_and_all297footprints_preserved_native_trace_budget_replayed':True,'original_parents_and_firmware_not_rebuilt':True,'native297_refs_all_values_identities_XML_pin_nodes_preserved':True,'no_PI_factory_mount_tolerance_strength_fullfit_mass_safety_or_health_proof':True,'physical_test':False,'goal_complete':False,'replay_stdout':logs};out=R/'release/rehber-v38-genis-besleme-izleri-paket-denetimi.json';out.write_text(json.dumps(proof,indent=2)+'\n');(O/'package-check.json').write_text(json.dumps({**{k:v for k,v in proof.items()if k!='replay_stdout'},'proof':str(out.relative_to(R)),'proof_SHA256':sha(out)},indent=2)+'\n');print(json.dumps({k:proof[k]for k in ['status','archive','archive_SHA256','files']}))
