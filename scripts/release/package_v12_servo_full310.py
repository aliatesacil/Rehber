import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import hashlib,json,shutil,zipfile
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/servo-full310'
v=json.loads((O/'validation.json').read_text())
files={R/n for n in v['source_sha256']}|{O/'validation.json'}
mutable={'README.md','docs/versions/V11.md','release/v10/completion-audit.json'}
for rel,h in v['source_sha256'].items():assert hashlib.sha256((R/rel).read_bytes()).hexdigest()==h,rel
for ver,name in [('v11','rehber-v0.11-47x41x9p85-yerlesim.zip'),('v10','rehber-v0.10-47x41x10p7-yerlesim.zip')]:
    dest=R/'release'/name;temp=Path('/tmp')/(name+'.full310.tmp');shutil.copyfile(dest,temp)
    with zipfile.ZipFile(temp,'a',zipfile.ZIP_DEFLATED)as z:
        assert len(z.namelist())==len(set(z.namelist()))
        z.filelist=[a for a in z.filelist if a.filename not in mutable]
        for a in mutable:z.NameToInfo.pop(a,None)
        for f in sorted(files|{R/n for n in mutable}):
            rel=f.relative_to(R).as_posix()
            assert not any(q in ['.env','.git','ConfigPrivate.h','local.properties']for q in f.relative_to(R).parts)
            if rel in z.NameToInfo:assert z.read(rel)==f.read_bytes(),rel
            else:z.write(f,rel)
    with zipfile.ZipFile(temp)as z:
        assert len(z.namelist())==len(set(z.namelist()))
        for f in files|{R/n for n in mutable}:assert z.read(f.relative_to(R).as_posix())==f.read_bytes(),f
    shutil.copyfile(temp,dest);temp.unlink()
    (R/'release'/(ver+'-SHA256SUMS')).write_text(hashlib.sha256(dest.read_bytes()).hexdigest()+'  '+name+'\n')
    print(name,'complete310fit-audit appended;nativeboard unchanged,product incomplete.',flush=True)
# Focused review includes a locally resolvable native KiCad project and the
# complete current stage. Whole historical/software evidence remains in full ZIPs.
native=R/'hardware/v10/research/servo-camera-circuit/full-candidate'
focused={f for f in files if f.is_relative_to(O)or f.is_relative_to(R/'scripts')}
focused|={f for f in native.rglob('*')if f.is_file()}
focused|={R/'hardware/v10/research/servo-camera-circuit/circuit-spec.json'}
dest=R/'release/rehber-servo-310-sigma-inceleme.zip'
with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED)as z:
    for f in sorted(focused):z.write(f,f.relative_to(R).as_posix())
print('Focused310fit review written with existing native KiCad files;unselectedstudy notapplied.',flush=True)
