#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Read native saved pins; verify new clock/GNSS conditions independently."""
from pathlib import Path
import argparse,hashlib,json,math
import pcbnew as p
from review_folder import select_review_folder

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'hardware/v10/research/clock-gnss-placement'
ap=argparse.ArgumentParser();ap.add_argument('--gallery',action='store_true');ap.add_argument('--review-folder');args=ap.parse_args()
OUT=select_review_folder(ROOT,OUT,args.review_folder)
d=json.loads((OUT/'whole-board-cp/problem.json').read_text())
bp=OUT/('gallery/clock-gnss.kicad_pcb' if args.gallery else 'joint-placement/joint-xy-review.kicad_pcb');b=p.LoadBoard(str(bp))
fps={f.GetReference():f for f in b.GetFootprints()}
geometry_preserved=None
if args.gallery:
 source=ROOT/'hardware/v10/research/power-groups-refined/joint-placement/joint-xy-review.kicad_pcb'
 assert hashlib.sha256(source.read_bytes()).hexdigest()==d['source_sha256'][str(source.relative_to(ROOT))]
 original=p.LoadBoard(str(source));original_fps={f.GetReference():f for f in original.GetFootprints()}
 def signature(f):
  f=f.Duplicate()
  if f.GetLayer()==p.B_Cu:f.Flip(f.GetPosition(),False)
  f.SetOrientation(p.EDA_ANGLE(0,p.DEGREES_T));f.SetPosition(p.VECTOR2I(0,0))
  return (f.GetValue(),f.GetFPID().GetLibNickname(),f.GetFPID().GetLibItemName(),sorted((q.GetNumber(),q.GetNetname(),tuple(q.GetPosition()),tuple(q.GetSize()),q.GetShape(),tuple(q.GetDrillSize())) for q in f.Pads()))
 assert set(fps)=={'U201','Y201','L202','C212','C213','U301','C302','C303'}
 for ref,f in fps.items():assert signature(f)==signature(original_fps[ref]),ref
 geometry_preserved=True
report=json.loads((OUT/('gallery/layout.json' if args.gallery else 'joint-placement/joint-xy.json')).read_text())
inside={r['ref'] for r in report['placements']}
def pad(name):
 ref,pin=name.split(':');assert ref in inside,ref
 return next(q for q in fps[ref].Pads() if q.GetNumber()==pin)
rows=[]
for rule in d['functional_pairs']:
 a,z=pad(rule['from']),pad(rule['to'])
 assert a.GetNetname()==z.GetNetname()==rule['net']
 assert a.GetParent().GetLayer()==z.GetParent().GetLayer()
 dx=p.ToMM(a.GetPosition().x-z.GetPosition().x);dy=p.ToMM(a.GetPosition().y-z.GetPosition().y)
 value=abs(dx)+abs(dy)
 assert value<=rule['max_L1_um']/1000,(rule,value)
 rows.append(dict(rule,actual_L1_mm=value,actual_Euclidean_mm=math.hypot(dx,dy)))
def court(ref):
 f=fps[ref];layer=p.B_CrtYd if f.GetLayer()==p.B_Cu else p.F_CrtYd
 boxes=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==layer]
 return [min(v.GetLeft() for v in boxes),min(v.GetTop() for v in boxes),max(v.GetRight() for v in boxes),max(v.GetBottom() for v in boxes)]
gaprows=[]
for rule in d['functional_gaps']:
 a,z=map(court,rule['entries']);g=max(z[0]-a[2],a[0]-z[2],z[1]-a[3],a[1]-z[3])
 assert p.ToMM(g)>=rule['min_um']/1000
 gaprows.append(dict(rule,actual_courtyard_separation_mm=p.ToMM(g)))
base=json.loads((ROOT/'hardware/v10/research/clock-gnss-placement/whole-board-cp/problem.json').read_text())
assert all(rule in d['functional_pairs'] for rule in base['functional_pairs'])
assert d['functional_gaps']==base['functional_gaps']
assert len(rows)==len(d['functional_pairs']) and {'C212','C213','C302','C303'}<=inside
functional_caps={name.split(':')[0] for rule in d['functional_pairs'] for name in (rule['from'],rule['to']) if name.startswith('C')}
assert functional_caps<=inside
r=dict(scope=d['functional_scope'],gallery_only=args.gallery,native_footprints=len(fps),gallery_native_values_and_pad_geometry_preserved=geometry_preserved,native_pairs=rows,native_gaps=gaprows,
       all_four_new_mandatory_caps_inside=True,clock_and_GNSS_pairs_same_face=True,
       source_sha256=hashlib.sha256(bp.read_bytes()).hexdigest(),
       route_lengths_or_via_free_clock_verified=False,physical_test=False,full_fit_proven=False)
if len(rows)>7:
 r['functional_caps_inside']=sorted(functional_caps)
 r['functional_pair_count']=len(rows)
(OUT/('gallery/functional-check.json' if args.gallery else 'functional-check.json')).write_text(json.dumps(r,indent=2)+'\n')
print(f'{len(rows)} native pin/net/face/L1 checks and 2mm crystal courtyard gap PASS')
