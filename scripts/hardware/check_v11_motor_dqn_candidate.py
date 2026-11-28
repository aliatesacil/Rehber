#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent pin/net, native geometry and compact bypass-group audit."""
from pathlib import Path
import hashlib,json,re,math,xml.etree.ElementTree as ET
import pcbnew as p
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/sccb-yzp-candidate';O=R/'hardware/v10/research/motor-dqn-candidate'
m=json.loads((O/'manifest.json').read_text());d=json.loads((O/'whole-board-cp/problem.json').read_text());base=json.loads((S/'whole-board-cp/problem.json').read_text())
for hmap in [m['source_sha256'],d['source_sha256']]:
 for path,sha in hmap.items():assert hashlib.sha256((R/path).read_bytes()).hexdigest()==sha,path
rows={r['ref']:r for r in json.loads((O/'design.json').read_text())};oldrows={r['ref']:r for r in json.loads((S/'design.json').read_text())};assert set(rows)==set(oldrows) and len(rows)==242
remap={'1':'4','2':'2','3':'3','4':'5','5':'1'}
assert rows['U501']['pins']=={remap[k]:("GND" if k=="4" else v) for k,v in oldrows['U501']['pins'].items()}
for ref in set(rows)-{'U501'}:assert rows[ref]==oldrows[ref]
b=p.LoadBoard(str(O/'rehber-pico1.kicad_pcb'));old=p.LoadBoard(str(S/'rehber-pico1.kicad_pcb'));fps={f.GetReference():f for f in b.GetFootprints()};prev={f.GetReference():f for f in old.GetFootprints()};assert set(fps)==set(rows)
def graphic(g):
 if isinstance(g,p.PCB_TEXT):return ('text',g.GetText(),tuple(g.GetPosition()),tuple(g.GetTextSize()),g.GetLayer(),g.GetTextAngle().AsDegrees()%180)
 return ('shape',g.GetShape(),tuple(g.GetStart()),tuple(g.GetEnd()),g.GetLayer(),g.GetWidth())
def native(f):
 return (str(f.GetFPID().GetLibNickname()),str(f.GetFPID().GetLibItemName()),f.GetValue(),tuple(f.GetPosition()),f.GetLayer(),f.GetOrientationDegrees(),sorted((q.GetNumber(),q.GetNetname(),tuple(q.GetPosition()),tuple(q.GetSize()),tuple(q.GetDrillSize()),q.GetShape(),q.GetAttribute(),q.GetLayerSet().FmtHex(),q.GetLocalSolderMaskMargin(),q.GetLocalSolderPasteMargin()) for q in f.Pads()),sorted(graphic(g) for g in f.GraphicalItems()))
for ref in set(fps)-{'U501','C502','C501'}:assert native(fps[ref])==native(prev[ref]),ref
# Caps may move only; normalize their position, side and angle for comparison.
for ref in ['C502','C501']:
 c=fps[ref].Duplicate();o=prev[ref]
 if c.GetLayer()!=o.GetLayer():c.Flip(c.GetPosition(),False)
 c.SetOrientationDegrees(o.GetOrientationDegrees());c.SetPosition(o.GetPosition());assert native(c)==native(o),ref
want={(ref,pin):net for ref,r in rows.items() for pin,net in r['pins'].items() if net is not None};got={}
for ref,f in fps.items():
 assert f.GetValue()==rows[ref]['value'] and str(f.GetFPID().GetLibNickname())+':'+str(f.GetFPID().GetLibItemName())==rows[ref]['footprint']
 for q in f.Pads():
  if q.GetNumber():
   pin=q.GetNumber()
   if rows[ref]['pins'][pin] is not None:got[ref,pin]=q.GetNetname()
   else:assert not q.GetNetname() or 'unconnected-' in q.GetNetname()
assert got==want
xml=ET.parse(O/'candidate.net.xml').getroot();comps={v.attrib['ref']:(v.findtext('value'),v.findtext('footprint')) for v in xml.findall('components/comp')};assert set(comps)==set(rows)
for ref,r in rows.items():assert comps[ref]==(r['value'],r['footprint'])
actual={}
for net in xml.findall('nets/net'):
 for node in net.findall('node'):
  ref,pin=node.attrib['ref'],node.attrib['pin']
  if ref.startswith('#'):continue
  if rows[ref]['pins'][pin] is not None:actual[ref,pin]=net.attrib['name']
assert actual==want
assert not [v for s in json.loads((O/'reports/erc.json').read_text())['sheets'] for v in s['violations']]
for table in ['fp-lib-table','sym-lib-table']:
 for uri in re.findall(r'\(uri "([^"]+)"\)',(O/table).read_text()):assert Path(uri.replace('${KIPRJMOD}',str(O))).resolve().exists(),uri
u=fps['U501'];pads={q.GetNumber():q for q in u.Pads() if q.GetNumber()};assert set(pads)==set(remap.values())
expected={'1':(-.43,-.325),'2':(-.43,.325),'3':(.43,.325),'4':(.43,-.325),'5':(0,0)}
assert u.GetLocalClearance()==100000
for pin,q in pads.items():
 xy=(round(p.ToMM(q.GetPosition().x-u.GetPosition().x),6),round(p.ToMM(q.GetPosition().y-u.GetPosition().y),6));assert xy==expected[pin]
 assert q.GetLayerSet().Contains(p.F_Cu) and not q.GetLayerSet().Contains(p.F_Mask) and not q.GetLayerSet().Contains(p.F_Paste)
 if pin=='5':assert tuple(q.GetSize())==(580000,580000) and q.GetShape()==p.PAD_SHAPE_RECT and q.GetOrientationDegrees()==45 and q.GetNetname()=='GND'
 else:assert q.GetShape()==p.PAD_SHAPE_CUSTOM
# Independently compare all peripheral custom polygons against the established
# drawing-derived library, through serialized native output (SWIG lacks vector binding).
from kicad_sexpr import parse,child,children
original_land=parse((R/'hardware/v10/electrical/footprints/RehberCamera.pretty/TI_DQN0004A_TPS7A20.kicad_mod').read_text())
board_tree=parse((O/'rehber-pico1.kicad_pcb').read_text())
land=next(f for f in children(board_tree,'footprint') if any(v[1:3]==['Reference','U501'] for v in children(f,'property')))
def contours(node):
 return sorted((v[1],str(child(v,'layers')),str(child(v,'primitives'))) for v in children(node,'pad') if v[3]=='custom')
assert contours(land)==contours(original_land)
extra=[q for q in u.Pads() if not q.GetNumber()];assert len(extra)==10
for layer,size in [(p.F_Mask,480000),(p.F_Paste,450000)]:
 central=[q for q in extra if q.GetPosition()==u.GetPosition() and q.GetLayerSet().Contains(layer)];assert len(central)==1
 q=central[0];assert q.GetShape()==p.PAD_SHAPE_RECT and tuple(q.GetSize())==(size,size) and q.GetOrientationDegrees()==45
for key in ['fixed','exclusions','functional_points','functional_pairs','functional_gaps']:assert d[key]==base[key],key
assert len(d['entries'])==186 and sum(e['mandatory'] for e in d['entries'])==55
assert {e['ref'] for e in base['entries']}-{e['ref'] for e in d['entries']}=={'C501','C502'}
prior_by_ref={e['ref']:e for e in base['entries']}
for e in d['entries']:
 if e['ref']!='U501':assert e==prior_by_ref[e['ref']],e['ref']
e=next(e for e in d['entries'] if e['ref']=='U501');assert len(e['options'])==8 and e['mandatory']
def bbox(c):
 gs=[g.GetBoundingBox() for g in c.GraphicalItems() if g.GetLayer() in [p.F_CrtYd,p.B_CrtYd]]
 return [math.floor(min(g.GetLeft() for g in gs)/1000)-2,math.floor(min(g.GetTop() for g in gs)/1000)-2,math.ceil(max(g.GetRight() for g in gs)/1000)+2,math.ceil(max(g.GetBottom() for g in gs)/1000)+2]
def overlap(a,v):return min(a[2],v[2])>max(a[0],v[0]) and min(a[3],v[3])>max(a[1],v[1])
capdist=[]
for o,info in zip(e['options'],m['group_options']):
 cs=[]
 for ref in ['U501','C502','C501']:
  c=fps[ref].Duplicate();center=u.GetPosition()
  if o['side']=='B':c.Flip(center,False)
  c.Rotate(center,p.EDA_ANGLE(o['rotation']*90,p.DEGREES_T));cs.append(c)
 rs=[bbox(c) for c in cs];lx=min(r[0] for r in rs);ly=min(r[1] for r in rs)
 assert o['w']==max(r[2] for r in rs)-lx and o['h']==max(r[3] for r in rs)-ly
 for c,r,member in zip(cs,rs,o['members']):
  assert member['rect']==[r[0]-lx,r[1]-ly,r[2]-lx,r[3]-ly] and member['ref']==c.GetReference()
  assert member['absolute_angle']==c.GetOrientationDegrees()
  assert member['side']==('B' if c.GetLayer()==p.B_Cu else 'F')
 assert not any(overlap(a,v) for i,a in enumerate(rs) for v in rs[i+1:])
 cp={c.GetReference():c for c in cs}
 for ref,pin in [('C502','1'),('C501','4')]:
  a=next(q for q in cp['U501'].Pads() if q.GetNumber()==pin);z=next(q for q in cp[ref].Pads() if q.GetNumber()=='1');assert a.GetNetname()==z.GetNetname()
  distance=(abs(a.GetPosition().x-z.GetPosition().x)+abs(a.GetPosition().y-z.GetPosition().y))/1e6;assert distance<1.9
  capdist.append(distance)
# Area is summed member occupancy, not bounding boxes: preserve that distinction.
required=lambda prob:sum(min(sum((r['rect'][2]-r['rect'][0])*(r['rect'][3]-r['rect'][1]) for r in o['members']+o['shadows']) for o in e['options']) for e in prob['entries'])/1e6
assert abs(m['old_independent_reserved_area_mm2']-sum(min(sum((r['rect'][2]-r['rect'][0])*(r['rect'][3]-r['rect'][1]) for r in o['members']+o['shadows']) for o in e['options']) for e in base['entries'] if e['ref'] in ['U501','C501','C502'])/1e6)<1e-9
old_report=json.loads((S/'reports/candidate-check.json').read_text());saving=required(base)-required(d);margin=old_report['area_only_margin_mm2']+saving
r=dict(components=242,connected_pin_net_matches=len(want),unchanged_native_refs=239,modified_native_refs=['U501','C502','C501'],ERC_errors=0,ERC_warnings=0,
 function_pin_net_mapping_preserved=True,EP5_ground_added=True,EP_copper_mask_paste_separated=True,cap_function_and_geometry_retained=True,bypass_max_L1_mm=max(capdist),
 group_options=8,entries=186,mandatory_groups=55,all_other_groups_and_fixed_functional_constraints_preserved=True,
 old_LDO_only_box_area_mm2=m['old_group_area_mm2'],old_LDO_plus_two_caps_reserved_area_mm2=m['old_independent_reserved_area_mm2'],new_group_box_area_mm2=m['new_group_area_mm2'],
 reserved_area_saving_including_routes_vias_mm2=saving,area_only_margin_mm2=margin,whole_board_placement_proven=False,physical_test=False,
 complete_routing=False,assembly_qualified=False,firmware_pinout_unchanged=True,PCB_sha256=hashlib.sha256((O/'rehber-pico1.kicad_pcb').read_bytes()).hexdigest(),problem_sha256=hashlib.sha256((O/'whole-board-cp/problem.json').read_bytes()).hexdigest())
(O/'reports/candidate-check.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
