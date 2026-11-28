#!/usr/bin/env python3
"""Use preserved packagers and add the isolated source port to both archives."""
from pathlib import Path
import hashlib, subprocess, sys, zipfile
R=Path(__file__).resolve().parents[1]
for version,name in [('v11','rehber-v0.11-47x41x9p85-yerlesim.zip'),
                     ('v10','rehber-v0.10-47x41x10p7-yerlesim.zip')]:
    subprocess.run([sys.executable,str(R/'scripts'/('package_'+version+'.py'))],check=True)
    p=R/'release'/name
    with zipfile.ZipFile(p,'a',zipfile.ZIP_DEFLATED) as z:
        for f in sorted((R/'firmware/esp32/RehberV11CompactIO').iterdir()):
            assert f.suffix in ['.h','.ino','.cpp','.csv'],f
            rel=f.relative_to(R).as_posix();assert rel not in z.namelist(),rel
            z.write(f,rel)
    (R/'release'/(version+'-SHA256SUMS')).write_text(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+name+'\n')
    print(name,'isolated source added; no new target binary claimed')
