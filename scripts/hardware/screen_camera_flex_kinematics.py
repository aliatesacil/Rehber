import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Continuous chord lower bound for the current flat-camera/fixed-tail hypothesis."""
from pathlib import Path
import json,math,hashlib,csv,re,xml.etree.ElementTree as E
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/camera-flex-kinematics';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert not(O/'review-manifest.json').exists(),'Frozen stage: create a new revision'
src=R/'hardware/v10/research/ov3660-camera/source.json';source=json.loads(src.read_text());pdf=R/'hardware/v10/research/nrf9151-placement-refinement/sources/ov3660-module.pdf';
if pdf.exists():assert sha(pdf)==source['sources']['module']['sha256']
d=source['nominal_dimensions_mm'];assert d['overall']==[21.2,12.5,5.3]and d['lens_body']==[8,8]and d['tail_length']==4 and d['neck_width']==6.5
# Placement is the unchanged v16..v22 CAMERA BOX, NOT a supplier assembly drawing.
cadpath=R/'mechanical/v16-servo-spec/rehber_servo_spec.scad';cad=cadpath.read_text()
m=re.search(r'module camera\(\)\{translate\((\[[^]]+\])\)cube\((\[[^]]+\])\)',cad);assert m
x0,y0,z0=json.loads(m[1]);assert json.loads(m[2])==d['overall']
hingeX,hingeY,hingeZ=json.loads(re.search(r'hinge=(\[[^]]+\]);',cad)[1])
neckLength=d['overall'][0]-d['tail_length']-d['lens_body'][0];assert abs(neckLength-9.2)<1e-9
ys=[y0+d['overall'][1]/2-d['neck_width']/2,y0+d['overall'][1]/2,y0+d['overall'][1]/2+d['neck_width']/2]
rows=[]
for z in [z0,z0+.3]:
 for y in ys:
  radius=math.hypot(y-hingeY,z-hingeZ)
  for angle in [0,11.25,22.5,33.75,45]:
   a=math.radians(angle);displacement=2*radius*math.sin(a/2);chord=math.hypot(neckLength,displacement)
   # Independent rotation of the moving end, stationary opposite end.
   ry=hingeY+(y-hingeY)*math.cos(a)-(z-hingeZ)*math.sin(a);rz=hingeZ+(y-hingeY)*math.sin(a)+(z-hingeZ)*math.cos(a)
   direct=math.sqrt(neckLength**2+(ry-y)**2+(rz-z)**2);assert abs(direct-chord)<1e-12
   rows.append({'Y_mm':y,'Z_mm':z,'angle_deg':angle,'radius_mm':radius,'transverse_displacement_mm':displacement,'minimum_chord_mm':chord,'extra_length_lower_bound_mm':chord-neckLength})
# sqrt(L²+4r²sin²(a/2)) increases continuously on0..45 for every r>0.
# Any curve joining the endpoints has length>=chord. A flat straight L neck
# therefore cannot connect these particular fixed endpoints without extension.
assert all(r['minimum_chord_mm']>neckLength for r in rows if r['angle_deg']>0)
netpath=R/'hardware/v10/research/slider-feedback-circuit/netlist.xml';xml=E.parse(netpath).getroot();nets={}
for n in xml.findall('./nets/net'):
 for v in n.findall('node'):
  if v.get('ref')=='J701':nets[v.get('pin')]=n.get('name')
pinmap=[]
for logical,net in source['proposed_pin_nets'].items():
 physical=str(25-int(logical));actual=nets.get(physical,'')
 if net is None:assert actual==''or actual.startswith('unconnected-')
 else:assert actual==net,(logical,physical,actual,net)
 pinmap.append({'camera_logical_pin':int(logical),'connector_pad':int(physical),'net':net,'contact_geometry_and_mating_orientation_qualified':False})
assert len(pinmap)==24
with(O/'filament-chords.csv').open('w')as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
with(O/'pin-continuity.csv').open('w')as f:
 w=csv.DictWriter(f,fieldnames=list(pinmap[0]));w.writeheader();w.writerows(pinmap)
# Candidate90deg flat orientation: keep rear edge38.9 and centerX34.1.
rotated_tail=[(x0+d['overall'][0]/2-d['overall'][1]/2,y0+d['overall'][1]-d['overall'][0],z0),(x0+d['overall'][0]/2+d['overall'][1]/2,y0+d['overall'][1]-d['overall'][0]+d['tail_length'],z0+.3)]
sm=re.search(r'module servo\(\)\{translate\((\[[^]]+\])\)cube\((\[[^]]+\])\)',cad);assert sm
servo_origin=json.loads(sm[1]);servo_size=json.loads(sm[2]);servo=[servo_origin,[a+b for a,b in zip(servo_origin,servo_size)]]
intersection=[max(0,min(rotated_tail[1][i],servo[1][i])-max(rotated_tail[0][i],servo[0][i]))for i in range(3)]
assert abs(math.prod(intersection)-3.375)<1e-9
plane_independent=math.hypot(neckLength,2*min(abs(y-hingeY)for y in ys)*math.sin(math.pi/8))-neckLength
assert plane_independent>0
files=[Path(__file__),src,netpath,cadpath]
report={'status':'FLAT_NECK_FIXED_AT_CLOSED_TAIL_REQUIRES_EXTRA_LENGTH','scope':'Conditional endpoint geometry, NOT a dynamic FPC design or strain/fatigue model','source_PDF_local_SHA256':source['sources']['module']['sha256'],'source_page_visually_reviewed':1,'drawing_exact_orderable_SKU_unknown':True,'unchanged_camera_box_origin_mm':[x0,y0,z0],'hinge_YZ_mm':[hingeY,hingeZ],'neck_axis_parallel_to_hinge_X':True,'closed_flat_nominal_neck_length_mm':neckLength,'fixed_tail_hypothesis':'Tail/neck boundary kept at its closed-pose position; head/neck boundary rotates with lid. No slack/prebend or connector relocation.','sampled_filament_rows':rows,'continuous_monotonic_chord_lower_bound_on_0_to45_proven':True,'min_extra_length_at45_sampled_filaments_mm':min(r['extra_length_lower_bound_mm']for r in rows if r['angle_deg']==45),'max_extra_length_at45_sampled_filaments_mm':max(r['extra_length_lower_bound_mm']for r in rows if r['angle_deg']==45),'any_Z_plane_min_extra_length_for_neck_Y_interval_at45_mm':plane_independent,'illustrative90deg_flat_rear_aligned_tail_bounds_mm':rotated_tail,'illustrative90deg_flat_tail_servo_box_reservation_intersection_mm3':math.prod(intersection),'intersection_is_box_reservation_not_real_mesh_material':True,'90deg_case_not_all_reoriented_or_folded_designs_rejected':True,'extra_length_is_not_copper_strain_or_fatigue_qualification':True,'twist_neutral_axis_copper_stack_and_min_bend_radius_unknown':True,'drawing_reinforced_tail_thickness_not_a_neck_stack_spec':True,'proposed_24_logical_to_J701_net_mappings_checked':24,'electrical_net_match_is_not_physical_socket_compatibility':True,'dynamic_FPC_supplied_or_selected':False,'camera_reservations_removed':False,'area_credit_applied_mm2':0,'KiCad_firmware_mechanics_changed':False,'physical_test':False,'goal_complete':False,'source_sha256':{str(p.relative_to(R)):sha(p)for p in files}}
(O/'screen.json').write_text(json.dumps(report,indent=2)+'\n');print('45deg extra chord range:',report['min_extra_length_at45_sampled_filaments_mm'],report['max_extra_length_at45_sampled_filaments_mm'],'mm;24logicalnets matched;NOT mating or bend proof.')
