#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Full circuit/native parity and independent fixed-path placement screen."""
from pathlib import Path
import hashlib,json,re,xml.etree.ElementTree as ET,math
import pcbnew as p
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/supervisor-drv-candidate';O=R/'hardware/v10/research/flex-lap-candidate'
man=json.loads((O/'manifest.json').read_text());d=json.loads((O/'whole-board-cp/problem.json').read_text());base=json.loads((S/'whole-board-cp/problem.json').read_text())
for hmap in [man['source_sha256'],d['source_sha256']]:
 for path,sha in hmap.items():assert hashlib.sha256((R/path).read_bytes()).hexdigest()==sha,path
oldrows={r['ref']:r for r in json.loads((S/'design.json').read_text())};rows={r['ref']:r for r in json.loads((O/'design.json').read_text())}
assert set(rows)==set(oldrows) and len(rows)==242
for ref in rows:
 assert rows[ref]['pins']==oldrows[ref]['pins']
 if ref!='J2':assert rows[ref]==oldrows[ref]
b=p.LoadBoard(str(O/'rehber-pico1.kicad_pcb'));old=p.LoadBoard(str(S/'rehber-pico1.kicad_pcb'));fps={f.GetReference():f for f in b.GetFootprints()};prev={f.GetReference():f for f in old.GetFootprints()};assert set(fps)==set(rows)
def graphic(g):
 if isinstance(g,p.PCB_TEXT):return ('text',g.GetText(),tuple(g.GetPosition()),tuple(g.GetTextSize()),g.GetLayer(),g.GetTextAngle().AsDegrees())
 return ('shape',g.GetShape(),tuple(g.GetStart()),tuple(g.GetEnd()),g.GetLayer(),g.GetWidth())
def sig(f):
 return (str(f.GetFPID()),f.GetValue(),tuple(f.GetPosition()),f.GetLayer(),f.GetOrientationDegrees(),sorted((q.GetNumber(),q.GetNetname(),tuple(q.GetPosition()),tuple(q.GetSize()),tuple(q.GetDrillSize()),q.GetShape(),q.GetAttribute(),q.GetLayerSet().FmtHex(),q.GetLocalSolderMaskMargin(),q.GetLocalSolderPasteMargin()) for q in f.Pads()),sorted(graphic(g) for g in f.GraphicalItems()))
# SWIG LIB_ID string contains pointer identity; use its actual fields instead.
def native(f):return (str(f.GetFPID().GetLibNickname()),str(f.GetFPID().GetLibItemName()),*sig(f)[1:])
for ref in set(fps)-{'J2'}:assert native(fps[ref])==native(prev[ref]),ref
want={(ref,pin):net for ref,r in rows.items() for pin,net in r['pins'].items() if net is not None};got={}
for ref,f in fps.items():
 assert f.GetValue()==rows[ref]['value']
 assert str(f.GetFPID().GetLibNickname())+':'+str(f.GetFPID().GetLibItemName())==rows[ref]['footprint']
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
for key in ['entries','exclusions','functional_points','functional_pairs','functional_gaps']:
 assert d[key]==base[key],key
assert len(d['entries'])==188 and sum(v['mandatory'] for v in d['entries'])==55
fixed={v['ref']:v for v in d['fixed']};prior={v['ref']:v for v in base['fixed']}
assert set(fixed)==set(prior)|{'J2_ASSEMBLY_SUPPORT'}
for ref in prior:
 if ref.startswith('CAM_'):assert fixed[ref]['rect']==[v+(300 if i%2 else 0) for i,v in enumerate(prior[ref]['rect'])]
 elif ref!='J2':assert fixed[ref]==prior[ref]
def overlap(a,b):return min(a[2],b[2])>max(a[0],b[0]) and min(a[3],b[3])>max(a[1],b[1])
assert not [(a['ref'],v['ref']) for i,a in enumerate(d['fixed']) for v in d['fixed'][i+1:] if a['side']==v['side'] and overlap(a['rect'],v['rect'])]
# FPC extreme tolerance envelope exactly reserved, not the old connector-only box.
fpc=json.loads((R/'hardware/v10/research/battery-flex-2layer/design.json').read_text())['formed'];last=math.ceil((fpc['tail_end_x_mm']+.2)*1000)
assert fixed['J2']['rect']==[16000,21175,last,26175]
assert fixed['J2_ASSEMBLY_SUPPORT']['rect']==[math.floor((fpc['bend_end_x_mm']-.25)*1000),21175,last,26175]
assert fixed['J2_ASSEMBLY_SUPPORT']['side']=='B'
assert fixed['J2']['rect'][1]-fixed['U601']['rect'][3]==50
assert fixed['CAM_TAIL']['rect'][1]-fixed['J2']['rect'][3]==100
j=fps['J2'];assert j.GetLayer()==p.F_Cu and j.GetPadCount()==3
for q in j.Pads():
 assert q.IsOnLayer(p.F_Cu) and q.IsOnLayer(p.F_Mask) and not q.IsOnLayer(p.F_Paste)
 assert tuple(q.GetDrillSize())==(0,0)
 bb=q.GetBoundingBox();a=[(bb.GetLeft()/1000)-100000,(bb.GetTop()/1000)-100000,(bb.GetRight()/1000)-100000,(bb.GetBottom()/1000)-100000]
 for area in [fixed['J2']['rect'],fixed['J2_ASSEMBLY_SUPPORT']['rect']]:assert area[0]<=a[0]<a[2]<=area[2] and area[1]<=a[1]<a[3]<=area[3]
# The existing case has an inner 45x39mm rounded rectangle at(1,1), R4.
# Screen camera corners against that XY cavity. No window/standoff/Z qualification.
def cavity_clearance(x,y):
 dx=max(5-x,0,x-42);dy=max(5-y,0,y-36)
 return 4-math.hypot(dx,dy)
case_gap=min(cavity_clearance(x/1000,y/1000) for ref in fixed if ref.startswith('CAM_') for x in [fixed[ref]['rect'][0],fixed[ref]['rect'][2]] for y in [fixed[ref]['rect'][1],fixed[ref]['rect'][3]])
assert case_gap>0
def area_union(rs):
 xs=sorted({v for a in rs for v in [a[0],a[2]]});area=0
 for x,x2 in zip(xs,xs[1:]):
  spans=sorted((b,e) for a,b,c,e in rs if a<x2 and c>x);end=None;length=0
  for y,y2 in spans:
   if end is None or y>end:length+=y2-y;end=y2
   elif y2>end:length+=y2-end;end=y2
  area+=(x2-x)*length
 return area/1e6
free={}
for side in ['F','B']:
 rs=[[max(2000,a),max(2000,b),min(45000,c),min(39000,e)] for a,b,c,e in d['exclusions']+[q['rect'] for q in d['fixed'] if q['side']==side]]
 rs=[v for v in rs if v[0]<v[2] and v[1]<v[3]];free[side]=43*37-area_union(rs)
required=sum(min(sum((q['rect'][2]-q['rect'][0])*(q['rect'][3]-q['rect'][1]) for q in o['members']+o['shadows']) for o in e['options']) for e in d['entries'])/1e6
report=dict(components=242,connected_pin_net_matches=len(want),unchanged_native_refs=241,modified_native_refs=['J2'],ERC_errors=0,ERC_warnings=0,entries=188,mandatory=55,all_prior_functional_rules_preserved=True,fixed_same_face_overlaps=0,FPC_modem_gap_mm=.05,FPC_camera_gap_mm=.1,camera_inner_case_XY_gap_mm=case_gap,free_area_by_face_mm2=free,minimum_required_movable_area_mm2=required,area_only_margin_mm2=sum(free.values())-required,whole_board_placement_proven=False,pack_and_lap_qualified=False,physical_test=False,problem_sha256=hashlib.sha256((O/'whole-board-cp/problem.json').read_bytes()).hexdigest(),board_sha256=hashlib.sha256((O/'rehber-pico1.kicad_pcb').read_bytes()).hexdigest())
(O/'reports/candidate-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
