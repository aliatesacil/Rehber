#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Copy native review project; add drawings only, preserving every electrical object."""
from pathlib import Path
import json,shutil,uuid
import pcbnew
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/servo-camera-inside'
src=R/'hardware/v10/research/stm32u575-usb-vbus/full-candidate';out=O/'kicad-review'
shutil.copytree(src,out,dirs_exist_ok=True,ignore=shutil.ignore_patterns('*.kicad_prl','drc.json','erc.json','netlist.xml'))
name='rehber-v11-u575-usb-vbus.kicad_pcb';b=pcbnew.LoadBoard(str(out/name))
def snapshot(board):
 fps=[]
 for f in board.GetFootprints():
  pads=sorted((p.GetNumber(),p.GetNetname(),p.GetPosition().x,p.GetPosition().y,p.GetOrientationDegrees(),p.GetSize().x,p.GetSize().y)for p in f.Pads())
  fps.append((f.GetReference(),f.GetPosition().x,f.GetPosition().y,f.GetOrientationDegrees(),f.GetLayer(),pads))
 tracks=sorted((t.GetClass(),t.GetStart().x,t.GetStart().y,t.GetEnd().x,t.GetEnd().y,t.GetWidth(pcbnew.F_Cu) if isinstance(t,pcbnew.PCB_VIA) else t.GetWidth(),t.GetLayer(),t.GetNetname(),t.GetDrill() if isinstance(t,pcbnew.PCB_VIA) else 0)for t in board.GetTracks())
 edges=sorted((d.GetShape(),d.GetStart().x,d.GetStart().y,d.GetEnd().x,d.GetEnd().y,d.GetWidth())for d in board.GetDrawings() if d.GetLayer()==pcbnew.Edge_Cuts)
 return sorted(fps),tracks,edges
before=snapshot(b);annotations=[]
def uid(s):return str(uuid.uuid5(uuid.NAMESPACE_URL,'rehber-servo-study/'+s))
def rect(x,y,w,h):
 annotations.append(f'(gr_rect (start {100+x} {100+y}) (end {100+x+w} {100+y+h}) (stroke (width 0.15) (type default)) (fill none) (layer "Dwgs.User") (uuid "{uid(str((x,y,w,h)))}"))')
def note(x,y,s,size=.75):
 annotations.append(f'(gr_text {json.dumps(s)} (at {100+x} {100+y}) (layer "Cmts.User") (uuid "{uid(s)}") (effects (font (size {size} {size}) (thickness 0.12))))')
rect(0,0,47,41);rect(2.3,1.9,22.2,16);rect(23,25.1,22.2,14.3)
note(12.8,9,'SERVO BAY\nF-side component exclusion\n22.2 x 16; z 2.9..9.15',.65)
note(34,32,'MOVING CAMERA CAP\nDynamic flex / guards pending',.65)
note(24,-5,'INSIDE SERVO STUDY - DRAWING RESERVATIONS ONLY\n47 x 41 x 9.85 closed; 18.94 mm open at 45 deg',.9)
note(24,47,'Electrical layout unchanged / incomplete. No servo power,\nPWM, contact or angle circuit connected. NOT FOR FABRICATION.',.85)
original=(src/name).read_text();prefix=original.rstrip()[:-1];assert original.rstrip().endswith(')')
(out/name).write_text(prefix+'\n'+'\n'.join(annotations)+'\n)\n')
assert (out/name).read_text().startswith(prefix) # Every original serialized object preserved verbatim.
after=snapshot(pcbnew.LoadBoard(str(out/name)));assert before==after
assert len(before[0])==252
d=dict(status='GRAPHICAL_MECHANICAL_REVIEW_ONLY',footprints=252,electrical_footprints_pads_nets_positions_tracks_edges_preserved=True,board_coordinate_map='x_native=100+x_SCAD; y_native=100+y_SCAD. Nominal study mapping; physical camera/flex mating transform not qualified.',servo_bay_front_component_exclusion_drawing_mm=[2.3,1.9,22.2,16],new_servo_electrical_components=0,enforced_DRC_keepout=False,full_BOM_fit=False,prior_ERC=0,prior_DRC=262,prior_unconnected=499,new_ERC_DRC_run=False,manufacturing_ready=False)
(O/'kicad-review-check.json').write_text(json.dumps(d,indent=2)+'\n');print('252 electrical footprints/pad nets/positions/tracks/edges preserved; graphical servo/camera reservations only.')
