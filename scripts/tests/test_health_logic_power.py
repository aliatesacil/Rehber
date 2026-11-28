import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import hashlib,json,subprocess,os
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/health-logic-power';O.mkdir(exist_ok=True);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
files=[Path(__file__),R/'firmware/health/LogicPowerSequence.h',R/'firmware/health/HealthRailMonitor.h',R/'firmware/health/SingleHealthAdc.h',R/'tests/stm32u575/health_logic_power_test.cpp',R/'tests/stm32u575/health_logic_power_arm_probe.cpp'];initial={str(p):sha(p)for p in files}
exe=Path('/tmp/rehber-health-logic-power-test')
cmd=['g++','-std=c++17','-O1','-g','-Wall','-Wextra','-Werror','-fsanitize=address,undefined','-fno-omit-frame-pointer',str(R/'tests/stm32u575/health_logic_power_test.cpp'),'-o',str(exe)]
r=subprocess.run(cmd,capture_output=True,text=True);(O/'host-build.log').write_text(r.stdout+r.stderr);assert r.returncode==0,r.stderr
r=subprocess.run([str(exe)],env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0'},capture_output=True,text=True);(O/'host-test.log').write_text(r.stdout+r.stderr);assert r.returncode==0,r.stderr;counts=json.loads(r.stdout)
T=Path('/tmp/rehber-stm32-arm/bin');obj=O/'health-logic-power-cortex-m33.o'
r=subprocess.run([str(T/'arm-none-eabi-g++'),'-std=c++17','-mcpu=cortex-m33','-mthumb','-mfpu=fpv5-sp-d16','-mfloat-abi=hard','-Os','-Wall','-Wextra','-Werror','-fno-exceptions','-fno-rtti','-ffunction-sections','-fdata-sections','-c',str(R/'tests/stm32u575/health_logic_power_arm_probe.cpp'),'-o',str(obj)],capture_output=True,text=True);(O/'arm-build.log').write_text(r.stdout+r.stderr);assert r.returncode==0,r.stderr
nm=subprocess.check_output([str(T/'arm-none-eabi-nm'),str(obj)],text=True);(O/'arm-symbols.txt').write_text(nm)
for sym in ['Configure','Begin','Poll','Ready','Stop']:assert 'Rehber_LogicProbe'+sym in nm
assert all(sha(Path(p))==h for p,h in initial.items())
d={'status':'PASS_LOGIC_POWER_COMPONENT_TESTS_AND_ARM_OBJECT_COMPILE',**counts,'ASan':True,'UBSan':True,'LSan':False,'LSan_reason':'ptrace environment;detect_leaks=0','default_measured_profile_supplied':False,'three_distinct_packets_and_40ms_stability':True,'ADC_uncertainty_intervals_used':True,'post_GPIO_change_epoch_and_fresh_scan_required':True,'GPIO_LED_enable_or_hub_reset_release_API_present':False,'shared_PRE_owner_interface_only':True,'STM32_application_or_HAL_binding':False,'ARM_output_is_component_object_only':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(p.relative_to(R)):sha(p)for p in files},'ARM_object_sha256':sha(obj)};(O/'test-check.json').write_text(json.dumps(d,indent=2)+'\n');print(json.dumps({k:d[k]for k in ['status','scenarios','assertions','reference_IO_operations','STM32_application_or_HAL_binding']}))
