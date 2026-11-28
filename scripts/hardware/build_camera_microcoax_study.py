import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Microcoax feasibility study: actual port map, stress-sized power budget and sampled envelope."""
from pathlib import Path
import os,json,csv,io,math,hashlib,xml.etree.ElementTree as E
os.environ.setdefault('XDG_CONFIG_HOME','/tmp/camera-microcoax-config')
import pcbnew as p
import numpy as np,trimesh
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/camera-microcoax-study';O.mkdir(exist_ok=True)
M=R/'mechanical/v33-camera-microcoax';(M/'stl').mkdir(parents=True,exist_ok=True)
assert not(O/'review-manifest.json').exists()
main=R/'hardware/v10/research/wider-modem-power';moving=R/'hardware/v10/research/compact-moving-camera'
inputs=[Path(__file__),main/'netlist.xml',moving/'netlist.xml',main/'rehber-v38-wider-modem-power.kicad_pcb',moving/'rehber-compact-moving-camera.kicad_pcb']
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
def nodes(path):
 return {(q.get('ref'),q.get('pin')):n.get('name')for n in E.parse(path).getroot().findall('./nets/net')for q in n.findall('node')}
H,C=nodes(inputs[1]),nodes(inputs[2]);nets=['BRIDGE_3V3','GND','BRIDGE_UART_RX','BRIDGE_UART_TX']
assert [H[('J1702',str(i))]for i in range(1,5)]==nets
assert [C[('J1801',str(i))]for i in range(1,5)]==nets
assert C[('U1801','44')]=='BRIDGE_UART_RX'and C[('U1801','43')]=='BRIDGE_UART_TX'
core_reference_ohm_m=15.55;project_R_factor=1.2;length_m=.04;current=.6;budget_V=.1
project_thermal_R_factor=1.25
leg_count=next(n for n in range(2,65)if core_reference_ohm_m*project_R_factor*length_m*project_thermal_R_factor*2/(n-1)*current<=budget_V)
assert leg_count==13
coax_count=2*leg_count+2;mapping=[]
for i in range(1,coax_count+1):
 pin=1 if i<=leg_count else 2 if i<=2*leg_count else i-2*leg_count+2
 mapping.append({'coax':i,'core_net':nets[pin-1],'host_ref':'J1702','host_pin':pin,'moving_ref':'J1801','moving_pin':pin,'shield_both_ends_net':'GND','shield_return_resistance_NOT_credited':True})
out=io.StringIO();w=csv.writer(out);w.writerow(mapping[0].keys());w.writerows(row.values()for row in mapping);(O/'core-map.csv').write_text(out.getvalue())
mainboard=p.LoadBoard(str(inputs[3]));camboard=p.LoadBoard(str(inputs[4]))
h=next(f for f in mainboard.GetFootprints()if f.GetReference()=='J1702');c=next(f for f in camboard.GetFootprints()if f.GetReference()=='J1801')
host_xy=[p.ToMM(v)-100 for v in h.GetPosition()];cam_xy=[p.ToMM(v)for v in c.GetPosition()]
host_pads={q.GetNumber():[p.ToMM(v)-100 for v in q.GetPosition()]for q in h.Pads()}
assert host_xy==[300.,-66.]
# A new envelope uses the old hinge axis and phase; endpoints/leads are not joined to these ports.
ri,ro,diameter,pitch=2.15,3.4,.24,.24;width=coax_count*pitch;phase=math.radians(247.5)
q,w=np.polynomial.legendre.leggauss(256);q=(q+1)/2;w=w/2
def curve(t,a,c):
 T=2*math.pi+math.pi/8-math.radians(a);phi=-math.pi/2-math.pi/8+math.radians(a)+T*t+phase
 r=ri+(ro-ri)*(3*t*t-2*t**3)+c*np.sin(math.pi*t)**2
 dr=6*(ro-ri)*t*(1-t)+c*math.pi*np.sin(2*math.pi*t)
 ddr=6*(ro-ri)*(1-2*t)+2*c*math.pi**2*np.cos(2*math.pi*t)
 return T,phi,r,dr,ddr
def length(a,c):
 T,_,r,dr,_=curve(q,a,c);return float(np.dot(w,np.hypot(dr,r*T)))
L=length(22.5,0);rows=[];meshes=[];poses=[0.,11.25,22.5,33.75,45.]
for angle in sorted(set(np.linspace(0,45,91))|set(poses)):
 lo,hi=-.38,.38;assert length(angle,lo)<L<length(angle,hi)
 for _ in range(55):
  coeff=(lo+hi)/2
  if length(angle,coeff)<L:lo=coeff
  else:hi=coeff
 coeff=(lo+hi)/2;t0=np.linspace(0,1,8193);T,phi,r,dr,ddr=curve(t0,angle,coeff)
 v=np.hypot(dr,r*T);k=np.abs(T*(r*r*T*T+2*dr*dr-r*ddr))/v**3
 inner=float(1/k.max())-diameter/2
 assert inner>=2. and dr.min()>=-1e-8 and r.min()>=ri-1e-8 and r.max()<=ro+1e-8
 assert abs(length(angle,coeff)-L)<1e-9
 rows.append({'angle_deg':float(angle),'shape_coefficient_mm':coeff,'neutral_length_mm':length(angle,coeff),'sampled_inner_surface_bend_radius_mm':inner})
 if angle not in poses:continue
 arc=np.concatenate([[0],np.cumsum((v[:-1]+v[1:])*.5/8192)]);arc*=L/arc[-1]
 t=np.interp(np.linspace(0,L,1025),arc,t0);T,phi,r,dr,_=curve(t,angle,coeff)
 y=25.1+r*np.cos(phi);z=6.35+r*np.sin(phi);dy=dr*np.cos(phi)-r*T*np.sin(phi);dz=dr*np.sin(phi)+r*T*np.cos(phi);speed=np.hypot(dy,dz)
 vertices=[]
 for yy,zz,ny,nz in zip(y,z,-dz/speed,dy/speed):
  for x,side in [(28.45-width/2,-1),(28.45+width/2,-1),(28.45+width/2,1),(28.45-width/2,1)]:vertices.append([x,yy+side*diameter/2*ny,zz+side*diameter/2*nz])
 faces=[]
 for j in range(len(t)-1):
  for k in range(4):a=4*j+k;b=4*j+(k+1)%4;faces.extend([[a,b,b+4],[a,b+4,a+4]])
 faces.extend([[0,2,1],[0,3,2]]);n=4*(len(t)-1);faces.extend([[n,n+1,n+2],[n,n+2,n+3]])
 mesh=trimesh.Trimesh(vertices=vertices,faces=faces,process=True)
 if mesh.volume<0:mesh.invert()
 assert mesh.is_watertight and mesh.is_winding_consistent
 path=M/'stl'/('coil_'+str(float(angle)).replace('.','p')+'.stl');mesh.export(path)
 if angle==0:assert mesh.bounds[0,2]>=0 and mesh.bounds[1,2]<=9.85
 meshes.append({'angle_deg':float(angle),'path':str(path.relative_to(R)),'SHA256':sha(path),'bounds_mm':mesh.bounds.tolist()})
# A 40mm ASSEMBLY LENGTH is a design budget, not measured/routed tail length.
states=[]
for factor in [1.,project_thermal_R_factor]:
 for supply,ground in [(leg_count,leg_count),(leg_count-1,leg_count),(leg_count,leg_count-1),(leg_count-1,leg_count-1)]:
  loop=core_reference_ohm_m*project_R_factor*length_m*factor*(1/supply+1/ground);drop=current*loop
  assert drop<=budget_V
  states.append({'project_thermal_resistance_multiplier':factor,'power_centers_intact':supply,'ground_centers_intact':ground,'loop_R_project_ohm':loop,'drop_at_project_0p6A_V':drop,'cable_loss_at_project_0p6A_W':current**2*loop})
fixed_y=25.1+ro*math.cos(math.radians(157.5))
host_to_dynamic_XY_lower_bound=min(math.hypot(x-min(max(x,28.45-width/2),28.45+width/2),y-fixed_y)for x,y in host_pads.values())
assert host_to_dynamic_XY_lower_bound>40
report={'status':'ACTUAL_PORT_MAP_AND_VENDOR_REFERENCED_MICROCOAX_STUDY_NOT_CONNECTED_OR_ADOPTED',
 'candidate_wire':'Proterial 5461-115','reference_URL':'https://usa.proterial.com/wp-content/uploads/PCA-HPMS-Catalog.pdf',
 'reference_pages_1_based':[5,6,7],'wire_reference_nominal_OD_mm':.20,'project_OD_and_pitch_mm':diameter,
 'vendor_test_is_single_microcoax_46AWG7strand_R2mm_500kplus_cycles_NOT_this_assembly':True,
 'reference_DCR_note':'product table gives 15.55 ohm/m while performance example gives 14.5; use 15.55 plus project margin, not guaranteed maximum',
 'core_map':mapping,'coax_count':coax_count,'parallel_centers_per_power_leg':leg_count,'functional_nets':nets,'UART_names_relative_to_moving_bridge_NOT_crossed_by_name':True,
 'assumed_total_cable_length_mm':40,'dynamic_neutral_length_mm':L,'remaining_length_budget_for_both_leads_mm':40-L,
 'power_project_current_A':current,'project_voltage_drop_allocation_V':budget_V,'project_reference_DCR_multiplier':project_R_factor,'project_thermal_R_multiplier_NOT_manufacturer_TCR':project_thermal_R_factor,'power_cases':states,
 'current_ampacity_temperature_contacts_source_rail_transient_and_far_end_voltage_NOT_qualified':True,
 'reference_host_power_stage_min_current_limit_conflict_NOT_resolved':'Existing bridge host review records TPS22950 min380mA; 0.6A cable example does not qualify that source',
 'host_native_FP_center_body_XY_mm':host_xy,'host_native_pad_body_XY_mm':host_pads,'moving_native_FP_center_board_XY_mm':cam_xy,
 'host_to_fixed_dynamic_anchor_XY_lower_bound_mm':host_to_dynamic_XY_lower_bound,
 'current_host_port_OUTSIDE_body_and_40mm_budget_NOT_connected_to_actual_ports':True,
 'strip_width_mm':width,'ribbon_is_conservative_round_wire_group_envelope_not_a_bonded_FPC':True,
 'sampled_angles':len(rows),'minimum_sampled_inner_bend_radius_mm':min(r['sampled_inner_surface_bend_radius_mm']for r in rows),
 'continuous_all_angle_material_or_fatigue_certificate_NOT_claimed':True,'rows':rows,'meshes':meshes,
 'actual_terminations_clamps_leads_power_heat_signal_integrity_and_mass_NOT_selected':True,
 'main_KiCad_and_firmware_NOT_modified':True,'source_sha256':{str(f.relative_to(R)):sha(f)for f in inputs},'physical_test':False,'goal_complete':False}
(O/'study.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'sampled_angles':len(rows),'Rmin_inner_mm':report['minimum_sampled_inner_bend_radius_mm'],'dynamic_length_mm':L,'port_XY_lower_bound_mm':host_to_dynamic_XY_lower_bound}))
