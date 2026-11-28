import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Complete source closure of frozen placement checkpoint; preserve failed first archive."""
from pathlib import Path
import hashlib,json,zipfile,tempfile,subprocess,os
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/sim-host-routing';sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();parent=R/'hardware/v10/research/vertical-esim/review-manifest.json';P=json.loads(parent.read_text())
assert all((R/k).is_file()and sha(R/k)==v for k,v in P['files'].items()),'Frozen parent source changed'
prior=json.loads((O/'review-manifest.json').read_text());assert all(sha(R/k)==v for k,v in prior['files'].items());files=set(prior['files'])|{str(parent.relative_to(R)),'scripts/audit_wider_modem_connectivity.py','scripts/package_sim_series_source_closure.py'}
files.update(str(f.relative_to(R))for f in O.rglob('*')if f.is_file())
files.update('scripts/'+f for f in ['build_sim_host_routing.py','check_sim_series_placement.py','attempt_sim_host_routing.py','package_sim_series_placement.py'])
manifest={'stage':'v42_THREE_SIM_SERIES_PLACEMENTS_ONLY_ROUTING_REJECTED_REFILL_GND_FINDINGS_OPEN','files':{f:sha(R/f)for f in sorted(files)},'parent_manifest_sha256':sha(parent),'physical_test':False,'goal_complete':False}
closure=R/'release/v42-sim-series-source-closure';closure.mkdir(exist_ok=True);assert not(closure/'review-manifest.json').exists();(closure/'review-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');files.add(str((closure/'review-manifest.json').relative_to(R)));zipfile_path=R/'release/rehber-esim-seri-direnc-yerlesimi-tam-kaynak.zip'
with zipfile.ZipFile(zipfile_path,'w',zipfile.ZIP_DEFLATED)as z:
 for f in sorted(files):z.write(R/f,f)
expected=json.loads((O/'native-check.json').read_text());logs=[]
with tempfile.TemporaryDirectory(prefix='sim-series-zip-replay-')as td:
 T=Path(td)
 with zipfile.ZipFile(zipfile_path)as z:z.extractall(T)
 assert all(sha(T/k)==v for k,v in manifest['files'].items());(T/'hardware/v10/research/sim-host-routing/review-manifest.json').unlink()
 env=os.environ.copy();env['PYTHONPATH']='/tmp/rehber-build-tools/kicad/usr/lib/python3/dist-packages:'+str(T/'scripts')
 python=str(R/'.tools/placement-python/bin/python')
 for script in ['build_sim_host_routing.py','check_sim_series_placement.py','attempt_sim_host_routing.py']:
  q=subprocess.run([python,str(T/'scripts'/script)],cwd=T,env=env,capture_output=True,text=True,timeout=120);logs.append({'script':script,'returncode':q.returncode,'expected_failure':script.startswith('attempt_')})
  if script.startswith('attempt_'):assert q.returncode==1 and "NO_PATH"in q.stderr and "ESIM_CLK"in q.stderr
  else:assert q.returncode==0,(script,q.stdout[-1000:],q.stderr[-2000:])
 actual=json.loads((T/'hardware/v10/research/sim-host-routing/native-check.json').read_text());assert actual['canonical_native_geometry_sha256']==expected['canonical_native_geometry_sha256'];assert actual['native_DRC']==352;assert actual['proper_refill_ratsnest_edges']==724
proof={'status':'PASS_ZIP_SOURCE_HASH_AND_PLACEMENT_REBUILD_NATIVE_CHECK_REPLAY_WITH_EXPECTED_REJECTED_ROUTER','archive':str(zipfile_path.relative_to(R)),'archive_sha256':sha(zipfile_path),'file_count':len(files),'manifest_source_files':len(manifest['files']),'frozen_parent_files_verified':len(P['files']),'replay':logs,'native_placement_fingerprint':expected['canonical_native_geometry_sha256'],'DRC':352,'cached_ratsnest':720,'proper_refill_ratsnest':724,'initial_incomplete_archive_preserved':{'path':'release/rehber-esim-seri-direnc-yerlesimi-inceleme.zip','sha256':sha(R/'release/rehber-esim-seri-direnc-yerlesimi-inceleme.zip'),'reason':'Missing pure graph helper in initial ZIP replay; this supplemental archive supplies it.'},'routing_accepted':False,'physical_test':False,'goal_complete':False}
(R/'release/rehber-esim-seri-direnc-paket-denetimi.json').write_text(json.dumps(proof,indent=2)+'\n');print(json.dumps(proof,indent=2))
