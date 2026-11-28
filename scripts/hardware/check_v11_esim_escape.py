#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent pad mapping, graph continuity, via layers and DRC/ERC scope audit."""
from pathlib import Path
from collections import defaultdict,deque
import hashlib,html,json,xml.etree.ElementTree as ET
import pcbnew as p
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/esim-wlcsp-escape'
b=p.LoadBoard(str(O/'esim-escape-review.kicad_pcb'));fps={f.GetReference():f for f in b.GetFootprints()}
assert set(fps)=={'U1',*[f'J{i}' for i in range(1,8)]} and b.GetCopperLayerCount()==4
expected={f'{r}{c}':'GND' for r in 'ABCDEF' for c in range(1,5)}
expected.update(A2='SIM_VCC',C3='SIM_VCC',D1='SIM_IO',D3='SIM_RST',D4='SIM_CLK',A3='SIM_SCL',B3='SIM_SDA')
for pin in ['B4','C4','E3','E4','C1']:expected[pin]=''
pads={q.GetNumber():q for q in fps['U1'].Pads()};assert set(pads)==set(expected)
for pin,q in pads.items():
    assert q.GetNetname()==expected[pin],pin
    # Explicit assumed top view E axis=A..F, D axis=1..4. Do not assert that
    # this matches the unavailable source drawing; manifest keeps it pending.
    assert tuple(q.GetPosition())==(19000000+400000*(ord(pin[0])-65),19400000+400000*(int(pin[1])-1)),pin
    assert tuple(q.GetSize())==(225000,225000) and q.GetLocalSolderMaskMargin()==25000
    assert q.GetAttribute()==p.PAD_ATTRIB_SMD and q.GetShape()==p.PAD_SHAPE_CIRCLE
    assert all(q.IsOnLayer(layer) for layer in [p.F_Cu,p.F_Paste,p.F_Mask])
    assert not q.IsOnLayer(p.B_Cu)
tracks=[t for t in b.GetTracks() if not isinstance(t,p.PCB_VIA)]
vias=[t for t in b.GetTracks() if isinstance(t,p.PCB_VIA)]
assert len(vias)==7 and len(tracks)==26
via_pins=[]
for v in vias:
    matches=[pin for pin,q in pads.items() if q.GetPosition()==v.GetPosition() and q.GetNetname()==v.GetNetname()]
    assert len(matches)==1;via_pins+=matches
    assert v.GetViaType()==p.VIATYPE_MICROVIA and v.TopLayer()==p.F_Cu and v.BottomLayer()==p.In1_Cu
    assert v.GetWidth(p.F_Cu)==200000 and v.GetDrillValue()==100000
assert set(via_pins)=={'A2','C3','A3','B3','D1','D3','D4'}
for t in tracks:assert t.GetWidth()==80000 and t.GetLayer()==(p.F_Cu if t.GetNetname()=='GND' else p.In1_Cu)
# Exact endpoint graph, independent of the KiCad connectivity/DRC implementation.
# All intended junctions in this coupon occur at segment endpoints.
graph=defaultdict(lambda:defaultdict(set))
def edge(net,a,z):graph[net][a].add(z);graph[net][z].add(a)
def node(pos,layer):return (*tuple(pos),layer)
for t in tracks:edge(t.GetNetname(),node(t.GetStart(),t.GetLayer()),node(t.GetEnd(),t.GetLayer()))
for v in vias:edge(v.GetNetname(),node(v.GetPosition(),p.F_Cu),node(v.GetPosition(),p.In1_Cu))
for f in fps.values():
    if f.GetReference()=='U1':continue
    q=next(iter(f.Pads()));assert q.GetAttribute()==p.PAD_ATTRIB_PTH
    assert tuple(q.GetSize())==(500000,500000) and tuple(q.GetDrillSize())==(250000,250000)
    edge(q.GetNetname(),node(q.GetPosition(),p.F_Cu),node(q.GetPosition(),p.In1_Cu))
for net,g in graph.items():
    terminals=[q for f in fps.values() for q in f.Pads() if q.GetNetname()==net]
    start=node(terminals[0].GetPosition(),p.F_Cu);seen={start};queue=deque([start])
    while queue:
        for n in g[queue.popleft()]-seen:seen.add(n);queue.append(n)
    assert all(node(q.GetPosition(),p.F_Cu) in seen for q in terminals),(net,seen)
# XML netlist must match every connected native board pin, not just net counts.
xml=ET.parse(O/'reports/netlist.xml').getroot();sch={}
for n in xml.findall('./nets/net'):
    for e in n.findall('node'):
        if not e.attrib['ref'].startswith('#'):sch[(e.attrib['ref'],e.attrib['pin'])]=n.attrib['name']
native={(f.GetReference(),q.GetNumber()):q.GetNetname() for f in fps.values() for q in f.Pads() if q.GetNetname()}
# KiCad emits named one-node unconnected NC nets; they are explicitly excluded.
sch={k:v for k,v in sch.items() if not v.startswith('unconnected-')}
assert native==sch and len(native)==26
drc=json.loads((O/'reports/drc.json').read_text());assert not drc['violations'] and not drc['unconnected_items']
erc=json.loads((O/'reports/erc.json').read_text());assert not any(s.get('violations') for s in erc['sheets'])
proj=json.loads((O/'esim-escape-review.kicad_pro').read_text());assert not proj['board']['design_settings']['drc_exclusions']
assert proj['net_settings']['classes'][0]['clearance']==.075
m=json.loads((O/'manifest.json').read_text());assert not m['physical_A1_orientation_verified'] and not m['mainboard_applied'] and m['mainboard_area_gain_credited_mm2']==0
report=dict(scope='Isolated candidate coupon. Mapping matches an explicitly unverified orientation assumption; not an approved eSIM substitution.',
 components=8,package_pads=24,connected_pad_nets=26,unused_isolated_pads=5,tracks=26,microvias=7,exported_nets=7,
 independent_endpoint_graph_connected=True,native_XML_pin_net_equal=True,DRC_violations=0,DRC_unconnected=0,ERC_violations=0,DRC_exclusions=0,
 copper_clearance_mm=.075,track_mm=.08,microvia_land_hole_mm=[.2,.1],via_inside_pad_radial_margin_mm=.0125,
 physical_A1_orientation_verified=False,assembly_qualified=False,exact_SKU=None,mainboard_changed=False,full_fit_proven=False,physical_test=False,
 source_sha256={str(x.relative_to(R)):hashlib.sha256(x.read_bytes()).hexdigest() for x in [Path(__file__),R/'scripts/hardware/build_v11_esim_escape.py']+[x for x in O.glob('*.kicad_*') if x.suffix!='.kicad_prl']+list((O/'RehberEsimReview.pretty').glob('*'))+[O/'manifest.json',O/'reports/netlist.xml',O/'reports/erc.json',O/'reports/drc.json']})
(O/'reports/check.json').write_text(json.dumps(report,indent=2)+'\n')
# Native coordinates, no AI illustration. Copper layers are projected together.
scale=120;colors={'GND':'#238765','SIM_VCC':'#c86022','SIM_SCL':'#a04190','SIM_SDA':'#8363c5','SIM_RST':'#356cb6','SIM_CLK':'#d3a51b','SIM_IO':'#3e818c'}
def pt(q):return (375+(p.ToMM(q.x)-20)*scale,420+(p.ToMM(q.y)-20)*scale)
s=['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="820" viewBox="0 0 1200 820">','<rect width="1200" height="820" fill="#f5f7fa"/>','<g font-family="DejaVu Sans,sans-serif" fill="#1d3444">','<text x="28" y="45" font-size="26">REHBER · Küçük eSIM bağlantı incelemesi</text>','<text x="28" y="79" font-size="17">ST4SIM-300M / WLCSP24 · Ana karta uygulanmadı</text>']
s.append('<rect x="28" y="100" width="1144" height="49" rx="8" fill="#fff0d2"/>')
s.append('<text x="42" y="131" font-size="18" fill="#794211">A1 yönü üretici çizimiyle henüz görsel doğrulanmadı. Üretim dosyası değildir.</text>')
s.append(f'<rect x="{375-1.307*scale}" y="{420-.9185*scale}" width="{2.614*scale}" height="{1.837*scale}" fill="#e9edf1" stroke="#778594" stroke-dasharray="6 4"/>')
for t in tracks:
    x,y=pt(t.GetStart());z,w=pt(t.GetEnd());s.append(f'<line x1="{x}" y1="{y}" x2="{z}" y2="{w}" stroke="{colors[t.GetNetname()]}" stroke-width="{.08*scale}" stroke-linecap="round"/>')
for f in fps.values():
    for q in f.Pads():
        x,y=pt(q.GetPosition());net=q.GetNetname();radius=p.ToMM(q.GetSize().x)*scale/2;s.append(f'<circle cx="{x}" cy="{y}" r="{radius}" fill="{colors.get(net,"#929daa")}"/>')
        if f.GetReference()=='U1':s.append(f'<text x="{x}" y="{y+4}" text-anchor="middle" font-size="10" fill="white">{q.GetNumber()}</text>')
        else:s.append(f'<text x="{x}" y="{y+44}" text-anchor="middle" font-size="13">{net}</text>')
for v in vias:
    x,y=pt(v.GetPosition());s.append(f'<circle cx="{x}" cy="{y}" r="{.05*scale}" fill="#f5f7fa" stroke="#2d4053" stroke-width="1"/>')
lines=['24 ped / 7 test bağlantısı','26 yol / 7 F → In1 mikrovia','Şema ve PCB: 26 bağlı pin-net','Bağımsız bağlantı grafiği: geçti','ERC 0 / DRC 0 / açık bağlantı 0','','Yol: 0,080 mm; açıklık: 0,075 mm','Mikrovia: 0,200 / 0,100 mm','Ped içinde radyal pay: 0,0125 mm','','Gri pedler: kullanılmayan IO.','Dolu/kapalı mikrovia süreci onaysız.','100 nF + 1 µF filtre kupon dışında.','Profilli sipariş kodu henüz yok.','Ana kartta alan kazancı sayılmadı.']
for i,line in enumerate(lines):s.append(f'<text x="720" y="{195+i*30}" font-size="17">{html.escape(line)}</text>')
s+=['<text x="28" y="741" font-size="17">Üst bakır: GND ağacı · İç katman: sinyal yolları · çizim gerçek KiCad koordinatlarından</text>','<text x="28" y="777" font-size="17">47 × 41 × 9,85 mm / ≤60 g hedefi · tam PCB yerleşiminde 62 çakışma sürüyor</text>','</g></svg>']
(O/'preview/escape.svg').write_text('\n'.join(s))
print('24 candidate pads /26 connected native/XML pin-nets /7 independent connected networks /ERC0 /DRC0; A1 and manufacturing UNVERIFIED.')
