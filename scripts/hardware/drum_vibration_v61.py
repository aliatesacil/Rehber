import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Wrist-felt vibration from the v61 camera drum drive (model, not a measurement).

Input: the -45 -> +45 deg minimum-jerk sweep exported by tests/media/drum_motion_test.cpp; optional
argv[2] = drum seal friction torque (N m).

Physics. Stepper, lead screw, helical cam and drum sit on one rigid drive frame, so motor torque
ripple and nut friction are internal forces: by momentum, only the accelerations of the moving
parts leave the module. Three paths reach the case:
 A  inertial reaction of the moving nut/yoke along the motion profile (low frequency),
 B  microstep position ripple of the nut (5 % of a full step of travel) at the full-step
    frequency -> m (2 pi f)^2 eps, through the module's gel isolators,
 C  stick-slip of the drum wiper/V-ring seals, which rub the CASE: 10 % of the seal friction
    torque acts on the case directly (no isolator), as a tone at the full-step frequency.
The 30 g case is held on the wrist by strap + skin (translation K_WRIST, rotation K_WRIST r^2).
Pass: summed case displacement >= 10 dB below a conservative glabrous-skin vibrotactile threshold
at every instant of the sweep (Verrillo-type; dorsal wrist skin is less sensitive)."""
from pathlib import Path
import csv,json,math,sys
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/v61-drive-haptics-vitals';O.mkdir(exist_ok=True)
prof=Path(sys.argv[1]);FRICTION=float(sys.argv[2])if len(sys.argv)>2 else .15e-3
t,p=[],[]
for r in csv.DictReader(prof.open()):t.append(float(r['t_ms'])*1e-3);p.append(int(r['microsteps']))
LEAD=.4e-3;FSREV=20;USTEP=16;MM_PER_FS=LEAD/FSREV               # m of nut travel per full step
M_SLIDER=.25e-3;M_CASE=30e-3;RIPPLE=.05;STICK=.10
K_WRIST=2000.;ZETA_WRIST=.3;R_WRIST=15e-3;HALF_LEN=20e-3       # strap+skin; rotation radius; case edge
I_CASE=M_CASE*(.047**2+.041**2)/12
def threshold_um(f):
 pts=[(2,100),(5,30),(10,15),(20,8),(40,3),(80,1.0),(150,.35),(250,.2),(400,.3),(700,.8),(1000,1.5),(3000,6)]
 f=min(max(f,pts[0][0]),pts[-1][0])
 for (f0,a0),(f1,a1)in zip(pts,pts[1:]):
  if f0<=f<=f1:return math.exp(math.log(a0)+(math.log(a1)-math.log(a0))*(math.log(f)-math.log(f0))/(math.log(f1)-math.log(f0)))
def transmissibility(f,fn,z):
 r=f/fn;return math.sqrt((1+(2*z*r)**2)/((1-r*r)**2+(2*z*r)**2))
def trans_um(F,f):        # case translation for a force F at f
 w=2*math.pi*f;c=2*ZETA_WRIST*math.sqrt(K_WRIST*M_CASE);return F/math.hypot(K_WRIST-M_CASE*w*w,c*w)*1e6
def rot_um(T,f):          # case-edge displacement for a torque T at f
 w=2*math.pi*f;k=K_WRIST*R_WRIST**2;c=2*ZETA_WRIST*math.sqrt(k*I_CASE);return T/math.hypot(k-I_CASE*w*w,c*w)*HALF_LEN*1e6
def evaluate(fn,z):
 dt=t[1]-t[0];x=[pp/USTEP*MM_PER_FS for pp in p]
 v=[(x[i+1]-x[i-1])/(2*dt)for i in range(1,len(x)-1)];a=[(v[i+1]-v[i-1])/(2*dt)for i in range(1,len(v)-1)]
 F_in=max(abs(aa)for aa in a)*M_SLIDER;f_move=1/t[-1];x_in=trans_um(F_in,f_move)
 eps=RIPPLE*MM_PER_FS;worst=(1e9,None)
 for i,vv in enumerate(v):
  f=abs(vv)/MM_PER_FS
  if f<5:continue
  xb=trans_um(M_SLIDER*(2*math.pi*f)**2*eps*transmissibility(f,fn,z),f)
  xc=rot_um(STICK*FRICTION,f);xs=xb+xc
  m=20*math.log10(threshold_um(f)/xs)
  if m<worst[0]:worst=(m,{'t_s':round(t[i+1],3),'f_Hz':round(f,1),'B_um':round(xb,4),'C_um':round(xc,4),'threshold_um':round(threshold_um(f),3)})
 mi=20*math.log10(threshold_um(f_move)/x_in)
 return{'fn_Hz':fn,'zeta':z,'inertial_force_N':round(F_in,6),'inertial_case_um':round(x_in,4),'inertial_margin_dB':round(mi,1),
  'worst_margin_dB':round(worst[0],1),'worst_point':worst[1],'isolator_static_sag_mm':round(9.81/(2*math.pi*fn)**2*1e3,3)if fn<1e5 else 0,
  'pass':min(worst[0],mi)>=10}
res=[dict(evaluate(1e6,0.0),fn_Hz='rigid')]+[evaluate(fn,z)for fn in[150,120,90,70,55]for z in[.15,.3]]
ok=[r for r in res[1:]if r['pass']];pick=max(ok,key=lambda r:r['fn_Hz'])if ok else None
out={'status':'V61_DRUM_VIBRATION_MODEL','profile':prof.name,'sweep_s':t[-1],'drum_seal_friction_mNm':FRICTION*1e3,
 'assumptions':{'moving_mass_g':M_SLIDER*1e3,'case_mass_g':M_CASE*1e3,'microstep_ripple_fraction_of_full_step':RIPPLE,'seal_stick_slip_fraction':STICK,
  'wrist_strap_skin_N_per_m':K_WRIST,'wrist_damping_ratio':ZETA_WRIST,'rotation_radius_mm':R_WRIST*1e3,
  'threshold':'conservative glabrous-skin displacement threshold (Verrillo-type); 10 dB margin; B and C summed in phase (worst case)'},
 'rigid_mount':res[0],'candidates':res[1:],'selected':pick,'physical_test':False}
(O/('drum-vibration-friction%.2fmNm.json'%(FRICTION*1e3))).write_text(json.dumps(out,indent=2)+'\n')
for r in res:print(f"mount {str(r['fn_Hz']):>6} zeta {r['zeta']}: worst {r['worst_margin_dB']:6.1f} dB {r['worst_point']}  inertial {r['inertial_margin_dB']} dB  sag {r['isolator_static_sag_mm']} mm  {'PASS' if r['pass'] else 'fail'}")
print('selected',pick and(pick['fn_Hz'],pick['zeta']))
