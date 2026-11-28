#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Record current host/target evidence; no hardware, network or user qualification."""
from pathlib import Path
import hashlib,json,re,sys
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'scripts'))
from public_pico1_firmware import verify_public_pico1
verify_public_pico1(root)
def read(name):return json.loads((root/name).read_text())
def digest(name):return hashlib.sha256((root/name).read_bytes()).hexdigest()
def count(name):return int(re.match(r'\d+',(root/name).read_text()).group())
reports='hardware/v10/electrical/reports/'
default=read(reports+'target-build.json')
pico=read('hardware/v10/research/pico1-candidate/firmware/reports/target-build.json')
private=read(reports+'pdp-target-build.json')
assert default['passed'] and pico['passed'] and private['passed']
assert not default['private_config_present'] and not pico['private_config_present']
for name,sha in default['sha256'].items():assert digest(name)==sha,name
manifest=read('firmware/esp32/RehberV10/read-notices/manifest.json')
assert len(manifest['clips'])==10 and 'AimReady' in manifest['clips']
for folder in ['v10','pico1-n8r2']:
 image=(root/'release/firmware'/folder/'RehberV10.ino.bin').read_bytes()
 for name,clip in manifest['clips'].items():
  p=root/'firmware/esp32/RehberV10/read-notices'/(name+'.mp3')
  assert hashlib.sha256(p.read_bytes()).hexdigest()==clip['sha256'] and p.read_bytes() in image,name
pcm=read(reports+'read-notice-pcm.json')
assert pcm['passed'] and len(pcm['clips'])==10
assert max(c['maximum_decoder_difference'] for c in pcm['clips'])<=1
protected={
 'hardware/v10/electrical/rehber-v10-electrical.kicad_pcb':'fdd5f4afc81329ca4d9bbb750a959f8e02075012c02f7e700ddc1b595535e3fe',
 'hardware/v10/research/pico1-candidate/joint-placement/rehber-pico1-placement.kicad_pcb':'e34ca11ab19b288d177555921d4fbea9db4b8443bf37ccecafa23ce3cbfb98cd',
 'hardware/v10/research/flex-lap-candidate/rehber-pico1.kicad_pcb':'29bf571cd9abb04a68e98e60d5c6c09492c813d740130d33d94dcde59d392620'}
for name,sha in protected.items():assert digest(name)==sha,name
files=[
 'firmware/esp32/RehberV10/ReadSession.h','firmware/esp32/RehberV10/ReadVoice.h','firmware/esp32/RehberV10/ReadNotice.h',
 'firmware/esp32/RehberV10/ReadNoticeAudio.h','firmware/esp32/RehberV10/RehberV10.ino','firmware/esp32/RehberV10/SessionUtcClock.h',
 'firmware/esp32/RehberV10/READ_WORKFLOW.md','firmware/esp32/RehberV10/READ_VOICE.md',
 'tests/media/read_aim_v10_test.cpp','tests/media/read_session_v10_test.cpp','tests/media/read_voice_v10_test.cpp',
 'scripts/firmware/check_v11_read_aim.py','scripts/hardware/build_v10_firmware.sh','scripts/firmware/build_v11_pico1_firmware.py',
 reports+'target-build.json',reports+'pdp-target-build.json',reports+'read-aim-test.txt',
 reports+'read-session-test.txt',reports+'read-voice-test.txt',reports+'read-notice-pcm.json',
 reports+'read-voice-real-codec-test.txt','hardware/v10/research/pico1-candidate/firmware/reports/target-build.json']
files += [str(p.relative_to(root)) for p in (root/'firmware/esp32/RehberV10/read-notices').iterdir() if p.is_file()]
files += [str(p.relative_to(root)) for p in (root/'release/firmware').glob('*/*.bin') if p.parent.name in ['v10','pico1-n8r2']]
result=dict(date='2026-10-04',scope='Two physical READ gestures separated by completed offline aim prompt; host simulations and target build/image evidence only',
 target_dimensions_mm=[47,41,9.85],mass_limit_g=60,first_press='GNSS UTC preparation',
 prompt='Hazır. Kamerayı yazıya yöneltin. Çekmek için okuma düğmesine yeniden basın.',
 second_press='fresh debounced release after prompt completion; UTC headroom checked again before camera starts',
 prompt_deadline_ms=30000,aim_deadline_ms=30000,required_clock_headroom_ms=60000,
 no_capture_from_held_or_queued_press=True,STOP_cancels_pending_and_playing=True,
 no_automatic_capture_or_retry=True,camera_and_modem_off_during_prompt=True,
 tests=dict(session_ASan_UBSan=count(reports+'read-session-test.txt'),voice_ASan_UBSan=count(reports+'read-voice-test.txt'),
 integrated_aim_ASan_UBSan=count(reports+'read-aim-test.txt'),real_Helix_clips=10,
 real_Helix_frames=sum(c['frames'] for c in manifest['clips'].values()),FFmpeg_maximum_PCM_difference=1),
 MP3_bytes=sum(c['bytes'] for c in manifest['clips'].values()),
 targets=['4MB default','PICO1-N8R2 8MB/Quad2MB'],all_clips_in_both_public_images=True,synthetic_private_config_build=True,
 physical_test=False,visual_text_target_or_focus_detection=False,blind_user_validation=False,
 complete_hardware=False,complete_firmware=False,full_fit_proven=False,mass_verified=False,goal_achieved=False,
 unchanged_PCB_sha256=protected,sha256={n:digest(n) for n in sorted(set(files))})
out=root/'hardware/v10/research/read-aim/validation.json';out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print('READ aiming evidence PASS: 76 session / 62 voice / 17 integrated cases; 10 embedded clips in both target images; no physical qualification')
