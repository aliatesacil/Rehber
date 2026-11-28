#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
task_cli="${REHBER_ARDUINO_CLI:-.tools/arduino-cli}"
task_config="${REHBER_ARDUINO_CONFIG:-.tools/esp32.yaml}"
task_fqbn='esp32:esp32:esp32s3:FlashSize=4M,PSRAM=enabled,FlashMode=qio,PartitionScheme=no_fs,USBMode=hwcdc,CDCOnBoot=cdc'
# This fixture is never a carrier APN or an uploaded image.
test ! -e firmware/esp32/RehberV10/ConfigPrivate.h
task_scratch=$(mktemp -d /tmp/rehber-pdp-target.XXXXXX)
trap 'rm -rf "$task_scratch"' EXIT
rm -f hardware/v10/electrical/reports/pdp-target-build.json
mkdir "$task_scratch/RehberV10"
cp -R firmware/esp32/RehberV10/. "$task_scratch/RehberV10/"
cat > "$task_scratch/RehberV10/ConfigPrivate.h" <<'CONFIG'
#pragma once
#define REHBER_CELLULAR_APN "test.invalid"
#define REHBER_OCR_HOST "ocr.example.invalid"
#define REHBER_OCR_TOKEN "synthetic-test-token-0123456789abc"
#define REHBER_OCR_CA_FILE "UFS:rhbca.pem"
#define REHBER_OCR_CA_PEM "-----BEGIN CERTIFICATE-----\nAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA\nAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA\n-----END CERTIFICATE-----\n"
CONFIG
"$task_cli" compile --config-file "$task_config" --fqbn "$task_fqbn" \
  --build-path "$task_scratch/build" --output-dir "$task_scratch/output" "$task_scratch/RehberV10" \
  > hardware/v10/electrical/reports/pdp-target-build.log 2>&1
python3 - "$task_scratch" <<'PY'
import hashlib,json,re,sys
from pathlib import Path
scratch=Path(sys.argv[1]);blob=(scratch/'output/RehberV10.ino.bin').read_bytes()
assert b'test.invalid' in blob and b'AT+QICSGP' in blob and b'AT+QIACT' in blob
assert all(value in blob for value in (b'ocr.example.invalid',b'synthetic-test-token-0123456789abc',b'UFS:rhbca.pem',b'AT+QSSLCFG',b'AT+QSSLOPEN',b'POST /v1/read',b'AT+QSSLRECV',b'AT+QSSLCLOSE',b'AT+CTZU?',b'AT+CTZU=0',b'AT+CCLK=',b'AT+CCLK?',b'AT+QFLST',b'AT+QFUPL',b'AT+QFOPEN',b'AT+QFREAD',b'AT+QFCLOSE',b'AT+QFDEL'))
log=Path('hardware/v10/electrical/reports/pdp-target-build.log').read_text()
r=dict(passed=True,scope='ESP32 build with synthetic APN/OCR host/token/CA to retain PDP and TLS upload paths; no flash or network',
       synthetic_apn='test.invalid',synthetic_ocr_host='ocr.example.invalid',tls_http_strings_present=True,RTC_command_strings_present=True,CA_command_strings_present=True,CA_fixture_is_X509=False,flash_bytes=int(re.search(r'Sketch uses (\d+) bytes',log).group(1)),
       static_RAM_bytes=int(re.search(r'Global variables use (\d+) bytes',log).group(1)),
       test_binary_sha256=hashlib.sha256(blob).hexdigest(),binary_distributed=False,
       source_sha256={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(Path('firmware/esp32/RehberV10').iterdir()) if p.suffix in ('.ino','.h','.cpp','.csv')})
Path('hardware/v10/electrical/reports/pdp-target-build.json').write_text(json.dumps(r,indent=2)+'\n')
print('Synthetic APN/OCR target build PASS; binary removed, no device or network used')
PY
