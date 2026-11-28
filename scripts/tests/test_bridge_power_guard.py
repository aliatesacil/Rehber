import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Sanitized timing/fault/receiver integration tests + freestanding M33 object."""
from pathlib import Path
import json,hashlib,subprocess,os
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/camera-power-guard'
assert not(O/'review-manifest.json').exists(),'Frozen: use another stage'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
files=[Path(__file__),R/'firmware/protocol/BridgePowerGuard.h',R/'firmware/protocol/CameraTransfer.h',R/'tests/media/bridge_power_guard_test.cpp']
initial={str(p.relative_to(R)):sha(p)for p in files}
env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0'}
def run(cmd,name):
 p=subprocess.run(cmd,text=True,capture_output=True,env=env);(O/(name+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,(cmd,p.returncode,p.stdout[-1000:],p.stderr[-2000:]);return p.stdout
exe='/tmp/rehber-bridge-power-guard'
run(['g++','-std=c++17','-O1','-g','-Wall','-Wextra','-Werror','-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie',str(R/'tests/media/bridge_power_guard_test.cpp'),'-o',exe],'host-compile')
host=json.loads(run([exe],'host-test'));assert host['synthetic_cases']==93
wrapper=O/'arm-wrapper.cpp';wrapper.write_text('''#include "BridgePowerGuard.h"
using namespace rehber::camera;
struct Backend {
 void* context;
 bool(*mr)(void*,bool);
 bool(*quiet)(void*);
 bool(*on)(void*,bool);
 void(*invalidate)(void*);
 bool request(bool high){return mr(context,high);}
 bool quietUart(){return quiet(context);}
 bool power(bool high){return on(context,high);}
 void invalidateAcquisition(){invalidate(context);}
};
extern "C" {
uint8_t guard_object_bytes[sizeof(BridgePowerGuard<Backend>)];
void power_guard_begin(BridgePowerGuard<Backend>& g,uint32_t now){g.begin(now);}
void power_guard_qualification(BridgePowerGuard<Backend>& g,const PowerQualification& q){g.qualify(q);}
void power_guard_poll(BridgePowerGuard<Backend>& g,uint32_t now,const BridgePowerSample& s){g.poll(now,s);}
void power_guard_tick(BridgePowerGuard<Backend>& g,uint32_t now){g.tick(now);}
bool power_guard_clear(BridgePowerGuard<Backend>& g,uint32_t now){return g.clearFault(now);}
bool power_guard_on(BridgePowerGuard<Backend>& g,uint32_t now){return g.requestOn(now);}
bool power_guard_can_acquire(BridgePowerGuard<Backend>& g,uint32_t now,bool pose,bool lease){return g.canAcquire(now,pose,lease);}
void power_guard_cancel(BridgePowerGuard<Backend>& g){g.cancel();}
void power_guard_finish(BridgePowerGuard<Backend>& g){g.finish();}
void power_guard_retry_shutdown(BridgePowerGuard<Backend>& g){g.retryShutdown();}
void power_guard_destroy(BridgePowerGuard<Backend>& g){g.~BridgePowerGuard();}
}
''')
arm=Path('/tmp/rehber-stm32-arm/bin/arm-none-eabi-g++');obj=O/'bridge-power-guard.o'
run([str(arm),'-std=c++17','-mcpu=cortex-m33','-mthumb','-Os','-Wall','-Wextra','-Werror','-fno-exceptions','-fno-rtti','-fstack-usage','-I'+str(R/'firmware/protocol'),'-c',str(wrapper),'-o',str(obj)],'arm-compile')
size=run([str(arm.with_name('arm-none-eabi-size')),str(obj)],'arm-size');undefined=run([str(arm.with_name('arm-none-eabi-nm')),'-u',str(obj)],'arm-undefined')
assert not any(n in undefined for n in ['_Zn','malloc','calloc','realloc','free'])
symbols=run([str(arm.with_name('arm-none-eabi-nm')),'-S','--radix=d',str(obj)],'arm-symbols');ram=None
for line in symbols.splitlines():
 f=line.split()
 if len(f)==4 and f[-1]=='guard_object_bytes':ram=int(f[1])
assert ram is not None
stack=[]
for line in obj.with_suffix('.su').read_text().splitlines():
 f=line.split('\t');stack.append({'function':f[0].split(':',3)[-1],'bytes':int(f[1]),'type':f[2]})
assert all(sha(R/f)==h for f,h in initial.items())
report={'status':'PASS_SOFTWARE_BRIDGE_POWER_GUARD_COMPONENT_ONLY','tests':host,'ASan':True,'UBSan':True,'LSan':False,'LSan_reason':'unsupported ptrace environment','fault_shutdown_order':['MR_LOW','QUIET_AND_DISCARD_UART_TX_RX','POWER_OFF','INVALIDATE_SOURCE_ACQUISITION'],'every_action_attempted_when_other_callbacks_fail':True,'published_real_Receiver_invalidated_in_joint_test':True,'sealed_independent_host_OCR_job_owner_not_implemented':True,'all_qualification_flags_default_false':True,'qualification_flags_are_assertions_not_physical_proof':True,'project_budgets':{'max_sample_age_ms':5,'max_foreground_gap_ms':5,'stable_off_ms':20,'stable_off_bridge_mV_max':50,'ADC_error_mV_max_required_not_verified':10,'host_good_mV':[3200,3400],'bridge_good_mV':[3210,3400],'rising_overvoltage_cut_request_mV_above':3500,'rise_timeout_ms':100,'ready_timeout_ms':40,'ready_min_after_request_ms':7,'max_power_on_ms':10000},'delayed_coherent_sample_cases_ms':[1,2,3,4,5],'clock_and_id_wrap_tested':True,'CPU_stall_and_frozen_clock_limit_explicitly_tested':True,'independent_hardware_cutoff_or_max_energy_bound':False,'source_fault_profile_thermal_supply_and_ADC_qualified':False,'actual_GPIO_UART_ADC_or_OCR_bound':False,'complete_native_firmware_link':False,'ARM_size_output':size,'ARM_guard_object_bytes':ram,'ARM_object_SHA256':sha(obj),'ARM_per_function_stack_not_call_chain':stack,'heap_allocator_dependencies':False,'physical_test':False,'goal_complete':False,'source_sha256':initial}
(O/'test-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'tests':host,'ARM_object_bytes':ram,'ARM_size':size}))
