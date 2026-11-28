#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independently audit saved EVPBB native lands, complete netlist and model delta."""
from pathlib import Path
import hashlib,json,math,re,xml.etree.ElementTree as ET
import pcbnew as p
from kicad_sexpr import parse,children,child
R=Path(__file__).resolve().parents[2]
S=R/'hardware/v10/research/precision-probe-candidate'
O=R/'hardware/v10/research/tactile-evpbb-candidate'
manifest=json.loads((O/'manifest.json').read_text());refs={'SW201','SW202'}
d=json.loads((O/'whole-board-cp/problem.json').read_text());base=json.loads((S/'whole-board-cp/problem.json').read_text())
for sources in [manifest['source_sha256'],d['source_sha256']]:
    for path,sha in sources.items():assert hashlib.sha256((R/path).read_bytes()).hexdigest()==sha,path
boards=[p.LoadBoard(str(folder/'rehber-pico1.kicad_pcb')) for folder in [O,S]]
fps,old=[{f.GetReference():f for f in b.GetFootprints()} for b in boards]
assert set(fps)==set(old) and len(fps)==241
def native(f):
    graphics=[]
    for g in f.GraphicalItems():
        if isinstance(g,p.PCB_TEXT):graphics.append(('text',g.GetText(),tuple(g.GetPosition()),tuple(g.GetTextSize()),g.GetLayer(),g.GetTextAngle().AsDegrees()%180))
        else:graphics.append(('shape',g.GetShape(),tuple(g.GetStart()),tuple(g.GetEnd()),g.GetLayer(),g.GetWidth()))
    return (str(f.GetFPID().GetLibNickname()),str(f.GetFPID().GetLibItemName()),f.GetValue(),tuple(f.GetPosition()),f.GetLayer(),f.GetOrientationDegrees(),sorted((q.GetNumber(),q.GetNetname(),tuple(q.GetPosition()),tuple(q.GetSize()),tuple(q.GetDrillSize()),q.GetShape(),q.GetAttribute(),q.GetLayerSet().FmtHex(),q.GetLocalSolderMaskMargin(),q.GetLocalSolderPasteMargin()) for q in f.Pads()),sorted(graphics))
for ref in set(fps)-refs:assert native(fps[ref])==native(old[ref]),ref
rows={r['ref']:r for r in json.loads((O/'design.json').read_text())}
want={(ref,pin):net for ref,r in rows.items() for pin,net in r['pins'].items() if net is not None}
got={}
for ref,f in fps.items():
    for q in f.Pads():
        pin=q.GetNumber()
        if pin and rows[ref]['pins'][pin] is not None:
            assert q.GetNetname()==rows[ref]['pins'][pin],(ref,pin)
            got[ref,pin]=q.GetNetname()
assert got==want and len(want)==779
for ref in refs:
    f=fps[ref];prev=old[ref]
    assert tuple(f.GetPosition())==tuple(prev.GetPosition()) and f.GetLayer()==prev.GetLayer() and f.GetOrientationDegrees()==prev.GetOrientationDegrees()
    assert f.GetValue()==rows[ref]['value'] and len(list(f.Pads()))==4
    copy=p.FootprintLoad(str(O/'RehberTactile.pretty'),'Panasonic_EVPBB1AAE000')
    expected={('1',-1325000,-375000),('1',-1325000,375000),('2',1325000,-375000),('2',1325000,375000)}
    actual={(q.GetNumber(),q.GetPosition().x,q.GetPosition().y) for q in copy.Pads()};assert actual==expected
    for q in copy.Pads():
        assert tuple(q.GetSize())==(550000,550000) and q.GetLocalSolderPasteMargin()==-50000 and q.GetLocalSolderMaskMargin()==25000
        assert q.GetShape()==p.PAD_SHAPE_RECT and q.GetLayerSet().Contains(p.F_Paste)
    for angle in [0,90]:
        copy.SetOrientationDegrees(angle)
        g=next(g for g in copy.GraphicalItems() if g.GetLayer()==p.F_CrtYd);bb=g.GetBoundingBox()
        target=(3750000,2450000) if angle==0 else (2450000,3750000)
        assert abs(bb.GetWidth()-target[0])<=2 and abs(bb.GetHeight()-target[1])<=2
# Check saved native board pad dimensions and local coordinates, not only library.
board_tree=parse((O/'rehber-pico1.kicad_pcb').read_text())
for fp in children(board_tree,'footprint'):
    props={q[1]:q[2] for q in children(fp,'property')}
    if props.get('Reference') not in refs:continue
    pads=children(fp,'pad');assert len(pads)==4
    assert {(q[1],float(child(q,'at')[1]),float(child(q,'at')[2])) for q in pads}=={('1',-1.325,-.375),('1',-1.325,.375),('2',1.325,-.375),('2',1.325,.375)}
    for q in pads:
        assert list(map(float,child(q,'size')[1:]))==[.55,.55]
        assert float(child(q,'solder_paste_margin')[1])==-.05
    zones=children(fp,'zone');assert len(zones)==1
    keep={q[0]:q[1] for q in child(zones[0],'keepout')[1:]}
    assert all(keep[k]=='not_allowed' for k in ['tracks','vias','pads','copperpour'])
    pts=child(child(zones[0],'polygon'),'pts')[1:]
    at=list(map(float,child(fp,'at')[1:]));cx,cy=at[:2];angle=math.radians(at[2] if len(at)>2 else 0)
    expected=[(round(cx+math.cos(angle)*x+math.sin(angle)*y,6),round(cy-math.sin(angle)*x+math.cos(angle)*y,6)) for x,y in [(-1,-.8),(1,-.8),(1,.8),(-1,.8)]]
    assert [tuple(map(float,v[1:])) for v in pts]==expected
x=ET.parse(O/'candidate.net.xml').getroot();comps={v.attrib['ref']:v for v in x.findall('components/comp')};assert set(comps)==set(rows)
for ref,r in rows.items():assert comps[ref].findtext('footprint')==r['footprint'] and comps[ref].findtext('value')==r['value']
xml={}
for net in x.findall('nets/net'):
    for node in net.findall('node'):
        ref,pin=node.attrib['ref'],node.attrib['pin']
        if not ref.startswith('#') and rows[ref]['pins'][pin] is not None:xml[ref,pin]=net.attrib['name']
assert xml==want
assert not [v for s in json.loads((O/'reports/erc.json').read_text())['sheets'] for v in s['violations']]
for key in ['fixed','exclusions','functional_points','functional_pairs','functional_gaps']:assert d[key]==base[key]
oldentries={e['ref']:e for e in base['entries']};assert len(d['entries'])==len(oldentries)==183
for e in d['entries']:
    if e['ref'] not in refs:assert e==oldentries[e['ref']];continue
    for index,o in enumerate(e['options']):
        w,h=(3754,2454) if index==0 else (2454,3754)
        assert (o['w'],o['h'])==(w,h) and o['members'][0]['rect']==[0,0,w,h] and not o['shadows'] and len(o['members'])==1
        assert o['side']=='F' and o['rotation']==index
for table in ['fp-lib-table','sym-lib-table']:
    for uri in re.findall(r'\(uri "([^"]+)"\)',(O/table).read_text()):assert Path(uri.replace('${KIPRJMOD}',str(O))).resolve().exists(),uri
# Conservative 3.6V rail and -1% resistor: contact transient below 20mA rating.
peak_mA=3.6/(330*.99)*1000;assert peak_mA<20
steady_mA=3.3/(10000+330)*1000;assert .01<steady_mA<20
report=dict(components=241,connected_pin_net_matches=779,unchanged_native_refs=239,changed_switches=2,physical_terminals_per_switch=4,logical_contacts_per_switch=2,ERC_violations=0,
 reserved_area_saving_mm2=2*(4.754*3.254-3.754*2.454),peak_at_3p6V_minus1pct_330R_mA=peak_mA,nominal_steady_mA=steady_mA,
 wake_switch_preserved=True,central_exposed_copper_vias_prohibited=True,full_fit_proven=False,actuator_qualified=False,physical_test=False,
 source_sha256={str(v.relative_to(R)):hashlib.sha256(v.read_bytes()).hexdigest() for v in [O/'rehber-pico1.kicad_pcb',O/'whole-board-cp/problem.json',O/'manifest.json',Path(__file__)]})
(O/'reports/candidate-check.json').write_text(json.dumps(report,indent=2)+'\n')
print('241parts / 779pin-nets / 239unchanged native / ERC0 PASS; 12.5144mm2 saved; full fit and actuators NOT qualified.')
