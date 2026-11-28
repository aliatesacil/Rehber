#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
task_root="$PWD"
task_dir=$(mktemp -d /tmp/rehber-mp3-codec.XXXXXX)
trap 'rm -rf "$task_dir"' EXIT
task_archive=release/licenses/helix-mp3-f4430799-source.tar.gz
python3 - <<'PY'
from pathlib import Path
import hashlib
assert hashlib.sha256(Path('release/licenses/helix-mp3-f4430799-source.tar.gz').read_bytes()).hexdigest()=='a5ececb9928d93217e4ba511a8e4baf28ffa4e498c4601cddc81153546a7f0bd'
PY
mkdir "$task_dir/source" "$task_dir/objects"
tar -xzf "$task_archive" -C "$task_dir/source" --strip-components=1
# The original codec needs CPU-specific arithmetic. Supply a documented host C
# port of those primitives only. Target builds retain the bundled Xtensa code.
# Legacy fixed-point C deliberately uses wraparound/signed shifts; codec runs
# with ASan and -fwrapv, not UBSan. Our state model is separately ASan+UBSan tested.
for task_c in "$task_dir/source/mp3dec.c" "$task_dir/source/mp3tabs.c" "$task_dir/source/real/"*.c; do
  gcc -std=c99 -O1 -fwrapv -fsanitize=address -fno-omit-frame-pointer \
    -include "$task_root/tests/media/helix_host_math.h" -I"$task_dir/source/pub" -I"$task_dir/source/real" \
    -c "$task_c" -o "$task_dir/objects/$(basename "$task_c").o"
done
g++ -std=c++17 -Wall -Wextra -Werror -pedantic -fsanitize=address -fno-omit-frame-pointer \
  -I"$task_dir/source/pub" -Itests/stubs/esp32_stubs tests/media/helix_speech_integration_test.cpp "$task_dir/objects/"*.o -o "$task_dir/test"
mkdir -p hardware/v10/electrical/reports
"${REHBER_SERVICE_PYTHON:-python3}" scripts/hardware/build_v10_http_fixture.py
ASAN_OPTIONS=detect_leaks=0 "$task_dir/test" release/v03/reports/ocr-test.mp3 \
  hardware/v10/electrical/reports/helix-reference.pcm hardware/v10/electrical/reports/ocr-http-fixture.bin > hardware/v10/electrical/reports/mp3-real-codec-test.txt
cat hardware/v10/electrical/reports/mp3-real-codec-test.txt

g++ -std=c++17 -Wall -Wextra -Werror -pedantic -fsanitize=address -fno-omit-frame-pointer \
  -I"$task_dir/source/pub" tests/media/helix_read_voice_integration_test.cpp "$task_dir/objects/"*.o -o "$task_dir/notice-test"
mkdir "$task_dir/notice-pcm"
ASAN_OPTIONS=detect_leaks=0 "$task_dir/notice-test" "$task_dir/notice-pcm" > hardware/v10/electrical/reports/read-voice-real-codec-test.txt
python3 scripts/hardware/check_v10_read_notice_pcm.py "$task_dir/notice-pcm"
cat hardware/v10/electrical/reports/read-voice-real-codec-test.txt
