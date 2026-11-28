#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent native topology, package and all-options geometry checks."""
from pathlib import Path
from collections import Counter
import copy,csv,hashlib,json,math,xml.etree.ElementTree as ET
import pcbnew as p
from kicad_sexpr import parse,children,child
from audit_whole_placement import audit
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/bias-consolidation';O=R/'hardware/v10/research/resistor-array-candidate'
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
m=read(O/'manifest.json');before={r['ref']:r for r in read(S/'design.json')};after={r['ref']:r for r in read(O/'design.json')}
drop=set(m['removed_refs']);groups=m['groups']
for name,h in m['source_sha256'].items():assert sha(R/name)==h,name
assert set(after)==(set(before)-drop)|set(groups) and len(after)==231
assert all(after[r]==before[r] for r in set(before)-drop)
# Expand arrays back into their four independent edges. A common-bus symbol or
# accidental RN101 pin6 ground would fail this comparison despite ERC passing.
oldedges=Counter((r,tuple(sorted(before[r]['pins'].values()))) for r in drop)
newedges=Counter()
for ref,refs in groups.items():
 for i,old in enumerate(refs,1):
  newedges[(old,tuple(sorted([after[ref]['pins'][str(i)],after[ref]['pins'][str(9-i)]])))]+=1
assert oldedges==newedges
with (O/'bom.csv').open() as f:bom={r['ref']:r for r in csv.DictReader(f)}
assert set(bom)==set(after)
for ref,row in after.items():assert bom[ref]=={key:row.get(key,'') for key in bom[ref]},ref

def fps(t):return {next(q[2] for q in children(f,'property') if q[1]=='Reference'):f for f in children(t,'footprint')}
a=parse((S/'rehber-pico1.kicad_pcb').read_text());b=parse((O/'rehber-pico1.kicad_pcb').read_text())
fa,fb=fps(a),fps(b)
for ref in drop:a.remove(fa[ref])
for ref in groups:b.remove(fb[ref])
assert a==b,'Unrelated PCB token changed'
for path in S.glob('*.kicad_sch'):
 a=parse(path.read_text());b=parse((O/path.name).read_text())
 ids=set(m['removed_schematic_uuids'].get(path.name,[]))
 for obj in list(a):
  if isinstance(obj,list) and children(obj,'uuid') and child(obj,'uuid')[1] in ids:a.remove(obj)
 if path.name=='rehber-pico1.kicad_sch':
  obj=next(s for s in children(b,'sheet') if child(s,'uuid')[1]==m['added_sheet_uuid']);b.remove(obj)
 assert a==b,path.name
board=p.LoadBoard(str(O/'rehber-pico1.kicad_pcb'));assert board and not board.GetTracks()
fs={f.GetReference():f for f in board.GetFootprints()};assert set(fs)==set(after)
expected={(ref,pin):net for ref,row in after.items() for pin,net in row['pins'].items() if net is not None}
got={(ref,q.GetNumber()):q.GetNetname() for ref,f in fs.items() for q in f.Pads() if q.GetNumber() and after[ref]['pins'][q.GetNumber()] is not None}
assert expected==got and len(got)==771
xml=ET.parse(O/'candidate.net.xml').getroot();comps={c.attrib['ref']:c for c in xml.findall('components/comp')}
assert set(comps)==set(after)
for ref,row in after.items():
 assert comps[ref].findtext('value')==row['value'] and comps[ref].findtext('footprint')==row['footprint']
got={}
for net in xml.findall('nets/net'):
 for node in net.findall('node'):
  key=(node.attrib['ref'],node.attrib['pin'])
  if key in expected:got[key]=net.attrib['name']
assert got==expected
assert not [v for sheet in read(O/'reports/erc.json')['sheets'] for v in sheet['violations']]
problem=read(O/'problem.json');parent=read(S/'problem.json')
assert len(problem['entries'])==173
old={e['ref']:e for e in parent['entries']};new={e['ref']:e for e in problem['entries']}
assert all(new[ref]==old[ref] for ref in set(old)-drop)
for key in ['fixed','exclusions','functional_points','functional_pairs','functional_gaps','hard_nonoverlap_pairs','functional_clusters']:
 assert problem[key]==parent[key],key
geometry=[]
for ref in groups:
 base=fs[ref]
 for index,option in enumerate(new[ref]['options']):
  f=base.Duplicate();board.Add(f)
  if option['side']=='B':f.Flip(f.GetPosition(),False)
  f.SetOrientation(p.EDA_ANGLE(option['members'][0]['absolute_angle'],p.DEGREES_T))
  layer=p.B_CrtYd if option['side']=='B' else p.F_CrtYd
  boxes=[s.GetBoundingBox() for s in f.GraphicalItems() if s.GetLayer()==layer]
  assert len(boxes)==1
  box=boxes[0];width=round(box.GetWidth()/1000);height=round(box.GetHeight()/1000)
  assert (option['w'],option['h'])==(width+4,height+4),(ref,index,width,height)
  assert option['members']==[dict(ref=ref,rect=[0,0,option['w'],option['h']],side=option['side'],kind='active courtyard',rotate_relative=bool(option['rotation']),absolute_angle=option['members'][0]['absolute_angle'])]
  assert not option['shadows']
  geometry.append(dict(ref=ref,option=index,native_courtyard_um=[width,height],reserve_um=[option['w'],option['h']]))
  board.DeleteNative(f)
 # Independently check physical land positions/sizes against the manufacturer drawing.
 pads={q.GetNumber():q for q in base.Pads()}
 assert set(pads)==set('12345678')
 for i in range(1,5):
  for number,y in [(i,.2875),(9-i,-.2875)]:
   q=pads[str(number)];pos=q.GetPosition()-base.GetPosition()
   assert abs(p.ToMM(pos.x)-(-.6+(i-1)*.4))<1e-6 and abs(p.ToMM(pos.y)-y)<1e-6
   assert abs(p.ToMM(q.GetSize().x)-.2)<1e-6 and abs(p.ToMM(q.GetSize().y)-.325)<1e-6
   assert abs(p.ToMM(q.GetLocalSolderMaskMargin())-.025)<1e-6
seed=read(O/'seed.json');assert seed['problem_sha256']==sha(O/'problem.json')
checked=audit(problem,seed['placements']);assert checked['violations']==seed['violations']
assert len(checked['functional_pairs'])==8 and len(problem['hard_nonoverlap_pairs'])==3
covered={q['ref'] for q in problem['fixed']}|{x['ref'] for e in problem['entries'] for x in e['options'][0]['members']}
assert set(fs)<=covered and covered-set(fs)=={'CAM_BODY','CAM_NECK','CAM_TAIL','J2_ASSEMBLY_SUPPORT'}
gain=8*1.404*.904-sum(new[ref]['options'][0]['w']*new[ref]['options'][0]['h']/1e6 for ref in groups)
assert math.isclose(gain,m['area_reduction_mm2'],abs_tol=1e-9)
screen=read(O/'electrical-screen.json')
for name,h in screen['source_sha256'].items():assert sha(R/name)==h,name
assert len(screen['cases'])==8 and all(c['passes_assumed_DC_budget'] for c in screen['cases'])
assert not screen['full_electrical_qualification']
inputs=[Path(__file__),O/'manifest.json',O/'design.json',O/'bom.csv',O/'problem.json',O/'seed.json',O/'electrical-screen.json',O/'candidate.net.xml',O/'reports/erc.json',O/'rehber-pico1.kicad_pcb',O/'RehberArray.kicad_sym']+list(O.glob('*.kicad_sch'))+list((O/'RehberArray.pretty').glob('*'))
report=dict(components=231,connected_pin_nets=771,nominal_resistor_edges_preserved=8,
 unrelated_native_PCB_tokens_unchanged=True,unrelated_schematic_objects_unchanged=True,
 ERC_violations=0,tracks=0,placement_entries=173,independent_RC_and_arrays=118,
 native_array_option_geometry=geometry,all_native_footprints_accounted=True,
 functional_rules=8,hard_pairs=3,seed_overlaps=len(checked['violations']),seed_overlap_area_mm2=sum(v['area_um2'] for v in checked['violations'])/1e6,
 packing_reserve_reduction_mm2=gain,full_fit_proven=False,physical_test=False,electrical_qualified=False,
 source_sha256={str(f.relative_to(R)):sha(f) for f in inputs})
(O/'reports/check.json').write_text(json.dumps(report,indent=2)+'\n')
print('231packages /771pin-nets /8preservededges /ERC0 /8native-face-angle cases; area gain',round(gain,6),'mm2. Seedoverlaps',report['seed_overlaps'])
