#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Check all circuit pin nets, 241 unchanged footprints and custom six-pad geometry."""
from pathlib import Path
import argparse,hashlib,json,re,xml.etree.ElementTree as ET
import pcbnew as p
ROOT=Path(__file__).resolve().parents[2];SRC=ROOT/'hardware/v10/research/pico1-candidate';OUT=ROOT/'hardware/v10/research/service-pad-candidate'
ap=argparse.ArgumentParser();ap.add_argument('--board',type=Path);ap.add_argument('--output',type=Path);args=ap.parse_args()
bp=args.board or OUT/'rehber-pico1.kicad_pcb'
m=json.loads((OUT/'manifest.json').read_text())
for f,sha in m['source_sha256'].items():assert hashlib.sha256((ROOT/f).read_bytes()).hexdigest()==sha,f
oldrows={r['ref']:r for r in json.loads((SRC/'design.json').read_text())};rows={r['ref']:r for r in json.loads((OUT/'design.json').read_text())};assert set(rows)==set(oldrows) and len(rows)==242
for ref in rows:
 assert rows[ref]['pins']==oldrows[ref]['pins'],ref
 if ref!='J201':assert rows[ref]==oldrows[ref],ref
b=p.LoadBoard(str(bp));old=p.LoadBoard(str(SRC/'rehber-pico1.kicad_pcb'));fps={f.GetReference():f for f in b.GetFootprints()};orig={f.GetReference():f for f in old.GetFootprints()};assert set(fps)==set(rows)
def graphic(g):
 if isinstance(g,p.PCB_TEXT):return ("text",g.GetText(),tuple(g.GetPosition()),tuple(g.GetTextSize()),g.GetLayer(),g.GetTextAngle().AsDegrees())
 return ("shape",g.GetShape(),tuple(g.GetStart()),tuple(g.GetEnd()),g.GetLayer(),g.GetWidth())
def sig(f):
 return (str(f.GetFPID().GetLibNickname()),str(f.GetFPID().GetLibItemName())),f.GetValue(),tuple(f.GetPosition()),f.GetLayer(),f.GetOrientationDegrees(),sorted((q.GetNumber(),q.GetNetname(),tuple(q.GetPosition()),tuple(q.GetSize()),tuple(q.GetDrillSize()),q.GetShape(),q.GetAttribute(),q.GetLayerSet().FmtHex(),q.GetLocalSolderMaskMargin(),q.GetLocalSolderPasteMargin()) for q in f.Pads()),sorted(graphic(g) for g in f.GraphicalItems())
for ref in set(fps)-{'J201'}:assert sig(fps[ref])==sig(orig[ref]),ref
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
j=fps['J201'];pads={q.GetNumber():q for q in j.Pads()};assert set(pads)==set('123456')
expected={'1':(-1.27,-.635),'2':(-1.27,.635),'3':(0,-.635),'4':(0,.635),'5':(1.27,-.635),'6':(1.27,.635)}
for pin,q in pads.items():
 assert tuple(q.GetSize())==(900000,900000) and tuple(q.GetDrillSize())==(0,0)
 assert q.GetLayerSet().Contains(p.F_Cu) and q.GetLayerSet().Contains(p.F_Mask)
 assert not q.GetLayerSet().Contains(p.F_Paste) and not q.GetLayerSet().Contains(p.B_Cu)
 assert q.GetLocalSolderMaskMargin()==25000
 assert (round(p.ToMM(q.GetPosition().x-j.GetPosition().x),6),round(p.ToMM(q.GetPosition().y-j.GetPosition().y),6))==expected[pin]
 assert q.GetShape()==(p.PAD_SHAPE_RECT if pin=='1' else p.PAD_SHAPE_CIRCLE)
assert not list(b.GetTracks()) and not list(b.Zones())
erc=json.loads((OUT/'reports/erc.json').read_text());assert not [v for s in erc['sheets'] for v in s['violations']]
for table in ['fp-lib-table','sym-lib-table']:
 for uri in re.findall(r'\(uri "([^"]+)"\)',(OUT/table).read_text()):assert Path(uri.replace('${KIPRJMOD}',str(OUT))).resolve().exists(),uri
r=dict(components=242,connected_pin_net_matches=len(want),unchanged_native_geometries_and_positions=241,modified_native_refs=['J201'],service_pins_retained=rows['J201']['pins'],no_fitted_service_component=True,service_drills=0,paste_apertures=0,ERC_errors=0,ERC_warnings=0,libraries_resolve=True,firmware_pinout_unchanged=True,fixture_qualified=False,full_fit_proven=False,physical_test=False,board_sha256=hashlib.sha256(bp.read_bytes()).hexdigest())
(args.output or OUT/'reports/candidate-check.json').write_text(json.dumps(r,indent=2)+'\n');print('242 parts;',len(want),'connected pin-nets;241native geometries/positions retained;6service pads;ERC0/0 PASS')
