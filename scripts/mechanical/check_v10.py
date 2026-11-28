#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Verify only geometry and arithmetic; never certify actual hardware from blocks."""
from pathlib import Path
import json,subprocess,tempfile
import numpy as np,trimesh
r=Path(__file__).resolve().parents[2];f=r/'mechanical/v10';d=json.loads((f/'interface.json').read_text());parts={}
for name in ['base','lid','board','window','button','strap_short','strap_long','buckle','keeper']:
 m=trimesh.load(f/f'stl/{name}.stl');assert m.is_watertight and m.volume>0,name
 parts[name]=dict(volume_mm3=float(m.volume),bounds_mm=m.bounds.tolist())
assert np.allclose(parts['base']['bounds_mm'],[[0,0,0],[47,41,9.7]],atol=.001)
assert np.isclose(parts['lid']['bounds_mm'][1][2]+9.7,10.7)
assert np.isclose(parts['strap_short']['bounds_mm'][1][0],55)
assert np.isclose(parts['strap_long']['bounds_mm'][1][0],145)
for i,a in enumerate(d['items']):
 for b in d['items'][i+1:]:
  p=np.array(a['origin']);q=np.array(b['origin']);ps=np.array(a['size']);qs=np.array(b['size'])
  assert not np.all(np.minimum(p+ps,q+qs)-np.maximum(p,q)>1e-6),(a['ref'],b['ref'])
boolean={}
with tempfile.TemporaryDirectory(prefix='rehber-v10-') as t:
 for name,objects in [('shell','shell()'),('PCB','board()'),('strap','straps()')]:
  sc=Path(t)/f'{name}.scad';mesh=Path(t)/f'{name}.stl'
  envelopes='electronic_envelopes();'
  if name=='PCB':
   # Mounted parts touch the board plane. Exclude only 1 micrometre boundary surfaces.
   envelopes='union(){'+''.join('translate('+str([v+.001 for v in a['origin']])+')cube('+str([v-.002 for v in a['size']])+');' for a in d['items'])+'}'
  sc.write_text(f'use <{f}/rehber_mini.scad>\ninclude <{f}/components.scad>\nintersection(){{{objects};{envelopes}}}\n')
  run=subprocess.run(['openscad','-o',str(mesh),str(sc)],capture_output=True,text=True)
  assert not mesh.exists() and 'Current top level object is empty' in run.stderr,(name,run.stderr)
  assert not any(e in run.stderr for e in ['WARNING','ERROR']),run.stderr
  boolean[name]='empty for modeled envelopes only'
# PCB against shell is separate: otherwise cutout/corner errors can remain hidden.
with tempfile.TemporaryDirectory(prefix='rehber-v10-board-') as t:
 sc=Path(t)/'board.scad';mesh=Path(t)/'board.stl'
 sc.write_text(f'use <{f}/rehber_mini.scad>\nintersection(){{shell();board();}}\n')
 run=subprocess.run(['openscad','-o',str(mesh),str(sc)],capture_output=True,text=True)
 assert not mesh.exists() and 'Current top level object is empty' in run.stderr,run.stderr
 boolean['PCB_vs_shell']='empty'
alloc={'shell glass buttons seals and fixtures':10,'PCB electronics and shielding':9,'protected battery and NTC':8,'camera flex connector':3,'speaker contacts acoustic seal':2,'two motors and wiring':1.5,'antennas coax and matching':2,'straps keeper':12,'closure':4}
masses={'PC_shell_lid':sum(parts[n]['volume_mm3'] for n in ['base','lid'])*1.2/1000,'silicone_straps_keeper':sum(parts[n]['volume_mm3'] for n in ['strap_short','strap_long','keeper'])*1.12/1000,'steel_buckle':parts['buckle']['volume_mm3']*8/1000}
assert masses['silicone_straps_keeper']<=12
assert sum(alloc.values())<60
report=dict(scope='Nominal catalog envelopes and explicit assumed allowances ONLY',PCB_contact_tolerance_mm=.001,geometry_pass=True,body_mm=d['body_mm'],parts=parts,boolean=boolean,mass_allocation_g=alloc,allocated_g=sum(alloc.values()),margin_g=60-sum(alloc.values()),CAD_density_estimates_g=masses,actual_mass_g=None,hardware_qualified=False,target_achieved=False,unresolved=d['warnings'])
(f/'reports/feasibility.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k not in ['parts','unresolved']},indent=2))
