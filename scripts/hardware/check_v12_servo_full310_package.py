import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import hashlib,json,zipfile
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'servo-full310'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();read=lambda p:json.loads(p.read_text());v=read(O/'validation.json');files=set()
for name in v['prior_manifest_names']+['servo-full310']:
    f=B/name/'validation.json';files.add(f)
    for rel,h in read(f)['source_sha256'].items():assert sha(R/rel)==h,rel;files.add(R/rel)
files|={R/n for n in ['README.md','docs/versions/V11.md','release/v10/completion-audit.json']}
archives=[]
for name in ['rehber-v0.11-47x41x9p85-yerlesim.zip','rehber-v0.10-47x41x10p7-yerlesim.zip']:
    p=R/'release'/name
    with zipfile.ZipFile(p)as z:
        assert z.testzip()is None and len(z.namelist())==len(set(z.namelist()))
        for f in files:assert z.read(f.relative_to(R).as_posix())==f.read_bytes(),f
        assert not any(a.endswith(('/ConfigPrivate.h','/.env'))for a in z.namelist())
    archives.append(dict(name=name,sha256=sha(p),byte_identical_evidence_files=len(files)))
    print(name,'PASS',len(files),'evidencefiles',flush=True)
p=R/'release/rehber-servo-310-sigma-inceleme.zip'
with zipfile.ZipFile(p)as z:
    assert z.testzip()is None and len(z.namelist())==len(set(z.namelist()))
    for rel in z.namelist():assert z.read(rel)==(R/rel).read_bytes(),rel
    assert 'hardware/v10/research/servo-camera-circuit/full-candidate/rehber-v12-servo.kicad_pro'in z.namelist()
    count=len(z.namelist())
(O/'package-check.json').write_text(json.dumps(dict(status='PASS',archives=archives,focused_package_sha256=sha(p),focused_package_files=count,native_parts=310,native_board_modified=False,current_model_necessarily_infeasible=True,alternative_selected=False,full_fit=False,physical_test=False,goal_complete=False),indent=2)+'\n')
print('Focused310fit review PASS',count,'files;product incomplete.',flush=True)
