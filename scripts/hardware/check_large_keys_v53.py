import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""v53 large-key checks: interference probes at rest/pressed, seal coverage of the pusher
holes by the top-bonded membrane, and ergonomic metrics of the lever keys."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json,math,os,re,subprocess
import trimesh
from shapely.geometry import Point,box
from power_host_native_utils import sha
R=Path(__file__).resolve().parents[2];M=R/'mechanical/v53-large-keys';scad=M/'large_keys53.scad';D=M/'checks';D.mkdir(exist_ok=True)
O=R/'hardware/v10/research/v57-decisions'
# (probe, press, label, expected): 'empty' or 'actuation' (nub into membrane only) or 'bond' (zero-volume face)
P=[(1,0,'keys vs lid+bellows sweep, rest','empty'),(1,1,'keys vs lid+bellows sweep, pressed','empty'),(2,1,'STOP vs READ key, pressed','empty'),
 (3,0,'keys vs case, rest','empty'),(3,1,'keys vs case, pressed','empty'),(4,0,'keys vs divider, rest','empty'),(4,1,'keys vs divider, pressed','empty'),
 (5,0,'divider/membrane/hinges vs lid sweep','empty'),(6,0,'keys vs membrane, rest','empty'),(6,1,'keys vs membrane, pressed','actuation'),
 (7,0,'pushers vs internal bodies','empty'),(8,0,'pushers vs lid sweep','empty'),(9,0,'pushers vs case','empty'),(10,0,'membrane vs case','bond')]
def run(job):
 p,press,label,exp=job;f=D/f'p{p}-press{press}.stl'
 q=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/openscad','-o',str(f),'-D',f'probe={p}','-D',f'press={press}',str(scad)],capture_output=True,text=True,env={**os.environ,'QT_QPA_PLATFORM':'offscreen'},timeout=1800)
 log=q.stdout+q.stderr;assert'ERROR:'not in log,log
 if q.returncode==1 and'Current top level object is empty.'in log:return{'probe':p,'press':press,'label':label,'volume_mm3':0.0,'bounds':None,'expected':exp,'ok':exp=='empty'}
 m=trimesh.load(f);v=abs(float(getattr(m,'volume',0)or 0));b=m.bounds.round(3).tolist()
 ok={'empty':v<1e-6,'bond':v<1e-6,'actuation':v<.5 and b[0][2]>=10.10-.08-.025}[exp]  # 0.08 mm stroke; the 1.6 mm post's far edge tilts 0.02 mm deeper
 return{'probe':p,'press':press,'label':label,'volume_mm3':round(v,4),'bounds':b,'expected':exp,'ok':ok}
with ThreadPoolExecutor(max_workers=4)as pool:res=list(pool.map(run,P))
src=scad.read_text();num=lambda n:[float(x)for x in re.search(n+r'=\[([^\]]+)\]',src).group(1).split(',')]
val=lambda n:float(re.search(n+r'=([\d.]+);',src).group(1))
STOP=num('STOP_PIN');READ=num('READ_PIN');MEMXY=num('MEM_XY');SK=num('STOP_K');RK=num('READ_K');Y0,Y1=val('Y0'),val('Y1');clr=val('HOLE_CLR')
mem=box(*MEMXY);land=[round(mem.exterior.distance(Point(q[0],q[1]))-(q[2]+clr)/2,3)for q in[STOP,READ]]
seal_ok=all(mem.contains(Point(q[0],q[1]).buffer((q[2]+clr)/2+.8))for q in[STOP,READ])
def lever(k,pin,hinge_x):
 cx=(k[0]+k[1])/2;arm=abs(cx-hinge_x);nub=abs(pin[0]-hinge_x);t=.08+val('SPRING');return{'key_mm':[round(k[1]-k[0],2),round(Y1-Y0,2)],'area_mm2':round((k[1]-k[0])*(Y1-Y0)),
  'centre_to_hinge_mm':round(arm,2),'nub_to_hinge_mm':round(nub,2),'finger_travel_at_centre_mm':round(t*arm/nub,3),'force_at_centre_N':round((1.0+.3)*nub/arm,2),'spring_post_force_N_assumed':.3}
stop=lever(SK,STOP,SK[0]);read=lever(RK,READ,RK[1])
top=val('ROOF')+val('GAP')+val('PLATE')+val('COVER')+val('MARK')
report={'status':'V53_LARGE_KEY_CHECK','all_probes_as_expected':all(r['ok']for r in res),'probes':res,
 'seal':{'membrane_xy_mm':MEMXY,'thickness_mm':val('MEM'),'min_bond_land_mm':min(land),'land_each_mm':land,'covers_holes_with_0p8_land':seal_ok,
  'v52_defect':'pocket skin started at Y 19.07 while the pusher holes reached Y 18.6/18.75: about 0.4 mm of each hole was uncovered'},
 'ergonomics':{'STOP':stop,'READ':read,'v52_key_mm':[3.6,2.2],'area_gain_x':round(stop['area_mm2']/(3.6*2.2),1),
  'centre_spacing_mm':round(((RK[0]+RK[1])-(SK[0]+SK[1]))/2,2),'edge_gap_mm':round(RK[0]-SK[1],2),'raised_divider':True,
  'tactile':{'READ':'single 5 mm dome','STOP':'two parallel bars (pause symbol)'},'max_height_at_keys_mm':round(top,2),'closed_body_height_elsewhere_mm':9.85,
  'switch_force_N_assumed':1.0},
 'physical_test':False,'source_sha256':{str(q.relative_to(R)):sha(q)for q in[Path(__file__),scad]}}
(O/'large-keys-check.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items()if k not in['probes','source_sha256']},indent=1));print([ (r['label'],r['ok']) for r in res if not r['ok']])
