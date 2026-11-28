import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Correct the floating left hinge support; never overwrite frozen v12 artifacts."""
from pathlib import Path
import hashlib,json,math,os,subprocess
import numpy as np,trimesh,cairosvg
R=Path(__file__).resolve().parents[2];O=R/'mechanical/v13-servo-hinge'
input_files=[Path(__file__),O/'rehber_servo_hinge.scad',R/'mechanical/v11/rehber_mini.scad',R/'mechanical/v12-servo-inside/rehber_servo.scad',R/'mechanical/v12-servo-inside/stl/fixed.stl',R/'mechanical/v12-servo-inside/stl/moving.stl']
initial={str(f.relative_to(R)):hashlib.sha256(f.read_bytes()).hexdigest()for f in input_files}
exe='/tmp/rehber-build-tools/kicad/usr/bin/openscad'
env=dict(os.environ,QT_QPA_PLATFORM='offscreen',LD_LIBRARY_PATH='/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu')
for n in ['stl','reports','preview']:(O/n).mkdir(exist_ok=True)
def export(part,angle=0,label=None,empty=False):
 name=label or part;target=O/'stl'/(name+'.stl')
 assert not target.exists(),('New exports only; do not overwrite frozen evidence',target)
 p=subprocess.run([exe,'-o',str(target),'-D',f'part="{part}"','-D',f'angle={angle}',str(O/'rehber_servo_hinge.scad')],env=env,capture_output=True,text=True)
 (O/'reports'/(name+'-build.txt')).write_text(p.stdout+p.stderr)
 if empty and 'Current top level object is empty.'in p.stderr and not target.exists():return 0
 assert p.returncode==0 and target.exists(),(name,p.stderr[-1000:])
 m=trimesh.load_mesh(target);assert m.is_watertight,(name,'non-watertight');return float(abs(m.volume))
def connected(mesh):
 # Disjoint-set on shared edges avoids optional scipy/networkx dependencies.
 parents=list(range(len(mesh.faces)))
 def root(i):
  while parents[i]!=i:parents[i]=parents[parents[i]];i=parents[i]
  return i
 for a,b in mesh.face_adjacency:
  a,b=root(a),root(b)
  if a!=b:parents[b]=a
 groups={}
 for i in range(len(parents)):groups.setdefault(root(i),[]).append(i)
 return [dict(volume_mm3=float(c.volume),bounds_mm=c.bounds.tolist())for faces in groups.values()for c in [mesh.submesh([faces],append=True)]]
volumes={}
for part in ['fixed','base_assembly','roof','keeper_left','keeper_right','supports','pin','carrier','moving','servo','closed_body','open_body']:volumes[part]=export(part)
mesh=lambda n:trimesh.load_mesh(O/'stl'/(n+'.stl'))
old=trimesh.load_mesh(R/'mechanical/v12-servo-inside/stl/fixed.stl')
new=mesh('fixed');oldparts=connected(old);newparts=connected(new)
assert len(oldparts)==2 and len(newparts)==1,(oldparts,newparts)
assert np.allclose(mesh('closed_body').bounds,[[0,0,0],[47,41,9.85]],atol=2e-5)
assert np.allclose(mesh('moving').bounds,trimesh.load_mesh(R/'mechanical/v12-servo-inside/stl/moving.stl').bounds,atol=2e-5)
collision=[]
for a in range(0,46,5):
 for p in ['moving_fixed_collision','moving_servo_collision']:
  v=export(p,a,p+'_'+str(a),True);assert v<1e-8,(p,a,v);collision.append(dict(part=p,angle=a,intersection_mm3=v))
pin_hit=export('pin_fixed_collision',label='pin_fixed_collision',empty=True);assert pin_hit<1e-8
keeper_hit=export('pin_keeper_collision',label='pin_keeper_collision',empty=True);assert keeper_hit<1e-8
keeper_base=export('keeper_base_collision',label='keeper_base_collision',empty=True);assert keeper_base<1e-8
insertion=[]
for k in [0,.1,1,3,5,10,20]:
 v=export('insertion_collision',k,'insertion_'+str(k).replace('.','p'),empty=True);assert v<1e-8,(k,v);insertion.append(dict(vertical_lift_mm=k,intersection_mm3=v))
sector=export('sector_fixed_collision',label='sector_fixed_collision',empty=True);assert sector<1e-8
# Exact trigonometric extrema of the moving mesh's conservative bounding box.
hinge=np.array([23,25.1,6.35]);corners=trimesh.bounds.corners(mesh('moving').bounds)-hinge
ext=[]
for v in corners:
 for A,B in [(v[1],-v[2]),(v[2],v[1])]:
  choices=[0,math.pi/4];root=math.atan2(B,A)
  choices += [root+k*math.pi for k in range(-2,3)if 0<=root+k*math.pi<=math.pi/4]
  ext.append([min(A*math.cos(t)+B*math.sin(t)for t in choices),max(A*math.cos(t)+B*math.sin(t)for t in choices)])
ys=np.array(ext[::2]);zs=np.array(ext[1::2]);moving_bounds=[
 [mesh('moving').bounds[0,0],ys[:,0].min()+hinge[1],zs[:,0].min()+hinge[2]],
 [mesh('moving').bounds[1,0],ys[:,1].max()+hinge[1],zs[:,1].max()+hinge[2]]]
assert moving_bounds[0][0]>22.65 and moving_bounds[1][0]<45.5
assert moving_bounds[0][1]>21.8 and moving_bounds[1][1]<40.2 and moving_bounds[0][2]>3.3
assert moving_bounds[0][1]>17.9
delta=float(new.volume+volumes['keeper_left']+volumes['keeper_right']-old.volume)
pin_delta=volumes['pin']*(25.6-24.5)/25.6
increment=delta*.93/1000+pin_delta*8.0/1000
report=dict(status='CONNECTED_NOMINAL_HINGE_CORRECTION_NOT_FULL_DEVICE_FIT',old_fixed_connected_components=oldparts,new_fixed_connected_components=newparts,nominal_left_bearing_attached_to_floor=True,nominal_right_bearing_attached_to_floor=True,blind_pin_keep_recesses_nominal=True,pin_diameter_mm=1.2,bore_diameter_mm=1.4,pin_length_mm=25.6,nominal_pin_end_clearances_mm=[.30,.27],old_right_axial_gap_mm=.05,new_right_axial_gap_mm=.30,new_sector_left_support_gap_mm=.50,closed_bounds_mm=mesh('closed_body').bounds.tolist(),open45_bounds_mm=mesh('open_body').bounds.tolist(),continuous_moving_bounds_mm=np.array(moving_bounds).tolist(),continuous_geometry_scope='Old unchanged moving bounding box wholly in shell well; supports/keepers outside movingX,servo before movingY;no wires/boot/electronics/pack/deflection/tolerance proof',sampled_collision_checks=collision,pin_fixed_intersection_mm3=pin_hit,sector_fixed_intersection_mm3=sector,additional_fixed_volume_mm3=delta,PA2200_catalog_density_g_cm3=.93,additional_fixed_mass_typical_estimate_g=delta*.93/1000,material_properties_typical_not_allowable=True,pin_added_volume_same_polygon_cross_section_mm3=pin_delta,steel_density_allocation_g_cm3=8.0,steel_density_is_unqualified_project_allocation=True,pin_added_mass_allocation_g=pin_delta*8.0/1000,total_nominal_mass_increment_g=increment,existing_mass_budget_g=56,new_mass_budget_with_nominal_support_increment_g=56+increment,actual_total_mass_g=None,physical_pin_retention_qualified=False,pin_installation_removal_method_qualified=False,thin_keeper_wall_min_mm=.23,full_BOM_synchronized=False,native_PCB_modified=False,actual_pinch_or_durability_proven=False,full_fit=False,goal_complete=False)
assert all(hashlib.sha256((R/rel).read_bytes()).hexdigest()==h for rel,h in initial.items()),'Build inputs changed while OpenSCAD was running'
report['source_sha256']=initial
(O/'reports/hinge-geometry.json').write_text(json.dumps(report,indent=2)+'\n')
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1150" height="700" viewBox="0 0 1150 700"><rect width="1150" height="700" fill="#f3f6fa"/><g font-family="DejaVu Sans,sans-serif" fill="#182e44">']
def text(x,y,s,n=18):svg.append(f'<text x="{x}" y="{y}" font-size="{n}">{s}</text>')
def draw(m,axes,ox,oy,s,col):
 for tri in m.triangles:
  pts=' '.join(f'{ox+v[axes[0]]*s:.2f},{oy-v[axes[1]]*s:.2f}'for v in tri);svg.append(f'<polygon points="{pts}" fill="{col}"/>')
text(30,40,'REHBER • Tabana bağlı ve pim tutuculu menteşe',27)
text(30,70,'Nominal CAD düzeltmesi • tam montaj / sıkışma / dayanıklılık kanıtı değildir',17)
text(35,115,'Üst görünüş • eski kamera/servo zarfları korunur',20)
draw(mesh('closed_body'),[0,1],35,465,8,'#ccd6df');draw(mesh('servo'),[0,1],35,465,8,'#f4b158');draw(mesh('moving'),[0,1],35,465,8,'#69afd0');draw(mesh('supports'),[0,1],35,465,8,'#cf5970')
text(40,505,'47 × 41 × 9,85 mm kapalı; açık yaklaşık18,94 mm',17)
text(540,115,'Menteşe ekseni kesiti • destekler kırmızı',20)
draw(new,[0,2],540,310,12,'#a6b6c7');draw(mesh('supports'),[0,2],540,310,12,'#cf5970');draw(mesh('pin'),[0,2],540,310,12,'#697480');draw(mesh('moving'),[0,2],540,310,12,'#69afd0')
text(545,365,'Sol yatak artık kasanın tabanına bağlı.',19)
text(545,395,'Sağ eksenel boşluk:0,05 → 0,30 mm',19)
text(545,425,'Kör pim cepleri: nominal tutma; montajı açık.',17)
text(30,570,f'Ek sabit hacim:{delta:.3f} mm³ • PA2200 yoğunluğu ile yaklaşık{delta*.93/1000:.3f} g',20)
text(30,605,'Kordon/toka dahil60 g sınırı henüz tartılarak doğrulanmadı.',17)
text(30,638,'Körük, dinamik FPC, kavrama, tolerans ve mevcut BAT/310 parça yerleşimi açık.',17)
svg.append('</g></svg>');(O/'preview/hinge-support.svg').write_text('\n'.join(svg)+'\n');cairosvg.svg2png(url=str(O/'preview/hinge-support.svg'),write_to=str(O/'preview/hinge-support.png'))
print(json.dumps({k:report[k]for k in ['old_right_axial_gap_mm','new_right_axial_gap_mm','additional_fixed_volume_mm3','additional_fixed_mass_typical_estimate_g','total_nominal_mass_increment_g','closed_bounds_mm','full_fit']}),flush=True)
