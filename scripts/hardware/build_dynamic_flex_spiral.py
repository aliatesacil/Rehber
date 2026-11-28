import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Constant neutral-curve length candidate; no copper stack or leads qualified."""
from pathlib import Path
import math,json,hashlib
import numpy as np,trimesh
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/dynamic-flex-spiral';M=R/'mechanical/v23-dynamic-flex';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert not(O/'review-manifest.json').exists(),'Frozen stage: create a new revision'
ri,ro=1.5,2.7;delta=ro-ri;width=6.5;thickness=.1
q,w=np.polynomial.legendre.leggauss(256);q=(q+1)/2;w=w/2
# Inner end rotates; outer end is fixed at bottom of the hinge. Both ends
# have dr/dt=0, so their azimuthal tangent orientation matches the anchors.
base=-math.pi/2-math.pi/8

def curve(t,a,c):
 T=2*math.pi+math.pi/8-math.radians(a);phi=base+math.radians(a)+T*t
 r=ri+delta*(3*t*t-2*t**3)+c*np.sin(math.pi*t)**2
 dr=6*delta*t*(1-t)+c*math.pi*np.sin(2*math.pi*t)
 ddr=6*delta*(1-2*t)+2*c*math.pi**2*np.cos(2*math.pi*t)
 return T,phi,r,dr,ddr

def length(a,c):
 T,_,r,dr,_=curve(q,a,c);return float(np.dot(w,np.hypot(dr,r*T)))
L=length(22.5,0);bracket=.2734;monotone_c_bound=18*delta/(8*math.pi**2)
assert bracket<monotone_c_bound
# For fixed c, length increases strictly with T. Endpoint signs therefore
# bracket a continuous-length solution for every angle in the interval.
assert length(0,-bracket)<L and length(45,bracket)>L

def solve(a):
 lo,hi=-bracket,bracket
 for _ in range(55):
  c=(lo+hi)/2
  if length(a,c)<L:lo=c
  else:hi=c
 return (lo+hi)/2
rows=[];poses=[0,11.25,22.5,33.75,45];meshes=[]
for a in sorted(set(np.linspace(0,45,91))|set(poses)):
 c=solve(float(a));T,phi,r,dr,ddr=curve(np.linspace(0,1,8193),float(a),c)
 v=np.hypot(dr,r*T);k=np.abs(T*(r*r*T*T+2*dr*dr-r*ddr))/v**3
 assert r.min()>=ri-1e-10 and r.max()<=ro+1e-10 and dr.min()>-1e-10
 assert abs(length(float(a),c)-L)<1e-10
 rows.append({'angle_deg':float(a),'shape_coefficient_mm':c,'neutral_length_mm':length(float(a),c),'sampled_min_curvature_radius_mm':float(1/k.max())})
 if float(a)not in poses:continue
 # Material stations are equal arclength, not equal parametric t.
 t0=np.linspace(0,1,8193);s=np.concatenate([[0],np.cumsum((v[:-1]+v[1:])*.5/8192)]);s*=L/s[-1];t=np.interp(np.linspace(0,L,1025),s,t0)
 T,phi,r,dr,_=curve(t,float(a),c);y=25.1+r*np.cos(phi);z=6.35+r*np.sin(phi)
 dy=dr*np.cos(phi)-r*T*np.sin(phi);dz=dr*np.sin(phi)+r*T*np.cos(phi);v=np.hypot(dy,dz);ny=-dz/v;nz=dy/v
 vertices=[]
 for yy,zz,nnY,nnZ in zip(y,z,ny,nz):
  for x,side in [(25.2,-1),(31.7,-1),(31.7,1),(25.2,1)]:vertices.append([x,yy+side*thickness*.5*nnY,zz+side*thickness*.5*nnZ])
 faces=[]
 for i in range(len(t)-1):
  for j in range(4):
   a0=4*i+j;b0=4*i+(j+1)%4;c0=b0+4;d0=a0+4;faces.extend([[a0,b0,c0],[a0,c0,d0]])
 faces.extend([[0,2,1],[0,3,2]]);n=4*(len(t)-1);faces.extend([[n,n+1,n+2],[n,n+2,n+3]])
 mesh=trimesh.Trimesh(vertices=vertices,faces=faces,process=True);assert mesh.is_watertight and mesh.is_winding_consistent
 if mesh.volume<0:mesh.invert()
 assert mesh.volume>0
 tag=str(float(a)).replace('.','p');dest=M/'stl'/('flex_'+tag+'.stl');mesh.export(dest)
 chord=float(np.linalg.norm(np.diff(np.stack([y,z],axis=1),axis=0),axis=1).sum());assert 0<=L-chord<.0002
 meshes.append({'angle_deg':float(a),'path':str(dest.relative_to(R)),'SHA256':sha(dest),'bounds_mm':mesh.bounds.tolist(),'volume_mm3':float(mesh.volume),'neutral_polygon_length_mm':chord,'polygon_length_shortfall_mm':L-chord})
report={'status':'CONSTANT_LENGTH_C1_SPIRAL_DYNAMIC_SECTION_CANDIDATE','neutral_length_mm':L,'inner_outer_radius_mm':[ri,ro],'strip_width_mm':width,'project_thickness_mm':thickness,'strip_X_interval_mm':[25.2,31.7],'hinge_YZ_mm':[25.1,6.35],'sampled_angles':len(rows),'analytic_existence_bracket_all_0_to45':True,'shape_coefficient_bracket_mm':[-bracket,bracket],'analytic_monotonic_radius_c_bound_mm':monotone_c_bound,'end_tangents_match_fixed_outer_and_rotating_inner_anchors':True,'thickness_stack_copper_neutral_axis_and_fatigue_qualified':False,'includes_camera_leads_fanout_tail_connector_strain_relief':False,'complete_dynamic_FPC_selected':False,'area_credit_applied_mm2':0,'rows':rows,'meshes':meshes,'physical_test':False,'goal_complete':False,'source_sha256':{str(Path(__file__).relative_to(R)):sha(Path(__file__))}}
assert len(meshes)==5 and len(rows)==93
(O/'screen.json').write_text(json.dumps(report,indent=2)+'\n');print('L=',L,'mm;',len(meshes),'closedmeshes;',len(rows),'neutralcurvechecks;minimumsampledbendR=',min(r['sampled_min_curvature_radius_mm']for r in rows))
