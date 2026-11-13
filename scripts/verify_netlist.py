#!/usr/bin/env python3
"""Independent KiCad schematic netlist vs actual PCB pad net assignments."""
from pathlib import Path
import xml.etree.ElementTree as ET
import pcbnew, sys
root=Path(__file__).resolve().parents[1]
folder=root/('hardware/v05' if '--v05' in sys.argv else 'hardware/v04' if '--v04' in sys.argv else 'hardware/v03' if '--v03' in sys.argv else 'hardware/gnss' if '--gnss' in sys.argv else 'hardware')
stem='rehber-v05' if '--v05' in sys.argv else 'rehber-v04' if '--v04' in sys.argv else 'rehber-v03' if '--v03' in sys.argv else 'rehber'
board=pcbnew.LoadBoard(str(folder/(stem+'.kicad_pcb')))
actual={}
for fp in board.GetFootprints():
 for pad in fp.Pads():
  if pad.GetNumber():actual[(fp.GetReference(),pad.GetNumber())]=pad.GetNetname().lstrip('/')
expected={}
for net in ET.parse(folder/(stem+'.net.xml')).findall('.//nets/net'):
 name=net.get('name').lstrip('/')
 for node in net.findall('node'):
  key=(node.get('ref'),node.get('pin'))
  if not key[0].startswith('#'):
   expected[key]='' if name.startswith('unconnected-') else name
mismatch=[(k,v,actual.get(k,'MISSING')) for k,v in expected.items() if actual.get(k)!=v]
assert not mismatch,mismatch
assert not [k for k in actual if k not in expected], 'PCB-only electrical pads'
print(f'PASS: schematic ↔ PCB, {len(expected)} pin assignments match')
