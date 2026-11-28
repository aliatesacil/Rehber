#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Compare full KiCad netlist, native pads and original circuit for the SiP variant."""
from pathlib import Path
import hashlib,json,re,xml.etree.ElementTree as ET
import pcbnew as p
from kicad_sexpr import parse,children,child
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'hardware/v10/research/pico1-candidate';SRC=ROOT/'hardware/v10/electrical'
m=json.loads((OUT/'manifest.json').read_text());base=ROOT/m['source_board'];assert hashlib.sha256(base.read_bytes()).hexdigest()==m['source_board_sha256']
assert hashlib.sha256((SRC/'design.json').read_bytes()).hexdigest()==m['source_design_sha256']
original={r['ref']:r for r in json.loads((SRC/'design.json').read_text())};expected={r['ref']:r for r in json.loads((OUT/'design.json').read_text())};removed=set(m['removed_refs']);assert set(expected)==set(original)-removed and len(expected)==242
for ref,r in expected.items():
 if ref!='U201':assert r['pins']==original[ref]['pins'],ref
u=expected['U201'];changed={n for n,v in u['pins'].items() if v!=original['U201']['pins'][n]};assert changed=={'2','3','29','53','54'}
assert all(u['pins'][str(n)]=='MCU_3V3' for n in [2,3,20,46,55,56]);assert all(u['pins'][str(n)] is None for n in [28,29,30,31,32,33,34,35,53,54])
root=ET.parse(OUT/'candidate.net.xml').getroot();parts={v.attrib['ref']:(v.findtext('value'),v.findtext('footprint')) for v in root.findall('components/comp')};assert set(parts)==set(expected),(set(parts)-set(expected),set(expected)-set(parts))
netpins={}
for net in root.findall('nets/net'):
 for node in net.findall('node'):
  ref,pin=node.attrib['ref'],node.attrib['pin']
  if ref.startswith('#'):continue
  assert ref in expected
  if expected[ref]['pins'][pin] is None:assert 'unconnected-' in net.attrib['name'];continue
  netpins[ref,pin]=net.attrib['name']
want={(ref,pin):net for ref,r in expected.items() for pin,net in r['pins'].items() if net is not None};assert netpins==want,[(k,v,netpins.get(k)) for k,v in want.items() if netpins.get(k)!=v][:10]
for ref,r in expected.items():assert parts[ref]==(r['value'],r['footprint']),ref
bp=OUT/'rehber-pico1.kicad_pcb';b=p.LoadBoard(str(bp));before=p.LoadBoard(str(base));fps={f.GetReference():f for f in b.GetFootprints()};old={f.GetReference():f for f in before.GetFootprints()};assert set(fps)==set(expected)
assert len(b.GetTracks())==0 and len(b.Zones())==0
for ref,f in fps.items():
 assert f.GetValue()==expected[ref]['value'],ref
 assert str(f.GetFPID().GetLibNickname())+':'+str(f.GetFPID().GetLibItemName())==expected[ref]['footprint'],ref
 pads={q.GetNumber():q for q in f.Pads() if q.GetNumber()};assert set(pads)==set(expected[ref]['pins']),(ref,set(pads),set(expected[ref]['pins']))
 for pin,q in pads.items():
  net=expected[ref]['pins'][pin]
  assert q.GetNetname()==net if net is not None else not q.GetNetname() or 'unconnected-' in q.GetNetname(),(ref,pin,q.GetNetname(),net)
def sig(f):
 f=f.Duplicate()
 if f.GetLayer()==p.B_Cu:f.Flip(f.GetPosition(),False)
 f.SetOrientation(p.EDA_ANGLE(0,p.DEGREES_T));f.SetPosition(p.VECTOR2I(0,0))
 return sorted((q.GetNumber(),tuple(q.GetPosition()),tuple(q.GetSize()),q.GetShape(),q.GetOrientationDegrees(),tuple(q.GetDrillSize()),q.GetNetname()) for q in f.Pads()),sorted((g.GetShape(),tuple(g.GetStart()),tuple(g.GetEnd()),g.GetWidth()) for g in f.GraphicalItems() if g.GetLayer()==p.F_CrtYd)
unchanged=set(fps)-set(m['modified_native_refs'])
for ref in unchanged:assert sig(fps[ref])==sig(old[ref]),ref
for ref in unchanged-{'C202'}:assert tuple(fps[ref].GetPosition())==tuple(old[ref].GetPosition()) and fps[ref].GetLayer()==old[ref].GetLayer(),ref
libdirs={}
for obj in children(parse((OUT/'fp-lib-table').read_text()),'lib'):
 uri=child(obj,'uri')[1];path=Path(uri.replace('${KIPRJMOD}',str(OUT))).resolve();assert path.exists(),uri;libdirs[child(obj,'name')[1]]=path
for ref in m['modified_native_refs']:
 lib,name=expected[ref]['footprint'].split(':');f=p.FootprintLoad(str(libdirs[lib]),name);assert f is not None
 # Library geometry has no nets; assign candidate pin nets for normalized comparison.
 for q in f.Pads():
  if q.GetNumber():
   net=expected[ref]['pins'][q.GetNumber()];q.SetNet(b.FindNet(net)) if net else q.SetNetCode(0)
 assert sig(f)==sig(fps[ref]),ref
for uri in re.findall(r'\(uri "([^"]+)"\)',(OUT/'sym-lib-table').read_text()):assert Path(uri.replace('${KIPRJMOD}',str(OUT))).resolve().exists(),uri
# Check firmware values independently of the builder's imported allocation.
header=(ROOT/'firmware/esp32/RehberV10/BoardPins.h').read_text().split('namespace iox')[0];values={n:int(v) for n,v in re.findall(r'constexpr uint8_t (\w+) = (\d+);',header)}
pinmap=json.loads((OUT/'pin-map.json').read_text());assert len(pinmap['mapping'])==len(values)==35
for row in pinmap['mapping']:assert values[row['signal']]==row['gpio'] and u['pins'][str(row['package_pin'])]==row['signal']
erc=json.loads((OUT/'reports/erc.json').read_text());violations=[v for s in erc['sheets'] for v in s['violations']];assert not violations,violations[:3]
source=SRC/'rehber-v10-electrical.kicad_pcb';assert hashlib.sha256(source.read_bytes()).hexdigest()=='fdd5f4afc81329ca4d9bbb750a959f8e02075012c02f7e700ddc1b595535e3fe'
report=dict(scope='Full-circuit netlist and native substitution audit, not placement/routing/physical qualification',components=242,external_parts_removed=12,connected_pin_net_matches=len(want),native_pin_nets_match_schematic=True,unchanged_native_geometries=len(unchanged),changed_native_refs=m['modified_native_refs'],U201_changed_pin_numbers=sorted(changed,key=int),firmware_GPIO_matches=35,ERC_errors=0,ERC_warnings=0,libraries_resolve=True,active_board_unchanged=True,full_fit_proven=False,physical_test=False,engineering_land_qualified=False,effective_capacitance_qualified=False,source_sha256={str(f.relative_to(ROOT)):hashlib.sha256(f.read_bytes()).hexdigest() for f in [bp,OUT/'candidate.net.xml',OUT/'design.json',ROOT/'firmware/esp32/RehberV10/BoardPins.h',base,source]})
(OUT/'reports/candidate-check.json').write_text(json.dumps(report,indent=2)+'\n');print('242parts,',len(want),'connectedpins,35GPIOs,239unchangednativegeometries,ERC0/0 PASS')
