import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Thin ferrite reference envelope against the retained, uncut case floor."""
from pathlib import Path
import os,json,re,hashlib,subprocess,math
from concurrent.futures import ThreadPoolExecutor
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/thin-ferrite-candidate'
M=R/'mechanical/v32-thin-ferrite';M.mkdir(exist_ok=True);assert not(O/'review-manifest.json').exists()
n=json.loads((O/'native-check.json').read_text());assert n['FB901_candidate_MPN']=='BLM18SG260TN1D'
assert all(math.isclose(a,b)for a,b in zip(n['FB901_native_center_body_mm'],[25.18,7.4]))
scad=M/'thin_ferrite.scad';scad.write_text('''// Existing uncut floor retained. Thin reference body plus PROJECT mount/datum/XY allowances.
use <../v25-health-under-battery/health_aux.scad>
use <../v16-servo-spec/rehber_servo_spec.scad>
use <../v30-bank-clearance/bank_clearance.scad>
probe=0;
module ferrite32(){translate([24.665,6.485,1.16])cube([1.03,1.83,.88]);}
module worst_fixed32(){fixed25();translate([24.5,6.3,1])cube([.54,2.2,.04]);}
if(probe==0){color([.25,.5,.8,.7])ferrite32();color([.5,.5,.5,.25])fixed25();}
if(probe==1)intersection(){ferrite32();fixed25();}
if(probe==2)intersection(){ferrite32();worst_fixed32();}
if(probe==3)intersection(){ferrite32();rf30();}
if(probe==4)intersection(){ferrite32();servo();}
if(probe==5)intersection(){ferrite32();battery25();}
if(probe==6)intersection(){ferrite32();aux25();}
if(probe==7)intersection(){worst_fixed32();union(){bank30();rf30();}}
''')
sources={Path(__file__),scad,O/'native-check.json'};pending=[scad]
while pending:
 f=pending.pop()
 for rel in re.findall(r'(?:use|include)\s*<([^>]+)>',f.read_text())+re.findall(r'import\("([^"\n]+)"',f.read_text()):
  q=(f.parent/rel).resolve();assert q.is_file(),q
  if q not in sources:sources.add(q);pending.append(q)if q.suffix=='.scad'else None
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();initial={str(p.relative_to(R)):sha(p)for p in sorted(sources)}
out=O/'height-probes';out.mkdir(exist_ok=True)
env={**os.environ,'LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu','QT_QPA_PLATFORM':'offscreen'}
def run(job):
 label,num=job;f=out/(label+'.stl')
 if f.exists():f.unlink()
 q=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/openscad','-o',str(f),'-D',f'probe={num}',str(scad)],env=env,capture_output=True,text=True,timeout=240)
 log=q.stdout+q.stderr;(out/(label+'.log')).write_text(log)
 assert q.returncode==1 and'Current top level object is empty.'in log and'ERROR:'not in log and not f.exists(),(label,log)
 return {'probe':label,'status':'EMPTY_RESERVATION_INTERSECTION'}
with ThreadPoolExecutor(max_workers=2)as pool:results=list(pool.map(run,[('uncut_case',1),('uncut_floor_upper_allowance',2),('RF',3),('servo',4),('battery',5),('health',6),('existing_bank_RF_uncut_case',7)]))
assert all(sha(R/f)==h for f,h in initial.items())
report={'status':'THIN_FERRITE_SEVEN_SCOPED_PROBES_PASS_UNCUT_FLOOR_RETAINED',
 'reference_upper_body_mm':[1.75,.95,.65],'project_solder_height_mm':.15,'project_XY_allowance_mm':.04,
 'ferrite_bottom_Z_mm':1.16,'nominal_case_floor_Z_mm':1.,'project_floor_Z_allowance_mm':.04,'project_pocket_XY_allowance_mm':.04,
 'conditional_ferrite_floor_gap_mm':.12,'original_floor_and_steel_bond_geometries_retained':True,
 'v36_local_relief_NOT_used':True,'nominal_polymer_over_bond_recess_mm':.568,
 'conditional_min_polymer_with_floor_and_recess_allowances_mm':.488,
 'manufacturer_mount_tolerances_strength_insulation_fullfit_NOT_verified':True,
 'new_26ohm_ferrite_NOT_electrically_qualified_as22ohm_replacement':True,
 'results':results,'source_sha256':initial,'physical_test':False,'goal_complete':False}
(O/'geometry-check.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'])
