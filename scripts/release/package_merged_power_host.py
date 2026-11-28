import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Publish exact migration sources only after isolated native/MCAD replay; retain failed layout gates."""
from pathlib import Path
import os,json,hashlib,zipfile,tempfile,subprocess,shutil
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/merged-power-host';assert not(O/'review-manifest.json').exists();sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();basefile=R/'hardware/v10/research/merged-sim-power-routing/review-manifest.json';base=json.loads(basefile.read_text());assert all(sha(R/f)==h for f,h in base['files'].items());files=set(base['files'])|{str(basefile.relative_to(R))}
names=['README.md','build-check.json','port-placement-check.json','native-check.json','mechanical-check.json','render-check.json','initial-port-position.kicad_pcb','source-refilled-drc.json'];files.update(str((O/n).relative_to(R))for n in names)
for folder in [O/'host',O/'preview',O/'mechanical-probes',R/'mechanical/v44-power-host-port']:
 for f in folder.rglob('*'):
  if not f.is_file()or f.suffix=='.kicad_prl'or f.name.startswith('source-refilled'):continue
  files.add(str(f.relative_to(R)))
scripts=['build_merged_power_host.py','place_merged_power_host_port.py','check_merged_power_host.py','check_merged_power_host_mechanics.py','render_merged_power_host.py','package_merged_power_host.py'];files.update('scripts/'+s for s in scripts)
for name in names:
 if not name.endswith('.json'):continue
 for f,h in json.loads((O/name).read_text()).get('source_sha256',{}).items():assert sha(R/f)==h,(name,f);files.add(f)
expected=json.loads((O/'native-check.json').read_text());mech=json.loads((O/'mechanical-check.json').read_text());assert expected['host_native_DRC']==366 and expected['source_refilled_native_DRC']==356 and expected['new_host_port_selected_DRC']==0 and not expected['retained_pad_copper_group_changes'];assert mech['all4_reservation_queries_empty']
manifest={'stage':'EIGHT_POWER_PARTS_MIGRATED_ONCE_NEW_HOST_PORT_LOCAL_CLEAR_HOST_ROUTES_AND_FLEX_INCOMPLETE','files':{f:sha(R/f)for f in sorted(files)},'host_whole_DRC366_and_ratsnest735_NOT_accepted_layout':True,'host_port_selected_DRC0_is_local_only':True,'case_and_original_component_constraints_NOT_changed':True,'physical_test':False,'goal_complete':False};mp=str((O/'review-manifest.json').relative_to(R));final=R/'release/rehber-birlesik-guc-ana-kart-entegrasyonu-inceleme.zip';replay=[]
with tempfile.TemporaryDirectory(prefix='power-host-closure-')as td:
 tmp=Path(td);archive=tmp/'review.zip'
 with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED)as z:
  for f in sorted(files):z.write(R/f,f)
  z.writestr(mp,json.dumps(manifest,indent=2)+'\n')
 T=tmp/'extract';T.mkdir()
 with zipfile.ZipFile(archive)as z:z.extractall(T)
 assert all(sha(T/f)==h for f,h in manifest['files'].items());(T/mp).unlink();env={**os.environ,'PYTHONPATH':'/tmp/rehber-build-tools/kicad/usr/lib/python3/dist-packages:'+str(T/'scripts'),'LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu','QT_QPA_PLATFORM':'offscreen'}
 for name in scripts[:-1]:
  q=subprocess.run([str(R/'.tools/placement-python/bin/python'),str(T/'scripts'/name)],cwd=T,env=env,capture_output=True,text=True,timeout=240);(tmp/(name+'.log')).write_text(q.stdout+q.stderr);assert q.returncode==0,(name,q.stdout[-1800:],q.stderr[-3000:]);replay.append({'script':name,'returncode':0});print('Replayed',name,flush=True)
 N=T/'hardware/v10/research/merged-power-host';actual=json.loads((N/'native-check.json').read_text());assert actual['host_canonical_native_geometry_sha256']==expected['host_canonical_native_geometry_sha256'];assert actual['host_refs']==284 and actual['card_refs']==17 and actual['total_host_card_unique_pads']==1506;assert actual['host_ERC_errors']==actual['host_schematic_parity']==actual['new_host_port_selected_DRC']==0 and actual['host_ERC_existing_warnings']==4;assert actual['source_refilled_native_DRC']==356 and actual['host_native_DRC']==366 and actual['host_native_ratsnest']==735 and not actual['retained_pad_copper_group_changes'];assert actual['DRC_delta_by_type']==expected['DRC_delta_by_type']
 nm=json.loads((N/'mechanical-check.json').read_text());assert nm['all4_reservation_queries_empty']and nm['native_courtyard_bounds_mm']==mech['native_courtyard_bounds_mm']and nm['power_contacts']==mech['power_contacts']
 assert all(sha(R/f)==h for f,h in manifest['files'].items()),'Workspace source changed during replay';(O/'review-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');shutil.copyfile(archive,final)
proof={'status':'PASS_SOURCE_CLOSURE_EXACT_MIGRATION_PORT_AND_NOMINAL_MCAD_REPLAY_HOST_LAYOUT_STILL_INCOMPLETE','archive':str(final.relative_to(R)),'archive_sha256':sha(final),'manifest_source_files':len(files),'archive_files':len(files)+1,'prior_frozen_source_files_verified':len(base['files']),'replay':replay,'canonical_host_geometry_sha256':expected['host_canonical_native_geometry_sha256'],'original_pad_contracts_once':1482,'new_host_card_pads':1506,'host_card_refs':[284,17],'remaining_original_copper':704,'removed_internal_CT_QOD_copper':90,'host_native_ERC_errors_warnings':[0,4],'host_native_DRC_parity_ratsnest':[366,0,735],'source_refilled_native_DRC_ratsnest':[356,724],'new_host_port_DRC':0,'all4_nominal_port_reservation_queries_empty':True,'old_retained_pad_copper_partition_changes':{},'new_dangling_track_via_warnings':[7,3],'port_routing_flex_fullbody_HDI_current_mass_force_life_runtime_NOT_qualified':True,'default_main_v41_NOT_replaced':True,'physical_test':False,'goal_complete':False};(R/'release/rehber-guc-ana-kart-paket-denetimi.json').write_text(json.dumps(proof,indent=2)+'\n');print(json.dumps(proof,indent=2))
