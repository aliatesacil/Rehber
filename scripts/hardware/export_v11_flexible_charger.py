#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Export native charger pads/courts for a local shape optimization."""
from pathlib import Path
import json,hashlib
import pcbnew as p
import argparse
ap=argparse.ArgumentParser();ap.add_argument('--group',choices=['U1','U2','U3','U4'],default='U1');args=ap.parse_args()
root=Path(__file__).resolve().parents[2];folder=root/'hardware/v10/research/power-groups';out=root/'hardware/v10/research/charger-flexible-bootstrap/local';out.mkdir(parents=True,exist_ok=True)
d=json.loads((folder/'cells.json').read_text());cell=next(c for c in d['cells'] if c['ref']==args.group)
b=p.LoadBoard(str(root/'hardware/v10/research/lte-inductor-2520/rehber-pico1.kicad_pcb'));fps={f.GetReference():f for f in b.GetFootprints()}
parts=[]
for ref in [args.group]+cell['members_refs']:
 f=fps[ref];side='B' if ref=='C1' else 'F';options=[]
 if f.GetLayer()==p.B_Cu:f.Flip(f.GetPosition(),False)
 if side=='B':f.Flip(f.GetPosition(),False)
 for angle in [0,90,180,270]:
  f.SetOrientation(p.EDA_ANGLE(angle,p.DEGREES_T));f.SetPosition(p.VECTOR2I(0,0))
  layer=p.B_CrtYd if side=='B' else p.F_CrtYd
  bs=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==layer]
  bounds=[min(z.GetLeft() for z in bs),min(z.GetTop() for z in bs),max(z.GetRight() for z in bs),max(z.GetBottom() for z in bs)]
  court=[v//500-4 if i<2 else -(-v//500)+4 for i,v in enumerate(bounds)]
  pads=[]
  for q in f.Pads():
   if not q.GetNumber():continue
   assert q.GetPosition().x%500==q.GetPosition().y%500==0
   pads.append(dict(number=q.GetNumber(),net=q.GetNetname(),x=q.GetPosition().x//500,y=q.GetPosition().y//500))
  options.append(dict(angle=angle,court=court,pads=pads))
 parts.append(dict(ref=ref,side=side,options=options))
report=dict(parent=args.group,scope='Native U1 variants; C1 remains opposite face perTI SLUSEG4C p76; all twelve numerical pin limits retained',unit_mm=.0005,placement_grid_mm=.01,parts=parts,pairs=cell['pair_rules'],source_sha256=hashlib.sha256((root/'hardware/v10/research/lte-inductor-2520/rehber-pico1.kicad_pcb').read_bytes()).hexdigest())
(out/'problem.json').write_text(json.dumps(report,indent=2)+'\n');print(args.group,len(parts),'parts;',len(cell['pair_rules']),'pairs exported')
