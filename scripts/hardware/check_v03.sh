#!/usr/bin/env bash
# Checks the engineering draft. Reports unrouted PCB honestly; no fabrication release.
set -euo pipefail
cd "$(dirname "$0")/../.."
if [[ -x .tools/kicad/usr/bin/kicad-cli ]]; then source scripts/env.sh; fi
V03_PYTHON="${V03_PYTHON:-python3}"
mkdir -p release/v03/reports
kicad-cli sch erc hardware/v03/rehber-v03.kicad_sch --exit-code-violations -o hardware/v03/erc.txt
kicad-cli sch export netlist --format kicadxml hardware/v03/rehber-v03.kicad_sch -o hardware/v03/rehber-v03.net.xml
python3 scripts/hardware/verify_netlist.py --v03
# Missing tracks are expected in this draft; a successful script is NOT a passed PCB DRC.
kicad-cli pcb drc hardware/v03/rehber-v03.kicad_pcb -o hardware/v03/drc.txt
TEST_DIR="$(mktemp -d /tmp/rehber-v03-test.XXXXXX)"
trap 'rm -rf "$TEST_DIR"' EXIT
g++ -std=c++17 -Wall -Wextra -Werror tests/media/camera_session_test.cpp -o "$TEST_DIR/camera"
"$TEST_DIR/camera"
g++ -std=c++17 -Wall -Wextra -Werror -Itests/stubs/i2c_stubs tests/media/bounded_i2c_test.cpp -o "$TEST_DIR/i2c"
"$TEST_DIR/i2c"
g++ -std=c++17 -Wall -Wextra -Werror -Wno-unused-parameter -Wno-misleading-indentation -Itests/stubs/v03_stubs -Itests/stubs/generic tests/integration/firmware_v03_integration_test.cpp -o "$TEST_DIR/integration"
"$TEST_DIR/integration"
"$V03_PYTHON" tests/service/service_test.py
printf '\nEngineering checks completed; read hardware/v03/drc.txt for open PCB connections.\n'
