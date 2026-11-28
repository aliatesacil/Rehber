#!/usr/bin/env bash
# Regenerate and verify current electrical drafts. PASS does not mean fabricated hardware works.
set -euo pipefail
cd "$(dirname "$0")/../.."
source scripts/env.sh
python3 scripts/hardware/build_v10_power.py
python3 scripts/hardware/build_v10_control.py
python3 scripts/hardware/build_v10_electrical.py
for subsystem in power control electrical; do
  task_project="hardware/v10/$subsystem/rehber-v10-$subsystem"
  task_reports="hardware/v10/$subsystem/reports"
  kicad-cli sch erc "$task_project.kicad_sch" --format json -o "$task_reports/erc.json" > "$task_reports/erc-command.log" 2>&1
  kicad-cli sch export netlist "$task_project.kicad_sch" --format kicadxml -o "$task_reports/$subsystem.net.xml" > "$task_reports/net-command.log" 2>&1
  kicad-cli sch export svg "$task_project.kicad_sch" -o "hardware/v10/$subsystem/preview" > "$task_reports/svg-command.log" 2>&1
done
python3 scripts/hardware/build_v10_board.py
kicad-cli pcb drc hardware/v10/electrical/rehber-v10-electrical.kicad_pcb --schematic-parity --format json -o hardware/v10/electrical/reports/drc.json > hardware/v10/electrical/reports/drc-command.log 2>&1
python3 scripts/hardware/check_v10_power.py
python3 scripts/hardware/check_v10_control.py
python3 scripts/hardware/check_v10_electrical.py
python3 scripts/hardware/check_v10_placement.py
python3 scripts/hardware/check_v10_ground.py
python3 scripts/hardware/check_v10_buck.py
python3 scripts/hardware/check_v10_charger.py
python3 scripts/hardware/check_v10_i2c_layout.py
python3 scripts/hardware/check_v10_converter.py
python3 scripts/hardware/check_v10_load_switch.py
python3 scripts/hardware/check_v10_adc_layout.py
python3 scripts/hardware/check_v10_gnss.py
python3 scripts/hardware/check_v10_audio.py
python3 scripts/hardware/check_v10_haptic.py
python3 scripts/hardware/check_v10_lte.py
python3 scripts/hardware/check_v10_camera.py
python3 scripts/hardware/check_v10_inductors.py
python3 scripts/hardware/check_v10_interfaces.py
python3 scripts/hardware/check_v10_battery_port.py
python3 scripts/hardware/check_v10_battery_fit.py
task_build_dir=$(mktemp -d /tmp/rehber-v10-check.XXXXXX)
trap 'rm -rf "$task_build_dir"' EXIT
for task_test in modem_power control_expander gnss_power audio_speech haptic_cues modem_lifecycle camera_power; do
  g++ -std=c++17 -Wall -Wextra -Werror -pedantic -fsanitize=address,undefined -fno-omit-frame-pointer "tests/${task_test}_v10_test.cpp" -o "$task_build_dir/$task_test"
  ASAN_OPTIONS=detect_leaks=0 "$task_build_dir/$task_test" > "hardware/v10/electrical/reports/$task_test-test.txt"
  cat "hardware/v10/electrical/reports/$task_test-test.txt"
done

python3 - <<'PYREPORT'
from pathlib import Path
import json,re
out=Path('hardware/v10/electrical/reports')
counts={name:int(re.search(r'\d+', (out/(name+'-test.txt')).read_text()).group()) for name in ('modem_power','control_expander','gnss_power','audio_speech','haptic_cues','modem_lifecycle','camera_power')}
report=dict(scope='portable host models only; no ESP32 target compilation or hardware',**counts,total=sum(counts.values()),compiler_flags=['-std=c++17','-Wall','-Wextra','-Werror','-pedantic','-fsanitize=address,undefined'],leak_detection='disabled in sandbox',passed=True)
(out/'firmware-tests.json').write_text(json.dumps(report,indent=2)+'\n')
PYREPORT
