#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Check both release archives against the exact placement/control evidence."""
from pathlib import Path
import hashlib,json,zipfile
import pcbnew as p
from kicad_sexpr import parse,children,child
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/nrf9151-placement'
read=lambda f:json.loads(f.read_text())
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
files=set()
for folder in [O,O.parent/'nrf9151-mainboard']:
    manifest=folder/'validation.json';files.add(manifest)
    for rel,h in read(manifest)['source_sha256'].items():
        assert sha(R/rel)==h,rel
        files.add(R/rel)
board=O/'relocated-stop/rehber-nrf-controls-review.kicad_pcb'
libs={child(t,'name')[1]:Path(child(t,'uri')[1].replace('${KIPRJMOD}',str(board.parent))).resolve()
      for t in children(parse((board.parent/'fp-lib-table').read_text()),'lib')}
footprints=set()
for f in p.LoadBoard(str(board)).GetFootprints():
    name=f.GetFPID();path=libs[str(name.GetLibNickname())]/(str(name.GetLibItemName())+'.kicad_mod')
    assert path.is_file(),path
    footprints.add(path);files.add(path)
files.update(R/f for f in ['README.md','docs/versions/V11.md','release/v10/completion-audit.json'])
result=dict(candidate=str(O.relative_to(R)),status='PASS',archives=[],keep_hardware_tree=True,
    standalone_candidate_folder_sufficient=False,production_ready=False,whole_board_fit=False)
for name in ['rehber-v0.11-47x41x9p85-yerlesim.zip','rehber-v0.10-47x41x10p7-yerlesim.zip']:
    path=R/'release'/name
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None
        for f in sorted(files):
            rel=f.relative_to(R).as_posix();assert z.read(rel)==f.read_bytes(),rel
        assert not any(n.endswith('/ConfigPrivate.h') or n.endswith('/.env') for n in z.namelist())
    result['archives'].append(dict(archive=str(path.relative_to(R)),bytes=path.stat().st_size,
        sha256=sha(path),byte_identical_evidence_files=len(files),used_footprint_library_files=len(footprints)))
(R/'release/v11-nrf9151-placement-package-check.json').write_text(json.dumps(result,indent=2)+'\n')
print('Both ZIPs: byte-identical evidence',len(files),'files; native footprint dependencies',len(footprints),'; integrity and secret exclusion PASS.')
