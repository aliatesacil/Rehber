#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Full circuit with pin-remapped small SCCB translator and both bypass caps."""
from pathlib import Path
import copy,hashlib,json,os,re,shutil,math
import pcbnew as p
from kicad_sexpr import parse,emit,children,child
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/flex-lap-candidate';O=R/'hardware/v10/research/sccb-yzp-candidate'
for n in ['sources','reports','preview','whole-board-cp','RehberSccb.pretty']:(O/n).mkdir(parents=True,exist_ok=True)
lib='RehberSccb';name='TI_YZP0008_TCA9406';symbol='TCA9406YZP'
remap={'1':'A1','2':'B1','3':'C1','4':'D1','5':'D2','6':'C2','7':'B2','8':'A2'}
positions={row+str(col):[-.25 if col==1 else .25,-.75+i*.5] for i,row in enumerate('ABCD') for col in [1,2]}
fp=[f'(footprint "{name}" (version 20241229) (generator "pcbnew") (layer "F.Cu") (attr smd)',
 '(descr "TI YZP0008 drawing4223082/A07/2016;8x0.23mm NSMD lands and separate0.25mm paste R0.05. A1 top-left. Assembly/routing not qualified.")',
 '(fp_rect (start -.75 -1.25) (end .75 1.25) (stroke (width .05) (type default)) (fill none) (layer "F.CrtYd"))',
 '(fp_rect (start -.459 -.959) (end .459 .959) (stroke (width .05) (type default)) (fill none) (layer "F.Fab"))',
 '(fp_line (start -.459 -.65) (end -.15 -.959) (stroke (width .05) (type default)) (layer "F.Fab"))',
 '(fp_text reference "REF**" (at 0 -1.6) (layer "F.Fab") (effects (font (size .4 .4) (thickness .08))))',
 '(fp_text value "TCA9406YZPR" (at 0 1.6) (layer "F.Fab") (effects (font (size .4 .4) (thickness .08))))']
for pin,(x,y) in positions.items():
 fp.append(f'(pad "{pin}" smd circle (at {x} {y}) (size .23 .23) (layers "F.Cu" "F.Mask") (solder_mask_margin .04))')
 fp.append(f'(pad "" smd roundrect (at {x} {y}) (size .25 .25) (layers "F.Paste") (roundrect_rratio .2))')
fp.append(')');(O/'RehberSccb.pretty'/(name+'.kicad_mod')).write_text('\n'.join(fp)+'\n')
rows=json.loads((S/'design.json').read_text());u=next(r for r in rows if r['ref']=='U708');u.update(value='TCA9406YZPR',lib=lib+':'+symbol,footprint=lib+':'+name,pins={remap[k]:v for k,v in u['pins'].items()},note='YZP ball remap; same TCA9406 SCCB isolation/function as DCU.1.8V A/3.3V B, OE from CAM_RESET_N_CMD. Both100nF bypass retained. Max0.5mm package height; assembly, bus waveform and full route unqualified.')
(O/'design.json').write_text(json.dumps(rows,indent=2)+'\n')
changed=[]
for file in S.glob('*.kicad_sch'):
 if file.name!='camera_control_bus.kicad_sch':shutil.copyfile(file,O/file.name);continue
 d=parse(file.read_text());cached=next(v for v in children(child(d,'lib_symbols'),'symbol') if v[1]=='RehberCamera:TCA9406DCU');cached[1]=u['lib']
 for prop in children(cached,'property'):
  if prop[1]=='Value':prop[2]=symbol
 for sub in children(cached,'symbol'):
  sub[1]=sub[1].replace('TCA9406DCU',symbol)
  for pin in children(sub,'pin'):child(pin,'number')[1]=remap[child(pin,'number')[1]]
 library=copy.deepcopy(cached);library[1]=symbol
 (O/'RehberSccb.kicad_sym').write_text('(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor") '+emit(library)+')\n')
 for obj in children(d,'symbol'):
  props={v[1]:v for v in children(obj,'property')}
  if props.get('Reference',[None,None,None])[2]=='U708':
   child(obj,'lib_id')[1]=u['lib'];props['Value'][2]=u['value'];props['Footprint'][2]=u['footprint']
   for pin in children(obj,'pin'):pin[1]=remap[pin[1]]
 (O/file.name).write_text(emit(d)+'\n');changed.append(file.name)
shutil.copyfile(S/'rehber-pico1.kicad_pro',O/'rehber-pico1.kicad_pro')
for table in ['fp-lib-table','sym-lib-table']:
 text=(S/table).read_text()
 for uri in re.findall(r'\(uri "([^"]+)"\)',text):
  if '${KIPRJMOD}' in uri:text=text.replace(uri,'${KIPRJMOD}/'+os.path.relpath(Path(uri.replace('${KIPRJMOD}',str(S))).resolve(),O))
 suffix='RehberSccb.pretty' if table=='fp-lib-table' else 'RehberSccb.kicad_sym'
 i=text.rfind(')');text=text[:i]+f'(lib (name "{lib}") (type "KiCad") (uri "${{KIPRJMOD}}/{suffix}") (options "") (descr "SCCB YZP candidate"))'+text[i:];(O/table).write_text(text)
b=p.LoadBoard(str(S/'rehber-pico1.kicad_pcb'));old=next(f for f in b.GetFootprints() if f.GetReference()=='U708');f=p.FootprintLoad(str(O/'RehberSccb.pretty'),name);b.Add(f)
f.SetReference('U708');f.SetValue(u['value']);f.SetFPID(p.LIB_ID(lib,name));f.SetPath(old.GetPath());f.SetSheetfile(old.GetSheetfile());f.SetSheetname(old.GetSheetname());f.SetPosition(p.VECTOR2I(p.FromMM(215),p.FromMM(160)))
for q in f.Pads():
 if q.GetNumber():q.SetNet(b.FindNet(u['pins'][q.GetNumber()]))
b.DeleteNative(old)
# Rigid local group, all on same face. Staged outside the device until a
# complete placement exists. Caps retain original native lands and nets.
fps={f.GetReference():f for f in b.GetFootprints()}
for ref,xy in [('C718',(-1.3,.5)),('C719',(1.3,-.5))]:
 c=fps[ref]
 if c.GetLayer()==p.B_Cu:c.Flip(c.GetPosition(),False)
 c.SetOrientationDegrees(90);c.SetPosition(p.VECTOR2I(p.FromMM(215+xy[0]),p.FromMM(160+xy[1])))
 # Pick the closest of the two physical capacitor orientations for supply1.
 supply=next(q for q in fps['U708'].Pads() if q.GetNumber()==('C1' if ref=='C718' else 'B2'))
 def distance():
  q=next(q for q in c.Pads() if q.GetNumber()=='1');return abs(q.GetPosition().x-supply.GetPosition().x)+abs(q.GetPosition().y-supply.GetPosition().y)
 d90=distance();c.SetOrientationDegrees(270)
 if d90<distance():c.SetOrientationDegrees(90)
for item in list(b.GetDrawings()):
 if isinstance(item,p.PCB_TEXT):b.DeleteNative(item)
t=p.PCB_TEXT(b);t.SetText('242-PART SCCB YZP CANDIDATE\nU708 BALL MAP CHANGED; BOTH BYPASS CAPS RETAINED\nSTAGED GROUP; FULL PLACEMENT/ROUTING INCOMPLETE');t.SetPosition(p.VECTOR2I(p.FromMM(123),p.FromMM(94)));t.SetTextSize(p.VECTOR2I(p.FromMM(.65),p.FromMM(.65)));t.SetLayer(p.Dwgs_User);b.Add(t)
p.SaveBoard(str(O/'rehber-pico1.kicad_pcb'),b)
# Native local F/B group galleries, zero assigned routes, useful for inspection.
cell=p.BOARD();cell.SetCopperLayerCount(2)
for net in sorted({q.GetNetname() for ref in ['U708','C718','C719'] for q in fps[ref].Pads() if q.GetNetname()}):cell.Add(p.NETINFO_ITEM(cell,net))
for side,cy in [('F',110),('B',117)]:
 for ref in ['U708','C718','C719']:
  c=fps[ref].Duplicate();cell.Add(c);c.SetReference(ref+'_'+side)
  c.SetPosition(c.GetPosition()+p.VECTOR2I(p.FromMM(-105),p.FromMM(cy-160)))
  if side=='B':c.Flip(p.VECTOR2I(p.FromMM(110),p.FromMM(cy)),False)
  for q in c.Pads():
   if q.GetNumber():q.SetNet(cell.FindNet(next(r for r in rows if r['ref']==ref)['pins'][q.GetNumber()]))
p.SaveBoard(str(O/'sccb-cell-gallery.kicad_pcb'),cell)
shutil.copyfile(O/'rehber-pico1.kicad_pro',O/'sccb-cell-gallery.kicad_pro')
# Extract courtyard bounds conservatively: line width plus2um on each edge.
def rect(c):
 gs=[g.GetBoundingBox() for g in c.GraphicalItems() if g.GetLayer() in [p.F_CrtYd,p.B_CrtYd]]
 return [math.floor(min(g.GetLeft() for g in gs)/1000)-2,math.floor(min(g.GetTop() for g in gs)/1000)-2,math.ceil(max(g.GetRight() for g in gs)/1000)+2,math.ceil(max(g.GetBottom() for g in gs)/1000)+2]
d=json.loads((S/'whole-board-cp/problem.json').read_text());entry=next(e for e in d['entries'] if e['ref']=='U708');old_area=min(o['w']*o['h'] for o in entry['options'])/1e6
opts=[];groupinfo=[]
for side in ['F','B']:
 for rot in [0,1,2,3]:
  copies=[]
  for ref in ['U708','C718','C719']:
   c=fps[ref].Duplicate()
   center=p.VECTOR2I(p.FromMM(215),p.FromMM(160))
   if side=='B':c.Flip(center,False)
   c.Rotate(center,p.EDA_ANGLE(rot*90,p.DEGREES_T));copies.append(c)
  rs=[rect(c) for c in copies];left=min(r[0] for r in rs);top=min(r[1] for r in rs);right=max(r[2] for r in rs);bottom=max(r[3] for r in rs)
  members=[dict(ref=c.GetReference(),rect=[r[0]-left,r[1]-top,r[2]-left,r[3]-top],absolute_angle=c.GetOrientationDegrees(),side=side,cell_parent='U708',kind='native YZP/cap courtyard +2um guard',rotate_relative=False) for c,r in zip(copies,rs)]
  # Reserve all space between the three courtyards for local bypass routing;
  # otherwise the solver may insert another component over the actual vias.
  xs=sorted({0,right-left,*[v for member in members for v in [member['rect'][0],member['rect'][2]]]})
  ys=sorted({0,bottom-top,*[v for member in members for v in [member['rect'][1],member['rect'][3]]]})
  shadows=[]
  for x,x2 in zip(xs,xs[1:]):
   for y,y2 in zip(ys,ys[1:]):
    if not any(a<=x and x2<=c and b<=y and y2<=e for a,b,c,e in [member['rect'] for member in members]):
     shadows.append(dict(ref='U708_ROUTE',rect=[x,y,x2,y2],side=side,kind='entire local bypass corridor reserved'))
  # Opposite-face through-via copper+0.2mm clearance+2um coordinate guard.
  for i,(vx,vy) in enumerate([(-.85,-.65),(-.75,.98),(.75,-.98)]):
   if side=='B':vx=-vx
   for _ in range(rot):vx,vy=vy,-vx
   x=round((215+vx)*1000)-left;y=round((160+vy)*1000)-top
   shadows.append(dict(ref='U708_VIA_'+str(i+1),rect=[x-402,y-402,x+402,y+402],side='B' if side=='F' else 'F',kind='through-via diameter0.4mm plus0.2mm copper clearance and2um guard'))
  opts.append(dict(side=side,rotation=rot,w=right-left,h=bottom-top,members=members,shadows=shadows))
  groupinfo.append({c.GetReference():dict(position_mm=[p.ToMM(c.GetPosition().x),p.ToMM(c.GetPosition().y)],angle_deg=c.GetOrientationDegrees(),pads={q.GetNumber():dict(net=q.GetNetname(),xy_um=[round(q.GetPosition().x/1000)-left,round(q.GetPosition().y/1000)-top]) for q in c.Pads() if q.GetNumber()}) for c in copies})
entry['options']=opts
base=S/'whole-board-cp/problem.json';d.update(scope='Full242-part SCCB YZP candidate; U708 and two bypass caps preserved in smaller rigid native group',native_candidate_folder='sccb-yzp-candidate',base_problem_sha256=hashlib.sha256(base.read_bytes()).hexdigest(),full_fit_proven=False)
source=dict(url='https://www.ti.com/lit/ds/symlink/tca9406.pdf',document='SCPS221G revised November2018; appended YZP0008 drawing4223082/A07/2016',visual_pages=[5,35,36,37],DCU_to_YZP=remap,ball_xy_mm=positions,maximum_body_mm=[.918,1.918,.5],copper_diameter_mm=.23,paste_size_mm=[.25,.25],paste_corner_radius_mm=.05,example_stencil_mm=.1,mask_radial_margin_mm=.04,mask_margin_is_project_choice=True,courtyard_line_bounds_mm=[-.75,-1.25,.75,1.25],assembly_qualified=False)
(O/'source.json').write_text(json.dumps(source,indent=2)+'\n')
paths=[S/'rehber-pico1.kicad_pcb',S/'design.json',base,S/'camera_control_bus.kicad_sch',O/'sources/tca9406.pdf',Path(__file__)]
manifest=dict(scope='242parts, U708 package/ball change and two bypass positions only; no complete fit',changed_native_refs=['U708','C718','C719'],unchanged_native_refs=239,changed_schematic_sheets=changed,old_group_area_mm2=old_area,new_group_area_mm2=min(o['w']*o['h'] for o in opts)/1e6,group_options=groupinfo,source_sha256={str(v.relative_to(R)):hashlib.sha256(v.read_bytes()).hexdigest() for v in paths},full_fit_proven=False,physical_test=False)
(O/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
d['source_sha256'].update({str(v.relative_to(R)):hashlib.sha256(v.read_bytes()).hexdigest() for v in [base,O/'rehber-pico1.kicad_pcb',O/'design.json',O/'manifest.json',Path(__file__)]})
(O/'whole-board-cp/problem.json').write_text(json.dumps(d,indent=2)+'\n')
hint=json.loads((S/'whole-board-cp/initial-hint.json').read_text());hint.update(problem_sha256=hashlib.sha256((O/'whole-board-cp/problem.json').read_bytes()).hexdigest(),scope='Historical positions; not a feasible solution; U708 group changed')
(O/'whole-board-cp/initial-hint.json').write_text(json.dumps(hint,indent=2)+'\n')
print('SCCB YZP:242parts,8ball remap,both bypass retained;group area',old_area,'->',manifest['new_group_area_mm2'])
