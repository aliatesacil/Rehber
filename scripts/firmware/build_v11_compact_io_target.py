#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Build the real new ESP32 host adapter; do not relabel the old modem binary."""
from pathlib import Path
import hashlib,json,re,subprocess
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/nrf9151-compact-io-target'
P=O/'reports';P.mkdir(parents=True,exist_ok=True)
OUT=R/'release/firmware/nrf9151-compact-io-target/esp32';OUT.mkdir(parents=True,exist_ok=True)
SKETCH=R/'firmware/esp32/RehberV11CompactTarget';BUILD=R/'.tools/build-nrf9151-compact-io-target-esp32'
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
protected=[f for d in ['v10','pico1-n8r2','pico1-wlp-audio6','pico1-wlp-ov3660-experimental','nrf9151-navigation/esp32','nrf9151-peripherals/esp32','nrf9151-read/esp32','nrf9151-idle/esp32'] for f in (R/'release/firmware'/d).iterdir() if f.is_file()]
before={str(f.relative_to(R)):sha(f) for f in protected}
assert not (SKETCH/'ConfigPrivate.h').exists()
cli=R/'.tools/arduino-cli';config=R/'.tools/esp32.yaml'
# Do not download/replace the native toolchain implicitly or relabel old binaries.
data=Path('/tmp/rehber-v03-tools/data')
if not (data/'packages/esp32/hardware/esp32/3.3.2/platform.txt').exists():
    (P/'target-build.json').write_text(json.dumps(dict(status='UNAVAILABLE',native_ESP32_app_built=False,
        reason='Pinned ESP32 Arduino3.3.2 temporary toolchain/platform missing; native build not run',
        old_binary_not_relabelled=True,physical_test=False,flashed=False),indent=2)+'\n')
    print('Native ESP32 build UNAVAILABLE: pinned temporary platform missing. No new target binary produced.')
    raise SystemExit(2)
fqbn='esp32:esp32:esp32s3:FlashSize=8M,PSRAM=enabled,FlashMode=qio,PartitionScheme=no_fs,USBMode=hwcdc,CDCOnBoot=cdc'
core=subprocess.run([str(cli),'core','list','--config-file',str(config)],text=True,capture_output=True,check=True).stdout
assert re.search(r'^esp32:esp32\s+3\.3\.2\s',core,re.M)
cmd=[str(cli),'compile','--config-file',str(config),'--fqbn',fqbn,'--warnings','all','--jobs','4','--build-path',str(BUILD),'--output-dir',str(OUT),'--build-property','compiler.cpp.extra_flags=-DREHBER_PICO1_N8R2=1 -DREHBER_AUDIO_GAIN_DB=6 -DREHBER_CAMERA_MODEL=3660 -DREHBER_CAMERA_CORE_MV=1500 '+' '.join('-I'+str(R/p) for p in ['firmware/esp32/RehberV11CompactTarget','firmware/esp32/RehberV10','firmware/protocol']),str(SKETCH)]
props=subprocess.run(cmd+['--show-properties=expanded'],capture_output=True,text=True,check=True).stdout
(P/'build-properties.txt').write_text(props);properties=dict(s.split('=',1) for s in props.splitlines() if '=' in s)
assert properties['build.flash_size']=='8MB' and properties['build.memory_type']=='qio_qspi'
with (P/'target-build.log').open('w') as log:subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,check=True)
maptext=(OUT/'RehberV11CompactTarget.ino.map').read_text()
symbols=['IdlePower','BoardIdlePower','setCpuFrequencyMhz','getApbFrequency','BoardReadSession','NrfOcrTransfer','NrfCellClient','Esp32NrfSettings','settingsUpload','mbedtls_ctr_drbg_random','bootloader_random_enable','NrfSystemController','SharedResetGuard','SystemCameraCapture','SystemAudioI2s','CameraSccb.cpp.o','ov3660.c.obj','MP3Decode','HelixSpeechDecoder','esp_psram_get_size','Esp32NrfBoard','NrfModelProbe','NrfPositionClient','RouteGuidance','uart_driver_install','uart_tx_chars','adc_oneshot_read','adc_cali_raw_to_voltage']
assert all(s in maptext for s in symbols),[s for s in symbols if s not in maptext]
assert 'sccb-ng.c.obj' not in maptext and 'sccb.c.obj' not in maptext
assert 'CellularOcrUpload::' not in maptext
assert 'Esp32ModemPowerIo' not in maptext and 'Esp32GnssSerial' not in maptext
app=(OUT/'RehberV11CompactTarget.ino.bin').read_bytes();merged=(OUT/'RehberV11CompactTarget.ino.merged.bin').read_bytes()
assert b'AT+CGMM\r' in app and b'nRF9151-LACA' in app and b'AT#RPOS2=' in app and b'REHBER-V10-ROUTE/1 MAX=912' in app
assert b'REHBER-V10-CONFIG/1 MAX=4366' in app and b'POST /v1/read HTTP/1.1' in app
assert len(merged)==0x800000 and merged[0x10000:0x10000+len(app)]==app
assert (BUILD/'partitions.csv').read_bytes()==(SKETCH/'partitions.csv').read_bytes()
tool=Path(properties['runtime.tools.esptool_py.path'])/'esptool'
for label,filename in [('application','RehberV11CompactTarget.ino.bin'),('bootloader','RehberV11CompactTarget.ino.bootloader.bin')]:
    info=subprocess.run([str(tool),'--chip','esp32s3','image-info',str(OUT/filename)],text=True,capture_output=True,check=True).stdout
    assert 'Flash size: 8MB' in info and 'Chip ID: 9 (ESP32-S3)' in info and info.count('(valid)')>=2
    (P/(label+'-image-info.txt')).write_text(info)
assert all(sha(R/f)==h for f,h in before.items())
log=(P/'target-build.log').read_text()
files=list((R/'firmware/esp32/RehberV10').glob('*.h'))+[f for f in SKETCH.iterdir() if f.suffix in ['.h','.cpp','.ino','.csv']]+[f for f in OUT.iterdir() if f.is_file()]+[Path(__file__)]+list((R/'firmware/protocol').glob('*.h'))
# Arduino copies sketch headers; confirm the target uses this isolated contract.
for header in SKETCH.glob('*.h'):
    copied=(BUILD/'sketch'/header.name).read_text()
    marker='#line 1 "'+str(header)+'"\n'
    assert copied in [header.read_text(),marker+header.read_text()],header.name
result=dict(status='PASS',native_ESP32_app_built=True,scope='ESP32-S3 CPU80 idle/240 active (APB80, no sleep); two-press READ: GNSS UTC, aim notice, camera/off, Nordic cellular JPEG/HTTP, radio/off, speech; route and Android settings retained; no physical or live network test',
    core='3.3.2',IDF='5.5',fqbn=fqbn,flash_bytes=int(re.search(r'Sketch uses (\d+) bytes',log)[1]),
    static_RAM_bytes=int(re.search(r'Global variables use (\d+) bytes',log)[1]),linked_symbols=symbols,
    old_Quectel_and_UBX_adapters_not_linked=True,old_firmware_files_preserved=before,
    hardware_flow_control=True,physical_test=False,flashed=False,paired_Nordic_previous_build_preserved=True,
    expander='PCAL6416AEX1Z',expander_7bit_address=0x20,network_GNSS_OCR_integrated=True,idle_CPU_scaling=True,light_sleep=False,measured_runtime=False,complete_firmware=False,private_config_present=False,GNSS_and_route_integrated=True,camera_model=3660,camera_core_mV=1500,audio_hardware_gain_dB=6,shared_IOX_owner=True,reset_waits_for_cleanup=True,entropy_seeded_before_ADC=True,settings_namespace="nrfcell",NVS_encrypted=False,paired_Nordic_profile="nrf9151-cellular",
    source_sha256={str(f.relative_to(R)):sha(f) for f in files})
(P/'target-build.json').write_text(json.dumps(result,indent=2)+'\n')
print('Native ESP32 idle CPU scaling + READ firmware build PASS:',result['flash_bytes'],'flash,',result['static_RAM_bytes'],'static RAM bytes. No hardware test.')
