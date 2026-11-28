import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Check lowered MCAD reservations against frozen case, health, moving solids."""
from pathlib import Path
import os,json,re,subprocess,hashlib
from concurrent.futures import ThreadPoolExecutor
import trimesh
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
from kicad_sexpr import parse,children,child
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/lowered-main-datum';S=R/'mechanical/v26-lowered-main/lowered_main.scad';assert not(O/'review-manifest.json').exists();sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
report=json.loads((O/'datum-check.json').read_text());pcb=R/'hardware/v10/research/four-layer-thin-main/rehber-v30-four-layer-main.kicad_pcb';footprints=children(parse(pcb.read_text()),'footprint');assert len(footprints)==295
u=next(f for f in footprints if any(q[1:3]==['Reference','U901'] for q in children(f,'property')));assert child(u,'layer')[1]=='F.Cu'
# Independent interval corner enumeration for actual physical slabs, not just union.
intervals=[(bottom,bottom+t) for bottom in [1.96,2.04] for t in [.3,.5]]
assert min(x[0] for x in intervals)==1.96 and max(x[1] for x in intervals)==2.54
Fmin=min(2.95-top-.1 for _,top in intervals);Bmin=min(bottom-1.45-.37 for bottom,_ in intervals);assert abs(Fmin-.31)<1e-12 and abs(Bmin-.14)<1e-12
sources={Path(__file__),S,pcb,R/'scripts/common/kicad_sexpr.py',O/'datum-check.json'};pending=[S]
while pending:
 p=pending.pop();text=p.read_text()
 for rel in re.findall(r'(?:use|include)\s*<([^>]+)>',text)+re.findall(r'import\("([^"\n]+)"',text):
  q=(p.parent/rel).resolve();assert q.is_file(),q
  if q not in sources:sources.add(q);pending.append(q) if q.suffix=='.scad' else None
initial={str(p.relative_to(R)):sha(p) for p in sorted(sources)};out=O/'probes';out.mkdir(exist_ok=True);env={**os.environ,'LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu','QT_QPA_PLATFORM':'offscreen'}
jobs=[('uncut_vs_case',1,0),('uncut_vs_battery',2,0),('uncut_vs_health',3,0),('uncut_vs_servo',4,0),('proposed_RF_vs_case',5,0)]+[(f'cut_vs_{kind}_{a}',p,a) for kind,p in [('camera_electronics',6),('old_carrier',7)] for a in [0,22.5,45]]
def run(job):
 name,probe,angle=job;target=out/(name+'.stl')
 if target.exists():target.unlink()
 result=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/openscad','-o',str(target),'-D',f'probe={probe}','-D',f'angle={angle}',str(S)],env=env,capture_output=True,text=True,timeout=240);log=result.stdout+result.stderr;(out/(name+'.log')).write_text(log);assert 'ERROR:' not in log,log
 if result.returncode==1 and 'Current top level object is empty.' in log:assert not target.exists();volume=0.;state='EMPTY_RESERVATION_INTERSECTION'
 else:
  assert result.returncode==0 and target.exists(),log;mesh=trimesh.load_mesh(target,process=False);volume=abs(float(mesh.volume));state='UNRESOLVED_RESERVATION_OVERLAP' if volume>1e-6 else 'CONTACT_UNQUALIFIED'
 row={'probe':name,'angle_deg':angle,'state':state,'volume_mm3':volume};print(json.dumps(row),flush=True);return row
with ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(run,jobs))
assert all(sha(R/f)==h for f,h in initial.items())
(O/'probe-check.json').write_text(json.dumps({'status':'LOWERED_DATUM_MCAD_RESERVATION_PROBES_RECORDED_NOT_FULL_FIT','native295_and_U901_F_verified':True,'independent_interval_corners_mm':intervals,'F_servo_min_mounted_height_budget_mm':Fmin,'conditional_B_RF_min_floor_gap_mm':Bmin,'results':results,'only_board_slab_continuous_window_enclosure_not_F_components_or_carrier_continuous_proof':True,'proposed_RF_is_not_actual_native_rear_placement':True,'physical_test':False,'goal_complete':False,'source_sha256':initial},indent=2)+'\n')
