#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Audit the metadata correction against independent native/netlist readbacks."""
from pathlib import Path
import copy
import csv
import hashlib
import json
import xml.etree.ElementTree as ET
import pcbnew as p
from kicad_sexpr import parse, children

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'hardware/v10/research/lte-inductor-2520'
OUT = ROOT / 'hardware/v10/research/speaker-metadata-corrected'
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
url = json.loads((OUT / 'source.json').read_text())['url']
manifest = json.loads((OUT / 'manifest.json').read_text())
for name, digest in manifest['source_sha256'].items():
    assert sha(ROOT / name) == digest, name

old = json.loads((SOURCE / 'design.json').read_text())
new = json.loads((OUT / 'design.json').read_text())
assert len(old) == len(new) == 241
for a, b in zip(old, new):
    if a['ref'] == 'LS401':
        assert {k:v for k,v in a.items() if k not in ('note','source')} == {k:v for k,v in b.items() if k not in ('note','source')}
        assert b['source'] == url and '0.3W' in b['note'] and '0.8g' in b['note']
    else:
        assert a == b, a['ref']
with (OUT / 'bom.csv').open() as handle:
    bom = list(csv.DictReader(handle))
assert len(bom) == 241
for row, item in zip(new, bom):
    assert item == {k:row.get(k,'') for k in item}, row['ref']

before, after = [parse((folder / 'rehber-pico1.kicad_pcb').read_text()) for folder in (SOURCE, OUT)]
normal = copy.deepcopy(after)
oldfoot = {next(v[2] for v in children(f,'property') if v[1]=='Reference'):f for f in children(before,'footprint')}
for f in children(normal,'footprint'):
    props = {v[1]:v for v in children(f,'property')}
    if props['Reference'][2] == 'LS401':
        originals = {v[1]:v for v in children(oldfoot['LS401'],'property')}
        assert props['Datasheet'][2] == url
        for key in ['Datasheet','Description']:
            props[key][2] = originals[key][2]
assert before == normal, 'Unexpected native board geometry/electrical change'
for path in SOURCE.glob('*.kicad_sch'):
    a = parse(path.read_text()); b = parse((OUT / path.name).read_text())
    if path.name == 'audio_speech.kicad_sch':
        for symbol in children(b,'symbol'):
            props = {v[1]:v for v in children(symbol,'property')}
            if props['Reference'][2] != 'LS401':
                continue
            assert props['Datasheet'][2] == url
            assert props['Rated input'][2] == '0.3 W'
            for key in ['Rated input','Maximum input','Nominal mass','Qualification']:
                symbol.remove(props[key])
            props['Datasheet'][2] = manifest['previous_metadata']['source']
    assert a == b, path.name

board = p.LoadBoard(str(OUT / 'rehber-pico1.kicad_pcb'))
fps = {f.GetReference():f for f in board.GetFootprints()}
rows = {v['ref']:v for v in new}
assert set(fps) == set(rows) and len(board.GetTracks()) == 0
want = {(ref,pin):net for ref,row in rows.items() for pin,net in row['pins'].items() if net is not None}
got = {(ref,pad.GetNumber()):pad.GetNetname() for ref,f in fps.items() for pad in f.Pads()
       if pad.GetNumber() and rows[ref]['pins'][pad.GetNumber()] is not None}
assert got == want and len(got) == 779
xml = ET.parse(OUT / 'candidate.net.xml').getroot()
comps = {v.attrib['ref']:v for v in xml.findall('components/comp')}
assert set(comps) == set(rows)
for ref,row in rows.items():
    assert comps[ref].findtext('value') == row['value']
    assert comps[ref].findtext('footprint') == row['footprint']
assert comps['LS401'].findtext('datasheet') == url
got = {}
for net in xml.findall('nets/net'):
    for node in net.findall('node'):
        ref,pin = node.attrib['ref'],node.attrib['pin']
        if ref in rows and rows[ref]['pins'][pin] is not None:
            got[ref,pin] = net.attrib['name']
assert got == want
erc = json.loads((OUT / 'reports/erc.json').read_text())
assert not [v for sheet in erc['sheets'] for v in sheet['violations']]
files = [Path(__file__),OUT/'design.json',OUT/'bom.csv',OUT/'rehber-pico1.kicad_pcb',
         OUT/'audio_speech.kicad_sch',OUT/'candidate.net.xml',OUT/'reports/erc.json',OUT/'source.json',OUT/'manifest.json']
report = dict(components=241, pin_net_matches=779, native_footprints_with_unchanged_geometry=241,
              schematic_connections_unchanged=True, ERC_violations=0, changed_ref='LS401',
              corrected_metadata_in=['design.json','bom.csv','audio_speech.kicad_sch','rehber-pico1.kicad_pcb','candidate.net.xml'],
              tracks=0, full_fit_proven=False, firmware_changed=False, physical_test=False,
              source_sha256={str(f.relative_to(ROOT)):sha(f) for f in files})
(OUT/'reports/check.json').write_text(json.dumps(report,indent=2)+'\n')
print('241 native geometries, 779 pin-nets, BOM/schema/source agreement, ERC0 PASS. Placement remains incomplete.')
