import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Verify independent input/output sliding envelopes and force assumptions."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import os,json,subprocess,math,hashlib,itertools
from decimal import Decimal as D
import numpy as np,trimesh
from shapely.geometry import Polygon
from shapely.ops import unary_union
R=Path(__file__).resolve().parents[2];M=R/'mechanical/v21-slip-clutch';O=R/'hardware/v10/research/slip-clutch';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
inputs=[M/'rehber_slip_clutch.scad',M/'probe.scad',Path(__file__),R/'mechanical/v20-helical-drive/rehber_helical_drive.scad',R/'mechanical/v20-helical-drive/stl/cam.stl',R/'mechanical/v20-helical-drive/stl/carrier-final.stl',R/'hardware/v10/research/helical-drive/pilot-check.json',R/'mechanical/v19-collar-flanges/rehber_collar_flanges.scad',R/'mechanical/v16-servo-spec/rehber_servo_spec.scad',R/'mechanical/v11/rehber_mini.scad',R/'mechanical/v11/components.scad']+list((M/'stl').glob('*.stl'));initial={str(f.relative_to(R)):sha(f)for f in inputs}
meshes={p.stem:trimesh.load_mesh(p)for p in(M/'stl').glob('*.stl')};assert len(meshes)==10
assert all(m.is_watertight and m.is_winding_consistent and (m.area_faces>1e-12).all()for m in meshes.values())
env={**os.environ,'QT_QPA_PLATFORM':'offscreen','LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu'};cli='/tmp/rehber-build-tools/kicad/usr/bin/openscad'
def run(job):
 probe,angle=job;name=f'p{probe}_{angle}'.replace('.','p');dest=M/'reports'/(name+'.stl')
 if dest.exists():dest.unlink()
 r=subprocess.run([cli,'-o',str(dest),'-D',f'probe={probe}','-D',f'angle={angle}',str(M/'probe.scad')],env=env,capture_output=True,text=True,timeout=90);(M/'reports'/(name+'.log')).write_text(r.stdout+r.stderr);assert'ERROR:'not in r.stderr,(name,r.stderr)
 if r.returncode==1 and'Current top level object is empty.'in r.stderr:assert not dest.exists();status='EMPTY';areas={}
 else:
  assert r.returncode==0 and dest.exists(),(name,r.stderr);w=trimesh.load_mesh(dest,process=False);allowed=[7.8,7.9]if probe==0 else[9.45]if probe==3 else[];groups={z:[]for z in allowed}
  for tri in w.triangles:
   matches=[z for z in allowed if np.allclose(tri[:,2],z,atol=1e-6,rtol=0)]
   assert len(matches)==1,(name,'Unexpected non-contact intersection',tri.tolist())
   poly=Polygon(tri[:,:2]);
   if poly.area>1e-12:groups[matches[0]].append(poly)
  areas={str(z):float(unary_union(ps).area)if ps else 0 for z,ps in groups.items()};status='PLANNED_NORMAL_CONTACTS_UNCALIBRATED'if probe==0 else'OEM_ENVELOPE_DATUM_ONLY_UNMEASURED'
 if 'WARNING:'in r.stderr:assert probe in[0,3]and status!='EMPTY',(name,r.stderr)
 print(name,status,flush=True);return{'probe':probe,'angle_deg':angle,'status':status,'contact_area_by_Z_mm2':areas,'native_surface_warning':('WARNING:'in r.stderr)}
angles=[0,11.25,22.5,33.75,45]
jobs=[(p,0)for p in range(8)]+[(p,a)for p in[8,9,10,11,12,15,16]for a in angles]+[(13,0),(14,0)]
with ThreadPoolExecutor(max_workers=2)as pool:rows=list(pool.map(run,jobs))
contacts=next(v for v in rows if v['probe']==0);assert set(contacts['contact_area_by_Z_mm2'])=={'7.8','7.9'}
for area in contacts['contact_area_by_Z_mm2'].values():assert abs(area-3.06)<1e-5
# Full independent motor9mm travel x30.5..39.5 vs camera0..45 degrees.
travel=D(3)*D(str(math.pi))/4
shoe_left=D('30.5')-D('.6')-(D(34)+travel-D(7));shoe_right=D(34)+D(7)-(D('39.5')+D('.6'))
assert shoe_left>D('.5')and shoe_right>D('.5')
# Rail atY<=21.9 cannot reach the original carrier at any angle. These
# inverse-Y trig extrema are independent of X and therefore cover ALL states.
boxes=[([18.7,7.5],[22.1,7.65]),([18.7,7.65],[19.2,8.3]),([8,9.45],[18.95,9.55]),([18.8,7.5],[18.95,9.55]),([19.2,8.02],[21.2,8.2]),([21.05,7.65],[21.35,8.10]),([21,7.8],[21.9,7.9])]
maxy=-math.inf
for lo,hi in boxes:
 for y,z in itertools.product([lo[0],hi[0]],[lo[1],hi[1]]):
  a,b=y-25.1,z-6.35;ts=[0,math.pi/4];s=math.atan2(b,a);ts +=[s+k*math.pi for k in range(-2,3)if 0<=s+k*math.pi<=math.pi/4]
  maxy=max(maxy,*[25.1+a*math.cos(t)+b*math.sin(t)for t in ts])
assert maxy<24.0
# Point-load spring calculation only. Manufacturer E is approximate20C;
# contact friction and all sweep errors below are PROJECT scenario inputs.
E,b,t,L,FN=D(185000),D('1.5'),D('.10'),D(2),D('.625');k=E*b*t**3/(4*L**3);delta=FN/k;stress=6*FN*L/(b*t*t);force=FN*D('.4')
assert abs(float(delta)-(.625/(185000*1.5*.1**3/(4*2**3))))<1e-12 and force==D('.25')
scenarios=[]
for ee,bb,tt,ll,dd,mu in itertools.product([E*D('.95'),E*D('1.05')],[b-D('.05'),b+D('.05')],[t-D('.005'),t+D('.005')],[L-D('.05'),L+D('.05')],[delta-D('.02'),delta+D('.02')],[D('.2'),D('.8')]):
 kk=ee*bb*tt**3/(4*ll**3);nn=kk*dd;scenarios.append((float(mu*nn),float(6*nn*ll/(bb*tt**2))))
force_range=[min(x[0]for x in scenarios),max(x[0]for x in scenarios)]
assert force_range[0]<.420705/3 and force_range[1]>.25
report={'status':'SLIDING_CLUTCH_GEOMETRY_AND_ASSUMPTION_SCREEN_NOT_CALIBRATED_FORCE_LIMIT','native_checks':len(rows),'results':rows,'unexpected_material_intersections':0,'planned_normal_contact_planes_Z_mm':[7.8,7.9],'input_continuous_stroke_X_mm':[30.5,39.5],'output_continuous_stroke_X_mm':[34,34+float(travel)],'input_sweep_conservative_root_block_filled':True,'independent_full_input_output_sweeps_have_only_normal_plane_contacts':True,'minimum_shoe_end_margin_mm':float(min(shoe_left,shoe_right)),'continuous_non_distal_prefix_inverse_Y_max_mm':maxy,'original_carrier_min_Y_mm':24.05,'parent_follower_and_cam_port_geometry_unchanged':True,'spring_point_load_screen':{'E_approx_MPa':float(E),'b_mm':float(b),'t_mm':float(t),'L_mm':float(L),'k_N_per_mm':float(k),'preload_delta_mm':float(delta),'normal_force_nominal_N':float(FN),'root_stress_nominal_MPa':float(stress),'project_Kt':2,'root_stress_with_project_Kt_MPa':float(2*stress),'catalog_C2050_proof_strength_nominal_MPa':1975,'catalog_value_not_a_guaranteed_part_minimum':True,'mu_top_assumed':.2,'mu_bottom_assumed':.2,'nominal_sliding_target_N':float(force)},'project_sensitivity_corner_scenarios':len(scenarios),'project_sensitivity_slip_force_N':force_range,'min_rigid_gravity_input_hold_N_without_FPC_loss':.420705/3,'sensitivity_fails_both_hold_and_force_target':True,'friction_material_and_wear_profile_selected':False,'root_shim_retainer_and_frame_process_qualified':False,'force_limiter_CAD_candidate_present':True,'force_limit_physically_qualified':False,'OEM_slider_attachment_measured':False,'unpowered_hold_verified':False,'fatigue_or_lifetime_verified':False,'pinch_safety_qualified':False,'full354_body_fit':False,'firmware_changed':False,'goal_complete':False,'parts':{n:{'bounds_mm':m.bounds.tolist(),'volume_mm3':float(m.volume),'watertight':bool(m.is_watertight)}for n,m in meshes.items()},'source_sha256':initial}
assert all(sha(R/f)==h for f,h in initial.items());(O/'check.json').write_text(json.dumps(report,indent=2)+'\n');print('DONE',len(rows),'native checks; slip force scenario range',force_range,flush=True)
