import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Derive a routing candidate from immutable v43 placement; preserve 17 footprints."""
from pathlib import Path
import json,shutil,hashlib
R=Path(__file__).resolve().parents[2];P=R/'hardware/v10/research/merged-sim-power-placement';O=R/'hardware/v10/research/merged-sim-power-routing';D=O/'card'
assert not(O/'review-manifest.json').exists();D.mkdir(parents=True,exist_ok=True)
old='rehber-merged-sim-power-placement';new='rehber-merged-sim-power-routing';sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
m=json.loads((P/'review-manifest.json').read_text());assert all(sha(R/f)==h for f,h in m['files'].items())
copied=[]
for f in (P/'card').iterdir():
 if f.is_dir():shutil.copytree(f,D/f.name,dirs_exist_ok=True);continue
 if f.suffix not in ['.kicad_sch','.kicad_pro','.kicad_sym']and f.name not in ['fp-lib-table','sym-lib-table']:continue
 if f.stem in ['fanout-geometry','unrouted']:continue
 g=D/f.name.replace(old,new);g.write_text(f.read_text().replace(old,new));copied.append(f)
for filename in ['unrouted.kicad_pcb',new+'.kicad_pcb']:shutil.copyfile(P/'card/unrouted.kicad_pcb',D/filename)
copied.append(P/'card/unrouted.kicad_pcb')
(O/'build-check.json').write_text(json.dumps({'status':'DERIVED_ROUTING_CANDIDATE_SAME_17_REF_PHYSICAL_PLACEMENT','parent':str(P.relative_to(R)),'source_sha256':{str(f.relative_to(R)):sha(f)for f in [Path(__file__),P/'review-manifest.json',*copied]},'same_source_unrouted_bytes':sha(P/'card/unrouted.kicad_pcb')==sha(D/'unrouted.kicad_pcb'),'host_migrated':False,'physical_test':False,'goal_complete':False},indent=2)+'\n')
print(D)
