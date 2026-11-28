import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Necessary opticalstudy box clearance; not a selected sensor assembly."""
from pathlib import Path
import os,subprocess,json,hashlib
import trimesh
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/wrist-vitals/optics-envelope';O.mkdir(exist_ok=True);S=O/'probe.scad'
S.write_text('use <../../../../../mechanical/v16-servo-spec/rehber_servo_spec.scad>\npart="pcb";module study(){translate([4,33,0])cube([15,6,3.5]);}\nif(part=="pcb")intersection(){study();pcb_plane();}\nif(part=="floor")intersection(){study();base_assembly();}\nif(part=="BAT")intersection(){study();battery();}\nif(part=="camera")intersection(){study();moving();}\nif(part=="servo")intersection(){study();servo_reservation();}\n')
env={**os.environ,'QT_QPA_PLATFORM':'offscreen','LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu'};rows=[]
for name in ['pcb','floor','BAT','camera','servo']:
 f=O/(name+'.stl');p=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/openscad','-o',str(f),'-D',f'part="{name}"',str(S)],env=env,capture_output=True,text=True);(O/(name+'.log')).write_text(p.stdout+p.stderr);assert 'ERROR:' not in p.stderr
 if 'Current top level object is empty.' in p.stderr:assert p.returncode==1;v=0
 else:assert p.returncode==0;m=trimesh.load_mesh(f);assert m.is_watertight;v=float(m.volume)
 rows.append(dict(part=name,intersection_mm3=v))
assert abs(rows[0]['intersection_mm3']-54)<1e-5 and abs(rows[1]['intersection_mm3']-90)<1e-5
assert all(q['intersection_mm3']==0 for q in rows[2:])
files=[Path(__file__),S,R/'mechanical/v16-servo-spec/rehber_servo_spec.scad']
(O/'check.json').write_text(json.dumps(dict(status='OPTICAL_STUDY_BOX_REQUIRES_PCB_AND_CASE_WINDOW_NOT_PLACED',study_box_mm=[4,33,0,19,39,3.5],results=rows,mainPCB_aperture_or_rearchitecture_required=True,existing310_parts_not_removed=True,sensor_and_LED_PD_geometry_not_defined=True,other_parts_FPC_bypass_and_full3D_not_checked=True,physical_test=False,goal_complete=False,source_sha256={str(f.relative_to(R)):hashlib.sha256(f.read_bytes()).hexdigest()for f in files}),indent=2)+'\n');print(rows)
