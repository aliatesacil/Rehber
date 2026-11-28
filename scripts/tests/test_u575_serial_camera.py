import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Actual native UART source under doubles + serialized camera regressions."""
from pathlib import Path
import hashlib,json,subprocess,tempfile,os
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/stm32u575-serial-camera';F=R/'firmware/stm32u575/RehberU575SerialCamera'
assert not(O/'review-manifest.json').exists(),'Frozen stage'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
files={Path(__file__)}|set(F.iterdir())|set((R/'firmware/protocol').glob('*.h'))|{R/'tests/stm32u575'/f for f in ['u575_serial_uart_native_test.cpp']}|{R/'tests/media'/f for f in ['camera_byte_link_test.cpp','camera_capture_session_test.cpp','host_frame_store_test.cpp','bridge_power_guard_test.cpp','camera_transfer_test.cpp','camera_sender_test.cpp']}
initial={str(p.relative_to(R)):sha(p)for p in files if p.is_file()};tests={};flags=['-std=c++17','-pthread','-O1','-g','-Wall','-Wextra','-Werror','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie']
with tempfile.TemporaryDirectory(prefix='rehber-native-serial-test-')as temp:
 for stem in ['u575_serial_uart_native','camera_byte_link','camera_capture_session','host_frame_store','bridge_power_guard','camera_transfer','camera_sender']:
  exe=str(Path(temp)/stem);group='tests/stm32u575' if stem=='u575_serial_uart_native' else 'tests/media';p=subprocess.run(['g++',*flags,str(R/group/(stem+'_test.cpp')),'-o',exe],text=True,capture_output=True);(O/(stem+'-compile.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
  p=subprocess.run([exe],text=True,capture_output=True,env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0'});(O/(stem+'-test.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr;tests[stem]=json.loads(p.stdout)
assert tests['u575_serial_uart_native']['native_register_mock_cases']==45
assert tests['camera_byte_link']['synthetic_cases']==719
assert all(sha(R/f)==h for f,h in initial.items())
report={'status':'PASS_ACTUAL_NATIVE_UART_SOURCE_REGISTER_MOCKS_AND_PROTOCOL_REGRESSIONS','tests':tests,'ASan':True,'UBSan':True,'LSan':False,'TSan':False,'actual_serial_uart_hardware_cpp_compiled_under_doubles':True,'native_main_executed_on_host':False,'foreground_allow_in_main_source_checked_separately_not_host_executed':True,'default_no_callback_or_qualification_means_UART_remains_off':True,'physical_test':False,'goal_complete':False,'source_sha256':initial}
(O/'test-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(tests))
