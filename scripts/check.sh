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
(cd apps/android && ./gradlew testDebugUnitTest lintDebug assembleDebug)
