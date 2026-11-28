import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import hashlib,json,zipfile
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'servo-spec-correction';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();read=lambda p:json.loads(p.read_text());v=read(O/'validation.json');files=set()
for name in v['prior_manifest_names']+['servo-spec-correction']:
 p=B/name/'validation.json';files.add(p)
 for n,h in read(p)['source_sha256'].items():assert sha(R/n)==h,n;files.add(R/n)
files|={R/n for n in ['README.md','docs/versions/V11.md','release/v10/completion-audit.json']};records=[]
for name in ['rehber-v0.11-47x41x9p85-yerlesim.zip','rehber-v0.10-47x41x10p7-yerlesim.zip']:
 p=R/'release'/name
 with zipfile.ZipFile(p)as z:
  assert z.testzip()is None and len(z.namelist())==len(set(z.namelist()))
  for f in files:assert z.read(f.relative_to(R).as_posix())==f.read_bytes(),f
  assert not any(n.endswith(('/ConfigPrivate.h','/.env'))for n in z.namelist())
 records.append(dict(name=name,sha256=sha(p),byte_identical_evidence_files=len(files)));print(name,'PASS',len(files),'evidence files',flush=True)
p=R/'release/rehber-servo-yukseklik-ve-pwm-inceleme.zip'
with zipfile.ZipFile(p)as z:
 assert z.testzip()is None and len(z.namelist())==len(set(z.namelist()))
 for n in z.namelist():assert z.read(n)==(R/n).read_bytes(),n
 assert 'mechanical/v16-servo-spec/rehber_servo_spec.scad'in z.namelist()
 assert 'firmware/stm32u575/RehberU575Servo333/LidPwmBounds.h' in z.namelist()
 assert 'release/firmware/stm32u575-servo333/rehber-u575-servo333.elf' in z.namelist()
 count=len(z.namelist())
(O/'package-check.json').write_text(json.dumps(dict(status='PASS',archives=records,focused_package_sha256=sha(p),focused_package_files=count,carrier_333Hz_profile_supported=True,test_scenarios=2374,current_native_full_parts=310,full_fit=False,budget_g=57.2,actual_mass_g=None,physical_test=False,goal_complete=False),indent=2)+'\n');print('Focused servoheight/PWM package PASS',count,'files;fullgoal incomplete.',flush=True)
