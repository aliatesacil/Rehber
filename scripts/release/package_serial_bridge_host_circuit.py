import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Preflight isolated native replay before freezing; then replay exact ZIP."""
from pathlib import Path
import os,json,hashlib,tempfile,subprocess,shutil,zipfile
R=Path(__file__).resolve().parents[2];rel=Path('hardware/v10/research/serial-bridge-host-circuit');O=R/rel;sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert not(O/'review-manifest.json').exists(),'Frozen stage'
parents=[]
for stage,filename in [('slider-feedback-circuit','review-manifest.json'),('camera-window-interlock','review-manifest.json'),('stm32u575-serial-camera','delivery-manifest.json')]:
 p=R/'hardware/v10/research'/stage/filename;d=json.loads(p.read_text());count=0
 for f,h in d['files'].items():
  if f in {'README.md','hardware/current-requirements.json','release/v10/completion-audit.json'}:continue
  assert sha(R/f)==h,f;count+=1
 parents.append({'manifest':str(p.relative_to(R)),'SHA256':sha(p),'unchanged_files':count})
report=json.loads((O/'native-check.json').read_text())
for f,h in report['source_sha256'].items():assert sha(R/f)==h,f
files={p for p in O.rglob('*')if p.is_file()and p.name not in ['review-manifest.json','package-check.json']}
# Local project library and parent raw PCB sources used by generation/audit.
for stage in ['slider-feedback-circuit','camera-window-interlock']:
 base=R/'hardware/v10/research'/stage
 files|={p for p in base.rglob('*')if p.is_file()and not({'sources','preview'}&set(p.relative_to(base).parts))}
files|={R/f for f in report['source_sha256']}|{Path(__file__)}
env={**os.environ,'LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu','PYTHONPATH':'/tmp/rehber-build-tools/kicad/usr/lib/python3/dist-packages','QT_QPA_PLATFORM':'offscreen'}
logs=[]
def replay(root):
 local=root/rel
 if(local/'review-manifest.json').exists():(local/'review-manifest.json').unlink()
 for script in ['build_serial_bridge_host_circuit.py','check_serial_bridge_host_circuit.py']:
  p=subprocess.run(['/usr/bin/python3',str(root/'scripts'/_script_path(script))],cwd=root,text=True,capture_output=True,env=env);logs.append(p.stdout+p.stderr);assert p.returncode==0,logs[-1]
 actual=json.loads((local/'native-check.json').read_text());assert actual==report,{k:(actual.get(k),report.get(k))for k in set(actual)|set(report)if actual.get(k)!=report.get(k)}
# Fix all replay issues before producing immutable evidence.
with tempfile.TemporaryDirectory(prefix='rehber-host-circuit-preflight-')as temp:
 root=Path(temp)
 for p in sorted(files):target=root/p.relative_to(R);target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,target)
 replay(root)
manifest=O/'review-manifest.json';manifest.write_text(json.dumps({'stage':'full384ref_eight_MCU_pin_bridge_host_transition_candidate','new_parts_staged_outside_body':True,'active_camera_bridge_or_full_fit_not_implemented':True,'ERC_expected_legacy_open_net_warnings':8,'DRC_geometry_inherited_unchanged':328,'schematic_parity_violations':0,'physical_test':False,'goal_complete':False,'frozen_parents_verified':parents,'files':{str(p.relative_to(R)):sha(p)for p in sorted(files)}},indent=2)+'\n');files.add(manifest)
zpath=R/'release/rehber-kicad-v26-seri-kamera-host-devresi-inceleme.zip';assert not zpath.exists()
with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
 for p in sorted(files):z.write(p,str(p.relative_to(R)))
with tempfile.TemporaryDirectory(prefix='rehber-host-circuit-zip-replay-')as temp:
 root=Path(temp)
 with zipfile.ZipFile(zpath)as z:assert z.testzip()is None;z.extractall(root)
 for f,h in json.loads((root/rel/'review-manifest.json').read_text())['files'].items():assert sha(root/f)==h,f
 replay(root)
proof=R/'release/rehber-kicad-v26-seri-kamera-host-devresi-paket-denetimi.json';proof.write_text(json.dumps({'status':'PASS_PREFLIGHT_AND_EXACT_ZIP_ISOLATED_NATIVE_KICAD_REPLAY','archive':str(zpath.relative_to(R)),'ZIP_files':len(files),'ZIP_SHA256':sha(zpath),'native_reports_identical':True,'source_manifest_hashes_verified':True,'schematic_refs':384,'ERC_expected_legacy_warning_count':8,'DRC_geometry':328,'parity':0,'whole_graph_unrouted_edges':984,'KiCad_runtime_external':True,'manufacturer_PDFs_not_included':True,'physical_test':False,'goal_complete':False,'replay_stdout':logs},indent=2)+'\n')
(O/'package-check.json').write_text(json.dumps({'status':'PASS_FROZEN_PARENTS_AND_TWO_ISOLATED_NATIVE_REPLAYS','archive':str(zpath.relative_to(R)),'ZIP_files':len(files),'ZIP_bytes':zpath.stat().st_size,'SHA256':sha(zpath),'replay':str(proof.relative_to(R)),'replay_SHA256':sha(proof),'frozen_parents_verified':parents,'physical_test':False,'goal_complete':False},indent=2)+'\n');print(json.dumps({'archive':str(zpath.relative_to(R)),'files':len(files),'SHA256':sha(zpath)}))
