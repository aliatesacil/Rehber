import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Export an input-feedback holder and reservation candidate; never overwrite a frozen review stage."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import os,subprocess,sys,hashlib,json
R=Path(__file__).resolve().parents[2];M=R/'mechanical/v22-input-feedback';O=R/'hardware/v10/research/input-feedback-fit';O.mkdir(exist_ok=True);assert not(O/'review-manifest.json').exists(),'Reviewed stage is immutable'
for n in ['stl','reports']:(M/n).mkdir(exist_ok=True)
env={**os.environ,'QT_QPA_PLATFORM':'offscreen','LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu'};cli='/tmp/rehber-build-tools/kicad/usr/bin/openscad'
parts=['cup','cap','seam','topbond','potting','magnet','magnet_max','holder_sweep','sensors','capacitors'];source=M/'rehber_input_feedback.scad';sourcehash=hashlib.sha256(source.read_bytes()).hexdigest()
def export(part):
 dest=M/'stl'/(part+'.stl');r=subprocess.run([cli,'-o',str(dest),'-D',f'part="{part}"',str(source)],env=env,capture_output=True,text=True,timeout=90);(M/'reports'/(part+'-build.log')).write_text(r.stdout+r.stderr);assert r.returncode==0 and 'WARNING:'not in r.stderr and 'ERROR:'not in r.stderr,(part,r.stderr)
 backup=M/'reports'/(part+'-native.stl');report=M/'reports'/(part+'-cleanup.json')
 if backup.exists():backup.unlink()
 r=subprocess.run([sys.executable,str(R/'scripts/hardware/clean_helical_carrier_stl.py'),'--input',str(dest),'--backup',str(backup),'--report',str(report)],capture_output=True,text=True);assert r.returncode==0,(part,r.stderr);return part
with ThreadPoolExecutor(max_workers=2)as pool:done=list(pool.map(export,parts))
assert hashlib.sha256(source.read_bytes()).hexdigest()==sourcehash
(O/'build-check.json').write_text(json.dumps({'source_SHA256':sourcehash,'parts':done,'native_export_warnings':0,'physical_test':False,'goal_complete':False,'files':{str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest()for p in (M/'stl').glob('*.stl')}},indent=2)+'\n');print('Exported',len(done),'candidate parts/envelopes.')
