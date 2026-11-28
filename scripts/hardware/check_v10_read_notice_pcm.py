#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Compare every decoded offline notice with FFmpeg, without physical playback."""
from pathlib import Path
import array
import json
import math
import os
import shutil
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[2]
assets=ROOT/'firmware/esp32/RehberV10/read-notices'
manifest=json.loads((assets/'manifest.json').read_text())
ffmpeg=os.environ.get('REHBER_FFMPEG',shutil.which('ffmpeg') or '/tmp/rehber-v03-tools/speech/usr/bin/ffmpeg')
results=[]
for index,(name,clip) in enumerate(manifest['clips'].items(),1):
    reference=subprocess.run([ffmpeg,'-nostdin','-v','error','-i',str(assets/(name+'.mp3')),'-f','s16le','-acodec','pcm_s16le','-ar','16000','-ac','1','pipe:1'],capture_output=True,check=True).stdout
    original=array.array('h');original.frombytes(reference)
    actual=array.array('h');actual.frombytes((Path(sys.argv[1])/(str(index)+'.pcm')).read_bytes())
    assert len(original)==len(actual)==clip['decoded_samples']
    maximum=max(abs(int(a)-b) for a,b in zip(actual,original))
    energy=sum(int(v)*v for v in original);actual_energy=sum(int(v)*v for v in actual)
    assert energy>0 and actual_energy>0
    correlation=sum(int(a)*b for a,b in zip(actual,original))/math.sqrt(energy*actual_energy)
    rms=math.sqrt(actual_energy/len(actual))
    assert maximum<=16 and correlation>=0.99999 and rms>20,(name,maximum,correlation,rms)
    results.append(dict(name=name,samples=len(actual),maximum_decoder_difference=maximum,decoder_correlation=correlation,rms_PCM=rms,peak_PCM=max(abs(v) for v in actual)))
report=dict(passed=True,scope='all stored prompt MP3s decoded by real Helix host port and FFmpeg; no physical listening/intelligibility claim',clips=results)
(ROOT/'hardware/v10/electrical/reports/read-notice-pcm.json').write_text(json.dumps(report,indent=2)+'\n')
print(f'{len(results)} notice PCM comparisons PASS; maximum difference {max(r["maximum_decoder_difference"] for r in results)} counts; no physical audio')
