#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent KiCad schematic netlist vs actual PCB pad net assignments."""
from pathlib import Path
import xml.etree.ElementTree as ET
import pcbnew, sys
root=Path(__file__).resolve().parents[2]
folder=root/('hardware/v05' if '--v05' in sys.argv else 'hardware/v04' if '--v04' in sys.argv else 'hardware/v03' if '--v03' in sys.argv else 'hardware/v02/gnss' if '--gnss' in sys.argv else 'hardware/v02')
stem='rehber-v05' if '--v05' in sys.argv else 'rehber-v04' if '--v04' in sys.argv else 'rehber-v03' if '--v03' in sys.argv else 'rehber'
board=pcbnew.LoadBoard(str(folder/(stem+'.kicad_pcb')))
actual={}
for fp in board.GetFootprints():
 for pad in fp.Pads():
  if pad.GetNumber():actual[(fp.GetReference(),pad.GetNumber())]=pad.GetNetname().lstrip('/')
expected={}
netlist=Path(sys.argv[sys.argv.index('--net')+1]) if '--net' in sys.argv else folder/(stem+'.net.xml')
for net in ET.parse(netlist).findall('.//nets/net'):
 name=net.get('name').lstrip('/')
 for node in net.findall('node'):
  key=(node.get('ref'),node.get('pin'))
  if not key[0].startswith('#'):
   expected[key]='' if name.startswith('unconnected-') else name
mismatch=[(k,v,actual.get(k,'MISSING')) for k,v in expected.items() if actual.get(k)!=v]
assert not mismatch,mismatch
assert not [k for k in actual if k not in expected], 'PCB-only electrical pads'
print(f'PASS: schematic ↔ PCB, {len(expected)} pin assignments match')
