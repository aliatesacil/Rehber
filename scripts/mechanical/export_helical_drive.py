import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Rebuild to a required fresh directory; never overwrite a reviewed stage."""
from pathlib import Path
import argparse,subprocess,os,sys,json,hashlib
from concurrent.futures import ThreadPoolExecutor
R=Path(__file__).resolve().parents[2];M=R/'mechanical/v20-helical-drive';parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,required=True);args=parser.parse_args();O=args.out.resolve();assert not O.exists(),'Choose a fresh output directory';O.mkdir(parents=True)
cli='/tmp/rehber-build-tools/kicad/usr/bin/openscad';env={**os.environ,'QT_QPA_PLATFORM':'offscreen','LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu'}
def run(item):
 part,name=item;r=subprocess.run([cli,'-o',str(O/(name+'.stl')),'-D',f'part="{part}"',str(M/'rehber_helical_drive.scad')],env=env,capture_output=True,text=True,timeout=120);(O/(name+'.log')).write_text(r.stdout+r.stderr);assert r.returncode==0 and 'WARNING:'not in r.stderr and 'ERROR:'not in r.stderr,(name,r.stderr)
with ThreadPoolExecutor(max_workers=2)as pool:list(pool.map(run,[('cam','cam'),('yoke','yoke'),('carrier','carrier-final')]))
r=subprocess.run([sys.executable,str(R/'scripts/hardware/clean_helical_carrier_stl.py'),'--input',str(O/'carrier-final.stl'),'--backup',str(O/'carrier-native-before-cleanup.stl'),'--report',str(O/'STL-cleanup.json')],capture_output=True,text=True);assert r.returncode==0,r.stderr
report={'source':str(M/'rehber_helical_drive.scad'),'source_SHA256':hashlib.sha256((M/'rehber_helical_drive.scad').read_bytes()).hexdigest(),'files':{p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in O.iterdir()if p.is_file()},'physical_test':False,'manufacturing_qualified':False};(O/'build.json').write_text(json.dumps(report,indent=2)+'\n');print(O)
