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
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/motor-dqn-candidate';O=R/'hardware/v10/research/audio-wlp-candidate'
m=json.loads((O/'manifest.json').read_text());d=json.loads((O/'whole-board-cp/problem.json').read_text());base=json.loads((S/'whole-board-cp/problem.json').read_text())
for hmap in [m['source_sha256'],d['source_sha256']]:
 for path,sha in hmap.items():assert hashlib.sha256((R/path).read_bytes()).hexdigest()==sha,path
rows={r['ref']:r for r in json.loads((O/'design.json').read_text())};oldrows={r['ref']:r for r in json.loads((S/'design.json').read_text())};assert set(rows)==set(oldrows)-{'R402'} and len(rows)==241
remap={'1':'B1','2':'B2','3':'C2','4':'A1','7':'A2','9':'A3','10':'B3','14':'C3','16':'C1'}
assert rows['U401']['pins']=={new:('SYS' if old=='2' else oldrows['U401']['pins'][old]) for old,new in remap.items()}
for ref in set(rows)-{'U401'}:
 prior=oldrows[ref].copy()
 if ref in ['C401','C402']:prior['note']=prior['note'].replace('VDD7/8','VDD A2')
 assert rows[ref]==prior
b=p.LoadBoard(str(O/'rehber-pico1.kicad_pcb'));old=p.LoadBoard(str(S/'rehber-pico1.kicad_pcb'));fps={f.GetReference():f for f in b.GetFootprints()};prev={f.GetReference():f for f in old.GetFootprints()};assert set(fps)==set(rows)
def graphic(g):
 if isinstance(g,p.PCB_TEXT):return ('text',g.GetText(),tuple(g.GetPosition()),tuple(g.GetTextSize()),g.GetLayer(),g.GetTextAngle().AsDegrees()%180)
 return ('shape',g.GetShape(),tuple(g.GetStart()),tuple(g.GetEnd()),g.GetLayer(),g.GetWidth())
def native(f):
 return (str(f.GetFPID().GetLibNickname()),str(f.GetFPID().GetLibItemName()),f.GetValue(),tuple(f.GetPosition()),f.GetLayer(),f.GetOrientationDegrees(),sorted((q.GetNumber(),q.GetNetname(),tuple(q.GetPosition()),tuple(q.GetSize()),tuple(q.GetDrillSize()),q.GetShape(),q.GetAttribute(),q.GetLayerSet().FmtHex(),q.GetLocalSolderMaskMargin(),q.GetLocalSolderPasteMargin()) for q in f.Pads()),sorted(graphic(g) for g in f.GraphicalItems()))
for ref in set(fps)-{'U401','C402','C401'}:assert native(fps[ref])==native(prev[ref]),ref
# Caps may move only; normalize their position, side and angle for comparison.
for ref in ['C402','C401']:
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
u=fps['U401'];pads={q.GetNumber():q for q in u.Pads() if q.GetNumber()};assert set(pads)==set(remap.values())
assert u.GetLocalClearance()==100000
for pin,q in pads.items():
 xy=(round(p.ToMM(q.GetPosition().x-u.GetPosition().x),6),round(p.ToMM(q.GetPosition().y-u.GetPosition().y),6));assert xy==((int(pin[1])-2)*.4,('ABC'.index(pin[0])-1)*.4)
 assert tuple(q.GetSize())==(250000,250000) and q.GetShape()==p.PAD_SHAPE_CIRCLE
 assert q.GetLayerSet().Contains(p.F_Cu) and q.GetLayerSet().Contains(p.F_Mask) and q.GetLayerSet().Contains(p.F_Paste)
 assert q.GetLocalSolderMaskMargin()==35000
assert len(list(u.Pads()))==9
for key in ['fixed','exclusions','functional_points','functional_pairs','functional_gaps']:assert d[key]==base[key],key
assert len(d['entries'])==183 and sum(e['mandatory'] for e in d['entries'])==55
assert {e['ref'] for e in base['entries']}-{e['ref'] for e in d['entries']}=={'C401','C402','R402'}
prior_by_ref={e['ref']:e for e in base['entries']}
for e in d['entries']:
 if e['ref']!='U401':assert e==prior_by_ref[e['ref']],e['ref']
e=next(e for e in d['entries'] if e['ref']=='U401');assert len(e['options'])==8 and e['mandatory']
def bbox(c):
 gs=[g.GetBoundingBox() for g in c.GraphicalItems() if g.GetLayer() in [p.F_CrtYd,p.B_CrtYd]]
 return [math.floor(min(g.GetLeft() for g in gs)/1000)-2,math.floor(min(g.GetTop() for g in gs)/1000)-2,math.ceil(max(g.GetRight() for g in gs)/1000)+2,math.ceil(max(g.GetBottom() for g in gs)/1000)+2]
def overlap(a,v):return min(a[2],v[2])>max(a[0],v[0]) and min(a[3],v[3])>max(a[1],v[1])
capdist=[]
for o,info in zip(e['options'],m['group_options']):
 cs=[]
 for ref in ['U401','C402','C401']:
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
 for ref,pin in [('C402','A2'),('C401','A2')]:
  a=next(q for q in cp['U401'].Pads() if q.GetNumber()==pin);z=next(q for q in cp[ref].Pads() if q.GetNumber()=='1');assert a.GetNetname()==z.GetNetname()
  distance=(abs(a.GetPosition().x-z.GetPosition().x)+abs(a.GetPosition().y-z.GetPosition().y))/1e6;assert distance<2.3
  capdist.append(distance)
# Area is summed member occupancy, not bounding boxes: preserve that distinction.
required=lambda prob:sum(min(sum((r['rect'][2]-r['rect'][0])*(r['rect'][3]-r['rect'][1]) for r in o['members']+o['shadows']) for o in e['options']) for e in prob['entries'])/1e6
assert abs(m['old_independent_reserved_area_mm2']-sum(min(sum((r['rect'][2]-r['rect'][0])*(r['rect'][3]-r['rect'][1]) for r in o['members']+o['shadows']) for o in e['options']) for e in base['entries'] if e['ref'] in ['U401','C401','C402','R402'])/1e6)<1e-9
old_report=json.loads((S/'reports/candidate-check.json').read_text());saving=required(base)-required(d);margin=old_report['area_only_margin_mm2']+saving
r=dict(components=241,connected_pin_net_matches=len(want),unchanged_native_refs=238,removed_ref='R402',modified_native_refs=['U401','C402','C401'],ERC_errors=0,ERC_warnings=0,
 function_pin_net_mapping_preserved=True,gain_B2_tied_SYS=True,hardware_gain_dB=6,required_firmware_flag='REHBER_AUDIO_GAIN_DB=6',cap_function_and_geometry_retained=True,bypass_max_L1_mm=max(capdist),
 group_options=8,entries=183,mandatory_groups=55,all_other_groups_and_fixed_functional_constraints_preserved=True,
 old_U401_only_box_area_mm2=m['old_group_area_mm2'],old_U401_caps_gain_resistor_reserved_area_mm2=m['old_independent_reserved_area_mm2'],new_group_box_area_mm2=m['new_group_area_mm2'],
 reserved_area_saving_including_routes_vias_mm2=saving,area_only_margin_mm2=margin,whole_board_placement_proven=False,physical_test=False,
 complete_routing=False,assembly_qualified=False,firmware_GPIO_unchanged=True,firmware_amplitude_compensation_required=True,PCB_sha256=hashlib.sha256((O/'rehber-pico1.kicad_pcb').read_bytes()).hexdigest(),problem_sha256=hashlib.sha256((O/'whole-board-cp/problem.json').read_bytes()).hexdigest())
(O/'reports/candidate-check.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
