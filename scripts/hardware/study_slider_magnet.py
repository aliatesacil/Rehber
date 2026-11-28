import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Finite cylindrical magnet surface-charge model; ideal feasibility, not FEM."""
from pathlib import Path
import json,math,hashlib
import numpy as np
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/slider-magnetic-study';O.mkdir(exist_ok=True)
def disk_field(x,y,z,radius=1.5,thickness=1.,br=1.395,nr=24,nt=128):
 x,y,z=np.broadcast_arrays(x,y,z);shape=x.shape;p=np.stack([x.ravel(),y.ravel(),z.ravel()],axis=1)
 nodes,w=np.polynomial.legendre.leggauss(nr);rad=(nodes+1)*radius/2;w=w*radius/2
 phi=(np.arange(nt)+.5)*2*np.pi/nt
 xx=(rad[:,None]*np.cos(phi)).ravel();yy=(rad[:,None]*np.sin(phi)).ravel();weight=np.repeat(w*rad,nt)*2*np.pi/nt
 out=[]
 for start in range(0,len(p),64):
  result=np.zeros((len(p[start:start+64]),3))
  for sign in [-1,1]:
   surface=np.stack([xx,yy,np.full(len(xx),sign*thickness/2)],axis=1)
   d=p[start:start+64,None,:]-surface[None,:,:];dist=np.linalg.norm(d,axis=2)
   result+=sign*np.sum(d*(weight[None,:]/dist**3)[:,:,None],axis=1)
  out.append(br/(4*np.pi)*result)
 return np.concatenate(out).reshape(*shape,3)
def observations(pos,gap,centers,radius=1.5,thickness=1.,br=1.395,nr=24,nt=128):
 # Project orientation: each X element is +0.10mm from its Z element.
 # Centers below denote Z active points, not package centers. Register axis
 # polarity / die location must be transformed by the eventual calibration.
 channels=[]
 for c in centers:
  bx=disk_field(pos-c-.10,0,-gap-thickness/2,radius,thickness,br,nr,nt)[:,0]
  bz=disk_field(pos-c,0,-gap-thickness/2,radius,thickness,br,nr,nt)[:,2]
  channels.extend([bx,bz])
 return np.stack(channels,axis=1)*1000 # mT
def screen():
 facts=json.loads((O/'part-source-facts.json').read_text());assert facts['S02']['Br_T']==[1.32,1.37]and facts['TI']['range0_typical_noise_uT_X_Z_low_noise_avg32']==[16,9]
 x=np.linspace(-4.5,4.5,901);rows=[];data={}
 for gap in [2.,2.5,3.,3.5]:
  for centers in [[0],[-2.25,2.25]]:
   f=observations(x,gap,centers);derivative=np.gradient(f,x,axis=0,edge_order=2)
   # Weighted local inverse sensitivity: each axis has independent typical
   # RMS noise16uT X /9uT Z (A1, averaged, low-noise). NOT a hard error bound.
   noise=np.tile([.016,.009],len(centers));information=np.sum((derivative/noise)**2,axis=1)
   local_sigma=1/np.sqrt(information);name=f'n{len(centers)}-gap{gap}'
   # A bounded common uniform X/Z disturbance is a separate project scenario.
   # Linearized bias uses the least-squares tangent projection only.
   worst=0
   for dx in [-.2,.2]:
    for dz in [-.2,.2]:
     err=np.tile([dx,dz],len(centers));num=np.sum(derivative*err/noise**2,axis=1)
     worst=max(worst,float(np.max(np.abs(num/information))))
   rows.append({'name':name,'gap_to_active_point_mm_project':gap,'sensor_X_centers_mm':centers,'max_axis_field_mT':float(np.abs(f).max()),'max_local_1sigma_position_noise_mm_typical':float(local_sigma.max()),'max_local_3sigma_position_noise_mm_typical':float(3*local_sigma.max()),'project_uniform_bias_0p2mT_max_linearized_error_mm':worst,'A1_typical37mT_linear_range_exceeded':bool(np.abs(f).max()>37),'A1_project30mT_headroom_exceeded':bool(np.abs(f).max()>30)})
   data[name]={'features_mT':f.tolist(),'local_sigma_mm':local_sigma.tolist()}
   print(name,rows[-1],flush=True)
 # Differential array rejects a perfectly uniform static field mathematically.
 # It does not reject local motor steel/fields or unequal per-device offsets.
 f=observations(x,3.,[-2.25,2.25]);diff=f[:,:2]-f[:,2:];angle=np.unwrap(np.arctan2(diff[:,0],diff[:,1]));dd=np.gradient(diff,x,axis=0,edge_order=2);noise=np.sqrt(2)*np.array([.016,.009]);sigma=1/np.sqrt(np.sum((dd/noise)**2,axis=1))
 differential={'sensor_X_centers_mm':[-2.25,2.25],'gap_mm':3.,'unwrapped_angle_span_deg':float(np.degrees(angle[-1]-angle[0])),'angle_strictly_monotonic_on_grid':bool((np.diff(angle)>0).all()or(np.diff(angle)<0).all()),'max_local_3sigma_position_noise_mm_typical':float(3*sigma.max()),'uniform_external_field_cancels_only_if_equal_at_both_active_points':True}
 small_rows=[];small_features=None
 for gap in [2.5,3.,3.5]:
  sf=observations(x,gap,[-2.25,2.25],radius=1,thickness=.7,br=1.345);sd=sf[:,:2]-sf[:,2:];sa=np.unwrap(np.arctan2(sd[:,0],sd[:,1]));der=np.gradient(sd,x,axis=0,edge_order=2)
  sig=1/np.sqrt(np.sum((der/(np.sqrt(2)*np.array([.016,.009])))**2,axis=1))
  small_rows.append({'gap_mm':gap,'max_axis_field_mT':float(np.abs(sf).max()),'max_local_3sigma_position_noise_mm_typical':float(3*sig.max()),'angle_span_deg':float(np.degrees(sa[-1]-sa[0])),'angle_monotonic_on_grid':bool((np.diff(sa)<0).all())})
  if gap==2.5:small_features=sf.tolist()
 small={'magnet_candidate':'S-02-0.7-N, N45 axial','nominal_diameter_thickness_mm':[2,.7],'vendor_dimension_tolerance_mm':.1,'vendor_Br_range_T':[1.32,1.37],'Br_T_project_midpoint':1.345,'vendor_nominal_magnet_mass_g':.0167,'sensor_centers_X_mm':[-2.25,2.25],'preferred_project_gap_mm':2.5,'rows':small_rows,'features_mT':small_features,'preferred_for_lower_magnet_envelope_and_mass_and_range_headroom_only':True,'production_or_feedback_qualification':False}
 d={'status':'IDEAL_FINITE_DISK_FIELD_AND_LOCAL_NOISE_SCREEN_NOT_CALIBRATED_SENSOR','magnet_candidate':'S-03-01-N, NdFeB N48 axial','nominal_diameter_thickness_mm':[3.,1.],'nominal_Br_T_project_midpoint':1.395,'vendor_Br_range_T':[1.37,1.42],'vendor_dimension_tolerance_mm':.1,'vendor_nominal_magnet_mass_g':.0537,'magnet_retention_not_qualified':True,'sensor_candidate':'TMAG3001A1YBGR','noise_typical_not_guaranteed_and_not_complete_error_budget':True,'project_X_element_offset_from_each_Z_element_mm':.10,'coordinates_are_active_points_not_package_centers':True,'A1_low_noise_averaging32_used_for_noise_only':True,'geometry_sample_count':len(x),'input_stroke_mm':9,'screen_rows':rows,'small_magnet_comparison':small,'differential_array':differential,'axis_position_mm':x.tolist(),'features':data,'motor_steel_hinge_magnet_and_external_field_physical_map_available':False,'global_uniqueness_or_full_position_error_qualified':False,'PCB_or_3D_layout_changed':False,'physical_test':False,'goal_complete':False,'source_sha256':{str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest()for p in [Path(__file__),O/'part-source-facts.json']}}
 (O/'screen.json').write_text(json.dumps(d,indent=2)+'\n')
if __name__=='__main__':screen()
