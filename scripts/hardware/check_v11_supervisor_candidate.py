#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Audit WSON pin remap, EP land and every unchanged native component."""
from pathlib import Path
import argparse,hashlib,json,re,xml.etree.ElementTree as ET
import pcbnew as p
ROOT=Path(__file__).resolve().parents[2];SRC=ROOT/'hardware/v10/research/service-pad-candidate';OUT=ROOT/'hardware/v10/research/supervisor-drv-candidate'
ap=argparse.ArgumentParser();ap.add_argument('--board',type=Path);ap.add_argument('--output',type=Path);args=ap.parse_args()
bp=args.board or OUT/'rehber-pico1.kicad_pcb'
m=json.loads((OUT/'manifest.json').read_text())
for f,sha in m['source_sha256'].items():assert hashlib.sha256((ROOT/f).read_bytes()).hexdigest()==sha,f
oldrows={r['ref']:r for r in json.loads((SRC/'design.json').read_text())};rows={r['ref']:r for r in json.loads((OUT/'design.json').read_text())};assert set(rows)==set(oldrows) and len(rows)==242
for ref in rows:
 if ref!='U202':assert rows[ref]==oldrows[ref],ref
assert rows['U202']['pins']=={'1':'MCU_3V3','2':'MCU_3V3','3':None,'4':'MCU_MR_N','5':'GND','6':'MCU_EN','7':'GND'}
assert {str(7-int(pin)):net for pin,net in oldrows['U202']['pins'].items()}=={pin:net for pin,net in rows['U202']['pins'].items() if pin!='7'}
b=p.LoadBoard(str(bp));old=p.LoadBoard(str(SRC/'rehber-pico1.kicad_pcb'));fps={f.GetReference():f for f in b.GetFootprints()};orig={f.GetReference():f for f in old.GetFootprints()};assert set(fps)==set(rows)
def graphic(g):
 if isinstance(g,p.PCB_TEXT):return ("text",g.GetText(),tuple(g.GetPosition()),tuple(g.GetTextSize()),g.GetLayer(),g.GetTextAngle().AsDegrees())
 return ("shape",g.GetShape(),tuple(g.GetStart()),tuple(g.GetEnd()),g.GetLayer(),g.GetWidth())
def sig(f):
 return (str(f.GetFPID().GetLibNickname()),str(f.GetFPID().GetLibItemName())),f.GetValue(),tuple(f.GetPosition()),f.GetLayer(),f.GetOrientationDegrees(),sorted((q.GetNumber(),q.GetNetname(),tuple(q.GetPosition()),tuple(q.GetSize()),tuple(q.GetDrillSize()),q.GetShape(),q.GetAttribute(),q.GetLayerSet().FmtHex(),q.GetLocalSolderMaskMargin(),q.GetLocalSolderPasteMargin()) for q in f.Pads()),sorted(graphic(g) for g in f.GraphicalItems())
for ref in set(fps)-{'U202'}:assert sig(fps[ref])==sig(orig[ref]),ref
want={(ref,pin):net for ref,r in rows.items() for pin,net in r['pins'].items() if net is not None};native={}
for ref,f in fps.items():
 assert f.GetValue()==rows[ref]['value'];assert str(f.GetFPID().GetLibNickname())+':'+str(f.GetFPID().GetLibItemName())==rows[ref]['footprint']
 for q in f.Pads():
  pin=q.GetNumber()
  if not pin:continue
  net=rows[ref]['pins'][pin]
  if net is not None:native[ref,pin]=q.GetNetname()
  else:assert not q.GetNetname() or 'unconnected-' in q.GetNetname()
assert native==want
root=ET.parse(OUT/'candidate.net.xml').getroot();comps={v.attrib['ref']:(v.findtext('value'),v.findtext('footprint')) for v in root.findall('components/comp')};assert set(comps)==set(rows)
for ref,r in rows.items():assert comps[ref]==(r['value'],r['footprint'])
actual={}
for net in root.findall('nets/net'):
 for node in net.findall('node'):
  ref,pin=node.attrib['ref'],node.attrib['pin']
  if ref.startswith('#'):continue
  if rows[ref]['pins'][pin] is not None:actual[ref,pin]=net.attrib['name']
  else:assert 'unconnected-' in net.attrib['name']
assert actual==want
u=fps['U202'];pads={q.GetNumber():q for q in u.Pads() if q.GetNumber()};assert set(pads)==set('1234567')
expected={'1':(-.975,-.65),'2':(-.975,0),'3':(-.975,.65),'4':(.975,.65),'5':(.975,0),'6':(.975,-.65),'7':(0,0)}
for pin,q in pads.items():
 assert tuple(q.GetSize())==((1000000,1600000) if pin=='7' else (450000,300000))
 assert tuple(q.GetDrillSize())==(0,0) and q.GetShape()==p.PAD_SHAPE_ROUNDRECT
 assert q.GetLayerSet().Contains(p.F_Cu) and q.GetLayerSet().Contains(p.F_Mask)
 assert q.GetLayerSet().Contains(p.F_Paste)==(pin!='7') and not q.GetLayerSet().Contains(p.B_Cu)
 assert q.GetLocalSolderMaskMargin()==50000
 xy=(round(p.ToMM(q.GetPosition().x-u.GetPosition().x),6),round(p.ToMM(q.GetPosition().y-u.GetPosition().y),6));assert xy==expected[pin],(pin,xy)
 assert abs(q.GetRoundRectCornerRadius()-50000)<=1
paste=[q for q in u.Pads() if not q.GetNumber()];assert len(paste)==2
for q in paste:
 assert tuple(q.GetSize())==(1000000,700000) and q.GetLayerSet().Contains(p.F_Paste)
 assert not q.GetLayerSet().Contains(p.F_Cu) and not q.GetLayerSet().Contains(p.F_Mask)
 assert q.GetPosition().x==u.GetPosition().x and abs(q.GetPosition().y-u.GetPosition().y)==450000
assert not list(b.GetTracks()) and not list(b.Zones())
erc=json.loads((OUT/'reports/erc.json').read_text());assert not [v for sheet in erc['sheets'] for v in sheet['violations']]
for table in ['fp-lib-table','sym-lib-table']:
 for uri in re.findall(r'\(uri "([^"]+)"\)',(OUT/table).read_text()):assert Path(uri.replace('${KIPRJMOD}',str(OUT))).resolve().exists(),uri
r=dict(components=242,connected_pin_net_matches=len(want),unchanged_native_geometries_and_positions=241,modified_native_refs=['U202'],WSON_pin_nets=rows['U202']['pins'],functional_net_mapping_preserved=True,EP7_grounded=True,CT3_unconnected=True,manufacturer_pad_geometry_checked=True,EP_paste_windows=2,ERC_errors=0,ERC_warnings=0,libraries_resolve=True,firmware_pinout_unchanged=True,full_fit_proven=False,physical_test=False,board_sha256=hashlib.sha256(bp.read_bytes()).hexdigest())
(args.output or OUT/'reports/candidate-check.json').write_text(json.dumps(r,indent=2)+'\n');print('242 parts;',len(want),'connected pin-nets;241other native geometries retained; WSON remap and EP verified; ERC0/0 PASS')
