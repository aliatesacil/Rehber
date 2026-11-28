import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import json,hashlib,zipfile,struct
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/health-logic-power';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
t=json.loads((O/'test-check.json').read_text())
for rel,h in t['source_sha256'].items():assert sha(R/rel)==h,rel
obj=O/'health-logic-power-cortex-m33.o';assert sha(obj)==t['ARM_object_sha256'];raw=obj.read_bytes();assert raw[:7]==b'\x7fELF\x01\x01\x01'and struct.unpack_from('<HH',raw,16)==(1,40)
parents=[]
for stage in ['stm32u575-health-isolate','wrist-vitals/rail-sense','lis2dw12-fifo-driver']:
 m=json.loads((R/'hardware/v10/research'/stage/'review-manifest.json').read_text())
 for rel,h in m['files'].items():assert sha(R/rel)==h,rel
 parents.append({'stage':stage,'files_unchanged':len(m['files'])})
files={R/p for p in t['source_sha256']}|{Path(__file__)}|{p for p in O.iterdir()if p.is_file()and p.name not in ['review-manifest.json','package-check.json']}
m=O/'review-manifest.json';d={'stage':'ADC-interval-logic-power-sequence-component','scenarios':t['scenarios'],'assertions':t['assertions'],'reference_IO_operations':t['reference_IO_operations'],'ARM_relocatable_object_not_application':True,'STM32_application_bound':False,'qualified_profile_supplied':False,'physical_test':False,'goal_complete':False,'frozen_parent_manifests_verified':parents,'files':{str(p.relative_to(R)):sha(p)for p in sorted(files)}};m.write_text(json.dumps(d,indent=2)+'\n');files.add(m)
z=R/'release/rehber-adc-logic-guc-siralamasi-cekirdegi-inceleme.zip'
with zipfile.ZipFile(z,'w',zipfile.ZIP_DEFLATED,compresslevel=9)as a:
 for p in sorted(files):a.write(p,str(p.relative_to(R)))
with zipfile.ZipFile(z)as a:
 assert a.testzip()is None
 assert set(a.namelist())=={str(p.relative_to(R))for p in files}
 for p in files:assert hashlib.sha256(a.read(str(p.relative_to(R)))).hexdigest()==sha(p)
c={'status':'PASS_COMPONENT_TEST_SOURCE_ARM_REL_AND_ZIP_HASHES','archive':str(z.relative_to(R)),'archive_sha256':sha(z),'ZIP_files':len(files),'ZIP_bytes':z.stat().st_size,'manifest_files':len(d['files']),'frozen_parent_manifests_verified':parents,'STM32_application_bound':False,'physical_test':False,'goal_complete':False};(O/'package-check.json').write_text(json.dumps(c,indent=2)+'\n');print(json.dumps(c))
