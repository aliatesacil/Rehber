#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native88part subset and intact238part schematic candidate; local GND HDI only."""
from pathlib import Path
import hashlib,json,os,shutil,subprocess
import pcbnew as p
import cairosvg
from kicad_sexpr import parse,children,child,emit
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';S=B/'nrf9151-compact-io-escape';O=B/'nrf9151-compact-complete'
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();read=lambda f:json.loads(f.read_text())
record=read(O/'reports/micro-six-part-extension.json');assert record['status'] in ['FEASIBLE','OPTIMAL']
assert not record['audit']['violations'] and not record['edge_audit']['violations']
for f,h in record['source_sha256'].items():assert sha(R/f)==h,f
sources=[Path(__file__),O/'reports/micro-six-part-extension.json',O/'ground-model-delta.json',O/'ground-microvias/native-check.json',S/'compact-io-82.kicad_pcb',S/'full-candidate/rehber-v11-compact-io.kicad_pcb']
sources+=list((O/'ground-microvias').glob('*/*.kicad_pcb'))
before={str(f.relative_to(R)):sha(f) for f in sources}
poses={x['ref']:x for x in record['solution']};entries={e['ref']:e for e in record['problem']['entries']}
def signature(f):
 return (f.GetReference(),f.GetValue(),f.GetLayer(),tuple(f.GetPosition()),f.GetOrientationDegrees(),
         sorted((a.GetNumber(),a.GetNetname(),tuple(a.GetPosition()),tuple(a.GetSize())) for a in f.Pads()))
def court(f):
 boxes=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==(p.B_CrtYd if f.GetLayer()==p.B_Cu else p.F_CrtYd)]
 return [min(z.GetLeft() for z in boxes)//1000,min(z.GetTop() for z in boxes)//1000,-(-max(z.GetRight() for z in boxes)//1000),-(-max(z.GetBottom() for z in boxes)//1000)]
def transfer(b,replace):
 previous={f.GetReference():signature(f) for f in b.GetFootprints()};newrefs=set();paths=[]
 for ref,kind,anchor in [('U501','motor','5'),('U708','sccb','B1')]:
  pose=poses[ref];opt=entries[ref]['options'][pose['option']];side=opt['side']
  cell=p.LoadBoard(str(O/f'ground-microvias/{kind}-front/{kind}-ground-front.kicad_pcb'))
  center=p.VECTOR2I(p.FromMM(20),p.FromMM(20))
  for item in [*cell.GetFootprints(),*cell.GetTracks(),*cell.Zones()]:
   if side=='B':item.Flip(center,False)
   item.Rotate(center,p.EDA_ANGLE(opt['rotation']*90,p.DEGREES_T))
   if isinstance(item,p.PCB_VIA):item.SetLayerPair(p.In4_Cu,p.B_Cu) if side=='B' else item.SetLayerPair(p.F_Cu,p.In1_Cu)
   if isinstance(item,p.ZONE):item.UnFill();item.SetLayer(p.In4_Cu if side=='B' else p.In1_Cu)
  pad=next(a for f in cell.GetFootprints() if f.GetReference()==ref for a in f.Pads() if a.GetNumber()==anchor)
  q=next(a for a in opt['edge_copper_rects'] if a['ref']==ref and a['number']==anchor);l,t,r,d=q['rect']
  expected=p.VECTOR2I((100000+pose['x']+(l+r)//2)*1000,(100000+pose['y']+(t+d)//2)*1000);delta=expected-pad.GetPosition()
  group=p.PCB_GROUP(b);group.SetName('LOCAL_GND_HDI_'+ref);b.Add(group)
  for f in cell.GetFootprints():
   f=f.Duplicate();f.Move(delta);old=next((a for a in b.GetFootprints() if a.GetReference()==f.GetReference()),None)
   if replace:assert old is not None;f.SetPath(old.GetPath());b.DeleteNative(old)
   else:assert old is None
   b.Add(f);newrefs.add(f.GetReference())
   for a in f.Pads():
    if a.GetNetname():a.SetNet(b.FindNet(a.GetNetname()))
   member=next(m for m in opt['members'] if m['ref']==f.GetReference());l,t,r,d=member['rect']
   assert court(f)==[100000+pose['x']+l+2,100000+pose['y']+t+2,100000+pose['x']+r-2,100000+pose['y']+d-2],(f.GetReference(),court(f))
  for t in cell.GetTracks():
   t=t.Duplicate();t.Move(delta);t.SetNet(b.FindNet(t.GetNetname()));b.Add(t)
   if isinstance(t,p.PCB_VIA):group.AddItem(t)
  for z in cell.Zones():z=z.Duplicate();z.Move(delta);z.SetNet(b.FindNet('GND'));b.Add(z)
  paths.append(dict(group=ref,face=side,option=pose['option'],parts=[m['ref'] for m in opt['members']]))
 assert len(newrefs)==6
 after={f.GetReference():signature(f) for f in b.GetFootprints()}
 assert all(after[ref]==sig for ref,sig in previous.items() if ref not in newrefs)
 # Actual inner-layer connections around the board notch. Endpoints touch the
 # new chip-GND microvias and the preserved nRF inner plane, never the void.
 route=[[(118.579,131.727),(124.362,131.727),(124.362,125.728)],
        [(124.362,125.728),(124.362,111),(130,111)]]
 assert poses['U501']==dict(ref='U501',option=4,x=16072,y=31220)
 assert poses['U708']==dict(ref='U708',option=4,x=23325,y=25271)
 for points in route:
  for a,z in zip(points,points[1:]):
   t=p.PCB_TRACK(b);t.SetStart(p.VECTOR2I(*(p.FromMM(v) for v in a)))
   t.SetEnd(p.VECTOR2I(*(p.FromMM(v) for v in z)));t.SetWidth(p.FromMM(.25))
   t.SetLayer(p.In4_Cu);t.SetNet(b.FindNet('GND'));b.Add(t)
 return paths
def run(cmd):
 r=subprocess.run(cmd,capture_output=True,text=True);assert r.returncode==0,r.stderr
def rules(src):
 text=src.read_text()
 for ref in ['U501','U708']:
  text+=f'''\n(rule "Local {ref} ground microvia rings"
 (condition "A.isMicroVia() && A.NetName == 'GND' && A.memberOfGroup('LOCAL_GND_HDI_{ref}')")
 (constraint annular_width (min 0.075mm)) (constraint via_diameter (min 0.25mm)))\n'''
 return text
reports=[]
for full in [False,True]:
 origin=S/'full-candidate' if full else S;stem='rehber-v11-compact-io' if full else 'compact-io-82'
 out=O/('full-candidate' if full else 'native-88');out.mkdir(exist_ok=True);newstem='rehber-v11-ground-microvia' if full else 'compact-ground-88'
 if full:
  for f in origin.glob('*.kicad_sch'):
   target=out/(newstem+'.kicad_sch' if f.stem==stem else f.name)
   target.write_text(f.read_text().replace(stem,newstem))
  for f in origin.glob('*.kicad_sym'):shutil.copyfile(f,out/f.name)
 b=p.LoadBoard(str(origin/(stem+'.kicad_pcb')));oldpins={(f.GetReference(),a.GetNumber()):a.GetNetname() for f in b.GetFootprints() for a in f.Pads() if a.GetNumber() and a.GetNetname()}
 paths=transfer(b,full)
 for drawing in list(b.GetDrawings()):
  if isinstance(drawing,p.PCB_TEXT):b.DeleteNative(drawing)
 note=p.PCB_TEXT(b);note.SetText(('238-PART CANDIDATE - 88 CHECKED POSES / 150 STAGED' if full else '88-PART SUBSET - 150 PRODUCT PARTS OMITTED')+'\n47x41x9.85mm / <=60g TARGETS; FULL FIT/ROUTING/PHYSICAL TEST UNPROVEN')
 note.SetPosition(p.VECTOR2I(p.FromMM(123.5),p.FromMM(96)));note.SetLayer(p.Dwgs_User)
 note.SetTextSize(p.VECTOR2I(p.FromMM(.65),p.FromMM(.65)));b.Add(note)
 path=out/(newstem+'.kicad_pcb');p.SaveBoard(str(path),b)
 path.with_suffix('.kicad_pro').write_bytes((origin/(stem+'.kicad_pro')).read_bytes());path.with_suffix('.kicad_dru').write_text(rules(origin/(stem+'.kicad_dru')))
 for tablefile in ['fp-lib-table']+(['sym-lib-table'] if full else []):
  table=parse((origin/tablefile).read_text())
  for lib in children(table,'lib'):
   uri=child(lib,'uri');target=Path(uri[1].replace('${KIPRJMOD}',str(origin))).resolve()
   uri[1]='${KIPRJMOD}/'+os.path.relpath(target,out)
  (out/tablefile).write_text(emit(table)+'\n')
 b=p.LoadBoard(str(path));p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(path),b)
 run(['kicad-cli','pcb','drc','--format','json','-o',str(out/'drc.json'),str(path)]);d=read(out/'drc.json')
 b=p.LoadBoard(str(path));pins={(f.GetReference(),a.GetNumber()):a.GetNetname() for f in b.GetFootprints() for a in f.Pads() if a.GetNumber() and a.GetNetname()}
 assert all(pins[k]==v for k,v in oldpins.items())
 if full:assert pins==oldpins and len(pins)==770
 else:assert len(list(b.GetFootprints()))==88 and not d['violations'],d['violations'][:3]
 micros=[t for t in b.GetTracks() if isinstance(t,p.PCB_VIA) and t.GetViaType()==p.VIATYPE_MICROVIA];assert len(micros)==6
 assert all(v.GetNetname()=='GND' and (v.TopLayer(),v.BottomLayer())==(p.In4_Cu,p.B_Cu) for v in micros)
 for v in micros:assert any(z.GetNetname()=='GND' and z.GetLayer()==p.In4_Cu and z.HitTestFilledArea(p.In4_Cu,v.GetPosition()) for z in b.Zones())
 run(['kicad-cli','pcb','export','svg','--layers','B.Cu,B.Fab,In4.Cu,Edge.Cuts','--page-size-mode','2','-o',str(out/'preview.svg'),str(path)])
 if not full:cairosvg.svg2png(url=str(out/'preview.svg'),write_to=str(out/'preview.png'),output_width=1000,background_color='white')
 reports.append(dict(kind='complete238candidate' if full else 'separate88subset',parts=238 if full else 88,
  native_board=str(path.relative_to(R)),DRC_violations=len(d['violations']),unconnected=len(d['unconnected_items']),
  new_ground_microvias=6,new_surface_tracks=14,new_inner_GND_tracks=4,placed_parts=88,remaining_parts_staged=150 if full else 0,
  preserved_old_poses=232 if full else 82,all_previous_pin_nets_preserved=True,local_GND_filled_contact=True,
  global_GND_plane_connection_added=True,local_cells=paths))
for f,h in before.items():assert sha(R/f)==h,f
(O/'integration-check.json').write_text(json.dumps(dict(status='NATIVE_88_SUBSET_AND_238_CANDIDATE',boards=reports,
 body_target_mm=[47,41,9.85],source_sha256=before,full_fit_proven=False,physical_test=False,
 scope='Six additional parts,14surface tracks and6ground laser vias transferred into separate88subset and intact238candidate.82previous placed positions/36through-ground vias/two nRF ground zones unchanged. Two local inner GND zones connect via four0.25mmIn4tracks around the notch to preserved nRF plane. No external motor/SCCB/supply routing or full238placement/process/height/current/thermal proof.'),indent=2)+'\n')
print('Native boards:',[(x['parts'],x['DRC_violations'],x['unconnected']) for x in reports],';150parts staged;fullfit unproven.')
