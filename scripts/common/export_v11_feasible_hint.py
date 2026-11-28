#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Match saved native-placement geometry to solver options and audit the hint."""
from pathlib import Path
import argparse, hashlib, json
from review_folder import select_review_folder
from functional_placement import check_functional_solution

ap = argparse.ArgumentParser()
ap.add_argument('--review-folder', default='power-groups-compact')
ap.add_argument('--output', default='verified-feasible-hint.json')
args = ap.parse_args()
assert Path(args.output).name == args.output
root = Path(__file__).resolve().parents[2]
folder = select_review_folder(root, None, args.review_folder)
problem = folder/'whole-board-cp/problem.json'
report = folder/'joint-placement/joint-xy.json'
d = json.loads(problem.read_text())
data = json.loads(report.read_text())
rows = {a['ref']: a for a in data['placements']}
placements = []
boxes = list(d['fixed'])
def overlap(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]
def shifted(rect, x, y):
    return [rect[0]+x, rect[1]+y, rect[2]+x, rect[3]+y]
for a in d['entries']:
    ref = a['ref']
    if ref not in rows:
        assert not a['mandatory'], ref
        continue
    matches = []
    for i, o in enumerate(a['options']):
        parent = next(m for m in o['members'] if m['ref'] == ref)
        x = rows[ref]['rect'][0]-parent['rect'][0]
        y = rows[ref]['rect'][1]-parent['rect'][1]
        valid = True
        for m in o['members']:
            row = rows.get(m['ref'])
            if row is None or row['rect'] != shifted(m['rect'],x,y) or row['side'] != m['side']:
                valid = False; break
            angle, expected = row.get('absolute_angle'), m.get('absolute_angle')
            if angle is not None and expected is not None and abs((angle-expected+180)%360-180) > 1e-6:
                valid = False; break
        if valid:
            matches.append((i,x,y))
    assert matches, ref
    i,x,y = matches[0]; o = a['options'][i]
    assert 2000 <= x and x+o['w'] <= 45000 and 2000 <= y and y+o['h'] <= 39000
    if a.get('region'):
        rx,ry,rx2,ry2 = a['region']
        assert rx <= x and ry <= y and x+o['w'] <= rx2 and y+o['h'] <= ry2
    placements.append(dict(ref=ref, x=x, y=y, option=i))
    for m in o['members']+o['shadows']:
        rect = shifted(m['rect'],x,y)
        assert 2000 <= rect[0] < rect[2] <= 45000 and 2000 <= rect[1] < rect[3] <= 39000
        assert not any(overlap(rect,z) for z in d['exclusions']), ref
        boxes.append(dict(ref=m['ref'], side=m['side'], rect=rect))
for i,a in enumerate(boxes):
    for b in boxes[i+1:]:
        assert a['side'] != b['side'] or not overlap(a['rect'],b['rect']), (a['ref'],b['ref'])
known = {a['ref'] for a in placements}
r = dict(problem_sha256=hashlib.sha256(problem.read_bytes()).hexdigest(),
    source_report_sha256=hashlib.sha256(report.read_bytes()).hexdigest(),
    placements=placements, unplaced=sorted({a['ref'] for a in d['entries']}-known),
    all_mandatory_present=True, matched_native_angles=True,
    independently_checked_expanded_boxes=len(boxes),
    full_fit_proven=False, physical_test=False)
check_functional_solution(d,r)
(problem.parent/args.output).write_text(json.dumps(r,indent=2)+'\n')
print(len(placements),'matched entries;',len(r['unplaced']),'outside; expanded boxes PASS')
