#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Portable project settings for the conditional output-capacitor packing study."""
from pathlib import Path
import shutil,re
import argparse
ap=argparse.ArgumentParser();ap.add_argument('--lte-bypass',action='store_true');ap.add_argument('--power-groups',action='store_true');ap.add_argument('--compact-charger','--compact-power',dest='compact_charger',action='store_true');args=ap.parse_args()
if args.compact_charger:args.power_groups=True
if args.power_groups:args.lte_bypass=True
root=Path(__file__).resolve().parents[2]
src=root/('hardware/v10/research/camera-ldo-packing/joint-placement' if args.lte_bypass else 'hardware/v10/research/camera-ldo-caps/joint-placement')
dest=root/('hardware/v10/research/power-groups-compact/joint-placement' if args.compact_charger else 'hardware/v10/research/power-groups/joint-placement' if args.power_groups else 'hardware/v10/research/lte-bypass-packing/joint-placement' if args.lte_bypass else 'hardware/v10/research/camera-ldo-packing/joint-placement');dest.mkdir(parents=True,exist_ok=True)
shutil.copyfile(src/'joint-xy-review.kicad_pro',dest/'joint-xy-review.kicad_pro')
s=(src/'fp-lib-table').read_text().replace('${KIPRJMOD}/../RehberLdoCaps.pretty','${KIPRJMOD}/../../camera-ldo-caps/RehberLdoCaps.pretty')
(dest/'fp-lib-table').write_text(s)
paths=re.findall(r'\(uri "([^"]+)"\)',s)
for path in paths:assert Path(path.replace('${KIPRJMOD}',str(dest))).resolve().is_dir(),path
print(len(paths),'local footprint-library paths resolved')
