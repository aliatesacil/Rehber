import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""New macro assembly, not an all310 PCB or physical-fit proof. Preserve frozen inputs."""
from pathlib import Path
import hashlib,json,math,os,subprocess
import numpy as np,trimesh,cairosvg
R=Path(__file__).resolve().parents[2];O=R/'mechanical/v14-internal-battery'
S=O/'rehber_internal_battery.scad';old=R/'mechanical/v13-servo-hinge'
inputs=[Path(__file__),S,R/'mechanical/v11/rehber_mini.scad',R/'mechanical/v11/interface.json',old/'rehber_servo_hinge.scad',old/'stl/fixed.stl',old/'stl/moving.stl',old/'stl/pin.stl',old/'stl/keeper_left.stl',old/'stl/keeper_right.stl']
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();initial={str(p.relative_to(R)):sha(p)for p in inputs}
env=dict(os.environ,QT_QPA_PLATFORM='offscreen',LD_LIBRARY_PATH='/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu')
for p in ['stl','reports','preview']:(O/p).mkdir(exist_ok=True)
def export(part,angle=0,label=None,empty=False):
 name=label or part;target=O/'stl'/(name+'.stl');assert not target.exists(),target
 p=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/openscad','-o',str(target),'-D',f'part="{part}"','-D',f'angle={angle}',str(S)],env=env,capture_output=True,text=True)
 (O/'reports'/(name+'-build.txt')).write_text(p.stdout+p.stderr)
 if empty:
  assert p.returncode==1 and 'Current top level object is empty.'in p.stderr and not target.exists(),(name,p.stderr)
  return 0.0
 assert p.returncode==0 and target.exists(),(name,p.stderr)
 m=trimesh.load_mesh(target);assert m.is_watertight,(name,'nonwatertight');return abs(float(m.volume))
mesh=lambda n:trimesh.load_mesh(O/'stl'/(n+'.stl'))
def components(m):
 parents=list(range(len(m.faces)))
 def root(x):
  while parents[x]!=x:parents[x]=parents[parents[x]];x=parents[x]
  return x
 for a,b in m.face_adjacency:
  a,b=root(a),root(b)
  if a!=b:parents[b]=a
 gs={}
 for i in range(len(parents)):gs.setdefault(root(i),[]).append(i)
 return [dict(volume_mm3=float(c.volume),bounds_mm=c.bounds.tolist())for f in gs.values()for c in [m.submesh([f],append=True)]]
volumes={p:export(p)for p in ['fixed','base_assembly','roof','keeper_left','keeper_right','supports','pin','carrier','moving','servo','servo_reservation','battery','closed_body','open_body']}
assert np.allclose(mesh('closed_body').bounds,[[0,0,0],[47,41,9.85]],atol=2e-5)
assert np.allclose(mesh('moving').bounds,trimesh.load_mesh(old/'stl/moving.stl').bounds,atol=2e-5)
cs=components(mesh('fixed'));assert len([c for c in cs if c['volume_mm3']>0])==1,cs
checks=[]
for p in ['battery_fixed_collision','battery_servo_collision','battery_pin_collision','battery_keeper_collision','servo_fixed_collision','servo_pin_collision','pin_fixed_collision','pin_keeper_collision','keeper_base_collision','sector_fixed_collision']:
 checks.append(dict(part=p,intersection_mm3=export(p,empty=True)))
for a in range(0,46,5):
 for p in ['moving_fixed_collision','moving_servo_collision','battery_moving_collision']:
  checks.append(dict(part=p,angle=a,intersection_mm3=export(p,a,p+'_'+str(a),True)))
for k in [0,.1,1,3,5,10,20]:
 checks.append(dict(part='insertion_collision',vertical_lift_mm=k,intersection_mm3=export('insertion_collision',k,'insertion_'+str(k).replace('.','p'),True)))
# Continuous rigid-bounding-box proof (not just angle samples).
hinge=np.array([23,25.1,6.35]);corners=trimesh.bounds.corners(mesh('moving').bounds)-hinge;ext=[]
for v in corners:
 for A,B in [(v[1],-v[2]),(v[2],v[1])]:
  ts=[0,math.pi/4];r=math.atan2(B,A);ts += [r+k*math.pi for k in range(-2,3)if 0<=r+k*math.pi<=math.pi/4]
  ext.append([min(A*math.cos(t)+B*math.sin(t)for t in ts),max(A*math.cos(t)+B*math.sin(t)for t in ts)])
ys=np.array(ext[::2]);zs=np.array(ext[1::2]);bounds=[[mesh('moving').bounds[0,0],ys[:,0].min()+hinge[1],zs[:,0].min()+hinge[2]],[mesh('moving').bounds[1,0],ys[:,1].max()+hinge[1],zs[:,1].max()+hinge[2]]]
assert bounds[0][0]>22.65 and bounds[1][0]<45.5
assert bounds[0][1]>21.8 and bounds[1][1]<40.2 and bounds[0][2]>3.3
assert mesh('battery').bounds[1,0]<bounds[0][0]
assert mesh('servo_reservation').bounds[1,1]<bounds[0][1]
assert mesh('supports').bounds[1,2]<9.25
poly=sum(volumes[n]for n in ['fixed','keeper_left','keeper_right'])-sum(abs(trimesh.load_mesh(old/'stl'/(n+'.stl')).volume)for n in ['fixed','keeper_left','keeper_right'])
pin_delta=volumes['pin']-abs(trimesh.load_mesh(old/'stl/pin.stl').volume)
mass_delta=(poly*.93+pin_delta*8)/1000
assert all(sha(R/n)==h for n,h in initial.items())
d=dict(status='PASS_RIGID_INTERNAL_BATTERY_SERVO_CAMERA_MACRO_ONLY',closed_bounds_mm=mesh('closed_body').bounds.tolist(),open45_bounds_mm=mesh('open_body').bounds.tolist(),fixed_connected_components=cs,battery_bounds_mm=mesh('battery').bounds.tolist(),servo_bounds_mm=mesh('servo').bounds.tolist(),servo_reservation_bounds_mm=mesh('servo_reservation').bounds.tolist(),battery_servo_overlap_mm3=0,battery_capacity_catalog_mAh=270,battery_capacity_reduced=False,battery_envelope_size_unchanged=True,servo_body_and_reservation_sizes_unchanged=True,moving_camera_envelope_unchanged=True,continuous_moving_bounds_mm=bounds,continuous_safety_scope='Rigid macro X/Y separation only; fixed unchanged shell well. No flex/bellows/clutch/electronics/tolerance/force/deflection or human safety proof.',sampled_checks=checks,left_pin_engagement_nominal_mm=.65,left_guide_to_battery_nominal_X_gap_mm=.15,pin_length_mm=24.9,keeper_to_roof_nominal_gap_mm=.15,nominal_polymer_volume_change_vs_v13_mm3=poly,nominal_pin_volume_change_vs_v13_mm3=pin_delta,nominal_mass_change_vs_v13_g=mass_delta,polymer_density_typical_g_cm3=.93,steel_density_unqualified_allocation_g_cm3=8,development_mass_budget_g=56.1,actual_total_mass_g=None,roof_retention_or_support_strength_qualified=False,battery_pack_max_or_swelling_qualified=False,all310_PCB_fit=False,native_PCB_changed=False,physical_test=False,goal_complete=False,source_sha256=initial)
(O/'reports/macro-geometry.json').write_text(json.dumps(d,indent=2)+'\n')
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="740" viewBox="0 0 1200 740"><rect width="1200" height="740" fill="#f1f5f9"/><g font-family="DejaVu Sans,sans-serif" fill="#16324a">']
def text(x,y,s,n=19):svg.append(f'<text x="{x}" y="{y}" font-size="{n}">{s}</text>')
def draw(m,ax,x,y,scale,color):
 for tri in m.triangles:
  pts=' '.join(f'{x+v[ax[0]]*scale:.2f},{y-v[ax[1]]*scale:.2f}'for v in tri);svg.append(f'<polygon points="{pts}" fill="{color}"/>')
text(30,45,'REHBER • Batarya, servo ve kamera ana gövdede',27)
text(30,80,'Rijit büyük parçalar için geliştirme CAD’i • tam elektronik yerleşimi değil',18)
text(30,120,'Üst görünüş',21)
for n,c in [('closed_body','#c7d2df'),('battery','#55b58e'),('servo','#efb15b'),('moving','#64add0'),('supports','#cf5970')]:draw(mesh(n),[0,1],35,510,9,c)
text(515,120,'Yan görünüş • kapalı',21)
for n,c in [('fixed','#c7d2df'),('battery','#55b58e'),('servo','#efb15b'),('moving','#64add0'),('supports','#cf5970')]:draw(mesh(n),[0,2],530,300,12,c)
text(530,365,'Yeşil: aynı 270 mAh batarya zarfı',20)
text(530,400,'Turuncu: aynı servo, sağa taşındı',20)
text(530,435,'Mavi: aynı hareketli kamera / kapak',20)
text(530,470,'Kırmızı: bataryadan uzaklaşan sol destek',20)
text(30,555,'47 × 41 × 9,85 mm kapalı sınır • 0–45° rijit hareket ayrılığı denetlendi',21)
text(30,598,'BAT–servo çakışması bu makro modelde giderildi; 310 parçalı PCB hâlâ sığmıyor.',19)
text(30,636,'PCB, düğme arayüzü, FPC, kavrama, körük, tolerans ve dayanıklılık açık.',19)
text(30,680,'56,1 g bütçe; tartım değil. Menteşe bağlantısı ve pil paketi henüz nitelendirilmedi.',18)
svg.append('</g></svg>');(O/'preview/internal-macro.svg').write_text('\n'.join(svg)+'\n');cairosvg.svg2png(url=str(O/'preview/internal-macro.svg'),write_to=str(O/'preview/internal-macro.png'))
print('PASS macro closed47x41x9.85;unchanged270mAh/camera/servo envelopes;47empty intersection checks;mass delta',round(mass_delta,6),'g;all310/physical incomplete.',flush=True)
