import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze a reproducible placement milestone; routing explicitly remains rejected/incomplete."""
from pathlib import Path
import os,json,hashlib,zipfile,tempfile,subprocess,shutil
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/merged-sim-power-placement'
assert not(O/'review-manifest.json').exists()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
basefile=R/'hardware/v10/research/power-blade-prototype/review-manifest.json';base=json.loads(basefile.read_text())
assert all(sha(R/f)==h for f,h in base['files'].items())
files=set(base['files'])|{str(basefile.relative_to(R))}
files.update(str(f.relative_to(R))for f in O.rglob('*')if f.is_file()and f.suffix!='.kicad_prl')
files.update(str(f.relative_to(R))for f in (R/'mechanical/v43-merged-sim-power').rglob('*')if f.is_file())
reports=['placement-solution.json','placement-native-check.json','mechanical-check.json','render-check.json','routing-research-status.json']
for name in reports:
 d=json.loads((O/name).read_text())
 for f,h in d.get('source_sha256',{}).items():assert sha(R/f)==h,(name,f);files.add(f)
scripts=['solve_merged_sim_power_placement.py','build_merged_sim_power_schematic.py','check_merged_sim_power_placement.py','check_merged_sim_power_mechanics.py','render_merged_sim_power_placement.py','route_merged_sim_power.py','check_merged_sim_power_native.py','package_merged_sim_power_placement.py']
files.update('scripts/'+f for f in scripts)
original=json.loads((O/'placement-native-check.json').read_text());solution=json.loads((O/'placement-solution.json').read_text());mech=json.loads((O/'mechanical-check.json').read_text())
assert original['placement_native_DRC']==original['native_ERC']==0 and original['placement_native_unconnected_groups']==48
assert mech['all5_fixed_queries_empty']and not original['routing_complete']
manifest={'stage':'MERGED_SIM_POWER_PLACEMENT_ONLY_17_REF_62_PAD_NOMINAL_MECHANICAL_SCREEN_ROUTING_INCOMPLETE','files':{f:sha(R/f)for f in sorted(files)},'routed_card_NOT_accepted':True,'host_and_new_flex_NOT_integrated':True,'physical_test':False,'goal_complete':False}
mp=str((O/'review-manifest.json').relative_to(R));final=R/'release/rehber-birlesik-esim-besleme-yerlesimi-inceleme.zip';replay=[]
with tempfile.TemporaryDirectory(prefix='merged-placement-closure-')as td:
 tmp=Path(td);archive=tmp/'review.zip'
 with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED)as z:
  for f in sorted(files):z.write(R/f,f)
  z.writestr(mp,json.dumps(manifest,indent=2)+'\n')
 T=tmp/'extract';T.mkdir()
 with zipfile.ZipFile(archive)as z:z.extractall(T)
 assert all(sha(T/f)==h for f,h in manifest['files'].items());(T/mp).unlink()
 env={**os.environ,'PYTHONPATH':'/tmp/rehber-build-tools/kicad/usr/lib/python3/dist-packages:'+str(T/'scripts'),'LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu','QT_QPA_PLATFORM':'offscreen'}
 # Rebuild placement/schematic first, then repeat every fixed geometry query.
 for name in ['solve_merged_sim_power_placement.py','build_merged_sim_power_schematic.py','check_merged_sim_power_mechanics.py','check_merged_sim_power_placement.py','render_merged_sim_power_placement.py']:
  q=subprocess.run([str(R/'.tools/placement-python/bin/python'),str(T/'scripts'/name)],cwd=T,env=env,capture_output=True,text=True,timeout=240)
  (tmp/(name+'.log')).write_text(q.stdout+q.stderr)
  assert q.returncode==0,(name,q.stdout[-1500:],q.stderr[-2500:])
  replay.append({'script':name,'returncode':0});print('Replayed',name,flush=True)
 N=T/'hardware/v10/research/merged-sim-power-placement'
 ns=json.loads((N/'placement-solution.json').read_text());assert ns['solution']==solution['solution']
 nn=json.loads((N/'placement-native-check.json').read_text());assert nn['native_refs']==17 and nn['original_component_pad_UUIDs_and_contracts']==42 and nn['matched_port_pad_UUIDs_and_contracts']==20 and nn['placement_native_DRC']==nn['native_ERC']==0 and nn['placement_native_unconnected_groups']==48
 nm=json.loads((N/'mechanical-check.json').read_text());assert nm['all5_fixed_queries_empty']and nm['native_component_rows']==mech['native_component_rows']
 for k in ['rigid_camera_Y_gap_including_retained_holder_mm','guard_CAD_Y_gap_including_retained_holder_mm']:assert abs(nm[k]-mech[k])<1e-8
 for a,b in zip(nm['results'],mech['results']):
  assert a['empty']==b['empty']and abs(a['volume_mm3']-b['volume_mm3'])<1e-6
 assert all(sha(R/f)==h for f,h in manifest['files'].items()),'Workspace sources changed during replay'
 (O/'review-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');shutil.copyfile(archive,final)
proof={'status':'PASS_SOURCE_CLOSURE_REBUILT_PLACEMENT_ERC_AND_ALL5_NOMINAL_MECHANICAL_QUERIES_ROUTING_STILL_INCOMPLETE','archive':str(final.relative_to(R)),'archive_sha256':sha(final),'manifest_source_files':len(files),'archive_files':len(files)+1,'prior_frozen_source_files_verified':len(base['files']),'replay':replay,'same_deterministic_CP_placement_reproduced':True,'native_ERC':0,'placement_DRC':0,'unconnected_groups':48,'routing_attempts_archived_hash_verified_NOT_reexecuted':True,'full_routing_acceptance_checker_NOT_passed':True,'host_migration_and_new_B_flex_NOT_done':True,'physical_test':False,'goal_complete':False}
(R/'release/rehber-birlesik-yerlesim-paket-denetimi.json').write_text(json.dumps(proof,indent=2)+'\n');print(json.dumps(proof,indent=2))
