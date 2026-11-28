import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Execute real pair driver with a register-device mock and cross-compile it."""
from pathlib import Path
import os,subprocess,json,hashlib
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/tmag3001-pair-acquisition';O.mkdir(exist_ok=True)
assert not(O/'review-manifest.json').exists(),'Frozen stage: create a new revision'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
files=[Path(__file__),R/'firmware/sensors/Tmag3001Pair.h',R/'tests/stm32u575/tmag3001_pair_test.cpp'];initial={str(p.relative_to(R)):sha(p)for p in files}
exe=Path('/tmp/rehber-tmag3001-pair-sanitized')
def run(cmd,name,env=None):
 p=subprocess.run(cmd,capture_output=True,text=True,env=env);(O/(name+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,(name,p.stdout,p.stderr);return p.stdout
run(['g++','-std=c++17','-O1','-g','-Wall','-Wextra','-Werror','-fsanitize=address,undefined','-fno-omit-frame-pointer',str(R/'tests/stm32u575/tmag3001_pair_test.cpp'),'-o',str(exe)],'host-compile')
test=json.loads(run([str(exe)],'host-test',{**os.environ,'ASAN_OPTIONS':'detect_leaks=0'}));assert test['scenarios']==163
# Object only: this is deliberately not a firmware target or a HAL binding.
source=O/'arm-wrapper.cpp';source.write_text('#include "Tmag3001Pair.h"\nusing namespace rehber::sensor;\nextern "C" bool rehber_pair_request(Tmag3001Pair& d){return d.begin();}\nextern "C" void rehber_pair_poll(Tmag3001Pair& d){d.poll();}\nextern "C" void rehber_pair_cancel(Tmag3001Pair& d){d.cancel();}\nextern "C" bool rehber_pair_raw_fresh(Tmag3001Pair& d,uint32_t t){return d.value().fresh(t);}\n')
arm=Path('/tmp/rehber-stm32-arm/bin/arm-none-eabi-g++');assert arm.exists()
obj=O/'tmag3001-pair.o';run([str(arm),'-std=c++17','-mcpu=cortex-m33','-mthumb','-Os','-Wall','-Wextra','-Werror','-fno-exceptions','-fno-rtti','-fstack-usage','-I'+str(R/'firmware/sensors'),'-c',str(source),'-o',str(obj)],'arm-compile')
size=run([str(arm.with_name('arm-none-eabi-size')),str(obj)],'arm-size');print(size.strip())
assert all(sha(R/f)==h for f,h in initial.items())
(O/'test-check.json').write_text(json.dumps({'status':'PASS_PAIR_RAW_ACQUISITION_COMPONENT_HOST_AND_CORTEX_M33_OBJECT','tests':test,'ASan':True,'UBSan':True,'LSan':False,'mocked_I2C_device_and_clock':True,'driver_implementation_executed':True,'transactions_per_poll_max':1,'standard_CRC_off_only':True,'independent_position_in_mm_provided':False,'STM32_HAL_and_scheduler_bound':False,'motion_enabled':False,'actual_firmware_unchanged':True,'physical_test':False,'goal_complete':False,'ARM_object_SHA256':sha(obj),'source_sha256':initial},indent=2)+'\n');print(test)
