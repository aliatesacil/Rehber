#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
source scripts/mechanical/mechanical_env.sh
for part in base lid window button board strap_short strap_long buckle keeper; do
 openscad -o "mechanical/v10/stl/$part.stl" -D "part=\"$part\"" mechanical/v10/rehber_mini.scad > "mechanical/v10/reports/$part-build.txt" 2>&1
done
for view in assembly exploded section; do
 LIBGL_ALWAYS_SOFTWARE=1 xvfb-run -a openscad -o "mechanical/v10/preview/$view.png" --imgsize=1800,1100 --viewall --autocenter --projection=o --colorscheme=Tomorrow --camera=23,20,5,55,0,25,160 -D "part=\"$view\"" mechanical/v10/rehber_mini.scad > "mechanical/v10/reports/render-$view.txt" 2>&1
done
