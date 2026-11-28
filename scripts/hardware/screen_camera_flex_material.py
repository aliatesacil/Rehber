import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Manufacturer guideline screen; not a fatigue test or universal IPC rule."""
from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/camera-flex-leads';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert not(O/'review-manifest.json').exists(),'Frozen stage: create a new revision'
p=R/'hardware/v10/research/dynamic-flex-spiral/screen.json';d=json.loads(p.read_text());neutral=min(r['sampled_min_curvature_radius_mm']for r in d['rows']);thickness=d['project_thickness_mm'];factor=100.;inside=neutral-thickness/2;limit=neutral/(factor+.5)
assert inside/thickness<factor and limit<.016
result={'status':'V23_SPIRAL_NOT_ACCEPTED_AS_DURABLE_DYNAMIC_FPC_WITHOUT_VENDOR_EXCEPTION_AND_TEST','checked_on':'2026-10-25','primary_manufacturer_guidance_sources':[{'url':'https://www.mclpcb.com/blog/bend-capabilities/','claim':'Dynamic flex typically one layer, sometimes two; about100 times finished thickness minimum bend radius.'},{'url':'https://www.minco.com/wp-content/uploads/Minco-Flex-Circuits-Design-Guide-2019.pdf','claim':'Singlelayer for dynamic flex; rolling vs bend-to-install and cycle count matter.'},{'url':'https://blog.epectec.com/tips-for-designing-flex-circuits-for-medical-applications-q-and-a','claim':'Example thin1layer1/3oz construction64um; needs real stack-dependent design.'}],'guideline_not_universal_material_or_standard_guarantee':True,'inside_radius_interpretation_is_project_conservative_screen':True,'sampled_neutral_radius_mm':neutral,'proposed_finished_thickness_mm':thickness,'project_inside_radius_mm':inside,'inside_radius_to_thickness_ratio':inside/thickness,'manufacturer_starting_factor':factor,'maximum_total_thickness_at_fixed_neutral_radius_mm_under_guideline':limit,'example64um_stack_screen_inside_radius_mm':100*.064,'minimum_neutral_radius_for_current100um_screen_mm':100*.1+.1/2,'stack_reduction_not_selected_or_production_qualified':True,'actual_copper_centerline_strain_cycle_life_and_temperature_tests':False,'alternate_serialized_camera_link_not_selected':True,'area_credit_applied_mm2':0,'physical_test':False,'goal_complete':False,'source_sha256':{str(Path(__file__).relative_to(R)):sha(Path(__file__)),str(p.relative_to(R)):sha(p)}}
(O/'material-screen.json').write_text(json.dumps(result,indent=2)+'\n');print('100um proposed stack ratio=',inside/thickness,';fixed neutral radius screen total thickness<=',limit*1000,'um;NOT a selected stack.')
