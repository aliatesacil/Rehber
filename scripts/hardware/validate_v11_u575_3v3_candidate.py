#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze the full replacement candidate, checking every earlier evidence hash."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-3v3-candidate'
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
previous=read(B/'stm32u575-io-domain/validation.json');names=previous['prior_manifest_names']+['stm32u575-io-domain'];prior={}
for name in names:
 for rel,h in read(B/name/'validation.json')['source_sha256'].items():
  if rel in prior:assert prior[rel]==h,rel
  prior[rel]=h
for rel,h in prior.items():assert sha(R/rel)==h,rel
n=read(O/'candidate-check.json')
assert (n['physical_parts'],n['connected_pin_nets'],n['ERC'],n['DRC'],n['unconnected'])==(248,799,0,262,499)
assert (n['preserved_other_geometry_parts'],n['unchanged_other_geometry_values_and_pin_nets'],n['preserved_checked_poses'],n['still_staged_parts'])==(231,228,86,162)
assert n['camera_translation_parts_removed']==0 and n['UART_translators_and_OEs_preserved'] and n['camera_three_regulators_preserved']
assert len(n['negative_graph_probes_rejected'])==4 and not n['full_fit_proven'] and not n['ARM_firmware_ported'] and not n['goal_complete']
inputs=set()
for f in O.rglob('*.json'):
 if f.name=='validation.json':continue
 for rel,h in read(f).get('source_sha256',{}).items():assert sha(R/rel)==h,(f,rel);inputs.add(R/rel)
files=inputs|{p for p in O.rglob('*') if p.is_file() and p.name!='validation.json' and p.suffix not in ['.pyc','.kicad_prl']}
files|={Path(__file__),R/'scripts/hardware/check_v11_u575_3v3_package.py'}|{B/name/'validation.json' for name in names}
record=dict(n,status='CONDITIONAL_FULL248_U575_3V3_CANDIDATE_VALIDATED',prior_manifest_names=names,prior_unique_hashed_files_preserved=len(prior),
 old238_candidate_and_ESP32_Nordic_Android_binaries_preserved=True,original_hardware_modified=False,
 source_sha256={str(f.relative_to(R)):sha(f) for f in sorted(files)})
(O/'validation.json').write_text(json.dumps(record,indent=2)+'\n')
print(len(prior),'prior hashes unchanged;',len(files),'evidence files frozen; full248/ERC0/DRC262/open499; fit/ARM/physical qualification incomplete.')
