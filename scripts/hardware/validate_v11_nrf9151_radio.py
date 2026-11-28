#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze review evidence and check historical references were preserved."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/nrf9151-radio'
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
j=json.loads((O/'reports/check.json').read_text())
assert j['components']==72 and j['matched_pin_nets']==238
assert j['erc_violations']==j['geometric_drc_violations']==j['tracks']==0
assert j['unconnected_items']==190
assert not j['whole_board_fit'] and not j['physical_test']
for folder in ['resistor-array-candidate','nrf9151-core','nrf9151-sequenced']:
    old=json.loads((R/'hardware/v10/research'/folder/'validation.json').read_text())
    for rel,h in old['source_sha256'].items():assert sha(R/rel)==h,rel
for rel,h in json.loads((O/'build.json').read_text())['input_sha256'].items():assert sha(R/rel)==h,rel
files=[f for f in O.rglob('*') if f.is_file() and f.name!='validation.json' and f.suffix!='.kicad_prl']
files += [R/'scripts'/_script_path((''+n+'_v11_nrf9151_radio.py')) for n in ['build','check','preview','validate']]
j['source_sha256']={str(f.relative_to(R)):sha(f) for f in sorted(files)}
(O/'validation.json').write_text(json.dumps(j,indent=2,ensure_ascii=False)+'\n')
print('Validated RF/eSIM review:',len(files),'evidence files; historical core/sequencer/full-board preserved.')
