#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Read back every remaining pad/net and explicitly authorize the four deletions."""
from pathlib import Path
import copy,csv,hashlib,json,math,xml.etree.ElementTree as ET
import pcbnew
from kicad_sexpr import parse,children,child
from audit_whole_placement import audit

R=Path(__file__).resolve().parents[2]
S=R/'hardware/v10/research/speaker-metadata-corrected'
P=R/'hardware/v10/research/charger-flexible-bootstrap/whole-board-cp'
O=R/'hardware/v10/research/bias-consolidation'
drop={'R109','R110','R207','R208'};changed={'R502','R504','R607','R609'}
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
manifest=json.loads((O/'manifest.json').read_text())
for name,digest in manifest['source_sha256'].items():assert sha(R/name)==digest,name
before={r['ref']:r for r in json.loads((S/'design.json').read_text())}
after={r['ref']:r for r in json.loads((O/'design.json').read_text())}
assert set(after)==set(before)-drop and len(after)==237
for ref,row in after.items():
    want=copy.deepcopy(before[ref])
    if ref in changed:
        assert row['value']=='30.1k 0.5%' and 'ERJ1RHD3012C' in row['note']
        for key in ['value','note','source']:want[key]=row[key]
    assert row==want,ref
for old,series,local,fet,net in [('R207','R501','R502','Q501','MOTOR_L_PWM'),
 ('R208','R503','R504','Q502','MOTOR_R_PWM'),('R109','R606','R607','Q601','MODEM_KEY_CMD'),
 ('R110','R608','R609','Q602','MODEM_RESET_CMD')]:
    gate=after[fet]['pins']['1']
    assert before[old]['pins']=={'1':net,'2':'GND'} and before[old]['value']=='100k'
    assert after[series]['pins']=={'1':net,'2':gate} and after[series]['value']=='330R'
    assert after[local]['pins']=={'1':gate,'2':'GND'}
    assert after[fet]['pins']['2']=='GND'

with (O/'bom.csv').open() as f:bom={r['ref']:r for r in csv.DictReader(f)}
assert set(bom)==set(after)
for ref,row in after.items():assert bom[ref]=={k:row.get(k,'') for k in bom[ref]}

def footprints(tree):return {next(p[2] for p in children(f,'property') if p[1]=='Reference'):f for f in children(tree,'footprint')}
a=parse((S/'rehber-pico1.kicad_pcb').read_text());b=parse((O/'rehber-pico1.kicad_pcb').read_text())
fa,fb=footprints(a),footprints(b)
for ref in drop:a.remove(fa[ref])
for ref in changed:
    old={p[1]:p for p in children(fa[ref],'property')};new={p[1]:p for p in children(fb[ref],'property')}
    for key in ['Value','Datasheet','Description']:
        assert new[key][2]==after[ref][dict(Value='value',Datasheet='source',Description='note')[key]]
        new[key][2]=old[key][2]
assert a==b,'An unrelated native PCB token changed'

for path in S.glob('*.kicad_sch'):
    a=parse(path.read_text());b=parse((O/path.name).read_text())
    for s in children(b,'symbol'):
        props={p[1]:p for p in children(s,'property')};ref=props['Reference'][2]
        if ref in changed:
            assert props['Value'][2]==after[ref]['value'] and props['Datasheet'][2]==after[ref]['source']
            props['Value'][2]=before[ref]['value'];props['Datasheet'][2]=before[ref].get('source','')
    ids=set(manifest['removed_schematic_uuids'].get(path.name,[]))
    for s in list(a):
        if isinstance(s,list) and children(s,'uuid') and child(s,'uuid')[1] in ids:a.remove(s)
    assert a==b,path.name

board=pcbnew.LoadBoard(str(O/'rehber-pico1.kicad_pcb'));assert board
fps={f.GetReference():f for f in board.GetFootprints()}
assert set(fps)==set(after) and len(board.GetTracks())==0
want={(ref,pin):net for ref,row in after.items() for pin,net in row['pins'].items() if net is not None}
got={(ref,p.GetNumber()):p.GetNetname() for ref,f in fps.items() for p in f.Pads()
     if p.GetNumber() and after[ref]['pins'][p.GetNumber()] is not None}
assert want==got and len(got)==771
xml=ET.parse(O/'candidate.net.xml').getroot();comps={c.attrib['ref']:c for c in xml.findall('components/comp')}
assert set(comps)==set(after)
for ref,row in after.items():
    assert comps[ref].findtext('value')==row['value']
    assert comps[ref].findtext('footprint')==row['footprint']
got={}
for net in xml.findall('nets/net'):
    for n in net.findall('node'):
        key=(n.attrib['ref'],n.attrib['pin'])
        if key in want:got[key]=net.attrib['name']
assert got==want
assert not [v for s in json.loads((O/'reports/erc.json').read_text())['sheets'] for v in s['violations']]

old=json.loads((P/'problem.json').read_text());new=json.loads((O/'problem.json').read_text())
assert new['entries']==[e for e in old['entries'] if e['ref'] not in drop]
assert sum(not e['mandatory'] for e in new['entries'])==124
for key in ['fixed','exclusions','functional_points','functional_pairs','functional_gaps','hard_nonoverlap_pairs','functional_clusters']:
    assert new[key]==old[key],key
seed=json.loads((O/'seed.json').read_text());hint=json.loads((P/'joint-hint.json').read_text())
assert seed['problem_sha256']==sha(O/'problem.json')
assert seed['placements']==[p for p in hint['placements'] if p['ref'] not in drop]
checked=audit(new,seed['placements'])
assert checked['violations']==seed['violations'] and len(checked['violations'])==62
assert len(checked['functional_pairs'])==8
files=[Path(__file__),O/'manifest.json',O/'design.json',O/'bom.csv',O/'rehber-pico1.kicad_pcb',O/'candidate.net.xml',O/'problem.json',O/'seed.json',O/'reports/erc.json']+list(O.glob('*.kicad_sch'))
report=dict(components=237,connected_pin_nets=771,removed_refs=sorted(drop),changed_value_refs=sorted(changed),
    surviving_native_geometry_unchanged=True,unrelated_schematic_objects_unchanged=True,ERC_violations=0,tracks=0,
    placement_entries=179,independent_RC=124,functional_rules=8,hard_pairs=3,remaining_overlaps=62,
    overlap_area_mm2=sum(v['area_um2'] for v in checked['violations'])/1e6,
    full_fit_proven=False,electrical_qualified=False,physical_test=False,
    source_sha256={str(p.relative_to(R)):sha(p) for p in files})
(O/'reports/check.json').write_text(json.dumps(report,indent=2)+'\n')
print('237 parts /771 pin-nets /ERC0; exact four deletions and four value changes verified.62 overlaps remain.')
