import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import hashlib,json,os,subprocess,tempfile
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/esp32s3-serial-bridge';O.mkdir(parents=True,exist_ok=True);assert not(O/'review-manifest.json').exists(),'Frozen stage'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();F=R/'firmware/esp32/RehberSerialBridge';T=R/'tests/esp32'
names=['esp_serial_bridge_test','esp_uart_backend_test','esp_serial_bridge_source_regression','esp_stm32_serial_joint_test']
files={Path(__file__),T/'esp_serial_bridge_fixture.h',R/'tests/stm32u575/u575_capture_identity_fixture.h'}|{T/(n+'.cpp')for n in names}|{p for p in F.iterdir()if p.is_file()}|set((R/'firmware/protocol').glob('*.h'))|set((R/'firmware/health').glob('*.h'))|set((R/'firmware/stm32u575/RehberU575CaptureIdentity').iterdir())|{p for p in (R/'tests/stubs/esp_bridge_uart_stubs').rglob('*')if p.is_file()}|{p for p in (R/'tests/stubs/u575_bridge_guard_stubs').rglob('*')if p.is_file()}
initial={str(p.relative_to(R)):sha(p)for p in sorted(files)};results={}
with tempfile.TemporaryDirectory(prefix='rehber-serial-bridge-test-')as temp:
 for name in names:
  flags=['-std=c++17','-O1','-g','-Wall','-Wextra','-Werror','-pthread','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie','-I'+str(R/'firmware/protocol')]
  if name=='esp_uart_backend_test':flags+=['-I'+str(R/'tests/stubs/esp_bridge_uart_stubs')]
  if name=='esp_stm32_serial_joint_test':flags+=['-I'+str(R/'tests/stubs/u575_bridge_guard_stubs'),'-ffunction-sections','-fdata-sections','-Wl,--gc-sections']
  exe=str(Path(temp)/name);p=subprocess.run(['g++',*flags,str(T/(name+'.cpp')),'-o',exe],capture_output=True,text=True);(O/(name+'-compile.log')).write_text(p.stdout+p.stderr);assert not p.returncode,p.stderr
  p=subprocess.run([exe],capture_output=True,text=True,env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0'});(O/(name+'.log')).write_text(p.stdout+p.stderr);assert not p.returncode,p.stderr;results[name]=json.loads(p.stdout)
assert results['esp_serial_bridge_test']['runtime_scenarios']==36 and results['esp_uart_backend_test']['actual_EspUart_mock_scenarios']==28 and results['esp_serial_bridge_source_regression']['source_scenarios']==62 and results['esp_stm32_serial_joint_test']['joint_STM32_GPIO_ADC_host_and_S3_runtime_cases']==12
assert all(sha(R/f)==h for f,h in initial.items())
report={'status':'PASS_NATIVE_BRIDGE_RUNTIME_UART_SOURCE_AND_STM32_HOST_JOINT_MODELS','results':results,'ASan':True,'UBSan':True,'LSan':False,'TSan':False,'actual_EspUart_source_executed_with_SDK_MMIO_doubles':True,'same_core_ISR_foreground_order_model_not_cross_core_test':True,'camera_worker_thread_separate':True,'STM32_native_GPIO_ADC_guard_and_capture_host_sources_executed_with_doubles':True,'main_or_ino_executed_on_host':False,'wire_model_bytes_per_ms_per_direction':200,'physical_IRQ_schedule_or_camera_or_UART':False,'complete_goal':False,'source_sha256':initial};(O/'test-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(results))
