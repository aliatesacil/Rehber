import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Execute new real-header integration and changed-header regressions; effects mocked."""
from pathlib import Path
import hashlib,json,os,re,subprocess
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/stm32u575-logic-power';F=R/'firmware/stm32u575/RehberU575LogicPower'
O.mkdir(parents=True,exist_ok=True)
names=['u575_logic_power_read_test','u575_logic_power_motion_test','u575_logic_power_application_test','u575_logic_power_capture_test','u575_logic_power_hardware_test','u575_logic_power_lease_test','u575_logic_power_gpio_test','u575_logic_power_test','lis2dw12_fifo_test','u575_logic_power_monitor_test','u575_logic_power_isolation_test','u575_logic_power_binding_test','health_logic_power_test']
rows=[];files={Path(__file__),R/'tests/stm32u575/u575_nrf_host_fixture.h',R/'tests/stm32u575/u575_flash_fixture.h',R/'hardware/v10/research/stm32u575-lid-capture/synthetic-uxga.jpg'}
for name in names:
 src=R/'tests/stm32u575'/(name+'.cpp');exe=Path('/tmp')/('rehber-'+name);files.add(src);files.add(R/'tests/stm32u575/u575_logic_power_regression_hooks.cpp');files.add(R/'firmware/health/VitalReadingGate.h');files.add(R/'firmware/health/MotionBusAccess.h');files.add(R/'firmware/health/Lis2dw12Fifo.h');files.add(R/'firmware/health/HealthRailMonitor.h');files.add(R/'firmware/health/SingleHealthAdc.h');files.add(R/'firmware/health/LogicPowerSequence.h')
 subprocess.run(['g++','-std=c++17','-O1','-g','-Wall','-Wextra','-Werror','-I'+str(R/'firmware/protocol'),'-I'+str(R/'tests/stubs/u575_lid_stubs'),'-DREHBER_CAMERA_MODEL=3660','-DREHBER_CAMERA_CORE_MV=1500','-fsanitize=address,undefined','-fno-omit-frame-pointer',str(src),*([str(R/'tests/stm32u575/u575_logic_power_regression_hooks.cpp')]if name not in ['u575_logic_power_gpio_test','u575_logic_power_test','lis2dw12_fifo_test','u575_logic_power_monitor_test','u575_logic_power_isolation_test','u575_logic_power_binding_test','health_logic_power_test']else []),'-o',str(exe)],check=True)
 argv=[str(exe)]+([str(R/'hardware/v10/research/stm32u575-lid-capture/synthetic-uxga.jpg')]if name=='u575_logic_power_capture_test'else [])
 p=subprocess.run(argv,env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0'},capture_output=True,text=True)
 (O/(name+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,(name,p.stderr[-2000:]);print(p.stdout.strip(),flush=True)
 if p.stdout.startswith('{'):row=json.loads(p.stdout)
 else:
  m=re.search(r'PASS: (\d+) persistent .* scenarios, (\d+) assertions',p.stdout);assert m,p.stdout;row=dict(scenarios=int(m[1]),assertions=int(m[2]),effects_mocked=True)
 rows.append(dict(test=name,**row))
assert rows[0]['scenarios']==48 and rows[1]['scenarios']==824 and rows[2]['scenarios']==33 and rows[3]['scenarios']==1426 and rows[4]['scenarios']==48
files|={p for p in (R/'tests/stubs/u575_lid_stubs').rglob('*')if p.is_file()}
files.add(F/'lid_hardware.cpp');files.add(F/'VitalsHardware.cpp');files.add(F/'board_init.c')
files|={p for p in F.iterdir()if p.is_file()and p.suffix=='.h'}
d=dict(status='PASS',tests=rows,actual_headers_executed=True,actual_lid_hardware_cpp_executed=True,lid_HAL_GPIO_TIM3_effects_mocked=True,carrier_period_3003us_supported_only_with_verified_profile=True,actual_shared_power_config_DMA_parser_capture_state_machines_executed=True,ASan=True,UBSan=True,LSan=False,LSan_reason='ptrace environment;detect_leaks=0',synthetic_JPEG=True,sensor_DMA_GPIO_Hall_ADC_transport_hooks_mocked=True,actual_motion_bus_policy_and_session_executed=True,actual_health_ADC_monitor_pair_and_adapter_executed=True,actual_health_GPIO_isolation_and_PRE_controller_executed=True,actual_logic_power_binding_GPIO_ADC_monitor_and_motion_grant_executed=True,PRE_effects_in_binding_test_mocked=True,actual_shared_transport_HAL_cpp_executed=False,actual_native_camera_dma_hardware_cpp_executed=False,main_cpp_executed=False,physical_READ_aim_capture_bound=True,Android_OCR_audio_bound=False,physical_test=False,goal_complete=False,source_sha256={str(f.relative_to(R)):hashlib.sha256(f.read_bytes()).hexdigest()for f in sorted(files)})
(O/'read-test-check.json').write_text(json.dumps(d,indent=2)+'\n')
