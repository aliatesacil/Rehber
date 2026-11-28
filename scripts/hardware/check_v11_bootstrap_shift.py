#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Saved-board circuit preservation, bootstrap placement and seed clearance."""
from pathlib import Path
import hashlib, json, math, re, xml.etree.ElementTree as ET
import pcbnew as p
from placement_rectangles import overlaps
R=Path(__file__).resolve().parents[2]
S=R/'hardware/v10/research/audio-wlp-candidate'
O=R/'hardware/v10/research/bootstrap-shift-candidate'
b,old=[p.LoadBoard(str(folder/'rehber-pico1.kicad_pcb')) for folder in [O,S]]
fps,prior=[{f.GetReference():f for f in board.GetFootprints()} for board in [b,old]]
assert set(fps)==set(prior) and len(fps)==241
def graphic(g):
    if isinstance(g,p.PCB_TEXT):
        return ('text',g.GetText(),tuple(g.GetPosition()),tuple(g.GetTextSize()),g.GetLayer(),g.GetTextAngle().AsDegrees()%180)
    return ('shape',g.GetShape(),tuple(g.GetStart()),tuple(g.GetEnd()),g.GetLayer(),g.GetWidth())
def signature(f):
    return (str(f.GetFPID().GetLibNickname()),str(f.GetFPID().GetLibItemName()),f.GetValue(),tuple(f.GetPosition()),f.GetLayer(),f.GetOrientationDegrees(),sorted((q.GetNumber(),q.GetNetname(),tuple(q.GetPosition()),tuple(q.GetSize()),tuple(q.GetDrillSize()),q.GetShape(),q.GetAttribute(),q.GetLayerSet().FmtHex(),q.GetLocalSolderMaskMargin(),q.GetLocalSolderPasteMargin()) for q in f.Pads()),sorted(graphic(g) for g in f.GraphicalItems()))
for ref in set(fps)-{'C1'}:
    assert signature(fps[ref])==signature(prior[ref]),ref
c=fps['C1'].Duplicate();c.Move(p.VECTOR2I(0,p.FromMM(-.4)))
assert signature(c)==signature(prior['C1'])
assert not list(b.GetTracks()) and not list(b.Zones())
assert (O/'design.json').read_bytes()==(S/'design.json').read_bytes()
for path in S.glob('*.kicad_sch'):
    assert path.read_bytes()==(O/path.name).read_bytes()
rows={r['ref']:r for r in json.loads((O/'design.json').read_text())}
want={(ref,pin):net for ref,r in rows.items() for pin,net in r['pins'].items() if net is not None}
got={(ref,q.GetNumber()):q.GetNetname() for ref,f in fps.items() for q in f.Pads() if q.GetNumber() and rows[ref]['pins'][q.GetNumber()] is not None}
assert got==want and len(want)==779
xml=ET.parse(O/'candidate.net.xml').getroot();schema={}
for net in xml.findall('nets/net'):
    for node in net.findall('node'):
        ref,pin=node.attrib['ref'],node.attrib['pin']
        if not ref.startswith('#') and rows[ref]['pins'][pin] is not None:
            schema[ref,pin]=net.attrib['name']
assert schema==want
assert not [v for s in json.loads((O/'reports/erc.json').read_text())['sheets'] for v in s['violations']]
for name in ['fp-lib-table','sym-lib-table']:
    for uri in re.findall(r'\(uri "([^"]+)"\)',(O/name).read_text()):
        assert Path(uri.replace('${KIPRJMOD}',str(O))).resolve().exists(),uri
rules=json.loads((R/'hardware/v10/research/power-groups-compact/cells.json').read_text())
pairs=[]
for cell in rules['cells']:
    for rule in cell['pair_rules']:
        a,c=fps[rule['from_ref']],fps[rule['to_ref']]
        aps=[q for q in a.Pads() if q.GetNumber() in rule['from_pins']]
        cps=[q for q in c.Pads() if q.GetNumber()==rule['to_pin']]
        assert aps and cps and all(q.GetNetname()==rule['net'] for q in aps+cps)
        distance=min(math.hypot(p.ToMM(q.GetPosition().x-z.GetPosition().x),p.ToMM(q.GetPosition().y-z.GetPosition().y)) for q in aps for z in cps)
        assert distance<=rule['XY_limit_mm']+1e-6
        assert (a.GetLayer()!=c.GetLayer())==rule['opposite_face']
        pairs.append(dict(**rule,actual_distance_mm=distance))
assert len(pairs)==30
dist={(r['to_ref'],r['to_pin']):r['actual_distance_mm'] for r in pairs}
assert dist['C25','1']<dist['C4','1']
assert dist['C12','1']<min(dist[ref,'1'] for ref in ['C9','C10','C11'])
d,base=[json.loads((folder/'whole-board-cp/problem.json').read_text()) for folder in [O,S]]
es={e['ref']:e for e in d['entries']}
for key in ['fixed','exclusions','functional_points','functional_pairs','functional_gaps']:
    assert d[key]==base[key]
for oldentry in base['entries']:
    entry=es[oldentry['ref']]
    if entry['ref']!='U1':
        assert entry==oldentry
        continue
    for o,prev in zip(entry['options'],oldentry['options']):
        assert {k:v for k,v in o.items() if k!='members'}=={k:v for k,v in prev.items() if k!='members'}
        moves=[(0,-400),(-400,0),(0,400),(400,0)]
        dx,dy=moves[o['rotation']]
        for member,previous in zip(o['members'],prev['members']):
            if member['ref']!='C1':
                assert member==previous
            else:
                assert member['rect']==[previous['rect'][0]+dx,previous['rect'][1]+dy,previous['rect'][2]+dx,previous['rect'][3]+dy]
anchor=json.loads((O/'whole-board-cp/audio-layout-anchor.json').read_text())
occupied=list(d['fixed']);clearance=None
for v in anchor['placements']:
    o=es[v['ref']]['options'][v['option']]
    for member in o['members']+o['shadows']:
        rect=[member['rect'][0]+v['x'],member['rect'][1]+v['y'],member['rect'][2]+v['x'],member['rect'][3]+v['y']]
        assert 2000<=rect[0]<rect[2]<=45000 and 2000<=rect[1]<rect[3]<=39000
        assert not any(overlaps(rect,x) for x in d['exclusions'])
        for other in occupied:
            assert member['side']!=other['side'] or not overlaps(rect,other['rect']),(member['ref'],other['ref'])
        occupied.append(dict(ref=member['ref'],rect=rect,side=member['side']))
        if member['ref']=='C1':
            camera=next(x for x in d['fixed'] if x['ref']=='CAM_NECK')
            clearance=rect[1]-camera['rect'][3]
assert clearance==100
report=dict(components=241,connected_pin_net_matches=779,unchanged_native_refs=240,changed_refs=['C1'],
            schematic_bytes_preserved=True,ERC_violations=0,bootstrap_opposite_face=True,power_pairs=pairs,
            pair_limit_scope='Project XY proximity checks, not manufacturer limits or routed impedances',
            seed_C1_camera_reservation_gap_um=clearance,seed_anchor_groups=len(anchor['placements']),
            full_fit_proven=False,routing_proven=False,physical_test=False,
            source_sha256={str(path.relative_to(R)):hashlib.sha256(path.read_bytes()).hexdigest() for path in [O/'rehber-pico1.kicad_pcb',O/'whole-board-cp/problem.json',Path(__file__)]})
(O/'reports/candidate-check.json').write_text(json.dumps(report,indent=2)+'\n')
print('241parts / 779pin-nets / 30power pairs PASS; C1 only shifted; seed camera gap100um. Full fit/routing NOT proven.')
