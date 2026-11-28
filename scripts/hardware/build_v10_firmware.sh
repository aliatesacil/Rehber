#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
task_cli="${REHBER_ARDUINO_CLI:-.tools/arduino-cli}"
task_config="${REHBER_ARDUINO_CONFIG:-.tools/esp32.yaml}"
task_fqbn='esp32:esp32:esp32s3:FlashSize=4M,PSRAM=enabled,FlashMode=qio,PartitionScheme=no_fs,USBMode=hwcdc,CDCOnBoot=cdc'
"$task_cli" core list --config-file "$task_config" | grep -Eq '^esp32:esp32[[:space:]]+3\.3\.2[[:space:]]' || { echo 'Requires pinned esp32 core 3.3.2'; exit 1; }
mkdir -p release/firmware/v10 hardware/v10/electrical/reports
python3 scripts/hardware/build_v10_speech_fixture.py
python3 scripts/firmware/build_v10_read_notices.py
python3 scripts/firmware/check_v11_memory_profiles.py
rm -f hardware/v10/electrical/reports/target-build.json
task_hal_test=$(mktemp /tmp/rehber-esp32-hal.XXXXXX)
trap 'rm -f "$task_hal_test"' EXIT
g++ -std=c++17 -Wall -Wextra -Werror -pedantic -fsanitize=address,undefined -fno-omit-frame-pointer \
  -Itests/stubs/esp32_stubs tests/esp32/esp32_bringup_hal_test.cpp -o "$task_hal_test"
ASAN_OPTIONS=detect_leaks=0 "$task_hal_test" > hardware/v10/electrical/reports/target-hal-test.txt
g++ -std=c++17 -Wall -Wextra -Werror -pedantic -fsanitize=address,undefined -fno-omit-frame-pointer \
  -Itests/stubs/esp32_stubs tests/media/camera_capture_v10_test.cpp firmware/esp32/RehberV10/CameraSccb.cpp -o "$task_hal_test"
ASAN_OPTIONS=detect_leaks=0 "$task_hal_test" > hardware/v10/electrical/reports/capture-test.txt
g++ -std=c++17 -Wall -Wextra -Werror -pedantic -fsanitize=address,undefined -fno-omit-frame-pointer \
  tests/app/gnss_receiver_v10_test.cpp -o "$task_hal_test"
ASAN_OPTIONS=detect_leaks=0 "$task_hal_test" > hardware/v10/electrical/reports/gnss-receiver-test.txt
g++ -std=c++17 -Wall -Wextra -Werror -pedantic -fsanitize=address,undefined -fno-omit-frame-pointer \
  tests/app/session_utc_clock_v10_test.cpp -o "$task_hal_test"
ASAN_OPTIONS=detect_leaks=0 "$task_hal_test" > hardware/v10/electrical/reports/session-utc-clock-test.txt
g++ -std=c++17 -Wall -Wextra -Werror -pedantic -fsanitize=address,undefined -fno-omit-frame-pointer \
  tests/app/gnss_utc_v10_test.cpp -o "$task_hal_test"
ASAN_OPTIONS=detect_leaks=0 "$task_hal_test" > hardware/v10/electrical/reports/gnss-utc-test.txt
g++ -std=c++17 -Wall -Wextra -Werror -pedantic -fsanitize=address,undefined -fno-omit-frame-pointer \
  -Itests/stubs/esp32_stubs tests/esp32/esp32_gnss_hal_test.cpp -o "$task_hal_test"
ASAN_OPTIONS=detect_leaks=0 "$task_hal_test" > hardware/v10/electrical/reports/gnss-uart-test.txt
g++ -std=c++17 -Wall -Wextra -Werror -pedantic -fsanitize=address,undefined -fno-omit-frame-pointer \
  tests/app/route_guidance_v10_test.cpp -o "$task_hal_test"
ASAN_OPTIONS=detect_leaks=0 "$task_hal_test" > hardware/v10/electrical/reports/route-guidance-test.txt
g++ -std=c++17 -Wall -Wextra -Werror -pedantic -fsanitize=address,undefined -fno-omit-frame-pointer \
  -Itests/stubs/esp32_stubs tests/esp32/esp32_haptic_hal_test.cpp -o "$task_hal_test"
ASAN_OPTIONS=detect_leaks=0 "$task_hal_test" > hardware/v10/electrical/reports/haptic-gpio-test.txt
g++ -std=c++17 -Wall -Wextra -Werror -pedantic -fsanitize=address,undefined -fno-omit-frame-pointer \
  -Itests/stubs/esp32_stubs tests/app/route_storage_v10_test.cpp -o "$task_hal_test"
ASAN_OPTIONS=detect_leaks=0 "$task_hal_test" > hardware/v10/electrical/reports/route-storage-test.txt
g++ -std=c++17 -Wall -Wextra -Werror -pedantic -fsanitize=address,undefined -fno-omit-frame-pointer \
  -Itests/stubs/esp32_stubs tests/nrf/cellular_settings_v10_test.cpp -o "$task_hal_test"
ASAN_OPTIONS=detect_leaks=0 "$task_hal_test" > hardware/v10/electrical/reports/cellular-settings-test.txt
g++ -std=c++17 -Wall -Wextra -Werror -pedantic -fsanitize=address,undefined -fno-omit-frame-pointer \
  -Itests/stubs/esp32_stubs tests/esp32/esp32_modem_power_test.cpp -o "$task_hal_test"
ASAN_OPTIONS=detect_leaks=0 "$task_hal_test" > hardware/v10/electrical/reports/modem-adc-test.txt
g++ -std=c++17 -Wall -Wextra -Werror -pedantic -fsanitize=address,undefined -fno-omit-frame-pointer \
  -Itests/stubs/esp32_stubs tests/esp32/esp32_modem_uart_test.cpp -o "$task_hal_test"
ASAN_OPTIONS=detect_leaks=0 "$task_hal_test" > hardware/v10/electrical/reports/modem-uart-test.txt
g++ -std=c++17 -Wall -Wextra -Werror -pedantic -fsanitize=address,undefined -fno-omit-frame-pointer \
  -Itests/stubs/esp32_stubs tests/app/modem_probe_v10_test.cpp -o "$task_hal_test"
ASAN_OPTIONS=detect_leaks=0 "$task_hal_test" > hardware/v10/electrical/reports/modem-probe-test.txt
g++ -std=c++17 -Wall -Wextra -Werror -pedantic -fsanitize=address,undefined -fno-omit-frame-pointer \
  tests/app/modem_power_v10_test.cpp -o "$task_hal_test"
ASAN_OPTIONS=detect_leaks=0 "$task_hal_test" > hardware/v10/electrical/reports/modem_power-test.txt
g++ -std=c++17 -Wall -Wextra -Werror -pedantic -fsanitize=address,undefined -fno-omit-frame-pointer \
  tests/app/modem_lifecycle_v10_test.cpp -o "$task_hal_test"
ASAN_OPTIONS=detect_leaks=0 "$task_hal_test" > hardware/v10/electrical/reports/modem_lifecycle-test.txt
g++ -std=c++17 -Wall -Wextra -Werror -pedantic -fsanitize=address,undefined -fno-omit-frame-pointer \
  tests/app/modem_network_v10_test.cpp -o "$task_hal_test"
ASAN_OPTIONS=detect_leaks=0 "$task_hal_test" > hardware/v10/electrical/reports/modem-network-test.txt
g++ -std=c++17 -Wall -Wextra -Werror -pedantic -fsanitize=address,undefined -fno-omit-frame-pointer \
  tests/app/modem_pdp_v10_test.cpp -o "$task_hal_test"
ASAN_OPTIONS=detect_leaks=0 "$task_hal_test" > hardware/v10/electrical/reports/modem-pdp-test.txt
python3 tests/app/prepare_ocr_ca_test.py > hardware/v10/electrical/reports/ca-prepare-python-test.txt 2>&1
g++ -std=c++17 -Wall -Wextra -Werror -pedantic -fsanitize=address,undefined -fno-omit-frame-pointer \
  tests/app/modem_ca_store_v10_test.cpp -o "$task_hal_test"
ASAN_OPTIONS=detect_leaks=0 "$task_hal_test" > hardware/v10/electrical/reports/modem-ca-store-test.txt
g++ -std=c++17 -Wall -Wextra -Werror -pedantic -fsanitize=address,undefined -fno-omit-frame-pointer \
  -Itests/stubs/esp32_stubs tests/nrf/cellular_ocr_v10_test.cpp -o "$task_hal_test"
ASAN_OPTIONS=detect_leaks=0 "$task_hal_test" > hardware/v10/electrical/reports/cellular-ocr-test.txt
python3 tests/app/route_upload_test.py > hardware/v10/electrical/reports/route-upload-python.txt 2>&1
g++ -std=c++17 -Wall -Wextra -Werror -pedantic -fsanitize=address,undefined -fno-omit-frame-pointer \
  -Itests/stubs/esp32_stubs tests/esp32/esp32_audio_i2s_test.cpp -o "$task_hal_test"
ASAN_OPTIONS=detect_leaks=0 "$task_hal_test" > hardware/v10/electrical/reports/audio-i2s-test.txt
g++ -std=c++17 -Wall -Wextra -Werror -pedantic -fsanitize=address,undefined -fno-omit-frame-pointer \
  tests/media/audio_preview_v10_test.cpp -o "$task_hal_test"
ASAN_OPTIONS=detect_leaks=0 "$task_hal_test" > hardware/v10/electrical/reports/audio-preview-test.txt
g++ -std=c++17 -Wall -Wextra -Werror -pedantic -fsanitize=address,undefined -fno-omit-frame-pointer \
  tests/media/audio_speech_v10_test.cpp -o "$task_hal_test"
ASAN_OPTIONS=detect_leaks=0 "$task_hal_test" > hardware/v10/electrical/reports/audio-speech-target-test.txt
g++ -std=c++17 -Wall -Wextra -Werror -pedantic -fsanitize=address,undefined -fno-omit-frame-pointer \
  tests/media/mp3_speech_v10_test.cpp -o "$task_hal_test"
ASAN_OPTIONS=detect_leaks=0 "$task_hal_test" > hardware/v10/electrical/reports/mp3-speech-test.txt
g++ -std=c++17 -Wall -Wextra -Werror -pedantic -fsanitize=address,undefined -fno-omit-frame-pointer \
  -Itests/stubs/esp32_stubs tests/app/ocr_audio_response_v10_test.cpp -o "$task_hal_test"
ASAN_OPTIONS=detect_leaks=0 "$task_hal_test" > hardware/v10/electrical/reports/ocr-response-test.txt
g++ -std=c++17 -Wall -Wextra -Werror -pedantic -fsanitize=address,undefined -fno-omit-frame-pointer \
  tests/media/read_voice_v10_test.cpp -o "$task_hal_test"
ASAN_OPTIONS=detect_leaks=0 "$task_hal_test" > hardware/v10/electrical/reports/read-voice-test.txt
g++ -std=c++17 -Wall -Wextra -Werror -pedantic -fsanitize=address,undefined -fno-omit-frame-pointer \
  tests/media/read_session_v10_test.cpp -o "$task_hal_test"
ASAN_OPTIONS=detect_leaks=0 "$task_hal_test" > hardware/v10/electrical/reports/read-session-test.txt
g++ -std=c++17 -Wall -Wextra -Werror -pedantic -fsanitize=address,undefined -fno-omit-frame-pointer \
  tests/media/read_aim_v10_test.cpp -o "$task_hal_test"
ASAN_OPTIONS=detect_leaks=0 "$task_hal_test" > hardware/v10/electrical/reports/read-aim-test.txt
g++ -std=c++17 -Wall -Wextra -Werror -pedantic -fsanitize=address,undefined -fno-omit-frame-pointer \
  tests/media/haptic_cues_v10_test.cpp -o "$task_hal_test"
ASAN_OPTIONS=detect_leaks=0 "$task_hal_test" > hardware/v10/electrical/reports/read-haptic-test.txt
bash scripts/hardware/check_v10_mp3_host.sh
"$task_cli" compile --config-file "$task_config" --fqbn "$task_fqbn" \
  --warnings all --build-path .tools/build-v10 --output-dir release/firmware/v10 firmware/esp32/RehberV10 \
  > hardware/v10/electrical/reports/target-build.log 2>&1
python3 scripts/hardware/check_v10_route_partition.py
python3 - <<'PY'
import hashlib,json,re
from pathlib import Path
root=Path('.')
files=[p for p in Path('firmware/esp32/RehberV10').iterdir() if p.suffix in ('.h','.cpp','.ino','.csv')]
files+=list(Path('firmware/esp32/RehberV10/read-notices').glob('*'))
binaries=list(Path('release/firmware/v10').glob('*.bin'))
assert binaries
for clip in Path('firmware/esp32/RehberV10/read-notices').glob('*.mp3'):
 assert clip.read_bytes() in Path('release/firmware/v10/RehberV10.ino.bin').read_bytes(),clip
linkmap=Path('release/firmware/v10/RehberV10.ino.map').read_text()
assert 'sccb-ng.c.obj' not in linkmap and 'sccb.c.obj' not in linkmap
assert 'CameraSccb.cpp.o' in linkmap and 'esp_camera_init' in linkmap
assert 'Esp32GnssSerial' in linkmap and 'uart_driver_install' in linkmap
assert b'GNSS UTC epochMs=' in Path('release/firmware/v10/RehberV10.ino.bin').read_bytes()
assert 'Esp32ModemPowerIo' in linkmap and 'Esp32ModemUart' in linkmap
assert 'adc_cali_create_scheme_curve_fitting' in linkmap and 'modemProbe' in linkmap and 'modemNetwork' in linkmap
assert 'nvs_open_from_partition' in linkmap and 'Esp32RouteStorage' in linkmap
assert Path('.tools/build-v10/partitions.csv').read_bytes()==Path('firmware/esp32/RehberV10/partitions.csv').read_bytes()
assert 'RouteGuidance' in linkmap and 'Esp32HapticIo' in linkmap
assert 'Esp32AudioI2s' in linkmap and 'i2s_channel_init_std_mode' in linkmap and 'i2s_channel_write' in linkmap
assert 'MP3Decode' in linkmap and 'HelixSpeechDecoder' in linkmap and 'mp3Speech' in linkmap
assert 'ocrReply' in linkmap and 'Esp32OcrAudioStorage' in linkmap
assert 'readSession' in linkmap and 'BoardReadSession' in linkmap
assert 'CellularOcrUpload' in linkmap and 'cellularOcr' in linkmap
assert 'esp_psram_get_size' in linkmap
d=dict(passed=True,scope='ESP32-S3 build/link only; no flashing or physical execution',core='esp32:esp32@3.3.2',
 memory_profile={'PICO1_N8R2':0,'flash_MB':4,'PSRAM_MB':2,'PSRAM_size_API':'esp_psram_get_size'},
 fqbn='esp32:esp32:esp32s3:FlashSize=4M,PSRAM=enabled,FlashMode=qio,PartitionScheme=no_fs,USBMode=hwcdc,CDCOnBoot=cdc',
 modem_pdp_scenarios=int(re.match(r'\d+',Path('hardware/v10/electrical/reports/modem-pdp-test.txt').read_text()).group()),
 modem_network_scenarios=int(re.match(r'\d+',Path('hardware/v10/electrical/reports/modem-network-test.txt').read_text()).group()),
 modem_scope='ADC1 eFuse calibration/nominal dividers, UART0 and lifecycle/AT probe/SIM EPS and IPv4 PDP compiled; no physical modem/network test',
 ocr_response_scenarios=int(re.match(r'\d+',Path('hardware/v10/electrical/reports/ocr-response-test.txt').read_text()).group()),
 ocr_response_scope='bounded HTTP receiver and PSRAM ownership compiled; native modem TLS/JPEG commissioning upload linked; local w example separate; no physical TLS/OCR',
 read_session_scenarios=int(re.match(r'\d+',Path('hardware/v10/electrical/reports/read-session-test.txt').read_text()).group()),
 read_session_scope='two physical READ gestures with completed offline aim prompt and bounded aim wait before capture; clock headroom rechecked; camera/modem/PDP/TLS/speech controller and Turkish notices linked; simulated stages, no physical operation',
 offline_READ_notices=len(json.loads(Path('firmware/esp32/RehberV10/read-notices/manifest.json').read_text())['clips']),
 offline_READ_notice_bytes=sum(p.stat().st_size for p in Path('firmware/esp32/RehberV10/read-notices').glob('*.mp3')),notice_assets_validated_against_embedded_bytes=True,
 read_voice_scenarios=int(re.match(r'\d+',Path('hardware/v10/electrical/reports/read-voice-test.txt').read_text()).group()),
 read_voice_Helix_and_FFmpeg_comparison=True,
 read_aim_scenarios=int(re.match(r"\d+",Path("hardware/v10/electrical/reports/read-aim-test.txt").read_text()).group()),
 cellular_ocr_scenarios=int(re.match(r'\d+',Path('hardware/v10/electrical/reports/cellular-ocr-test.txt').read_text()).group()),
 cellular_ocr_scope='native EG800Q TLS1.2 validated-server configuration, fixed-length JPEG upload, bounded reply and acknowledged local close compiled; includes CA byte readback and UTC-to-RTC gates; requires trusted root PEM and endpoint configuration; simulated serial only',
 audio_scope='MAX98357A standard I2S16k stereo16, tone and bounded Helix MP3 playback compiled; stored synthetic OCR speech example; native cellular OCR commissioning linked; no physical output or network test',
 mp3_speech_scenarios=int(re.match(r'\d+',Path('hardware/v10/electrical/reports/mp3-speech-test.txt').read_text()).group()),
 real_host_MP3_frames=int(re.match(r'\d+',Path('hardware/v10/electrical/reports/mp3-real-codec-test.txt').read_text()).group()),
 real_host_MP3_scope='Helix component1.0.3 source with host C arithmetic shim, ASan and fwrapv, leak detection disabled; not Xtensa execution',
 audio_I2S_adapter_linked=True,
 audio_i2s_adapter_scenarios=int(re.match(r'\d+',Path('hardware/v10/electrical/reports/audio-i2s-test.txt').read_text()).group()),
 audio_preview_scenarios=int(re.match(r'\d+',Path('hardware/v10/electrical/reports/audio-preview-test.txt').read_text()).group()),
 audio_speech_scenarios=int(re.search(r'PASS (\d+)',Path('hardware/v10/electrical/reports/audio-speech-target-test.txt').read_text()).group(1)),
 modem_adc_scenarios=int(re.match(r'\d+',Path('hardware/v10/electrical/reports/modem-adc-test.txt').read_text()).group()),
 modem_uart_scenarios=int(re.match(r'\d+',Path('hardware/v10/electrical/reports/modem-uart-test.txt').read_text()).group()),
 modem_probe_scenarios=int(re.match(r'\d+',Path('hardware/v10/electrical/reports/modem-probe-test.txt').read_text()).group()),
 private_config_present=Path('firmware/esp32/RehberV10/ConfigPrivate.h').exists(),
 camera_scope='async UXGA JPEG capture and bounded SCCB bridge compiled; physical capture not tested',complete_firmware=False,
 camera_SCCB_vendor_object_excluded=True,gnss_UART_adapter_linked=True,route_haptic_linked=True,
 gnss_scope='UART1 38400/NAV-PVT position/UTC, bounded session holdover, RTC write/readback before TLS compiled; no physical test',
 gnss_utc_scenarios=int(re.match(r'\d+',Path('hardware/v10/electrical/reports/gnss-utc-test.txt').read_text()).group()),
 gnss_utc_gregorian_dates_checked=36525,
 session_clock_scenarios=int(re.match(r'\d+',Path('hardware/v10/electrical/reports/session-utc-clock-test.txt').read_text()).group()),
 session_clock_date_encodings_checked=36525,modem_RTC_gate_compiled=True,
 modem_CA_gate_compiled=True,modem_CA_scenarios=int(re.match(r"\d+",Path("hardware/v10/electrical/reports/modem-ca-store-test.txt").read_text()).group()),CA_preparation_python_tests=4,
 route_upload_python_tests=int(re.search(r'Ran (\d+) tests',Path('hardware/v10/electrical/reports/route-upload-python.txt').read_text()).group(1)),
 route_scope='RAM and isolated NVS RBR2 upload; boot validation without auto-start; heading-gated route/haptics; no physical tests',
 route_storage_scenarios=int(re.match(r'\d+',Path('hardware/v10/electrical/reports/route-storage-test.txt').read_text()).group()),
 route_partition={'offset':0x3e0000,'size':0x10000,'automatic_erase_on_error':False},
 route_guidance_scenarios=int(re.match(r'\d+',Path('hardware/v10/electrical/reports/route-guidance-test.txt').read_text()).group()),
 haptic_GPIO_scenarios=int(re.match(r'\d+',Path('hardware/v10/electrical/reports/haptic-gpio-test.txt').read_text()).group()),
 gnss_receiver_scenarios=int(re.match(r'\d+',Path('hardware/v10/electrical/reports/gnss-receiver-test.txt').read_text()).group()),
 gnss_uart_adapter_scenarios=int(re.match(r'\d+',Path('hardware/v10/electrical/reports/gnss-uart-test.txt').read_text()).group()),
 capture_scenarios=int(re.match(r'\d+',Path('hardware/v10/electrical/reports/capture-test.txt').read_text()).group()),
 mocked_adapter_scenarios=int(re.match(r'\d+',Path('hardware/v10/electrical/reports/target-hal-test.txt').read_text()).group()),
 sha256={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(files+binaries)})
Path('hardware/v10/electrical/reports/target-build.json').write_text(json.dumps(d,indent=2)+'\n')
print('ESP32-S3 commissioning firmware build/link PASS; physical operation unverified')
PY
