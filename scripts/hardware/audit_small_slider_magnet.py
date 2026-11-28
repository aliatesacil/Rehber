import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent volume-dipole/axis checks and nonlinear inverse stress tests."""
from pathlib import Path
import importlib.util,json,hashlib,itertools,math
import numpy as np
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/slider-magnetic-study';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
spec=importlib.util.spec_from_file_location('field_model',R/'scripts/hardware/study_slider_magnet.py');model=importlib.util.module_from_spec(spec);spec.loader.exec_module(model)
d=json.loads((O/'screen.json').read_text());assert all(sha(R/f)==h for f,h in d['source_sha256'].items())
# Different physical representation: volume integral of dipole moment density.
def volume_field(point,nr=18,nt=96,nz=16):
 u,w=np.polynomial.legendre.leggauss(nr);rad=(u+1)*.5;wr=w*.5
 a=(np.arange(nt)+.5)*2*np.pi/nt;z,wz=np.polynomial.legendre.leggauss(nz);z=z*.35;wz=wz*.35
 xx,zz,aa=np.meshgrid(rad,z,a,indexing='ij');sources=np.stack([xx*np.cos(aa),xx*np.sin(aa),zz],axis=-1).reshape(-1,3)
 weight=(wr[:,None,None]*rad[:,None,None]*wz[None,:,None]*np.ones((1,1,nt))*2*np.pi/nt).ravel()
 delta=np.asarray(point)-sources;r=np.linalg.norm(delta,axis=1)
 field=3*delta*delta[:,2,None]/r[:,None]**5;field[:,2]-=1/r**3
 return 1.345/(4*np.pi)*np.sum(field*weight[:,None],axis=0)
cross=[]
for point in [[0,0,-3.5],[1.2,0,-3.5],[4.5,.2,-3.5],[-6.75,-.1,-3.3]]:
 surface=model.disk_field(*point,radius=1,thickness=.7,br=1.345);independent=volume_field(point);error=float(np.max(np.abs(surface-independent)));assert error<1e-8
 cross.append({'point_mm':point,'max_surface_vs_volume_error_T':error})
axis=[]
for z in [1.5,3.5,10,100]:
 exact=1.345/2*((z+.35)/math.sqrt(1+(z+.35)**2)-(z-.35)/math.sqrt(1+(z-.35)**2))
 numeric=float(model.disk_field(0,0,-z,radius=1,thickness=.7,br=1.345)[2]);assert abs(numeric-exact)<1e-10
 axis.append({'axis_distance_from_center_mm':z,'analytic_Bz_T':exact,'numeric_Bz_T':numeric})
x=np.asarray(d['axis_position_mm']);f=np.asarray(d['small_magnet_comparison']['features_mT']);dif=f[:,:2]-f[:,2:]
angles=np.unwrap(np.arctan2(dif[:,0],dif[:,1]));assert (np.diff(angles)<0).all()
def inverse(features):
 diff=features[:,:2]-features[:,2:];a=np.arctan2(diff[:,0],diff[:,1]);mid=(angles[0]+angles[-1])/2;a=mid+(a-mid+np.pi)%(2*np.pi)-np.pi;valid=(a>=angles.min()-1e-12)&(a<=angles.max()+1e-12);return np.interp(a,angles[::-1],x[::-1]),valid
xi=np.linspace(-4.5,4.5,91);nom=model.observations(xi,2.5,[-2.25,2.25],radius=1,thickness=.7,br=1.345);est,valid=inverse(nom);assert valid.all()and np.max(np.abs(est-xi))<1e-10
order=np.random.default_rng(5273).permutation(len(xi));shuffled,sv=inverse(nom[order]);assert sv.all()and np.max(np.abs(shuffled-xi[order]))<1e-10
uniform=[]
for bx,bz in itertools.product([-.2,.2],repeat=2):
 est,v=inverse(nom+np.tile([bx,bz],2));err=float(np.abs(est-xi).max());assert err<1e-9
 uniform.append({'common_Bx_Bz_mT':[bx,bz],'max_inverse_position_error_mm':err})
gradient=[]
for gx,gz in itertools.product([-.05,.05],repeat=2):
 delta=np.array([gx*(-2.25+.10),gz*(-2.25),gx*(2.25+.10),gz*(2.25)])
 est,v=inverse(nom+delta);gradient.append({'project_Bx_Bz_gradient_mT_per_mm':[gx,gz],'max_in_calibration_range_error_mm':float(np.max(np.abs(est[v]-xi[v]))),'outside_angle_calibration_samples':int((~v).sum())})
offset=[]
for shifts in itertools.product([-.75,.75],repeat=4):
 est,v=inverse(nom+np.array(shifts));offset.append({'device_Bx_Bz_offsets_mT':shifts,'max_in_calibration_range_error_mm':float(np.max(np.abs(est[v]-xi[v]))),'outside_angle_calibration_samples':int((~v).sum())})
geometry=[];quad=[]
for radius,thickness,gap,alignment in itertools.product([.95,1.05],[.6,.8],[2.3,2.7],[-.05,.05]):
 actual=model.observations(xi-alignment,gap,[-2.25,2.25],radius,thickness,1.345,nr=12,nt=64)
 fine=model.observations(xi[[0,15,45,75,90]]-alignment,gap,[-2.25,2.25],radius,thickness,1.345)
 qerr=float(np.abs(actual[[0,15,45,75,90]]-fine).max());assert qerr<1e-7;quad.append(qerr)
 est,v=inverse(actual);geometry.append({'radius_mm':radius,'thickness_mm':thickness,'project_gap_mm':gap,'project_array_X_alignment_mm':alignment,'max_axis_field_at_vendor_Br_max_mT':float(np.abs(actual).max()*1.37/1.345),'max_in_calibration_range_error_mm':float(np.max(np.abs(est[v]-xi[v]))),'outside_angle_calibration_samples':int((~v).sum())})
max_geom=max(v['max_in_calibration_range_error_mm']for v in geometry);max_offset=max(v['max_in_calibration_range_error_mm']for v in offset)
assert max_geom>.05 and max_offset>.05
result={'status':'IDEAL_MAGNET_MODEL_CHECKED_CALIBRATION_AND_INTERFERENCE_REMAIN_UNQUALIFIED','independent_volume_integral_comparisons':cross,'axis_analytic_comparisons':axis,'geometry_quadrature_max_error_mT':max(quad),'active_X_element_offset_from_Z_mm_project_orientation':.10,'nonlinear_inverse_grid_step_mm':.01,'nonlinear_inverse_validation_points':91,'inverse_requires_angle_inside_calibration_range_no_output_clamp_accepted':True,'absolute_fixed_angle_branch_inversion_independent_of_sample_order':True,'uniform_field_cancellation_scenarios':uniform,'nonuniform_field_gradient_project_scenarios':gradient,'uncalibrated_offset_scenarios_from_A1_max_spec':offset,'geometry_tolerance_scenarios':geometry,'max_uncalibrated_geometry_inverse_error_mm':max_geom,'max_uncalibrated_offset_inverse_error_mm':max_offset,'uncalibrated_candidate_meets_0p05mm_start_drift_threshold':False,'noisy_or_distorted_global_inversion_qualified':False,'motor_steel_actual_field_hinge_magnet_and_package_pose_not_modeled':True,'physical_sensor_or_magnet_selected_for_production':False,'physical_test':False,'goal_complete':False,'source_sha256':{str(p.relative_to(R)):sha(p)for p in [Path(__file__),R/'scripts/hardware/study_slider_magnet.py',O/'screen.json']}}
(O/'small-candidate-check.json').write_text(json.dumps(result,indent=2)+'\n');print('Independent field integrals agree. Uncalibrated inverse errors:',max_geom,max_offset,'mm; NOT accepted as physical feedback.')
