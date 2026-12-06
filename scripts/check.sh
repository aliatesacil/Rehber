#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ -x .tools/kicad/usr/bin/kicad-cli ]]; then source scripts/env.sh; fi
mkdir -p release/reports
if command -v kicad-cli >/dev/null 2>&1; then
 for board_dir in hardware/v02 hardware/v02/gnss; do
  kicad-cli sch erc "$board_dir/rehber.kicad_sch" --exit-code-violations -o "$board_dir/erc.txt"
  kicad-cli pcb drc "$board_dir/rehber.kicad_pcb" --exit-code-violations -o "$board_dir/drc.txt"
  kicad-cli sch export netlist --format kicadxml "$board_dir/rehber.kicad_sch" -o "$board_dir/rehber.net.xml"
 done
 python3 scripts/hardware/verify_netlist.py
 python3 scripts/hardware/verify_netlist.py --gnss
else
 echo "UYARI: kicad-cli bulunamadı; ERC/DRC/netlist kontrolleri atlandı."
fi
python3 tests/app/route_upload_test.py
TEST_DIR="$(mktemp -d /tmp/rehber-tests.XXXXXX)"
trap 'rm -rf "$TEST_DIR"' EXIT
for name in firmware gnss firmware_integration; do
 g++ -std=c++17 -Wall -Wextra -Werror -Wno-unused-parameter -Itests/stubs/generic "tests/integration/${name}_test.cpp" -o "$TEST_DIR/$name"
 "$TEST_DIR/$name" /tmp/rehber-test-route.bin
done
# OCR/yapay zekâ servisi (Pillow gerekir; proje sanal ortamı varsa onu kullan).
SERVICE_PY=python3
if [[ -x .tools/placement-python/bin/python ]]; then SERVICE_PY=.tools/placement-python/bin/python; fi
"$SERVICE_PY" -W error -m unittest tests/service/service_test.py tests/service/scene_test.py tests/service/framing_test.py
# TÜBİTAK 2204-A deney analizleri ve Deney A yürütücüsü (sentetik test verisiyle).
"$SERVICE_PY" -m unittest tests/tubitak/test_deney_analiz.py tests/tubitak/test_deney_a_calistir.py
# Yardımcı firmware yığını (host, ASan/UBSan). Hedefe özel stub isteyen testler kendi scriptlerindedir.
for test in \
 tests/media/tacton_perception_test.cpp tests/media/obstacle_ranger_test.cpp tests/media/obstacle_ranger_floor_cone_test.cpp \
 tests/media/obstacle_ranger_ttc_test.cpp tests/poc/poc_runtime_test.cpp \
 tests/poc/poc_drum_keys_test.cpp tests/poc/poc_espcam_test.cpp tests/media/blind_ux_and_tacton_test.cpp \
 tests/media/comfort_stack_test.cpp tests/media/daily_assist_test.cpp tests/media/all_ages_assist_integration_test.cpp \
 tests/media/charge_feedback_test.cpp tests/media/single_erm_haptic_test.cpp tests/media/fast_read_pipeline_test.cpp \
 tests/media/multimodal_runtime_test.cpp tests/media/sound_alert_detector_test.cpp; do
 name="$(basename "$test" .cpp)"
 g++ -std=c++17 -Wall -Wextra -Werror -fsanitize=address,undefined -I. "$test" -o "$TEST_DIR/$name"
 ASAN_OPTIONS=detect_leaks=0 "$TEST_DIR/$name" > "$TEST_DIR/$name.log"
 echo "geçti: $name"
done
# Gradle JAVA_HOME'u scripts/env.sh'tan alır; yerel araç zinciri yoksa sistem Java'sı kullanılır.
if [[ -d .tools/java ]]; then
 (source scripts/env.sh && cd apps/android && ./gradlew testDebugUnitTest lintDebug assembleDebug)
else
 (cd apps/android && ./gradlew testDebugUnitTest lintDebug assembleDebug)
fi
