import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import json,hashlib,math,os,subprocess
from concurrent.futures import ThreadPoolExecutor
import trimesh,numpy as np
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/under-battery-health';M=R/'mechanical/v25-health-under-battery';M.mkdir(exist_ok=True);assert not(O/'review-manifest.json').exists(),'Frozen stage';sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();native=json.loads((O/'native-check.json').read_text());rows=[]
known={'U1501':(.65,'MAX86141package0.50+project0.15','sensor-footprints'),'U1502':(.84,'MAX32664package0.69+project0.15','sensor-footprints'),'U1561':(.85,'STLGAmax0.70+project0.15','motion-footprint'),'D1551':(.85,'SFH7016max0.70+project0.15','optical-parts'),'D1552':(.68,'VEMD8080max0.53+project0.15','optical-parts'),'D1553':(.68,'VEMD8080max0.53+project0.15','optical-parts'),'Y1501':(.65,'NX1610SEmax0.50+project0.15','crystal')}
deps={Path(__file__),O/'native-check.json'}
for q in native['native_rectangles']:
 ref=q['ref'];height,basis,review=known.get(ref,(.25 if ref=='J1902' else .4 if ref.startswith('R') else .8 if ref.startswith('C') else .85,'UNQUALIFIED project height reservation;not supplier maximum',None))
 if review:
  f=R/'hardware/v10/research/wrist-vitals'/review/'source-review.json';deps.add(f)
 rows.append({'ref':ref,'mounted_height_reservation_mm':height,'basis':basis,'supplier_max_plus_unqualified_solder_only':review is not None,'height_fab_or_physical_qualified':False})
min_bottom=1.27-.03;max_top=1.27+.03+.30+.03;floor_top_max=.20+.01+.07+.01;lowest=min(min_bottom-q['mounted_height_reservation_mm'] for q in rows);tray_bottom_min=1.74-.01;battery_bottom_max=1.74+.01+.07+.01;battery_top_with_assumed_extra=battery_bottom_max+7.1+.2
assert math.isclose(lowest-floor_top_max,.10,abs_tol=1e-9);assert tray_bottom_min-max_top>=.1-1e-9;assert 9.25-battery_top_with_assumed_extra>=.1
lines=['// CONDITIONAL reservation CAD, not a qualified or adopted body.', 'use <../v21-slip-clutch/rehber_slip_clutch.scad>', 'use <../v16-servo-spec/rehber_servo_spec.scad>', 'part="assembly";probe=0;$fn=32;', 'module pcb25(){translate([3,4.7,1.27])cube([17,25,.3]);}', 'module bodies25(){']
windows=[]
for q in native['native_rectangles']:
 ref=q['ref'];l,t,r,b=q['rect_mm'];h=next(v['mounted_height_reservation_mm'] for v in rows if v['ref']==ref);lines.append(f'translate([{3+l},{4.7+t},{1.27-h}])cube([{r-l},{b-t},{h}]);')
 if ref in ['D1551','D1552','D1553']:
  w,d=(2.15,1.95) if ref=='D1551' else(5.1,2.8);windows.append({'ref':ref,'center_body_XY_mm':[3+(l+r)/2,4.7+(t+b)/2],'size_mm':[w,d],'not_verified_optical_active_center_or_baffle_design':True})
lines+=['}', 'module aux25(){pcb25();bodies25();}', 'module opening25(){translate([2.4,4.1,-.01])cube([18.2,26.2,1.11]);}', 'module plate_blank25(){translate([1.6,3.3,0])cube([19.8,27.8,.2]);}', 'module optical_tools25(){']
for q in windows:
 x,y=q['center_body_XY_mm'];w,d=q['size_mm'];lines.append(f'translate([{x-w/2},{y-d/2},-.01])cube([{w},{d},.4]);')
lines+=['}', 'module plate25(){difference(){plate_blank25();optical_tools25();}}', 'module dielectric25(){difference(){translate([2.4,4.1,.2])cube([18.2,26.2,.07]);optical_tools25();}}', 'module windows25(){intersection(){plate_blank25();optical_tools25();}}', 'module bond25(){difference(){translate([1.6,3.3,.2])cube([19.8,27.8,.132]);opening25();}}', 'module posts25(){for(x=[3.65,19.35])for(y=[5.35,29.05])translate([x,y,.2])cylinder(r=.45,h=1.07);}', 'module tray25(){translate([1.9,2.9,1.74])cube([19,28,.07]);}', 'module battery25(){translate([1.9,2.9,1.81])cube([19,28,7.1]);}', 'module fixed25(){difference(){fixed21();opening25();translate([1.5,3.2,-.01])cube([20,28,.342]);}plate25();dielectric25();windows25();bond25();posts25();}', 'if(part=="assembly"){color([.4,.5,.6,.25])fixed25();color([.2,.6,.3])aux25();color([.3,.8,.4,.3])battery25();color([.7,.7,.1])tray25();color([.8,.3,.2,.2])servo();}', 'if(part=="section")intersection(){fixed25();translate([0,0,-.1])cube([22,32,2]);}', 'if(part=="probe"&&probe==1)intersection(){aux25();fixed25();}', 'if(part=="probe"&&probe==2)intersection(){aux25();battery25();}', 'if(part=="probe"&&probe==3)intersection(){aux25();servo();}', 'if(part=="probe"&&probe==4)intersection(){battery25();fixed25();}', 'if(part=="probe"&&probe==5)intersection(){aux25();tray25();}']
scad=M/'health_aux.scad';scad.write_text('\n'.join(lines)+'\n');deps.add(scad)
# Recursively retain actual parent geometry source dependencies.
import re
pending=[scad]
while pending:
 f=pending.pop()
 for rel in re.findall(r'(?:use|include)\s*<([^>]+)>',f.read_text())+re.findall(r'import\("([^"\n]+)"',f.read_text()):
  p=(f.parent/rel).resolve();assert p.is_file()
  if p not in deps:deps.add(p);pending.extend([p] if p.suffix=='.scad' else [])
logs=O/'mechanical-probes';logs.mkdir(exist_ok=True);env={**os.environ,'LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu','QT_QPA_PLATFORM':'offscreen'}
def probe(i):
 f=logs/(str(i)+'.stl')
 if f.exists():f.unlink()
 p=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/openscad','-o',str(f),'-D','part="probe"','-D','probe='+str(i),str(scad)],capture_output=True,text=True,env=env,timeout=180);out=p.stdout+p.stderr;(logs/(str(i)+'.log')).write_text(out);assert 'ERROR:' not in out
 if p.returncode==1 and 'Current top level object is empty.' in out:assert not f.exists();volume=0;state='EMPTY_RESERVATION_INTERSECTION';watertight=None
 else:
  assert p.returncode==0 and f.exists(),out;mesh=trimesh.load_mesh(f,process=False);tri=mesh.triangles;volume=abs(float(np.einsum('ij,ij->i',tri[:,0],np.cross(tri[:,1],tri[:,2])).sum()/6));watertight=bool(mesh.is_watertight);state='NONEMPTY_ZERO_VOLUME_CONTACT_NOT_CLEARANCE_PROOF' if volume<1e-6 else 'UNRESOLVED_RESERVATION_OVERLAP'
 seat=False
 if i==1 and volume<1e-6 and f.exists():
  # ASCII STL has six significant digits: at Y29mm each XY coordinate can
  # round by0.00005mm. Radial allowance0.00008mm encloses sqrt(2)*that;
  # this serialization allowance is NOT an assembly tolerance.
  assert all(abs(v[2]-1.27)<=1e-6 and any(math.hypot(v[0]-x,v[1]-y)<=.45008 for x in [3.65,19.35] for y in [5.35,29.05]) for v in mesh.vertices)
  seat=True
 return {'probe':i,'against':{1:'modified_case_plate_dielectric_windows_posts',2:'raised_battery',3:'servo',4:'raised_battery_vs_modified_case',5:'upper_tray'}[i],'status':state,'mesh_watertight':watertight,'zero_volume_mesh_confined_to_four_intended_board_seat_surfaces':seat,'seat_STL_radial_serialization_tolerance_mm':.00008 if seat else None,'nominal_reservation_intersection_mm3':volume,'physical_fit_not_claimed':True}
with ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(probe,range(1,6)))
preview=O/'preview';preview.mkdir(exist_ok=True);im=Image.new('RGB',(1600,1050),'white');d=ImageDraw.Draw(im);font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',19);small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',13);refsfont=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',10)
d.text((35,20),'Skin-side health PCB / nominal 17 x 25 x 0.30 mm / NOT ROUTED',fill='black',font=font)
for q in native['native_rectangles']:
 l,t,r,b=q['rect_mm'];d.rectangle([40+l*29,65+t*29,40+r*29,65+b*29],fill='#e1e9f4' if not q['ref'].startswith('D') else '#f5d59f',outline='#354762');d.text((42+l*29,67+t*29),q['ref'],fill='black',font=refsfont)
for x,y in [(0,0),(15.7,0),(0,23.7),(15.7,23.7)]:d.rectangle([40+x*29,65+y*29,40+(x+1.3)*29,65+(y+1.3)*29],fill='#bbbbbb')
d.rectangle([40,65,533,790],outline='black',width=2)
layers=[('Steel floor',0,.2,'#9ca9b8'),('Dielectric',.2,.27,'#e3be6f'),('Max reserved body',.42,1.27,'#c2d2e4'),('Thin PCB',1.27,1.57,'#41936b'),('Tray',1.74,1.81,'#dfbc7a'),('Cell envelope',1.81,8.91,'#a8d3ac'),('Extra swelling assumption',8.91,9.11,'#e7bcb4'),('Roof',9.25,9.85,'#9ca9b8')]
labels=[]
for label,z,Z,color in layers:
 y0=820-Z*68;y1=820-z*68;d.rectangle([670,y0,1070,y1],fill=color,outline='#555555');labels.append(((y0+y1)/2,label,z,Z))
last=-100
for actual,label,z,Z in sorted(labels):
 y=max(actual-8,last+20);last=y;d.line([1070,actual,1090,y+7],fill='#555555');d.text((1100,y),f'{label}: {z:g}..{Z:g} mm',fill='black',font=small)
d.text((650,35),'Conditional stack, cell moved +0.61 mm in Z',fill='black',font=font);d.text((35,850),'Window positions are proposals; optical isolation, skin pressure and algorithm calibration not qualified.',fill='black',font=font);d.text((35,890),'Main338 still retains health44: host migration, interconnect, routing and full enclosure fit remain open.',fill='black',font=font);d.text((35,930),'No measured mass / runtime / force / durability / HR or SpO2. All cell, stack and assembly tolerances unqualified.',fill='black',font=font);png=preview/'health-and-stack.png';im.save(png)
report={'status':'CONDITIONAL_UNDER_BATTERY_HEALTH_STACK_RESERVATION_SCREEN','board_global_origin_mm':[3,4.7,1.27],'board_nominal_mm':[17,25,.3],'board_Z_position_tolerance_project_mm':.03,'board_thickness_tolerance_project_mm':.03,'steel_floor_nominal_thickness_mm':.2,'steel_thickness_tolerance_project_mm':.01,'dielectric_nominal_thickness_mm':.07,'dielectric_tolerance_project_mm':.01,'tray_bottom_nominal_mm':1.74,'tray_position_tolerance_project_mm':.01,'tray_nominal_thickness_mm':.07,'tray_thickness_tolerance_project_mm':.01,'battery_candidate_mm':[19,28,7.1],'battery_nominal_origin_mm':[1.9,2.9,1.81],'battery_old_origin_mm':[1.9,3.1,1.2],'extra_vertical_swelling_assumption_mm':.2,'cell_supplier_maximum_pack_and_swelling_not_verified':True,'worst_project_stack_bottom_component_to_dielectric_gap_mm':lowest-floor_top_max,'worst_project_stack_board_to_tray_gap_mm':tray_bottom_min-max_top,'worst_project_stack_extra_cell_to_roof_gap_mm':9.25-battery_top_with_assumed_extra,'mounted_height_rows':rows,'optical_windows':windows,'nominal_probes':results,'case_floor_removal_and_thin_plate_strength_bond_retention_not_qualified':True,'all_stack_tolerances_are_unqualified_project_assumptions':True,'health44_not_removed_from_main338_no_area_credit_applied':True,'all_338_other_component_bodies_FPC_and_camera_motion_not_covered':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):sha(f) for f in sorted(deps)},'artifacts':{str(png.relative_to(R)):sha(png)}}
(O/'stack-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(results));print(json.dumps({k:v for k,v in report.items() if k.startswith('worst_project')}))
