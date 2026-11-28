#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent CGAL solid intersection of relocated supervisor and wide flex."""
from pathlib import Path
import hashlib,json,os,shutil,subprocess,tempfile
import trimesh
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/bm25-battery-interface';report=json.loads((O/'reports/flex-screen.json').read_text())
for name,value in report['source_sha256'].items():assert hashlib.sha256((R/name).read_bytes()).hexdigest()==value,name
runtime=Path('/tmp/rehber-mechanical/runtime');exe=shutil.which('openscad') or str(runtime/'usr/bin/openscad');env=os.environ.copy();env['QT_QPA_PLATFORM']='offscreen'
if exe.startswith(str(runtime)):env['LD_LIBRARY_PATH']=str(runtime/'usr/lib/x86_64-linux-gnu')+':'+str(runtime/'usr/lib')
with tempfile.TemporaryDirectory(prefix='rehber-flex-current-') as td:
 sc=Path(td)/'overlap.scad';sc.write_text(f'use <{O}/battery-flex-8mm-review.scad>\nintersection(){{battery_flex_path();supervisor_current();}}\n')
 target=O/'reports/overlap-8mm.stl';run=subprocess.run([exe,'-o',str(target),str(sc)],env=env,capture_output=True,text=True,check=True)
 assert 'ERROR' not in run.stderr and 'WARNING' not in run.stderr,run.stderr
 m=trimesh.load(target);expected=report['clearance_cases'][2]['envelope_overlap_mm3']
 assert m.is_watertight and abs(m.volume-expected)<.001
 result=dict(method='OpenSCAD CGAL intersection plus trimesh volume; independent of polygon clipping arithmetic',watertight=True,volume_mm3=float(m.volume),arithmetic_volume_mm3=expected,difference_mm3=float(abs(m.volume-expected)),source_hashes_current=True,physical_test=False,full_fit_proven=False)
 (O/'reports/independent-check.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
