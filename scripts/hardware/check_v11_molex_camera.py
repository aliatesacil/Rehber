#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Read actual schematic nets and copper lands; do not certify camera mating."""
from pathlib import Path
import hashlib,json,subprocess,xml.etree.ElementTree as ET
import pcbnew as p
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/molex-camera-candidate';NAME='rehber-molex-camera'
SRC=R/'hardware/v10/research/nrf9151-mainboard';BASE=R/'hardware/v10/research/nrf9151-placement/relocated-stop'
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
for command in [
 ['sch','erc','--format','json','-o',str(O/'reports/erc.json'),str(O/(NAME+'.kicad_sch'))],
 ['sch','export','netlist','--format','kicadxml','-o',str(O/'reports/netlist.xml'),str(O/(NAME+'.kicad_sch'))],
 ['pcb','drc','--format','json','-o',str(O/'reports/drc.json'),str(O/(NAME+'.kicad_pcb'))]]:
    q=subprocess.run(['kicad-cli',*command],capture_output=True,text=True);assert q.returncode==0,(q.stdout,q.stderr)
contract=read(O/'camera-interface.json')
for rel,h in contract['source_sha256'].items():assert sha(R/rel)==h,rel
before={q['ref']:q for q in read(SRC/'design.json')};after={q['ref']:q for q in read(O/'design.json')}
assert set(after)==set(before) and len(after)==238
for ref in after:
    if ref!='J701':assert after[ref]==before[ref],ref
j=after['J701'];assert 'MP' not in j['pins']
assert set(j['pins'])=={str(i) for i in range(1,25)}
for logical in range(1,25):assert j['pins'][str(25-logical)]==before['J701']['pins'][str(logical)]
xml=ET.parse(O/'reports/netlist.xml').getroot();comps={a.get('ref'):a for a in xml.findall('components/comp')}
assert set(comps)==set(after)
nets={(node.get('ref'),node.get('pin')):net.get('name') for net in xml.findall('nets/net') for node in net.findall('node')}
b=p.LoadBoard(str(O/(NAME+'.kicad_pcb')));old=p.LoadBoard(str(BASE/'rehber-nrf-controls-review.kicad_pcb'))
fps={f.GetReference():f for f in b.GetFootprints()};oldfs={f.GetReference():f for f in old.GetFootprints()}
assert set(fps)==set(after) and not b.GetTracks()
def signature(f):
    return (f.GetValue(),str(f.GetFPID().GetLibNickname()),str(f.GetFPID().GetLibItemName()),tuple(f.GetPosition()),f.GetLayer(),f.GetOrientationDegrees(),
        sorted((a.GetNumber(),a.GetNetname(),tuple(a.GetPosition()),tuple(a.GetSize()),a.GetShape(),str(a.GetLayerSet().FmtHex())) for a in f.Pads()))
count=0;unique=set()
for ref,f in fps.items():
    q=after[ref];assert f.GetValue()==comps[ref].findtext('value')==q['value']
    assert str(f.GetFPID().GetLibNickname())+':'+str(f.GetFPID().GetLibItemName())==comps[ref].findtext('footprint')==q['footprint']
    if ref!='J701':assert signature(f)==signature(oldfs[ref]),ref
    for a in f.Pads():
        number=a.GetNumber()
        if not number:continue
        net=q['pins'][number]
        if net:
            assert nets[ref,number]==a.GetNetname()==net,(ref,number)
            if a.GetLayerSet().Contains(p.F_Cu) or a.GetLayerSet().Contains(p.B_Cu):count+=1;unique.add((ref,number))
        else:assert not a.GetNetname()
f=fps['J701'].Duplicate();b.Add(f);f.SetOrientation(p.EDA_ANGLE(0,p.DEGREES_T));f.SetPosition(p.VECTOR2I(0,0))
def mm(v):return round(p.ToMM(v),6)
signals={a.GetNumber():a for a in f.Pads() if a.GetNumber()};nails=[a for a in f.Pads() if not a.GetNumber()]
assert set(signals)=={str(i) for i in range(1,25)} and len(nails)==2
for n,a in signals.items():
    assert [mm(a.GetPosition().x),mm(a.GetPosition().y)]==[-5.75+(int(n)-1)*.5,0]
    assert [mm(a.GetSize().x),mm(a.GetSize().y)]==[.3,.7]
    assert all(a.GetLayerSet().Contains(k) for k in [p.F_Cu,p.F_Mask,p.F_Paste])
assert sorted([mm(a.GetPosition().x),mm(a.GetPosition().y)] for a in nails)==[[-6.54,2.65],[6.54,2.65]]
for a in nails:assert [mm(a.GetSize().x),mm(a.GetSize().y)]==[.3,1] and not a.GetNetname()
erc=read(O/'reports/erc.json');violations=[v for s in erc['sheets'] for v in s['violations']]
assert not violations,violations
drc=read(O/'reports/drc.json')
result=dict(components=238,unchanged_other_parts=237,unique_connected_pin_nets=len(unique),numbered_connected_copper_pad_nets=count,
    connector_signal_lands=24,floating_mechanical_lands=2,connector_land_checks_passed=True,
    camera_logical_connections_preserved=24,reverse_numbering_contract_applied=True,ERC_violations=0,
    staged_DRC_violations=len(drc['violations']),unconnected_items=len(drc['unconnected_items']),tracks=0,
    commodity_camera_mating_verified=False,full_FPC_path_verified=False,full_fit_proven=False,physical_test=False,firmware_integrated=False)
(O/'reports/check.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result))
