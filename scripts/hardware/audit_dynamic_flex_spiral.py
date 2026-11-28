import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent Simpson integration and analytical shape-bound arithmetic."""
from pathlib import Path
import json,hashlib,math
import numpy as np,trimesh
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/dynamic-flex-spiral';p=O/'screen.json';d=json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert not(O/'review-manifest.json').exists(),'Frozen stage: create a new revision'
ri,ro=d['inner_outer_radius_mm'];delta=ro-ri;br=max(abs(x)for x in d['shape_coefficient_bracket_mm']);Tmin=2*math.pi-math.pi/8
# |sin(2πt)| <= (8π/3)t(1-t): on[0,1/4] sin<=2πt;
# on[1/4,1/2] sin<=1; reflect the other half.
K=6*delta+br*8*math.pi**2/3
radial_lower=6*delta-br*8*math.pi**2/3;derivative_margin=Tmin*Tmin*ri-2*K
assert radial_lower>0 and derivative_margin>0
# b=sin²πt, |b'/b|=2π|cotπt|, t(1-t)|cotπt|<=1/π.
# Hence ∂(speed)/∂c>0 since T²r>2K. This proves unique continuous
# coefficient root once length brackets are established, not just 93 roots.
t=np.linspace(0,1,8193);h=1/8192
errors=[];anchor_errors=[];tangent_errors=[]
def simpson(angle,c):
 T=2*math.pi+math.pi/8-math.radians(angle)
 r=ri+delta*t*t*(3-2*t)+c*np.sin(math.pi*t)**2
 rp=6*delta*t*(1-t)+c*math.pi*np.sin(2*math.pi*t)
 speed=np.sqrt(rp*rp+(r*T)**2)
 return h/3*(speed[0]+speed[-1]+4*speed[1:-1:2].sum()+2*speed[2:-1:2].sum())
for row in d['rows']:
 angle=math.radians(row['angle_deg']);T=2*math.pi+math.pi/8-angle;c=row['shape_coefficient_mm'];base=-math.pi/2-math.pi/8
 for tEnd,rEnd,expectedPhi in [(0.,ri,base+angle),(1.,ro,base+math.pi/8)]:
  phi=base+angle+T*tEnd;radius=ri+delta*tEnd*tEnd*(3-2*tEnd)+c*math.sin(math.pi*tEnd)**2
  dr=6*delta*tEnd*(1-tEnd)+c*math.pi*math.sin(2*math.pi*tEnd)
  actual=np.array([radius*math.cos(phi),radius*math.sin(phi)]);expected=np.array([rEnd*math.cos(expectedPhi),rEnd*math.sin(expectedPhi)])
  tangent=np.array([dr*math.cos(phi)-radius*T*math.sin(phi),dr*math.sin(phi)+radius*T*math.cos(phi)]);tangent/=np.linalg.norm(tangent)
  anchor_errors.append(float(np.linalg.norm(actual-expected)));tangent_errors.append(float(np.linalg.norm(tangent-[-math.sin(expectedPhi),math.cos(expectedPhi)])))
 value=float(simpson(row['angle_deg'],row['shape_coefficient_mm']));error=abs(value-d['neutral_length_mm']);assert error<1e-9;errors.append(error)
assert max(anchor_errors)<1e-12 and max(tangent_errors)<1e-12
low=float(simpson(0,-br));high=float(simpson(45,br));assert low<d['neutral_length_mm']<high
radius=ro+d['project_thickness_mm']/2
global_bounds=[[d['strip_X_interval_mm'][0],25.1-radius,6.35-radius],[d['strip_X_interval_mm'][1],25.1+radius,6.35+radius]]
assert all(v>=0 for v in global_bounds[0])and all(v<=limit for v,limit in zip(global_bounds[1],[47,41,9.85]))
vols=[]
for row in d['meshes']:
 q=R/row['path'];assert sha(q)==row['SHA256'];m=trimesh.load_mesh(q);assert m.is_watertight and m.is_winding_consistent and m.volume>0 and(m.area_faces>1e-12).all()
 assert np.all(m.bounds[0]>=np.array(global_bounds[0])-1e-5)and np.all(m.bounds[1]<=np.array(global_bounds[1])+1e-5)
 ideal=d['neutral_length_mm']*d['strip_width_mm']*d['project_thickness_mm'];assert abs(m.volume-ideal)<.001
 vols.append({'angle_deg':row['angle_deg'],'native_volume_mm3':float(m.volume),'ideal_extruded_offset_strip_volume_mm3':ideal})
files=[Path(__file__),p]+[R/r['path']for r in d['meshes']]
result={'status':'PASS_NEUTRAL_LENGTH_TANGENCY_AND_SHAPE_EXISTENCE_ONLY','Simpson_max_length_error_mm':max(errors),'max_endpoint_anchor_error_mm':max(anchor_errors),'max_unit_tangent_vector_error':max(tangent_errors),'radial_derivative_lower_coefficient_mm':radial_lower,'positive_length_wrt_shape_derivative_margin':derivative_margin,'bracket_length_margins_mm':[d['neutral_length_mm']-low,high-d['neutral_length_mm']],'unique_continuous_shape_root_all_0_to45_with_bracket':True,'continuous_dynamic_section_global_bound_mm':global_bounds,'dynamic_section_within_closed47x41x9p85_only_not_complete_body_fit':True,'no_claim_copper_strain_fatigue_or_full_collision_free_motion':True,'mesh_volumes':vols,'physical_test':False,'goal_complete':False,'source_sha256':{str(q.relative_to(R)):sha(q)for q in files}}
(O/'independent-check.json').write_text(json.dumps(result,indent=2)+'\n');print('Independent Simpson error',max(errors),'mm;shape derivative margin',derivative_margin)
