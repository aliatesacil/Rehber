#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Read KiCad-exported core netlist; prove only the five-part supply subcircuit."""
from pathlib import Path
import json,hashlib,re,xml.etree.ElementTree as ET
root=Path(__file__).resolve().parents[2];out=root/'hardware/v10/research/ov3660-profile'
d=ET.parse(out/'core.net.xml').getroot()
parts={c.attrib['ref']:(c.findtext('value'),c.findtext('footprint')) for c in d.findall('components/comp')}
expected={r['ref']:r for r in json.loads((out/'core-design.json').read_text())}
assert set(parts)==set(expected)=={'U703','C707','C708','C709','R701'}
actual={}
for net in d.findall('nets/net'):
    for node in net.findall('node'):actual[(node.attrib['ref'],node.attrib['pin'])]=net.attrib['name']
assert actual=={(ref,pin):net for ref,r in expected.items() for pin,net in r['pins'].items()}
for ref,r in expected.items():assert parts[ref]==(r['value'],r['footprint'])
assert parts['U703'][0]=='TPS7A2015PDQNR'
for filename in ['fp-lib-table','sym-lib-table']:
    for uri in re.findall(r'\(uri "([^"]+)"\)',(out/filename).read_text()):
        assert Path(uri.replace('${KIPRJMOD}',str(out))).resolve().exists(),uri
source=root/'hardware/v10/electrical/rehber-v10-electrical.kicad_pcb'
assert hashlib.sha256(source.read_bytes()).hexdigest()=='fdd5f4afc81329ca4d9bbb750a959f8e02075012c02f7e700ddc1b595535e3fe'
r=dict(scope='Five-part 1.5V supply schematic only; not complete camera or full-board replacement',
    components=5,pin_net_matches=len(actual),core_LDO='TPS7A2015PDQNR',nominal_core_mV=1500,
    active_electrical_board_unchanged=True,library_paths_resolve=True,physical_test=False,
    effective_capacitance_qualified=False,ramps_or_discharge_measured=False,complete_camera=False,
    sha256={str(f.relative_to(root)):hashlib.sha256(f.read_bytes()).hexdigest() for f in [out/'ov3660-core.kicad_sch',out/'core.net.xml',source]})
(out/'reports/core-check.json').write_text(json.dumps(r,indent=2)+'\n');print('5parts/13pins: exported KiCad netlist PASS; active PCB unchanged')
