import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Runs the ten v52 interference probes (pushers, skin, Gore vents, recessed window)."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json,os,subprocess
import trimesh
from power_host_native_utils import sha
R=Path(__file__).resolve().parents[2];M=R/'mechanical/v52-buttons-vents';scad=M/'buttons_vents52.scad';D=M/'probes';D.mkdir(exist_ok=True)
O=R/'hardware/v10/research/v57-decisions'
LABELS={1:'pushers vs fixed internal bodies',2:'pushers vs lid+bellows sweep 0..45',3:'skin+pocket vs lid+bellows sweep',4:'skin+pocket vs servo/clutch',
 5:'vents vs fixed bodies (battery reserve)',6:'pushers vs modified case',7:'skin vs modified case',8:'lowered camera/window vs carrier 0..45',
 9:'lowered camera/window vs case, bodies, main PCB plane 0..45',10:'vents vs modified case'}
def run(p):
 f=D/f'p{p}.stl';f.unlink(missing_ok=True)
 q=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/openscad','-o',str(f),'-D',f'probe={p}',str(scad)],capture_output=True,text=True,env={**os.environ,'QT_QPA_PLATFORM':'offscreen'},timeout=1800)
 log=q.stdout+q.stderr;(D/f'p{p}.log').write_text(log);assert'ERROR:'not in log,log
 if q.returncode==1 and'Current top level object is empty.'in log:return{'probe':p,'label':LABELS[p],'empty':True,'volume_mm3':0}
 m=trimesh.load(f);v=abs(float(getattr(m,'volume',0)or 0));return{'probe':p,'label':LABELS[p],'empty':v<1e-6,'volume_mm3':v,'note':'zero-volume face contact'if v<1e-6 else''}
with ThreadPoolExecutor(max_workers=4)as pool:res=list(pool.map(run,sorted(LABELS)))
ok=all(r['empty']for r in res)
report={'status':'V52_BUTTONS_VENTS_WINDOW_PROBES','all_empty':ok,'results':res,
 'vents':{'part':'Gore VE80510 x2 (ID 5.5 / OD 10.2 mm, 0.31 mm, inside mount, oleophobic ePTFE)','typ_airflow_ml_min_at_70mbar_each':784,'combined':1568,
  'required_at_1p7s_lid_open_ml_min':round(1911.3/1000/1.7*60*7000/315,0),'source':'hardware/v10/research/v57-decisions/sources/gore-ptv-adhesive-series-datasheet-en.pdf',
  'IP67_needs_Gore_confirmation':'datasheet footnote 2'},
 'pushers':{'STOP':'1.0 mm, +0.25 mm Y offset in actuator area','READ':'1.2 mm'},'skin':'LSR dual key 8.8 x 2.7 mm, keys 3.6 x 2.2 dished 0.15, 1 dot READ / 2 dots STOP, top Z 9.85',
 'window_recess_mm':.15,'carrier_pocket_floor_mm':.35,'ergonomic_limit':'key pitch fixed at 3.3 mm by the only free READ column',
 'physical_test':False,'source_sha256':{str(q.relative_to(R)):sha(q)for q in[Path(__file__),scad]}}
(O/'buttons-vents-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k!='source_sha256'},indent=1))
