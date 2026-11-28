#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
source scripts/mechanical/mechanical_env.sh
revision="${1:-v04}"
[[ "$revision" == v04 || "$revision" == v05 || "$revision" == v06 || "$revision" == v07 ]] || { echo 'Usage: render_mechanical.sh [v04|v05|v06|v07]'; exit 2; }
mkdir -p "mechanical/$revision/stl" "mechanical/$revision/preview" "mechanical/$revision/reports"
parts="base lid gasket camera_ring camera_glass camera_seal button button_clamp button_carrier carrier liner strap"
if [[ "$revision" == v06 || "$revision" == v07 ]]; then parts="$parts strap_short strap_long"; fi
if [[ "$revision" == v07 ]]; then parts="$parts buckle keeper"; fi
for part in $parts; do
 openscad -o "mechanical/$revision/stl/$part.stl" -D "part=\"$part\"" "mechanical/$revision/rehber_sealed.scad" > "mechanical/$revision/reports/$part-build.txt" 2>&1
done
for view in assembly exploded section; do
 LIBGL_ALWAYS_SOFTWARE=1 xvfb-run -a openscad -o "mechanical/$revision/preview/$view.png" --imgsize=1800,1200 --viewall --autocenter --projection=o --colorscheme=Tomorrow -D "part=\"$view\"" "mechanical/$revision/rehber_sealed.scad" > "mechanical/$revision/reports/render-$view.txt" 2>&1
done
