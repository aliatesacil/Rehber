import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import json,math,hashlib
import numpy as np,trimesh
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/camera-carrier-deck';M=R/'mechanical/v37-camera-carrier-deck';O.mkdir(exist_ok=True);(M/'stl').mkdir(parents=True,exist_ok=True);assert not(O/'review-manifest.json').exists()
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();source=R/'hardware/v10/research/camera-microcoax-study/study.json';old=json.loads(source.read_text());coax_count=old['coax_count'];assert coax_count==28
# A new envelope uses the old hinge axis and phase; endpoints/leads are not joined to these ports.
ri,ro,diameter,pitch=2.2,3.0,.24,.24;width=coax_count*pitch;phase=math.radians(247.5)
q,w=np.polynomial.legendre.leggauss(256);q=(q+1)/2;w=w/2
def curve(t,a,c):
 T=2*math.pi+math.pi/8-math.radians(a);phi=-math.pi/2-math.pi/8+math.radians(a)+T*t+phase
 r=ri+(ro-ri)*(3*t*t-2*t**3)+c*np.sin(math.pi*t)**2
 dr=6*(ro-ri)*t*(1-t)+c*math.pi*np.sin(2*math.pi*t)
 ddr=6*(ro-ri)*(1-2*t)+2*c*math.pi**2*np.cos(2*math.pi*t)
 return T,phi,r,dr,ddr
def length(a,c):
 T,_,r,dr,_=curve(q,a,c);return float(np.dot(w,np.hypot(dr,r*T)))
L=length(22.5,0);rows=[];meshes=[];poses=[0.,11.25,22.5,33.75,45.]
for angle in sorted(set(np.linspace(0,45,91))|set(poses)):
 lo,hi=-.38,.38;assert length(angle,lo)<L<length(angle,hi)
 for _ in range(55):
  coeff=(lo+hi)/2
  if length(angle,coeff)<L:lo=coeff
  else:hi=coeff
 coeff=(lo+hi)/2;t0=np.linspace(0,1,8193);T,phi,r,dr,ddr=curve(t0,angle,coeff)
 v=np.hypot(dr,r*T);k=np.abs(T*(r*r*T*T+2*dr*dr-r*ddr))/v**3
 inner=float(1/k.max())-diameter/2
 assert inner>=2. and r.min()>2.0
 assert abs(length(angle,coeff)-L)<1e-9
 rows.append({'angle_deg':float(angle),'shape_coefficient_mm':coeff,'neutral_length_mm':length(angle,coeff),'sampled_inner_surface_bend_radius_mm':inner})
 # Endpoint radii are not bounding radii: smooth radial bulge is allowed.
 # Check the only nonlocal branch-nearness window around one full revolution.
 # Outside +/-0.20rad, radial lower bound2mm implies chord >0.399mm.
 seam_min=None
 if T>2*math.pi-.20:
  t1=np.linspace(0,1-(2*math.pi-.20)/T,1025)[:,None];offset=np.linspace(-.20,.20,201)[None,:];t2=t1+(2*math.pi+offset)/T;valid=(t2>=0)&(t2<=1)
  p1=curve(t1,float(angle),coeff);p2=curve(t2,float(angle),coeff);distance=np.sqrt(p1[2]**2+p2[2]**2-2*p1[2]*p2[2]*np.cos(p2[1]-p1[1]));seam_min=float(np.min(distance[valid]));assert seam_min>=diameter+.10
 rows[-1].update({'sampled_neutral_radial_min_mm':float(r.min()),'sampled_neutral_radial_max_mm':float(r.max()),'sampled_nonlocal_branch_center_distance_mm':seam_min,'radial_derivative_may_change_sign_NOT_a_monotone_spiral':True})
 if angle not in poses:continue
 arc=np.concatenate([[0],np.cumsum((v[:-1]+v[1:])*.5/8192)]);arc*=L/arc[-1]
 t=np.interp(np.linspace(0,L,1025),arc,t0);T,phi,r,dr,_=curve(t,angle,coeff)
 y=25.1+r*np.cos(phi);z=6.35+r*np.sin(phi);dy=dr*np.cos(phi)-r*T*np.sin(phi);dz=dr*np.sin(phi)+r*T*np.cos(phi);speed=np.hypot(dy,dz)
 vertices=[]
 for yy,zz,ny,nz in zip(y,z,-dz/speed,dy/speed):
  for x,side in [(32.01-width/2,-1),(32.01+width/2,-1),(32.01+width/2,1),(32.01-width/2,1)]:vertices.append([x,yy+side*diameter/2*ny,zz+side*diameter/2*nz])
 faces=[]
 for j in range(len(t)-1):
  for k in range(4):a=4*j+k;b=4*j+(k+1)%4;faces.extend([[a,b,b+4],[a,b+4,a+4]])
 faces.extend([[0,2,1],[0,3,2]]);n=4*(len(t)-1);faces.extend([[n,n+1,n+2],[n,n+2,n+3]])
 mesh=trimesh.Trimesh(vertices=vertices,faces=faces,process=True)
 if mesh.volume<0:mesh.invert()
 assert mesh.is_watertight and mesh.is_winding_consistent
 path=M/'stl'/('coil_'+str(float(angle)).replace('.','p')+'.stl');mesh.export(path)
 if angle==0:assert mesh.bounds[0,2]>=0 and mesh.bounds[1,2]<=9.85
 meshes.append({'angle_deg':float(angle),'path':str(path.relative_to(R)),'SHA256':sha(path),'bounds_mm':mesh.bounds.tolist()})
report={'status':'SMALLER_CARRIER_MICROCOAX_DYNAMIC_ONLY_NOT_ASSEMBLY_LIFE_CERTIFICATE','candidate_wire':old['candidate_wire'],'reference_URL':old['reference_URL'],'vendor_R2mm_single_wire_test_NOT_this_assembly':True,'coax_count':coax_count,'project_wire_OD_mm':diameter,'endpoint_neutral_radii_NOT_bounds_mm':[ri,ro],'outer_surface_radial_upper_bound_mm':max(row['sampled_neutral_radial_max_mm']for row in rows)+diameter/2,'minimum_sampled_nonlocal_branch_surface_gap_mm':min(row['sampled_nonlocal_branch_center_distance_mm']for row in rows if row['sampled_nonlocal_branch_center_distance_mm']is not None)-diameter,'nonlocal_window_chord_lower_bound_mm':4*math.sin(.1),'self_gap_is_sampled_NOT_continuous_certificate':True,'dynamic_neutral_length_mm':L,'remaining_40mm_design_budget_mm':40-L,'functional_pin_map_and_power_budget_inherited_NOT_connected_or_source_qualified':True,'sampled_angles':len(rows),'minimum_sampled_inner_radius_mm':min(r['sampled_inner_surface_bend_radius_mm']for r in rows),'rows':rows,'meshes':meshes,'source_sha256':{str(f.relative_to(R)):sha(f)for f in [Path(__file__),source]},'physical_test':False,'goal_complete':False}
(O/'coil-profile.json').write_text(json.dumps(report,indent=2)+'\n');print({k:report[k]for k in ['sampled_angles','minimum_sampled_inner_radius_mm','dynamic_neutral_length_mm']})
