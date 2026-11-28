#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Assess the OV3660 outline candidate; never qualify a camera electrically."""
from pathlib import Path
import json, math, hashlib, shutil
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'hardware/v10/research/ov3660-camera'
s=json.loads((OUT/'source.json').read_text())
design=json.loads((ROOT/'hardware/v10/electrical/design.json').read_text())
connector=next(v for v in design if v['ref']=='J701')
pin_checks=[{'pin':str(i),'signal':s['pin_signals'][str(i)],'net':s['proposed_pin_nets'][str(i)],'matches_active_logical_net':s['proposed_pin_nets'][str(i)]==connector['pins'][str(i)]} for i in range(1,25)]
assert all(v['matches_active_logical_net'] for v in pin_checks)
j=json.loads((OUT/'joint-placement/joint-xy.json').read_text())
previous=json.loads((ROOT/'hardware/v10/research/compact-speaker/joint-placement/joint-xy.json').read_text())
# Rectilinear, undistorted lens approximation, no OCR or focus quality claim.
h_old=2*math.atan(.8*math.tan(math.radians(52/2)))
h_new=math.radians(s['optical']['horizontal_FOV_deg'])
optics=[]
for distance in (100,150,200,250):
 width_old=2*distance*math.tan(h_old/2)
 width_new=2*distance*math.tan(h_new/2)
 optics.append(dict(distance_mm=distance,old_field_width_mm=width_old,new_field_width_mm=width_new,
  old_3mm_feature_pixels=3*1600/width_old,new_3mm_feature_pixels_at_2048=3*2048/width_new,
  new_3mm_feature_pixels_at_existing_1600=3*1600/width_new))
r=dict(scope='Mechanical candidate and migration screen, no active electrical substitution',
 active_board_sha256=hashlib.sha256((ROOT/'hardware/v10/electrical/rehber-v10-electrical.kicad_pcb').read_bytes()).hexdigest(),
 source_sha256=hashlib.sha256((OUT/'source.json').read_bytes()).hexdigest(),
 pin_checks=pin_checks,logical_signal_mapping_matches=True,physical_connector_qualified=False,
 active_core_V=1.3,candidate_core_V=1.5,active_core_incompatible=True,
 current_firmware_compatible=False,
 firmware_migration=['CameraSccb.cpp permits only0x30 and rejects16bit register addresses; OV3660 defaults to0x3C with16bit register addresses',
 'External DVDD sequence DOVDD then AVDD then DVDD differs from current OV2640 sequence',
 'Sensor identity, reset delay, clock, power-down and capture format must change together',
 '2MB PSRAM and512KiB JPEG limit require real high-detail image checks; current UXGA output does not automatically use3MP'],
 source_outline_tolerance_and_mount_qualified=False,
 camera_clipped_board_area_saving_mm2=j['area_screen']['available_after_fixed_mm2']['F']-previous['area_screen']['available_after_fixed_mm2']['F'],
 model_total_spare_area_mm2=sum(j['area_screen']['available_after_fixed_mm2'].values())-j['area_screen']['movable_required_mm2'],
 optics_model=optics,optics_scope='Pinhole lens approximation; no distortion, focus, window vignetting, motion or OCR validation.3mm is an example feature, not a promised readable font.',
 full_fit_proven=False,physical_test=False,active_hardware_changed=False,active_firmware_changed=False)
(OUT/'screen.json').write_text(json.dumps(r,indent=2)+'\n')
src=ROOT/'hardware/v10/research/compact-speaker/joint-placement'
shutil.copyfile(src/'joint-xy-review.kicad_pro',OUT/'joint-placement/joint-xy-review.kicad_pro')
(OUT/'joint-placement/fp-lib-table').write_text((src/'fp-lib-table').read_text().replace('${KIPRJMOD}/../RehberSpeaker.pretty','${KIPRJMOD}/../../compact-speaker/RehberSpeaker.pretty'))
print(json.dumps({k:r[k] for k in ('logical_signal_mapping_matches','camera_clipped_board_area_saving_mm2','model_total_spare_area_mm2','current_firmware_compatible','full_fit_proven')},indent=2))
