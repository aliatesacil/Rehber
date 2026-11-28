#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Create portable reference library and KiCad project settings for tolerance review."""
from pathlib import Path
import shutil
import pcbnew as p
from modem_tolerance_geometry import amend,NAME
root=Path(__file__).resolve().parents[2];out=root/'hardware/v10/research/modem-tolerance';lib=out/'RehberTolerance.pretty';lib.mkdir(parents=True,exist_ok=True)
f=p.FootprintLoad(str(root/'hardware/v10/electrical/footprints/RehberLTE.pretty'),'EG800Q_LGA109_15p8x17p7');amend(f)
f.SetLibDescription('EG800Q maximum body16.0x17.9mm +3mm centerline assembly clearance. Height max2.6mm before solder. Original109pads unchanged; review only; no complete assembly qualification.')
p.PCB_IO_MGR.PluginFind(p.PCB_IO_MGR.KICAD_SEXP).FootprintSave(str(lib),f)
d=out/'joint-placement';d.mkdir(exist_ok=True);src=root/'hardware/v10/research/camera-power-groups/joint-placement'
shutil.copyfile(src/'joint-xy-review.kicad_pro',d/'joint-xy-review.kicad_pro')
s=(src/'fp-lib-table').read_text();i=s.rfind(')');s=s[:i]+' (lib (name "RehberTolerance")(type "KiCad")(uri "${KIPRJMOD}/../RehberTolerance.pretty")(options "")(descr "Maximum module body plus assembly margin; review only"))\n'+s[i:];(d/'fp-lib-table').write_text(s)
print(lib/(NAME+'.kicad_mod'))
