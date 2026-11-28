import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Nominal rear pocket with all retained battery/servo/camera macro envelopes.
No complete PCB, physical retention or safety claim. Never overwrite frozen stages.
"""
from pathlib import Path
import hashlib,json,os,subprocess,math
import numpy as np,trimesh,cairosvg
R=Path(__file__).resolve().parents[2];M=R/'mechanical/v15-nrf-pocket';old=R/'mechanical/v14-internal-battery';S=M/'rehber_nrf_pocket.scad';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
inputs=[Path(__file__),S,old/'rehber_internal_battery.scad',old/'stl/fixed.stl',old/'stl/moving.stl',old/'stl/battery.stl',old/'stl/servo.stl',M/'sources/provenance.json',M/'sources/outokumpu-core.pdf',M/'sources/3m-92.pdf',M/'sources/3m-9472le.pdf',R/'mechanical/v11/rehber_mini.scad',R/'mechanical/v11/components.scad'];initial={str(f.relative_to(R)):sha(f)for f in inputs}
for d in ['stl','reports','preview']:(M/d).mkdir(exist_ok=True)
env=dict(os.environ,QT_QPA_PLATFORM='offscreen',LD_LIBRARY_PATH='/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu')
def export(part,angle=0,label=None,empty=False,contact=False):
 name=label or part;target=M/'stl'/(name+'.stl');assert not target.exists(),target
 p=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/openscad','-o',str(target),'-D',f'part="{part}"','-D',f'angle={angle}',str(S)],env=env,capture_output=True,text=True)
 (M/'reports'/(name+'-build.txt')).write_text(p.stdout+p.stderr)
 if empty:
  assert p.returncode==1 and 'Current top level object is empty.'in p.stderr and not target.exists(),(name,p.stderr[-500:]);return 0.
 assert p.returncode==0 and target.exists(),(name,p.stderr[-500:]);m=trimesh.load_mesh(target)
 if contact:
  assert np.allclose(m.vertices[:,2],2.15,atol=1e-9)and abs(m.volume)<1e-9
 else:assert m.is_watertight,(name,'non-watertight')
 return abs(float(m.volume))
mesh=lambda n:trimesh.load_mesh(M/'stl'/(n+'.stl'))
vs={p:export(p)for p in ['fixed','polymer_fixed','base_assembly','roof','keeper_left','keeper_right','supports','pin','carrier','moving','servo','servo_reservation','battery','rear_plate','rear_bond','rear_insulation','nrf_rear','main_pcb_patch','ground_shadow','rear_stack','closed_body','open_body']}
assert np.allclose(mesh('closed_body').bounds,[[0,0,0],[47,41,9.85]],atol=2e-5)
for n in ['moving','battery','servo']:
 assert np.allclose(mesh(n).bounds,trimesh.load_mesh(old/'stl'/(n+'.stl')).bounds,atol=2e-5)and abs(mesh(n).volume-trimesh.load_mesh(old/'stl'/(n+'.stl')).volume)<1e-5,n
checks=[]
for p in ['battery_fixed_collision','battery_servo_collision','battery_pin_collision','battery_keeper_collision','servo_fixed_collision','servo_pin_collision','pin_fixed_collision','pin_keeper_collision','keeper_base_collision','sector_fixed_collision','nrf_fixed_collision','nrf_battery_collision','nrf_servo_collision','plate_polymer_collision','bond_polymer_collision','insulation_polymer_collision']:
 checks.append(dict(part=p,intersection_mm3=export(p,empty=True)))
for a in range(0,46,5):
 for p in ['moving_fixed_collision','moving_servo_collision','battery_moving_collision','nrf_moving_collision']:
  checks.append(dict(part=p,angle=a,intersection_mm3=export(p,a,p+'_'+str(a),True)))
for z in [0,.1,1,3,5,10,20]:checks.append(dict(part='insertion_collision',lift_mm=z,intersection_mm3=export('insertion_collision',z,'insertion_'+str(z).replace('.','p'),True)))
contact=export('nrf_pcb_collision',contact=True)
# Nominal assembled body+allocated solder envelope intentionally meets PCB
# copper face at2.15mm. OpenSCAD emits a nonmanifold coplanar contact surface;
# this is checked as zero-depth contact, never mistaken for a positive solid.
assert mesh('nrf_rear').bounds[1,2]==mesh('main_pcb_patch').bounds[0,2]==2.15
nominal_gap=.7-(.3+.07)
scenario_gap=(2.15-.05-1.3-.20)-(.3+.05+.07+.019)
assert abs(nominal_gap-.33)<1e-9 and abs(scenario_gap-.161)<1e-9
# Continuous inherited rigid sweep bounds still apply; the new floor only
# subtracts material and newplate/tape/nRF z<=2.15 is below entire moving sweep.
prior=json.loads((old/'reports/macro-geometry.json').read_text());moving=prior['continuous_moving_bounds_mm'];assert moving[0][2]>3.3 and mesh('nrf_rear').bounds[1,2]<moving[0][2]
removed=trimesh.load_mesh(old/'stl/fixed.stl').volume-vs['polymer_fixed'];assert removed>0
plate_mass=vs['rear_plate']*7.9/1000;removed_mass=removed*.93/1000
# Tape densities are not present in the producer data: do not invent measured
# tape mass. Reserve0.10g for both cut tape parts; other retention open.
increment=plate_mass-removed_mass+.10;budget=math.ceil((56.1+increment)*10)/10
assert budget<60
assert all(sha(R/n)==h for n,h in initial.items())
d=dict(status='PASS_NOMINAL_REAR_POCKET_AND_MODULE_ALLOCATION_ONLY',closed_bounds_mm=mesh('closed_body').bounds.tolist(),open45_bounds_mm=mesh('open_body').bounds.tolist(),same270mAh_battery_servo_moving_camera_geometry=True,positive_volume_intersection_empty_checks=checks,empty_check_count=len(checks),nrf_PCB_contact_surface_zero_depth=True,nrf_PCB_contact_volume_mm3=contact,contact_surface_not_watertight_expected=True,main_PCB_allocation_z_mm=[2.15,2.75],rear_module_assembled_envelope_mm=mesh('nrf_rear').bounds.tolist(),nominal_plate_tape_to_module_gap_mm=nominal_gap,conditional_stack_scenario_min_gap_mm=scenario_gap,scenario_assumptions=dict(PCB_z_negative_allowance_mm=.05,solder_max_allocation_mm=.20,steel_positive_tolerance_allocation_mm=.05,tape92_catalog_positive_tolerance_mm=.019,adhesive_tolerance_unqualified=True),rear_pocket_xy_mm=[25,5,39,18],rear_plate_outer_xy_mm=[23,3,41,20],steel_nominal_thickness_mm=.3,steel_stock_SKU_finish_tolerance_qualified=False,plate_volume_mm3=vs['rear_plate'],steel_typical_density_g_cm3=7.9,plate_typical_mass_g=plate_mass,removed_polymer_volume_mm3=removed,removed_typical_polymer_mass_g=removed_mass,combined_tape_mass_allocation_g=.10,tape_actual_mass_g=None,nominal_mass_increment_with_tape_allocation_g=increment,development_mass_budget_g=budget,actual_total_mass_g=None,remaining_polymer_floor_mm=1,flange_step_nominal_z_mm=.432,remaining_polymer_above_flange_mm=.568,steel_E_typical_GPa=200,nominal_same_span_Et3_ratio_to_PA2200_1mm=200*.3**3/1.65,Et3_proxy_not_actual_plate_case_deflection_or_durability=True,local_rear_pocket_does_not_thin_entire_floor=True,adhesive_PA2200_retention_surfaceprep_age_sweat_and_waterseal_qualified=False,metal_RF_coexistence_thermal_or_skin_contact_qualified=False,full310_electronics_or_bypass_fit=False,ground_shadow_Cu_access_preserved_not_physical_proof=True,servo_guard_clutch_linkage_FPC_and_durability_complete=False,physical_test=False,goal_complete=False,source_sha256=initial)
(M/'reports/pocket-geometry.json').write_text(json.dumps(d,indent=2)+'\n')
# Exact schematic section of the modeled rear stack, avoids projection overlap.
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="760" viewBox="0 0 1200 760"><rect width="1200" height="760" fill="#f1f5f9"/><g font-family="DejaVu Sans,sans-serif" fill="#16324a">']
def text(x,y,s,n=18):svg.append(f'<text x="{x}" y="{y}" font-size="{n}">{s}</text>')
def rect(x,y,w,h,color):svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{color}"/>')
text(30,42,'REHBER • Modem için yalıtılmış arka cep',27);text(30,76,'Ana gövde47 ×41 ×9,85 mm • tam310parçalı montaj hâlâ açık',19)
text(40,120,'Cep kesiti • ölçüler nominal',21)
scale=150;baseline=550;ox=45
for l,t,r,b,col in [(23,0,41,.3,'#8fa0b3'),(25,.3,39,.37,'#d99c48'),(25.9,.7,38.1,2.15,'#bb5c83'),(25,2.15,39,2.75,'#549978'),(23.8,3,45,9,'#efb15b')]:
 # Compressed XY to show the entire vertical stack; same geometry proportions.
 x=ox+(l-23)*13;y=baseline-b*35;rect(x,y,(r-l)*13,(b-t)*35,col)
text(365,237,'Servo: önceki konum ve boyut',19);text(365,300,'PCB: Z2,15..2,75 mm',19);text(365,365,'nRF9151: max paket + solder payı',19);text(365,420,'Nominal alt boşluk0,33 mm',19);text(365,480,'İzolasyon adayı: 3M92 / 0,070 mm',18);text(365,532,'Yerel metal kapak: 0,3 mm304L aday',18)
text(760,150,'Açık denetimler',21);text(760,205,'• Bağlantı / 310parça / yollar',18);text(760,245,'• Bypass ve gerçek yükseklikler',18);text(760,285,'• Metalin RF / ısı etkisi',18);text(760,325,'• Yapışma / sızdırmazlık',18);text(760,365,'• Körük / kavrama / FPC',18);text(760,405,'• Sıkışma / darbe / çevrim',18)
text(35,605,f'Metal+çıkarılan polimer+tape payı: +{increment:.3f}g tahmin • yeni bütçe{budget:.1f}g',20)
text(35,645,'Gövde bataryası270mAh korunur; büyük parça hareket zarfları değişmedi.',19)
text(35,686,'Numune, kuvvet, izolasyon, RF ve gerçek ağırlık ölçümü yapılmadı.',19)
svg.append('</g></svg>');(M/'preview/rear-pocket.svg').write_text('\n'.join(svg)+'\n');cairosvg.svg2png(url=str(M/'preview/rear-pocket.svg'),write_to=str(M/'preview/rear-pocket.png'))
print('PASS rear pocket macro:',len(checks),'emptyvolume checks+zero-depthPCBcontact;gap0.33mm;conditionalgap0.161mm;budget',budget,'g,notmeasured.',flush=True)
