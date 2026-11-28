#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent OpenSCAD CSG checks of the diagnosed button registration failures."""
from pathlib import Path
import json,subprocess,tempfile,hashlib
import trimesh
R=Path(__file__).resolve().parents[2];O=R/'mechanical/v11/button-interface'
d=json.loads((O/'check.json').read_text());i=json.loads((R/'mechanical/v11/interface.json').read_text())
case=R/'mechanical/v11/rehber_mini.scad';bat=next(v for v in i['items'] if v['ref']=='BAT')
checks=[]
with tempfile.TemporaryDirectory(prefix='rehber-button-csg-') as tmp:
 for row in d['switches']:
  x,y=row['native_case_xy_mm'];cx,cy=row['case_cap_xy_mm']
  queries={
   'old_axis_to_board':f'intersection(){{board();translate([{cx},{cy},2.5])cylinder(d=1,h=.8,$fn=96);}}',
   'old_straight_path_to_battery':f'intersection(){{translate({bat["origin"]})cube({bat["size"]});translate([{cx},{cy},3.8])cylinder(d=1,h=5.45,$fn=96);}}',
   'native_cap_to_window':f'intersection(){{translate([23.1,26.1,9.55])window();translate([{x},{y},9.25])cylinder(d=5,h=.6,$fn=96);}}'
  }
  for name,query in queries.items():
   p=Path(tmp)/(row['ref']+'-'+name+'.scad');out=p.with_suffix('.stl')
   p.write_text(f'use <{case}>\n'+query+'\n');r=subprocess.run(['openscad','-o',str(out),str(p)],capture_output=True,text=True)
   assert 'WARNING' not in r.stderr and 'ERROR' not in r.stderr,r.stderr
   if out.exists():
    assert r.returncode==0;rmesh=trimesh.load(out);assert rmesh.is_watertight and rmesh.volume>0;volume=float(rmesh.volume)
   else:
    assert 'Current top level object is empty' in r.stderr,r.stderr
    volume=0
   expected_positive=name=='old_straight_path_to_battery' or (name=='native_cap_to_window' and row['ref']=='SW202')
   assert (volume>0)==expected_positive,(row['ref'],name,volume)
   checks.append({'ref':row['ref'],'query':name,'intersection_volume_mm3':volume,'conflict_expected':expected_positive})
meshes={}
for n in ['switches','direct_paths']:
 p=O/(n+'.stl');m=trimesh.load(p);assert m.is_watertight and m.volume>0
 meshes[n]={'volume_mm3':float(m.volume),'bounds_mm':m.bounds.tolist(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
report={'scope':'Six CSG queries reproduce registration failures; positive tests are diagnostic, not product acceptance','CSG_checks':checks,'meshes':meshes,'current_controls_qualified':False,'source_sha256':{str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [O/'check.json',case,R/'mechanical/v11/components.scad',R/'scripts/mechanical/check_v11_button_solids.py']}}
(O/'solid-check.json').write_text(json.dumps(report,indent=2)+'\n')
print('6 OpenSCAD CSG checks reproduce button/PCB/battery/window findings; 2 closed diagnostic meshes verified')
