#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Check new evidence and preserve previous full-board/core artifacts."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/nrf9151-sequenced'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
counts={}
for group in ['resistor-array-candidate','nrf9151-core']:
    old=json.loads((R/'hardware/v10/research'/group/'validation.json').read_text())
    for rel,v in old['source_sha256'].items():assert sha(R/rel)==v,rel
    counts[group]=len(old['source_sha256'])
report=json.loads((O/'reports/check.json').read_text())
assert report['components']==40 and report['matched_pin_nets']==150
assert report['erc_violations']==report['geometric_drc_violations']==0
assert report['unconnected_items']==114 and report['tracks']==0
test=json.loads((O/'reports/firmware-test.json').read_text())
for rel,v in test['source_sha256'].items():assert sha(R/rel)==v
assert test['scenarios']==112 and test['passed'] and not test['physical_test']
files=[f for f in O.rglob('*') if f.is_file() and f.name!='validation.json' and f.suffix!='.kicad_prl']
files += [R/'scripts'/_script_path(name) for name in ['build_v11_nrf9151_sequenced.py','check_v11_nrf9151_sequenced.py','preview_v11_nrf9151_sequenced.py','validate_v11_nrf9151_sequenced.py']]
files += [R/'firmware/esp32/RehberV11/NrfPowerSequence.h',R/'tests/nrf/nrf_power_sequence_test.cpp']
result=dict(report,previous_hashes_verified=counts,firmware_host_scenarios=112,
    firmware_application_integrated=False,old_firmware_android_changed=False,
    source_sha256={str(f.relative_to(R)):sha(f) for f in sorted(files)})
(O/'validation.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
print('Verified new sequenced reference and preserved source hashes:',counts)
