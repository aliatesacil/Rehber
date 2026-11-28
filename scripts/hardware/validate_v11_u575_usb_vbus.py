#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-usb-vbus';read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
p=read(B/'stm32u575-route-persistence/validation.json');names=p['prior_manifest_names']+['stm32u575-route-persistence'];prior={}
for name in names:
 for rel,h in read(B/name/'validation.json')['source_sha256'].items():
  if rel in prior:assert prior[rel]==h,rel
  prior[rel]=h
for rel,h in prior.items():assert sha(R/rel)==h,rel
c=read(O/'candidate-check.json');m=read(O/'model-check.json');assert c['parts']==252 and c['pin_nets']==809 and c['ERC']==0 and c['DRC']==262 and c['unconnected']==499
assert c['old248_geometry_preserved'] and c['old_copper_preserved'] and c['new_parts_staged_outside_outline'] and not c['full_fit_proven'] and not c['USB_firmware_integrated'] and not c['ESD_qualified']
assert m['parts']==252 and m['entries']==197 and m['new_native_options_checked']==32 and m['old_entries_retained']==193 and m['new_pairs']==5 and m['all_previous_reserves_retained'] and not m['full252_solver_run']
files=set()
for f in O.rglob('*.json'):
 if f.name=='validation.json':continue
 for rel,h in read(f).get('source_sha256',{}).items():assert sha(R/rel)==h,(f,rel);files.add(R/rel)
files|={f for f in O.rglob('*') if f.is_file() and f.name!='validation.json' and f.suffix not in ['.pyc','.kicad_prl']}
files|={Path(__file__),R/'scripts/common/package_v11_u575_usb_vbus.py',R/'scripts/firmware/check_v11_u575_usb_vbus_package.py'}|{B/name/'validation.json' for name in names}
d=dict(status='FULL252_USB_VBUS_CANDIDATE_AND_COMPULSORY_MODEL_FROZEN',prior_manifest_names=names,prior_unique_hashed_files_preserved=len(prior),body_target_mm=[47,41,9.85],mass_target_g_including_strap_buckle=60,parts=252,pin_nets=809,ERC=0,DRC=262,unconnected=499,model_entries=197,prior_model_entries_retained=193,new_native_options_checked=32,old_pairs=66,new_pairs=5,old_geometry_and_copper_retained=True,J201_pin2_repurposed_VBUS=True,old_3v3_fixture_compatible=False,new_parts_staged_outside_outline=True,full252_solver_run=False,full252_hint_available=False,USB_firmware_integrated=False,ESD_qualified=False,GPIO_transfer_qualified=False,complete_STM32_application=False,full_fit_proven=False,manufacturing_qualified=False,physical_test=False,measured_mass=None,measured_runtime=None,goal_complete=False,source_sha256={str(f.relative_to(R)):sha(f) for f in sorted(files)})
(O/'validation.json').write_text(json.dumps(d,indent=2)+'\n');print(len(prior),'prior hashes preserved;',len(files),'new frozen files;new252parts/197entry VBUS candidate;full fit/USB integration/qualification incomplete.')
