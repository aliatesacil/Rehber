#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Nominal v07 geometry + explicit assumed-mass balance. No physical qualification."""
from pathlib import Path
import json,re
import numpy as np
import trimesh
root=Path(__file__).resolve().parents[2];folder=root/'mechanical/v07'; rows=[];solids={}
def add(name,m,xyz,variation=.2):
 rows.append(dict(name=name,mass_g=float(m),min_g=float(m*(1-variation)),max_g=float(m*(1+variation)),center_mm=list(map(float,xyz))))
def xyz(v):return np.array([96-v[1],v[0],v[2]])
def solid(name,density,shift=(0,0,0),rotation=False,quantity=1):
 mesh=trimesh.load(folder/f'stl/{name}.stl');assert mesh.is_watertight and mesh.volume>0,name
 solids[name]={'watertight':True,'volume_mm3':round(float(mesh.volume),2),'bounds_mm':mesh.bounds.tolist()}
 center=mesh.center_mass
 if rotation:center=np.array([-center[1],center[0],center[2]])
 add(name,mesh.volume*density/1000*quantity,center+np.array(shift),.1)
 return mesh
solid('base',1.20);solid('lid',1.20,(0,0,42));solid('carrier',1.20);solid('liner',1.12,(-1,-1,-2));solid('gasket',1.12)
for name,d,z in [('camera_ring',1.20,47),('camera_glass',2.50,45.48),('camera_seal',1.12,44.375)]:solid(name,d,(70,56,z))
for name in ['button','button_carrier']:
 mesh=trimesh.load(folder/f'stl/{name}.stl');assert mesh.is_watertight and mesh.volume>0
 solids[name]={'watertight':True,'volume_mm3':float(mesh.volume)}
 for pos in ([74,21],[23,21]):add(name,mesh.volume*(1.12 if name=='button' else 1.20)/1000,np.array([*pos,42 if name=='button' else 40])+np.array([-mesh.center_mass[1],mesh.center_mass[0],mesh.center_mass[2]]),.1)
# These are planning assumptions, NOT manufacturer mass specifications or measurements.
for name,m,center,variation in [
 ('main PCB populated excluding large modules',17,[43,48,17.5],.3),('nRF module',3,[26,26,22.2],.4),('camera MCU and lens',6,[56,26,25],.4),('LTE module',4,[56,57,17.4],.4),
 ('GNSS PCB and patch',11,[43,65,31.5],.35),('1500mAh reserved battery',32,[43,48,9.5],.25),('Qi reserved module',8,[43,65,4],.2),('speaker reservation',3,[65,69,39.7],.4),('LTE antenna',1,[72.5,61,31.5],.5),
 ('left motor',2,[43,87,4],.3),('right motor',2,[43,9,4],.3),('wires connectors membranes adhesive',8,[43,48,22],.5),('fasteners and screw bars',8,[43,48,20],.4)]:add(name,m,xyz(center),variation)
masses=np.array([r['mass_g'] for r in rows]);centers=np.array([r['center_mm'] for r in rows]);total=masses.sum();com=(masses[:,None]*centers).sum(axis=0)/total
# Exact extrema of weighted mean for independent mass intervals, fixed mass centers.
lo=np.array([r['min_g'] for r in rows]);hi=np.array([r['max_g'] for r in rows])
def extreme(axis,maximize):
 a,b=float(centers[:,axis].min()),float(centers[:,axis].max())
 for _ in range(70):
  t=(a+b)/2;delta=centers[:,axis]-t
  m=np.where(delta>0,hi if maximize else lo,lo if maximize else hi)
  if np.sum(m*delta)>0:a=t
  else:b=t
 return (a+b)/2
intervals=[[extreme(i,False),extreme(i,True)] for i in range(3)]
# Two vertical supports at screw-bar centers; this is not a wrist pressure model.
right=(com[0]+6)/108;left=1-right
straps={}
for name in ['strap_short','strap_long']:
 mesh=trimesh.load(folder/f'stl/{name}.stl');assert mesh.is_watertight and mesh.volume>0
 straps[name]={'watertight':True,'volume_mm3':float(mesh.volume),'estimated_g_density_1_12':float(mesh.volume*1.12/1000)}
# Full nominal electronic envelope pair check, in unrotated v05 local frame.
envelopes=[]
s=(root/'mechanical/v05/components.scad').read_text()
for a,b,ref in re.findall(r'translate\(\[([^]]+)\]\)cube\(\[([^]]+)\]\); // (\w+)',s):
 envelopes.append((ref,np.array(list(map(float,a.split(',')))),np.array(list(map(float,b.split(','))))))
assert len(envelopes)==103
for name,origin,size in [('main PCB',[13,13,15],[60,70,1.2]),('GNSS PCB',[18,40,28],[50,50,1]),('patch',[35.25,57.25,29],[15.5,15.5,6.8]),('battery',[13,29,6],[60,38,7]),('Qi',[19,49,3],[48,32,2]),('speaker',[55,61.5,37.7],[20,15,4]),('LTE antenna',[70,42,31],[5,38,1]),('motor right',[38,4,2.5],[10,10,3]),('motor left',[38,82,2.5],[10,10,3]),('lens',[52,22,32.2],[8,8,3])]:envelopes.append((name,np.array(origin),np.array(size)))
for i,(name,a,size) in enumerate(envelopes):
 for other,b,bs in envelopes[i+1:]:
  penetration=np.minimum(a+size,b+bs)-np.maximum(a,b)
  assert not np.all(penetration>1e-6),(name,other,penetration)
report={'scope':'Nominal CAD only; mass assumptions, fixed component centers; no physical tests','body_mm':[96,86,47],'including_lugs_mm':[116,86,47],'max_height_with_liner_and_button_mm':51.3,'parts':solids,'strap_parts':straps,'electronic_envelopes_pair_checked':len(envelopes),'gnss_lid_gap_mm':6.2,'smallest_GNSS_carrier_header_gap_mm':.3,'battery_swelling_gap_mm':2,'battery_Qi_gap_mm':1,'button_nominal_gap_mm':.45}
(folder/'reports/geometry.json').write_text(json.dumps(report,indent=2)+'\n')
balance={'scope':'CASE ASSEMBLY excluding strap halves, keeper and buckle. Static two-support vertical reactions only; no wrist contact pressure prediction.','density_assumptions_g_cm3':{'PC':1.20,'silicone':1.12,'glass':2.50},'items':rows,'case_mass_g':round(float(total),1),'case_mass_interval_g':[round(float(lo.sum()),1),round(float(hi.sum()),1)],'center_of_mass_mm':com.round(3).tolist(),'geometric_center_xy_mm':[48,43],'offset_xy_mm':(com[:2]-[48,43]).round(3).tolist(),'center_bounds_for_assumed_mass_intervals_mm':intervals,'nominal_left_right_load_percent':[round(left*100,2),round(right*100,2)],'left_load_interval_percent':[(1-(intervals[0][1]+6)/108)*100,(1-(intervals[0][0]+6)/108)*100],'limitations':'Mass values and densities are assumptions. Unknown spatial distribution, battery SKU, wire routing, closure mass, body motion and skin compliance are not bounded. Equal skin pressure is NOT established.'}
# Total worn-mass planning budget, including asymmetric strap halves and closure.
closure={}
for name,density in [('buckle',8.0),('keeper',1.12)]:
 mesh=trimesh.load(folder/f'stl/{name}.stl');assert mesh.is_watertight and mesh.volume>0
 closure[name]={'mass_g':float(mesh.volume*density/1000),'density_assumed_g_cm3':density,'watertight':True,'scope':'Closure envelope, no validated retention mechanism'}
strap_mass=sum(v['estimated_g_density_1_12'] for v in straps.values());closure_mass=sum(v['mass_g'] for v in closure.values())
old_geom=json.loads((root/'mechanical/v06/reports/geometry.json').read_text());old_balance=json.loads((root/'mechanical/v06/reports/balance.json').read_text())
old_strap_mass=sum(v['estimated_g_density_1_12'] for v in old_geom['strap_parts'].values())
full=float(total+strap_mass+closure_mass);old_full=old_balance['case_mass_g']+old_strap_mass+closure_mass
balance['closure']=closure
balance['worn_mass_estimate_g']=round(full,1)
balance['strap_halves_mass_g']=round(strap_mass,1)
balance['closure_mass_g']=round(closure_mass,1)
balance['worn_mass_interval_g']=[round(float(lo.sum()+.8*strap_mass+.7*closure_mass),1),round(float(hi.sum()+1.2*strap_mass+1.3*closure_mass),1)]
balance['comparison_v06']={'case_g':old_balance['case_mass_g'],'case_reduction_percent':round((1-total/old_balance['case_mass_g'])*100,1),'worn_g_with_same_closure_assumption':round(old_full,1),'worn_reduction_percent':round((1-full/old_full)*100,1)}
balance['asymmetric_strap_balance_note']='Case-only reaction calculation above. Asymmetric straps wrap around wrist; flat CAD strap COM is not the worn COM. No closed-wrist load/pressure model.'
(folder/'reports/balance.json').write_text(json.dumps(balance,indent=2)+'\n')
print(json.dumps({k:v for k,v in balance.items() if k!='items'},indent=2))
print('PASS: closed STL parts and nominal electronics pairwise envelope checks')
