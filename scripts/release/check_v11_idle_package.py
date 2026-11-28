#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Byte-check cellular sources/build/evidence and all prior CAD in both archives."""
from pathlib import Path
import hashlib,json,zipfile
import pcbnew as p
from kicad_sexpr import parse,children,child
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'nrf9151-idle'
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
files=set()
for name in ['resistor-array-candidate','nrf9151-core','nrf9151-sequenced','nrf9151-radio','nrf9151-mainboard','nrf9151-placement','nrf9151-placement-refinement','molex-camera-candidate','nrf9151-host-firmware','nrf9151-application','nrf9151-navigation','nrf9151-peripherals','nrf9151-cellular','nrf9151-read','nrf9151-idle']:
    manifest=B/name/'validation.json';files.add(manifest)
    for rel,h in read(manifest)['source_sha256'].items():assert sha(R/rel)==h,rel;files.add(R/rel)
footprints=set()
for board in [B/'molex-camera-candidate/rehber-molex-camera.kicad_pcb',B/'nrf9151-mainboard/rehber-nrf9151-mainboard.kicad_pcb']:
    libs={child(t,'name')[1]:Path(child(t,'uri')[1].replace('${KIPRJMOD}',str(board.parent))).resolve() for t in children(parse((board.parent/'fp-lib-table').read_text()),'lib')}
    for f in p.LoadBoard(str(board)).GetFootprints():
        fid=f.GetFPID();path=libs[str(fid.GetLibNickname())]/(str(fid.GetLibItemName())+'.kicad_mod')
        assert path.is_file();footprints.add(path);files.add(path)
files.update(R/f for f in ['README.md','docs/versions/V11.md','release/v10/completion-audit.json'])
result=dict(status='PASS',archives=[],idle_CPU_scaling_present=True,light_sleep=False,new_native_Nordic_cellular_present=True,ESP32_compile_object_present=True,ESP32_cellular_application_integrated=True,
    full_fit_proven=False,complete_firmware=False,physical_test=False)
for name in ['rehber-v0.11-47x41x9p85-yerlesim.zip','rehber-v0.10-47x41x10p7-yerlesim.zip']:
    archive=R/'release'/name
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for f in files:assert z.read(f.relative_to(R).as_posix())==f.read_bytes(),f
        assert not any(n.endswith('/ConfigPrivate.h') or n.endswith('/.env') for n in z.namelist())
    result['archives'].append(dict(archive=str(archive.relative_to(R)),bytes=archive.stat().st_size,sha256=sha(archive),
        byte_identical_evidence_files=len(files),used_footprint_libraries=len(footprints)))
(R/'release/v11-idle-package-check.json').write_text(json.dumps(result,indent=2)+'\n')
print('Both archives PASS:',len(files),'byte-identical evidence files;',len(footprints),'footprint libraries; integrated ESP32 idle CPU scaling/READ app and paired Nordic cellular image included; no hardware test claim.')
