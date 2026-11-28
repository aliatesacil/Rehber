import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""v61 isolated camera drive: interference probes for the stepper + helical-cam drive on its gel-pad
frame, the sealed drum box, the internal user ERM and the drum hall sensor; mass properties and the
isolator natural frequency from the CAD volumes, checked against the vibration model's passing band."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json,math,os,re,subprocess,sys
import trimesh
from power_host_native_utils import sha
R=Path(__file__).resolve().parents[2];M=R/'mechanical/v61-isolated-drive';scad=M/'drive61.scad';D=M/'checks';D.mkdir(exist_ok=True)
O=R/'hardware/v10/research/v61-drive-haptics-vitals';O.mkdir(exist_ok=True)
OPENSCAD=os.environ.get('OPENSCAD','/tmp/rehber-build-tools/kicad/usr/bin/openscad')
P={1:('drum -45..+45 sweep vs internal bodies, ERM, hall sensor','empty'),2:('drum sweep vs case (bore, drum box, journal holes)','empty'),
 3:('camera envelope inside drum','empty'),4:('required view wedges vs case, wipers, keys','empty'),5:('drum sweep vs main PCB plane','empty'),
 6:('power card + parts + switches vs bore, bodies, case','empty'),7:('keys (rest/pressed) vs drum sweep and wipers','empty'),
 8:('key actuators vs bodies, card parts, case','empty'),9:('speaker duct vs bodies and case','empty'),10:('vent vs bodies and case','empty'),
 11:('wiper lips vs drum','contact'),12:('camera at -45/0/+45 vs bodies, case, PCB','empty'),14:('pressed key caps vs case','empty'),
 15:('keypad sheet vs card parts, switches, bodies','empty'),
 21:('drive module (frame, stepper, screw, rail, nut/yoke) at -45..+45 vs every rigid part','empty'),
 22:('isolation gap: whole floating module shifted 0.08 mm (6 directions) vs rigid parts','empty'),
 23:('yoke pin vs helical groove over -45..+45 in 5 deg steps','empty'),24:('pin engages the cam sleeve at every angle','contact'),
 25:('nut/yoke vs frame, motor, V-ring zone and barrel','empty'),26:('drum box walls vs drum sweep','empty'),
 27:('user ERM + hall sensor vs bodies, case, card, module at both ends','empty'),28:('gel pads vs everything except PCB and feet','empty'),
 29:('gel pads bonded to PCB and frame feet','contact'),30:('drum (journal tips) vs frame bushings over the sweep','empty'),31:('V-ring lips on the end-wall faces','contact')}
env={**os.environ,'QT_QPA_PLATFORM':'offscreen'}
def render(defs,f):
 f.unlink(missing_ok=True);a=[OPENSCAD,'-o',str(f)]
 for k,v in defs.items():a+=['-D',f'{k}={v}']
 q=subprocess.run(a+[str(scad)],capture_output=True,text=True,env=env,timeout=3600);log=q.stdout+q.stderr;assert'ERROR:'not in log,log
 return 0.0 if(q.returncode==1 and'empty'in log)or not f.exists()or f.stat().st_size<100 else abs(float(getattr(trimesh.load(f),'volume',0)or 0))
def run(p):
 v=render({'probe':p},D/f'p{p}.stl');label,exp=P[p]
 ok=v<1e-3 if exp=='empty' else v>1e-6
 return{'probe':p,'label':label,'volume_mm3':round(v,5),'expected':exp,'ok':ok}
only=[int(a)for a in sys.argv[1:]]or sorted(P)
with ThreadPoolExecutor(max_workers=6)as pool:res=list(pool.map(run,only))
with ThreadPoolExecutor(max_workers=5)as pool:vol=dict(zip(['frame','drum0','yoke0','steel','pads'],pool.map(lambda n:render({'part':f'"{n}"'},D/f'part-{n}.stl'),['frame','drum0','yoke0','steel','pads'])))
src=scad.read_text();num=lambda n:float(re.search(r'\b'+n+r'=([\d.]+);',src).group(1))
# mass of the floating module (g): densities g/mm3; motor and camera from catalogue-class estimates
mass={'frame_5052_Al':vol['frame']*2.68e-3,'drum_PC':vol['drum0']*1.20e-3,'camera_module_est':.6,'window_PC':.02,'yoke_POM':vol['yoke0']*1.41e-3,
 'screw_rail_pin_steel':vol['steel']*7.9e-3,'stepper_6mm_est':1.3,'magnet_est':.03}
m=sum(mass.values())
E_GEL=float(os.environ.get('E_GEL_KPA','50'))*1e3;pad_d=num('PAD_D');pad_h=num('PAD_H')if re.search(r'\bPAD_H=([\d.]+);',src)else 0.65
k_pad=E_GEL*math.pi*(pad_d*1e-3/2)**2/(pad_h*1e-3);k=4*k_pad;fn=math.sqrt(k/(m*1e-3))/(2*math.pi);sag=9.81/(2*math.pi*fn)**2*1e3
vib=json.loads((O/'drum-vibration-friction0.08mNm.json').read_text());passing=[c['fn_Hz']for c in vib['candidates']if c['pass']]
iso={'module_mass_g':round(m,2),'mass_breakdown_g':{a:round(b,3)for a,b in mass.items()},'pads':f'4 x silicone gel, d {pad_d} x {pad_h:.2f} mm, E {E_GEL/1e3:.0f} kPa (bonded)',
 'stiffness_N_per_m':round(k),'fn_Hz':round(fn,1),'static_sag_mm':round(sag,3),'model_passing_fn_Hz':[min(passing),max(passing)],
 'fn_in_passing_band':min(passing)<=fn<=max(passing),'isolation_gap_mm':.08,'g_before_snubbing':round(.08/sag,1),
 'note':'pads give the 0.08 mm free gap (probe 22) for ~%.0f g before the drum touches its 0.10 mm bore (soft snubber)'%(.08/sag)}
report={'status':'V61_ISOLATED_DRIVE_CHECK','all_ok':all(r['ok']for r in res)and iso['fn_in_passing_band'],'probes':res,'isolation':iso,
 'drive':{'motor':'6 mm lead-screw micro stepper, M2 x 0.4 lead, 20 full steps/rev, 16 microsteps (TMC2300 StealthChop)','cam':'helical groove on the left journal, 2.0 mm nut travel per 45 deg (linear)',
  'groove_centre_x_mm':num('XC'),'nut_travel_mm':[-2.0,2.0],'drum_hold_unpowered':'lead screw is not back-drivable','position_feedback':'TMAG5273 under a diametral magnet in the cam sleeve (rehome/verify)',
  'speed':'firmware/mechanics/DrumMotion.h: -45 -> +45 in 0.443 s (tests/media/drum_motion_test.cpp)'},
 'drum':{'barrel_X_mm':[25.5,43.5]and[float(x)for x in re.search(r'XB=\[([\d.]+),([\d.]+)\]',src).groups()],'journal_X_mm':[float(x)for x in re.search(r'XJ=\[([\d.]+),([\d.]+)\]',src).groups()],
  'window_mm':float(re.search(r'WIN=\[([\d.]+)',src).group(1)),'radius_mm':num('R'),'radial_clearance_mm':num('CLR'),
  'sealing':'drum box (static walls roof->PCB + bead) around the barrel; LSR V-rings on both journals are the only moving IP67 seals; slot wiper lips keep sand out'},
 'user_motor':{'part':'Precision Microdrives 307-105 ERM, one, inside the body','mount':'bonded to the host PCB (rigid to the case), X 34.0..43.8, Y 20.6..27.7',
  'firmware':'firmware/haptics/ErmTone.h + SingleErmHaptic.h (100/150/210 Hz tones, left=low, right=high)'},
 'physical_test':False,'source_sha256':{str(q.relative_to(R)):sha(q)for q in[Path(__file__),scad]}}
(O/'cad-check.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'all_ok':report['all_ok'],'isolation':iso},indent=1));print([(r['probe'],r['label'],r['volume_mm3'])for r in res if not r['ok']])
