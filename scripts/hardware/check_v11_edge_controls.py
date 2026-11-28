#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native STOP/case alignment and bounded solid checks; no full assembly claim."""
from pathlib import Path
import hashlib,json,os,subprocess,tempfile
import pcbnew as p
import numpy as np
import trimesh
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research/nrf9151-edge-placement';M=R/'mechanical/v11/edge-controls';S=R/'hardware/v10/research/nrf9151-packing-extension/spacing-candidate'
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();read=lambda f:json.loads(f.read_text())
b,old=[p.LoadBoard(str(f)) for f in [B/'stop-control-review.kicad_pcb',S/'rehber-v11-spacing.kicad_pcb']];fps,orig=[{f.GetReference():f for f in x.GetFootprints()} for x in [b,old]]
assert set(fps)==set(orig) and len(fps)==238
# Move the old switch in memory for an exact geometric/net comparison.
orig['SW202'].Move(p.VECTOR2I(p.FromMM(.2),0))
def signature(f):
 return (f.GetLayer(),tuple(f.GetPosition()),f.GetOrientationDegrees(),str(f.GetFPID().GetLibNickname()),str(f.GetFPID().GetLibItemName()),sorted((a.GetNumber(),a.GetNetname(),tuple(a.GetPosition()),tuple(a.GetSize()),a.GetShape(),a.GetLayerSet().FmtHex()) for a in f.Pads()))
for ref in fps:assert signature(fps[ref])==signature(orig[ref]),ref
interface=read(M/'interface.json');model=read(B/'fixture2mm/problem.json');entries={e['ref']:e for e in model['entries']}
for ref,xy in [('SW201',[20,36.25]),('SW202',[25.2,19])]:
 f=fps[ref];assert [f.GetPosition().x-100000000,f.GetPosition().y-100000000]==[p.FromMM(v) for v in xy]
 row=next(c for c in interface['controls'] if c['ref']==ref);assert row['xy_mm']==xy
 e=entries[ref];assert [(e['region'][0]+e['region'][2])/2000,(e['region'][1]+e['region'][3])/2000]==xy
sc=(M/'rehber_controls.scad').read_text();assert 'control_xy=[[20, 36.25], [25.2, 19.0]];' in sc
assert interface['body_mm']==[47,41,9.85]
meshes={}
def count(mesh):
 parent=list(range(len(mesh.faces)))
 def root(i):
  while i!=parent[i]:parent[i]=parent[parent[i]];i=parent[i]
  return i
 for a,b in mesh.face_adjacency:parent[root(int(a))]=root(int(b))
 return len({root(i) for i in parent})
for name,n in [('base',1),('lid',1),('board',1),('caps',2),('guides',2),('supports',2)]:
 m=trimesh.load(M/(name+'.stl'));assert m.is_watertight and m.volume>0 and count(m)==n,(name,m.is_watertight,m.volume,count(m))
 meshes[name]=dict(bounds_mm=m.bounds.tolist(),volume_mm3=float(m.volume),connected_solids=n,watertight=True)
assert np.allclose(meshes['base']['bounds_mm'],[[0,0,0],[47,41,8.85]],atol=.001)
assert np.allclose(meshes['lid']['bounds_mm'],[[0,0,-4.75],[47,41,1]],atol=.001)
assert abs(meshes['caps']['bounds_mm'][1][2]-9.85)<.001
assert np.allclose([meshes['board']['bounds_mm'][0][2],meshes['board']['bounds_mm'][1][2]],[2.6,3.2],atol=.001)
queries={
 'caps_vs_window':'intersection(){control_caps();translate([23.1,26.1,9.55])window();}',
 'caps_vs_lid':'intersection(){control_caps();translate([0,0,8.85])lid();}',
 'guides_vs_board':'intersection(){guides();board();}',
 'supports_vs_board':'intersection(){supports();translate([0,0,.001])board();}',
 'guides_vs_battery':'intersection(){guides();translate([3.2,2,1.2])cube([19,28,7.1]);}',
 'supports_vs_battery':'intersection(){supports();translate([3.2,2,1.2])cube([19,28,7.1]);}',
 'guides_vs_window':'intersection(){guides();translate([23.1,26.1,9.55])window();}',
 'guide_bores_clear':'intersection(){guides();union(){for(xy=[[20,36.25],[25.2,19]])translate([xy[0],xy[1],3.8])cylinder(d=1,h=5.45,$fn=64);}}'}
env=os.environ.copy();env['LD_LIBRARY_PATH']='/tmp/rehber-build-tools/openscad/usr/lib:/tmp/rehber-build-tools/openscad/usr/lib/x86_64-linux-gnu';env['QT_QPA_PLATFORM']='offscreen'
with tempfile.TemporaryDirectory(prefix='rehber-edge-csg-') as td:
 for name,q in queries.items():
  f=Path(td)/(name+'.scad');out=f.with_suffix('.stl');f.write_text(f'use <{M}/rehber_controls.scad>\n'+q+'\n')
  run=subprocess.run(['/tmp/rehber-build-tools/openscad/usr/bin/openscad','-o',str(out),str(f)],env=env,capture_output=True,text=True)
  assert not out.exists() and 'Current top level object is empty' in run.stderr and 'WARNING' not in run.stderr and 'ERROR' not in run.stderr,(name,run.stderr)
files=[Path(__file__),B/'stop-control-review.kicad_pcb',S/'rehber-v11-spacing.kicad_pcb',B/'fixture2mm/problem.json',M/'rehber_controls.scad',M/'interface.json',R/'mechanical/v11/components.scad']+[M/(n+'.stl') for n in meshes]
d=dict(status='PASS',native_parts=238,unchanged_native_poses=237,moved_ref='SW202',new_axis_mm=[25.2,19],copper_edge_rule_mm=.5,case_body_mm=[47,41,9.85],mesh=meshes,empty_CSG_queries=list(queries),scope='Controls-only case and staged full circuit. Six solids and eight listed intersections only. Full electronic assembly/camera/antenna fit, actuator retention/return/overtravel and physical use not qualified.',full_fit_proven=False,physical_test=False,measured_mass=False,source_sha256={str(f.relative_to(R)):sha(f) for f in files})
(B/'reports/controls-check.json').write_text(json.dumps(d,indent=2)+'\n');print('PASS:237other native poses preserved; six watertight solid sets; eight empty intersections; outside47x41x9.85 preserved.')
