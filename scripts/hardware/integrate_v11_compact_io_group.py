#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""82-part native placement plus full238-part conditional electrical candidate."""
from pathlib import Path
import copy,hashlib,json,os,subprocess
import pcbnew as p
from kicad_sexpr import parse,child,children,emit

ROOT=Path(__file__).resolve().parents[2];BASE=ROOT/'hardware/v10/research'
OUT=BASE/'nrf9151-compact-io-escape';FULL=OUT/'full-candidate';FULL.mkdir(exist_ok=True)
OLD=BASE/'nrf9151-whole-placement/full-ground-board';GROUND=OLD.parent/'ground-network'
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
record=read(OUT/'reports/extend.json');assert record['status'] in ['FEASIBLE','OPTIMAL']
pose=next(q for q in record['solution'] if q['ref']=='U101')
option=next(e for e in record['problem']['entries'] if e['ref']=='U101')['options'][pose['option']]
gallery=p.LoadBoard(str(OUT/'compact-io-group.kicad_pcb'));templates={f.GetReference():f for f in gallery.GetFootprints()}
def signature(f):
 return (f.GetReference(),f.GetValue(),f.GetLayer(),tuple(f.GetPosition()),f.GetOrientationDegrees(),
         str(f.GetFPID().GetLibNickname())+':'+str(f.GetFPID().GetLibItemName()),sorted((a.GetNumber(),a.GetNetname(),tuple(a.GetPosition()),tuple(a.GetSize())) for a in f.Pads()))
def transfer(board,replace=False):
 old={f.GetReference():f for f in board.GetFootprints()}
 preserved={ref:signature(f) for ref,f in old.items() if ref not in templates}
 for m in option['members']:
  ref=m['ref'];f=templates[ref].Duplicate()
  if m['side']=='B':f.Flip(f.GetPosition(),False)
  f.SetOrientation(p.EDA_ANGLE(m['absolute_angle'],p.DEGREES_T))
  f.SetPosition(p.VECTOR2I((100000+pose['x']+m['center_um'][0])*1000,(100000+pose['y']+m['center_um'][1])*1000))
  if replace:
   f.SetPath(old[ref].GetPath());board.DeleteNative(old[ref])
  board.Add(f)
  for a in f.Pads():
   net=a.GetNetname()
   if net:a.SetNet(board.FindNet(net))
   else:a.SetNetCode(0)
  layer=p.B_CrtYd if f.GetLayer()==p.B_Cu else p.F_CrtYd
  boxes=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==layer]
  actual=[min(q.GetLeft() for q in boxes)//1000,min(q.GetTop() for q in boxes)//1000,-(-max(q.GetRight() for q in boxes)//1000),-(-max(q.GetBottom() for q in boxes)//1000)]
  expected=[100000+pose['x']+m['rect'][0]+2,100000+pose['y']+m['rect'][1]+2,100000+pose['x']+m['rect'][2]-2,100000+pose['y']+m['rect'][3]-2]
  assert actual==expected,(ref,actual,expected)
 after={f.GetReference():f for f in board.GetFootprints()}
 assert all(signature(after[ref])==sig for ref,sig in preserved.items())
 return after
name='compact-io-82';b=p.LoadBoard(str(GROUND/'rehber-ground-network.kicad_pcb'));fps=transfer(b);assert len(fps)==82
path=OUT/(name+'.kicad_pcb');p.SaveBoard(str(path),b)
rules=(GROUND/'rehber-ground-network.kicad_dru').read_text()+'''\n(rule "EX1 internal pad pairs"
 (condition "A.Type == 'Pad' && B.Type == 'Pad' && A.memberOfFootprint('U101') && B.memberOfFootprint('U101')")
 (constraint clearance (min 0.15mm)))\n'''
(OUT/(name+'.kicad_dru')).write_text(rules)
(OUT/(name+'.kicad_pro')).write_bytes((GROUND/'rehber-ground-network.kicad_pro').read_bytes())
table=parse((GROUND/'fp-lib-table').read_text())
for lib in children(table,'lib'):
 uri=child(lib,'uri');target=Path(uri[1].replace('${KIPRJMOD}',str(GROUND))).resolve()
 uri[1]='${KIPRJMOD}/'+os.path.relpath(target,OUT)
table.append(['lib',['name','RehberCompactIO'],['type','KiCad'],['uri','${KIPRJMOD}/RehberCompactIO.pretty'],['options',''],['descr','Conditional EX1']])
table.append(['lib',['name','RehberPorts'],['type','KiCad'],['uri','${KIPRJMOD}/RehberPorts.pretty'],['options',''],['descr','Separate escape study routing ports']])
(OUT/'fp-lib-table').write_text(emit(table)+'\n')
def run(kind,path,out):
 cmd=['kicad-cli',kind,'erc' if kind=='sch' else 'drc','--format','json','-o',str(out),str(path)]
 res=subprocess.run(cmd,capture_output=True,text=True);assert res.returncode==0,res.stderr
 return read(out)
drc=run('pcb',path,OUT/'82-drc.json');assert not drc['violations'],drc['violations'][:3]
# Full schematic has new EX1 pin numbers; all logical GPIO functions retained.
oldname='rehber-v11-ground';newname='rehber-v11-compact-io'
for sch in OLD.glob('*.kicad_sch'):
 target=FULL/(newname+'.kicad_sch' if sch.stem==oldname else sch.name)
 target.write_text(sch.read_text().replace(oldname,newname))
control=FULL/'control_rehber-v10-control.kicad_sch';tree=parse(control.read_text())
symbol=next(s for s in children(child(tree,'lib_symbols'),'symbol') if s[1]=='RehberControl:TCA9539RTW')
symbol[1]='RehberCompactIO:PCAL6416AEX1'
pin_records=read(BASE/'nrf9151-compact-io/review.json')['pin_map']
mapping={r['previous_pad']:r for r in pin_records if r['pad']!='A3'}
mapping['23']=next(r for r in pin_records if r['pad']=='A3')
for unit in children(symbol,'symbol'):
 unit[1]=unit[1].replace('TCA9539RTW','PCAL6416AEX1')
 unit[:]=[v for v in unit if not(isinstance(v,list) and v and v[0]=='pin' and child(v,'number')[1]=='25')]
 for pin in children(unit,'pin'):
  previous=child(pin,'number')[1];r=mapping[previous]
  child(pin,'number')[1]=r['pad'];child(pin,'name')[1]=r['signal']
  if r['signal'] in ['VDD_I2C','VDD_P','GND']:pin[1]='power_in'
  elif r['signal']=='ADDR':pin[1]='input'
for prop in children(symbol,'property'):
 if prop[1]=='Value':prop[2]='PCAL6416AEX1'
instance=next(s for s in children(tree,'symbol') if child(s,'lib_id')[1]=='RehberControl:TCA9539RTW')
child(instance,'lib_id')[1]='RehberCompactIO:PCAL6416AEX1'
for prop in children(instance,'property'):
 if prop[1]=='Value':prop[2]='PCAL6416AEX1Z'
 if prop[1]=='Footprint':prop[2]='RehberCompactIO:NXP_PCAL6416AEX1_SOT1895-1'
 if prop[1]=='Datasheet':prop[2]='https://www.nxp.com/docs/en/data-sheet/PCAL6416A.pdf'
def at(item,x,y):
 a=child(item,'at');return abs(float(a[1])-x)<1e-6 and abs(float(a[2])-y)<1e-6
changed=removed=0
for label in children(tree,'global_label'):
 if at(label,39.37,88.9):assert label[1]=='GND';label[1]='MCU_3V3';changed+=1
for item in tree[:]:
 if not isinstance(item,list):continue
 if item and item[0]=='global_label' and at(item,39.37,93.98):tree.remove(item);removed+=1
 if item and item[0]=='wire':
  pts=children(child(item,'pts'),'xy')
  if len(pts)==2 and all(abs(float(pt[2])-93.98)<1e-6 for pt in pts) and {round(float(pt[1]),2) for pt in pts}=={43.18,39.37}:
   tree.remove(item);removed+=1
assert changed==1 and removed==2
control.write_text(emit(tree)+'\n')
standalone=copy.deepcopy(symbol);standalone[1]='PCAL6416AEX1'
(FULL/'RehberCompactIO.kicad_sym').write_text(emit(['kicad_symbol_lib',['version','20241209'],['generator','kicad_symbol_editor'],standalone])+'\n')
for kind in ['fp-lib-table','sym-lib-table']:
 original=OUT/kind if kind=='fp-lib-table' else OLD/kind
 libs=parse(original.read_text());origin=OUT if kind=='fp-lib-table' else OLD
 for lib in children(libs,'lib'):
  uri=child(lib,'uri');target=Path(uri[1].replace('${KIPRJMOD}',str(origin))).resolve();uri[1]='${KIPRJMOD}/'+os.path.relpath(target,FULL)
 if kind=='sym-lib-table':libs.append(['lib',['name','RehberCompactIO'],['type','KiCad'],['uri','${KIPRJMOD}/RehberCompactIO.kicad_sym'],['options',''],['descr','EX1 candidate pin mapping']])
 (FULL/kind).write_text(emit(libs)+'\n')
full=p.LoadBoard(str(OLD/(oldname+'.kicad_pcb')));allfps=transfer(full,True);assert len(allfps)==238
fullpath=FULL/(newname+'.kicad_pcb');p.SaveBoard(str(fullpath),full)
(FULL/(newname+'.kicad_pro')).write_bytes((OLD/(oldname+'.kicad_pro')).read_bytes())
(FULL/(newname+'.kicad_dru')).write_text(rules)
fdrc=run('pcb',fullpath,FULL/'drc.json');erc=run('sch',FULL/(newname+'.kicad_sch'),FULL/'erc.json')
violations=sum(len(sheet['violations']) for sheet in erc['sheets']);assert violations==0,violations
pins={(f.GetReference(),a.GetNumber(),a.GetNetname()) for f in allfps.values() for a in f.Pads() if a.GetNumber() and a.GetNetname()}
assert len(pins)==770,len(pins)
report=dict(status='CONDITIONAL_FULL_CANDIDATE_WITH_82_PART_NATIVE_PLACEMENT',native_subset_parts=82,native_subset_DRC=0,native_subset_unconnected=len(drc['unconnected_items']),
 full_parts=238,full_connected_pin_nets=770,full_ERC=0,full_DRC=len(fdrc['violations']),full_unconnected=len(fdrc['unconnected_items']),
 original_other_237_pin_nets_preserved=True,new_io_connected_pads=21,ground_vias_preserved=36,inner_ground_fills_preserved=2,
 integrated_poses=82,still_staged_parts=156,IOX_microvias_added_to_full_board=False,firmware_compatible=False,
 full_fit_proven=False,complete_circuit_routed=False,fabricator_accepted=False,physical_test=False,
 scope='All238 parts/26 schematics retained. EX1 replaces onlyU101 pin/land map; two original decouplers moved into a checked local group.79 original checked poses and36 ground vias/two filled zones preserved.82part subset DRC0 is not full238 fit. Microvia escape remains separate study;0x20 firmware variant not yet implemented.',
 source_sha256={str(f.relative_to(ROOT)):sha(f) for f in [Path(__file__),OUT/'reports/extend.json',OUT/'group-problem.json',OUT/'compact-io-group.kicad_pcb',OLD/(oldname+'.kicad_pcb'),GROUND/'rehber-ground-network.kicad_pcb']})
(OUT/'integration-check.json').write_text(json.dumps(report,indent=2)+'\n')
print('Native82 DRC0/',report['native_subset_unconnected'],'open;full238/770pin-nets/ERC0/DRC',report['full_DRC'],'/',report['full_unconnected'],'open;firmware/process/fullfit unresolved.')
