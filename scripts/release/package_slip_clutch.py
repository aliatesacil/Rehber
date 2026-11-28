import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze a review candidate, preserving all parent design stages."""
from pathlib import Path
import json,hashlib,zipfile
R=Path(__file__).resolve().parents[2];M=R/'mechanical/v21-slip-clutch';O=R/'hardware/v10/research/slip-clutch'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();mutable={'README.md','hardware/current-requirements.json','release/v10/completion-audit.json'}
assert not(O/'review-manifest.json').exists(),'Frozen stage: create a new revision'
proof=[]
for path in ['hardware/v10/research/helical-drive/review-manifest.json','hardware/v10/research/wrist-vitals/crystal/review-manifest.json','hardware/v10/research/stm32u575-logic-power/review-manifest.json']:
 d=json.loads((R/path).read_text());count=0
 for f,h in d['files'].items():
  if f in mutable:continue
  assert sha(R/f)==h,f;count+=1
 proof.append({'manifest':path,'unchanged_files':count})
for name in ['check.json','independent-check.json']:
 for f,h in json.loads((O/name).read_text())['source_sha256'].items():assert sha(R/f)==h,f
d=json.loads((O/'check.json').read_text());assert d['native_checks']==45 and not d['force_limit_physically_qualified']
firm=R/'firmware/stm32u575/RehberU575LogicPower/LidMotion.h';ft=firm.read_text()
assert 'bool guardVerified=false,clutchVerified=false,adcVerified=false;'in ft and 'bool passiveHoldVerified=false;'in ft
source={'primary_source':'https://integration.alleima.com/en/technical-center/material-datasheets/strip-steel/alleima-11r51/','checked_on':'2026-10-24','datasheet_updated':'2025-05-09','material_candidate':'Alleima11R51 cold-rolled C2050 strip','stock_thickness_candidate_mm':.10,'E_approx_at20C_MPa':185000,'proof_strength_nominal_MPa':1975,'nominal_values_not_part_guarantees':True,'standard_min_strip_width_mm':2,'project_cut_beam_width_mm':1.5,'finished_part_edge_condition_retention_and_fatigue_qualified':False,'project_not_vendor_tolerances':{'E_percent':5,'width_mm':.05,'thickness_mm':.005,'length_mm':.05,'deflection_mm':.02,'combined_mu_range':[.2,.8]},'friction_material_selected':False,'firmware_default_motion_flags_remain_false':True,'unchanged_firmware_file':str(firm.relative_to(R)),'unchanged_firmware_SHA256':sha(firm),'full_vendor_documents_redistributed':False}
(O/'source-review.json').write_text(json.dumps(source,indent=2)+'\n')
files={f for folder in [M,O]for f in folder.rglob('*')if f.is_file()and f.name not in ['review-manifest.json','package-check.json']}
# Include the complete approved mechanical parent package's frozen source set.
parent=R/'hardware/v10/research/helical-drive/review-manifest.json'
files|={R/f for f in json.loads(parent.read_text())['files']}|{parent}
files|={R/'scripts'/_script_path(n) for n in ['build_slip_clutch.py','check_slip_clutch.py','audit_slip_clutch.py','render_slip_clutch.py','package_slip_clutch.py']}
files.add(firm)
manifest=O/'review-manifest.json'
manifest.write_text(json.dumps({'stage':'v21-sliding-spring-clutch-candidate','pilot_native_checks':45,'extra_native_distal_subset_check':1,'unexpected_solid_intersections':0,'normal_contact_planes_Z_mm':[7.8,7.9],'unqualified_OEM_datum_surface':True,'closed_envelope_mm':[47,41,9.85],'force_target_N_assumed_not_safety_limit':.25,'project_sensitivity_N':d['project_sensitivity_slip_force_N'],'force_target_and_holding_qualified':False,'physical_test':False,'full354_fit':False,'total_mass_measured':False,'goal_complete':False,'frozen_parents_verified':proof,'files':{str(f.relative_to(R)):sha(f)for f in sorted(files)}},indent=2)+'\n');files.add(manifest)
zpath=R/'release/rehber-kayabilir-kavrama-inceleme.zip'
with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED)as z:
 for f in sorted(files):z.write(f,str(f.relative_to(R)))
with zipfile.ZipFile(zpath)as z:
 assert z.testzip()is None and len(z.namelist())==len(files)
 for f in files:assert hashlib.sha256(z.read(str(f.relative_to(R)))).hexdigest()==sha(f)
(O/'package-check.json').write_text(json.dumps({'status':'PARENT_HASHES_CAD_REPORTS_AND_ARCHIVE_VERIFIED','archive':str(zpath.relative_to(R)),'ZIP_files':len(files),'ZIP_bytes':zpath.stat().st_size,'SHA256':sha(zpath),'frozen_parents_verified':proof,'goal_complete':False},indent=2)+'\n')
print(zpath,len(files),sha(zpath))
