import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""v59 corner camera: v58 checks with the drum in the empty corner, the servo moved +6.9 mm in Y
and equal 3 x 3 speaker/vent hole grids."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json,os,re,subprocess
import trimesh
from power_host_native_utils import sha
R=Path(__file__).resolve().parents[2];M=R/'mechanical/v59-corner-camera';scad=M/'corner59.scad';D=M/'checks';D.mkdir(exist_ok=True)
O=R/'hardware/v10/research/corner-camera-v59';O.mkdir(exist_ok=True);V58=R/'hardware/v10/research/drum-camera-v58';plan=json.loads((V58/'packing-plan.json').read_text())
P={1:('drum -45..+45 sweep vs internal bodies','empty'),2:('drum sweep vs case (0.10 mm bore)','empty'),3:('camera envelope inside drum','empty'),
 4:('required view wedges vs case, wipers, keys','empty'),5:('drum sweep vs main PCB plane','empty'),6:('power card + parts + switches vs bore, bodies, case','empty'),
 7:('keys (rest/pressed) vs drum sweep and wipers','empty'),8:('key actuators vs bodies, card parts, case','empty'),9:('speaker duct vs bodies and case','empty'),
 10:('vent vs bodies and case','empty'),11:('wiper lips vs drum','contact'),12:('camera at -45/0/+45 vs bodies, case, PCB','empty'),
 14:('pressed key caps vs case','empty'),15:('keypad sheet vs card parts, switches, bodies','empty'),16:('moved servo vs case, power card, keypad sheet','empty')}
def run(p):
 f=D/f'p{p}.stl';f.unlink(missing_ok=True)
 q=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/openscad','-o',str(f),'-D',f'probe={p}',str(scad)],capture_output=True,text=True,env={**os.environ,'QT_QPA_PLATFORM':'offscreen'},timeout=2400)
 log=q.stdout+q.stderr;assert'ERROR:'not in log,log
 v=0.0 if(q.returncode==1 and'empty'in log)or not f.exists()or f.stat().st_size<100 else abs(float(getattr(trimesh.load(f),'volume',0)or 0))
 label,exp=P[p];return{'probe':p,'label':label,'volume_mm3':round(v,5),'expected':exp,'ok':v<1e-3}
with ThreadPoolExecutor(max_workers=4)as pool:res=list(pool.map(run,sorted(P)))
src=scad.read_text();num=lambda n:float(re.search(r'\b'+n+r'=([\d.]+);',src).group(1))
report={'status':'V59_CORNER_CAMERA_CHECK','all_ok':all(r['ok']for r in res),'probes':res,
 'drum':{'axis_YZ_mm':[num('AY'),num('AZ')],'radius_mm':num('R'),'journal_radius_mm':num('RJ'),'exposed_barrel_X_mm':[25.5+num('EXP'),43.5-num('EXP')],'radial_clearance_mm':num('CLR'),'tilt_deg':[-45,45],'protrusion_above_roof_mm':round(num('AZ')+num('R')-9.85,2),
  'camera_envelope_mm':[6.0,6.0,4.4],'camera_selection':'hardware/v10/research/drum-camera-v58/camera-selection.json','volume_change_on_tilt':'none (rotates in place): no bellows pumping, one vent is enough',
  'seals':'two LSR wiper lips along the drum (sand/dust), V-ring seals on both journals (IP67 boundary), bonded PC window'},
 'view_requirement':{'tilt_pm45':'+/-15 deg clear','tilt_pm30':'+/-25 deg clear','tilt_0':'+/-30 deg clear'},
 'card':{'status':plan['status'],'placed':len(plan['placements']),'outline_mm':plan['board_outline_world_mm'],'switch_centres_mm':plan['switch_centres_mm'],
  'crossing_nets_note':'16 from the v53 netlist; 15 after v57 removed SW1 (CHG_QON becomes card-internal)'},
 'layout':{'view':'top view, +X right, +Y up (as in the preview sheet)','keys':'top-right corner (X 24.4..43.8, Y 31..39.6), flush silicone keypad, 9.0 x 8.6 mm caps, centres 10.4 mm apart',
  'camera':'bottom-right corner (drum X 25.5..43.5, axis Y 5.9)','servo':'moved +6.9 mm in Y (Y 10.5..25.5) with its thin steel roof patch',
  'speaker_grille':'top-left corner over LS401, 3 x 3 holes (pitch 1.2) inside the acoustic duct','vent':'one Gore VE80510 near the bottom-left corner (7, 7), 3 x 3 holes (pitch 1.3)','closed_height_mm':9.85,'height_at_drum_mm':round(num('AZ')+num('R'),2)},
 'physical_test':False,'source_sha256':{str(q.relative_to(R)):sha(q)for q in[Path(__file__),scad,V58/'packing-plan.json']}}
(O/'check.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items()if k not in['probes','source_sha256']},indent=1));print([(r['label'],r['volume_mm3'])for r in res if not r['ok']])
