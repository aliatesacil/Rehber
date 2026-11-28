#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Read back coupled case/PCB/control reservations without claiming whole-board fit."""
from pathlib import Path
import hashlib,json,math,subprocess,tempfile
import pcbnew as p
import numpy as np
import trimesh
from placement_rectangles import overlaps
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/camera3660-coherent-candidate';O=R/'hardware/v10/research/aligned-controls';M=R/'mechanical/v11/aligned-controls'
a=json.loads((M/'interface.json').read_text());d=json.loads((O/'whole-board-cp/problem.json').read_text());old=json.loads((S/'whole-board-cp/problem.json').read_text())
for name,sha in d['source_sha256'].items():assert hashlib.sha256((R/name).read_bytes()).hexdigest()==sha,name
b,original=[p.LoadBoard(str(f)) for f in [O/'rehber-controls-review.kicad_pcb',S/'rehber-pico1.kicad_pcb']]
fps,orig=[{f.GetReference():f for f in v.GetFootprints()} for v in [b,original]]
assert set(fps)==set(orig) and len(fps)==241 and len(b.GetTracks())==len(original.GetTracks())==0
controls={q['ref']:q for q in a['controls']}
def native(f):
 shapes=[]
 for g in f.GraphicalItems():
  if isinstance(g,p.PCB_TEXT):shapes.append(('text',g.GetText(),tuple(g.GetPosition()),g.GetLayer(),g.GetTextAngle().AsDegrees()))
  else:shapes.append(('shape',g.GetShape(),tuple(g.GetStart()),tuple(g.GetEnd()),g.GetLayer(),g.GetWidth()))
 return ((str(f.GetFPID().GetLibNickname()),str(f.GetFPID().GetLibItemName())),f.GetValue(),tuple(f.GetPosition()),f.GetLayer(),f.GetOrientationDegrees(),sorted((q.GetNumber(),q.GetNetname(),tuple(q.GetPosition()),tuple(q.GetSize()),q.GetShape(),q.GetLayerSet().FmtHex()) for q in f.Pads()),sorted(shapes))
for ref,f in fps.items():
 before=orig[ref]
 if ref in controls:
  q=controls[ref];x,y=q['xy_mm'];before.SetOrientationDegrees(90*q['rotation']);before.SetPosition(p.VECTOR2I(p.FromMM(100+x),p.FromMM(100+y)))
 assert native(f)==native(before),ref
rows={v['ref']:v for v in json.loads((S/'design.json').read_text())};nets={}
for ref,f in fps.items():
 for pad in f.Pads():
  pin=pad.GetNumber()
  if pin and rows[ref]['pins'][pin] is not None:
   assert pad.GetNetname()==rows[ref]['pins'][pin];nets[ref,pin]=pad.GetNetname()
assert len(nets)==779
for key in ['fixed','exclusions','functional_points','functional_pairs','functional_gaps']:assert d[key]==old[key]
for e in d['entries']:
 prev=next(v for v in old['entries'] if v['ref']==e['ref'])
 if e['ref'] not in controls:assert e==prev
 else:
  q=controls[e['ref']];v=e['options'][q['rotation']];x,y=q['anchor']['x'],q['anchor']['y']
  assert [x+v['w']/2,y+v['h']/2]==[1000*z for z in q['xy_mm']]
  assert e['region']==[x,y,x+v['w'],y+v['h']]
  for r in v['members']+v['shadows']:
   rect=[r['rect'][0]+x,r['rect'][1]+y,r['rect'][2]+x,r['rect'][3]+y]
   assert not any(overlaps(rect,z) for z in d['exclusions'])
   assert not any(overlaps(rect,z['rect']) for z in d['fixed'] if z['side']==r['side'])
  assert v['w']>=3204 and v['h']>=3204 and len(v['shadows'])==1
# Collision audit against current staged footprints: reports any required rework.
collisions=[]
def courtyard(f):
 rect=[]
 for g in f.GraphicalItems():
  if isinstance(g,p.PCB_SHAPE) and g.GetLayer() in [p.F_CrtYd,p.B_CrtYd]:
   bb=g.GetBoundingBox();rect.append([p.ToMM(bb.GetX())-100,p.ToMM(bb.GetY())-100,p.ToMM(bb.GetRight())-100,p.ToMM(bb.GetBottom())-100])
 if not rect:return None
 return [min(v[0] for v in rect),min(v[1] for v in rect),max(v[2] for v in rect),max(v[3] for v in rect)]
for q in a['controls']:
 for ref,f in fps.items():
  if ref==q['ref']:continue
  rect=courtyard(f)
  if rect is None:continue
  check=q['F_reserve_mm'] if f.GetLayer()==p.F_Cu else q['B_support_mm']
  if overlaps(check,rect):collisions.append({'control':q['ref'],'other_ref':ref,'side':f.GetLayerName(),'reservation':check,'other_courtyard':rect})
def solid_count(mesh):
 parent=list(range(len(mesh.faces)))
 def root(i):
  while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
  return i
 for a,b in mesh.face_adjacency:parent[root(int(a))]=root(int(b))
 return len({root(i) for i in range(len(parent))})
meshes={}
for name,components in [('base',1),('lid',1),('board',1),('caps',2),('guides',2),('supports',2)]:
 mesh=trimesh.load(M/(name+'.stl'));assert mesh.is_watertight and mesh.volume>0
 assert solid_count(mesh)==components,(name,solid_count(mesh))
 meshes[name]={'volume_mm3':float(mesh.volume),'bounds_mm':mesh.bounds.tolist(),'connected_solids':components}
assert np.allclose(meshes['base']['bounds_mm'],[[0,0,0],[47,41,8.85]],atol=.001)
assert np.allclose(meshes['lid']['bounds_mm'][1],[47,41,1],atol=.001)
assert math.isclose(meshes['lid']['bounds_mm'][0][2],-4.75,abs_tol=.001)
assert math.isclose(meshes['caps']['bounds_mm'][1][2],9.85,abs_tol=.001)
queries={
 'caps_vs_window':'intersection(){control_caps();translate([23.1,26.1,9.55])window();}',
 'caps_vs_lid':'intersection(){control_caps();translate([0,0,8.85])lid();}',
 'guides_vs_board':'intersection(){guides();board();}',
 'supports_vs_board':'intersection(){supports();translate([0,0,.001])board();}',
 'guides_vs_battery':'intersection(){guides();translate([3.2,2,1.2])cube([19,28,7.1]);}',
 'supports_vs_battery':'intersection(){supports();translate([3.2,2,1.2])cube([19,28,7.1]);}',
 'guides_vs_window':'intersection(){guides();translate([23.1,26.1,9.55])window();}',
 'guide_bores_clear':'intersection(){guides();union(){for(xy=[[20,36.25],[43,22.9]])translate([xy[0],xy[1],3.8])cylinder(d=1,h=5.45,$fn=64);}}'
}
with tempfile.TemporaryDirectory(prefix='rehber-aligned-csg-') as tmp:
 for name,q in queries.items():
  sc=Path(tmp)/(name+'.scad');out=sc.with_suffix('.stl');sc.write_text(f'use <{M}/rehber_controls.scad>\n'+q+'\n')
  run=subprocess.run(['openscad','-o',str(out),str(sc)],capture_output=True,text=True)
  assert not out.exists() and 'Current top level object is empty' in run.stderr,(name,run.stderr)
  assert 'WARNING' not in run.stderr and 'ERROR' not in run.stderr,(name,run.stderr)
report={'scope':'Two controls aligned in separate case/PCB candidate; full electronics and completed actuator not established','parts':241,'pin_net_matches':779,'other_native_refs_preserved':239,'changed_native_refs':['SW201','SW202'],'source_board_mutated':False,'centres_mm':{r:q['xy_mm'] for r,q in controls.items()},'cap_hole_window_ligaments_mm':[q['cap_hole_window_min_ligament_mm'] for q in a['controls']],'guide_and_support_nominal_diameter_mm':3,'F_and_B_assembly_reserve_mm':3.204,'anchor_obstacle_checks_pass':True,'mesh':meshes,'empty_CSG_queries':list(queries),'current_staged_native_interferences':collisions,'return_and_retention_designed':False,'plunger_height_compensation_designed':False,'force_limit_or_overtravel_qualified':False,'full_fit_proven':False,'physical_test':False,'source_sha256':{str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [M/'interface.json',M/'rehber_controls.scad',O/'rehber-controls-review.kicad_pcb',O/'whole-board-cp/problem.json',Path(__file__)]}}
old_case=json.loads((R/'mechanical/v11/reports/feasibility.json').read_text())
delta=sum(meshes[n]['volume_mm3']-old_case['parts'][n]['volume_mm3'] for n in ['base','lid'])
report['case_material_estimate']={'additional_volume_mm3':delta,'assumed_PC_density_g_cm3':1.2,'additional_nominal_mass_g':delta*1.2/1000,'measured_mass':False}
report['source_sha256']['mechanical/v11/reports/feasibility.json']=hashlib.sha256((R/'mechanical/v11/reports/feasibility.json').read_bytes()).hexdigest()
(O/'check.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k not in ['source_sha256','mesh','current_staged_native_interferences']},indent=2));print('Native interference refs:',[(c['control'],c['other_ref'],c['side']) for c in collisions])
