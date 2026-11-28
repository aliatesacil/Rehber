import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Nominal host lap reservation and real pin coordinates; no physical-flex inference."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import os,json,re,hashlib,subprocess
import pcbnew as p,trimesh
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/merged-power-host';H=O/'host';M=R/'mechanical/v44-power-host-port';assert not(O/'review-manifest.json').exists();M.mkdir(exist_ok=True);source=H/'rehber-v45-power-host.kicad_pcb';card=R/'hardware/v10/research/merged-sim-power-routing/card/rehber-merged-sim-power-routing.kicad_pcb';b=p.LoadBoard(str(source));port=next(f for f in b.GetFootprints()if f.GetReference()=='J2101');gs=[q.GetBoundingBox()for q in port.GraphicalItems()if q.GetLayer()==p.F_CrtYd];bounds=[min(p.ToMM(q.GetLeft())-100 for q in gs),min(p.ToMM(q.GetTop())-100 for q in gs),max(p.ToMM(q.GetRight())-100 for q in gs),max(p.ToMM(q.GetBottom())-100 for q in gs)];x,y,X,Y=bounds;scad=M/'host_power_port.scad';scad.write_text(f'''// Bare lap project reservation, same height screen as source J2001; not assembly qualification.
use <../v25-health-under-battery/health_aux.scad>
use <../v16-servo-spec/rehber_servo_spec.scad>
use <../v40-vertical-esim/vertical_esim.scad>
use <../v21-slip-clutch/rehber_slip_clutch.scad>
use <../v22-input-feedback/rehber_input_feedback.scad>
probe=0;part="none";$fn=48;
module port44(){{translate([{x},{y},2.26])cube([{X-x},{Y-y},.45]);}}
if(probe==1)intersection(){{port44();fixed25();}}
if(probe==2)intersection(){{port44();union(){{servo();battery25();tray25();aux25();}}}}
if(probe==3)intersection(){{port44();union(){{input_sweep21();output_sweep21();holder_sweep22();electronics22();}}}}
if(probe==4)intersection(){{port44();union(){{holder40();caps40();}}}}
if(part=="port")port44();
''');sources={Path(__file__),source,card,scad};pending=[scad]
while pending:
 f=pending.pop()
 for rel in re.findall(r'(?:use|include)\s*<([^>]+)>',f.read_text())+re.findall(r'import\("([^"\n]+)"',f.read_text()):
  q=(f.parent/rel).resolve();assert q.exists(),q
  if q not in sources:sources.add(q);pending.append(q)if q.suffix=='.scad'else None
out=O/'mechanical-probes';out.mkdir(exist_ok=True);env={**os.environ,'QT_QPA_PLATFORM':'offscreen'}
def run(job):
 label,probe,part=job;f=out/(label+'.stl');f.unlink(missing_ok=True);q=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/openscad','-o',str(f),'-D',f'probe={probe}','-D',f'part="{part}"',str(scad)],env=env,capture_output=True,text=True,timeout=180);log=q.stdout+q.stderr;f.with_suffix('.log').write_text(log);assert'ERROR:'not in log and'WARNING:'not in log,(label,log)
 if q.returncode==1 and'Current top level object is empty.'in log:row={'label':label,'empty':True,'volume_mm3':0}
 else:
  assert q.returncode==0 and f.exists(),(label,log);mesh=trimesh.load_mesh(f,process=True);row={'label':label,'empty':False,'volume_mm3':abs(float(mesh.volume)),'watertight':bool(mesh.is_watertight),'bounds_mm':mesh.bounds.tolist()}
 print(row,flush=True);return row
with ThreadPoolExecutor(max_workers=2)as pool:results=list(pool.map(run,[('case',1,'none'),('servo_cell_health',2,'none'),('clutch_Hall',3,'none'),('old_holder_caps',4,'none'),('port_export',0,'port')]))
cb=p.LoadBoard(str(card));cp=next(f for f in cb.GetFootprints()if f.GetReference()=='J2102');cardpads={q.GetNumber():q for q in cp.Pads()};contacts=[]
for q in sorted(port.Pads(),key=lambda q:int(q.GetNumber())):
 c=cardpads[q.GetNumber()];hp=[p.ToMM(q.GetPosition().x)-100,p.ToMM(q.GetPosition().y)-100,2.4];dp=[21.65,2+p.ToMM(c.GetPosition().x)-100,3+p.ToMM(c.GetPosition().y)-100];assert q.GetNetname()==c.GetNetname();contacts.append({'pin':q.GetNumber(),'net':q.GetNetname(),'host_F_XYZ_mm':hp,'card_B_XYZ_mm':dp,'card_minus_host_XYZ_mm':[dp[i]-hp[i]for i in range(3)]})
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();report={'status':'BARE_HOST_PORT_NOMINAL_RESERVATION_PASS_NOT_FLEX_OR_COMPLETE_DEVICE','results':results,'all4_reservation_queries_empty':all(q['empty']for q in results if q['label']!='port_export'),'native_courtyard_bounds_mm':bounds,'project_port_Z_screen_mm':[2.26,2.71],'same_project_height_screen_as_existing_J2001':True,'servo_base_Z_mm':2.95,'nominal_port_to_servo_Z_gap_mm':.24,'power_contacts':contacts,'host_outward_normal':[0,0,1],'card_B_outward_normal':[-1,0,0],'contact_pin_net_order_matched_but_surface_and_Y_offset_need_new_flex':True,'old_F_card_static_SIM_flex_DOES_NOT_mate_new_B_card':True,'proposed_combined_20lane_flex_NOT_designed_or_bend_qualified':True,'all_source_case_servo_clutch_holder_geometry_NOT_changed':True,'main_board_cut_full_fit_mass_force_life_runtime_NOT_qualified':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):sha(f)for f in sorted(sources)}};assert report['all4_reservation_queries_empty'];(O/'mechanical-check.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'])
