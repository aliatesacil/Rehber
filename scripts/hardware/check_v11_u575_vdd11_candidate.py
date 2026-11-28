#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent schematic, native pad-net and full byte-conservation checks."""
from pathlib import Path
import hashlib,json,xml.etree.ElementTree as E
import pcbnew as p
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-neighbor-release';F=O/'full-candidate';S=B/'stm32u575-placement/full-linked-candidate'
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();old='MCU_CORE_1V1';new='MCU_VDD11';name='rehber-v11-u575-3v3'
build=read(O/'vdd11-build-check.json')
for rel,h in build['source_sha256'].items():assert sha(R/rel)==h,rel
for f in F.iterdir():
    if f.suffix not in ['.kicad_sch','.kicad_pcb','.kicad_pro','.kicad_dru','.csv'] and f.name not in ['fp-lib-table','sym-lib-table']:continue
    assert f.read_text().replace(new,old)==(S/f.name).read_text(),f
def graph(f,include_NC=False):
    root=E.parse(f).getroot();refs={c.attrib['ref'] for c in root.findall('./components/comp')};result={r:{} for r in refs}
    for net in root.findall('./nets/net'):
        if not include_NC and net.attrib['name'].startswith('unconnected-'):continue
        for node in net.findall('node'):result[node.attrib['ref']][node.attrib['pin']]=net.attrib['name']
    return result
a,z=graph(S/'netlist.xml'),graph(F/'netlist.xml');assert len(a)==len(z)==248 and set(a)==set(z)
assert sum(map(len,z.values()))==799
changed=[]
for ref in a:
    assert set(a[ref])==set(z[ref]),ref
    for pin,net in a[ref].items():
        expected=new if net==old else net;assert z[ref][pin]==expected,(ref,pin)
        if net==old:changed.append([ref,pin])
assert set(map(tuple,changed))=={('U201','A17'),('U201','K2'),('C1111','1'),('C1112','1'),('C1113','1'),('C1114','1')}
all_old,all_new=graph(S/'netlist.xml',True),graph(F/'netlist.xml',True)
assert sum(map(len,all_new.values()))==911
assert {r:{pin:new if net==old else net for pin,net in ps.items()} for r,ps in all_old.items()}==all_new
board=p.LoadBoard(str(F/(name+'.kicad_pcb')));fps={f.GetReference():f for f in board.GetFootprints()};assert set(fps)==set(z)
pad_checks=0
for ref,f in fps.items():
    assert f.GetPath().AsString(),ref
    for pad in f.Pads():
        if pad.GetNumber() in z[ref] and any(p.IsCopperLayer(k) for k in pad.GetLayerSet().Seq()):
            assert pad.GetNetname()==z[ref][pad.GetNumber()],(ref,pad.GetNumber());pad_checks+=1
erc=read(F/'erc.json');drc=read(F/'drc.json');assert len(erc['sheets'])==26 and not any(s['violations'] for s in erc['sheets'])
assert (len(drc['violations']),len(drc['unconnected_items']))==(262,499)
m=read(O/'full248-vdd11-problem.json');parent=read(B/'stm32u575-placement/full248-problem.json')
assert m['native_candidate_folder']==str(F.relative_to(R))
assert m['u575_variant']['full_candidate_check']==str((O/'vdd11-native-check.json').relative_to(R))
assert m['core_voltage_revision']['nominal_VCORE_at160MHz']==1.2
assert m['functional_sources']==parent['functional_sources']+['https://www.st.com/resource/en/datasheet/stm32u575oi.pdf']
for rel,h in m['source_sha256'].items():assert sha(R/rel)==h,rel
restored=json.loads(json.dumps(m).replace(new,old))
for key in build['model_metadata_fields_revised']:
    if key in parent:restored[key]=parent[key]
    else:restored.pop(key)
assert restored==parent,'Nonmetadata model field changed'
assert len(m['entries'])==193 and sum(len(e['options'][0]['members']) for e in m['entries'])+2==248
sources=[Path(__file__),O/'vdd11-build-check.json',O/'full248-vdd11-problem.json',F/'netlist.xml',F/'erc.json',F/'drc.json',F/(name+'.kicad_pcb'),S/'netlist.xml']
(O/'vdd11-native-check.json').write_text(json.dumps(dict(status='FULL248_DYNAMIC_CORE_NET_AND_NATIVE_PIN_MATCH_PASS',physical_parts=248,
    connected_pin_nets=799,exported_pin_nets_including_NC=911,NC_pin_nets_preserved=112,native_numbered_copper_pad_net_checks=pad_checks,changed_named_pin_nets=sorted(changed),
    schematic_sheets=26,ERC=0,DRC=262,unconnected=499,all248_schematic_paths_retained=True,
    all248_values_geometries_and_net_connections_unchanged=True,only_one_net_name_changed=True,
    tracks_vias_preserved=len(list(board.GetTracks())),zones_preserved=len(list(board.Zones())),
    all193_model_geometry_and_rules_unchanged=True,capacitor_MPN_qualified=False,clock_tree_implemented=False,
    new_ARM_firmware=False,full_fit_proven=False,physical_test=False,goal_complete=False,
    source_sha256={str(f.relative_to(R)):sha(f) for f in sources}),indent=2)+'\n')
print('248 parts/799 pin-nets/native',pad_checks,'pad checks/26 sheets/ERC0/DRC262/open499;6 pin names revised only; geometry unchanged.')
