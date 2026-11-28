#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-usb-cdc';read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
p=read(B/'stm32u575-usb-vbus/validation.json');names=p['prior_manifest_names']+['stm32u575-usb-vbus'];prior={}
for name in names:
 for rel,h in read(B/name/'validation.json')['source_sha256'].items():
  if rel in prior:assert prior[rel]==h,rel
  prior[rel]=h
for rel,h in prior.items():assert sha(R/rel)==h,rel
n=read(O/'usb-native-check.json');a=read(O/'android-private-check.json');pins=read(O/'usb-register-check.json')
assert n['USB_route_upload'] and n['flash_persistence'] and n['USB_IRQ_vector_bound'] and n['USB_application_scenarios']==54 and n['USB_hardware_source_scenarios']==20 and n['USB_abort_source_scenarios']==3
assert a['unit_tests']==23 and a['actual_Java_to_CPP_source_interactions']==15 and a['cellular_config_ui_disabled'] and not a['physical_Android_or_USB_test']
assert len(pins['constants'])==17 and len(pins['pins'])==40 and pins['USB_register_field_offsets']==[52,8]
assert n['flash_binary_bytes']==91416 and not n['product_distributable'] and not a['product_distributable']
files=set()
for f in O.rglob('*.json'):
 if f.name=='validation.json':continue
 for rel,h in read(f).get('source_sha256',{}).items():assert sha(R/rel)==h,(f,rel);files.add(R/rel)
files|={f for f in O.rglob('*') if f.is_file() and f.name!='validation.json' and f.suffix not in ['.pyc','.kicad_prl']}
files|={Path(__file__),R/'scripts/release/package_v11_u575_usb_cdc.py',R/'scripts/firmware/check_v11_u575_usb_cdc_package.py'}|{B/name/'validation.json' for name in names}
d=dict(status='ARM_USB_CDC_PRIVATE_ANDROID_SOURCE_STAGE_FROZEN',prior_manifest_names=names,prior_unique_hashed_files_preserved=len(prior),body_target_mm=[47,41,9.85],mass_target_g_including_strap_buckle=60,USB_route_upload=True,flash_persistence=True,flash_binary_bytes=91416,private_test_VID_PID='1209:0001',product_distributable=False,STM32_USB_app_scenarios=54,persistent_app_regression_scenarios=25,USB_driver_source_scenarios=20,USB_abort_source_scenarios=3,SDK_USB_constants=17,native_pin_nets=40,Android_unit_tests=23,Java_CPP_protocol_interactions=15,physical_USB_test=False,physical_flash_power_failure_test=False,hardware_parts=252,hardware_ERC=0,hardware_DRC=262,hardware_unconnected=499,hardware_changed=False,full252_solver_run=False,complete_STM32_application=False,full_fit_proven=False,measured_mass=None,measured_runtime=None,manufacturing_qualified=False,goal_complete=False,source_sha256={str(f.relative_to(R)):sha(f) for f in sorted(files)})
(O/'validation.json').write_text(json.dumps(d,indent=2)+'\n');print(len(prior),'prior hashes preserved;',len(files),'new frozen files;private USB/Android build/tests passed;fullfit/product incomplete.')
