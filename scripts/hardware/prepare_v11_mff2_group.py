#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Rigid native eSIM/bypass cell; preserve circuitry and all prior constraints."""
from pathlib import Path
import copy,hashlib,json
import pcbnew as p
ROOT=Path(__file__).resolve().parents[2];SRC=ROOT/'hardware/v10/research/pico1-candidate'
BASE=ROOT/'hardware/v10/research/esim-mff2-placement/whole-board-cp/problem.json'
OUT=ROOT/'hardware/v10/research/esim-mff2-group/whole-board-cp';OUT.mkdir(parents=True,exist_ok=True)
d=json.loads(BASE.read_text());old=copy.deepcopy(d);bp=SRC/'rehber-pico1.kicad_pcb';b=p.LoadBoard(str(bp));fps={f.GetReference():f for f in b.GetFootprints()}
refs={'U604','C614','C615'}
def court(f):
 bs=[v.GetBoundingBox() for v in f.GraphicalItems() if v.GetLayer()==(p.B_CrtYd if f.GetLayer()==p.B_Cu else p.F_CrtYd)]
 return [min(v.GetLeft() for v in bs)//1000,min(v.GetTop() for v in bs)//1000,-(-max(v.GetRight() for v in bs)//1000),-(-max(v.GetBottom() for v in bs)//1000)]
# Proven internal no-overlap seed; coordinates are bounding-box origins in um.
seeds={'U604':(1948,0,180),'C614':(974,565,-90),'C615':(0,565,-90)}
for ref,(x,y,angle) in seeds.items():
 f=fps[ref]
 if f.GetLayer()!=p.B_Cu:f.Flip(f.GetPosition(),False)
 f.SetOrientation(p.EDA_ANGLE(angle,p.DEGREES_T));c=court(f)
 f.Move(p.VECTOR2I((x+2-c[0])*1000,(y+2-c[1])*1000))
entry=dict(ref='U604',mandatory=True,region=None,options=[])
for name in ['U604:8','C614:1','C615:1']:
 d['functional_points'][name].update(entry='U604',options=[])
for side in ['F','B']:
 for rotation,angle in enumerate([0,90,180,-90]):
  members={}
  for ref in sorted(refs):
   f=fps[ref].Duplicate();b.Add(f)
   if side=='F':f.Flip(p.VECTOR2I(0,0),False)
   f.Rotate(p.VECTOR2I(0,0),p.EDA_ANGLE(angle,p.DEGREES_T));members[ref]=f
  courts={ref:court(f) for ref,f in members.items()}
  x0=min(v[0] for v in courts.values())-2;y0=min(v[1] for v in courts.values())-2
  rows=[]
  for ref,f in members.items():
   c=courts[ref];rows.append(dict(ref=ref,side=side,rect=[c[0]-x0-2,c[1]-y0-2,c[2]-x0+2,c[3]-y0+2],kind='native rigid MFF2 bypass cell',rotate_relative=False,absolute_angle=round(f.GetOrientationDegrees(),6)))
  entry['options'].append(dict(side=side,rotation=rotation,w=max(v['rect'][2] for v in rows),h=max(v['rect'][3] for v in rows),members=rows,shadows=[]))
  for name in ['U604:8','C614:1','C615:1']:
   ref,pin=name.split(':');q=next(v for v in members[ref].Pads() if v.GetNumber()==pin)
   d['functional_points'][name]['options'].append(dict(side=int(side=='B'),offset_um=[round(q.GetPosition().x/1000)-x0,round(q.GetPosition().y/1000)-y0]))
  for f in members.values():b.DeleteNative(f)
d['entries']=[a for a in d['entries'] if a['ref'] not in refs]+[entry]
d.update(scope='242 native circuit parts; U604/C614/C615 form a rigid native group; J2/J701 still envelopes',grouped_refs=sorted(refs),group_scope='Eight rigid orientations of one valid eSIM/cap arrangement; restricted search subset, no smaller courtyards or relaxed limits',base_problem_sha256=hashlib.sha256(BASE.read_bytes()).hexdigest())
d['source_sha256'].update({str(f.relative_to(ROOT)):hashlib.sha256(f.read_bytes()).hexdigest() for f in [BASE,Path(__file__)]})
problem=OUT/'problem.json';problem.write_text(json.dumps(d,indent=2)+'\n');digest=hashlib.sha256(problem.read_bytes()).hexdigest()
hint=json.loads((BASE.parent/'initial-hint.json').read_text());hint['placements']=[v for v in hint['placements'] if v['ref'] not in refs]
hint.update(problem_sha256=digest,unplaced=sorted({a['ref'] for a in d['entries']}-{a['ref'] for a in hint['placements']}),scope='Previous PICO positions excluding eSIM; not a complete feasible solution')
(OUT/'initial-hint.json').write_text(json.dumps(hint,indent=2)+'\n')
print(len(d['entries']),'entries;',sum(a['mandatory'] for a in d['entries']),'mandatory; eSIM cell',[(o['side'],o['w'],o['h']) for o in entry['options']])
