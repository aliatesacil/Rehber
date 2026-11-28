#!/usr/bin/env bash
# Checks a placement draft. Unconnected nets are reported and are NOT a DRC pass.
set -euo pipefail
cd "$(dirname "$0")/../.."
if [[ -x .tools/kicad/usr/bin/kicad-cli ]]; then source scripts/env.sh; fi
kicad-cli sch erc hardware/v05/rehber-v05.kicad_sch --exit-code-violations -o hardware/v05/erc.txt
kicad-cli sch export netlist --format kicadxml hardware/v05/rehber-v05.kicad_sch -o hardware/v05/rehber-v05.net.xml
python3 scripts/hardware/verify_netlist.py --v05
kicad-cli pcb drc hardware/v05/rehber-v05.kicad_pcb -o hardware/v05/drc.txt
python3 - <<'PY'
from pathlib import Path
import re
s=Path('hardware/v05/drc.txt').read_text()
assert re.search(r'Found 0 DRC violations',s),s[:1500]
assert 'Found 299 unconnected pads' in s,s[-600:]
print('Placement checks passed. PCB has 299 unrouted connections: NOT a manufacturing release.')
PY
