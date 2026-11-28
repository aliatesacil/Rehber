#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Check requested geometry and requirement envelopes. Overall feasibility stays UNVERIFIED."""
from pathlib import Path
import json,subprocess,tempfile
import numpy as np
import trimesh
root=Path(__file__).resolve().parents[2];f=root/'mechanical/v09';d=json.loads((f/'interface.json').read_text());parts={}
for name in ['base','lid','window','button','board','strap_short','strap_long','buckle','keeper']:
 m=trimesh.load(f/f'stl/{name}.stl');assert m.is_watertight and m.volume>0,name
 parts[name]={'watertight':True,'volume_mm3':round(float(m.volume),3),'bounds_mm':m.bounds.tolist()}
assert np.allclose(np.array(parts['base']['bounds_mm'])[1],[47,41,8.65],atol=.001)
assert np.allclose(np.array(parts['base']['bounds_mm'])[0],[0,0,0],atol=.001)
assert np.isclose(parts['lid']['bounds_mm'][1][2]+8.65,9.85)
assert np.isclose(parts['strap_short']['bounds_mm'][1][0],55)
assert np.isclose(parts['strap_long']['bounds_mm'][1][0],145)
items=d['items']+[dict(ref='PCB',origin=[2,2,4.45],size=[43,37,.6])]
for i,a in enumerate(items):
 for b in items[i+1:]:
  p=np.array(a['origin']);q=np.array(b['origin']);ps=np.array(a['size']);qs=np.array(b['size'])
  assert not np.all(np.minimum(p+ps,q+qs)-np.maximum(p,q)>1e-6),(a['ref'],b['ref'])
with tempfile.TemporaryDirectory(prefix='rehber-v09-') as t:
 o=Path(t)/'collision.stl';run=subprocess.run(['openscad','-o',str(o),str(f/'collision_check.scad')],capture_output=True,text=True)
 (f/'reports/collision-build.txt').write_text(run.stdout+run.stderr)
 assert not o.exists() and 'Current top level object is empty' in run.stderr,run.stderr
 assert 'WARNING' not in run.stderr and 'ERROR' not in run.stderr,run.stderr
# Mass allowances, not fabricated product mass. Envelope volume cannot verify sourced mass.
alloc=[('shell lid glass seals and assembly hardware',9),('PCB all electronic components and RF shielding',8),('protected battery pack and NTC',9),('camera with flex',2.5),('speaker',2),('two actuators',2),('three antennas and RF flex',1.5),('short long strap and keeper',12),('closure',4)]
allocated=sum(x[1] for x in alloc);reserve=60-allocated;assert reserve>0
cad_masses={'PC_shell_and_lid_g':(parts['base']['volume_mm3']+parts['lid']['volume_mm3'])*1.2/1000,'silicone_straps_and_keeper_g':sum(parts[n]['volume_mm3'] for n in ['strap_short','strap_long','keeper'])*1.12/1000,'metal_buckle_envelope_g':parts['buckle']['volume_mm3']*8/1000}
assert cad_masses['PC_shell_and_lid_g']<9 and cad_masses['silicone_straps_and_keeper_g']<12 and cad_masses['metal_buckle_envelope_g']<4
report={'geometry_checks':'PASS for declared requirement envelopes ONLY','requested_body_mm':d['body_mm'],'requested_mass_limit_g':60,'parts':parts,'electronics_pairwise_envelope_check':True,'PCB_vs_shell_included':True,'nominal_battery_PCB_clearance_mm':.4,'nominal_camera_lid_clearance_mm':.4,'old_v08_camera_interference_if_stack_retained_mm':.45,'old_battery_fits_by_dimensions':False,'envelopes_vs_shell_intersection':'empty','old_battery_volume_mm3':60*38*7,'entire_new_body_bounding_volume_mm3':47*41*9.85,'candidate_battery_envelope_volume_mm3':37*30*2.95,'weight_budget_g':dict(alloc),'allocated_g':allocated,'unallocated_margin_g':reserve,'CAD_density_based_estimates':cad_masses,'density_assumptions_g_cm3':{'PC':1.2,'silicone':1.12,'steel':8},'actual_complete_mass_g':None,'target_achieved':False,'fit_qualified':False,'limitations':d['critical_unresolved']}
(f/'reports/feasibility.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k!='parts'},indent=2))
