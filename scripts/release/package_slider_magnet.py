import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Package reproducible calculations without redistributing vendor PDFs."""
from pathlib import Path
import json,hashlib,zipfile,xml.etree.ElementTree as E
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/slider-magnetic-study';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert not(O/'review-manifest.json').exists(),'Frozen stage: create a new revision'
mutable={'README.md','hardware/current-requirements.json','release/v10/completion-audit.json'};proof=[]
for name in ['stm32u575-clutch-feedback','slip-clutch','wrist-vitals/crystal']:
 manifest=R/'hardware/v10/research'/name/'review-manifest.json';d=json.loads(manifest.read_text());count=0
 for f,h in d['files'].items():
  if f in mutable:continue
  assert sha(R/f)==h,f;count+=1
 proof.append({'manifest':str(manifest.relative_to(R)),'unchanged_files':count})
for name in ['screen.json','independent-check.json','small-candidate-check.json']:
 d=json.loads((O/name).read_text())
 for f,h in d['source_sha256'].items():assert sha(R/f)==h,f
facts=json.loads((O/'part-source-facts.json').read_text());assert sha(O/'sources/tmag3001-SLYS053C.pdf')==facts['source_pdf_local_sha256']
plan=json.loads((O/'candidate-hardware-plan.json').read_text());xml=E.parse(R/'hardware/v10/research/wrist-vitals/crystal/netlist.xml').getroot();refs={v.get('ref')for v in xml.findall('./components/comp')};assert len(refs)==354
assert all(v['planned_ref']not in refs for v in plan['parts_to_add'])
for u in plan['parts_to_add'][:2]:
 assert set(u['pins'])==set(facts['TI']['pin_map'])
 assert u['pins']['A1']=='MCU_3V3' and u['pins']['B2']=='GND'and u['pins']['C1']=='PWR_SDA'and u['pins']['C2']=='PWR_SCL'
for ref,value in plan['proposed_sleep_address_register_0x0C_values'].items():
 address=next(u['planned_I2C_7bit']for u in plan['parts_to_add']if u['planned_ref']==ref)
 assert int(value,16)==int(address,16)*2+1
small=json.loads((O/'small-candidate-check.json').read_text());assert not small['uncalibrated_candidate_meets_0p05mm_start_drift_threshold']
files={p for p in O.iterdir()if p.is_file()and p.name not in ['review-manifest.json','package-check.json']}
files|={R/'scripts'/_script_path(n) for n in ['study_slider_magnet.py','audit_slider_magnet.py','audit_small_slider_magnet.py','render_slider_magnet.py','package_slider_magnet.py']}
d={'stage':'INDEPENDENT_SERVO_INPUT_MAGNETIC_FEASIBILITY_AND_CALIBRATION_ERROR_STUDY','small_candidate':'two TMAG3001A1YBGR and S-02-0.7-N','candidate_only_for_next_layout_work':True,'uncalibrated_geometry_max_error_mm':small['max_uncalibrated_geometry_inverse_error_mm'],'uncalibrated_individual_offset_max_error_mm':small['max_uncalibrated_offset_inverse_error_mm'],'production_or_feedback_qualified':False,'manufacturer_full_PDFs_redistributed':False,'field_numeric_replay_without_vendor_PDF_required':True,'hardware_plan_not_native_refs':True,'current_native_reference_count':354,'KiCad_firmware_and_mechanical_models_changed':False,'physical_test':False,'goal_complete':False,'frozen_parents_verified':proof,'files':{str(p.relative_to(R)):sha(p)for p in sorted(files)}}
m=O/'review-manifest.json';m.write_text(json.dumps(d,indent=2)+'\n');files.add(m)
zpath=R/'release/rehber-servo-manyetik-geri-bildirim-arastirmasi.zip'
with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
 for p in sorted(files):z.write(p,str(p.relative_to(R)))
with zipfile.ZipFile(zpath)as z:
 assert z.testzip()is None and len(z.namelist())==len(files)
 assert not any(n.endswith('.pdf')for n in z.namelist())
 for p in files:assert hashlib.sha256(z.read(str(p.relative_to(R)))).hexdigest()==sha(p)
(O/'package-check.json').write_text(json.dumps({'status':'PASS_FROZEN_PARENTS_FIELD_REPORT_HASHES_AND_ARCHIVE','archive':str(zpath.relative_to(R)),'ZIP_files':len(files),'ZIP_bytes':zpath.stat().st_size,'SHA256':sha(zpath),'frozen_parents_verified':proof,'physical_test':False,'goal_complete':False},indent=2)+'\n');print(zpath,len(files),sha(zpath))
