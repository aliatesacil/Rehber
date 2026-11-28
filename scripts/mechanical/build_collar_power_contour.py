import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Allocate a native notched PCB/height envelope around the RETAINED collar.
No circuit is placed on this blank contour; current 9-ref rectangle remains rejected.
"""
from pathlib import Path
import os,json,math,re,subprocess,hashlib,shutil
from concurrent.futures import ThreadPoolExecutor
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/collar-contour-'+k.lower())
import pcbnew as p,trimesh
from shapely.geometry import box,Point,LineString,Polygon
from kicad_sheet_writer import ident
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/power-blade-prototype';D=O/'contour';M=R/'mechanical/v42-collar-power-contour';assert not(O/'review-manifest.json').exists();D.mkdir(exist_ok=True);M.mkdir(exist_ok=True);sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();source=O/'card/rehber-power-blade.kicad_pro';name='rehber-collar-power-contour';settings=json.loads(source.read_text());settings['meta']['filename']=name+'.kicad_pro';(D/(name+'.kicad_pro')).write_text(json.dumps(settings,indent=2)+'\n')
# Circumscribe the clearance circle; 1um is numerical reserve, not fab tolerance.
radius=3.651/math.cos(math.pi/512);poly=box(0,0,12,7.8).difference(Point(5.6,5.15).buffer(radius,resolution=128));assert poly.geom_type=='Polygon'and not poly.interiors and poly.is_valid
points=list(poly.exterior.coords)[:-1];board=p.BOARD();board.SetCopperLayerCount(4);board.GetDesignSettings().SetBoardThickness(p.FromMM(.4))
for i,(a,b)in enumerate(zip(points,points[1:]+points[:1])):
 q=p.PCB_SHAPE();q.SetShape(p.SHAPE_T_SEGMENT);q.SetLayer(p.Edge_Cuts);q.SetStart(p.VECTOR2I(round((100+a[0])*1e6),round((100+a[1])*1e6)));q.SetEnd(p.VECTOR2I(round((100+b[0])*1e6),round((100+b[1])*1e6)));board.Add(q)
file=D/(name+'.kicad_pcb');p.SaveBoard(str(file),board);raw=file.read_text()
for i,u in enumerate(dict.fromkeys(re.findall(r'\(uuid "([^"\n]+)"\)',raw))):raw=raw.replace(u,ident(name+'/object/'+str(i)))
file.write_text(raw);b=p.LoadBoard(str(file));assert not list(b.GetFootprints())and not list(b.GetTracks());edges=[q for q in b.GetDrawings()if q.GetLayer()==p.Edge_Cuts];xy=lambda v:(int(v.x),int(v.y));adj={}
for q in edges:
 a,c=xy(q.GetStart()),xy(q.GetEnd());adj.setdefault(a,[]).append(c);adj.setdefault(c,[]).append(a)
assert all(len(v)==2 for v in adj.values());start=min(adj);prev=None;current=start;readback=[]
while True:
 readback.append(current);nxt=next(v for v in adj[current]if v!=prev);prev,current=current,nxt
 if current==start:break
 assert len(readback)<=len(adj)
assert len(readback)==len(adj);points=[[(x-100000000)/1e6,(y-100000000)/1e6]for x,y in readback];actual=Polygon(points);assert actual.is_valid;assert poly.hausdorff_distance(actual)<.000001
host=R/'hardware/v10/research/sim-host-routing/host/rehber-v42-sim-host.kicad_pcb';lines=['// Allocation only: 0 components, no power flex or holder. Height qualification required.','use <../v25-health-under-battery/health_aux.scad>','use <../v16-servo-spec/rehber_servo_spec.scad>','use <../v40-vertical-esim/vertical_esim.scad>','use <../v21-slip-clutch/rehber_slip_clutch.scad>','use <../v22-input-feedback/rehber_input_feedback.scad>','probe=0;part="none";$fn=48;',f'outline42={json.dumps(points,separators=(",",":"))};','module orient42(){translate([22.6,30.7,1.2])multmatrix([[0,0,-1,0],[-1,0,0,0],[0,1,0,0],[0,0,0,1]])children();}','module bare42(){orient42()linear_extrude(.4)polygon(outline42);}','module allocation42(){orient42()linear_extrude(1.45)polygon(outline42);}','module host42(){']
hb=p.LoadBoard(str(host))
for f in hb.GetFootprints():
 layer=p.F_CrtYd if f.GetLayer()==p.F_Cu else p.B_CrtYd;gs=[q.GetBoundingBox()for q in f.GraphicalItems()if q.GetLayer()==layer]or[f.GetBoundingBox(False,False)]
 x,y,X,Y=[min(p.ToMM(q.GetLeft())-100 for q in gs),min(p.ToMM(q.GetTop())-100 for q in gs),max(p.ToMM(q.GetRight())-100 for q in gs),max(p.ToMM(q.GetBottom())-100 for q in gs)]
 if X<20 or x>24 or Y<18 or y>32:continue
 z,h=(2.26,5.28)if f.GetLayer()==p.F_Cu else(-3.04,5.08);lines.append(f'// unchanged {f.GetReference()} broad height screen\ntranslate([{x},{y},{z}])cube([{X-x},{Y-y},{h}]);')
lines += ['}','if(probe==1)intersection(){allocation42();fixed25();}','if(probe==2)intersection(){allocation42();union(){servo();battery25();tray25();aux25();mod40();holder40();caps40();flexbody40();}}','if(probe==3)intersection(){allocation42();union(){input_sweep21();output_sweep21();holder_sweep22();electronics22();}}','if(probe==4)intersection(){allocation42();host42();}','if(part=="bare")bare42();if(part=="allocation")allocation42();']
scad=M/'collar_power_contour.scad';scad.write_text('\n'.join(lines)+'\n');out=D/'mechanical-probes';out.mkdir(exist_ok=True);env={**os.environ,'LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu','QT_QPA_PLATFORM':'offscreen'}
def run(job):
 label,probe,part=job;file=out/(label+'.stl')
 if file.exists():file.unlink()
 q=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/openscad','-o',str(file),'-D',f'probe={probe}','-D',f'part="{part}"',str(scad)],env=env,capture_output=True,text=True,timeout=180);log=q.stdout+q.stderr;file.with_suffix('.log').write_text(log);assert'ERROR:'not in log and'WARNING:'not in log,(label,log)
 if q.returncode==1 and'Current top level object is empty.'in log:row={'label':label,'probe':probe,'empty':True,'volume_mm3':0}
 else:
  assert q.returncode==0 and file.exists(),(label,log);mesh=trimesh.load_mesh(file,process=True);row={'label':label,'probe':probe,'empty':False,'volume_mm3':abs(float(mesh.volume)),'watertight':bool(mesh.is_watertight),'winding_consistent':bool(mesh.is_winding_consistent),'bounds_mm':mesh.bounds.tolist()}
 print(json.dumps(row),flush=True);return row
jobs=[('retained_case',1,'none'),('retained_fixed_parts',2,'none'),('retained_clutch_and_Hall_sweeps',3,'none'),('unchanged_native_host',4,'none'),('bare_export',0,'bare'),('allocation_export',0,'allocation')]
with ThreadPoolExecutor(max_workers=2)as pool:results=list(pool.map(run,jobs))
# All CAD guard pieces preserve X under the hinge rotation. Hulls cannot
# extend beyond source vertices plus their sphere radius; differences remove.
guard=R/'mechanical/v19-collar-flanges/rehber_collar_flanges.scad';seam=R/'mechanical/v38-guard-fit-mount/guard_seam.scad';arrays={}
for key in ['A','B','BI']:arrays[key]=json.loads(re.search(r'\b'+key+r'=(\[\[.*?\]\]);',guard.read_text()).group(1))
SB=json.loads(re.search(r'seam_B38=(\[\[.*?\]\]);',seam.read_text()).group(1));guard_min=min(min(v[0]for v in arrays['A']+arrays['B'])-.05,min(v[0]for v in arrays['B']+arrays['BI'])-.05,min(v[0]for v in SB)-.08)
assert guard_min>=22.8-1e-8;guard_gap=guard_min-22.6;assert guard_gap>=.2-1e-8
motion=R/'hardware/v10/research/main-camera-reservation/build-check.json';rigid_min=min(v['lo'][0]for v in json.loads(motion.read_text())['prisms']);assert rigid_min-22.6>.2
coil_rows=[]
for tag in ['0p0','11p25','22p5','33p75','45p0']:
 f=R/('mechanical/v37-camera-carrier-deck/stl/coil_'+tag+'.stl');mesh=trimesh.load_mesh(f,process=False);gap=float(mesh.bounds[0][0])-22.6;assert gap>.2;coil_rows.append({'file':str(f.relative_to(R)),'minimum_X_mm':float(mesh.bounds[0][0]),'axis_gap_mm':gap})
q=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli','pcb','drc','--format','json','-o',str(D/'drc.json'),str(D/(name+'.kicad_pcb'))],env=env,capture_output=True,text=True,timeout=120);(D/'drc.log').write_text(q.stdout+q.stderr);assert q.returncode==0;drc=json.loads((D/'drc.json').read_text());assert not drc['violations']and not drc['unconnected_items']
neck=actual.intersection(LineString([(5.6,-1),(5.6,9)])).length;copper_neck=actual.buffer(-.5).intersection(LineString([(5.6,-1),(5.6,9)])).length
sources={Path(__file__),source,host,guard,seam,motion,scad,D/(name+'.kicad_pcb')};pending=[scad]
while pending:
 f=pending.pop()
 for rel in re.findall(r'(?:use|include)\s*<([^>]+)>',f.read_text())+re.findall(r'import\("([^"\n]+)"',f.read_text()):
  v=(f.parent/rel).resolve();assert v.exists(),v
  if v not in sources:sources.add(v);pending.append(v)if v.suffix=='.scad'else None
sources.update(R/row['file']for row in coil_rows)
report={'status':'REJECTED_NOTCHED_ALLOCATION_RETAINED_COLLAR_PEDESTAL_INTERFERENCE','blank_native_project':str((D/(name+'.kicad_pro')).relative_to(R)),'components_placed':0,'circuit_or_host_migration_done':False,'card_target_W_H_T_mm':[12,7.8,.4],'native_readback_single_closed_outline_edges':len(edges),'native_outline_points_mm':points,'native_material_area_mm2':actual.area,'center_neck_native_width_mm':neck,'center_neck_after_0p5_copper_edge_clearance_mm':copper_neck,'routing_capacity_strength_and_strain_NOT_proved':True,'cut_minimum_radius_mm':3.651,'retained_collar_max_radius_mm':3.45,'nominal_collar_radial_clearance_mm':.201,'1um_extra_is_serialization_margin_NOT_manufacturing_tolerance':True,'native_uvz_to_world':'[22.6-z,30.7-u,1.2+v]','proper_rotation_determinant':1,'allocation_world_bounds_mm':[[21.15,18.7,1.2],[22.6,30.7,9.0]],'component_mounted_height_requirement_mm':1.05,'current_8_parts_have_NOT_been_qualified_or_placed_for_this_requirement':True,'PCB_thickness_tolerance_solder_swelling_material_and_holding_NOT_qualified':True,'results':results,'all4_fixed_reservation_queries_empty':all(v['empty']for v in results if v['probe']),'guard_all_angle_CAD_minimum_X_mm':guard_min,'guard_all_angle_CAD_X_gap_mm':guard_gap,'guard_bound_reason':'X invariance for raw pane A/B, moving flange B/BI and seam sphere/hull primitives; subtraction cannot add material. Does NOT prove material folding/real motion.','rigid_camera_all_angle_X_gap_mm':rigid_min-22.6,'coil_only_5_saved_poses':coil_rows,'blank_PCB_DRC':0,'blank_PCB_DRC_does_NOT_test_any_electrical_circuit':True,'current_contour_allocation_REJECTED':True,'holder_and_static_power_flex_NOT_done':True,'full_product_fit_mass_runtime_force_life_vitals_operator_NOT_verified':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):sha(f)for f in sorted(sources)}}
(D/'allocation-check.json').write_text(json.dumps(report,indent=2)+'\n');assert report['all4_fixed_reservation_queries_empty'];assert all(v['watertight']and v['winding_consistent']for v in results if not v['probe']);print(report['status'])
