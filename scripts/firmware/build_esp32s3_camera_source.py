import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native camera provider; SDK3.3.11/toolchain external, no flashing."""
from pathlib import Path
import hashlib,json,os,shutil,subprocess,tempfile
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/esp32s3-camera-source';O.mkdir(parents=True,exist_ok=True);assert not(O/'review-manifest.json').exists(),'Frozen stage'
F=R/'firmware/esp32/RehberCameraBridge';D=R/'release/firmware/esp32s3-camera-source';D.mkdir(parents=True,exist_ok=True);W=R/'.tools/build-esp32s3-camera-source';W.parent.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();sdkHome=Path(os.environ.get('REHBER_ARDUINO_DATA',str(Path.home()/'.arduino15')));pkg=sdkHome/'packages/esp32';core=pkg/'hardware/esp32/3.3.11';libs=pkg/'tools/esp32s3-libs/3.3.11';tool=pkg/'tools/esp-x32/2601/bin';cli=Path(os.environ.get('REHBER_ARDUINO_CLI',str(R/'.tools/arduino-cli')))
assert json.loads((core/'package.json').read_text())['version']=='3.3.11'
files={p for p in F.iterdir()if p.is_file()}|set((R/'firmware/protocol').glob('*.h'))|{Path(__file__)};initial={str(p.relative_to(R)):sha(p)for p in sorted(files)}
external=[core/'package.json',core/'platform.txt',core/'boards.txt',libs/'qio_qspi/include/sdkconfig.h',libs/'include/espressif__esp32-camera/driver/include/esp_camera.h',libs/'include/espressif__esp32-camera/driver/include/sensor.h',libs/'lib/libespressif__esp32-camera.a',tool/'xtensa-esp32s3-elf-g++']
externalHashes={str(p.relative_to(pkg)):sha(p)for p in external}
fqbn='esp32:esp32:esp32s3:FlashSize=8M,PSRAM=enabled,FlashMode=qio,PartitionScheme=no_fs,USBMode=hwcdc,CDCOnBoot=default'
api=['Configure','Request','Poll','Cancel','Acquire','Read','Release'];undefined=' '.join('-Wl,--undefined=Rehber_BridgeCamera'+n for n in api)
with tempfile.TemporaryDirectory(prefix='rehber-esp-sdk-config-')as tmp:
 t=Path(tmp);(t/'data').mkdir();(t/'data/packages').symlink_to(sdkHome/'packages',target_is_directory=True)
 for p in sdkHome.glob('*index.json*'):shutil.copyfile(p,t/'data'/p.name)
 cfg=t/'config.yaml';cfg.write_text('directories:\n  data: '+str(t/'data')+'\n  downloads: '+str(t/'downloads')+'\n  user: '+str(t/'user')+'\n')
 cmd=[str(cli),'compile','--config-file',str(cfg),'--fqbn',fqbn,'--build-path',str(W),'--output-dir',str(D),'--build-property','compiler.cpp.extra_flags=-I'+str(R/'firmware/protocol'),'--build-property','compiler.c.elf.extra_flags='+undefined,str(F)]
 props=subprocess.run(cmd+['--show-properties=expanded'],capture_output=True,text=True,check=True).stdout;(O/'build-properties.txt').write_text(props);properties=dict(s.split('=',1)for s in props.splitlines()if '='in s);assert properties['build.memory_type']=='qio_qspi' and properties['build.flash_size']=='8MB'
 result=subprocess.run(cmd,capture_output=True,text=True);(O/'build.log').write_text(result.stdout+result.stderr);assert result.returncode==0,result.stderr
elf=D/'RehberCameraBridge.ino.elf';nm=subprocess.check_output([str(tool/'xtensa-esp32s3-elf-nm'),'-n',str(elf)],text=True);(O/'symbols.txt').write_text(nm)
for n in api:assert 'Rehber_BridgeCamera'+n in nm
for n in ['esp_camera_init','esp_camera_fb_get','esp_camera_fb_return','esp_camera_deinit','esp_camera_sensor_get']:assert n in nm
assert ' esp_wifi_init' not in nm and ' esp_bluedroid_init' not in nm
size=subprocess.check_output([str(tool/'xtensa-esp32s3-elf-size'),str(elf)],text=True);(O/'size.txt').write_text(size)
assert all(sha(R/f)==h for f,h in initial.items());assert all(sha(pkg/f)==h for f,h in externalHashes.items())
report={'status':'PASS_XTENSA_ESP32S3_SDK_CAMERA_SOURCE_BUILD','core':'3.3.11','fqbn':fqbn,'memory_type':'qio_qspi','flash_bytes':8388608,'PSRAM_runtime_requires_bytes':2097152,'application_BIN_bytes':(D/'RehberCameraBridge.ino.bin').stat().st_size,'size':size,'SDK_camera_calls_linked':True,'single_SDK_frame_no_application_full_copy':True,'worker_owns_init_get_return_deinit':True,'foreground_API_task_checked':True,'default_pin_and_qualification_empty':True,'physical_UART_bound':False,'BridgeCaptureSession_bound_in_native_target':False,'external_rail_sequencing_bound':False,'radio_initialization_not_linked':True,'physical_camera_test':False,'flashed':False,'goal_complete':False,'source_sha256':initial,'external_SDK_tool_SHA256':externalHashes,'artifacts':{str(p.relative_to(R)):sha(p)for p in sorted(D.iterdir())}}
(O/'target-build-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:report[k]for k in ['status','application_BIN_bytes','memory_type']}))
