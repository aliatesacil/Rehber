#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Check native core against Nordic DK coordinates; disclose incomplete interfaces."""
from pathlib import Path
import copy, hashlib, json, math, subprocess, xml.etree.ElementTree as E
import pcbnew as p
from kicad_sexpr import parse,child,children
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/nrf9151-core'
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
dump=lambda path,obj:path.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n')
def run(*args):
    c=subprocess.run(['kicad-cli',*args],capture_output=True,text=True)
    assert c.returncode==0,(c.stdout,c.stderr)
    return c
run('sch','erc','--format','json','-o',str(O/'reports/erc.json'),str(O/'nrf9151-core-review.kicad_sch'))
run('sch','export','netlist','--format','kicadxml','-o',str(O/'reports/netlist.xml'),str(O/'nrf9151-core-review.kicad_sch'))
run('pcb','drc','--format','json','-o',str(O/'reports/core-drc.json'),str(O/'nrf9151-core-review.kicad_pcb'))
erc=json.loads((O/'reports/erc.json').read_text());ev=[v for s in erc['sheets'] for v in s['violations']]
# These are real boundary omissions, not waived/suppressed ERC rules.
assert len(ev)==14 and sum(v['type']=='global_label_dangling' for v in ev)==13
assert sum(v['type']=='pin_not_driven' for v in ev)==1
drc=json.loads((O/'reports/core-drc.json').read_text());assert not drc['violations']
assert len(drc['unconnected_items'])>0
b=p.LoadBoard(str(O/'nrf9151-core-review.kicad_pcb'));assert len(b.GetFootprints())==11 and not b.GetTracks()
rows=json.loads((O/'design.json').read_text());by={r['ref']:r for r in rows}
nets={}
for net in E.parse(O/'reports/netlist.xml').getroot().findall('nets/net'):
    for node in net.findall('node'):nets[node.get('ref'),node.get('pin')]=net.get('name')
matched=0
for fp in b.GetFootprints():
    for q in fp.Pads():
        if not q.GetNumber():assert not q.IsOnLayer(p.F_Cu);continue
        expected=by[fp.GetReference()]['pins'][q.GetNumber()]
        if expected:
            assert q.GetNetname()==expected==nets[fp.GetReference(),q.GetNumber()]
            matched+=1
        else:assert not q.GetNetname()

f=p.FootprintLoad(str(O/'RehberNordic.pretty'),'nRF9151_LGA113_12p1x11p1')
actual={int(q.GetNumber()):q for q in f.Pads() if q.GetNumber()}
assert set(actual)==set(range(1,114))
assert all(q.IsOnLayer(p.F_Cu) and q.IsOnLayer(p.F_Mask) and not q.IsOnLayer(p.F_Paste) for q in actual.values())
paste=[q for q in f.Pads() if not q.GetNumber()]
assert len(paste)==113 and all(q.IsOnLayer(p.F_Paste) and not q.IsOnLayer(p.F_Cu) for q in paste)
raw={int(d['pin']):d for d in json.loads((O/'sources/dk-imported-pads.json').read_text()) if d['pin']}
max_delta=0
for n,q in actual.items():
    if n==1:continue # importedpin1 was split, checked below as a polygon
    src=raw[n];size=(src['w'],src['h']) if int(src['angle'])%180==0 else (src['h'],src['w'])
    expected=(-src['y'],src['x'],size[1],size[0])
    got=(*[p.ToMM(v) for v in [q.GetPosition().x,q.GetPosition().y]],p.ToMM(q.GetSize().x),p.ToMM(q.GetSize().y))
    delta=max(abs(a-z) for a,z in zip(got,expected));max_delta=max(delta,max_delta)
    assert delta<.001,(n,got,expected)
    assert q.GetLocalSolderMaskMargin()==p.FromMM(.05)
    assert abs(got[0])+got[2]/2<=6.0 and abs(got[1])+got[3]/2<=5.5
# Independent top-view landmarks from Nordic pin-assignment drawing.
for n,xy in {1:(-5.5,-5),20:(-5.5,5),41:(5.5,5),60:(5.5,-5),14:(-5.625,1.75),42:(5.625,4.25),65:(2.75,-5.125)}.items():
    q=actual[n];assert tuple(round(p.ToMM(v),6) for v in [q.GetPosition().x,q.GetPosition().y])==xy
tree=parse((O/'RehberNordic.pretty/nRF9151_LGA113_12p1x11p1.kicad_mod').read_text())
one=next(q for q in children(tree,'pad') if q[1]=='1')
poly=child(child(child(one,'primitives'),'gr_poly'),'pts')
vertices=[tuple(map(float,q[1:])) for q in children(poly,'xy')]
assert vertices==[(-.35,-.35),(.35,-.35),(.35,.1),(.1,.35),(-.35,.35)]
area=lambda v:abs(sum(a[0]*z[1]-z[0]*a[1] for a,z in zip(v,v[1:]+v[:1])))/2
assert math.isclose(area(vertices),.7*.7-.25*.25/2)
pin1paste=next(q for q in children(tree,'pad') if q[1]=='' and q[3]=='custom')
pv=[tuple(map(float,q[1:])) for q in children(child(child(child(pin1paste,'primitives'),'gr_poly'),'pts'),'xy')]
assert .7499<area(pv)/area(vertices)<.7501

# Separate pad fixture: 113 one-pad nets tests footprint geometry only.
coupon=p.BOARD();coupon.SetCopperLayerCount(2)
f.SetPosition(p.VECTOR2I(p.FromMM(8),p.FromMM(8)));f.SetReference('U1');coupon.Add(f)
for q in f.Pads():
    if q.GetNumber():
        net=p.NETINFO_ITEM(coupon,'PAD_'+q.GetNumber());coupon.Add(net);q.SetNet(net)
s=p.PCB_SHAPE();s.SetShape(p.SHAPE_T_RECT);s.SetStart(p.VECTOR2I(0,0));s.SetEnd(p.VECTOR2I(p.FromMM(16),p.FromMM(16)));s.SetLayer(p.Edge_Cuts);s.SetWidth(p.FromMM(.05));coupon.Add(s)
path=O/'reports/land-check.kicad_pcb';p.SaveBoard(str(path),coupon)
path.with_suffix('.kicad_pro').write_text((O/'nrf9151-core-review.kicad_pro').read_text())
run('pcb','drc','--format','json','-o',str(O/'reports/land-drc.json'),str(path))
result=json.loads((O/'reports/land-drc.json').read_text());assert not result['violations'] and not result['unconnected_items']
report=dict(scope='Native11-part power reference. Supply sequencing, RF/filter/antenna, eSIM and host adapters are external and not implemented.',
    components=11,matched_connected_pin_nets=matched,tracks=0,erc_violations=len(ev),
    erc_explanation='13 dangling interface labels and1undriven external SWDCLK; no suppression. These disclose missing external blocks.',
    core_drc_geometric_violations=0,core_unconnected_items=len(drc['unconnected_items']),
    unique_copper_terminals=113,independent_paste_apertures=113,pad_fixture_drc_violations=0,
    pad_fixture_single_pad_nets=113,pad_fixture_tracks=0,clearance_mm=.15,
    dk_coordinate_cases=112,dk_max_coordinate_delta_mm=max_delta,pin1_polygon_checked=True,
    top_view_landmarks=7,full_fit_proven=False,physical_test=False,mainboard_changed=False)
dump(O/'reports/check.json',report)
print(json.dumps(report,indent=2))
