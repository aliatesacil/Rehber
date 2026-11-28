import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Physical copper-pad graph including filled-zone contact with track copper."""
from pathlib import Path
import ast,collections,math
import pcbnew as p
from shapely.geometry import Polygon,Point,LineString
from shapely import make_valid
R=Path(__file__).resolve().parents[2];GRAPH_SOURCE=R/'scripts/hardware/check_power_blade_native.py';raw=GRAPH_SOURCE.read_text();tree=ast.parse(raw);fn=ast.get_source_segment(raw,next(q for q in tree.body if isinstance(q,ast.FunctionDef)and q.name=='graph'))
def filled_polygon(fs,i):
 def ring(r):return[(p.ToMM(r.CPoint(k).x),p.ToMM(r.CPoint(k).y))for k in range(r.PointCount())]
 g=Polygon(ring(fs.COutline(i)),[ring(fs.CHole(i,h))for h in range(fs.HoleCount(i))]);return g if g.is_valid else make_valid(g)
def track_shape(q):
 assert not isinstance(q,p.PCB_ARC),'Arcs need their exact copper shape; not approximated by endpoint chord'
 a=(p.ToMM(q.GetStart().x),p.ToMM(q.GetStart().y));z=(p.ToMM(q.GetEnd().x),p.ToMM(q.GetEnd().y));s=Point(a)if a==z else LineString([a,z]);return s.buffer(p.ToMM(q.GetWidth())/2,resolution=64)
fn=fn.replace('def graph(board):','def uuid_groups(board):').replace("assert z.GetNetname()=='GND'and not z.GetIsRuleArea();l=z.GetLayer();fs=z.GetFilledPolysList(l)","if z.GetIsRuleArea():continue\n  assert z.GetNetname()=='GND';l=z.GetLayer();fs=z.GetFilledPolysList(l)")
fn=fn.replace("node='fill_'+str(zi)+'_'+str(i)","node='fill_'+str(zi)+'_'+str(i);filled=filled_polygon(fs,i)")
fn=fn.replace('else:continue\n    if hit:',"else:hit=track_shape(q).intersection(filled).area>1e-15\n    if hit:")
fn=fn.replace("for u,(ref,pin,net)in pads.items():nets[net][owner[u]].append(ref+'.'+pin)","for u,(ref,pin,net)in pads.items():\n  if net and any(p.IsCopperLayer(l)for l in items[u].GetLayerSet().Seq()):nets[net][owner[u]].append(u)")
exec(fn,globals())
def named_groups(board):
 labels={q.m_Uuid.AsString():f.GetReference()+'.'+q.GetNumber()for f in board.GetFootprints()for q in f.Pads()};return{n:[sorted(labels[u]for u in g)for g in groups]for n,groups in uuid_groups(board).items()}
