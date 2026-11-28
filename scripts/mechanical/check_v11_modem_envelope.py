#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent maximum-body envelope readback and shell-mesh expansion probes."""
from pathlib import Path
import json,hashlib,subprocess,tempfile
import numpy as np
import trimesh
root=Path(__file__).resolve().parents[2];mech=root/'mechanical/v11';out=mech/'modem-envelope'
d=json.loads((mech/'interface.json').read_text());old=json.loads((root/'mechanical/v10/interface.json').read_text())
by={x['ref']:x for x in d['items']};prior={x['ref']:x for x in old['items']}
assert by.keys()==prior.keys()
assert all(by[k]==prior[k] for k in by if k!='LTE')
lte=by['LTE'];assert np.allclose(lte['origin'],[24.9,2.1,3.2]) and np.allclose(lte['size'],[17.9,16,2.75])
assert lte['assumed_solder_height_mm']==.15
assert lte['maximum_body_origin_mm']==[24.9,2.1,3.35] and lte['maximum_body_size_mm']==[17.9,16,2.6]
# Report was produced from actual U601 native pad/courtyard checks, not a mock placement.
ref=json.loads((root/'hardware/v10/research/modem-tolerance/tolerance-check.json').read_text())
origin=np.array(lte['origin']);size=np.array(lte['size']);end=origin+size
assert np.allclose(ref['maximum_body_XY_mm'],[origin[0],origin[1],end[0],end[1]])
meshes={}
for name in ['modem_envelope','modem_max_body']:
 mesh=trimesh.load(mech/f'stl/{name}.stl');assert mesh.is_watertight and mesh.volume>0
 o,z=(lte['origin'],lte['size']) if name=='modem_envelope' else (lte['maximum_body_origin_mm'],lte['maximum_body_size_mm'])
 assert np.allclose(mesh.bounds,[o,(np.array(o)+np.array(z)).tolist()],atol=1e-5)
 assert abs(mesh.volume-np.prod(z))<1e-3
 meshes[name]=dict(bounds_mm=mesh.bounds.tolist(),volume_mm3=float(mesh.volume))
probes=[]
with tempfile.TemporaryDirectory(prefix='rehber-modem-envelope-') as tmp:
 for extra in [0,.75,.8]:
  p=Path(tmp)/f'probe-{extra}.scad';stl=p.with_suffix('.stl')
  # Use actual exported shell meshes, so the result also checks published geometry.
  shell=f'union(){{import("{mech}/stl/base.stl");translate([0,0,8.85])import("{mech}/stl/lid.stl");}}'
  expanded=f'translate({(origin-extra).tolist()})cube({(size+2*extra).tolist()});'
  p.write_text(f'intersection(){{{shell}{expanded}}}')
  run=subprocess.run(['openscad','-o',str(stl),str(p)],capture_output=True,text=True)
  assert not any(word in run.stderr for word in ['WARNING','ERROR']),run.stderr
  if extra<.8:
   assert not stl.exists() and 'Current top level object is empty' in run.stderr,run.stderr
   volume=0
  else:
   assert run.returncode==0 and stl.exists(),run.stderr
   intersect=trimesh.load(stl);volume=float(intersect.volume);assert volume>1e-5
  probes.append(dict(each_axis_expansion_mm=extra,intersection_volume_mm3=volume,expectation='positive sensitivity control' if extra==.8 else 'empty'))
clearance=dict(to_lid_underside_z_mm=round(d['cover']['split_z_mm']-end[2],6),to_battery_X_mm=round(origin[0]-(by['BAT']['origin'][0]+by['BAT']['size'][0]),6),to_SUP_Y_mm=round(by['SUP']['origin'][1]-end[1],6),to_camera_Y_mm=round(by['CAM']['origin'][1]-end[1],6))
assert clearance=={'to_lid_underside_z_mm':2.9,'to_battery_X_mm':2.7,'to_SUP_Y_mm':3.5,'to_camera_Y_mm':8.4}
paths=['mechanical/v11/interface.json','mechanical/v11/components.scad','mechanical/v11/rehber_mini.scad','mechanical/v11/stl/base.stl','mechanical/v11/stl/lid.stl','mechanical/v11/stl/modem_envelope.stl','mechanical/v11/stl/modem_max_body.stl','hardware/v10/research/modem-tolerance/joint-placement/joint-xy-review.kicad_pcb']
report=dict(scope='Only maximum modem body and explicit solder envelope in older partial mechanical assembly;not full-BOM226/28 review fit',source_sha256={p:hashlib.sha256((root/p).read_bytes()).hexdigest() for p in paths},unchanged_other_component_envelopes=len(by)-1,modem_XY_matches_native_review=True,meshes=meshes,modeled_axis_separations_mm=clearance,shell_mesh_box_expansion_probes=probes,uniform_axis_box_clearance_lower_bound_mm=.75,uniform_axis_box_clearance_upper_bound_mm=.8,clearance_scope='Axis-aligned box expansion only;not Euclidean distance,tolerance or thermal budget',body_mm=d['body_mm'],solder_height_qualified=False,full_BOM_placement_synchronized=False,physical_test=False,full_fit_proven=False)
(out/'check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:report[k] for k in ['modeled_axis_separations_mm','shell_mesh_box_expansion_probes','unchanged_other_component_envelopes','full_fit_proven']},indent=2))
