#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
if [[ -x .tools/kicad/usr/bin/kicad-cli ]]; then source scripts/env.sh; fi
for board_dir in hardware/v02 hardware/v02/gnss; do
 mkdir -p "$board_dir/gerbers" "$board_dir/preview"
 kicad-cli sch erc "$board_dir/rehber.kicad_sch" --exit-code-violations -o "$board_dir/erc.txt"
 kicad-cli pcb drc "$board_dir/rehber.kicad_pcb" --exit-code-violations -o "$board_dir/drc.txt"
 kicad-cli sch export netlist --format kicadxml "$board_dir/rehber.kicad_sch" -o "$board_dir/rehber.net.xml"
 kicad-cli sch export svg "$board_dir/rehber.kicad_sch" -o "$board_dir/preview/"
 kicad-cli pcb export gerbers --layers F.Cu,B.Cu,F.Paste,B.Paste,F.Mask,B.Mask,F.SilkS,Edge.Cuts --output "$board_dir/gerbers/" "$board_dir/rehber.kicad_pcb"
 kicad-cli pcb export drill --excellon-separate-th --output "$board_dir/gerbers/" "$board_dir/rehber.kicad_pcb"
 kicad-cli pcb export pos --format csv --units mm --output "$board_dir/positions.csv" "$board_dir/rehber.kicad_pcb"
 kicad-cli pcb export svg --layers F.Cu,F.SilkS,Edge.Cuts --fit-page-to-board --mode-single --output "$board_dir/preview/pcb.svg" "$board_dir/rehber.kicad_pcb"
 kicad-cli pcb export svg --layers F.Fab,Edge.Cuts --fit-page-to-board --mode-single --output "$board_dir/preview/assembly.svg" "$board_dir/rehber.kicad_pcb"
done
python3 scripts/hardware/verify_netlist.py
python3 scripts/hardware/verify_netlist.py --gnss
