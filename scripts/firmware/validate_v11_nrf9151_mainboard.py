#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Freeze integrated-circuit evidence without turning ERC into a fit claim."""
from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/nrf9151-mainboard'
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
read=lambda f:json.loads(f.read_text())
j=read(O/'reports/check.json');a=read(O/'reports/courtyard-area.json')
assert j['components']==238 and j['matched_pin_nets']==772 and j['matched_copper_pad_nets']==787
assert j['erc_violations']==j['external_driver_contracts']==j['tracks']==0
assert j['unconnected_items']==499 and j['staged_pcb_drc_violations']==185
assert j['actual_cross_block_paths_checked']==17 and j['pin_header_gpio_checks']==11
assert j['retained_native_parts_geometry_checked']==162 and j['camera_audio_haptic_parts_unchanged']==69
assert not j['whole_board_fit'] and not j['physical_test'] and not j['firmware_application_integrated']
assert a['candidate_parts']==238 and abs(a['difference_mm2']+397.357037)<1e-6
assert abs(a['new_sum_mm2']-sum(a['candidate_by_ref_mm2'].values()))<1e-5
for folder in ['resistor-array-candidate','nrf9151-core','nrf9151-sequenced','nrf9151-radio']:
    for rel,h in read(R/'hardware/v10/research'/folder/'validation.json')['source_sha256'].items():
        assert sha(R/rel)==h,rel
for rel,h in read(O/'integration.json')['input_sha256'].items():assert sha(R/rel)==h,rel
for rel,h in read(O/'sources/provenance.json')['inherited_source_sha256'].items():assert sha(R/rel)==h,rel
q=subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-pedantic','-fsyntax-only','-x','c++','-'],
    input='#include "firmware/esp32/RehberV11/NrfBoardPins.h"\n#include "firmware/esp32/RehberV11/NrfPowerSequence.h"\nint main() { return 0; }\n',
    text=True,capture_output=True,cwd=R)
assert q.returncode==0,(q.stdout,q.stderr)
j['host_headers_syntax_check']='g++ C++17 -Wall -Wextra -Werror -pedantic: PASS; not an ESP32/Nordic application build'
files=[f for f in O.rglob('*') if f.is_file() and f.name!='validation.json' and f.suffix!='.kicad_prl']
files += [R/'scripts'/_script_path((n+'_v11_nrf9151_mainboard.py')) for n in ['build','check','preview','validate']]
files += [R/'firmware/esp32/RehberV11/NrfBoardPins.h']
j['source_sha256']={str(f.relative_to(R)):sha(f) for f in sorted(files)}
(O/'validation.json').write_text(json.dumps(j,indent=2,ensure_ascii=False)+'\n')
print('Validated complete circuit candidate:',len(files),'evidence files. Unrouted/staged PCB; full goal remains incomplete.')
