#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Read actual saved pad geometry, independently of the placement helper."""
from pathlib import Path
from review_folder import select_review_folder
import hashlib, json, math
import pcbnew as p

root = Path(__file__).resolve().parents[2]
import argparse
ap=argparse.ArgumentParser();ap.add_argument('--power-groups',action='store_true');ap.add_argument('--compact-charger','--compact-power',dest='compact_charger',action='store_true');ap.add_argument('--review-folder');args=ap.parse_args()
if args.compact_charger:args.power_groups=True
folder = root/('hardware/v10/research/power-groups-compact' if args.compact_charger else 'hardware/v10/research/power-groups' if args.power_groups else 'hardware/v10/research/lte-bypass-packing')
folder=select_review_folder(root,folder,args.review_folder)
oldpath = root/'hardware/v10/research/camera-ldo-packing/joint-placement/joint-xy-review.kicad_pcb'
newpath = folder/'joint-placement/joint-xy-review.kicad_pcb'
boards = [p.LoadBoard(str(path)) for path in (oldpath, newpath)]
fps = [{f.GetReference(): f for f in b.GetFootprints()} for b in boards]
data = json.loads((newpath.parent/'joint-xy.json').read_text())
rows = {a['ref']: a for a in data['placements']}

def point(pad):
    return [p.ToMM(pad.GetPosition().x)-100, p.ToMM(pad.GetPosition().y)-100]

def pads(f):
    return {q.GetNumber(): q for q in f.Pads() if q.GetNumber()}

def modem_signature(f):
    return sorted((q.GetNumber(), q.GetNetname(), q.GetPosition().x,
                   q.GetPosition().y, q.GetSize().x, q.GetSize().y,
                   q.GetOrientationDegrees(), q.GetLayerSet().FmtHex()) for q in f.Pads())

assert set(fps[0]) == set(fps[1]) and len(fps[1]) == 254
assert modem_signature(fps[0]['U601']) == modem_signature(fps[1]['U601'])
assert len(pads(fps[1]['U601'])) == 109
assert fps[1]['U601'].GetLayer() == p.F_Cu
assert fps[1]['U201'].GetLayer() == p.B_Cu and 'U201' in rows
assert not rows['U201']['fixed']
modem = pads(fps[1]['U601'])
assert [modem[n].GetNetname() for n in ['42','43']] == ['LTE_3V8']*2
checks = []
for ref, value, limit in [('C15','47uF 6.3V',2.5), ('C16','47uF 6.3V',2.5),
                          ('C17','47uF 6.3V',2.5), ('C601','100nF 10V',1.6),
                          ('C602','33pF C0G',1.6), ('C603','10pF C0G',1.6)]:
    f = fps[1][ref]; pp = pads(f)
    assert f.GetValue() == value == fps[0][ref].GetValue()
    assert (f.GetFPID().GetLibNickname(),f.GetFPID().GetLibItemName()) == (fps[0][ref].GetFPID().GetLibNickname(),fps[0][ref].GetFPID().GetLibItemName())
    assert {n: q.GetNetname() for n,q in pp.items()} == {'1':'LTE_3V8','2':'GND'}
    assert f.GetLayer() == p.B_Cu and rows[ref]['fixed'] and rows[ref]['side'] == 'B'
    near = min(['42','43'], key=lambda n: math.dist(point(pp['1']),point(modem[n])))
    distance = math.dist(point(pp['1']),point(modem[near]))
    assert distance <= limit, (ref,distance,limit)
    previous = min(math.dist(point(pads(fps[0][ref])['1']),point(modem[n])) for n in ['42','43'])
    checks.append(dict(ref=ref, value=value, positive_pad_XY_mm=point(pp['1']),
                       nearest_VBAT_pin=near, pad_XY_distance_mm=distance,
                       design_limit_mm=limit, previous_pad_XY_distance_mm=previous,
                       previous_position_inside=ref in {r['ref'] for r in json.loads((oldpath.parent/'joint-xy.json').read_text())['placements']}))
assert not list(boards[1].GetTracks()) and not list(boards[1].Zones())
report = dict(scope='Six native backside capacitor pads to front-side VBAT42/43; XY only',
              modem_pads_unchanged=109, required_caps_inside=6, checks=checks,
              MCU_old_XY_mm=[p.ToMM(fps[0]['U201'].GetPosition().x)-100,p.ToMM(fps[0]['U201'].GetPosition().y)-100],
              MCU_new_XY_mm=[p.ToMM(fps[1]['U201'].GetPosition().x)-100,p.ToMM(fps[1]['U201'].GetPosition().y)-100],
              MCU_old_mechanical_envelope_stale=True,
              effective_capacitance_qualified=False, numeric_limit_from_manufacturer=False,
              trace_length_or_loop_impedance_qualified=False, via_paths_reserved=False,
              full_height_qualified=False, full_fit_proven=False, physical_test=False,
              source_sha256={str(path.relative_to(root)):hashlib.sha256(path.read_bytes()).hexdigest() for path in [oldpath,newpath]})
(folder/'lte-bypass-check.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
