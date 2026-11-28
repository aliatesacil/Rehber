import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Three catalog-size cap envelopes and shifted RF envelope, not full fit proof."""
from pathlib import Path
import os,json,subprocess,hashlib,re
from concurrent.futures import ThreadPoolExecutor
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/bank-pocket-clearance'
M=R/'mechanical/v30-bank-clearance';M.mkdir(exist_ok=True)
assert not (O/'review-manifest.json').exists()
native=json.loads((O/'native-check.json').read_text())
centers=native['bank_actual_native_centers_mm']
assert len({xy[0]for xy in centers.values()})==1
bank_x=next(iter(centers.values()))[0]
body_xy_allowance=.04; pocket_xy_allowance=.04; cap_width_upper=.7
bank_xmin=bank_x-cap_width_upper/2-body_xy_allowance
pocket_left=25.
nominal_gap=bank_xmin-pocket_left
conditional_gap=nominal_gap-pocket_xy_allowance
rf_xmin=native['RF_actual_native_center_mm'][0]-12.2/2-body_xy_allowance
body_gap=rf_xmin-(bank_x+cap_width_upper/2+body_xy_allowance)
assert conditional_gap>=.1 and body_gap>=.1
assert abs(bank_xmin-25.155)<1e-8 and abs(rf_xmin-26.26)<1e-8, 'SCAD envelope/datums must follow native positions'
scad=M/'bank_clearance.scad'
scad.write_text('''// Catalog upper body + PROJECT solder/XY/board allowances; no ferrite height proof.
use <../v25-health-under-battery/health_aux.scad>
use <../v16-servo-spec/rehber_servo_spec.scad>
probe=0;
module bank30(){for(y=[11.3,13.3,15.3])translate([25.155,y-.64,1.01])cube([.78,1.28,1.03]);}
module rf30(){translate([26.26,5.86,.51])cube([12.28,11.28,1.53]);}
if(probe==0){color([.2,.6,.4])bank30();color([.5,.5,.5,.2])fixed25();color([.7,.2,.3,.2])rf30();}
if(probe==1)intersection(){bank30();fixed25();}
if(probe==2)intersection(){bank30();rf30();}
if(probe==3)intersection(){bank30();servo();}
if(probe==4)intersection(){bank30();battery25();}
if(probe==5)intersection(){bank30();aux25();}
if(probe==6)intersection(){rf30();fixed25();}
''')
sources={Path(__file__),scad,O/'native-check.json'};pending=[scad]
while pending:
    f=pending.pop()
    for rel in re.findall(r'(?:use|include)\s*<([^>]+)>',f.read_text())+re.findall(r'import\("([^"\n]+)"',f.read_text()):
        q=(f.parent/rel).resolve();assert q.is_file(),q
        if q not in sources:sources.add(q);pending.append(q)if q.suffix=='.scad'else None
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
initial={str(p.relative_to(R)):sha(p) for p in sorted(sources)}
out=O/'height-probes';out.mkdir(exist_ok=True)
env={**os.environ,'LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu','QT_QPA_PLATFORM':'offscreen'}
def run(job):
    label,n=job;f=out/(label+'.stl')
    if f.exists():f.unlink()
    q=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/openscad','-o',str(f),'-D',f'probe={n}',str(scad)],env=env,capture_output=True,text=True,timeout=240)
    log=q.stdout+q.stderr;(out/(label+'.log')).write_text(log)
    assert q.returncode==1 and 'Current top level object is empty.'in log and 'ERROR:'not in log and not f.exists(),(label,log)
    return {'probe':label,'status':'EMPTY_RESERVATION_INTERSECTION'}
with ThreadPoolExecutor(max_workers=2)as pool:
    results=list(pool.map(run,[('bank_case',1),('bank_shifted_RF',2),('bank_servo',3),('bank_battery',4),('bank_health',5),('shifted_RF_case',6)]))
assert all(sha(R/f)==h for f,h in initial.items())
report={'status':'PASS_SIX_SCOPED_ENVELOPE_PROBES_NOT_FULL_FIT',
        'catalog_cap_MPN':'GRM158R61A226ME15D','reference_upper_body_mm':[1.2,.7,.8],
        'project_solder_height_mm':.15,'project_XY_allowance_mm':.04,
        'bank_swept_bottom_top_Z_mm':[1.01,2.04],
        'bank_calculated_gap_to_nominal_RF_insulation_mm':.64,
        'bank_actual_native_centers_mm':centers,
        'bank_body_xmin_after_part_XY_allowance_mm':bank_xmin,
        'bank_nominal_min_left_pocket_gap_after_part_XY_allowance_mm':nominal_gap,
        'bank_min_left_gap_if_pocket_has_additional_project_0p04_XY_allowance_mm':conditional_gap,
        'supplier_mount_floor_pocket_tolerances_NOT_qualified':True,
        'bank_to_RF_body_gap_with_both_project_XY_allowances_mm':body_gap,
        'project_minimum_body_and_pocket_gap_mm':.1,
        'project_XY_screen_passes_NOT_manufacturing_acceptance':True,
        'case_pocket_or_bond_NOT_changed':True,
        'shifted_RF_envelope_is_existing_unqualified_package_mount_screen':True,
        'ferrite_height_NOT_in_this_geometry_proof':True,
        'results':results,'source_sha256':initial,'physical_test':False,'goal_complete':False}
(O/'geometry-check.json').write_text(json.dumps(report,indent=2)+'\n')
print(report['status'])
