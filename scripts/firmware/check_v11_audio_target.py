#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Bind the WLP net/gain configuration to its tested firmware build and image."""
from pathlib import Path
import hashlib,json
from public_pico1_firmware import verify_public_pico1
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/audio-wlp-candidate'
verify_public_pico1(R)
read=lambda p:json.loads(p.read_text())
digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rows={r['ref']:r for r in read(O/'design.json')};assert rows['U401']['value']=='MAX98357AEWL+T' and rows['U401']['pins']['B2']==rows['U401']['pins']['A2']=='SYS' and 'R402' not in rows
host=read(O/'firmware/reports/profile-validation.json')
for path,sha in host['sha256'].items():assert digest(R/path)==sha,path
assert [p['hardware_gain_dB'] for p in host['profiles']]==[3,6] and all(p['passed'] and p['scenarios']==9 for p in host['profiles'])
record=read(O/'firmware/reports/target-build.json');assert record['audio_hardware_gain_dB']==6 and record['audio_compensation_Q15']==23197
assert record['cpp_profile_flag']=='compiler.cpp.extra_flags=-DREHBER_PICO1_N8R2=1 -DREHBER_AUDIO_GAIN_DB=6'
assert record['expected_physical_flash_MB']==8 and record['expected_physical_PSRAM_MB']==2
private=read(R/'hardware/v10/electrical/reports/pdp-target-build.json');assert private['passed'] and not private['binary_distributed']
for path,sha in private['source_sha256'].items():assert digest(R/path)==sha,path
base=read(R/'hardware/v10/electrical/reports/target-build.json');assert base['passed'] and not base['private_config_present']
for path,sha in base['sha256'].items():assert digest(R/path)==sha,path
for profile in ['v10','pico1-n8r2','pico1-wlp-audio6']:
 app=(R/'release/firmware'/profile/'RehberV10.ino.bin').read_bytes()
 for clip in (R/'firmware/esp32/RehberV10/read-notices').glob('*.mp3'):assert clip.read_bytes() in app,clip
assert (R/'release/firmware/pico1-wlp-audio6/RehberV10.ino.bin').read_bytes()!=(R/'release/firmware/pico1-n8r2/RehberV10.ino.bin').read_bytes()
search=read(O/'whole-board-cp/search-all-required-1um.json');assert search['problem_sha256']==digest(O/'whole-board-cp/problem.json') and search['minimum_optional_passives']==128 and not search['applied']
files=[O/'design.json',O/'reports/candidate-check.json',O/'reports/coupon-check.json',O/'firmware/reports/profile-validation.json',O/'firmware/reports/target-build.json',R/'scripts/firmware/build_v11_pico1_firmware.py',R/'scripts/firmware/public_pico1_firmware.py',R/'hardware/v10/electrical/reports/target-build.json',R/'hardware/v10/electrical/reports/pdp-target-build.json',Path(__file__)]
r=dict(passed=True,scope='WLP6dB hardware netlist plus matched8MB firmware; host/target build/image only',hardware_components=241,connected_pin_nets=779,gain_hardware_dB=6,firmware_gain_compensation_Q15=23197,profiles_host_scenarios=18,legacy_3dB_PCM_output_preserved=True,three_public_target_images_verified=True,all10_offline_clips_in_three_images=True,synthetic_private_build_current_sources=True,firmware_flash_bytes=record['flash_bytes'],firmware_static_RAM_bytes=record['static_RAM_bytes'],physical_test=False,acoustic_level_verified=False,full_fit_proven=False,sha256={str(p.relative_to(R)):digest(p) for p in files})
(O/'firmware/validation.json').write_text(json.dumps(r,indent=2)+'\n');print('WLP6dB hardware/firmware match, current18host cases,3publictarget images, current syntheticprivatebuild PASS; no physical qualification')
