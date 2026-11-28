import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Derive a writable host from frozen v45 without copying its stale native results."""
from pathlib import Path
import shutil,json
from power_host_native_utils import sha
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/merged-power-host';O=R/'hardware/v10/research/power-host-routing';H=O/'host';assert not(O/'review-manifest.json').exists();H.mkdir(parents=True,exist_ok=True);old='rehber-v45-power-host';name='rehber-v46-power-host';m=json.loads((S/'review-manifest.json').read_text());assert all(sha(R/f)==h for f,h in m['files'].items());files=[]
for f in (S/'host').iterdir():
 if f.name.startswith('source-refilled'):continue
 if f.is_dir()and(f.name.endswith('.pretty')or f.name=='project-libraries'):shutil.copytree(f,H/f.name,dirs_exist_ok=True);files.extend(q for q in f.rglob('*')if q.is_file())
 elif f.suffix in ['.kicad_sch','.kicad_sym']or f.name in ['fp-lib-table','sym-lib-table',old+'.kicad_pro',old+'.kicad_dru']:(H/f.name.replace(old,name)).write_text(f.read_text().replace(old,name));files.append(f)
shutil.copyfile(S/'host'/(old+'.kicad_pcb'),H/(name+'.kicad_pcb'));files.append(S/'host'/(old+'.kicad_pcb'))
(O/'build-check.json').write_text(json.dumps({'status':'DERIVED_FROM_FROZEN_V45_HOST_284_REFS_704_COPPER','source_sha256':{str(f.relative_to(R)):sha(f)for f in [Path(__file__),R/'scripts/common/power_host_native_utils.py',S/'review-manifest.json',*files]},'source_native_results_NOT_reused_as_new_results':True,'physical_test':False,'goal_complete':False},indent=2)+'\n');print(H)
