import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze rejected mechanical experiment and unimplemented serial alternative."""
from pathlib import Path
import json,hashlib,zipfile
R=Path(__file__).resolve().parents[2];A=R/'hardware/v10/research/camera-flex-leads';B=R/'hardware/v10/research/camera-serial-architecture';M=R/'mechanical/v24-flex-leads';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();mutable={'README.md','hardware/current-requirements.json','release/v10/completion-audit.json'}
assert not(A/'review-manifest.json').exists()and not(B/'review-manifest.json').exists(),'Frozen stage: create a new revision'
parents=[]
for name in ['input-feedback-fit','slider-feedback-circuit','stm32u575-input-raw','dynamic-flex-spiral']:
 p=R/'hardware/v10/research'/name/'review-manifest.json';d=json.loads(p.read_text());count=0
 for f,h in d['files'].items():
  if f in mutable:continue
  assert sha(R/f)==h,f;count+=1
 parents.append({'manifest':str(p.relative_to(R)),'unchanged_files':count})
# Freeze the serial counterfactual separately, including all its exact inputs.
serial={p for p in B.iterdir()if p.is_file()};serial|={R/'scripts'/_script_path(n) for n in ['screen_camera_serial_architecture.py','audit_camera_serial_architecture.py']}
for n in ['screen.json','independent-check.json']:
 d=json.loads((B/n).read_text())
 for f,h in d['source_sha256'].items():assert sha(R/f)==h,f
 serial|={R/f for f in d['source_sha256']}
bm=B/'review-manifest.json';bm.write_text(json.dumps({'stage':'serialized_camera_architecture_native_boundary_and_area_only','camera_refs':46,'native_passive_boundary_nets':21,'active_bridge_or_pin_reassignment_implemented':False,'moving_board_costs_and_extra_fixed_components_omitted':True,'old_upper_refs_overlap_camera':18,'scope':'Necessary-area relaxation only;not routed or3Dfit','physical_test':False,'goal_complete':False,'files':{str(p.relative_to(R)):sha(p)for p in sorted(serial)}},indent=2)+'\n');serial.add(bm)
files=serial|{Path(__file__)}
for n in ['screen.json','native-check.json','material-screen.json']:
 d=json.loads((A/n).read_text())
 for f,h in d['source_sha256'].items():assert sha(R/f)==h,f
 files|={R/f for f in d['source_sha256']}
files|={p for root in [A,M]for p in root.rglob('*')if p.is_file()and p.name not in ['review-manifest.json','package-check.json']}
# Source-complete parent CAD supplement includes its formerly missing include.
p=R/'release/rehber-spiral-kamera-standalone-manifest.json';overlay=json.loads(p.read_text())
for f,h in overlay['files'].items():assert sha(R/f)==h,f
files|={R/f for f in overlay['files']if f not in mutable}|{p}
files|={R/'scripts'/_script_path(n) for n in ['build_camera_flex_leads.py','check_camera_flex_leads.py','screen_camera_flex_material.py']}
assert not any(p.suffix=='.pdf'for p in files)
native=json.loads((A/'native-check.json').read_text());assert native['native_checks']==55;positive=[r for r in native['results']if r['status']=='CURRENT_MATERIAL_INTERSECTION'];assert len(positive)==6
am=A/'review-manifest.json';am.write_text(json.dumps({'stage':'rejected_spiral_egress_geometry_and_material_screen_with_serial_alternative','checked_on':'2026-10-25','disposition':'NOT_ACCEPTED_DYNAMIC_CAMERA_INTERCONNECT','native_queries':55,'unresolved_positive_intersections':6,'material_100um_spiral_not_accepted_without_vendor_exception_and_cycle_test':True,'active_bridge_selected_or_implemented':False,'native_circuit_firmware_parent_mechanics_unchanged':True,'area_credit_applied_mm2':0,'mass_runtime_or_health_qualification_claimed':False,'physical_test':False,'goal_complete':False,'frozen_parents_verified':parents,'files':{str(p.relative_to(R)):sha(p)for p in sorted(files)}},indent=2)+'\n');files.add(am)
zpath=R/'release/rehber-kamera-baglanti-revizyonu-ve-seri-mimari-inceleme.zip'
with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
 for p in sorted(files):z.write(p,str(p.relative_to(R)))
with zipfile.ZipFile(zpath)as z:
 assert z.testzip()is None and len(z.namelist())==len(files)
 for p in files:assert hashlib.sha256(z.read(str(p.relative_to(R)))).hexdigest()==sha(p)
(A/'package-check.json').write_text(json.dumps({'status':'PASS_REJECTED_EXPERIMENT_AND_ALTERNATIVE_REVIEW_ARCHIVE_HASHES','archive':str(zpath.relative_to(R)),'ZIP_files':len(files),'ZIP_bytes':zpath.stat().st_size,'SHA256':sha(zpath),'frozen_parents_verified':parents,'all_goal_requirements_verified':False,'physical_test':False,'goal_complete':False},indent=2)+'\n');print(zpath,len(files),sha(zpath))
