import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Synthetic mathematical/fault tests, not physical calibration qualification."""
from pathlib import Path
import subprocess,os,json,hashlib
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/slider-calibration';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert not(O/'review-manifest.json').exists(),'Frozen stage: create a new revision'
files=[Path(__file__),R/'firmware/sensors/SliderCalibration.h',R/'firmware/sensors/Tmag3001Pair.h',R/'tests/media/slider_calibration_test.cpp'];initial={str(p.relative_to(R)):sha(p)for p in files}
def run(cmd,name,env=None):
 p=subprocess.run(cmd,capture_output=True,text=True,env=env);(O/(name+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr;return p.stdout
exe=Path('/tmp/rehber-slider-calibration-sanitized');run(['g++','-std=c++17','-O1','-g','-Wall','-Wextra','-Werror','-fsanitize=address,undefined','-fno-omit-frame-pointer',str(R/'tests/media/slider_calibration_test.cpp'),'-o',str(exe)],'host-compile')
test=json.loads(run([str(exe)],'host-test',{**os.environ,'ASAN_OPTIONS':'detect_leaks=0'}));assert test['synthetic_scenarios']==2119
source=O/'arm-wrapper.cpp';source.write_text('#include "SliderCalibration.h"\nusing namespace rehber::sensor;\nextern "C" bool rehber_slider_configure(CalibratedSlider& d,const SliderCalibration& c,uint32_t mechanism){return d.configure(c,mechanism);}\nextern "C" bool rehber_slider_estimate(CalibratedSlider& d,const TmagRawPair& p,uint32_t now,SliderEstimate& out){return d.estimate(p,now,out);}\n')
arm=Path('/tmp/rehber-stm32-arm/bin/arm-none-eabi-g++');obj=O/'slider-calibration.o';run([str(arm),'-std=c++17','-mcpu=cortex-m33','-mthumb','-Os','-Wall','-Wextra','-Werror','-fno-exceptions','-fno-rtti','-fstack-usage','-I'+str(R/'firmware/sensors'),'-c',str(source),'-o',str(obj)],'arm-compile');size=run([str(arm.with_name('arm-none-eabi-size')),str(obj)],'arm-size');undefined=run([str(arm.with_name('arm-none-eabi-nm')),'-u',str(obj)],'arm-undefined');assert not any(v in undefined for v in ['_Zn','malloc','calloc','realloc'])
assert all(sha(R/f)==h for f,h in initial.items())
(O/'test-check.json').write_text(json.dumps({'status':'PASS_SYNTHETIC_ABSOLUTE_SLIDER_CALIBRATION_COMPONENT','tests':test,'ASan':True,'UBSan':True,'LSan':False,'shuffled_interpolation_cases':2002,'physical_calibration_table_shipped':False,'hardware_error_bound_verified':False,'supplied_physicalVerified_is_caller_assertion_not_proof':True,'actual_firmware_target_changed':False,'calibrated_provider_bound':False,'ARM_component_object_only':True,'ARM_size_output':size,'ARM_object_SHA256':sha(obj),'no_heap_allocator_dependencies':True,'libm_required_at_final_link':True,'physical_test':False,'goal_complete':False,'source_sha256':initial},indent=2)+'\n');print(test,size.strip())
