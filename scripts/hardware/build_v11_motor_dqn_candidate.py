#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Full circuit with small motor regulator, grounded thermal pad and both capacitors."""
from pathlib import Path
import copy,hashlib,json,os,re,shutil,math
import pcbnew as p
from kicad_sexpr import parse,emit,children,child
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/sccb-yzp-candidate';O=R/'hardware/v10/research/motor-dqn-candidate'
for n in ['sources','reports','preview','whole-board-cp','RehberMotorSmall.pretty']:(O/n).mkdir(parents=True,exist_ok=True)
lib='RehberMotorSmall';name='TI_DQN0004A_TPS7A02_REVIEW';symbol='TPS7A02_DQN'
remap={'1':'4','2':'2','3':'3','4':'5','5':'1'}
# Reuse the established DQN0004A peripheral custom copper/mask/paste contours.
# The central EP is a true diamond:0.58copper,0.48mask,0.45paste square at45deg.
# Mask-defined peripheral copper is enlarged0.05mm under the solder mask.
fp_source=R/'hardware/v10/electrical/footprints/RehberCamera.pretty/TI_DQN0004A_TPS7A20.kicad_mod'
# Preserve native footprint token syntax; the schematic emitter has different enums.
def top_blocks(text):
 depth=0;quoted=False;escape=False;start=None;out=[]
 for i,c in enumerate(text):
  if quoted:
   if escape:escape=False
   elif c=='\\':escape=True
   elif c=='"':quoted=False
   continue
  if c=='"':quoted=True
  elif c=='(':
   depth+=1
   if depth==2:start=i
  elif c==')':
   if depth==2:out.append(text[start:i+1])
   depth-=1
 return out
blocks=[]
for raw in top_blocks(fp_source.read_text()):
 node=parse(raw);tag=node[0]
 if tag=='model':continue
 if tag.startswith('fp_') and child(node,'layer') and child(node,'layer')[1]=='F.SilkS':continue
 if tag=='descr':raw='(descr "TPS7A02 DQN0004A4215302/E reference; mask defined; EP grounded; local 0.10mm clearance. Assembly unqualified.")'
 if tag=='property' and node[1]=='Reference':raw=raw.replace('(layer "F.SilkS")','(layer "F.SilkS") (hide yes)')
 if tag=='property' and node[1]=='Value':raw=raw.replace('TI_DQN0004A_TPS7A20','TPS7A0230PDQNR')
 if tag=='pad' and node[1]=='5':
  raw='(pad "5" smd rect (at 0 0 45) (size .58 .58) (layers "F.Cu") (zone_connect 2))'
 blocks.append(raw)
for layer,size in [('F.Mask',.48),('F.Paste',.45)]:
 blocks.append(f'(pad "" smd rect (at 0 0 45) (size {size} {size}) (layers "{layer}"))')
(O/'RehberMotorSmall.pretty'/f'{name}.kicad_mod').write_text('(footprint "'+name+'"\n'+'\n'.join(blocks)+'\n)\n')
positions={'1':[-.43,-.325],'2':[-.43,.325],'3':[.43,.325],'4':[.43,-.325],'5':[0,0]}
rows=json.loads((S/'design.json').read_text());u=next(r for r in rows if r['ref']=='U501');u.update(value='TPS7A0230PDQNR',lib=lib+':'+symbol,footprint=lib+':'+name,pins={remap[k]:('GND' if k=='4' else v) for k,v in u['pins'].items()},note='3.0V/200mA motor LDO, same function; DQN pin remap with EP5 explicitly grounded. Always-enabled from SYS. Max0.4mm package plus assumed0.15mm solder; caps retained. Local0.10mm copper process, effective C, heat, motor transient and final assembly unqualified.')
(O/'design.json').write_text(json.dumps(rows,indent=2)+'\n')
changed=[]
for file in S.glob('*.kicad_sch'):
 if file.name!='haptic_motors.kicad_sch':shutil.copyfile(file,O/file.name);continue
 d=parse(file.read_text());cached=next(v for v in children(child(d,'lib_symbols'),'symbol') if v[1]=='RehberHaptic:TPS7A02_DBV');cached[1]=u['lib']
 for prop in children(cached,'property'):
  if prop[1]=='Value':prop[2]=symbol
 for sub in children(cached,'symbol'):
  sub[1]=sub[1].replace('TPS7A02_DBV',symbol)
  for pin in children(sub,'pin'):
   oldnum=child(pin,'number')[1]
   if oldnum=='4':pin[1]='passive';child(pin,'name')[1]='EP_GND'
   child(pin,'number')[1]=remap[oldnum]
 library=copy.deepcopy(cached);library[1]=symbol
 (O/'RehberMotorSmall.kicad_sym').write_text('(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor") '+emit(library)+')\n')
 for obj in children(d,'symbol'):
  props={v[1]:v for v in children(obj,'property')}
  if props.get('Reference',[None,None,None])[2]=='U501':
   child(obj,'lib_id')[1]=u['lib'];props['Value'][2]=u['value'];props['Footprint'][2]=u['footprint']
   for pin in children(obj,'pin'):pin[1]=remap[pin[1]]
 for nc in list(children(d,'no_connect')):
  if child(nc,'at')[1:]==['91.44','86.36']:d.remove(nc)
 import uuid
 uid=lambda key:str(uuid.uuid5(uuid.NAMESPACE_URL,'rehber-motor-dqn:'+key))
 d.append(parse(f'(wire (pts (xy 91.44 86.36) (xy 95.25 86.36)) (stroke (width 0) (type default)) (uuid {uid("EP-wire")}))'))
 d.append(parse(f'(global_label "GND" (shape input) (at 95.25 86.36 0) (effects (font (size .9 .9)) (justify left)) (uuid {uid("EP-label")}))'))
 (O/file.name).write_text(emit(d)+'\n');changed.append(file.name)
shutil.copyfile(S/'rehber-pico1.kicad_pro',O/'rehber-pico1.kicad_pro')
for table in ['fp-lib-table','sym-lib-table']:
 text=(S/table).read_text()
 for uri in re.findall(r'\(uri "([^"]+)"\)',text):
  if '${KIPRJMOD}' in uri:text=text.replace(uri,'${KIPRJMOD}/'+os.path.relpath(Path(uri.replace('${KIPRJMOD}',str(S))).resolve(),O))
 suffix='RehberMotorSmall.pretty' if table=='fp-lib-table' else 'RehberMotorSmall.kicad_sym'
 i=text.rfind(')');text=text[:i]+f'(lib (name "{lib}") (type "KiCad") (uri "${{KIPRJMOD}}/{suffix}") (options "") (descr "Motor DQN candidate"))'+text[i:];(O/table).write_text(text)
b=p.LoadBoard(str(S/'rehber-pico1.kicad_pcb'));old=next(f for f in b.GetFootprints() if f.GetReference()=='U501');f=p.FootprintLoad(str(O/'RehberMotorSmall.pretty'),name);b.Add(f)
f.SetReference('U501');f.SetValue(u['value']);f.SetFPID(p.LIB_ID(lib,name));f.SetPath(old.GetPath());f.SetSheetfile(old.GetSheetfile());f.SetSheetname(old.GetSheetname());f.SetPosition(p.VECTOR2I(p.FromMM(215),p.FromMM(175)))
for q in f.Pads():
 if q.GetNumber():q.SetNet(b.FindNet(u['pins'][q.GetNumber()]))
b.DeleteNative(old)
# Rigid local group, all on same face. Staged outside the device until a
# complete placement exists. Caps retain original native lands and nets.
fps={f.GetReference():f for f in b.GetFootprints()}
for ref,xy in [('C502',(-1.75,0)),('C501',(1.75,0))]:
 c=fps[ref]
 if c.GetLayer()==p.B_Cu:c.Flip(c.GetPosition(),False)
 c.SetOrientationDegrees(90);c.SetPosition(p.VECTOR2I(p.FromMM(215+xy[0]),p.FromMM(175+xy[1])))
 # Pick the closest of the two physical capacitor orientations for supply1.
 supply=next(q for q in fps['U501'].Pads() if q.GetNumber()==('1' if ref=='C502' else '4'))
 def distance():
  q=next(q for q in c.Pads() if q.GetNumber()=='1');return abs(q.GetPosition().x-supply.GetPosition().x)+abs(q.GetPosition().y-supply.GetPosition().y)
 d90=distance();c.SetOrientationDegrees(270)
 if d90<distance():c.SetOrientationDegrees(90)
for item in list(b.GetDrawings()):
 if isinstance(item,p.PCB_TEXT):b.DeleteNative(item)
t=p.PCB_TEXT(b);t.SetText('242-PART MOTOR DQN CANDIDATE\nU501 PIN MAP AND GROUNDED EP; BOTH CAPS RETAINED\nSTAGED GROUP; FULL PLACEMENT/ROUTING INCOMPLETE');t.SetPosition(p.VECTOR2I(p.FromMM(123),p.FromMM(94)));t.SetTextSize(p.VECTOR2I(p.FromMM(.65),p.FromMM(.65)));t.SetLayer(p.Dwgs_User);b.Add(t)
p.SaveBoard(str(O/'rehber-pico1.kicad_pcb'),b)
# Native local F/B group galleries, zero assigned routes, useful for inspection.
cell=p.BOARD();cell.SetCopperLayerCount(2)
for net in sorted({q.GetNetname() for ref in ['U501','C502','C501'] for q in fps[ref].Pads() if q.GetNetname()}):cell.Add(p.NETINFO_ITEM(cell,net))
for side,cy in [('F',110),('B',117)]:
 for ref in ['U501','C502','C501']:
  c=fps[ref].Duplicate();cell.Add(c);c.SetReference(ref+'_'+side)
  c.SetPosition(c.GetPosition()+p.VECTOR2I(p.FromMM(-105),p.FromMM(cy-175)))
  if side=='B':c.Flip(p.VECTOR2I(p.FromMM(110),p.FromMM(cy)),False)
  for q in c.Pads():
   if q.GetNumber():q.SetNet(cell.FindNet(next(r for r in rows if r['ref']==ref)['pins'][q.GetNumber()]))
p.SaveBoard(str(O/'motor-cell-gallery.kicad_pcb'),cell)
shutil.copyfile(O/'rehber-pico1.kicad_pro',O/'motor-cell-gallery.kicad_pro')
# Extract courtyard bounds conservatively: line width plus2um on each edge.
def rect(c):
 gs=[g.GetBoundingBox() for g in c.GraphicalItems() if g.GetLayer() in [p.F_CrtYd,p.B_CrtYd]]
 return [math.floor(min(g.GetLeft() for g in gs)/1000)-2,math.floor(min(g.GetTop() for g in gs)/1000)-2,math.ceil(max(g.GetRight() for g in gs)/1000)+2,math.ceil(max(g.GetBottom() for g in gs)/1000)+2]
d=json.loads((S/'whole-board-cp/problem.json').read_text());old_entries=copy.deepcopy([e for e in d['entries'] if e['ref'] in ['U501','C501','C502']]);d['entries']=[e for e in d['entries'] if e['ref'] not in ['C501','C502']];entry=next(e for e in d['entries'] if e['ref']=='U501');old_area=min(o['w']*o['h'] for o in entry['options'])/1e6
opts=[];groupinfo=[]
for side in ['F','B']:
 for rot in [0,1,2,3]:
  copies=[]
  for ref in ['U501','C502','C501']:
   c=fps[ref].Duplicate()
   center=p.VECTOR2I(p.FromMM(215),p.FromMM(175))
   if side=='B':c.Flip(center,False)
   c.Rotate(center,p.EDA_ANGLE(rot*90,p.DEGREES_T));copies.append(c)
  rs=[rect(c) for c in copies];left=min(r[0] for r in rs);top=min(r[1] for r in rs);right=max(r[2] for r in rs);bottom=max(r[3] for r in rs)
  members=[dict(ref=c.GetReference(),rect=[r[0]-left,r[1]-top,r[2]-left,r[3]-top],absolute_angle=c.GetOrientationDegrees(),side=side,cell_parent='U501',kind='native DQN/cap courtyard +2um guard',rotate_relative=False) for c,r in zip(copies,rs)]
  # Reserve all space between the three courtyards for local bypass routing;
  # otherwise the solver may insert another component over the actual vias.
  xs=sorted({0,right-left,*[v for member in members for v in [member['rect'][0],member['rect'][2]]]})
  ys=sorted({0,bottom-top,*[v for member in members for v in [member['rect'][1],member['rect'][3]]]})
  shadows=[]
  for x,x2 in zip(xs,xs[1:]):
   for y,y2 in zip(ys,ys[1:]):
    if not any(a<=x and x2<=c and b<=y and y2<=e for a,b,c,e in [member['rect'] for member in members]):
     shadows.append(dict(ref='U501_ROUTE',rect=[x,y,x2,y2],side=side,kind='entire local bypass corridor reserved'))
  # Opposite-face through-via copper+0.2mm clearance+2um coordinate guard.
  for i,(vx,vy) in enumerate([(0,-1),(-.85,.95),(.85,.95)]):
   if side=='B':vx=-vx
   for _ in range(rot):vx,vy=vy,-vx
   x=round((215+vx)*1000)-left;y=round((175+vy)*1000)-top
   shadows.append(dict(ref='U501_VIA_'+str(i+1),rect=[x-402,y-402,x+402,y+402],side='B' if side=='F' else 'F',kind='through-via diameter0.4mm plus0.2mm copper clearance and2um guard'))
  opts.append(dict(side=side,rotation=rot,w=right-left,h=bottom-top,members=members,shadows=shadows))
  groupinfo.append({c.GetReference():dict(position_mm=[p.ToMM(c.GetPosition().x),p.ToMM(c.GetPosition().y)],angle_deg=c.GetOrientationDegrees(),pads={q.GetNumber():dict(net=q.GetNetname(),xy_um=[round(q.GetPosition().x/1000)-left,round(q.GetPosition().y/1000)-top]) for q in c.Pads() if q.GetNumber()}) for c in copies})
entry['options']=opts
base=S/'whole-board-cp/problem.json';d.update(scope='Full242-part Motor DQN candidate; U501 and two bypass caps preserved in smaller rigid native group',native_candidate_folder='motor-dqn-candidate',base_problem_sha256=hashlib.sha256(base.read_bytes()).hexdigest(),full_fit_proven=False)
source=dict(url='https://www.ti.com/lit/ds/symlink/tps7a02.pdf',order_url='https://www.ti.com/product/TPS7A02/part-details/TPS7A0230PDQNR',order_status='Active; TI direct page out-of-stock observed2026-10-04; not a supply commitment',document='SBVS277C September2022; DQN0004A4215302/E December2016',visual_pages=[3,5,39,40,41],DBV_to_DQN=remap,thermal_pad_added=True,pad_xy_mm=positions,maximum_body_mm=[1.05,1.05,.4],assumed_solder_mm=.15,allowed_underside_component_reserve_mm=1.4,EP_copper_mask_paste_squares_mm=[.58,.48,.45],mask_defined=True,local_copper_clearance_mm=.1,stencil_example_mm=[.075,.1],reference_JEDEC_thetaJA_C_per_W=179.1,thermal_metric_not_final_board_bound=True,assembly_qualified=False)
(O/'source.json').write_text(json.dumps(source,indent=2)+'\n')
paths=[S/'rehber-pico1.kicad_pcb',S/'design.json',base,S/'haptic_motors.kicad_sch',O/'sources/tps7a02.pdf',fp_source,Path(__file__)]
manifest=dict(scope='242parts, U501 package/pin/EP change and two capacitor positions; no complete fit',changed_native_refs=['U501','C502','C501'],unchanged_native_refs=239,changed_schematic_sheets=changed,old_group_area_mm2=old_area,new_group_area_mm2=min(o['w']*o['h'] for o in opts)/1e6,old_independent_reserved_area_mm2=sum(min(sum((q['rect'][2]-q['rect'][0])*(q['rect'][3]-q['rect'][1]) for q in o['members']+o['shadows']) for o in e['options']) for e in old_entries)/1e6,group_options=groupinfo,source_sha256={str(v.relative_to(R)):hashlib.sha256(v.read_bytes()).hexdigest() for v in paths},full_fit_proven=False,physical_test=False)
(O/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
d['source_sha256'].update({str(v.relative_to(R)):hashlib.sha256(v.read_bytes()).hexdigest() for v in [base,O/'rehber-pico1.kicad_pcb',O/'design.json',O/'manifest.json',Path(__file__)]})
(O/'whole-board-cp/problem.json').write_text(json.dumps(d,indent=2)+'\n')
hint=json.loads((S/'whole-board-cp/initial-hint.json').read_text());hint.update(problem_sha256=hashlib.sha256((O/'whole-board-cp/problem.json').read_bytes()).hexdigest(),scope='Historical positions; not a feasible solution; U501 group changed; standalone C501/C502 removed into mandatory U501 group')
hint['placements']=[v for v in hint['placements'] if v['ref'] not in ['U501','C501','C502']]
hint['unplaced']=[v for v in hint.get('unplaced',[]) if v not in ['U501','C501','C502']]
(O/'whole-board-cp/initial-hint.json').write_text(json.dumps(hint,indent=2)+'\n')
print('Motor DQN:242parts,EP5GND,both caps mandatory;group box',old_area,'->',manifest['new_group_area_mm2'])
