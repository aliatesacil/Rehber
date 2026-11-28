import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent native courtyard/net-cut and analytic moving-camera audit."""
from pathlib import Path
import os,json,hashlib,math,xml.etree.ElementTree as E
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/rehber-full354-'+k.lower())
from kicad_sexpr import parse,children,child
import trimesh
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/body-full354';d=json.loads((O/'screen.json').read_text());model=json.loads((O/'all354-area-relaxation.json').read_text());base=json.loads((R/'hardware/v10/research/servo-nrf-pocket/all310-rear-options.json').read_text())
for name,sha in d['source_sha256'].items():assert hashlib.sha256((R/name).read_bytes()).hexdigest()==sha,name
assert model['entries'][:255]==base['entries']
for key in ['fixed','exclusions','functional_points','functional_pairs','functional_gaps','hard_nonoverlap_pairs','functional_clusters']:assert model[key]==base[key]
doc=parse((R/'hardware/v10/research/wrist-vitals/crystal/rehber-v24-health-crystal.kicad_pcb').read_text())
refs={next(v[2] for v in children(f,'property') if v[1]=='Reference'):f for f in children(doc,'footprint')};assert len(refs)==354
sumarea=0
for e in model['entries'][255:]:
 f=refs[e['ref']];graphics=[v for v in f if isinstance(v,list) and v[0] in ['fp_rect','fp_line','fp_arc','fp_circle'] and child(v,'layer')[1]=='F.CrtYd']
 assert graphics and all(v[0] in ['fp_rect','fp_line'] for v in graphics)
 assert child(f,'at')[3:]==[] or float(child(f,'at')[3])==0
 from decimal import Decimal as D, ROUND_FLOOR, ROUND_CEILING
 bounds=[]
 for g in graphics:
  a=[D(v) for v in child(g,'start')[1:]];b=[D(v) for v in child(g,'end')[1:]];r=D(child(child(g,'stroke'),'width')[1])/2
  bounds.append((min(a[0],b[0])-r,min(a[1],b[1])-r,max(a[0],b[0])+r,max(a[1],b[1])+r))
 left=min(v[0] for v in bounds)*1000;top=min(v[1] for v in bounds)*1000;right=max(v[2] for v in bounds)*1000;bottom=max(v[3] for v in bounds)*1000
 w=int(right.to_integral_value(rounding=ROUND_CEILING)-left.to_integral_value(rounding=ROUND_FLOOR))+4;h=int(bottom.to_integral_value(rounding=ROUND_CEILING)-top.to_integral_value(rounding=ROUND_FLOOR))+4
 assert e['options'][0]['w']==w and e['options'][0]['h']==h,(e['ref'],w,h)
 sumarea+=w*h
assert sumarea==round(d['new_health_courtyard_only_area_mm2']*1e6)
cut=json.loads((O/'upper-resistor-netlist-cut.json').read_text());moved=set(cut['candidate_refs']);nl=E.parse(R/'hardware/v10/research/wrist-vitals/crystal/netlist.xml').getroot();actual=[]
for net in nl.findall('./nets/net'):
 nodes={(n.get('ref'),n.get('pin')) for n in net.findall('node')};upper={n for n in nodes if n[0] in moved};lower=nodes-upper
 if upper and lower:actual.append((net.get('name'),upper,lower))
expected={v['net']:({(x['ref'],x['pin'])for x in v['upper_nodes']},{(x['ref'],x['pin'])for x in v['lower_nodes']})for v in cut['nets']}
assert len(expected)==len(actual)==126 and all(expected[n]==(a,b)for n,a,b in actual)
# Continuous global lower-Z bound of the rigid moving assembly. Z is affine
# over each triangle, so checking every vertex and its trig extrema covers
# the whole rigid mesh for ALL angles, not only sampled0/15/30/45 poses.
meshpath=R/'mechanical/v19-collar-flanges/stl/moving.stl';mesh=trimesh.load_mesh(meshpath,process=False);hinge_y,hinge_z=25.1,6.35;minz=math.inf;maxz=-math.inf
for x,y,z in mesh.vertices:
 a,b=z-hinge_z,y-hinge_y;points=[0.,math.pi/4];stationary=math.atan2(b,a)
 points.extend(t for k in range(-2,3) if 0<= (t:=stationary+k*math.pi)<=math.pi/4)
 vals=[hinge_z+a*math.cos(t)+b*math.sin(t) for t in points];minz=min(minz,*vals);maxz=max(maxz,*vals)
pcbpath=R/'mechanical/v16-servo-spec/stl/main_pcb_patch.stl';pcb=trimesh.load_mesh(pcbpath,process=False);pcbz=float(pcb.bounds[1,2]);assert abs(pcbz-2.75)<1e-6 and abs(minz-3.65)<1e-5
assembled_limit=minz-pcbz-.1
assert assembled_limit>.79999 and assembled_limit<.80001
# Counterfactual projection credits are ceilings, never actual layout credit.
from shapely.geometry import box
from shapely.ops import unary_union
domain=box(2000,2000,45000,39000)
def free(fixed):return sum(domain.difference(unary_union([box(*v)for v in base['exclusions']]+[box(*v['rect'])for v in fixed if v['side']==s])).area for s in ['F','B'])/1e6
allfree=free(base['fixed']);camera_body_only=free([v for v in base['fixed']if v['ref']!='CAM_BODY'])-allfree;allcamera=free([v for v in base['fixed']if not v['ref'].startswith('CAM_')])-allfree
assert abs(camera_body_only-75.34)<1e-9 and abs(allcamera-198.93375)<1e-9
report={'status':'INDEPENDENT354_AREA_NETCUT_AND_CONTINUOUS_RIGID_Z_AUDIT','new44_native_courtyards_checked':44,'all_old_constraints_preserved':True,'independent_netlist_cut_conductors':126,'rigid_moving_mesh_continuous_angle_range_deg':[0,45],'rigid_moving_global_min_Z_mm':minz,'rigid_moving_global_max_Z_mm':maxz,'PCB_patch_top_Z_mm':pcbz,'nominal_max_assembled_component_height_below_entire_rigid_moving_mesh_with_0_1mm_gap':assembled_limit,'unmodeled_FPC_guard_mounts_tolerances_still_required':True,'counterfactual_camera_body_projection_release_ceiling_mm2':camera_body_only,'counterfactual_allcamera_projection_release_ceiling_mm2':allcamera,'deficit_after_free_upper_resistors_and_free_camera_body_projection_mm2':d['remaining_deficit_even_with_free_upper_board_no_connector_cost_mm2']-camera_body_only,'projection_credits_actually_applied':False,'physical_3D_fit_proven':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):hashlib.sha256(f.read_bytes()).hexdigest()for f in [Path(__file__),O/'screen.json',O/'all354-area-relaxation.json',O/'upper-resistor-netlist-cut.json',meshpath,pcbpath]}}
assert report['deficit_after_free_upper_resistors_and_free_camera_body_projection_mm2']>0
(O/'independent-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k!='source_sha256'}))
