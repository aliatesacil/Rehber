#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Correct a mismatched speaker datasheet/rating without changing the circuit.

Historical placement inputs are immutable; make one coherent native review
project from the latest 241-part native board. This is not a new fit result.
"""
from pathlib import Path
import copy
import csv
import hashlib
import json
import os
import re
import shutil
from kicad_sexpr import parse, emit, children

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'hardware/v10/research/lte-inductor-2520'
OUT = ROOT / 'hardware/v10/research/speaker-metadata-corrected'
OUT.mkdir(exist_ok=True)
(OUT / 'reports').mkdir(exist_ok=True)
URL = 'https://api.puiaudio.com/file/3227349b-f609-45d7-8701-506dd10fd557.pdf'
NOTE = ('8ohm +/-15%; rated input 0.3W, maximum input 0.5W; nominal mass 0.8g. '
        'BOTH terminals driven; neither is ground. No paste. Provisional contacts: '
        'acoustic cavity, spring preload, body/contact datum and polarity orientation '
        'remain unqualified. Published IPX8 does not qualify this enclosure.')
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()

rows = json.loads((SOURCE / 'design.json').read_text())
speaker = next(row for row in rows if row['ref'] == 'LS401')
old = copy.deepcopy(speaker)
assert speaker['value'] == 'AS01208MS-SC12-WP-R'
assert speaker['footprint'] == 'RehberSpeaker:PUI_AS01208MS_SC12_REVIEW'
assert 'sameskydevices' in speaker['source'] and '.8W' in speaker['note']
speaker.update(source=URL, note=NOTE)
(OUT / 'design.json').write_text(json.dumps(rows, indent=2) + '\n')
with (OUT / 'bom.csv').open('w', newline='') as handle:
    writer = csv.DictWriter(handle, fieldnames=['ref','value','footprint','source','note'])
    writer.writeheader()
    writer.writerows({key: row.get(key, '') for key in writer.fieldnames} for row in rows)

changed = []
for source in sorted(SOURCE.glob('*.kicad_sch')):
    tree = parse(source.read_text())
    dirty = False
    for symbol in children(tree, 'symbol'):
        props = {p[1]: p for p in children(symbol, 'property')}
        if props.get('Reference', [None,None,''])[2] == 'LS401':
            props['Datasheet'][2] = URL
            for name, value in [('Rated input', '0.3 W'), ('Maximum input', '0.5 W'),
                                ('Nominal mass', '0.8 g'), ('Qualification', 'Unqualified assembly')]:
                field = copy.deepcopy(props['Datasheet'])
                field[1], field[2] = name, value
                symbol.append(field)
            changed.append(source.name)
            dirty = True
    (OUT / source.name).write_text(emit(tree) + '\n' if dirty else source.read_text())
assert changed == ['audio_speech.kicad_sch']

# Preserve native PCB syntax too: the existing emitter is schematic-specific
# and quotes PCB enum tokens. Replace only two strings in the delimited block.
text = (SOURCE / 'rehber-pico1.kicad_pcb').read_text()
start = text.index('\t(footprint "RehberSpeaker:PUI_AS01208MS_SC12_REVIEW"')
end = text.index('\n\t)\n', start) + len('\n\t)')
block = text[start:end]
assert '(property "Reference" "LS401"' in block
for key, value in [('Datasheet', URL), ('Description', NOTE)]:
    token = '(property "' + key + '" ""'
    assert block.count(token) == 1
    block = block.replace(token, '(property "' + key + '" ' + json.dumps(value))
(OUT / 'rehber-pico1.kicad_pcb').write_text(text[:start] + block + text[end:])
shutil.copyfile(SOURCE / 'rehber-pico1.kicad_pro', OUT / 'rehber-pico1.kicad_pro')
for name in ['fp-lib-table', 'sym-lib-table']:
    text = (SOURCE / name).read_text()
    for uri in re.findall(r'\(uri "([^"]+)"\)', text):
        if '${KIPRJMOD}' in uri:
            target = Path(uri.replace('${KIPRJMOD}', str(SOURCE))).resolve()
            assert target.exists(), target
            text = text.replace(uri, '${KIPRJMOD}/' + os.path.relpath(target, OUT))
    (OUT / name).write_text(text)

source = dict(date='2026-10-06', part=speaker['value'], url=URL,
              PDF_sha256='fc67015ed854dd2f9531b9404644244627944cec8dbb0edcf8b06b241bcfe431',
              revision='B, 2022-10-17', rating_page=1, visually_reviewed_rating_page=True,
              rated_input_W=.3, maximum_input_W=.5, nominal_mass_g=.8,
              impedance_ohm=8, impedance_tolerance_percent=15,
              physical_test=False, assembly_qualified=False)
(OUT / 'source.json').write_text(json.dumps(source, indent=2) + '\n')
inputs = list(SOURCE.glob('*.kicad_sch')) + [SOURCE / n for n in
          ['design.json','bom.csv','rehber-pico1.kicad_pcb','rehber-pico1.kicad_pro','fp-lib-table','sym-lib-table']]
inputs += [Path(__file__), ROOT / 'hardware/v10/research/compact-speaker/screen.json',
           ROOT / 'firmware/esp32/RehberV10/AudioBoardProfile.h', ROOT / 'firmware/esp32/RehberV10/AudioSpeech.h']
manifest = dict(scope='Speaker metadata correction only; same native staged board, no new placement',
                corrected_ref='LS401', previous_metadata=old,
                source_sha256={str(f.relative_to(ROOT)): sha(f) for f in inputs},
                full_fit_proven=False, physical_test=False, firmware_changed=False,
                required_firmware_folder='release/firmware/pico1-wlp-ov3660-experimental',
                current_full_model='hardware/v10/research/charger-flexible-bootstrap/whole-board-cp/problem.json',
                current_full_hint='hardware/v10/research/charger-flexible-bootstrap/whole-board-cp/joint-hint.json',
                full_hint_applied=False, documented_full_model_overlap_count=65)
(OUT / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
print('LS401 source/rating/mass corrected in separate native review project. No geometry or firmware change.')
