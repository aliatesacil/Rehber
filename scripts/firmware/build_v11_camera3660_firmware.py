#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Build an isolated N8R2 binary; preserve the original 4 MB release byte-for-byte."""
from pathlib import Path
import hashlib,json,os,re,struct,subprocess,argparse
ROOT=Path(__file__).resolve().parents[2]
args=argparse.Namespace(audio_wlp=True)
variant='pico1-wlp-ov3660-experimental'
REPORTS=ROOT/('hardware/v10/research/'+'camera3660-coherent-candidate'+'/firmware/reports');REPORTS.mkdir(parents=True,exist_ok=True)
OUT=ROOT/'release/firmware'/variant;OUT.mkdir(parents=True,exist_ok=True)
BUILD=ROOT/'.tools'/('build-'+variant);SKETCH=ROOT/'firmware/esp32/RehberV10'
assert not (SKETCH/'ConfigPrivate.h').exists(),'A public candidate build must not contain private configuration'
cli=Path(os.environ.get('REHBER_ARDUINO_CLI',str(ROOT/'.tools/arduino-cli')))
config=Path(os.environ.get('REHBER_ARDUINO_CONFIG',str(ROOT/'.tools/esp32.yaml')))
fqbn='esp32:esp32:esp32s3:FlashSize=8M,PSRAM=enabled,FlashMode=qio,PartitionScheme=no_fs,USBMode=hwcdc,CDCOnBoot=cdc'
cpp_flags='-DREHBER_PICO1_N8R2=1 -DREHBER_AUDIO_GAIN_DB=6 -DREHBER_CAMERA_MODEL=3660 -DREHBER_CAMERA_CORE_MV=1500'
flag='compiler.cpp.extra_flags='+cpp_flags
core=subprocess.run([str(cli),'core','list','--config-file',str(config)],capture_output=True,text=True,check=True).stdout
assert re.search(r'^esp32:esp32\s+3\.3\.2\s',core,re.M),'Requires pinned ESP32 core 3.3.2'
protected=list((ROOT/'release/firmware/v10').glob('*'))+[ROOT/'hardware/v10/electrical/reports/target-build.json']
if args.audio_wlp:protected+=list((ROOT/'release/firmware/pico1-n8r2').glob('*'))+[ROOT/'hardware/v10/research/pico1-candidate/firmware/reports/target-build.json']
protected+=list((ROOT/'release/firmware/pico1-wlp-audio6').glob('*'))+[ROOT/'hardware/v10/research/audio-wlp-candidate/firmware/reports/target-build.json']
before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected if p.is_file()}
command=[str(cli),'compile','--config-file',str(config),'--fqbn',fqbn,'--build-property',flag,'--warnings','all','--build-path',str(BUILD),'--output-dir',str(OUT),str(SKETCH)]
props=subprocess.run(command+['--show-properties=expanded'],capture_output=True,text=True,check=True).stdout
(REPORTS/'build-properties.txt').write_text(props)
properties=dict(line.split('=',1) for line in props.splitlines() if '=' in line)
assert properties['build.flash_size']=='8MB' and properties['build.memory_type']=='qio_qspi'
assert properties['compiler.cpp.extra_flags']==cpp_flags
sdk=Path(properties['compiler.sdk.path'])
sdkconfig=(sdk/'qio_qspi/include/sdkconfig.h').read_text()
assert '#define CONFIG_SPIRAM_MODE_QUAD 1' in sdkconfig
assert '#define CONFIG_ESPTOOLPY_FLASHMODE_QIO 1' in sdkconfig
with (REPORTS/'target-build.log').open('w') as log:subprocess.run(command,stdout=log,stderr=subprocess.STDOUT,check=True)
options=json.loads((BUILD/'build.options.json').read_text())
assert options['fqbn']==fqbn and flag in options['customBuildProperties']
assert (BUILD/'partitions.csv').read_bytes()==(SKETCH/'partitions.csv').read_bytes()
linkmap=(OUT/'RehberV10.ino.map').read_text()
assert 'sccb-ng.c.obj' not in linkmap and 'sccb.c.obj' not in linkmap
symbols=['ov3660.c.obj','CameraSccb.cpp.o','esp_camera_init','Esp32GnssSerial','uart_driver_install','Esp32ModemPowerIo','Esp32ModemUart','nvs_open_from_partition','Esp32RouteStorage','RouteGuidance','Esp32HapticIo','Esp32AudioI2s','MP3Decode','HelixSpeechDecoder','Esp32OcrAudioStorage','BoardReadSession','CellularOcrUpload','esp_psram_get_size']
assert all(s in linkmap for s in symbols)
parts=(OUT/'RehberV10.ino.partitions.bin').read_bytes();entries=[]
for at in range(0,len(parts),32):
 row=parts[at:at+32];magic=struct.unpack_from('<H',row)[0]
 if magic==0xebeb:
  assert row[16:]==hashlib.md5(parts[:at]).digest();break
 assert magic==0x50aa
 _,kind,sub,offset,size,label,flags=struct.unpack('<HBBII16sI',row)
 entries.append(dict(name=label.rstrip(b'\0').decode(),kind=kind,subtype=sub,offset=offset,size=size,flags=flags))
else:raise AssertionError('Partition checksum absent')
assert parts==(ROOT/'release/firmware/v10/RehberV10.ino.partitions.bin').read_bytes()
route=next(v for v in entries if v['name']=='routes')
assert (route['kind'],route['subtype'],route['offset'],route['size'])==(1,2,0x3e0000,0x10000)
assert max(v['offset']+v['size'] for v in entries)==0x400000
app=(OUT/'RehberV10.ino.bin').read_bytes();merged=(OUT/'RehberV10.ino.merged.bin').read_bytes()
assert len(app)<min(v['size'] for v in entries if v['kind']==0)
assert b'GNSS UTC epochMs=' in app
for clip in (SKETCH/'read-notices').glob('*.mp3'):assert clip.read_bytes() in app,clip
assert len(merged)==0x800000 and merged[0x400000:]==b'\xff'*0x400000
assert merged[0x8000:0x8000+len(parts)]==parts and merged[0x10000:0x10000+len(app)]==app
tool=Path(properties['runtime.tools.esptool_py.path'])/'esptool'
image_reports={}
for kind in ['bootloader','application']:
 name='RehberV10.ino.bootloader.bin' if kind=='bootloader' else 'RehberV10.ino.bin'
 text=subprocess.run([str(tool),'--chip','esp32s3','image-info',str(OUT/name)],capture_output=True,text=True,check=True).stdout
 assert 'Flash size: 8MB' in text and 'Chip ID: 9 (ESP32-S3)' in text and 'Checksum:' in text and text.count('(valid)')>=2
 (REPORTS/(kind+'-image-info.txt')).write_text(text);image_reports[kind]=dict(flash_MB=8,chip='ESP32-S3',checksum_and_hash_valid=True)
for name,sha in before.items():assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==sha,name
log=(REPORTS/'target-build.log').read_text()
files=[p for p in SKETCH.iterdir() if p.suffix in ['.h','.cpp','.ino','.csv']]+list((SKETCH/'read-notices').glob('*'))+[p for p in OUT.iterdir() if p.is_file()]
record=dict(passed=True,camera_model=3660,camera_core_mV=1500,external_DVDD_required=True,module_qualified=False,audio_hardware_gain_dB=6 if args.audio_wlp else 3,audio_compensation_Q15=23197 if args.audio_wlp else 32768,scope='PICO1-N8R2 build/link/image checks only; no flashing or physical execution',core='esp32:esp32@3.3.2',fqbn=fqbn,cpp_profile_flag=flag,
 build_memory_type=properties['build.memory_type'],quad_PSRAM_SDK_enabled=True,QIO_SDK_enabled=True,gnss_utc_diagnostic_present=True,modem_clock_preparation_compiled=True,physical_modem_clock_set=False,modem_CA_preparation_compiled=True,physical_modem_CA_test=False,offline_READ_notices=len(json.loads((SKETCH/"read-notices/manifest.json").read_text())["clips"]),offline_READ_notice_bytes=sum(p.stat().st_size for p in (SKETCH/"read-notices").glob("*.mp3")),physical_speech_intelligibility_test=False,
 flash_bytes=int(re.search(r'Sketch uses (\d+) bytes',log).group(1)),static_RAM_bytes=int(re.search(r'Global variables use (\d+) bytes',log).group(1)),
 expected_physical_flash_MB=8,expected_physical_PSRAM_MB=2,PSRAM_size_API='esp_psram_get_size',boot_flash_header_mode='DIO (Arduino QIO profile boots with DIO header)',
 linked_symbols=symbols,images=image_reports,partitions=entries,partition_layout_matches_original=True,upper_flash_unallocated_bytes=0x400000,
 original_release_unchanged_during_candidate_build=True,private_config_present=False,flashed=False,physical_test=False,complete_firmware=False,
 sha256={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(files)})
(REPORTS/'target-build.json').write_text(json.dumps(record,indent=2)+'\n')
print(variant+': N8R2 8MB flash / Quad 2MB PSRAM target build PASS; existing route offsets and default release preserved; no hardware execution')
