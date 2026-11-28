#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Compare the real host Helix output against independently decoded FFmpeg PCM."""
import argparse
import array
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

parser=argparse.ArgumentParser()
parser.add_argument('--ffmpeg',default='ffmpeg')
args=parser.parse_args()
root=Path(__file__).resolve().parents[2]
source=root/'release/v03/reports/ocr-test.mp3'
output=root/'hardware/v10/electrical/reports/helix-reference.pcm'
with tempfile.TemporaryDirectory(prefix='rehber-audio-reference-') as directory:
    comparison=Path(directory)/'reference.pcm'
    subprocess.run([args.ffmpeg,'-nostdin','-v','error','-i',str(source),'-f','s16le',
                    '-acodec','pcm_s16le',str(comparison)],check=True,timeout=20)
    version=subprocess.run([args.ffmpeg,'-version'],check=True,capture_output=True,text=True,timeout=5).stdout.splitlines()[0]
    helix=array.array('h',output.read_bytes())
    ffmpeg=array.array('h',comparison.read_bytes())
    if sys.byteorder!='little':
        helix.byteswap();ffmpeg.byteswap()
    assert len(helix)==len(ffmpeg)==63360
    delta=[abs(a-b) for a,b in zip(helix,ffmpeg)]
    assert max(delta)<=4 and sum(delta)/len(delta)<1, 'Decoded audio differs from independent reference'
    report=dict(passed=True,scope='Synthetic OCR speech decoded on host; no ESP32/acoustic execution',
                mono_samples=len(helix),duration_s=len(helix)/16000,
                max_PCM_code_difference=max(delta),mean_PCM_code_difference=sum(delta)/len(delta),
                helix_source_commit='f4430799e70a4fff44513e71bd4459411802b819',
                host_math_shim=True,codec_sanitizer='ASan only; fwrapv; leak detection disabled',
                reference=version,source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                decoded_sha256=hashlib.sha256(output.read_bytes()).hexdigest())
(root/'hardware/v10/electrical/reports/mp3-reference-comparison.json').write_text(json.dumps(report,indent=2)+'\n')
print('Independent PCM comparison PASS:',len(helix),'samples; maximum code difference',max(delta))
