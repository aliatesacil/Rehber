#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Change only J701's actual geometry in the full185entry parent problem."""
from pathlib import Path
import copy,hashlib,json
import pcbnew as p
from placement_origins import allowed_origins
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/molex-camera-candidate'
BASE=R/'hardware/v10/research/nrf9151-placement/relocated-stop'
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
b=p.LoadBoard(str(O/'rehber-molex-camera.kicad_pcb'));f=next(f for f in b.GetFootprints() if f.GetReference()=='J701')
assert f.GetLayer()==p.F_Cu
f.SetOrientation(p.EDA_ANGLE(0,p.DEGREES_T));boxes=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==p.F_CrtYd]
a=min(z.GetLeft() for z in boxes)//1000;c=-(-max(z.GetRight() for z in boxes)//1000)
y=min(z.GetTop() for z in boxes)//1000;z=-(-max(z.GetBottom() for z in boxes)//1000)
w,h=c-a+4,z-y+4
base=dict(side='F',rotation=0,w=w,h=h+2500,members=[dict(ref='J701',side='F',rect=[0,0,w,h],absolute_angle=0,rotate_relative=False,kind='Native Molex courtyard with2um guard')],
    shadows=[dict(ref='J701_FPC_ENTRY',side='F',rect=[0,h,w,h+2500],kind='Project2.5mm cable/actuator access strip; NOT complete FPC/case route or assembly qualification')])
options=[]
for turn in range(4):
    o=copy.deepcopy(base)
    for _ in range(turn):
        ww,hh=o['w'],o['h']
        for m in o['members']+o['shadows']:
            x,y,z,t=m['rect'];m['rect']=[y,ww-z,t,ww-x]
            if 'absolute_angle' in m:m['absolute_angle']=(m['absolute_angle']+90)%360
        o['w'],o['h']=hh,ww
    o['rotation']=turn;options.append(o)
d=read(BASE/'problem.json');entry=next(e for e in d['entries'] if e['ref']=='J701');old=copy.deepcopy(entry);entry['options']=options
d.update(scope='All238physical parts/185entries retained. J701 real Molex5034802400 geometry, F-only; reverse interface contract and unqualified cable mating. All other geometry/rules unchanged.',
    native_candidate_folder=str(O.relative_to(R)),camera_connector_new_body=True,camera_connector_height_mm=1,
    camera_connector_height_scope='Nominal/reference only; maximum soldered/open height unqualified. F-only retained; no back-side height credit.',
    camera_connector_allowed_faces=['F'],camera_connector_full_cable_path_qualified=False,
    connector_qualified=False,module_qualified=False,full_fit_proven=False,firmware_compatible=False)
for q in [BASE/'problem.json',O/'rehber-molex-camera.kicad_pcb',O/'camera-interface.json',Path(__file__)]:d['source_sha256'][str(q.relative_to(R))]=sha(q)
(O/'problem.json').write_text(json.dumps(d,indent=2)+'\n')
hint=read(BASE/'initial-hint.json');pose=next(a for a in hint['placements'] if a['ref']=='J701')
valid=[(i,cell) for i,o in enumerate(options) for cell in allowed_origins(d,entry,o)];assert valid
i,cell=valid[0];pose.update(option=i,x=cell[0],y=cell[1]);hint.update(problem_sha256=sha(O/'problem.json'),full_fit_proven=False,applied=False,
    scope='All185entries, updated camera geometry only; initial hint may overlap and violate proximity. Not a solution.')
(O/'initial-hint.json').write_text(json.dumps(hint,indent=2)+'\n')
result=dict(entries=len(d['entries']),physical_parts=238,changed_entry='J701',unchanged_entries=184,
    old_courtyard_mm=[20.35,6.75],new_native_courtyard_mm=[(w-4)/1000,(h-4)/1000],
    old_reservation_mm=[old['options'][0]['w']/1000,old['options'][0]['h']/1000],
    new_reservation_mm=[w/1000,(h+2500)/1000],
    reservation_bbox_reduction_mm2=(old['options'][0]['w']*old['options'][0]['h']-w*(h+2500))/1e6,
    full_fit_proven=False,conditional_mating=True)
(O/'reports/placement-change.json').write_text(json.dumps(result,indent=2)+'\n');print(result)
