import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent macro/native preservation audit; no product qualification."""
from pathlib import Path
import copy,hashlib,json,os,subprocess
import pcbnew as k,numpy as np,trimesh
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'servo-nrf-pocket';M=R/'mechanical/v15-nrf-pocket';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();read=lambda p:json.loads(p.read_text());mesh=lambda n:trimesh.load_mesh(M/'stl'/(n+'.stl'))
g=read(M/'reports/pocket-geometry.json');a=read(O/'typed-area-domain-check.json');n=read(O/'native-option-check.json');p=read(O/'all310-rear-options.json');old=read(B/'servo-internal-battery/all310-problem.json')
for proof in [g,a,n]:
 for name,h in proof['source_sha256'].items():assert sha(R/name)==h,name
for f in (M/'stl').glob('*.stl'):
 m=trimesh.load_mesh(f)
 if f.name=='nrf_pcb_collision.stl':assert np.allclose(m.vertices[:,2],2.15)and abs(m.volume)<1e-9
 else:assert m.is_watertight,f
assert np.allclose(mesh('closed_body').bounds,[[0,0,0],[47,41,9.85]],atol=2e-5)
assert g['empty_check_count']==63 and g['nrf_PCB_contact_surface_zero_depth']
for c in g['positive_volume_intersection_empty_checks']:
 label=c['part']
 if 'angle'in c:label+='_'+str(c['angle'])
 if 'lift_mm'in c:label='insertion_'+str(c['lift_mm']).replace('.','p')
 assert 'Current top level object is empty.'in (M/'reports'/(label+'-build.txt')).read_text()and not (M/'stl'/(label+'.stl')).exists(),label
assert np.allclose(mesh('rear_plate').bounds,[[23,3,0],[41,20,.3]])
assert np.allclose(mesh('rear_insulation').bounds,[[25,5,.3],[39,18,.37]])
assert np.allclose(mesh('nrf_rear').bounds,[[25.9,5.9,.7],[38.1,17.1,2.15]])
assert abs(.7-.37-g['nominal_plate_tape_to_module_gap_mm'])<1e-9
assert abs((2.15-.05-1.3-.2)-(.3+.05+.07+.019)-g['conditional_stack_scenario_min_gap_mm'])<1e-9
assert abs(mesh('rear_plate').volume*7.9/1000-g['plate_typical_mass_g'])<1e-9
removed=trimesh.load_mesh(R/'mechanical/v14-internal-battery/stl/fixed.stl').volume-mesh('polymer_fixed').volume
assert abs(g['nominal_mass_increment_with_tape_allocation_g']-(mesh('rear_plate').volume*7.9-removed*.93)/1000-.10)<1e-9
assert g['development_mass_budget_g']==56.8 and g['actual_total_mass_g']is None
for key in ['fixed','exclusions','functional_pairs','functional_gaps','hard_nonoverlap_pairs']:assert p[key]==old[key]
for e,b in zip(p['entries'],old['entries']):
 if e['ref']=='U901':assert e['options'][:4]==b['options']and len(e['options'])==8
 else:assert e==b
# Independently inspect every saved isolated nativeprobe: positions/copper/net
# names and the copied mask/paste paditem count are preserved on B.
board=k.LoadBoard(str(B/'servo-camera-circuit/full-candidate/rehber-v12-servo.kicad_pcb'));fps={f.GetReference():f for f in board.GetFootprints()};assert len(fps)==310
original=fps['U901'];nets={v.GetNumber():v.GetNetname()for v in original.Pads()if v.GetNumber()}
for probe in n['probes']:
 path=R/probe['path'];assert sha(path)==probe['file_sha256'];q=k.LoadBoard(str(path));fs=list(q.GetFootprints());assert len(fs)==1 and fs[0].GetLayer()==k.B_Cu
 f=fs[0];assert len(list(f.Pads()))==len(list(original.Pads()))==n['all_pad_items_per_module_preserved']
 assert {v.GetNumber():v.GetNetname()for v in f.Pads()if v.GetNumber()}==nets
 assert f.GetFPIDAsString()==original.GetFPIDAsString()
 assert len(list(q.GetTracks()))==0 # isolatedorientationprobe,nocircuitclaim
assert n['copper_pin_comparisons']==452 and n['all113_vendorlands_match_B_within1um_each_rotation']
assert a['typed_area_relaxation_status']=='INFEASIBLE'and a['remaining_necessary_area_deficit_mm2']==161.32844
assert all(v['cells']for v in a['nrf_domains_with_typed_copper_shadow'][4:])
# Quarter-turn body poses, separate from pad mirroring: native rotations90/270
# swap X/Y maxima. Check the actual rigid module box against pocket/tape/case.
helper=M/'reports/nrf-quarterturn-check.scad';helper.write_text('use <../rehber_nrf_pocket.scad>\nangle=90;\nintersection(){fixed();translate([32,11.5,0])rotate([0,0,angle])translate([-32,-11.5,0])nrf_rear();}\n')
env=dict(os.environ,QT_QPA_PLATFORM='offscreen',LD_LIBRARY_PATH='/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu');angles=[]
for rot in [90,180,270]:
 target=M/'stl'/f'nrf-rotation-{rot}-collision.stl';assert not target.exists()
 r=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/openscad','-o',str(target),'-D',f'angle={rot}',str(helper)],env=env,capture_output=True,text=True)
 (M/'reports'/f'nrf-rotation-{rot}-build.txt').write_text(r.stdout+r.stderr)
 assert r.returncode==1 and 'Current top level object is empty.'in r.stderr and not target.exists(),rot
 angles.append(rot)
# Four module orientations retain at least0.4mm body-to-inner-linerY margin.
assert 11.5-12.2/2>=5 and 11.5+12.2/2<=18 and 32-12.2/2>=25 and 32+12.2/2<=39
files=[Path(__file__),M/'reports/pocket-geometry.json',M/'rehber_nrf_pocket.scad',O/'typed-area-domain-check.json',O/'native-option-check.json',O/'all310-rear-options.json',helper,*[M/'reports'/f'nrf-rotation-{rot}-build.txt'for rot in angles]]
d=dict(status='PASS_NATIVE_REAR_OPTIONS_AND_RIGID_POCKET_WITH_LIMITS',all310_parent_native_parts_preserved=True,all_old_model_entries_preserved_except4added_B_options=True,all104_7_3_rules_preserved=True,saved_native_probes_reopened=4,all113_pins_names_and_all_paditems_preserved=True,direct_primary_copper_comparisons=452,originalF_only_height_rule_superseded_only_inside_local_pocket=True,macro_empty_intersection_checks=63,extra90_180_270_module_case_checks_empty=True,PCB_contact_exact_zero_depth=True,nominal_module_liner_gap_mm=.33,conditional_stack_min_gap_mm=.161,conditional_assumptions_unqualified=True,budget_g=56.8,actual_mass_g=None,full_opposite_ground_shadow_retained=True,servo_zone_allows_ground_Cu_only_not_fore_components=True,full_board_necessary_area_deficit_mm2=161.32844,J701_and_upper_FPC_full_placement_open=True,RF_thermal_bond_retention_insulation_and_longterm_durability_qualified=False,full310_3D_or_electrical_routing_complete=False,physical_test=False,goal_complete=False,source_sha256={str(f.relative_to(R)):sha(f)for f in files})
(O/'independent-check.json').write_text(json.dumps(d,indent=2)+'\n');print('PASS4Bnative113pins+452primarylands;63macro+3quarterturn checks;full310 fixedboard still161.32844mm2 deficient;physicalgoal incomplete.',flush=True)
