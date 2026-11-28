#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Check both snapshots contain byte-identical historical and camera evidence."""
from pathlib import Path
import hashlib,json,zipfile
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-nrf-ground-reference'
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
v=read(O/'validation.json');land=read(O/'full-copper-land-check.json');assert land['all113_mutually_contained'] and land['wearable_parts']==252 and land['ground_shadow_retained'] and not land['wearable_changed'];files=set()
for name in v['prior_manifest_names']+['stm32u575-nrf-ground-reference']:
 m=B/name/'validation.json';files.add(m)
 for rel,h in read(m)['source_sha256'].items():
  f=R/rel;assert sha(f)==h,rel;files.add(f)
files.update(R/n for n in ['README.md','docs/versions/V11.md','release/v10/completion-audit.json']);archives=[]
for name in ['rehber-v0.11-47x41x9p85-yerlesim.zip','rehber-v0.10-47x41x10p7-yerlesim.zip']:
 p=R/'release'/name
 with zipfile.ZipFile(p) as z:
  assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))
  for f in files:assert z.read(f.relative_to(R).as_posix())==f.read_bytes(),f
  assert not any(n.endswith('/ConfigPrivate.h') or n.endswith('/.env') for n in z.namelist())
  for rel in ['release/firmware/stm32u575-camera-control/rehber-u575-camera-control.elf','release/firmware/stm32u575-camera-control/rehber-u575-camera-control.hex','release/firmware/stm32u575-camera-control/rehber-u575-camera-control.bin','release/firmware/android-u575-private/rehber-u575-private-usb-debug.apk','hardware/v10/research/stm32u575-usb-vbus/full-candidate/rehber-v11-u575-usb-vbus.kicad_pro','hardware/v10/research/stm32u575-nrf-ground-reference/preview/pad1-copper-comparison.png','hardware/v10/research/stm32u575-nrf-ground-reference/nordic-nrf9151-dk-inspection.kicad_pcb']:
   assert rel in z.namelist(),rel
 archives.append(dict(archive=name,bytes=p.stat().st_size,sha256=sha(p),byte_identical_evidence_files=len(files)))
d=dict(status='PASS',archives=archives,body_target_mm=[47,41,9.85],mass_target_g_including_strap_buckle=60,flash_binary_bytes=98180,camera_NOLOAD_SRAM3_bytes=524288,core_checks=666,capture_state_fault_cases=12,control_scenarios=88,control_assertions=1331,SDK_control_constants=26,camera_clock_active_by_default=False,capture_armed_by_default=False,sensor_configuration_ported=False,camera_power_ported=False,camera_application_integrated=False,full_parts=252,full_ERC=0,full_DRC=262,full_unconnected=499,full252_hint_collisions=v['selected_collisions'],full252_hint_score=v['selected_score'],hint_applied=False,full_fit_proven=False,product_distributable=False,physical_test=False,complete_STM32_application=False,goal_complete=False)
(R/'release/v11-u575-nrf-reference-package-check.json').write_text(json.dumps(d,indent=2)+'\n');print('Both packages PASS:',len(files),'byte-identical evidence files;12collision placement hint invalid/not applied;full product incomplete.')
