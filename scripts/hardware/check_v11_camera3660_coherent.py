#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Read back full schematic/native PCB and require exactly the reviewed camera delta."""
from pathlib import Path
import hashlib,json,re,xml.etree.ElementTree as ET
import pcbnew as p
from placement_rectangles import overlaps
from functional_placement import check_functional_solution
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/tactile-evpbb-candidate';O=R/'hardware/v10/research/camera3660-coherent-candidate'
manifest=json.loads((O/'manifest.json').read_text());d=json.loads((O/'whole-board-cp/problem.json').read_text());base=json.loads((S/'whole-board-cp/problem.json').read_text())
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
rows={r['ref']:r for r in json.loads((O/'design.json').read_text())}
for ref,f in fps.items():
    previous=old[ref]
    if ref in ['U703','J701']:previous.SetValue(rows[ref]['value'])
    assert native(f)==native(previous),ref
assert rows['U703']['value']=='TPS7A2015PDQNR'
assert rows['U703']['pins']=={'1':'CAM_DVDD','2':'GND','3':'CAM_CORE_EN','4':'MCU_3V3','5':'GND'}
assert rows['R701']['value']=='10k'
want={(ref,pin):net for ref,r in rows.items() for pin,net in r['pins'].items() if net is not None}
got={}
for ref,f in fps.items():
    for q in f.Pads():
        pin=q.GetNumber()
        if pin and rows[ref]['pins'][pin] is not None:
            assert q.GetNetname()==rows[ref]['pins'][pin],(ref,pin)
            got[ref,pin]=q.GetNetname()
assert got==want and len(want)==779
x=ET.parse(O/'candidate.net.xml').getroot();comps={v.attrib['ref']:v for v in x.findall('components/comp')};assert set(comps)==set(rows)
for ref,r in rows.items():assert comps[ref].findtext('value')==r['value'] and comps[ref].findtext('footprint')==r['footprint']
xml={}
for net in x.findall('nets/net'):
    for node in net.findall('node'):
        ref,pin=node.attrib['ref'],node.attrib['pin']
        if not ref.startswith('#') and rows[ref]['pins'][pin] is not None:xml[ref,pin]=net.attrib['name']
assert xml==want
assert not [v for s in json.loads((O/'reports/erc.json').read_text())['sheets'] for v in s['violations']]
for key in ['entries','fixed','exclusions','functional_points','functional_pairs','functional_gaps']:assert d[key]==base[key],key
for table in ['fp-lib-table','sym-lib-table']:
    for uri in re.findall(r'\(uri "([^"]+)"\)',(O/table).read_text()):assert Path(uri.replace('${KIPRJMOD}',str(O))).resolve().exists(),uri
h=json.loads((O/'whole-board-cp/initial-hint.json').read_text());assert h['problem_sha256']==hashlib.sha256((O/'whole-board-cp/problem.json').read_bytes()).hexdigest()
pairs=check_functional_solution(d,h);es={e['ref']:e for e in d['entries']};boxes=[];errors=[]
for v in h['placements']:
    e=es[v['ref']];o=e['options'][v['option']];x,y=v['x'],v['y']
    assert 2000<=x and 2000<=y and x+o['w']<=45000 and y+o['h']<=39000
    if e.get('region'):
        a,b,c,z=e['region'];assert a<=x and b<=y and x+o['w']<=c and y+o['h']<=z
    for q in o['members']+o['shadows']:
        a,b,c,z=q['rect'];rect=[a+x,b+y,c+x,z+y]
        assert not any(overlaps(rect,z) for z in d['exclusions'])
        assert not any(q['side']==z['side'] and overlaps(rect,z['rect']) for z in d['fixed'])
        for other in boxes:
            if q['side']==other['side'] and overlaps(rect,other['rect']):errors.append([q['ref'],other['ref']])
        boxes.append(dict(ref=q['ref'],side=q['side'],rect=rect))
assert len(errors)==5 and len(h['unplaced'])==128
report=dict(components=241,connected_pin_net_matches=779,ERC_violations=0,all_native_geometry_preserved=True,
 native_value_changes=['U703','J701'],camera_model=3660,camera_core_mV=1500,R701_10k_retained=True,
 full_fit_proven=False,module_qualified=False,connector_qualified=False,physical_test=False,
 geometry_same_as_previous=True,transferred_hint_overlaps=errors,transferred_hint_missing_entries=128,functional_rules=len(pairs),
 source_sha256={str(v.relative_to(R)):hashlib.sha256(v.read_bytes()).hexdigest() for v in [O/'rehber-pico1.kicad_pcb',O/'whole-board-cp/problem.json',O/'manifest.json',Path(__file__)]})
(O/'reports/candidate-check.json').write_text(json.dumps(report,indent=2)+'\n')
print('241parts/779pin-nets/ERC0; U7031.5V, physical geometry unchanged; transferred hint still5overlaps,128missing; NOT fullfit.')
