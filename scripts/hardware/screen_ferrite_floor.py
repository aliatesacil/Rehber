import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Catalog ferrite envelope: reproduce old collision, screen a local relief."""
from pathlib import Path
import os,json,subprocess,hashlib,re,math
from concurrent.futures import ThreadPoolExecutor
import trimesh
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/ferrite-floor-candidate'
M=R/'mechanical/v31-ferrite-floor';M.mkdir(exist_ok=True)
assert not (O/'review-manifest.json').exists()
native=json.loads((O/'native-check.json').read_text())
cx,cy=native['FB901_native_center_body_mm'];assert math.isclose(cx,25.18)and math.isclose(cy,7.4)
assert native['FB901_native_orientation_deg']==90
length,width,height=1.75,.95,.95
xy=.04;solder=.15;board_low=1.96
xlo=cx-width/2-xy;ylo=cy-length/2-xy;zlo=board_low-height-solder
assert math.isclose(xlo,24.665)and math.isclose(ylo,6.485)and math.isclose(zlo,.86)
floor=.70;floor_tol=.04;bond_top=.432;bond_top_tol=.04
worst_floor_gap=zlo-(floor+floor_tol)
worst_retained_polymer=(floor-floor_tol)-(bond_top+bond_top_tol)
left_gap=xlo-(24.5+.04);side_gap=ylo-(6.3+.04)
assert min(worst_floor_gap,left_gap,side_gap)>=.1
scad=M/'ferrite_floor.scad'
scad.write_text('''// Reference upper ferrite + PROJECT solder, datum and XY allowances. Not mechanical qualification.
use <../v25-health-under-battery/health_aux.scad>
use <../v16-servo-spec/rehber_servo_spec.scad>
use <../v30-bank-clearance/bank_clearance.scad>
probe=0;
module ferrite31(){translate([24.665,6.485,.86])cube([1.03,1.83,1.18]);}
module rounded_relief31(pos,size){translate(pos)hull()for(x=[.1,size[0]-.1])for(y=[.1,size[1]-.1])translate([x,y,0])cylinder(r=.1,h=size[2],$fn=64);}
module relief31(worst=false){
 if(!worst)rounded_relief31([24.5,6.3,.70],[1.3,2.2,.40]);
 if(worst)rounded_relief31([24.54,6.34,.74],[1.22,2.12,.36]);
}
module fixed31(worst=false){difference(){fixed25();relief31(worst);}}
module deepest31(){translate([24.46,6.26,.66])cube([1.38,2.28,.50]);}
if(probe==0){color([.25,.5,.8,.7])ferrite31();color([.5,.5,.5,.25])fixed31();}
if(probe==1)intersection(){ferrite31();fixed25();}
if(probe==2)intersection(){ferrite31();fixed31();}
if(probe==3)intersection(){ferrite31();fixed31(true);}
if(probe==4)intersection(){ferrite31();rf30();}
if(probe==5)intersection(){ferrite31();servo();}
if(probe==6)intersection(){ferrite31();battery25();}
if(probe==7)intersection(){ferrite31();aux25();}
if(probe==8)difference(){fixed25();fixed31();}
if(probe==9)intersection(){deepest31();union(){rear_plate();rear_bond();}}
if(probe==10)intersection(){fixed31(true);union(){bank30();rf30();}}
''')
sources={Path(__file__),scad,O/'native-check.json'};pending=[scad]
while pending:
    f=pending.pop()
    for rel in re.findall(r'(?:use|include)\s*<([^>]+)>',f.read_text())+re.findall(r'import\("([^"\n]+)"',f.read_text()):
        q=(f.parent/rel).resolve();assert q.is_file(),q
        if q not in sources:sources.add(q);pending.append(q)if q.suffix=='.scad'else None
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
initial={str(p.relative_to(R)):sha(p)for p in sorted(sources)}
out=O/'height-probes';out.mkdir(exist_ok=True)
env={**os.environ,'LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu','QT_QPA_PLATFORM':'offscreen'}
def run(job):
    label,n,expected=job;f=out/(label+'.stl')
    if f.exists():f.unlink()
    q=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/openscad','-o',str(f),'-D',f'probe={n}',str(scad)],env=env,capture_output=True,text=True,timeout=240)
    log=q.stdout+q.stderr;(out/(label+'.log')).write_text(log);assert 'ERROR:'not in log,(label,log)
    if expected is None:
        assert q.returncode==1 and 'Current top level object is empty.'in log and not f.exists(),(label,log)
        result={'probe':label,'status':'EMPTY_RESERVATION_INTERSECTION','volume_mm3':0.}
    else:
        assert q.returncode==0 and f.exists(),(label,log)
        rawmesh=trimesh.load_mesh(f,process=False);volume=abs(float(rawmesh.volume))
        mesh=trimesh.load_mesh(f,process=True) # STL repeats vertices per triangle; weld equal positions for topology.
        assert math.isclose(abs(float(mesh.volume)),volume,rel_tol=0,abs_tol=1e-8)
        assert mesh.is_watertight and math.isclose(volume,expected,rel_tol=0,abs_tol=2e-5),(label,volume,expected)
        # Triangle summation may differ by floating-point ulps; retain 1e-9 mm³ report precision.
        result={'probe':label,'status':'EXPECTED_POSITIVE_VOLUME_WITNESS','volume_mm3':round(volume,9)}
    print(json.dumps(result),flush=True);return result
jobs=[('old_case_collision',1,.335*1.83*.14),('relieved_case',2,None),('relieved_case_worst_allowances',3,None),
      ('ferrite_RF',4,None),('ferrite_servo',5,None),('ferrite_battery',6,None),('ferrite_health',7,None),
      ('removed_polymer',8,.5*2.2*.3-2*(.1**2-math.pi*.1**2/4)*.3),('deepest_relief_steel_bond',9,None),('existing_bank_RF_new_case',10,None)]
with ThreadPoolExecutor(max_workers=2)as pool:results=list(pool.map(run,jobs))
assert all(sha(R/f)==h for f,h in initial.items())
report={'status':'OLD_FERRITE_CASE_COLLISION_REPRODUCED_LOCAL_RELIEF_SCREEN_PASSES_NOT_STRENGTH_PROOF',
        'FB901_candidate_MPN':'BLM18SD220SN1D','reference_upper_body_mm':[length,width,height],
        'project_solder_height_mm':solder,'project_part_XY_allowance_mm':xy,
        'ferrite_swept_body_xyz_min_mm':[xlo,ylo,zlo],'ferrite_swept_size_mm':[1.03,1.83,1.18],
        'old_nominal_floor_penetration_mm':1-zlo,'proposed_floor_Z_mm':floor,'project_floor_Z_allowance_mm':floor_tol,
        'nominal_relief_XY_bounds_mm':[24.5,6.3,25.8,8.5],'relief_corner_radius_mm':.1,
        'positive_STL_volume_tolerance_mm3':2e-5,'STL_duplicate_vertices_welded_for_watertight_check_volume_preserved':True,
        'reported_positive_volume_precision_mm3':1e-9,
        'conditional_floor_gap_mm':worst_floor_gap,'conditional_relief_left_gap_mm':left_gap,'conditional_relief_Y_gap_mm':side_gap,
        'nominal_polymer_thickness_over_bond_recess_mm':floor-bond_top,
        'conditional_min_polymer_thickness_with_floor_and_recess_allowances_mm':worst_retained_polymer,
        'thin_remaining_polymer_strength_creep_and_manufacture_NOT_verified':True,
        'steel_and_adhesive_geometries_NOT_changed':True,'relief_changes_local_floor_only':True,
        'remaining_dielectric_coating_or_insulation_provision_NOT_qualified':True,
        'catalog_and_project_allowances_NOT_supplier_assembly_acceptance':True,
        'results':results,'source_sha256':initial,'full_fit_PI_mass_runtime_safe_actuation_health_NOT_verified':True,
        'physical_test':False,'goal_complete':False}
(O/'geometry-check.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'])
