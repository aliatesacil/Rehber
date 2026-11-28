#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Full WLP6dB audio circuit; requires explicitly compensated firmware profile."""
from pathlib import Path
import copy,hashlib,json,os,re,shutil,math
import pcbnew as p
from kicad_sexpr import parse,emit,children,child
from kicad_sheet_writer import box_symbol,write_sheet
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/motor-dqn-candidate';O=R/'hardware/v10/research/audio-wlp-candidate'
for n in ['sources','reports','preview','whole-board-cp','RehberAudioSmall.pretty']:(O/n).mkdir(parents=True,exist_ok=True)
lib='RehberAudioSmall';name='MAX98357_W91F1_6dB';symbol='MAX98357A_WLP'
positions={row+str(col):[(col-2)*.4,(i-1)*.4] for i,row in enumerate('ABC') for col in [1,2,3]}
fp=[f'(footprint "{name}" (version 20241229) (generator "pcbnew") (layer "F.Cu") (attr smd) (clearance .1)',
 '(descr "ADI21-0896B W91F1; AN1891 0.25mm NSMD; projectmask+.035; entry tracks<=.1mm; WLP6dB gain requires compensated firmware; unqualified")',
 '(fp_rect (start -.981 -.936) (end .981 .936) (stroke (width .05) (type default)) (fill none) (layer "F.CrtYd"))',
 '(fp_rect (start -.731 -.686) (end .731 .686) (stroke (width .05) (type default)) (fill none) (layer "F.Fab"))',
 '(fp_line (start -.731 -.386) (end -.431 -.686) (stroke (width .05) (type default)) (layer "F.Fab"))',
 '(fp_text reference "REF**" (at 0 -1.6) (layer "F.Fab") (effects (font (size .4 .4) (thickness .08))))',
 '(fp_text value "MAX98357AEWL+T" (at 0 1.6) (layer "F.Fab") (effects (font (size .4 .4) (thickness .08))))']
for pin,(x,y) in positions.items():fp.append(f'(pad "{pin}" smd circle (at {x} {y}) (size .25 .25) (layers "F.Cu" "F.Mask" "F.Paste") (solder_mask_margin .035))')
(O/'RehberAudioSmall.pretty'/(name+'.kicad_mod')).write_text('\n'.join(fp+[')'])+'\n')
rows=[r for r in json.loads((S/'design.json').read_text()) if r['ref']!='R402'];u=next(r for r in rows if r['ref']=='U401')
u.update(value='MAX98357AEWL+T',lib=lib+':'+symbol,footprint=lib+':'+name,pins={'A1':'AUDIO_SD','A2':'SYS','A3':'SPK_P','B1':'AUDIO_DIN','B2':'SYS','B3':'SPK_N','C1':'AUDIO_BCLK','C2':'GND','C3':'AUDIO_LRCLK'},note='WLP6dB: B2 tiedA2/SYS, R402 removed. RequiresREHBER_AUDIO_GAIN_DB=6 digital-3dB compensation. Both10uF/100nF retained; I2S/leftchannel/SD unchanged. Assembly/heat/sound unqualified.')
for r in rows:
 if r['ref'] in ['C401','C402']:r['note']=r['note'].replace('VDD7/8','VDD A2')
(O/'design.json').write_text(json.dumps(rows,indent=2)+'\n')
for file in S.glob('*.kicad_sch'):shutil.copyfile(file,O/file.name)
root=parse((S/'rehber-pico1.kicad_sch').read_text());rootid=child(root,'uuid')[1]
sheet=next(s for s in children(root,'sheet') if any(p[1:3]==['Sheetfile','audio_speech.kicad_sch'] for p in children(s,'property')));sid=child(sheet,'uuid')[1]
original=parse((S/'audio_speech.kicad_sch').read_text());custom={v[1]:v for v in children(child(original,'lib_symbols'),'symbol')}
defs=[('A1','SD_MODE','input'),('A2','VDD','power_in'),('A3','OUTP','output'),('B1','DIN','input'),('B2','GAIN_SLOT','input'),('B3','OUTN','output'),('C1','BCLK','input'),('C2','GND','power_in'),('C3','LRCLK','input')]
custom[u['lib']]=box_symbol(u['lib'],defs)
write_sheet(O/'audio_speech.kicad_sch','rehber-pico1',rootid,sid,[r for r in rows if r.get('group')=='audio_speech'],custom,['WLP GAIN_SLOT tied VDD:6dB. Use only REHBER_AUDIO_GAIN_DB=6 firmware with digital-3dB compensation.','Both supply capacitors retained. Speaker OUTP/OUTN are differential; neither terminal is GND.','Assembly, temperature, acoustic output, complete routing and47x41x9.85mm fit NOT QUALIFIED.'])
library=copy.deepcopy(custom[u['lib']]);library[1]=symbol
(O/'RehberAudioSmall.kicad_sym').write_text('(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor") '+emit(library)+')\n')
changed=['audio_speech.kicad_sch']
shutil.copyfile(S/'rehber-pico1.kicad_pro',O/'rehber-pico1.kicad_pro')
for table in ['fp-lib-table','sym-lib-table']:
 text=(S/table).read_text()
 for uri in re.findall(r'\(uri "([^"]+)"\)',text):
  if '${KIPRJMOD}' in uri:text=text.replace(uri,'${KIPRJMOD}/'+os.path.relpath(Path(uri.replace('${KIPRJMOD}',str(S))).resolve(),O))
 suffix='RehberAudioSmall.pretty' if table=='fp-lib-table' else 'RehberAudioSmall.kicad_sym'
 i=text.rfind(')');text=text[:i]+f'(lib (name "{lib}") (type "KiCad") (uri "${{KIPRJMOD}}/{suffix}") (options "") (descr "Audio WLP candidate"))'+text[i:];(O/table).write_text(text)
b=p.LoadBoard(str(S/'rehber-pico1.kicad_pcb'));old=next(f for f in b.GetFootprints() if f.GetReference()=='U401');f=p.FootprintLoad(str(O/'RehberAudioSmall.pretty'),name);b.Add(f)
f.SetReference('U401');f.SetValue(u['value']);f.SetFPID(p.LIB_ID(lib,name));f.SetPath(old.GetPath());f.SetSheetfile(old.GetSheetfile());f.SetSheetname(old.GetSheetname());f.SetPosition(p.VECTOR2I(p.FromMM(215),p.FromMM(190)))
for q in f.Pads():
 if q.GetNumber():q.SetNet(b.FindNet(u['pins'][q.GetNumber()]))
b.DeleteNative(old)
b.DeleteNative(next(f for f in b.GetFootprints() if f.GetReference()=='R402'))
# Rigid local group, all on same face. Staged outside the device until a
# complete placement exists. Caps retain original native lands and nets.
fps={f.GetReference():f for f in b.GetFootprints()}
for ref,xy in [('C402',(-1.6,0)),('C401',(1.8,0))]:
 c=fps[ref]
 if c.GetLayer()==p.B_Cu:c.Flip(c.GetPosition(),False)
 c.SetOrientationDegrees(90);c.SetPosition(p.VECTOR2I(p.FromMM(215+xy[0]),p.FromMM(190+xy[1])))
 # Pick the closest of the two physical capacitor orientations for supply1.
 supply=next(q for q in fps['U401'].Pads() if q.GetNumber()=='A2')
 def distance():
  q=next(q for q in c.Pads() if q.GetNumber()=='1');return abs(q.GetPosition().x-supply.GetPosition().x)+abs(q.GetPosition().y-supply.GetPosition().y)
 d90=distance();c.SetOrientationDegrees(270)
 if d90<distance():c.SetOrientationDegrees(90)
for item in list(b.GetDrawings()):
 if isinstance(item,p.PCB_TEXT):b.DeleteNative(item)
t=p.PCB_TEXT(b);t.SetText('241-PART AUDIO WLP CANDIDATE\n6dB HARDWARE GAIN REQUIRES COMPENSATED FIRMWARE\nSTAGED GROUP; FULL PLACEMENT/ROUTING INCOMPLETE');t.SetPosition(p.VECTOR2I(p.FromMM(123),p.FromMM(94)));t.SetTextSize(p.VECTOR2I(p.FromMM(.65),p.FromMM(.65)));t.SetLayer(p.Dwgs_User);b.Add(t)
p.SaveBoard(str(O/'rehber-pico1.kicad_pcb'),b)
# Native local F/B group galleries, zero assigned routes, useful for inspection.
cell=p.BOARD();cell.SetCopperLayerCount(2)
for net in sorted({q.GetNetname() for ref in ['U401','C402','C401'] for q in fps[ref].Pads() if q.GetNetname()}):cell.Add(p.NETINFO_ITEM(cell,net))
for side,cy in [('F',110),('B',117)]:
 for ref in ['U401','C402','C401']:
  c=fps[ref].Duplicate();cell.Add(c);c.SetReference(ref+'_'+side)
  c.SetPosition(c.GetPosition()+p.VECTOR2I(p.FromMM(-105),p.FromMM(cy-190)))
  if side=='B':c.Flip(p.VECTOR2I(p.FromMM(110),p.FromMM(cy)),False)
  for q in c.Pads():
   if q.GetNumber():q.SetNet(cell.FindNet(next(r for r in rows if r['ref']==ref)['pins'][q.GetNumber()]))
p.SaveBoard(str(O/'audio-cell-gallery.kicad_pcb'),cell)
shutil.copyfile(O/'rehber-pico1.kicad_pro',O/'audio-cell-gallery.kicad_pro')
# Extract courtyard bounds conservatively: line width plus2um on each edge.
def rect(c):
 gs=[g.GetBoundingBox() for g in c.GraphicalItems() if g.GetLayer() in [p.F_CrtYd,p.B_CrtYd]]
 return [math.floor(min(g.GetLeft() for g in gs)/1000)-2,math.floor(min(g.GetTop() for g in gs)/1000)-2,math.ceil(max(g.GetRight() for g in gs)/1000)+2,math.ceil(max(g.GetBottom() for g in gs)/1000)+2]
d=json.loads((S/'whole-board-cp/problem.json').read_text());old_entries=copy.deepcopy([e for e in d['entries'] if e['ref'] in ['U401','C401','C402','R402']]);d['entries']=[e for e in d['entries'] if e['ref'] not in ['C401','C402','R402']];entry=next(e for e in d['entries'] if e['ref']=='U401');old_area=min(o['w']*o['h'] for o in entry['options'])/1e6
opts=[];groupinfo=[]
for side in ['F','B']:
 for rot in [0,1,2,3]:
  copies=[]
  for ref in ['U401','C402','C401']:
   c=fps[ref].Duplicate()
   center=p.VECTOR2I(p.FromMM(215),p.FromMM(190))
   if side=='B':c.Flip(center,False)
   c.Rotate(center,p.EDA_ANGLE(rot*90,p.DEGREES_T));copies.append(c)
  rs=[rect(c) for c in copies];left=min(r[0] for r in rs);top=min(r[1] for r in rs);right=max(r[2] for r in rs);bottom=max(r[3] for r in rs)
  members=[dict(ref=c.GetReference(),rect=[r[0]-left,r[1]-top,r[2]-left,r[3]-top],absolute_angle=c.GetOrientationDegrees(),side=side,cell_parent='U401',kind='native WLP/cap courtyard +2um guard',rotate_relative=False) for c,r in zip(copies,rs)]
  # Reserve all space between the three courtyards for local bypass routing;
  # otherwise the solver may insert another component over the actual vias.
  xs=sorted({0,right-left,*[v for member in members for v in [member['rect'][0],member['rect'][2]]]})
  ys=sorted({0,bottom-top,*[v for member in members for v in [member['rect'][1],member['rect'][3]]]})
  shadows=[]
  for x,x2 in zip(xs,xs[1:]):
   for y,y2 in zip(ys,ys[1:]):
    if not any(a<=x and x2<=c and b<=y and y2<=e for a,b,c,e in [member['rect'] for member in members]):
     shadows.append(dict(ref='U401_ROUTE',rect=[x,y,x2,y2],side=side,kind='entire local bypass corridor reserved'))
  # Opposite-face through-via copper+0.2mm clearance+2um coordinate guard.
  for i,(vx,vy) in enumerate([(0,1.1),(-1.1,.95),(1,.95)]):
   if side=='B':vx=-vx
   for _ in range(rot):vx,vy=vy,-vx
   x=round((215+vx)*1000)-left;y=round((190+vy)*1000)-top
   shadows.append(dict(ref='U401_VIA_'+str(i+1),rect=[x-402,y-402,x+402,y+402],side='B' if side=='F' else 'F',kind='through-via diameter0.4mm plus0.2mm copper clearance and2um guard'))
  opts.append(dict(side=side,rotation=rot,w=right-left,h=bottom-top,members=members,shadows=shadows))
  groupinfo.append({c.GetReference():dict(position_mm=[p.ToMM(c.GetPosition().x),p.ToMM(c.GetPosition().y)],angle_deg=c.GetOrientationDegrees(),pads={q.GetNumber():dict(net=q.GetNetname(),xy_um=[round(q.GetPosition().x/1000)-left,round(q.GetPosition().y/1000)-top]) for q in c.Pads() if q.GetNumber()}) for c in copies})
entry['options']=opts
base=S/'whole-board-cp/problem.json';d.update(scope='Full241-part Audio WLP candidate; U4016dB gain and both bypass caps; R402 removed',native_candidate_folder='audio-wlp-candidate',base_problem_sha256=hashlib.sha256(base.read_bytes()).hexdigest(),full_fit_proven=False)
source=dict(datasheet_url='https://www.analog.com/media/en/technical-documentation/data-sheets/MAX98357A-MAX98357B.pdf',current_datasheet_text='Rev16 February2026 read via web; directdownloadHTTP2error/HTTP1timeout',visual_reference_url='https://cdn-shop.adafruit.com/product-files/3006/MAX98357A-MAX98357B.pdf',visual_reference='Rev7 February2016;21-0896B',visual_pages=[15,35],application_notes=['https://www.analog.com/en/resources/design-notes/optimize-cost-size-and-performance-with-max98357-wlp.html','https://www.analog.com/en/resources/technical-articles/waferlevel-packaging-wlp-and-its-applications.html'],maximum_body_mm=[1.462,1.372,.69],pad_xy_mm=positions,pad_copper_diameter_mm=.25,mask_margin_mm=.035,paste_diameter_mm=.25,stencil_reference_mm=.1016,local_copper_clearance_mm=.1,NSMD_entry_track_max_mm=.1,hardware_gain_dB=6,required_firmware_flag='REHBER_AUDIO_GAIN_DB=6',assembly_qualified=False,thermal_qualified=False)
(O/'source.json').write_text(json.dumps(source,indent=2)+'\n')
paths=[S/'rehber-pico1.kicad_pcb',S/'design.json',base,S/'haptic_motors.kicad_sch',O/'sources/max98357-reference.pdf',Path(__file__)]
manifest=dict(scope='241parts; U401 WLP6dB gain, both caps moved, R402 removed; compensated firmware required',changed_native_refs=['U401','C402','C401'],unchanged_native_refs=238,removed_native_refs=['R402'],changed_schematic_sheets=changed,old_group_area_mm2=old_area,new_group_area_mm2=min(o['w']*o['h'] for o in opts)/1e6,old_independent_reserved_area_mm2=sum(min(sum((q['rect'][2]-q['rect'][0])*(q['rect'][3]-q['rect'][1]) for q in o['members']+o['shadows']) for o in e['options']) for e in old_entries)/1e6,group_options=groupinfo,source_sha256={str(v.relative_to(R)):hashlib.sha256(v.read_bytes()).hexdigest() for v in paths},full_fit_proven=False,physical_test=False)
(O/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
d['source_sha256'].update({str(v.relative_to(R)):hashlib.sha256(v.read_bytes()).hexdigest() for v in [base,O/'rehber-pico1.kicad_pcb',O/'design.json',O/'manifest.json',Path(__file__)]})
(O/'whole-board-cp/problem.json').write_text(json.dumps(d,indent=2)+'\n')
hint=json.loads((S/'whole-board-cp/initial-hint.json').read_text());hint.update(problem_sha256=hashlib.sha256((O/'whole-board-cp/problem.json').read_bytes()).hexdigest(),scope='Historical positions; not a feasible solution; U4016dB group changed; caps mandatory; R402 removed')
hint['placements']=[v for v in hint['placements'] if v['ref'] not in ['U401','C401','C402','R402']]
hint['unplaced']=[v for v in hint.get('unplaced',[]) if v not in ['U401','C401','C402','R402']]
(O/'whole-board-cp/initial-hint.json').write_text(json.dumps(hint,indent=2)+'\n')
print('Audio WLP:241parts,6dB gain,both caps mandatory;group box',old_area,'->',manifest['new_group_area_mm2'])
