#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Record artifact provenance and verify that the original full candidate stayed intact."""
from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/nrf9151-core'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
report=json.loads((O/'reports/check.json').read_text())
original=json.loads((R/'hardware/v10/research/resistor-array-candidate/validation.json').read_text())
for rel,value in original['source_sha256'].items():assert sha(R/rel)==value,rel
sources=json.loads((O/'sources/provenance.json').read_text())
for rel,value in sources['input_sha256'].items():assert sha(R/rel)==value,rel
assert report['components']==11 and report['matched_connected_pin_nets']==68
assert report['erc_violations']==14 and report['core_unconnected_items']==48
assert report['core_drc_geometric_violations']==report['pad_fixture_drc_violations']==0
assert report['unique_copper_terminals']==report['independent_paste_apertures']==113
assert not report['full_fit_proven'] and not report['physical_test']
files=[f for f in O.rglob('*') if f.is_file() and f.name!='validation.json' and f.suffix!='.kicad_prl']
files += [R/'scripts'/_script_path(n) for n in ['build_v11_nrf9151_core.py','check_v11_nrf9151_core.py','preview_v11_nrf9151_core.py','validate_v11_nrf9151_core.py']]
result=dict(report,original_full_candidate_hashes_verified=len(original['source_sha256']),
    original_components=231,original_connected_pin_nets=771,original_seed_overlaps=65,
    source_inputs_verified=len(sources['input_sha256']),firmware_android_changed=False,
    network_evidence='Turkcell2025annualreport: LTE-Mservice available onrequest; actualline/profile/IMEI not qualified',
    source_sha256={str(f.relative_to(R)):sha(f) for f in sorted(files)})
(O/'validation.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
print('New core artifacts and',result['original_full_candidate_hashes_verified'],'unchanged full-candidate sources verified.')
