import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Read-only geometry/assembly check, before freezing this new stage."""
from pathlib import Path
import hashlib,json,re
import numpy as np,trimesh
R=Path(__file__).resolve().parents[2];M=R/'mechanical/v13-servo-hinge';O=R/'hardware/v10/research/servo-hinge-retention';O.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();read=lambda p:json.loads(p.read_text())
g=read(M/'reports/hinge-geometry.json');s=(M/'rehber_servo_hinge.scad').read_text()
for rel,h in g['source_sha256'].items():assert sha(R/rel)==h,rel
assert len(g['old_fixed_connected_components'])==2 and len(g['new_fixed_connected_components'])==1
assert all(trimesh.load_mesh(p).is_watertight for p in (M/'stl').glob('*.stl'))
assert np.allclose(g['closed_bounds_mm'],[[0,0,0],[47,41,9.85]],atol=2e-5)
mesh=lambda n:trimesh.load_mesh(M/'stl'/(n+'.stl'))
oldfixed=trimesh.load_mesh(R/'mechanical/v12-servo-inside/stl/fixed.stl')
delta=mesh('fixed').volume+mesh('keeper_left').volume+mesh('keeper_right').volume-oldfixed.volume
assert abs(delta-g['additional_fixed_volume_mm3'])<1e-6
pin_delta=mesh('pin').volume*(25.6-24.5)/25.6
assert abs(g['total_nominal_mass_increment_g']-(delta*.93+pin_delta*8.0)/1000)<1e-9
assert mesh('keeper_left').bounds[1,0]<mesh('moving').bounds[0,0]
assert mesh('keeper_right').bounds[0,0]-mesh('moving').bounds[1,0]>=.29999
for n in ['pin_fixed_collision','pin_keeper_collision','keeper_base_collision']:
 assert not (M/'stl'/(n+'.stl')).exists()
 assert 'Current top level object is empty.' in (M/'reports'/(n+'-build.txt')).read_text()
for k in ['0','0p1','1','3','5','10','20']:
 assert not (M/'stl'/('insertion_'+k+'.stl')).exists()
 assert 'Current top level object is empty.' in (M/'reports'/('insertion_'+k+'-build.txt')).read_text()
# Necessary algebra for the complete nominal vertical insertion interval:
# pre-threaded carrier box is inside the same open well for every lift>=0;
# shaft half-circle below6.35 fits the0.7mm saddle radius and anything above it
# fits the1.4mm open slot. Right shaft endpoint46.45 precedes wall46.72.
assert 'translate([45.49,24.4,6.35])cube([1.23,1.4,3.1])' in s
assert 'translate([x-.01,24.4,6.35])cube([w+.02,1.4,3.1])' in s
assert np.allclose(mesh('pin').bounds,[[20.85,24.5,5.75],[46.45,25.7,6.95]],atol=2e-5)
assert mesh('moving').bounds[0,0]>22.65 and mesh('moving').bounds[1,0]<46.2
assert mesh('moving').bounds[0,1]>21.8 and mesh('moving').bounds[1,1]<40.2 and mesh('moving').bounds[0,2]>3.3
assert abs(9.25-mesh('keeper_left').bounds[1,2]-.15)<2e-5
assert abs(9.25-mesh('keeper_right').bounds[1,2]-.15)<2e-5
assert g['new_right_axial_gap_mm']==.3 and g['new_sector_left_support_gap_mm']==.5
f=read(M/'reports/dynamic-flex-screen.json')
assert f['ratio_is_not_a_universal_minimum_or_cycle_life_guarantee'] and f['actual_unreinforced_camera_flex_thickness_mm']is None
d=dict(status='PASS_NOMINAL_CONNECTED_CASE_AND_CONDITIONAL_OPEN_ROOF_ASSEMBLY',old_disconnected_positive_solid_components=2,new_connected_positive_solid_components=1,closed_target_mm=[47,41,9.85],same_camera_servo_moving_envelopes=True,right_axial_gap_mm=.30,left_sector_to_support_gap_mm=.50,keeper_lift_clearance_to_static_roof_mm=.15,blind_left_keeper_back_wall_allocation_mm=.25,right_body_blind_pin_stop_wall_allocation_mm=.28,keeper_guide_clearance_allocation_mm=.05,raw_template_thin_keeper_min_field_is_not_a_verified_wall_or_manufacturing_spec=True,conditional_continuous_vertical_insertion_geometry=True,assembly_scope='Open roof and both keeper pieces removed;pre-threaded carrier+pin;no electronics/FPC/boot/clutch/pack/tolerance/deformation/fastener proof. Keepers captured only if static roof is securely fixed.',pin_installation_nominal_sequence=True,keeper_guides_and_roof_attachment_qualified=False,additional_polymer_volume_mm3=delta,additional_typical_polymer_mass_g=delta*.93/1000,additional_unqualified_steel_mass_allocation_g=pin_delta*8.0/1000,additional_nominal_total_mass_g=g['total_nominal_mass_increment_g'],development_budget_g=56.1,actual_mass_g=None,physical_force_retention_cycles_measured=False,full_310_part_fit=False,original_BAT_servo_conflict_unresolved=True,native_PCB_modified=False,actual_pinch_or_durability_proven=False,goal_complete=False)
files=[Path(__file__),M/'rehber_servo_hinge.scad',M/'reports/hinge-geometry.json',M/'reports/dynamic-flex-screen.json',M/'interface.json',M/'sources/provenance.json',*sorted((M/'stl').glob('*.stl')),*sorted((M/'reports').glob('*-build.txt'))]
d['source_sha256']={str(f.relative_to(R)):sha(f)for f in files}
(O/'assembly-check.json').write_text(json.dumps(d,indent=2)+'\n')
print('PASS:nominal left/right supports connected to case;split keeper/open-roof insertion;0.30mmrightgap;mass increment',round(g['total_nominal_mass_increment_g'],6),'g;physical/fullfit unresolved.',flush=True)
