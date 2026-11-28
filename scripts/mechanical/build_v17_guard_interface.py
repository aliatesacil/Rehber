import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Make a complete four-sided loft boot study; explicitly retain failed contacts.
Film triangles are extruded0.1mm NORMAL to their surface. Creases/elasticity unqualified.
No elastic/fatigue/safety/material-production claim; sources remain frozen.
"""
from pathlib import Path
import json,math,hashlib,os,subprocess
import numpy as np,trimesh
R=Path(__file__).resolve().parents[2];M=R/'mechanical/v17-guard-interface';O=R/'hardware/v10/research/servo-guard-interface';P=R/'mechanical/v16-servo-spec';S=M/'rehber_guard_interface.scad'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
# Fixed contour sits IN the opening; flange/fastener not yet modeled.
# Front is lowered0.35mm to prevent front membrane crossing carrier at45deg.
# Hybrid seam:front at cameraTOP; sides/rear descend to underside.
# Sphere radius0.05mm; moving seam placed0.05mm outside/under rigid carrier.
A=np.array([[22.85,22,9.3],[46,22,9.3],[46,22.7,9.325],[46,22.7,9.325],[46,40,9.75],[22.85,40,9.75],[22.85,22.7,9.325],[22.85,22.7,9.325]])
B=np.array([[22.95,25.05,9.8],[45.25,25.05,9.8],[45.25,25.8,9.8],[45.25,25.8,3.6],[45.25,39.45,3.6],[22.95,39.45,3.6],[22.95,25.8,3.6],[22.95,25.8,9.8]])
offset=np.array([[-.1,-.1,0],[.1,-.1,0],[.1,.1,0],[-.1,.1,0]])
faces=[]
for i in range(4):
 j=(i+1)%4
 # solid ring:outerwall,innerwall,A-end,B-end
 for quad in [(i,j,4+j,4+i),(8+j,8+i,12+i,12+j),(i,8+i,8+j,j),(4+j,12+j,12+i,4+i)]:
  faces += [[quad[0],quad[1],quad[2]],[quad[0],quad[2],quad[3]]]
scad='''// Four-side membrane/interface feasibility STUDY; unqualified, not safe product.
use <../v16-servo-spec/rehber_servo_spec.scad>
part="assembly";angle=0;$fn=48;
'''
scad+='A='+json.dumps(A.tolist())+';B='+json.dumps(B.tolist())+';off='+json.dumps(offset.tolist())+';\n'
scad+='''function rot(v,a)=[v[0],25.1+(v[1]-25.1)*cos(a)-(v[2]-6.35)*sin(a),6.35+(v[1]-25.1)*sin(a)+(v[2]-6.35)*cos(a)];
function plus(a,b)=[for(i=[0:2])a[i]+b[i]];
function points(a)=concat([for(i=[0:3])plus(A[i],off[i])],[for(i=[0:3])rot(plus(B[i],off[i]),a)],A,[for(v=B)rot(v,a)]);
'''
scad+='faces='+json.dumps(faces)+';\n'
scad+="""
function sub(a,b)=[for(i=[0:2])a[i]-b[i]];
function normal(a,b,c)=let(n=cross(sub(b,a),sub(c,a)))n/norm(n);
// Rounded-edge triangle sheet allocation. Sphere facets approximate0.1mm skin.
// Shared rounded edge has positive overlap so panes do not merely touch at a line.
module film_triangle(a,b,c){hull(){for(v=[a,b,c])translate(v)sphere(r=.05,$fn=16);}}
module pane(i){j=(i+1)%len(A);a=A[i];b=A[j];c=rot(B[j],angle);d=rot(B[i],angle);film_triangle(a,b,c);film_triangle(a,c,d);}
module guard(){union(){for(i=[0:len(A)-1])pane(i);}}
"""
scad+='''if(part=="guard")guard();
if(part=="guard_fixed")intersection(){guard();fixed();}
if(part=="guard_moving")intersection(){guard();pose(angle)moving();}
if(part=="guard_servo")intersection(){guard();servo_reservation();}
if(part=="guard_BAT")intersection(){guard();battery();}
if(part=="guard_pin")intersection(){guard();pin();}
if(part=="guard_keepers")intersection(){guard();union(){keeper_left();keeper_right();}}
if(part=="guard_sector")intersection(){guard();sector_reservation();}
if(part=="front_moving")intersection(){pane(0);pose(angle)moving();}
if(part=="rear_moving")intersection(){pane(4);pose(angle)moving();}
if(part=="front_fixed")intersection(){pane(0);fixed();}
if(part=="rear_fixed")intersection(){pane(4);fixed();}
if(part=="assembly"){color([.4,.5,.6,.2])fixed();color([.2,.5,.8])pose(angle)moving();color([1,.4,.2,.5])guard();}
'''
S.write_text(scad)
env=dict(os.environ,QT_QPA_PLATFORM='offscreen',LD_LIBRARY_PATH='/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu')
rows=[];meshes=[]
for angle in range(0,46,5):
 for part in ['guard','guard_fixed','guard_moving','guard_servo','guard_BAT','guard_pin','guard_keepers','guard_sector','front_moving','rear_moving','front_fixed','rear_fixed']:
  name=part+'_'+str(angle);dest=M/'stl'/(name+'.stl');assert not dest.exists(),dest
  p=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/openscad','-o',str(dest),'-D',f'part="{part}"','-D',f'angle={angle}',str(S)],env=env,capture_output=True,text=True)
  log=M/'reports'/(name+'-build.txt');log.write_text(p.stdout+p.stderr)
  if 'ERROR:' in p.stderr:
   row=dict(part=part,angle_deg=angle,status='BOOLEAN_GEOMETRY_UNRESOLVED',returncode=p.returncode,volume_mm3=None)
  elif p.returncode==1 and 'Current top level object is empty.'in p.stderr:
   assert not dest.exists();row=dict(part=part,angle_deg=angle,status='EMPTY_POSITIVE_VOLUME',volume_mm3=0)
  else:
   assert p.returncode==0 and dest.exists(),(name,p.stderr[-1000:]);m=trimesh.load_mesh(dest)
   row=dict(part=part,angle_deg=angle,status='MESH_EXPORTED',volume_mm3=float(m.volume),bounds_mm=None if m.bounds is None else m.bounds.tolist(),watertight=m.is_watertight)
   if part=='guard':assert m.is_watertight and m.volume>0;meshes.append(row)
   else:row['status']='ZERO_DEPTH_CONTACT_REPRESENTATION' if abs(m.volume)<1e-8 else 'CONTACT_REQUIRES_REDESIGN'
  rows.append(row)
 # Authoritative geometry progression, no hidden reinterpretation as all-clear.
 print(angle,'degrees checked',flush=True)
# Thin loft volume varies with pose: it is geometric interpolation, not physically
# incompressible deformation or FE. Its modeled volume is NOT actual moving mass.
fail=[q for q in rows if q['status']=='CONTACT_REQUIRES_REDESIGN']
continuous=[]
for angle in np.linspace(0,45,1001):
 t=math.radians(float(angle));c,s=math.cos(t),math.sin(t)
 # Plane-separation:camera rigid box is inside carrier-front/rear and ABOVE
 # carrier-bottom plane. Either outward side OR belowbottom suffices.
 for side,dy in [('front',0),('rear',14.3)]:
  a=A[0 if side=='front'else 4];D=a-np.array([23,25.1,6.35])
  outer=(1 if side=='rear'else -1)*(D[1]*c+D[2]*s-dy)
  below=-( -D[1]*s+D[2]*c+2.7 )
  continuous.append(dict(angle_deg=float(angle),side=side,separation=max(outer,below)))
assert min(q['separation']for q in continuous)>0
# Geometry-limited point-to-point span changes, not strain/stress/force proof.
spans=[]
for angle in np.linspace(0,45,181):
 t=math.radians(float(angle));c,s=math.cos(t),math.sin(t);r=B.copy();dy=B[:,1]-25.1;dz=B[:,2]-6.35;r[:,1]=25.1+dy*c-dz*s;r[:,2]=6.35+dy*s+dz*c
 spans.append(dict(angle_deg=float(angle),corner_lengths_mm=np.linalg.norm(r-A,axis=1).tolist()))
base=np.array(spans[0]['corner_lengths_mm']);maxima=np.max([q['corner_lengths_mm']for q in spans],axis=0)
files=[Path(__file__),S,P/'rehber_servo_spec.scad',P/'reports/servo-height-geometry.json']+[f for f in M.rglob('*')if f.is_file()]
d=dict(status='FOUR_SIDED_GUARD_INTERFACE_STUDY_INCOMPLETE_CONTACTS_RETAINED',previous_goal_turn_classification='Progress: v16 conservative-height CAD,333Hz realdriver firmware,2374mocked tests,67macro checks and reviewed packages completed;originalgoal unfinished.',fixed_seam_corner_mm=A.tolist(),moving_bottom_seam_corner_mm=B.tolist(),rounded_triangle_skin_nominal_thickness_mm=.1,sphere_facet_count=16,facet_approximation_not_exact_uniform_thickness=True,continuous_crease_uniform_thickness_proven=False,old_radial_loft_attempts_failed_signed_volume_inversion_near35degrees=True,all_four_sides_and_two_corner_transition_fans_modeled=True,hybrid_front_upper_other_sides_underbody_attachment=True,fastener_bond_land_corner_rounds_folds_self_contact_or_FEM_not_modeled=True,pose_sweep_results=rows,contact_count=len(fail),contacts=fail,full_guard_feasible=False,continuous_front_rear_rigid_carrier_separation_samples=len(continuous),minimum_separating_plane_margin_mm=min(q['separation']for q in continuous),continuous_plane_test_numerical_sampling_not_interval_proof=True,plane_test_centerline_only_not_pinboss_or_full_skin_collision=True,corner_span_samples=spans,maximum_corner_span_mm=maxima.tolist(),maximum_corner_extension_ratio_to_closed=(maxima/base-1).tolist(),span_ratio_is_not_actual_material_strain_or_stress=True,mass_conservation_not_modeled=True,guard_nominal_CAD_volumes_mm3=[q['volume_mm3']for q in meshes],material_source='https://www.smooth-on.com/products/ecoflex-00-10/',candidate_Ecoflex00_10_typical_density_g_cm3=1.04,candidate_100percent_modulus_psi=8,secant100percent_modulus_not_Young_modulus_or_low_strain_force_bound=True,material_tensile_elongation_not_guard_fatigue_tear_skin_bond_qualification=True,actual_guard_mass_g=None,whole_device_budget_not_revised_from_deforming_mesh=True,whole_device_last_budget_g=57.2,force_margin_before_guard_FPC_losses_mNm=.75-.420705285,guard_and_FPC_resistance_torque_not_measured=True,full310_board_or_actual_servo_linkage_unresolved=True,physical_test=False,goal_complete=False,source_sha256={str(f.relative_to(R)):sha(f)for f in sorted(set(files))})
(O/'guard-interface-check.json').write_text(json.dumps(d,indent=2)+'\n');print('Contactcount',len(fail),'remaining;fullguardnotqualified.',flush=True)
