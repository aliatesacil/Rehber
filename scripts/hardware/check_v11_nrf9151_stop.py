#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Read back the changed STOP and check its case solids, not the whole product."""
from pathlib import Path
import copy,hashlib,json,math,subprocess,tempfile
import pcbnew as p
import numpy as np
import trimesh
R=Path(__file__).resolve().parents[2];BASE=R/'hardware/v10/research/nrf9151-placement'
O=BASE/'relocated-stop';M=R/'mechanical/v11/nrf9151-controls';OLD=R/'mechanical/v11/aligned-controls'
SRC=R/'hardware/v10/research/nrf9151-mainboard';read=lambda f:json.loads(f.read_text())
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
a=read(M/'interface.json');d=read(O/'problem.json');old=read(BASE/'problem.json')
for rel,h in d['source_sha256'].items():assert sha(R/rel)==h,rel
expected=copy.deepcopy(old['entries']);e=next(e for e in expected if e['ref']=='SW202')
q=next(q for q in a['controls'] if q['ref']=='SW202');e['region']=[round(v*1000) for v in q['F_reserve_mm']]
assert d['entries']==expected
for key in ['fixed','exclusions','functional_points','functional_pairs','functional_gaps','hard_nonoverlap_pairs']:
    assert d[key]==old[key],key
assert q['xy_mm']==[25,19] and q['cap_hole_window_min_ligament_mm']==4.5
assert next(q for q in a['controls'] if q['ref']=='SW201')==next(q for q in read(OLD/'interface.json')['controls'] if q['ref']=='SW201')
assert (M/'rehber_controls.scad').read_text()==(OLD/'rehber_controls.scad').read_text().replace('control_xy=[[20, 36.25], [43, 22.9]];','control_xy=[[20, 36.25], [25.0, 19.0]];')
b=p.LoadBoard(str(O/'rehber-nrf-controls-review.kicad_pcb'));before=p.LoadBoard(str(SRC/'rehber-nrf9151-mainboard.kicad_pcb'))
fs={f.GetReference():f for f in b.GetFootprints()};oldfs={f.GetReference():f for f in before.GetFootprints()}
assert set(fs)==set(oldfs) and len(fs)==238 and not b.GetTracks()
def signature(f):
    return (f.GetValue(),str(f.GetFPID().GetLibNickname()),str(f.GetFPID().GetLibItemName()),tuple(f.GetPosition()),f.GetLayer(),round(f.GetOrientationDegrees(),6),
        sorted((z.GetNumber(),z.GetNetname(),tuple(z.GetPosition()),tuple(z.GetSize()),z.GetShape(),str(z.GetLayerSet().FmtHex())) for z in f.Pads()))
for ref,f in fs.items():
    original=oldfs[ref]
    if ref=='SW202':original.SetPosition(p.VECTOR2I(p.FromMM(125),p.FromMM(119)))
    assert signature(f)==signature(original),ref
for q in a['controls']:
    e=next(e for e in d['entries'] if e['ref']==q['ref']);o=e['options'][q['rotation']];x,y=q['anchor']['x'],q['anchor']['y']
    assert [x+o['w']/2,y+o['h']/2]==[1000*v for v in q['xy_mm']]
    assert tuple(fs[q['ref']].GetPosition())==tuple(p.VECTOR2I(p.FromMM(100+q['xy_mm'][0]),p.FromMM(100+q['xy_mm'][1])))

def connected(mesh):
    parents=list(range(len(mesh.faces)))
    def root(i):
        while parents[i]!=i:parents[i]=parents[parents[i]];i=parents[i]
        return i
    for a,b in mesh.face_adjacency:parents[root(int(a))]=root(int(b))
    return len({root(i) for i in range(len(parents))})
meshes={}
for name,count in [('base',1),('lid',1),('board',1),('caps',2),('guides',2),('supports',2)]:
    mesh=trimesh.load(M/(name+'.stl'));assert mesh.is_watertight and mesh.volume>0
    assert connected(mesh)==count,(name,connected(mesh))
    meshes[name]=dict(volume_mm3=float(mesh.volume),bounds_mm=mesh.bounds.tolist(),connected_solids=count)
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
 'guide_bores_clear':'intersection(){guides();union(){for(xy='+str([q['xy_mm'] for q in a['controls']])+')translate([xy[0],xy[1],3.8])cylinder(d=1,h=5.45,$fn=64);}}'}
with tempfile.TemporaryDirectory(prefix='rehber-nrf-control-csg-') as tmp:
    for name,query in queries.items():
        sc=Path(tmp)/(name+'.scad');stl=sc.with_suffix('.stl');sc.write_text(f'use <{M}/rehber_controls.scad>\n'+query+'\n')
        run=subprocess.run(['openscad','-o',str(stl),str(sc)],capture_output=True,text=True)
        assert not stl.exists() and 'Current top level object is empty' in run.stderr,(name,run.stderr)
        assert 'WARNING' not in run.stderr and 'ERROR' not in run.stderr,(name,run.stderr)
result=dict(components=238,changed_native_refs=['SW202'],unchanged_native_refs=237,
    stop_old_xy_mm=[43,22.9],stop_new_xy_mm=[25,19],window_unchanged=True,body_unchanged_mm=[47,41,9.85],
    straps_unchanged=True,controls_axes_match=True,model_geometry_changed_only_stop_region=True,
    mesh=meshes,empty_CSG_queries=list(queries),full_fit_proven=False,physical_test=False,
    actuator_return_and_retention_qualified=False,mesh_runtime='trimesh '+trimesh.__version__)
(O/'reports/controls-check.json').write_text(json.dumps(result,indent=2)+'\n')
print('238native footprints,237unchanged; newSTOP axis matches model/case.6meshes/8limitedCSG checks PASS; full placement/physical/actuator qualification pending.')
