"""Actual transport/GPIO/guard adapter plus actual UART source under doubles."""
from pathlib import Path
import json,hashlib,subprocess,tempfile,os
R=Path(__file__).resolve().parents[1];O=R/'hardware/v10/research/stm32u575-bridge-guard';F=R/'firmware/stm32u575/RehberU575BridgeGuard';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert not(O/'review-manifest.json').exists(),'Frozen stage'
files={Path(__file__),R/'tests/stm32u575/u575_bridge_guard_test.cpp',R/'tests/stm32u575/u575_bridge_uart_test.cpp',R/'tests/stm32u575/u575_bridge_guard_fixture.h'}|set(F.iterdir())|set((R/'tests/stubs/u575_bridge_guard_stubs').rglob('*'))|set((R/'firmware/protocol').glob('*.h'))|{R/'firmware/health'/f for f in ['SingleHealthAdc.h','MotionBusAccess.h','Lis2dw12Fifo.h','HealthRailMonitor.h','VitalReadingGate.h']}
initial={str(p.relative_to(R)):sha(p)for p in files if p.is_file()};tests={};flags=['-std=c++17','-pthread','-O1','-g','-Wall','-Wextra','-Werror','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie','-ffunction-sections','-fdata-sections','-Wl,--gc-sections','-I'+str(R/'tests/stubs/u575_bridge_guard_stubs')]
with tempfile.TemporaryDirectory(prefix='rehber-bridge-guard-test-')as temp:
 for stem in ['u575_bridge_guard','u575_bridge_uart']:
  exe=str(Path(temp)/stem);p=subprocess.run(['g++',*flags,str(R/'tests/stm32u575'/(stem+'_test.cpp')),'-o',exe],text=True,capture_output=True);(O/(stem+'-compile.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
  p=subprocess.run([exe],text=True,capture_output=True,env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0'});(O/(stem+'-test.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr;tests[stem]=json.loads(p.stdout)
assert tests['u575_bridge_guard']['native_bridge_cases']==72
assert tests['u575_bridge_uart']['native_register_mock_cases']==52
assert all(sha(R/f)==h for f,h in initial.items())
report={'status':'PASS_ACTUAL_SHARED_ADC_GPIO_UART_AND_POWER_GUARD_BINDING_WITH_MOCKS','tests':tests,'ASan':True,'UBSan':True,'LSan':False,'TSan':False,'eight_conversion_single_ADC_lease':True,'all28HAL_call_failure_positions_tested':True,'failed_STOP_poisons_all_ADC_users':True,'nested_health_legacy_bridge_ADC_reentry_rejected':True,'GPIO_IDR_readback_and_mode_checks':True,'UART_closed_pin_mode_clock_and_stage_checks':True,'calibration_default_empty':True,'qualification_default_false':True,'accepted_calibration_requires_external_commissioning_assertions_not_proof':True,'real_measured_calibration_shipped':False,'reconfigure_discards_prior_OFF_evidence':True,'stale_guard_UART_ready_check_requests_shutdown':True,'HAL_and_pin_and_ADC_and_time_effects_mocked':True,'main_cpp_executed_on_host':False,'physical_test':False,'goal_complete':False,'source_sha256':initial}
(O/'test-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(tests))
