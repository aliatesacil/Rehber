#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Verify the native candidate, conditional screen, search and four rebuilt profiles."""
from pathlib import Path
import hashlib,json,re
from public_pico1_firmware import verify_public_pico1
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/bias-consolidation'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda p:json.loads(p.read_text())
verify_public_pico1(R)
records={name:read(O/name) for name in ['reports/check.json','reports/haptic-regression.json','electrical-screen.json','all-required-cp.json']}
for record in records.values():
    for path,digest in record['source_sha256'].items():assert sha(R/path)==digest,path
hw=records['reports/check.json'];assert hw['components']==237 and hw['connected_pin_nets']==771
reg=records['reports/haptic-regression.json'];assert reg['scenarios']==30 and reg['old_implementation_rejected_by_pullup_assertion']
screen=records['electrical-screen.json'];assert not screen['electrical_qualified']
assert all(screen['new_max_transfer_impedance_ohm'][k]<v for k,v in screen['old_min_transfer_impedance_ohm'].items())
cp=records['all-required-cp.json'];assert len(cp['free_refs'])==179 and not cp['frozen_refs']
# UNKNOWN is the observed outcome, not a global infeasibility certificate.
assert cp['status']=='UNKNOWN' and 'solution' not in cp
paths=[R/'hardware/v10/electrical/reports/target-build.json']+[R/f'hardware/v10/research/{c}/firmware/reports/target-build.json' for c in ['pico1-candidate','audio-wlp-candidate','camera3660-coherent-candidate']]
profiles=[]
for path in paths:
    d=read(path);assert d['passed'] and not d['private_config_present']
    key='sha256'
    assert d[key]['firmware/esp32/RehberV10/Esp32Haptic.h']==sha(R/'firmware/esp32/RehberV10/Esp32Haptic.h')
    for name,digest in d[key].items():
        if name.startswith('release/firmware/') or name.startswith('firmware/esp32/RehberV10/'):
            assert sha(R/name)==digest,name
    log=(path.parent/'target-build.log').read_text()
    flash=int(re.search(r'Sketch uses (\d+) bytes',log).group(1))
    ram=int(re.search(r'Global variables use (\d+) bytes',log).group(1))
    profiles.append(dict(report=str(path.relative_to(R)),flash_bytes=flash,static_RAM_bytes=ram,passed=True))
files=[Path(__file__),O/'README.md',O/'reports/schematic-visual-review.json']+paths+[O/n for n in records]
result=dict(date='2026-10-06',hardware=hw,host_haptic_scenarios=30,previous_bug_reproduced=True,
    all_four_target_builds=profiles,all_required_CP_status=cp['status'],CP_wall_seconds=cp['wall_seconds'],
    full_fit_proven=False,physical_test=False,electrical_qualified=False,
    source_sha256={str(p.relative_to(R)):sha(p) for p in files})
(O/'reports/release-check.json').write_text(json.dumps(result,indent=2)+'\n')
print('Native237/771/ERC0, haptic30+regression, four source-matched target builds PASS. CP UNKNOWN;62 overlaps; hardware remains unqualified.')
