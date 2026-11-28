#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Three native parts, retained decouplers and8 exact group orientations."""
from pathlib import Path
import copy,hashlib,json,math,subprocess,shutil
import pcbnew as p

ROOT=Path(__file__).resolve().parents[2];BASE=ROOT/'hardware/v10/research'
OUT=BASE/'nrf9151-compact-io-escape';OUT.mkdir(exist_ok=True)
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
fullfile=BASE/'nrf9151-whole-placement/full-ground-board/rehber-v11-ground.kicad_pcb'
chipfile=BASE/'nrf9151-compact-io/compact-io-review.kicad_pcb'
source=p.LoadBoard(str(fullfile));chipboard=p.LoadBoard(str(chipfile))
template={'U101':next(f for f in chipboard.GetFootprints() if f.GetReference()=='U101'),
          **{f.GetReference():f for f in source.GetFootprints() if f.GetReference() in ['C101','C102']}}
def group(side,angle):
 fs=[]
 for ref,xy in [('U101',(0,0)),('C101',(-.6,-2.35)),('C102',(.4,-2.35))]:
  f=template[ref].Duplicate()
  if f.GetLayer()==p.B_Cu:f.Flip(f.GetPosition(),False)
  f.SetOrientation(p.EDA_ANGLE(0 if ref=='U101' else 90,p.DEGREES_T))
  f.SetPosition(p.VECTOR2I(*(p.FromMM(v) for v in xy)))
  if side=='B':f.Flip(p.VECTOR2I(0,0),False)
  f.Rotate(p.VECTOR2I(0,0),p.EDA_ANGLE(angle,p.DEGREES_T));f.Reference().SetVisible(False)
  fs.append(f)
 return fs
def court(f):
 layer=p.F_CrtYd if f.GetLayer()==p.F_Cu else p.B_CrtYd
 boxes=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==layer]
 return [min(b.GetLeft() for b in boxes)//1000-2,min(b.GetTop() for b in boxes)//1000-2,
         -(-max(b.GetRight() for b in boxes)//1000)+2,-(-max(b.GetBottom() for b in boxes)//1000)+2]
options=[];points={key:[] for key in ['U101:A2','U101:A3','C101:1','C102:1']};nativegroups=[]
for side in ['F','B']:
 for angle in [0,90,180,270]:
  fs=group(side,angle);boxes={f.GetReference():court(f) for f in fs}
  l=min(q[0] for q in boxes.values());t=min(q[1] for q in boxes.values());r=max(q[2] for q in boxes.values());d=max(q[3] for q in boxes.values())
  members=[];copper=[]
  for f in fs:
   ref=f.GetReference();q=boxes[ref]
   members.append(dict(ref=ref,rect=[q[0]-l,q[1]-t,q[2]-l,q[3]-t],side=side,
                       kind='native courtyard +2um guard;conditionalEX1 with retained decouplers',
                       absolute_angle=f.GetOrientationDegrees(),rotate_relative=bool(angle),
                       center_um=[round(f.GetPosition().x/1000)-l,round(f.GetPosition().y/1000)-t]))
   for i,a in enumerate(f.Pads()):
    if not any(p.IsCopperLayer(z) for z in a.GetLayerSet().Seq()):continue
    q=a.GetBoundingBox();name_net=a.GetNetname().removeprefix('NEW_')
    copper.append(dict(ref=ref,pad_item=i,number=a.GetNumber(),net=name_net,
                  rect=[q.GetLeft()//1000-l,q.GetTop()//1000-t,-(-q.GetRight()//1000)-l,-(-q.GetBottom()//1000)-t]))
    key=ref+':'+a.GetNumber()
    if key in points:points[key].append(dict(offset_um=[round(a.GetPosition().x/1000)-l,round(a.GetPosition().y/1000)-t],side=side))
  for a,b in [('U101:A2','C101:1'),('U101:A3','C102:1')]:
   length=sum(abs(x-y) for x,y in zip(points[a][-1]['offset_um'],points[b][-1]['offset_um']));assert length<=1500,(a,b,length)
  options.append(dict(side=side,rotation=angle//90,w=r-l,h=d-t,members=members,shadows=[],edge_copper_rects=copper))
  nativegroups.append((fs,l,t))
parentfile=BASE/'nrf9151-edge-placement/fixture2mm/problem.json';model=read(parentfile)
model['entries']=[e for e in model['entries'] if e['ref'] not in ['C101','C102']]
entry=next(e for e in model['entries'] if e['ref']=='U101');entry['options']=options
for key,offsets in points.items():model['functional_points'][key]=dict(entry='U101',options=offsets)
for a,b in [('U101:A2','C101:1'),('U101:A3','C102:1')]:
 model['functional_pairs'].append({'from':a,'to':b,'max_L1_um':1500,'same_face':True,'net':'MCU_3V3','scope':'EX1 local retained bypass;1.5mm project limit, not measured transient qualification'})
model['scope']='Conditional EX1 replaces only U101 geometry/pinmap; retained C101/C102 grouped with it. All other236 physical members unchanged. Full238 circuit compulsory in whole mode; no manufacturing/firmware/full fit claim.'
model['compact_io_variant']=dict(part='PCAL6416AEX1Z',manufacturing_accepted=False,firmware_compatible=False,interior_escape_file='hardware/v10/research/nrf9151-compact-io-escape/escape-check.json',local_escape_only=True)
model['parent_problem_sha256']=sha(parentfile);model['native_candidate_folder']=str(OUT.relative_to(ROOT))
assert len(model['entries'])==183 and sum(len(e['options'][0]['members']) for e in model['entries'])==236
(OUT/'group-problem.json').write_text(json.dumps(model,indent=2)+'\n')
# Native three-component gallery at first orientation; no substitute for full PCB.
b=p.BOARD();b.SetCopperLayerCount(6);b.GetDesignSettings().SetBoardThickness(p.FromMM(.6));nets={}
for f in group('F',0):
 f.Move(p.VECTOR2I(p.FromMM(10),p.FromMM(10)));b.Add(f)
 for a in f.Pads():
  name=a.GetNetname().removeprefix('NEW_')
  if not name:a.SetNetCode(0);continue
  if name not in nets:nets[name]=p.NETINFO_ITEM(b,name);b.Add(nets[name])
  a.SetNet(nets[name])
for start,end in [((6,5),(14,5)),((14,5),(14,14)),((14,14),(6,14)),((6,14),(6,5))]:
 e=p.PCB_SHAPE(b);e.SetShape(p.SHAPE_T_SEGMENT);e.SetLayer(p.Edge_Cuts);e.SetWidth(p.FromMM(.05));e.SetStart(p.VECTOR2I(*(p.FromMM(v) for v in start)));e.SetEnd(p.VECTOR2I(*(p.FromMM(v) for v in end)));b.Add(e)
name='compact-io-group';path=OUT/(name+'.kicad_pcb');p.SaveBoard(str(path),b)
caplib=OUT/'Capacitor_SMD.pretty';caplib.mkdir(exist_ok=True)
shutil.copyfile(BASE/'nrf9151-packing-extension/spacing-candidate/footprints/Capacitor_SMD.pretty/C_0402_1005Metric.kicad_mod',caplib/'C_0402_1005Metric.kicad_mod')
table=(OUT/'fp-lib-table').read_text()
if '"Capacitor_SMD"' not in table:
 table=table.rstrip()[:-1]+' (lib (name "Capacitor_SMD") (type "KiCad") (uri "${KIPRJMOD}/Capacitor_SMD.pretty") (options "") (descr "Retained native decouplers")))\n'
 (OUT/'fp-lib-table').write_text(table)
shutil.copyfile(chipfile.with_suffix('.kicad_pro'),OUT/(name+'.kicad_pro'))
shutil.copyfile(chipfile.with_suffix('.kicad_dru'),OUT/(name+'.kicad_dru'))
run=subprocess.run(['kicad-cli','pcb','drc','--format','json','-o',str(OUT/'group-drc.json'),str(path)],capture_output=True,text=True);assert run.returncode==0,run.stderr
drc=read(OUT/'group-drc.json');assert not drc['violations'],drc['violations'][:3]
report=dict(status='NATIVE_THREE_PART_GROUP_PASS',group_physical_parts=3,whole_entries=183,whole_physical_parts_including_fixed=238,
            first_orientation_envelope_um=[options[0]['w'],options[0]['h']],options=8,retained_bypass_refs=['C101','C102'],
            native_supply_L1_um=[sum(abs(x-y) for x,y in zip(points[a][0]['offset_um'],points[b][0]['offset_um'])) for a,b in [('U101:A2','C101:1'),('U101:A3','C102:1')]],
            DRC_violations=0,unconnected=len(drc['unconnected_items']),full_fit_proven=False,manufacturing_qualified=False,firmware_changed=False,
            source_sha256={str(f.relative_to(ROOT)):sha(f) for f in [Path(__file__),parentfile,fullfile,chipfile]})
(OUT/'group-check.json').write_text(json.dumps(report,indent=2)+'\n');print('Three-part group',report['first_orientation_envelope_um'],'um; bypass L1',report['native_supply_L1_um'],';DRC0,',report['unconnected'],'open;238part variant retained.')
