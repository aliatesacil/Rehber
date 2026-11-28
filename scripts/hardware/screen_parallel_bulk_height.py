import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Three catalog-size cap envelopes and shifted RF envelope, not full fit proof."""
from pathlib import Path
import os,json,subprocess,hashlib,re
from concurrent.futures import ThreadPoolExecutor
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/parallel-bulk-candidate'
M=R/'mechanical/v29-parallel-bulk';M.mkdir(exist_ok=True)
assert not (O/'review-manifest.json').exists()
scad=M/'parallel_bulk.scad'
scad.write_text('''// Catalog upper body + PROJECT solder/XY/board allowances; no ferrite height proof.
use <../v25-health-under-battery/health_aux.scad>
use <../v16-servo-spec/rehber_servo_spec.scad>
probe=0;
module bank29(){for(y=[11.3,13.3,15.3])translate([25.055,y-.64,1.01])cube([.78,1.28,1.03]);}
module rf29(){translate([26.3,5.9,.51])cube([12.2,11.2,1.53]);}
if(probe==0){color([.2,.6,.4])bank29();color([.5,.5,.5,.2])fixed25();color([.7,.2,.3,.2])rf29();}
if(probe==1)intersection(){bank29();fixed25();}
if(probe==2)intersection(){bank29();rf29();}
if(probe==3)intersection(){bank29();servo();}
if(probe==4)intersection(){bank29();battery25();}
if(probe==5)intersection(){bank29();aux25();}
if(probe==6)intersection(){rf29();fixed25();}
''')
sources={Path(__file__),scad};pending=[scad]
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
        'bank_nominal_min_left_pocket_gap_after_part_XY_allowance_mm':.055,
        'bank_min_left_gap_if_pocket_has_additional_project_0p04_XY_allowance_mm':.015,
        'left_gap_is_small_and_supplier_mount_floor_pocket_tolerances_NOT_qualified':True,
        'case_pocket_or_bond_NOT_changed':True,
        'shifted_RF_envelope_is_existing_unqualified_package_mount_screen':True,
        'ferrite_height_NOT_in_this_geometry_proof':True,
        'results':results,'source_sha256':initial,'physical_test':False,'goal_complete':False}
(O/'geometry-check.json').write_text(json.dumps(report,indent=2)+'\n')
print(report['status'])
