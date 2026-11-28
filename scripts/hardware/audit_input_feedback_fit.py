import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent mesh dimensional/volume checks; no production fit claim."""
from pathlib import Path
import hashlib,json,math
import numpy as np,trimesh
R=Path(__file__).resolve().parents[2];M=R/'mechanical/v22-input-feedback';O=R/'hardware/v10/research/input-feedback-fit';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
meshes={p.stem:trimesh.load_mesh(p)for p in(M/'stl').glob('*.stl')}
def area(r):return 48*.5*r*r*math.sin(2*math.pi/48)
expected={'cup':area(1.3)*1.2-area(1.1)*1.,'cap':area(1.3)*.9+area(1.09)*.15,'seam':(area(1.3)-area(1.1))*.05,'topbond':area(1.15)*.15,'magnet':area(1)*.7,'magnet_max':area(1.05)*.8,'potting':area(1.1)*.9-area(1)*.7,'sensors':2*2.3*2.3*.5,'capacitors':2*1.4*1.4*.5}
for n,v in expected.items():assert abs(meshes[n].volume-v)<.0001,(n,meshes[n].volume,v)
for n in ['cup','cap','seam','topbond','magnet','magnet_max','potting']:
 v=meshes[n].vertices;local=v[:,:2]-[34,20.4]
 normals=np.array([[math.cos((i+.5)*2*math.pi/48),math.sin((i+.5)*2*math.pi/48)]for i in range(48)])
 assert (local@normals.T<=1.3*math.cos(math.pi/48)+1e-4).all(),n
 assert v[:,2].min()>=5.2-1e-6 and v[:,2].max()<=7.5+1e-6,n
sensor=meshes['sensors'];cap=meshes['capacitors'];mag=meshes['magnet'];maxmag=meshes['magnet_max'];cup=meshes['cup'];neckbottom=6.3
assert np.allclose(sensor.bounds,[[31.6,19.25,2.75],[38.4,21.55,3.25]],atol=1e-6)
assert np.allclose(mag.bounds,[[33,19.4,5.5],[35,21.4,6.2]],atol=1e-6)
assert np.allclose(maxmag.bounds,[[32.95,19.35,5.45],[35.05,21.45,6.25]],atol=1e-6)
assert np.allclose(cup.bounds,[[32.7,19.1,5.2],[35.3,21.7,6.4]],atol=1e-6)
required_radius=math.hypot(.824/2,1.316/2)+math.hypot(.338,.007);assert required_radius<1.15
old=json.loads((R/'hardware/v10/research/body-full354/independent-check.json').read_text());rigid_min=old['rigid_moving_global_min_Z_mm'];assert rigid_min==3.65
facts=json.loads((R/'hardware/v10/research/slider-magnetic-study/part-source-facts.json').read_text());assert facts['S02']['diameter_mm']==2 and facts['S02']['height_mm']==.7
f=[Path(__file__),M/'rehber_input_feedback.scad',M/'probe.scad',R/'hardware/v10/research/body-full354/independent-check.json',R/'hardware/v10/research/slider-magnetic-study/part-source-facts.json']+list((M/'stl').glob('*.stl'))
d={'status':'PASS_INDEPENDENT_DIMENSIONS_VOLUMES_AND_ENVELOPE_CONTAINMENT_ONLY','nominal_gap_from_mesh_bottom_to_project_active_Z_mm':float(mag.bounds[0,2]-3),'maximum_magnet_gap_from_mesh_bottom_to_project_active_Z_mm':float(maxmag.bounds[0,2]-3),'max_magnet_axial_clearance_floor_and_neck_mm':[float(maxmag.bounds[0,2]-5.4),float(neckbottom-maxmag.bounds[1,2])],'required_XY_halfwidth_about_nominal_Z_active_mm':required_radius,'reserved_XY_halfwidth_mm':1.15,'native_ASCII_STL_containment_numeric_allowance_mm':.0001,'active_position_and_mount_tolerances_included':False,'parent_continuous_rigid_min_Z_mm':rigid_min,'conditional_rigid_gap_above_sensor_reserves_mm':float(rigid_min-sensor.bounds[1,2]),'new_parts_contained_by_conservative_holder_sweep':True,'analytic_48_gon_volume_mm3':expected,'all358_fit':False,'guard_FPC_and_tolerance_continuous_proof':False,'mass_and_real_magnetic_field_verified':False,'physical_test':False,'goal_complete':False,'source_sha256':{str(p.relative_to(R)):sha(p)for p in f}}
(O/'independent-check.json').write_text(json.dumps(d,indent=2)+'\n');print('PASS independent volume, gap and conservative containment checks')
