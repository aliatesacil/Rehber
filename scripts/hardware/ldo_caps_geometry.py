import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Shared native KiCad substitution for three conditional output capacitors."""
from pathlib import Path
import pcbnew as p
ROOT=Path(__file__).resolve().parents[2]
REFS={'C702','C705','C708'}
NAME='TDK_C1005_2u2_16V_REVIEW'
def substitute_outputs(board):
 for old in list(board.GetFootprints()):
  if old.GetReference() not in REFS:continue
  f=p.FootprintLoad(str(ROOT/'hardware/v10/research/camera-ldo-caps/RehberLdoCaps.pretty'),NAME)
  board.Add(f);f.SetReference(old.GetReference());f.SetValue('2.2uF 16V X5R REVIEW')
  f.SetFPID(p.LIB_ID('RehberLdoCaps',NAME));f.SetPosition(old.GetPosition())
  if old.GetLayer()==p.B_Cu:f.Flip(f.GetPosition(),False)
  f.SetOrientation(old.GetOrientation())
  nets={q.GetNumber():q.GetNet() for q in old.Pads()}
  for q in f.Pads():q.SetNet(nets[q.GetNumber()])
  field=p.PCB_FIELD(f,f.GetNextFieldId(),'MPN');field.SetText('C1005X5R1C225K050BC');field.SetVisible(False);f.AddField(field)
  board.DeleteNative(old)
