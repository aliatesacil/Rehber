#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent saved KiCad and XML net/pad audit plus fixture-budget arithmetic."""
from pathlib import Path
import hashlib,json,math,re,xml.etree.ElementTree as ET
import pcbnew as p
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/bootstrap-shift-candidate';O=R/'hardware/v10/research/precision-probe-candidate'
manifest=json.loads((O/'manifest.json').read_text());refs=set(manifest['changed_refs']);d=json.loads((O/'whole-board-cp/problem.json').read_text());base=json.loads((S/'whole-board-cp/problem.json').read_text())
for sources in [manifest['source_sha256'],d['source_sha256']]:
    for path,sha in sources.items():assert hashlib.sha256((R/path).read_bytes()).hexdigest()==sha,path
boards=[p.LoadBoard(str(f/'rehber-pico1.kicad_pcb')) for f in [O,S]];fps,old=[{f.GetReference():f for f in b.GetFootprints()} for b in boards]
assert set(fps)==set(old) and len(fps)==241
def native(f):
    graphics=[]
    for g in f.GraphicalItems():
        if isinstance(g,p.PCB_TEXT):graphics.append(('text',g.GetText(),tuple(g.GetPosition()),tuple(g.GetTextSize()),g.GetLayer(),g.GetTextAngle().AsDegrees()%180))
        else:graphics.append(('shape',g.GetShape(),tuple(g.GetStart()),tuple(g.GetEnd()),g.GetLayer(),g.GetWidth()))
    return (str(f.GetFPID().GetLibNickname()),str(f.GetFPID().GetLibItemName()),f.GetValue(),tuple(f.GetPosition()),f.GetLayer(),f.GetOrientationDegrees(),sorted((q.GetNumber(),q.GetNetname(),tuple(q.GetPosition()),tuple(q.GetSize()),tuple(q.GetDrillSize()),q.GetShape(),q.GetAttribute(),q.GetLayerSet().FmtHex(),q.GetLocalSolderMaskMargin(),q.GetLocalSolderPasteMargin()) for q in f.Pads()),sorted(graphics))
for ref in set(fps)-refs:assert native(fps[ref])==native(old[ref]),ref
for ref in refs:
    f,previous=fps[ref],old[ref];q=list(f.Pads());pq=list(previous.Pads());assert len(q)==len(pq)==1;q,pq=q[0],pq[0]
    assert f.GetValue()==previous.GetValue() and tuple(f.GetPosition())==tuple(previous.GetPosition()) and f.GetLayer()==previous.GetLayer() and f.GetOrientationDegrees()==previous.GetOrientationDegrees()
    assert q.GetNumber()==pq.GetNumber()=='1' and q.GetNetname()==pq.GetNetname() and tuple(q.GetPosition())==tuple(pq.GetPosition())
    assert tuple(q.GetSize())==tuple(pq.GetSize())==(1000000,1000000) and q.GetShape()==pq.GetShape()==p.PAD_SHAPE_CIRCLE
    assert q.GetLayerSet().FmtHex()==pq.GetLayerSet().FmtHex() and not q.GetLayerSet().Contains(p.F_Paste) and not q.GetLayerSet().Contains(p.B_Paste)
    assert q.GetLocalSolderMaskMargin()==50000
    circles=[g for g in f.GraphicalItems() if g.GetLayer() in [p.F_CrtYd,p.B_CrtYd]];assert len(circles)==1
    c=circles[0];assert c.GetShape()==p.SHAPE_T_CIRCLE and c.GetRadius()==750000 and c.GetWidth()==50000
    bb=c.GetBoundingBox();assert abs(bb.GetWidth()-1550000)<=2 and abs(bb.GetHeight()-1550000)<=2
    assert not [g for g in f.GraphicalItems() if g.GetLayer() in [p.F_SilkS,p.B_SilkS]]
rows={v['ref']:v for v in json.loads((O/'design.json').read_text())};want={(ref,pin):net for ref,v in rows.items() for pin,net in v['pins'].items() if net is not None}
got={(ref,q.GetNumber()):q.GetNetname() for ref,f in fps.items() for q in f.Pads() if q.GetNumber() and rows[ref]['pins'][q.GetNumber()] is not None};assert got==want and len(want)==779
x=ET.parse(O/'candidate.net.xml').getroot();xml={}
comps={v.attrib['ref']:v for v in x.findall('components/comp')};assert set(comps)==set(rows)
for ref,v in rows.items():assert comps[ref].findtext('footprint')==v['footprint'] and comps[ref].findtext('value')==v['value']
for net in x.findall('nets/net'):
    for node in net.findall('node'):
        ref,pin=node.attrib['ref'],node.attrib['pin']
        if not ref.startswith('#') and rows[ref]['pins'][pin] is not None:xml[ref,pin]=net.attrib['name']
assert xml==want
assert not [v for s in json.loads((O/'reports/erc.json').read_text())['sheets'] for v in s['violations']]
for key in ['fixed','exclusions','functional_points','functional_pairs','functional_gaps']:assert d[key]==base[key]
oldentries={e['ref']:e for e in base['entries']};newentries={e['ref']:e for e in d['entries']};assert set(newentries)==set(oldentries)
for ref,e in newentries.items():
    if ref not in refs:assert e==oldentries[ref];continue
    for o,prev in zip(e['options'],oldentries[ref]['options']):
        assert o['w']==o['h']==1554 and len(o['members'])==1 and not o['shadows']
        assert o['side']==prev['side'] and o['rotation']==prev['rotation'] and o['members'][0]['rect']==[0,0,1554,1554]
        assert o['members'][0]['side']==prev['members'][0]['side'] and o['members'][0]['absolute_angle']==prev['members'][0]['absolute_angle']
s=json.loads((O/'source.json').read_text());total=math.hypot(.05,.05)+.075+.05;assert total<.2
assert abs(s['allocated_worst_case_radial_alignment_mm']-total)<1e-12
assert abs((1-.5)/2-.2-.05)<1e-12 and .78+2*.2<1.5 and 1.554>1.27
assert s['project_support_design_load_N']==9*2*1.5
for table in ['fp-lib-table','sym-lib-table']:
    for uri in re.findall(r'\(uri "([^"]+)"\)',(O/table).read_text()):assert Path(uri.replace('${KIPRJMOD}',str(O))).resolve().exists(),uri
report=dict(components=241,connected_pin_net_matches=779,unchanged_native_refs=232,modified_testpads=9,one_mm_copper_centres_nets_preserved=True,no_paste=True,mask_diameter_mm=1.1,ERC_violations=0,reserved_area_saving_mm2=9*(2.054**2-1.554**2),worst_case_radial_budget_mm=total,design_limit_mm=.2,capture_margin_at_limit_mm=.05,fixture_qualified=False,USB_high_speed_qualified=False,full_fit_proven=False,physical_test=False,source_sha256={str(v.relative_to(R)):hashlib.sha256(v.read_bytes()).hexdigest() for v in [O/'rehber-pico1.kicad_pcb',O/'whole-board-cp/problem.json',O/'source.json',Path(__file__)]})
(O/'reports/candidate-check.json').write_text(json.dumps(report,indent=2)+'\n');print('241parts/779pin-nets/232unchangednative/9preserved1mmcontacts/ERC0 PASS;conditional16.236mm2 saving;fixture/fullfit NOT proven.')
