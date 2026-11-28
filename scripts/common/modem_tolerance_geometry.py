import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""EG800Q review courtyard: max16.0x17.9 body plus3mm each side.
Nominal fab and all copper/paste/mask pads remain unchanged. Court line0.05mm
is centered on this boundary, so its bounding box adds0.025mm per side.
"""
import pcbnew as p
LIB='RehberTolerance'
NAME='EG800Q_LGA109_MAX_BODY_COURTYARD_REVIEW'
def amend(f):
 angle=f.GetOrientation();f.SetOrientation(p.EDA_ANGLE(0,p.DEGREES_T))
 center=f.GetPosition();shapes=[s for s in f.GraphicalItems() if s.GetLayer()==p.F_CrtYd]
 assert f.GetLayer()==p.F_Cu and len(shapes)==1 and shapes[0].GetShape()==p.SHAPE_T_RECT
 s=shapes[0];s.SetStart(p.VECTOR2I(center.x-p.FromMM(11),center.y-p.FromMM(11.95)));s.SetEnd(p.VECTOR2I(center.x+p.FromMM(11),center.y+p.FromMM(11.95)));s.SetWidth(p.FromMM(.05))
 f.SetOrientation(angle);f.SetFPID(p.LIB_ID(LIB,NAME))
