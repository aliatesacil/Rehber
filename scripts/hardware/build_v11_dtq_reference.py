#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Trace manufacturer mask/paste; derive proposed copper; create isolated 6-pad reference."""
from pathlib import Path
import hashlib,json,re,subprocess,xml.etree.ElementTree as E
import pcbnew as p
from shapely.geometry import Polygon
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'nrf9151-ground-capacity/dtq-reference';O.mkdir(exist_ok=True)
source=O.parent/'sources/dtq0006a.pdf';sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
for page,name in [(2,'land'),(3,'paste')]:
 r=subprocess.run(['pdftocairo','-svg','-f',str(page),'-l',str(page),str(source),str(O/(name+'.svg'))],capture_output=True,text=True);assert r.returncode==0,r.stderr
def contours(path,color):
 segments=[]
 for element in E.parse(path).getroot().iter():
  if element.get('stroke')!=color:continue
  matrix=[float(v) for v in re.findall(r'-?\d+(?:\.\d+)?',element.get('transform',''))]
  assert len(matrix)==6 and matrix[:4]==[1,0,0,-1],matrix
  a,b,c,d,tx,ty=matrix;tokens=re.findall(r'[MLCZ]|-?\d+(?:\.\d+)?',element.get('d',''));assert tokens[0]=='M'
  start=(float(tokens[1]),float(tokens[2]));points=[start];index=3
  while index<len(tokens):
   command=tokens[index];index+=1
   if command=='Z':points.append(points[0]);continue
   assert command in ['L','C'],command
   count=2 if command=='L' else 6;numbers=[float(v) for v in tokens[index:index+count]];index+=count
   if command=='L':points.append(tuple(numbers));continue
   q1,q2,end=tuple(numbers[:2]),tuple(numbers[2:4]),tuple(numbers[4:]);start=points[-1]
   for i in range(1,33):
    t=i/32;u=1-t
    points.append(tuple(u**3*start[k]+3*u*u*t*q1[k]+3*u*t*t*q2[k]+t**3*end[k] for k in [0,1]))
  segments.append([(a*x+c*y+tx,b*x+d*y+ty) for x,y in points])
 assert 1<=len(segments)<=40,(path,color,len(segments))
 near=lambda a,b:sum((x-y)**2 for x,y in zip(a,b))<.01**2
 loops=[]
 while segments:
  current=segments.pop()
  while not near(current[0],current[-1]):
   choices=[(i,False) for i,s in enumerate(segments) if near(current[-1],s[0])]+[(i,True) for i,s in enumerate(segments) if near(current[-1],s[-1])]
   assert len(choices)==1,(path,len(choices),current[-1]);i,reverse=choices[0];nextpart=segments.pop(i)
   if reverse:nextpart.reverse()
   current+=nextpart[1:]
  loops.append(current[:-1])
 assert len(loops)==6
 return loops
blue='rgb(0%, 50%, 100%)';green='rgb(42.999268%, 94.999695%, 0%)';red='rgb(100%, 0%, 0%)'
def normalize(paths,reference):
 xs=[x for a in reference for x,y in a];ys=[y for a in reference for x,y in a];cx=(min(xs)+max(xs))/2;cy=(min(ys)+max(ys))/2
 scale=50*72/25.4;result={}
 for shape in paths:
  xy=[((x-cx)/scale,(y-cy)/scale) for x,y in shape];mx=(min(x for x,y in xy)+max(x for x,y in xy))/2;my=(min(y for x,y in xy)+max(y for x,y in xy))/2
  number=(1 if my<-.15 else 3 if my>.15 else 2) if mx<0 else (6 if my<-.15 else 4 if my>.15 else 5)
  assert number not in result;result[number]=xy
 assert set(result)==set(range(1,7));return result
land_mask=contours(O/'land.svg',green);mask=normalize(land_mask,land_mask)
# The blue dashed PDF strokes are literally fragmented by the renderer. Do not
# invent missing vertices: apply the manufacturer's explicit minimum0.05mm
# metal under mask to the traced mask instead. This is a proposed copper land,
# not a claim of byte-exact reconstruction of the dashed blue example.
copper={n:list(Polygon(shape).buffer(.05,join_style=2).exterior.coords)[:-1] for n,shape in mask.items()}
paste_shape=contours(O/'paste.svg',red);paste=normalize(paste_shape,paste_shape)
b=p.BOARD();b.SetCopperLayerCount(6);b.GetDesignSettings().SetBoardThickness(p.FromMM(.6))
f=p.FOOTPRINT(b);f.SetAttributes(p.FP_SMD);f.SetFPID(p.LIB_ID('RehberDtq','TI_DTQ0006A_TXU0101_SOURCE_REVIEW'))
f.SetReference('U909');f.SetValue('TXU0101DTQR');f.Reference().SetVisible(False);f.Value().SetVisible(False)
anchors={1:(-.3,-.4),2:(-.2,0),3:(-.3,.4),4:(.3,.4),5:(.2,0),6:(.3,-.4)}
for layer,shapes in [(p.F_Cu,copper),(p.F_Mask,mask),(p.F_Paste,paste)]:
 for num,shape in shapes.items():
  x,y=anchors[num];a=p.PAD(f);a.SetNumber(str(num) if layer==p.F_Cu else '')
  a.SetAttribute(p.PAD_ATTRIB_SMD);a.SetShape(p.PAD_SHAPE_CUSTOM);a.SetSize(p.VECTOR2I(p.FromMM(.02),p.FromMM(.02)))
  a.SetPosition(p.VECTOR2I(p.FromMM(x),p.FromMM(y)));layers=p.LSET();layers.AddLayer(layer);a.SetLayerSet(layers)
  a.AddPrimitivePoly(layer,[p.VECTOR2I(p.FromMM(q-x),p.FromMM(v-y)) for q,v in shape],0,True);f.Add(a)
for layer,w,h in [(p.F_Fab,1,.8),(p.F_CrtYd,1.5,1.8)]:
 s=p.PCB_SHAPE();s.SetShape(p.SHAPE_T_RECT);s.SetStart(p.VECTOR2I(p.FromMM(-w/2),p.FromMM(-h/2)));s.SetEnd(p.VECTOR2I(p.FromMM(w/2),p.FromMM(h/2)));s.SetLayer(layer);s.SetWidth(p.FromMM(.05));f.Add(s)
f.SetLibDescription('TI4224056/B07/2024 pages2/3 traced mask/paste;proposed copper0.05mm under mask;70um stencil example;0.4mmmaxbody. Engineering reference, not assembly qualification.')
lib=O/'RehberDtq.pretty';lib.mkdir(exist_ok=True);p.PCB_IO_MGR.PluginFind(p.PCB_IO_MGR.KICAD_SEXP).FootprintSave(str(lib),f)
mapping={1:'NRF_GPIO_3V3',2:'GND',3:'LNA_EN_IN',4:'LNA_EN_1V8',5:'NRF_GPIO_3V3',6:'LNA_1V8'}
for net in sorted(set(mapping.values())):b.Add(p.NETINFO_ITEM(b,net))
b.Add(f);f.SetPosition(p.VECTOR2I(p.FromMM(20),p.FromMM(20)))
for a in f.Pads():
 if a.GetNumber():a.SetNet(b.FindNet(mapping[int(a.GetNumber())]))
for start,end in [((18,18),(22,18)),((22,18),(22,22)),((22,22),(18,22)),((18,22),(18,18))]:
 s=p.PCB_SHAPE();s.SetShape(p.SHAPE_T_SEGMENT);s.SetStart(p.VECTOR2I(*(p.FromMM(v) for v in start)));s.SetEnd(p.VECTOR2I(*(p.FromMM(v) for v in end)));s.SetLayer(p.Edge_Cuts);s.SetWidth(p.FromMM(.05));b.Add(s)
path=O/'dtq-coex-reference.kicad_pcb';p.SaveBoard(str(path),b)
original=B/'nrf9151-compact-complete/full-candidate/rehber-v11-ground-microvia.kicad_pro';path.with_suffix('.kicad_pro').write_bytes(original.read_bytes())
path.with_suffix('.kicad_dru').write_text('''(version 1)
# TI solder-mask-defined package copper only. Other objects retain product rules.
(rule "DTQ internal copper pads"
 (condition "A.Type == 'Pad' && B.Type == 'Pad' && A.memberOfFootprint('U909') && B.memberOfFootprint('U909')")
 (constraint clearance (min 0.1mm)))
''')
(O/'fp-lib-table').write_text('(fp_lib_table (version 7) (lib (name "RehberDtq") (type "KiCad") (uri "${KIPRJMOD}/RehberDtq.pretty") (options "") (descr "TIsourceDTQreference")))\n')
for args in [['drc','--format','json','-o',str(O/'drc.json')],['export','svg','--layers','F.Cu,F.Mask,F.Paste,F.Fab,Edge.Cuts','--page-size-mode','2','-o',str(O/'preview.svg')]]:
 r=subprocess.run(['kicad-cli','pcb',*args,str(path)],capture_output=True,text=True);assert r.returncode==0,r.stderr
drc=json.loads((O/'drc.json').read_text());print('DTQreference DRC',len(drc['violations']),'open',len(drc['unconnected_items']))
assert not drc['violations'],drc['violations'][:3]
check=p.LoadBoard(str(path));chip=next(iter(check.GetFootprints()));assert {int(a.GetNumber()):a.GetNetname() for a in chip.Pads() if a.GetNumber()}==mapping
record=dict(status='NATIVE_SOURCE_DTQ_REFERENCE',numbered_copper_pads=6,separate_mask_shapes=6,separate_paste_shapes=6,
 source_curves_sampled_at_32steps=True,source_drawing_scale=50,source_drawing_revision='4224056/B07/2024',proposed_copper_mm=copper,source_mask_mm=mask,source_paste_mm=paste,
 copper_derived_from_mask_minimum_allowance_mm=.05,exact_blue_copper_reconstruction=False,
 pin_map=mapping,DRC_violations=len(drc['violations']),unconnected=len(drc['unconnected_items']),firmware_changed=False,full_board_changed=False,selected_in_BOM=False,
 footprint_height_max_mm=.4,manufacturer_example_stencil_mm=.07,
 internal_copper_pad_clearance_rule_mm=.1,other_product_rules_retained=True,
 scope='Isolated6pad footprint reference only; manufacturer irregular mask and70um stencil polygons traced; proposed copper extends mask0.05mm as manufacturer minimum. Dashed blue source contours were not reconstructed. No bypass capacitors, actual escape tracks, full238schematic substitution, signal-load/power sequencing or physical assembly validation. No full-board area/weight/runtime gain counted.',
 full_fit_proven=False,assembly_qualified=False,source_sha256={str(v.relative_to(R)):sha(v) for v in [Path(__file__),source,O.parent/'sources/txu0101.pdf',original]})
(O/'reference-check.json').write_text(json.dumps(record,indent=2)+'\n')
