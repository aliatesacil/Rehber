#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Check nominal gain matching for the WLP hardware; no acoustic certification."""
from pathlib import Path
import hashlib,json,os,subprocess,tempfile
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/audio-wlp-candidate/firmware/reports';O.mkdir(parents=True,exist_ok=True)
flags=['g++','-std=c++17','-Wall','-Wextra','-Werror','-pedantic','-fsanitize=address,undefined','-fno-omit-frame-pointer']
results=[]
with tempfile.TemporaryDirectory(prefix='rehber-audio-profile-') as tmp:
 for gain in [3,6]:
  binary=Path(tmp)/str(gain)
  subprocess.run(flags+[f'-DREHBER_AUDIO_GAIN_DB={gain}',str(R/'tests/media/audio_profile_v11_test.cpp'),'-o',str(binary)],check=True)
  result=subprocess.run([str(binary)],check=True,capture_output=True,text=True,env=dict(os.environ,ASAN_OPTIONS='detect_leaks=0'))
  assert result.stdout.startswith('9 audio profile scenarios PASS')
  (O/f'profile-{gain}-test.txt').write_text(result.stdout)
  results.append(dict(hardware_gain_dB=gain,scenarios=9,passed=True,all_PCM16_codes=True,volume_cases=[0,1,25,50,99,100,'UINT_MAX']))
 bad=subprocess.run(['g++','-std=c++17','-DREHBER_AUDIO_GAIN_DB=9','-x','c++','-c','-o',str(Path(tmp)/'bad.o'),'-'],input='#include "'+str(R/'firmware/esp32/RehberV10/AudioBoardProfile.h')+'"\n',capture_output=True,text=True)
 assert bad.returncode!=0 and 'must match the 3 or 6 dB hardware strap' in bad.stderr
 (O/'invalid-profile-test.txt').write_text('Unsupported9dB profile rejected by compile-time assertion\n')
files=[R/'firmware/esp32/RehberV10/AudioBoardProfile.h',R/'firmware/esp32/RehberV10/AudioSpeech.h',R/'tests/media/audio_profile_v11_test.cpp',Path(__file__)]
r=dict(scope='Host ASan/UBSan tests of actual AudioSpeech output and fixed point profile; nominal analogue gain only',profiles=results,unsupported_gain_compile_rejected=True,original_3dB_output_bit_exact=True,compensation_6dB_Q15=23197,partial_write_ramp_preserved=True,STOP_prevents_further_writes=True,physical_test=False,acoustic_level_qualified=False,sha256={str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files})
(O/'profile-validation.json').write_text(json.dumps(r,indent=2)+'\n');print('3dB/6dB actual audio PCM tests and unsupported-profile rejection PASS')
