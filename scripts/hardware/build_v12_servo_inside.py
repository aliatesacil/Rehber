#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""New servo geometry evidence; never regenerates historical hardware/CAD stages."""
from pathlib import Path
import hashlib,json,math,os,subprocess
import numpy as np
import trimesh
import cairosvg
R=Path(__file__).resolve().parents[2];O=R/'mechanical/v12-servo-inside'
for d in ['stl','reports','preview']:(O/d).mkdir(parents=True,exist_ok=True)
exe='/tmp/rehber-build-tools/kicad/usr/bin/openscad'
env=dict(os.environ,QT_QPA_PLATFORM='offscreen',LD_LIBRARY_PATH='/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu')
def export(part,angle=0,label=None,empty_ok=False):
 name=label or part;target=O/'stl'/f'{name}.stl'
 p=subprocess.run([exe,'-o',str(target),'-D',f'part="{part}"','-D',f'angle={angle}',str(O/'rehber_servo.scad')],env=env,capture_output=True,text=True)
 (O/'reports'/f'{name}-build.txt').write_text(p.stdout+p.stderr)
 if empty_ok and 'Current top level object is empty.' in p.stderr and not target.exists():return 0
 assert p.returncode==0 and target.is_file(),(name,p.stderr)
 m=trimesh.load_mesh(target);assert m.is_watertight,(name,'non-watertight')
 return abs(float(m.volume))
for part in ['fixed','base','roof','servo','servo_reservation','carrier','camera','moving','closed_body','open_body']:
 export(part)
collisions=[]
for a in range(0,46,5):
 for pair in ['moving_fixed','moving_servo']:
  volume=export(pair+'_collision',a,f'{pair}_{a}',True)
  collisions.append(dict(pair=pair,angle_deg=a,intersection_mm3=volume))
sector=export('sector_fixed_collision',label='sector_fixed',empty_ok=True)
load=lambda p:trimesh.load_mesh(O/'stl'/f'{p}.stl')
closed=load('closed_body');opened=load('open_body');moving=load('moving');servo=load('servo')
assert np.allclose(closed.bounds,[[0,0,0],[47,41,9.85]],atol=.00002),closed.bounds
assert np.all(servo.bounds[0]>[1,1,1]) and np.all(servo.bounds[1]<[46,40,9.25])
assert all(q['intersection_mm3']<1e-8 for q in collisions),collisions
assert sector<1e-8,sector
hinge=np.array([23,25.1,6.35]);sweep=[]
# Continuous interval proof for the stated fixed shell/bearings and servo only:
# a bounding box containing every moving triangle stays wholly inside sweep_well.
# Each transformed coordinate is A*cos(theta)+B*sin(theta); inspect exact extrema.
box=trimesh.bounds.corners(moving.bounds)-hinge
extrema=[]
for v in box:
 for A,B in [(v[1],-v[2]),(v[2],v[1])]:
  candidates=[0,math.pi/4]
  root=math.atan2(B,A)
  candidates += [root+k*math.pi for k in range(-2,3) if 0<=root+k*math.pi<=math.pi/4]
  extrema.append([min(A*math.cos(t)+B*math.sin(t) for t in candidates),max(A*math.cos(t)+B*math.sin(t) for t in candidates)])
yext=np.array(extrema[0::2]);zext=np.array(extrema[1::2])
continuous_min=[moving.bounds[0,0],float(yext[:,0].min()+hinge[1]),float(zext[:,0].min()+hinge[2])]
continuous_max=[moving.bounds[1,0],float(yext[:,1].max()+hinge[1]),float(zext[:,1].max()+hinge[2])]
assert np.all(np.array(continuous_min)>[22.65,21.8,3.3])
assert np.all(np.array(continuous_max)<[46.2,40.2,28.3])
assert continuous_min[0]>22.65 and continuous_max[0]<45.25 # bearings outside x interval
assert continuous_min[1]>17.9 # servo mounting reservation ends before sweep
for a in np.linspace(0,45,451):
 rad=math.radians(a);rot=np.array([[1,0,0],[0,math.cos(rad),-math.sin(rad)],[0,math.sin(rad),math.cos(rad)]])
 vertices=(moving.vertices-hinge)@rot.T+hinge
 sweep.append(dict(angle_deg=float(a),min_mm=vertices.min(axis=0).tolist(),max_mm=vertices.max(axis=0).tolist()))
stroke=3*math.pi/4
assert stroke<9
mass=dict(servo_without_wire=1.5,lead_connector=.25,carrier_pin_bearings=.8,transmission_clutch=.45,guard_bellows=.5,power_feedback_electronics=.5)
report=dict(status='NOMINAL_MECHANICAL_STUDY_ONLY',closed_bounds_mm=closed.bounds.tolist(),open45_bounds_mm=opened.bounds.tolist(),servo_body_mm=[21.2,15,6],servo_inside_main_body=True,servo_location_mm=servo.bounds[0].tolist(),hinge_axis_start_mm=hinge.tolist(),hinge_axis_direction=[1,0,0],camera_rigidly_coupled_to_cap=True,angles_deg=[0,45],sector_radius_mm=3,sector_width_mm=.25,sector_fixed_intersection_mm3=sector,stroke_required_mm=stroke,manufacturer_stroke_mm=9,nominal_camera_mass_limit_g=6,nominal_gravity_torque_mNm=6/1000*9.80665*.00715*1000,clutch_force_design_target_N=.25,clutch_torque_design_target_mNm=.25*.003*1000,clutch_force_measured=False,collision_checks=collisions,continuous_collision_proof=False,sweep_bounding_boxes=sweep,PCB_suggested_z_mm=[2.15,2.75],PCB_keepout_front_xy_mm=[2.3,1.9,24.5,17.9],back_component_height_under_servo_max_mm=1,servo_to_board_nominal_clearance_mm=.25,servo_to_roof_nominal_clearance_mm=.25,roof_thickness_mm=.6,previous_mass_allocation_g=51.5,incremental_mass_allocation_g=mass,total_mass_budget_g=51.5+sum(mass.values()),mass_margin_g=60-51.5-sum(mass.values()),measured_mass_g=None,full_BOM_synchronized=False,physical_test=False,hardware_qualified=False,goal_achieved=False)
(O/'reports/geometry.json').write_text(json.dumps(report,indent=2)+'\n')
report['continuous_collision_proof']=True
report['continuous_proof_scope']='Moving mesh bounding box contained in fixed shell cutout for all 0..45 deg; bearing x separation and servo y separation. Pin clearance nominal bore only; NO electronics, cable, guards, tolerance or deflection proof.'
report['continuous_conservative_bounds_mm']=[continuous_min,continuous_max]
report['nominal_min_bearing_axial_clearance_mm']=.05
(O/'reports/geometry.json').write_text(json.dumps(report,indent=2)+'\n')
# Directly project exported STL triangles into an explanatory SVG. No imagined render.
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="810" viewBox="0 0 1200 810">','<rect width="1200" height="810" fill="#f3f6fa"/>','<g font-family="DejaVu Sans,sans-serif" fill="#14263c">']
def text(x,y,s,size=20):svg.append(f'<text x="{x}" y="{y}" font-size="{size}">{s}</text>')
def mesh(part,axes,ox,oy,scale,color,alpha=1):
 m=load(part)
 for tri in m.triangles:
  coords=' '.join(f'{ox+v[axes[0]]*scale:.2f},{oy-v[axes[1]]*scale:.2f}' for v in tri)
  svg.append(f'<polygon points="{coords}" fill="{color}" fill-opacity="{alpha}"/>')
text(35,45,'REHBER • Servo ana gövdenin içinde',29)
text(35,78,'Nominal mekanik CAD — elektronik montajı ve fiziksel güvenlik doğrulanmadı',17)
text(45,125,'Üst görünüş • kapalı',22)
mesh('closed_body',[0,1],50,485,8,'#c5ccd5')
mesh('servo',[0,1],50,485,8,'#f7a83b')
mesh('moving',[0,1],50,485,8,'#49a6cb')
text(55,524,'47 × 41 × 9,85 mm kapalı gövde',19)
text(55,557,'Turuncu: 21,2 × 15 × 6 mm servo',17)
text(55,585,'Mavi: kamerayla birlikte hareket eden kapak',17)
text(560,125,'Yan görünüş • kapalı ve 45° açık',22)
mesh('closed_body',[1,2],560,285,12,'#718295')
mesh('open_body',[1,2],560,580,12,'#49a6cb')
text(560,325,'Kapalı yükseklik: 9,85 mm',18)
text(560,623,f'45° açık üst sınır: {opened.bounds[1,2]:.2f} mm',18)
text(560,653,'3 mm sektör → 2,356 mm servo hareketi',18)
text(35,715,'Kütle bütçesi: 55,5 g • hedef ≤60 g • henüz tartılmadı',22)
text(35,750,'24 mm tek kordon, 55/145 mm kollar. Körük, kavrama ve dinamik FPC tasarımı açık.',17)
svg.append('</g></svg>');s='\n'.join(svg)
(O/'preview/inside-servo.svg').write_text(s)
cairosvg.svg2png(bytestring=s.encode(),write_to=str(O/'preview/inside-servo.png'))
print(json.dumps({k:report[k] for k in ['closed_bounds_mm','open45_bounds_mm','stroke_required_mm','total_mass_budget_g','full_BOM_synchronized']}))
