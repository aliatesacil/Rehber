#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Preserve packagers and include the native target source in both snapshots."""
from pathlib import Path
import hashlib,subprocess,sys,zipfile
R=Path(__file__).resolve().parents[2]
subprocess.run([sys.executable,str(R/'scripts/package_v11_compact_io_firmware.py')],check=True)
for v,name in [('v11','rehber-v0.11-47x41x9p85-yerlesim.zip'),('v10','rehber-v0.10-47x41x10p7-yerlesim.zip')]:
    p=R/'release'/name
    with zipfile.ZipFile(p,'a',zipfile.ZIP_DEFLATED) as z:
        for f in sorted((R/'firmware/esp32/RehberV11CompactTarget').iterdir()):
            assert f.suffix in ['.h','.ino','.cpp','.csv'],f
            rel=f.relative_to(R).as_posix();assert rel not in z.namelist(),rel;z.write(f,rel)
    (R/'release'/(v+'-SHA256SUMS')).write_text(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+name+'\n')
    print(name,'native target source and separate binaries included')
