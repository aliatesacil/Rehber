import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Conservative courtyard/height MCU reservation against inherited fixed CAD."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json,os,re,subprocess
import pcbnew as p,trimesh
from power_host_native_utils import sha
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/host-mcu-inside';M=R/'mechanical/v45-host-mcu-inside';M.mkdir(exist_ok=True);assert not(O/'review-manifest.json').exists();target=O/'host/rehber-v47-mcu-inside.kicad_pcb';b=p.LoadBoard(str(target));f=next(a for a in b.GetFootprints()if a.GetReference()=='U201');gs=[q.GetBoundingBox()for q in f.GraphicalItems()if q.GetLayer()==p.B_CrtYd];x,y,X,Y=[min(p.ToMM(q.GetLeft())-100 for q in gs),min(p.ToMM(q.GetTop())-100 for q in gs),max(p.ToMM(q.GetRight())-100 for q in gs),max(p.ToMM(q.GetBottom())-100 for q in gs)];assert f.GetLayer()==p.B_Cu
# Max package0.59 from DS13737Rev10 Table157 plus0.10 project process allowance.
# Board B nominal2.00, min1.96; keep upper bound2.04, full courtyard footprint.
scad=M/'host_mcu_inside.scad';scad.write_text(f'''// Conservative MCU reservation only; not assembly qualification.
use <../v25-health-under-battery/health_aux.scad>
use <../v16-servo-spec/rehber_servo_spec.scad>
use <../v21-slip-clutch/rehber_slip_clutch.scad>
use <../v22-input-feedback/rehber_input_feedback.scad>
use <../v40-vertical-esim/vertical_esim.scad>
use <../v43-merged-sim-power/merged_sim_power.scad>
probe=0;part="none";$fn=48;
module mcu45(){{translate([{x},{y},1.27])cube([{X-x},{Y-y},.77]);}}
if(probe==1)intersection(){{mcu45();fixed25();}}
if(probe==2)intersection(){{mcu45();union(){{servo();battery25();tray25();aux25();}}}}
if(probe==3)intersection(){{mcu45();union(){{input_sweep21();output_sweep21();holder_sweep22();electronics22();}}}}
if(probe==4)intersection(){{mcu45();union(){{holder40();caps40();module43();}}}}
if(part=="mcu")mcu45();
''');sources={Path(__file__),R/'scripts/common/power_host_native_utils.py',target,scad};pending=[scad]
while pending:
 f=pending.pop()
 for rel in re.findall(r'(?:use|include)\s*<([^>]+)>',f.read_text())+re.findall(r'import\("([^"\n]+)"',f.read_text()):
  q=(f.parent/rel).resolve();assert q.exists(),q
  if q not in sources:sources.add(q);pending.append(q)if q.suffix=='.scad'else None
out=O/'mechanical-probes';out.mkdir(exist_ok=True)
def run(job):
 label,probe,part=job;f=out/(label+'.stl');f.unlink(missing_ok=True);q=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/openscad','-o',str(f),'-D',f'probe={probe}','-D',f'part="{part}"',str(scad)],capture_output=True,text=True,env={**os.environ,'QT_QPA_PLATFORM':'offscreen'},timeout=180);log=q.stdout+q.stderr;f.with_suffix('.log').write_text(log);assert'ERROR:'not in log and'WARNING:'not in log,(label,log)
 if q.returncode==1 and'Current top level object is empty.'in log:return{'label':label,'empty':True,'volume_mm3':0}
 assert q.returncode==0 and f.exists(),(label,log);mesh=trimesh.load_mesh(f,process=True);return{'label':label,'empty':False,'volume_mm3':abs(float(mesh.volume)),'bounds_mm':mesh.bounds.tolist(),'watertight':bool(mesh.is_watertight)}
with ThreadPoolExecutor(max_workers=2)as pool:results=list(pool.map(run,[('case',1,'none'),('servo_cell_health',2,'none'),('clutch_Hall',3,'none'),('merged_card_holder',4,'none'),('mcu_export',0,'mcu')]))
report={'status':'MCU_NOMINAL_RESERVATION_SCREEN','courtyard_body_XY_mm':[x,y,X,Y],'package_height_max_mm':.59,'additional_process_allowance_mm':.10,'process_allowance_IS_project_assumption':True,'native_B_plane_nominal_mm':2.0,'native_B_plane_screen_mm':[1.96,2.04],'reservation_Z_mm':[1.27,2.04],'primary_package_source':'https://www.st.com/resource/en/datasheet/stm32u575qi.pdf','source_revision':'DS13737 Rev10 July2024 Table157 pages318-319','results':results,'all4_queries_empty':all(a['empty']for a in results if a['label']!='mcu_export'),'camera_continuous_sweep_NOT_checked_here':True,'full_fit_proven':False,'assembly_process_or_physical_test':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):sha(f)for f in sorted(sources)}};(O/'mechanical-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));assert report['all4_queries_empty']
