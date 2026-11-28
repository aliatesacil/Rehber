import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze dynamic-section geometry plus honest unresolved integration evidence."""
from pathlib import Path
import json,hashlib,zipfile
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/dynamic-flex-spiral';M=R/'mechanical/v23-dynamic-flex';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert not(O/'review-manifest.json').exists(),'Frozen stage: create a new revision'
mutable={'README.md','hardware/current-requirements.json','release/v10/completion-audit.json'};parents=[]
for n in ['input-feedback-fit','slider-feedback-circuit','stm32u575-input-raw']:
 p=R/'hardware/v10/research'/n/'review-manifest.json';d=json.loads(p.read_text());count=0
 for f,h in d['files'].items():
  if f in mutable:continue
  assert sha(R/f)==h,f;count+=1
 parents.append({'manifest':str(p.relative_to(R)),'unchanged_files':count})
files={Path(__file__)}
for n in ['screen.json','independent-check.json','native-check.json','port-check.json','render-check.json']:
 d=json.loads((O/n).read_text())
 for f,h in d['source_sha256'].items():assert sha(R/f)==h,f
 files|={R/f for f in d['source_sha256']}
# Complete prior CAD dependency set; no vendor PDFs/runtime redistribution.
p=R/'hardware/v10/research/input-feedback-fit/review-manifest.json';files|={R/f for f in json.loads(p.read_text())['files']if f not in mutable}|{p}
files|={p for root in [M,O]for p in root.rglob('*')if p.is_file()and p.name not in ['review-manifest.json','package-check.json']}
assert not any(p.suffix=='.pdf'for p in files)
raw=json.loads((O/'native-check.json').read_text());ported=json.loads((O/'port-check.json').read_text());assert raw['native_checks']==20 and len(ported['native_checks'])==5 and ported['connected_face_components']==1
m=O/'review-manifest.json';m.write_text(json.dumps({'stage':'v23-constant-neutral-length-spiral-and-carrier-port-candidate','neutral_curve_length_mm':13.261343256748967,'sampled_angles_for_neutral_curve':93,'initial_native_pilots':20,'initial_camera_and_carrier_positive_intersections':10,'additional_ported_carrier_native_empty_checks':5,'continuous_nominal_port_containment_margin_min_mm':min(ported['continuous_dynamic_section_inside_annular_port_margin_mm'].values()),'ported_carrier_connected_face_components':1,'camera_reservation_collisions_and_leads_still_unresolved':True,'stack_copper_fatigue_strength_or_total_mass_qualified':False,'complete_FPC_selected':False,'area_credit_applied_mm2':0,'actual_KiCad_firmware_and_parent_mechanics_changed':False,'physical_test':False,'goal_complete':False,'frozen_parents_verified':parents,'files':{str(p.relative_to(R)):sha(p)for p in sorted(files)}},indent=2)+'\n');files.add(m)
zpath=R/'release/rehber-spiral-kamera-baglantisi-ve-tasiyici-portu-inceleme.zip'
with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
 for p in sorted(files):z.write(p,str(p.relative_to(R)))
with zipfile.ZipFile(zpath)as z:
 assert z.testzip()is None and len(z.namelist())==len(files)
 for p in files:assert hashlib.sha256(z.read(str(p.relative_to(R)))).hexdigest()==sha(p)
(O/'package-check.json').write_text(json.dumps({'status':'PASS_PARENT_HASHES_NEUTRAL_CURVE_NATIVE_REPORTS_AND_ARCHIVE','archive':str(zpath.relative_to(R)),'ZIP_files':len(files),'ZIP_bytes':zpath.stat().st_size,'SHA256':sha(zpath),'frozen_parents_verified':parents,'physical_test':False,'goal_complete':False},indent=2)+'\n');print(zpath,len(files),sha(zpath))
