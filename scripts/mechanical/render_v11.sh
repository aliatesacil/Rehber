#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
source scripts/mechanical/mechanical_env.sh
render_tmp=$(mktemp -d /tmp/rehber-v11-render.XXXXXX)
trap 'rm -rf "$render_tmp"' EXIT
for part in base lid window button board strap_short strap_long buckle keeper modem_envelope modem_max_body; do
 openscad -o "$render_tmp/$part.stl" -D "part=\"$part\"" mechanical/v11/rehber_mini.scad > "mechanical/v11/reports/$part-build.txt" 2>&1
 test -s "$render_tmp/$part.stl"
 mv "$render_tmp/$part.stl" "mechanical/v11/stl/$part.stl"
done
for view in assembly exploded section; do
 LIBGL_ALWAYS_SOFTWARE=1 xvfb-run -a openscad -o "$render_tmp/$view.png" --imgsize=1800,1100 --viewall --autocenter --projection=o --colorscheme=Tomorrow --camera=23,20,5,55,0,25,160 -D "part=\"$view\"" mechanical/v11/rehber_mini.scad > "mechanical/v11/reports/render-$view.txt" 2>&1
 test -s "$render_tmp/$view.png"
 mv "$render_tmp/$view.png" "mechanical/v11/preview/$view.png"
done
