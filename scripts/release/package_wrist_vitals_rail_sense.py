import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import hashlib,json,zipfile
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/wrist-vitals/rail-sense';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for name in ['native-check.json','rule-check-summary.json','conditional-sense-screen.json']:
 d=json.loads((O/name).read_text())
 for rel,h in {**d.get('sha256',{}),**d.get('source_sha256',{})}.items():assert sha(R/rel)==h,rel
parents=[]
for stage in ['wrist-vitals/motion-sensor','stm32u575-motion-bus','lis2dw12-fifo-driver']:
 p=R/'hardware/v10/research'/stage/'review-manifest.json';d=json.loads(p.read_text())
 for rel,h in d['files'].items():assert sha(R/rel)==h,rel
 parents.append({'stage':stage,'unchanged_files':len(d['files'])})
files={p for p in O.rglob('*')if p.is_file()and 'sources'not in p.relative_to(O).parts and p.name not in ['review-manifest.json','package-check.json']}
files|={R/'scripts'/_script_path(q) for q in ['build_wrist_vitals_rail_sense.py','check_wrist_vitals_rail_sense.py','audit_wrist_vitals_rail_sense.py','screen_wrist_vitals_rail_sense.py','render_wrist_vitals_rail_sense.py','package_wrist_vitals_rail_sense.py','kicad_sexpr.py','kicad_sheet_writer.py']}
files.add(R/'hardware/current-requirements.json')
m=O/'review-manifest.json';d={'stage':'health-two-rail-ADC-candidate-circuit','schematic_refs':354,'PCB_footprints':352,'ERC':0,'DRC':307,'reported_unconnected_items':499,'whole_native_unrouted_graph_edges':906,'missing_footprints':['U1561','Y1501'],'new_sense_GPIOs':['PA5/H12/ADC1_IN10','PA7/K14/ADC1_IN12'],'firmware_changed':False,'ADC_power_sequence_and_physical_qualification':False,'production_ready':False,'goal_complete':False,'frozen_parent_manifests_verified':parents,'files':{str(p.relative_to(R)):sha(p)for p in sorted(files)}}
m.write_text(json.dumps(d,indent=2)+'\n');files.add(m);z=R/'release/rehber-saglik-besleme-izleme-inceleme.zip'
with zipfile.ZipFile(z,'w',zipfile.ZIP_DEFLATED,compresslevel=9)as a:
 for p in sorted(files):a.write(p,str(p.relative_to(R)))
with zipfile.ZipFile(z)as a:
 assert a.testzip()is None
 assert set(a.namelist())=={str(p.relative_to(R))for p in files}
 for p in files:assert hashlib.sha256(a.read(str(p.relative_to(R)))).hexdigest()==sha(p)
check={'status':'PASS_NATIVE_SCHEMATIC_PCB_SOURCE_AND_ZIP_HASHES','archive':str(z.relative_to(R)),'archive_sha256':sha(z),'ZIP_files':len(files),'ZIP_bytes':z.stat().st_size,'manifest_files':len(d['files']),'frozen_parent_manifests_verified':parents,'physical_test':False,'goal_complete':False};(O/'package-check.json').write_text(json.dumps(check,indent=2)+'\n');print(json.dumps(check))
