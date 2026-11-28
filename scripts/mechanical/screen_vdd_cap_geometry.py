import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import os,json,re,hashlib,subprocess,math
from concurrent.futures import ThreadPoolExecutor
import pcbnew as p
from shapely.geometry import Polygon,box,Point,LineString
import trimesh
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/vdd-filter-route';M=R/'mechanical/v28-vdd-cap';assert not(O/'review-manifest.json').exists();sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();spec=json.loads((O/'build-check.json').read_text());board=O/'rehber-v33-vdd-filter.kicad_pcb';b=p.LoadBoard(str(board));fps={f.GetReference():f for f in b.GetFootprints()}
def rect(f):
 layer=p.B_CrtYd if f.GetLayer()==p.B_Cu else p.F_CrtYd;rs=[q.GetBoundingBox()for q in f.GraphicalItems()if q.GetLayer()==layer];return box(min(p.ToMM(q.GetX())for q in rs)-100,min(p.ToMM(q.GetY())for q in rs)-100,max(p.ToMM(q.GetRight())for q in rs)-100,max(p.ToMM(q.GetBottom())for q in rs)-100)
cut=R/'mechanical/v26-lowered-main/lowered_main.scad';text=cut.read_text().split('module main26(){',1)[1].split('module uncut26(){',1)[0];polys=[Polygon(json.loads(s))for s in re.findall(r'polygon\((\[\[.*?\]\])\);',text)];outline=polys[0]
for hole in polys[1:]:outline=outline.difference(hole)
r=rect(fps['C904']);assert outline.buffer(-.6+1e-6).covers(r);nearest=min(r.distance(rect(other))for ref,other in fps.items()if ref!='C904'and other.GetLayer()==p.B_Cu);assert nearest>=.1-1e-6
newids=set(spec['new_object_UUIDs']);gaps=[]
for q in b.GetTracks():
 if q.m_Uuid.AsString()not in newids:continue
 if isinstance(q,p.PCB_VIA):g=Point(p.ToMM(q.GetPosition().x)-100,p.ToMM(q.GetPosition().y)-100);rad=p.ToMM(q.GetWidth(q.TopLayer()))/2
 else:g=LineString([(p.ToMM(v.x)-100,p.ToMM(v.y)-100)for v in [q.GetStart(),q.GetEnd()]]);rad=p.ToMM(q.GetWidth())/2
 gap=g.distance(outline.boundary)-rad;assert outline.covers(g)and gap>=.5-1e-6,(q.m_Uuid.AsString(),gap);gaps.append(gap)
for z in spec['new_zones']:
 poly=Polygon(z['body_polygon_mm']);assert outline.covers(poly)and poly.distance(outline.boundary)>=.5-1e-6
# Catalog maximum0.70 plus PROJECT0.15 solder; floor model nominal1mm.
height=.7+.15;zlo=1.96-height;zhi=2.04;assert math.isclose(zlo,1.11,abs_tol=1e-12)
scad=M/'near_vdd_cap.scad';scad.write_text('''// Reference body maxima + unqualified solder/XY/mount allowances. Not full fit.
use <../v25-health-under-battery/health_aux.scad>
use <../v16-servo-spec/rehber_servo_spec.scad>
probe=0;
module cap28(){translate([23.96,9.36,1.11])cube([1.28,.78,.93]);}
if(probe==0){color([.2,.6,.4])cap28();color([.5,.5,.5,.2])fixed25();color([.7,.2,.3,.2])nrf_rear();}
if(probe==1)intersection(){cap28();fixed25();}
if(probe==2)intersection(){cap28();nrf_rear();}
if(probe==3)intersection(){cap28();servo();}
if(probe==4)intersection(){cap28();battery25();}
if(probe==5)intersection(){cap28();aux25();}
''')
sources={Path(__file__),O/'build-check.json',board,cut,scad};pending=[scad]
while pending:
 f=pending.pop()
 for rel in re.findall(r'(?:use|include)\s*<([^>]+)>',f.read_text())+re.findall(r'import\("([^"\n]+)"',f.read_text()):
  q=(f.parent/rel).resolve();assert q.is_file(),q
  if q not in sources:sources.add(q);pending.append(q)if q.suffix=='.scad'else None
initial={str(f.relative_to(R)):sha(f)for f in sorted(sources)};out=O/'height-probes';out.mkdir(exist_ok=True);env={**os.environ,'LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu','QT_QPA_PLATFORM':'offscreen'}
def run(job):
 name,num=job;f=out/(name+'.stl')
 if f.exists():f.unlink()
 q=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/openscad','-o',str(f),'-D',f'probe={num}',str(scad)],env=env,capture_output=True,text=True,timeout=240);log=q.stdout+q.stderr;(out/(name+'.log')).write_text(log);assert 'ERROR:'not in log,log
 if q.returncode==1 and'Current top level object is empty.'in log:assert not f.exists();state='EMPTY_RESERVATION_INTERSECTION';volume=0.
 else:assert not q.returncode and f.exists(),log;volume=abs(float(trimesh.load_mesh(f,process=False).volume));state='UNRESOLVED_RESERVATION_OVERLAP'if volume>1e-6 else'CONTACT_UNQUALIFIED'
 row={'probe':name,'status':state,'volume_mm3':volume};print(json.dumps(row),flush=True);return row
with ThreadPoolExecutor(max_workers=2)as pool:results=list(pool.map(run,[('C904_case',1),('C904_RF',2),('C904_servo',3),('C904_battery',4),('C904_health',5)]))
assert all(sha(R/f)==h for f,h in initial.items());servo=box(23.8,3.6,45,18.6);bulk_shadow=rect(fps['C903']).intersection(servo).area
report={'status':'C904_BACK_COURTYARD_CATALOG_HEIGHT_SCREEN_AND_NEW_COPPER_CLEARANCE','C904_courtyard_body_XY_mm':list(r.bounds),'C904_nearest_same_B_face_courtyard_gap_mm':nearest,'C904_future_cut_courtyard_inset_mm':.6,'all_new_copper_future_cut_clearance_min_mm':min(gaps),'native_Edge_Cuts_not_changed':True,'C904_Murata_reference_dimension_max_mm':[1.2,.7,.7],'C904_reference_sheet_not_approval_or_procured_lot':True,'project_solder_height_mm':.15,'project_XY_placement_allowance_mm':.04,'main_bottom_Z_screen_mm':[1.96,2.04],'C904_swept_Z_screen_mm':[zlo,zhi],'nominal_local_floor_top_mm':1.,'calculated_floor_gap_mm':zlo-1.,'floor_solder_mount_tolerances_unqualified_NOT_robust_min_gap':True,'results':results,'C903_F_courtyard_under_servo_area_mm2':bulk_shadow,'FB901_F_courtyard_under_servo_area_mm2':rect(fps['FB901']).intersection(servo).area,'C903_existing_height_placement_conflict_NOT_solved':bulk_shadow>0,'C903_and_FB901_far_from_VDD_NOT_RF_qualified':True,'whole_body_mass_runtime_safe_actuation_and_health_NOT_verified':True,'physical_test':False,'goal_complete':False,'source_sha256':initial}
(O/'geometry-check.json').write_text(json.dumps(report,indent=2)+'\n');print('C904 nominal floor gap',zlo-1.,'C903 F servo shadow area',bulk_shadow)
