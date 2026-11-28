#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Export native courtyard sizes plus fixed camera/RF/drill constraints for CP-SAT."""
from pathlib import Path
import json,hashlib
import pcbnew as p
import argparse
ap=argparse.ArgumentParser();ap.add_argument('--lte-bypass',action='store_true');ap.add_argument('--power-groups',action='store_true');ap.add_argument('--compact-charger','--compact-power',dest='compact_charger',action='store_true');args=ap.parse_args()
if args.compact_charger:args.power_groups=True
if args.power_groups:args.lte_bypass=True
root=Path(__file__).resolve().parents[2];folder=root/('hardware/v10/research/power-groups-compact' if args.compact_charger else 'hardware/v10/research/power-groups' if args.power_groups else 'hardware/v10/research/lte-bypass-packing' if args.lte_bypass else 'hardware/v10/research/camera-ldo-packing')
src=folder/'joint-placement';out=folder/'cp-sat';out.mkdir(exist_ok=True)
d=json.loads((src/'joint-xy.json').read_text());b=p.LoadBoard(str(src/'joint-xy-review.kicad_pcb'))
fps={f.GetReference():f for f in b.GetFootprints()};rows={a['ref']:a for a in d['placements']}
eligible=set(d['passive_pool_search']['eligible_refs'])
grouped={r for c in d['camera_bypass_cells']['cells'] for r in [c['ref']]+c['capacitors']}
if args.power_groups:grouped|={r for c in d['power_cells']['cells'] for r in [c['ref']]+c['members_refs']}
assert not eligible & grouped
items=[]
for ref in sorted(eligible):
 f=fps[ref];assert ref.startswith(('R','C')) and not any(q.GetDrillSize().x for q in f.Pads())
 layer=p.B_CrtYd if f.GetLayer()==p.B_Cu else p.F_CrtYd
 bs=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==layer]
 bounds=[min(z.GetLeft() for z in bs),min(z.GetTop() for z in bs),max(z.GetRight() for z in bs),max(z.GetBottom() for z in bs)]
 v=[n//1000 if i<2 else -(-n//1000) for i,n in enumerate(bounds)]
 w,h=v[2]-v[0]+4,v[3]-v[1]+4
 baseline=rows.get(ref)
 if baseline:
  r=baseline['rect'];assert abs(w-(r[2]-r[0]))<=2 and abs(h-(r[3]-r[1]))<=2
  w,h=r[2]-r[0],r[3]-r[1]
 items.append(dict(ref=ref,w=w,h=h,baseline=baseline))
anchors=[a for a in d['placements'] if a['ref'] not in eligible]
obstacles=anchors+d['crossface_RF_reservations']+d['crossface_hole_reservations']
problem=dict(scope='Ungrouped R/C courtyard packing; all16camera pairs and non-R/C fixed',units='integer micrometres',items=items,obstacles=obstacles,
 source_sha256={str(f.relative_to(root)):hashlib.sha256(f.read_bytes()).hexdigest() for f in [src/'joint-xy.json',src/'joint-xy-review.kicad_pcb']},
 allowed_faces=['F','B'],fixed_camera_supply_pairs=16,physical_qualified=False)
(out/'problem.json').write_text(json.dumps(problem,indent=2)+'\n')
print(len(items),'movable R/Cs;',sum(i['baseline'] is not None for i in items),'already placed;',len(anchors),'fixed envelopes')
