#!/usr/bin/env python3
"""Preserve packagers and include the native target source in both snapshots."""
from pathlib import Path
import hashlib,subprocess,sys,zipfile
R=Path(__file__).resolve().parents[1]
subprocess.run([sys.executable,str(R/'scripts/package_v11_compact_io_firmware.py')],check=True)
for v,name in [('v11','rehber-v0.11-47x41x9p85-yerlesim.zip'),('v10','rehber-v0.10-47x41x10p7-yerlesim.zip')]:
    p=R/'release'/name
    with zipfile.ZipFile(p,'a',zipfile.ZIP_DEFLATED) as z:
        for f in sorted((R/'firmware/esp32/RehberV11CompactTarget').iterdir()):
            assert f.suffix in ['.h','.ino','.cpp','.csv'],f
            rel=f.relative_to(R).as_posix();assert rel not in z.namelist(),rel;z.write(f,rel)
    (R/'release'/(v+'-SHA256SUMS')).write_text(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+name+'\n')
    print(name,'native target source and separate binaries included')
