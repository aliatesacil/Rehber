#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Exact rectangular-cell air connectivity for a deliberately incomplete CAD model.

The rounded case corners are omitted; component envelopes and one conservative
FPC corridor are obstacles. This is not an acoustic simulation or the joint PCB.
Run with the workspace numpy runtime; no scipy needed.
"""
from pathlib import Path
from collections import deque
import hashlib,json
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'mechanical/v11/acoustic-study';OUT.mkdir(parents=True,exist_ok=True)
SOURCE=ROOT/'mechanical/v11/interface.json'
d=json.loads(SOURCE.read_text())
# Integer micrometres make inclusion/boundary decisions repeatable.
def um(v):return round(v*1000)
inner=np.array([[1000,1000,3200],[46000,40000,8850]],dtype=np.int64)
obstacles=[]
for item in d['items']:
 if item['ref']=='SPK':continue
 lo=np.array([um(v) for v in item['origin']]);hi=lo+np.array([um(v) for v in item['size']])
 if np.all(np.minimum(hi,inner[1])>np.maximum(lo,inner[0])):
  obstacles.append(dict(ref=item['ref'],lo=lo.tolist(),hi=hi.tolist(),type='coarse interface envelope'))
obstacles += [dict(ref='SPK_CANDIDATE',lo=[5100,31000,3200],hi=[18100,39000,7200],type='13x8x4 provisional mounting envelope'),
 dict(ref='BATTERY_FPC_CORRIDOR',lo=[22200,21250,3650],hi=[38850,26250,8450],type='conservative rectangular corridor; contains curved flex/carrier')]
port=np.array([19000,34000,5000],dtype=np.int64) # candidate lateral air point only
def solve(clearance_um):
 bounds=inner+np.array([[clearance_um]*3,[-clearance_um]*3])
 blocks=[]
 for o in obstacles:
  lo=np.maximum(np.array(o['lo'])-clearance_um,bounds[0]);hi=np.minimum(np.array(o['hi'])+clearance_um,bounds[1])
  if np.all(hi>lo):blocks.append((lo,hi))
 axes=[]
 for k in range(3):axes.append(np.array(sorted({int(bounds[0,k]),int(bounds[1,k])}|{int(v[k]) for box in blocks for v in box}),dtype=np.int64))
 shape=tuple(len(a)-1 for a in axes);blocked=np.zeros(shape,dtype=bool)
 for lo,hi in blocks:
  sl=tuple(slice(int(np.searchsorted(axes[k],lo[k])),int(np.searchsorted(axes[k],hi[k]))) for k in range(3));blocked[sl]=True
 lengths=[np.diff(a) for a in axes]
 volumes=lengths[0][:,None,None]*lengths[1][None,:,None]*lengths[2][None,None,:]
 labels=np.full(shape,-1,dtype=np.int32);labels[blocked]=-2
 counts=[];component_volumes=[];component=0
 for flat in np.flatnonzero(labels.ravel()==-1):
  start=np.unravel_index(int(flat),shape)
  if labels[start]!=-1:continue
  queue=deque([start]);labels[start]=component;total=0;count=0
  while queue:
   x,y,z=queue.popleft();total+=int(volumes[x,y,z]);count+=1
   for k in range(3):
    for direction in (-1,1):
     n=[x,y,z];n[k]+=direction
     if 0<=n[k]<shape[k]:
      n=tuple(n)
      if labels[n]==-1:labels[n]=component;queue.append(n)
  component_volumes.append(total);counts.append(count);component+=1
 # Face-neighbour graph is exact for this axis-aligned obstacle arrangement.
 seed=tuple(int(np.searchsorted(a,v,side='right')-1) for a,v in zip(axes,port))
 seed_valid=all(0<=seed[k]<shape[k] for k in range(3))
 label=int(labels[seed]) if seed_valid else -2
 available=component_volumes[label] if label>=0 else 0
 # Exact arithmetic cross-check: disjoint rectangular cell volumes partition interior.
 assert int(volumes.sum())==int(np.prod(bounds[1]-bounds[0]))
 assert sum(component_volumes)+int(volumes[blocked].sum())==int(volumes.sum())
 result=dict(clearance_each_side_mm=clearance_um/1000,grid_cells=int(blocked.size),free_components=len(component_volumes),
  total_model_free_cm3=sum(component_volumes)/1e12,largest_component_cm3=max(component_volumes,default=0)/1e12,
  lateral_probe_point_mm=(port/1000).tolist(),lateral_probe_is_free=label>=0,lateral_probe_component_cm3=available/1e12,
  lateral_component_at_least_catalog_2cc=available>=2e12,
  disclaimer='Clearance inflation is a geometry sensitivity, not a wall design or guaranteed acoustic duct diameter.')
 np.savez_compressed(OUT/f'cells-{clearance_um}.npz',x=axes[0],y=axes[1],z=axes[2],labels=labels,port_label=label)
 return result
cases=[solve(c) for c in (0,250,500,750)]
report=dict(source_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),body_mm=d['body_mm'],
 scope='Front-side rectangular air-space model, coarse existing CAD plus proposed small-speaker envelope. NOT the newly packed joint PCB.',
 inner_box_mm=(inner/1000).tolist(),obstacles=obstacles,cases=cases,
 source_port_definition='Free lateral point beside proposed speaker. No source proves connection from the actual speaker rear vent to this point.',
 rounded_case_corners_included=False,complete_electrical_BOM_included=False,speaker_rear_outlet_located=False,
 sealed_cavity_designed=False,mounts_and_walls_designed=False,acoustic_response_simulated=False,physical_test=False,full_fit_proven=False,
 limitations=['Free air between components is not automatically a sealed acoustic chamber.',
 'Existing coarse component locations differ from the latest joint XY study; do not overlay them as one design.',
 'Unknown/missing component heights, all final wiring, antenna keepouts, adhesives, seals, fasteners and thermal needs are omitted.',
 'A conservative bounding box replaces the curved battery flex corridor; this may block a route the true flex leaves open.',
 'Rectangular interior overestimates rounded-corner space; obstacle/clearance choices also remove real space. Reported volumes are exact only for the declared rectangle model.',
 'The proposed speaker block touches PCB top at3.2mm. A detailed rear vent and mounting drawing is needed to connect it to a chamber.'])
(OUT/'space.json').write_text(json.dumps(report,indent=2)+'\n')
# Independent solid-model engine can verify these volumes without using the grid.
scad='// Air-space sensitivity only. Not a sealed chamber or production enclosure.\nclearance=0.5;\n'
scad+='obstacles='+json.dumps([[[v/1000 for v in o['lo']],[v/1000 for v in o['hi']]] for o in obstacles])+';\n'
scad+='difference(){translate([1+clearance,1+clearance,3.2+clearance])cube([45-2*clearance,39-2*clearance,5.65-2*clearance]);\n'
scad+='for(o=obstacles)translate(o[0]-[clearance,clearance,clearance])cube(o[1]-o[0]+[2*clearance,2*clearance,2*clearance]);}\n'
(OUT/'space.scad').write_text(scad)
print(json.dumps(cases,indent=2))
