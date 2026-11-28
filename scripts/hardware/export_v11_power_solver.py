#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Export exact native/group options for simultaneous whole-board CP-SAT."""
from pathlib import Path
import sys,json,hashlib
import argparse
ap=argparse.ArgumentParser();ap.add_argument('--compact-power',action='store_true');args=ap.parse_args()
root=Path(__file__).resolve().parents[2];path=root/'scripts/hardware/pack_v11_joint.py'
# Use the same native inventory and transformation compiler, without its search
# or output stages. Independent result validation is performed before saving.
sys.argv=[str(path),'--compact-power' if args.compact_power else '--power-groups'];namespace={'__file__':str(path)}
exec(compile(path.read_text().split('best=None\nrequired_inside=')[0],str(path),'exec'),namespace)
p=namespace['p'];b=namespace['b'];fps=namespace['fps'];cells=namespace['camera_cells'];entries=[]
for a in namespace['items']:
 ref=a['ref'];options=[]
 for side in a['sides']:
  for rotation in a.get('rotations',[False,True]):
   if ref in cells:
    v=cells[ref]['variants'][f'{side}:{int(rotation)}'];w,h=v['w'],v['h']
    members=[dict(m,side=m.get('side',side),cell_parent=ref,kind=namespace['rows'][m['ref']]['kind'],rotate_relative=False) for m in v['members']]
   else:
    w,h=(a['h'],a['w']) if int(rotation)%2 else (a['w'],a['h'])
    angle=None
    if ref in fps:
     f=fps[ref].Duplicate();b.Add(f)
     if ('B' if f.GetLayer()==p.B_Cu else 'F')!=side:f.Flip(f.GetPosition(),False)
     if rotation:f.Rotate(f.GetPosition(),p.EDA_ANGLE(90,p.DEGREES_T))
     angle=f.GetOrientationDegrees();b.DeleteNative(f)
    members=[dict(ref=ref,rect=[0,0,w,h],side=side,kind=a['kind'],rotate_relative=bool(rotation),absolute_angle=angle)]
   shadows=[];key=(ref,side,rotation);other='B' if side=='F' else 'F'
   for kind,offsets in [('RF',[namespace['rf_offsets'][key]] if key in namespace['rf_offsets'] else []),('hole',namespace['hole_offsets'].get(key,[]))]:
    for rect in offsets:shadows.append(dict(ref=ref,kind=kind,side=other,rect=[n+2 for n in rect]))
   options.append(dict(side=side,rotation=int(rotation),w=w,h=h,members=members,shadows=shadows))
 entries.append(dict(ref=ref,mandatory=not ref.startswith(('R','C')),region=a.get('region'),options=options))
fixed=[dict(a,side=side,fixed=True) for side,items in namespace['fixed'].items() for a in items]
folder=root/('hardware/v10/research/power-groups-compact' if args.compact_power else 'hardware/v10/research/power-groups')
out=folder/'whole-board-cp';out.mkdir(exist_ok=True)
source_files=[path,root/'scripts/hardware/build_v11_power_cells.py',root/'scripts/common/lte_bypass_geometry.py',folder/'cells.json',root/'hardware/v10/research/camera-ldo-packing/cells.json',root/'hardware/v10/electrical/rehber-v10-electrical.kicad_pcb']
problem=dict(scope='Whole-board placement with mandatory IC/power/camera/RF/interface groups; optional R/C still required for full circuit',units='integer micrometres',entries=entries,fixed=fixed,exclusions=[[2000,2000,23000,31000],[43000,2000,45000,4000],[43000,37000,45000,39000],[2000,37000,4000,39000]],source_sha256={str(f.relative_to(root)):hashlib.sha256(f.read_bytes()).hexdigest() for f in source_files},candidate_only_refs=sorted(namespace['candidate_only']),full_fit_proven=False)
(out/'problem.json').write_text(json.dumps(problem,indent=2)+'\n')
print(len(entries),'entries;',sum(a['mandatory'] for a in entries),'mandatory;',len(fixed),'fixed boxes')
