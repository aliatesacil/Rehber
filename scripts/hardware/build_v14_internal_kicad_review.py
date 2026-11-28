import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Copy the310-part native project, append a separate mechanical drawing only.
No new placement, outline, exclusion, copper or electrical change is applied.
"""
from pathlib import Path
import hashlib,json,shutil
import pcbnew
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'servo-internal-battery';src=B/'servo-camera-circuit/full-candidate';dest=O/'kicad-review'
assert not dest.exists();shutil.copytree(src,dest,ignore=shutil.ignore_patterns('*.kicad_prl','*.lck'))
name='rehber-v12-servo.kicad_pcb';b=pcbnew.LoadBoard(str(src/name))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def xy(p):return [p.x,p.y]
def snapshot(b):
 return dict(footprints=sorted([dict(ref=f.GetReference(),value=f.GetValue(),fp=f.GetFPIDAsString(),pos=xy(f.GetPosition()),angle=f.GetOrientationDegrees(),layer=f.GetLayer(),pads=sorted([dict(num=p.GetNumber(),net=p.GetNetname(),pos=xy(p.GetPosition()),size=xy(p.GetSize()),shape=int(p.GetShape()),angle=p.GetOrientationDegrees(),layers=p.GetLayerSet().FmtHex())for p in f.Pads()],key=lambda x:(x['num'],x['pos'],x['net'])))for f in b.GetFootprints()],key=lambda x:x['ref']),tracks=sorted([dict(type=t.GetClass(),start=xy(t.GetStart()),end=xy(t.GetEnd()),width=(t.GetWidth(t.GetLayer())if isinstance(t,pcbnew.PCB_VIA)else t.GetWidth()),layer=t.GetLayer(),net=t.GetNetname())for t in b.GetTracks()],key=lambda x:json.dumps(x,sort_keys=True)),edges=sorted([dict(shape=int(x.GetShape()),start=xy(x.GetStart()),end=xy(x.GetEnd()),width=x.GetWidth())for x in b.GetDrawings()if isinstance(x,pcbnew.PCB_SHAPE)and x.GetLayer()==pcbnew.Edge_Cuts],key=lambda x:json.dumps(x,sort_keys=True)))
old=snapshot(b)
# Standalone study at x400mm, apart from the existing PCB and staged parts.
def rect(box):
 a,c,d,e=box;s=pcbnew.PCB_SHAPE(b);s.SetShape(pcbnew.SHAPE_T_RECT);s.SetLayer(pcbnew.Dwgs_User);s.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(400+a),pcbnew.FromMM(100+c)));s.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(400+d),pcbnew.FromMM(100+e)));s.SetWidth(pcbnew.FromMM(.12));b.Add(s)
def text(x,y,s,h=1):
 t=pcbnew.PCB_TEXT(b);t.SetText(s);t.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(400+x),pcbnew.FromMM(100+y)));t.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(h),pcbnew.FromMM(h)));t.SetTextThickness(pcbnew.FromMM(.12));t.SetLayer(pcbnew.Dwgs_User);b.Add(t)
rect([0,0,47,41]);rect([1.9,3.1,20.9,31.1]);rect([23.3,3.1,45.5,19.1]);rect([23,25.1,45.2,39.4]);rect([20.85,23.3,22.9,26.9]);rect([35.2,19.6,38.954,22.804])
text(23.5,-5,'INTERNAL BATTERY / SERVO / CAMERA MACRO STUDY',1.2);text(23.5,-2.5,'47 x41 x9.85mm CLOSED; NOT SOLVED PCB',1)
text(11.4,12,'BAT270mAh\n19x28x7.1mm',.9);text(34.5,10,'SERVO\n22.2x16mm reserve',.9);text(34.1,32,'MOVING CAMERA / CAP',.8);text(23.5,45,'LOWER BOARD310.016056mm2 AREA DEFICIT',1)
text(23.5,48,'NATIVE310 PARTS / TRACKS / EDGE REMAIN UNCHANGED',.9);text(23.5,51,'STOP proposed; FPC / guard / clutch / 3D / RF open',.9)
pcbnew.SaveBoard(str(dest/name),b);after=pcbnew.LoadBoard(str(dest/name));assert snapshot(after)==old
copied={str(f.relative_to(src)):sha(f)for f in src.rglob('*')if f.is_file()and f.suffix!='.kicad_prl'and not f.name.endswith('.lck')and f.name!=name}
for rel,h in copied.items():assert sha(dest/rel)==h,rel
assert len(old['footprints'])==310
(O/'kicad-review-check.json').write_text(json.dumps(dict(status='PASS_NATIVE310_UNCHANGED_PLUS_SEPARATE_MACRO_DRAWING',native_parts=310,native_footprint_pad_coordinates_sizes_shapes_faces_nets_unchanged=True,native_tracks_and_board_edges_unchanged=True,other_project_files_byte_identical=copied,proposed_macro_Dwgs_User_only=True,macro_drawing_anchor_mm=[400,100],layout_applied=False,full_fit=False,physical_test=False,goal_complete=False,source_sha256={str(f.relative_to(R)):sha(f)for f in [Path(__file__),src/name,dest/name,O/'all310-problem.json']}),indent=2)+'\n')
print('PASS KiCad review:310parts/pads/tracks/edges unchanged;separate macrodrawing x400mm;all310 layout unsolved.',flush=True)
