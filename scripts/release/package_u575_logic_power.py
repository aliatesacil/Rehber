import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Package the bounded motion binding review, preserving original source layout."""
from pathlib import Path
import hashlib,json,zipfile
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/stm32u575-logic-power';F=R/'firmware/stm32u575/RehberU575LogicPower';D=R/'release/firmware/stm32u575-logic-power'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
# Reject outdated build/test evidence rather than packaging unreviewed changes.
for name in ['target-build-check.json','read-test-check.json','native-check.json','source-review.json']:
 proof=json.loads((O/name).read_text())
 for rel,h in {**proof.get('source_sha256',{}),**proof.get('artifacts',{})}.items():assert sha(R/rel)==h,rel
frozen=[]
for stage in ['stm32u575-health-isolate','wrist-vitals/rail-sense','health-logic-power']:
 proof=json.loads((R/'hardware/v10/research'/stage/'review-manifest.json').read_text())
 for rel,h in proof['files'].items():assert sha(R/rel)==h,rel
 frozen.append({'stage':stage,'files_unchanged':len(proof['files'])})
files={p for p in F.rglob('*')if p.is_file()}|{p for p in D.iterdir()if p.is_file()}
files|={p for p in O.rglob('*')if p.is_file()and p.name not in ['review-manifest.json','package-check.json']}
files|={R/'firmware/health'/q for q in ['VitalReadingGate.h','Lis2dw12Fifo.h','MotionBusAccess.h','HealthRailMonitor.h','SingleHealthAdc.h','LogicPowerSequence.h']}
files|={p for p in (R/'tests/stm32u575').glob('u575_logic_power*test.cpp')}
files|={R/'tests/stm32u575'/q for q in ['lis2dw12_fifo_test.cpp','health_logic_power_test.cpp','u575_logic_power_isolation_test.cpp','u575_logic_power_regression_hooks.cpp','u575_nrf_host_fixture.h','u575_flash_fixture.h']}
files|={p for p in (R/'tests/stubs/u575_lid_stubs').rglob('*')if p.is_file()}
files|={R/'hardware/v10/research/stm32u575-lid-capture/synthetic-uxga.jpg',R/'hardware/current-requirements.json'}
files|={R/'scripts'/_script_path(q) for q in ['build_u575_logic_power.py','test_u575_logic_power.py','check_u575_logic_power_native.py','package_u575_logic_power.py']}
b=json.loads((O/'target-build-check.json').read_text());t=json.loads((O/'read-test-check.json').read_text())
manifest={'stage':'stm32-ADC-logic-power-binding-and-single-monitor-ownership','binary_bytes':b['binary_bytes'],'tests_scopes':'mocked exhaustive register/value and register/length scans; fault/lifecycle/GPIO and inherited camera/lid/power/navigation regressions; not physical tests','mocked_scenarios_and_combinations':sum(q['scenarios']for q in t['tests']),'assertions':sum(q['assertions']for q in t['tests']),'motion_FIFO_HAL_application_poll_bound':True,'health_rail_ADC_adapter_and_poll_bound':True,'health_rail_ADC_autostart':False,'health_rail_thresholds_qualified':False,'boot_GPIO_single_initialization_source_fixed':True,'factory_odd_address_uses_byte_reads':True,'full_health_GPIO_isolation_in_PRE_owner':True,'analog_rail_discharge_verified':False,'logic_power_sequence_application_bound':True,'motion_grant_uses_logic_power_ready':True,'STOP_defers_normal_lease_release_to_sequence':True,'automatic_health_start':False,'health_logic_power_enable_implemented':True,'hub_host_feed_implemented':False,'physical_test':False,'production_ready':False,'goal_complete':False,'frozen_parent_manifests_verified':frozen,'files':{str(p.relative_to(R)):sha(p)for p in sorted(files)}}
m=O/'review-manifest.json';m.write_text(json.dumps(manifest,indent=2)+'\n');files.add(m)
z=R/'release/rehber-stm32-adc-logic-guc-baglantisi-inceleme.zip'
with zipfile.ZipFile(z,'w',zipfile.ZIP_DEFLATED,compresslevel=9)as a:
 for p in sorted(files):a.write(p,str(p.relative_to(R)))
with zipfile.ZipFile(z)as a:
 assert a.testzip()is None
 assert set(a.namelist())=={str(p.relative_to(R))for p in files}
 for p in files:assert hashlib.sha256(a.read(str(p.relative_to(R)))).hexdigest()==sha(p)
check={'status':'PASS_BUILD_TEST_NATIVE_SOURCE_AND_ZIP_HASHES','ZIP':str(z.relative_to(R)),'zip_sha256':sha(z),'ZIP_files':len(files),'ZIP_bytes':z.stat().st_size,'manifest_files':len(manifest['files']),'frozen_parent_manifests_verified':frozen,'physical_test':False,'goal_complete':False}
(O/'package-check.json').write_text(json.dumps(check,indent=2)+'\n');print(json.dumps(check))
