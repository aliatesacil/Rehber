#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Restore project-local CAD runtimes from cached Debian packages without root.

Run with --download once if cache is absent (network access required). Normal
runs only extract the retained package files into /tmp. SDKs are not installed.
"""
from pathlib import Path
import argparse,hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];cache=R/'.tools/cad-debs';manifest=cache/'packages.json';target=Path('/tmp/rehber-build-tools/kicad');cad=Path('/tmp/rehber-build-tools/openscad')
p=argparse.ArgumentParser();p.add_argument('--download',action='store_true');args=p.parse_args()
if args.download:
 cache.mkdir(parents=True,exist_ok=True)
 plan=subprocess.check_output(['apt-get','-s','install','--no-install-recommends','kicad','openscad'],text=True)
 names=[line.split()[1] for line in plan.splitlines() if line.startswith('Inst ')]
 subprocess.run(['apt-get','download',*names],cwd=cache,check=True)
 files={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(cache.glob('*.deb'))}
 manifest.write_text(json.dumps(dict(source='Debian trixie APT repositories',packages=files),indent=2)+'\n')
assert manifest.is_file(),'Run once with --download to populate the project package cache.'
d=json.loads(manifest.read_text());target.mkdir(parents=True,exist_ok=True)
for name,digest in d['packages'].items():
 f=cache/name;assert hashlib.sha256(f.read_bytes()).hexdigest()==digest,f
 subprocess.run(['dpkg-deb','-x',str(f),str(target)],check=True)
# Both binaries and dependencies share one extracted tree. Keep prior paths working.
if not cad.exists():cad.symlink_to(target,target_is_directory=True)
assert (target/'usr/bin/kicad-cli').is_file() and (cad/'usr/bin/openscad').is_file()
print('Restored KiCad/OpenSCAD from',len(d['packages']),'checked cached packages; no system installation.')
