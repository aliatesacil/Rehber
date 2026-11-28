#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Create an explicitly separate five-part external-1.5V core schematic."""
from pathlib import Path
import json,re
root=Path(__file__).resolve().parents[2];src=root/'hardware/v10/electrical'
out=root/'hardware/v10/research/ov3660-profile';out.mkdir(parents=True,exist_ok=True)
s=(src/'camera_power_core.kicad_sch').read_text()
uid=re.search(r'\(uuid ([^)]+)\)',s).group(1)
s=s.replace('TPS7A2013DQNR','TPS7A2015PDQNR')
s=s.replace('REHBER / camera_power_core / DRAFT','OV3660 / External 1.5V core / DRAFT')
s=s.replace('M0031 OV2640:1.8V IO /1.3V core /2.8V analog. Sequence IO->core->analog; shutdown reverse.','OV3660 EXTERNAL core candidate: IO1.8V -> analog2.8V -> core1.5V. Shutdown: core -> analog -> IO.')
s=s.replace('0.10-electrical','0.11-study').replace('(project "rehber-v10-electrical"','(project "ov3660-core"')
s=re.sub(r'\(path "/d49cc39d-1248-5473-bcf3-721d7b93d2b6/819fc09c-fe5f-5921-af9c-ddaf356f0c99"',f'(path "/{uid}"',s)
(out/'ov3660-core.kicad_sch').write_text(s)
rows=[r for r in json.loads((src/'camera-design.json').read_text()) if r['group']=='camera_power_core']
for r in rows:
    if r['ref']=='U703':
        r['value']='TPS7A2015PDQNR'
        r['note']='1.5V external core candidate; P variant active discharge; current,thermal,ramps,module mode and connector still unqualified'
(out/'core-design.json').write_text(json.dumps(rows,indent=2)+'\n')
for filename in ['fp-lib-table','sym-lib-table']:
    (out/filename).write_text((src/filename).read_text().replace('${KIPRJMOD}/','${KIPRJMOD}/../../electrical/'))
(out/'ov3660-core.kicad_pro').write_text(json.dumps({'meta':{'filename':'ov3660-core.kicad_pro','version':1}},indent=2)+'\n')
print('Separate five-part 1.5V core schematic; active schematic and PCB untouched')
