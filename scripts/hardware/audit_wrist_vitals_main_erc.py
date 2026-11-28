import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Run native ERC on the merged schematic and report actual findings."""
from pathlib import Path
import os,json,subprocess,collections,hashlib
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/wrist-vitals/main-schematic'
env={**os.environ,'LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu','XDG_CONFIG_HOME':'/tmp/rehber-health-main-config','XDG_CACHE_HOME':'/tmp/rehber-health-main-cache','XDG_DATA_HOME':'/tmp/rehber-health-main-data'}
x=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli','sch','erc','--format','json','-o',str(O/'erc.json'),str(O/'rehber-v13-health.kicad_sch')],env=env,capture_output=True,text=True);(O/'erc.log').write_text(x.stdout+x.stderr);assert x.returncode==0,x.stderr
r=json.loads((O/'erc.json').read_text());v=[v for s in r['sheets']for v in s.get('violations',[])];counts=collections.Counter(v.get('severity')for v in v)
files=[Path(__file__),O/'erc.json',O/'sym-lib-table',*O.glob('*.kicad_sch'),*O.glob('*.kicad_sym')]
summary=dict(status='ERC_CLEAN'if not v else'ERC_FINDINGS_REMAIN',total=len(v),severity_counts=dict(counts),type_counts=dict(collections.Counter(v.get('type')for v in v)),PCB_updated=False,health_footprints_assigned=False,source_pin_tables_visually_verified=False,physical_qualification=False,goal_complete=False,source_sha256={str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest()for p in files})
(O/'erc-summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps({k:summary[k]for k in ['status','total','severity_counts','type_counts']}))
