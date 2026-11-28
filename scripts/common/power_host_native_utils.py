import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native graph and immutable-geometry helpers for derived host routing studies."""
from pathlib import Path
import ast,collections,math,re,json,hashlib
import pcbnew as p
R=Path(__file__).resolve().parents[2];F=R/'scripts/hardware/check_power_blade_native.py';raw=F.read_text();tree=ast.parse(raw);fn=ast.get_source_segment(raw,next(q for q in tree.body if isinstance(q,ast.FunctionDef)and q.name=='graph'));fn=fn.replace("assert z.GetNetname()=='GND'and not z.GetIsRuleArea();l=z.GetLayer();fs=z.GetFilledPolysList(l)","if z.GetIsRuleArea():continue\n  assert z.GetNetname()=='GND';l=z.GetLayer();fs=z.GetFilledPolysList(l)");exec(fn,globals())
def partition(board,exclude=()):
 out={}
 for net,groups in graph(board).items():
  rows=[sorted(q for q in g if q.split('.')[0]not in exclude)for g in groups];out[net]=sorted(q for q in rows if q)
 return{net:g for net,g in out.items()if g}
def blocks(raw):
 depth=0;quote=False;escape=False;start=0
 for i,ch in enumerate(raw):
  if quote:
   if escape:escape=False
   elif ch=='\\':escape=True
   elif ch=='"':quote=False
  elif ch=='"':quote=True
  elif ch=='(':
   depth+=1
   if depth==2:start=i
  elif ch==')':
   if depth==2:yield start,i+1,raw[start:i+1]
   depth-=1
def erase_copper(raw,ids):
 for a,z,t in reversed(list(blocks(raw))):
  uid=re.search(r'\(uuid "([^"\n]+)"\)',t)
  if(t.startswith('(segment')or t.startswith('(via'))and uid and uid.group(1)in ids:raw=raw[:a]+raw[z:]
 return raw
def copper(board):
 out={}
 for t in board.GetTracks():
  if isinstance(t,p.PCB_VIA):v=('via',t.GetNetname(),t.GetPosition().x,t.GetPosition().y,t.GetDrillValue(),t.GetViaType(),tuple((l,t.GetWidth(l))for l in t.GetLayerSet().Seq()))
  else:v=('track',t.GetNetname(),t.GetStart().x,t.GetStart().y,t.GetEnd().x,t.GetEnd().y,t.GetWidth(),t.GetLayer())
  out[t.m_Uuid.AsString()]=v
 return out
sha=lambda f:hashlib.sha256(Path(f).read_bytes()).hexdigest()
