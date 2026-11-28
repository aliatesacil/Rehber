import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze only after isolated rebuild/route/cleanup/native/fault replay matches geometry."""
from pathlib import Path
import os,json,hashlib,zipfile,tempfile,subprocess,shutil
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/merged-sim-power-routing';assert not(O/'review-manifest.json').exists();sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();basefile=R/'hardware/v10/research/merged-sim-power-placement/review-manifest.json';base=json.loads(basefile.read_text());assert all(sha(R/f)==h for f,h in base['files'].items())
files=set(base['files'])|{str(basefile.relative_to(R))}
names=['README.md','build-check.json','route-check.json','cleanup-check.json','cleanup-native-drc.json','native-check.json','render-check.json','escape-analysis.json','routed-before-cleanup.kicad_pcb']
files.update(str((O/n).relative_to(R))for n in names)
for folder in [O/'card',O/'preview']:
 for f in folder.rglob('*'):
  if not f.is_file()or f.suffix=='.kicad_prl'or any(t in f.name for t in ['fanout-geometry','probe']):continue
  files.add(str(f.relative_to(R)))
scripts=['build_merged_sim_power_routing.py','route_merged_sim_power_v44.py','finish_merged_sim_power_v44.py','check_merged_sim_power_v44_native.py','render_merged_sim_power_v44.py','package_merged_sim_power_v44.py']
files.update('scripts/'+s for s in scripts)
for name in names:
 if not name.endswith('.json'):continue
 for f,h in json.loads((O/name).read_text()).get('source_sha256',{}).items():assert sha(R/f)==h,(name,f);files.add(f)
expected=json.loads((O/'native-check.json').read_text());assert expected['native_ERC']==expected['native_DRC']==expected['schematic_parity']==expected['native_unrouted']==0;assert expected['fault_witness_remove_C930_inner_stack']['missing_connection_detected']
manifest={'stage':'MERGED_SIM_POWER_17_REF_62_PAD_6_LAYER_NATIVE_PASS_NOT_HOST_OR_FABRICATION_ACCEPTANCE','files':{f:sha(R/f)for f in sorted(files)},'source_parent_placement_and_nominal_mechanical_hashes_verified':True,'host_migration_and_new_B_flex_NOT_done':True,'HDI_stackup_assembly_current_and_mechanical_product_NOT_qualified':True,'physical_test':False,'goal_complete':False};mp=str((O/'review-manifest.json').relative_to(R));final=R/'release/rehber-birlesik-esim-besleme-kicad-inceleme.zip';replay=[]
with tempfile.TemporaryDirectory(prefix='merged-routing-closure-')as td:
 tmp=Path(td);archive=tmp/'review.zip'
 with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED)as z:
  for f in sorted(files):z.write(R/f,f)
  z.writestr(mp,json.dumps(manifest,indent=2)+'\n')
 T=tmp/'extract';T.mkdir()
 with zipfile.ZipFile(archive)as z:z.extractall(T)
 assert all(sha(T/f)==h for f,h in manifest['files'].items());(T/mp).unlink()
 env={**os.environ,'PYTHONPATH':'/tmp/rehber-build-tools/kicad/usr/lib/python3/dist-packages:'+str(T/'scripts'),'LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu','QT_QPA_PLATFORM':'offscreen'}
 for k in ['MERGED_ROUTE_ANALYZE_ONLY','MERGED_CARD_NET_ORDER']:env.pop(k,None)
 for name in scripts[:-1]:
  q=subprocess.run([str(R/'.tools/placement-python/bin/python'),str(T/'scripts'/name)],cwd=T,env=env,capture_output=True,text=True,timeout=300);(tmp/(name+'.log')).write_text(q.stdout+q.stderr);assert q.returncode==0,(name,q.stdout[-2000:],q.stderr[-3500:]);replay.append({'script':name,'returncode':0});print('Replayed',name,flush=True)
 N=T/'hardware/v10/research/merged-sim-power-routing';actual=json.loads((N/'native-check.json').read_text());assert actual['six_layer_canonical_geometry_sha256']==expected['six_layer_canonical_geometry_sha256'],(actual['six_layer_canonical_geometry_sha256'],expected['six_layer_canonical_geometry_sha256']);assert actual['native_ERC']==actual['native_DRC']==actual['schematic_parity']==actual['native_unrouted']==0;assert actual['native_copper_items']==467 and actual['fault_witness_remove_C930_inner_stack']['ratsnest']==1
 assert actual['functional_pad_groups']==expected['functional_pad_groups']and actual['native_via_span_counts']==expected['native_via_span_counts'];assert actual['parent_mechanical_source_hashes_verified']
 assert all(sha(R/f)==h for f,h in manifest['files'].items()),'Workspace sources changed during replay'
 (O/'review-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');shutil.copyfile(archive,final)
proof={'status':'PASS_SOURCE_CLOSURE_REBUILT_ROUTING_CLEANUP_NATIVE_GRAPH_AND_FAULT_WITNESS_NOT_HOST_OR_PRODUCT_ACCEPTANCE','archive':str(final.relative_to(R)),'archive_sha256':sha(final),'manifest_source_files':len(files),'archive_files':len(files)+1,'prior_frozen_source_files_verified':len(base['files']),'replay':replay,'canonical_six_layer_geometry_sha256':expected['six_layer_canonical_geometry_sha256'],'native_ERC_DRC_parity_unrouted':[0,0,0,0],'native_refs_pads_copper':[17,62,467],'functional_nets_single_group':11,'original_NC_pad_nets_isolated':3,'negative_control_C930_inner_stack_ratsnest':1,'parent_nominal_MCAD_sources_and_identical_component_geometry_verified_NOT_full_device_fit':True,'historical_cutset_analysis_archived_hash_verified_NOT_reexecuted':True,'host_migration_new_B_flex_HDI_stackup_current_assembly_mass_life_runtime_NOT_qualified':True,'physical_test':False,'goal_complete':False}
(R/'release/rehber-birlesik-kart-paket-denetimi.json').write_text(json.dumps(proof,indent=2)+'\n');print(json.dumps(proof,indent=2))
