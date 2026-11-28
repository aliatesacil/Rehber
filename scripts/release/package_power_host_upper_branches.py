import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze after isolated full prune/branch/native/fault replay; do not accept whole-host defects."""
from pathlib import Path
import os,json,hashlib,zipfile,tempfile,subprocess,shutil
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/power-host-routing';assert not(O/'review-manifest.json').exists();sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();basefile=R/'hardware/v10/research/merged-power-host/review-manifest.json';base=json.loads(basefile.read_text());assert all(sha(R/f)==h for f,h in base['files'].items());files=set(base['files'])|{str(basefile.relative_to(R))}
names=['README.md','build-check.json','cleanup-check.json','orphan-check.json','routing-check.json','native-check.json','render-check.json','before-cleanup.kicad_pcb','cleaned-host.kicad_pcb','before-orphan-prune.kicad_pcb','orphan-cleaned-host.kicad_pcb','initial-drc.json','cleanup-final-drc.json','orphan-final-drc.json','upper-before-all-tracks.json','upper-attempt-all-tracks.json','upper-final-drc.json','PRE_health_feed-fault.kicad_pcb','power_ground_return-fault.kicad_pcb'];files.update(str((O/n).relative_to(R))for n in names)
for folder in [O/'host',O/'preview']:
 for f in folder.rglob('*'):
  if not f.is_file()or f.suffix=='.kicad_prl'or'probe'in f.name:continue
  files.add(str(f.relative_to(R)))
scripts=['build_power_host_routing.py','clean_power_host_dangling.py','prune_power_host_orphans.py','route_power_host_upper_branches.py','check_power_host_upper_branches.py','render_power_host_upper_branches.py','package_power_host_upper_branches.py'];files.update('scripts/'+s for s in scripts);files.add('scripts/power_host_native_utils.py')
for name in names:
 if not name.endswith('.json'):continue
 for f,h in json.loads((O/name).read_text()).get('source_sha256',{}).items():assert sha(R/f)==h,(name,f);files.add(f)
expected=json.loads((O/'native-check.json').read_text());assert expected['native_whole_DRC']==334 and expected['native_whole_ratsnest']==715 and expected['native_new_copper_DRC_all_track_errors']==0;assert expected['old_pad_groups_NO_splits']and all(w['required_branch_split_detected']for w in expected['fault_witnesses'])
manifest={'stage':'UPPER_HOST_POWER_RETURN_PULLUP_BRANCHES_LOCAL_PASS_MAIN_LAYOUT_AND_FEED_INCOMPLETE','files':{f:sha(R/f)for f in sorted(files)},'whole_host_DRC334_ratsnest715_NOT_accepted_complete_layout':True,'offbody_MCU_and_lower_buck_feed_confirmed_unrouted':True,'case_body_mass_force_life_runtime_and_physical_flex_NOT_qualified':True,'physical_test':False,'goal_complete':False};mp=str((O/'review-manifest.json').relative_to(R));final=R/'release/rehber-ust-kart-guc-donus-baglantilari-inceleme.zip';replay=[]
with tempfile.TemporaryDirectory(prefix='upper-power-closure-')as td:
 tmp=Path(td);archive=tmp/'review.zip'
 with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED)as z:
  for f in sorted(files):z.write(R/f,f)
  z.writestr(mp,json.dumps(manifest,indent=2)+'\n')
 T=tmp/'extract';T.mkdir()
 with zipfile.ZipFile(archive)as z:z.extractall(T)
 assert all(sha(T/f)==h for f,h in manifest['files'].items());(T/mp).unlink();env={**os.environ,'PYTHONPATH':'/tmp/rehber-build-tools/kicad/usr/lib/python3/dist-packages:'+str(T/'scripts'),'LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu','QT_QPA_PLATFORM':'offscreen'}
 for name in scripts[:-1]:
  q=subprocess.run([str(R/'.tools/placement-python/bin/python'),str(T/'scripts'/name)],cwd=T,env=env,capture_output=True,text=True,timeout=300);(tmp/(name+'.log')).write_text(q.stdout+q.stderr);assert q.returncode==0,(name,q.stdout[-2000:],q.stderr[-3000:]);replay.append({'script':name,'returncode':0});print('Replayed',name,flush=True)
 N=T/'hardware/v10/research/power-host-routing';actual=json.loads((N/'native-check.json').read_text());assert actual['canonical_footprints_conductors_zone_outlines_sha256']==expected['canonical_footprints_conductors_zone_outlines_sha256'];assert actual['native_whole_DRC']==334 and actual['native_whole_ratsnest']==715 and actual['native_new_copper_DRC_all_track_errors']==0;assert actual['final_copper']==512 and actual['host_pad_count']==1444 and actual['old_pad_groups_NO_splits'];assert actual['fault_witnesses'][0]['native_ratsnest']==716 and actual['fault_witnesses'][1]['native_ratsnest']==717;assert actual['branch_pad_groups']==expected['branch_pad_groups'];assert actual['unrouted_offbody_MCU_REQ_PG_and_lower_buck_feed_confirmed']
 for key in ['new_copper_min_foreign_clearance_mm','new_via_min_hole_gap_mm','new_copper_min_track_via_keepout_gap_mm']:assert abs(actual[key]-expected[key])<1e-8
 assert all(sha(R/f)==h for f,h in manifest['files'].items()),'Workspace source changed during replay';(O/'review-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');shutil.copyfile(archive,final)
proof={'status':'PASS_SOURCE_CLOSURE_REBUILT_UPPER_POWER_BRANCHES_AND_FAULT_WITNESSES_NOT_COMPLETE_HOST','archive':str(final.relative_to(R)),'archive_sha256':sha(final),'manifest_source_files':len(files),'archive_files':len(files)+1,'prior_frozen_source_files_verified':len(base['files']),'replay':replay,'canonical_footprints_conductors_zone_outlines_sha256':expected['canonical_footprints_conductors_zone_outlines_sha256'],'host_refs_pads_copper':[284,1444,512],'original_copper_pruned_dangling_orphan_retained':[163,73,468],'new_track_via_items':[29,15],'native_ERC_errors_warnings':[0,4],'native_whole_DRC_ratsnest':[334,715],'new_copper_DRC_all_track_errors':0,'old_pad_groups_NO_splits':True,'fault_witness_missing_feed_and_missing_return_ratsnest':[716,717],'all_native_layer_clearance_and_keepout_screens_pass':True,'offbody_MCU_lower_buck_feed_flex_fullbody_mass_force_life_runtime_NOT_qualified':True,'default_v41_NOT_replaced':True,'physical_test':False,'goal_complete':False};(R/'release/rehber-ust-kart-guc-paket-denetimi.json').write_text(json.dumps(proof,indent=2)+'\n');print(json.dumps(proof,indent=2))
