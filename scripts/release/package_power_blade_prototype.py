import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Publish only after source-closure and isolated replay pass; preserve rejected gates."""
from pathlib import Path
import os,json,hashlib,zipfile,tempfile,subprocess,shutil
import trimesh
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/power-blade-prototype';assert not(O/'review-manifest.json').exists();sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();basefile=R/'release/v42-sim-series-source-closure/review-manifest.json';base=json.loads(basefile.read_text());assert all((R/k).is_file()and sha(R/k)==v for k,v in base['files'].items()),'Frozen source changed'
files=set(base['files'])|{str(basefile.relative_to(R))};files.update(str(f.relative_to(R))for f in O.rglob('*')if f.is_file())
for report in [O/'mechanical-check.json',O/'contour/allocation-check.json',O/'native-check.json',O/'render-check.json']:
 measured=json.loads(report.read_text())['source_sha256'];assert all(sha(R/f)==h for f,h in measured.items()),'Stale report inputs: '+str(report);files.update(measured)
files.update('scripts/'+name for name in ['build_power_blade_prototype.py','route_power_blade_prototype.py','check_power_blade_native.py','check_power_blade_mechanics.py','build_collar_power_contour.py','render_power_blade_review.py','package_power_blade_prototype.py'])
files.update(str(f.relative_to(R))for folder in ['mechanical/v41-power-blade','mechanical/v42-collar-power-contour']for f in (R/folder).rglob('*')if f.is_file())
expected=json.loads((O/'native-check.json').read_text());mechanical=json.loads((O/'mechanical-check.json').read_text());contour=json.loads((O/'contour/allocation-check.json').read_text());assert expected['native_DRC']==expected['native_unrouted']==0;assert mechanical['current_placement_REJECTED']and contour['current_contour_allocation_REJECTED'];assert not mechanical['all9_new_queries_empty']and not contour['all4_fixed_reservation_queries_empty']
manifest={'stage':'STANDALONE_POWER_BLADE_NATIVE_PASS_THREE_MECHANICAL_PROPOSALS_REJECTED_NOT_ADOPTED','files':{k:sha(R/k)for k in sorted(files)},'no_host_migration_or_full_fit_acceptance':True,'physical_test':False,'goal_complete':False};manifest_path=str((O/'review-manifest.json').relative_to(R));final=R/'release/rehber-besleme-karti-reddedilen-yerlesimler-inceleme.zip';replay=[]
with tempfile.TemporaryDirectory(prefix='power-blade-closure-')as td:
 tmp=Path(td);archive=tmp/'review.zip'
 with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED)as z:
  for f in sorted(files):z.write(R/f,f)
  z.writestr(manifest_path,json.dumps(manifest,indent=2)+'\n')
 T=tmp/'extract';T.mkdir()
 with zipfile.ZipFile(archive)as z:z.extractall(T)
 assert all(sha(T/f)==v for f,v in manifest['files'].items());(T/manifest_path).unlink()
 env={**os.environ,'PYTHONPATH':'/tmp/rehber-build-tools/kicad/usr/lib/python3/dist-packages:'+str(T/'scripts'),'LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu','QT_QPA_PLATFORM':'offscreen'};python=R/'.tools/placement-python/bin/python'
 for script in ['build_power_blade_prototype.py','route_power_blade_prototype.py','check_power_blade_native.py','build_collar_power_contour.py']:
  q=subprocess.run([str(python),str(T/'scripts'/script)],cwd=T,env=env,capture_output=True,text=True,timeout=240);(tmp/(script+'.log')).write_text(q.stdout+q.stderr);want=1 if script=='build_collar_power_contour.py'else 0;assert q.returncode==want,(script,q.stdout[-1000:],q.stderr[-3000:]);replay.append({'script':script,'returncode':q.returncode,'expected_rejected_gate':bool(want)})
 new=json.loads((T/'hardware/v10/research/power-blade-prototype/native-check.json').read_text());assert new['canonical_native_geometry_sha256']==expected['canonical_native_geometry_sha256'];assert new['native_ERC']==new['native_DRC']==new['native_unrouted']==new['schematic_parity']==0
 cc=json.loads((T/'hardware/v10/research/power-blade-prototype/contour/allocation-check.json').read_text());assert cc['current_contour_allocation_REJECTED']and not cc['all4_fixed_reservation_queries_empty'];oldfoot=next(v['volume_mm3']for v in contour['results']if v['probe']==1);newfoot=next(v['volume_mm3']for v in cc['results']if v['probe']==1);assert abs(oldfoot-newfoot)<1e-6
 # Replay the two decisive placement rejection gates. The five recorded
 # guard/coil poses are archived/hash-verified, NOT all rerun in ZIP replay.
 for label,probe in [('retained_case',1),('transverse_clutch',6)]:
  f=tmp/(label+'.stl');q=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/openscad','-o',str(f),'-D',f'probe={probe}',str(T/'mechanical/v41-power-blade/power_blade.scad')],cwd=T,env=env,capture_output=True,text=True,timeout=180);assert q.returncode==0 and'ERROR:'not in q.stdout+q.stderr and'WARNING:'not in q.stdout+q.stderr;mesh=trimesh.load_mesh(f,process=True);volume=abs(float(mesh.volume));want=next(v['volume_mm3']for v in mechanical['results']if v['probe']==probe);assert abs(volume-want)<1e-6;replay.append({'probe':probe,'label':label,'positive_overlap_mm3':volume,'rejected':True})
 assert all(sha(R/f)==v for f,v in manifest['files'].items()),'Source changed during replay'
 # Freeze and publish only after all replay assertions; no incomplete archive.
 (O/'review-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');shutil.copyfile(archive,final)
proof={'status':'PASS_SOURCE_CLOSURE_NATIVE_REBUILD_WITH_EXPLICIT_MECHANICAL_REJECTIONS_NOT_FIT_ACCEPTANCE','archive':str(final.relative_to(R)),'archive_sha256':sha(final),'archive_files':len(files)+1,'manifest_source_files':len(files),'prior_frozen_source_files_verified':len(base['files']),'replay':replay,'native_canonical_geometry_sha256':expected['canonical_native_geometry_sha256'],'native_ERC_DRC_unrouted_parity':[0,0,0,0],'all_five_guard_coil_poses_archived_and_hash_verified_but_NOT_ZIP_reexecuted':True,'host_source_and_firmware_NOT_changed':True,'current_power_card_and_notched_allocation_NOT_adopted':True,'physical_test':False,'goal_complete':False}
(R/'release/rehber-besleme-karti-paket-denetimi.json').write_text(json.dumps(proof,indent=2)+'\n');print(json.dumps(proof,indent=2))
