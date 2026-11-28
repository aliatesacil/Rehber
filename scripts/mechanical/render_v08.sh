#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
source scripts/mechanical/mechanical_env.sh
for part in base lid window button board strap_short strap_long buckle keeper; do
 openscad -o "mechanical/v08/stl/$part.stl" -D "part=\"$part\"" mechanical/v08/rehber_mini.scad > "mechanical/v08/reports/$part-build.txt" 2>&1
done
for view in assembly exploded section; do
 LIBGL_ALWAYS_SOFTWARE=1 xvfb-run -a openscad -o "mechanical/v08/preview/$view.png" --imgsize=1800,1100 --viewall --autocenter --projection=o --colorscheme=Tomorrow --camera=20,17,5,55,0,25,160 -D "part=\"$view\"" mechanical/v08/rehber_mini.scad > "mechanical/v08/reports/render-$view.txt" 2>&1
done
