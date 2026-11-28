#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Preserve full circuit while evaluating a custom battery lap and reserved path."""
from pathlib import Path
import hashlib,json,os,re,shutil,math
import pcbnew as p
from kicad_sexpr import parse,emit,children
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/supervisor-drv-candidate';F=R/'hardware/v10/research/battery-flex-2layer';O=R/'hardware/v10/research/flex-lap-candidate'
for name in ['reports','preview','whole-board-cp','RehberBatteryFlex.pretty']:(O/name).mkdir(parents=True,exist_ok=True)
lib='RehberBatteryFlex';name='BatteryFlex_Lap_3Net_REVIEW';value='Protected battery flex lap REVIEW'
shutil.copyfile(F/'RehberBatteryFlex.pretty'/(name+'.kicad_mod'),O/'RehberBatteryFlex.pretty'/(name+'.kicad_mod'))
rows=json.loads((S/'design.json').read_text());j=next(v for v in rows if v['ref']=='J2')
assert j['pins']=={'1':'BAT_PACK','2':'GND','3':'BAT_NTC'}
j.update(value=value,footprint=lib+':'+name,source='Project custom battery flex; no selected factory pack',note='Protected-pack three-net lap candidate. No paste; process, strain relief, protected-pack exit, current/thermal rating unqualified. Full opposite-face assembly support reservation required. No raw-cell soldering.')
(O/'design.json').write_text(json.dumps(rows,indent=2)+'\n')
changed=[]
for file in S.glob('*.kicad_sch'):
 data=parse(file.read_text());dirty=False
 for obj in children(data,'symbol'):
  props={v[1]:v for v in children(obj,'property')}
  if props.get('Reference',[None,None,None])[2]=='J2':
   props['Value'][2]=value;props['Footprint'][2]=j['footprint'];dirty=True
 if dirty:(O/file.name).write_text(emit(data)+'\n');changed.append(file.name)
 else:shutil.copyfile(file,O/file.name)
assert len(changed)==1
shutil.copyfile(S/'rehber-pico1.kicad_pro',O/'rehber-pico1.kicad_pro')
for table in ['fp-lib-table','sym-lib-table']:
 text=(S/table).read_text()
 for uri in re.findall(r'\(uri "([^"]+)"\)',text):
  if '${KIPRJMOD}' in uri:text=text.replace(uri,'${KIPRJMOD}/'+os.path.relpath(Path(uri.replace('${KIPRJMOD}',str(S))).resolve(),O))
 if table=='fp-lib-table':
  i=text.rfind(')');text=text[:i]+f'(lib (name "{lib}") (type "KiCad") (uri "${{KIPRJMOD}}/RehberBatteryFlex.pretty") (options "") (descr "Unqualified custom lap"))'+text[i:]
 (O/table).write_text(text)
fd=json.loads((F/'design.json').read_text());formed=fd['formed'];dy=.125
origin=[formed['bend_end_x_mm']+.5,23.55+dy]
bp=S/'rehber-pico1.kicad_pcb';b=p.LoadBoard(str(bp));old=next(f for f in b.GetFootprints() if f.GetReference()=='J2');f=p.FootprintLoad(str(O/'RehberBatteryFlex.pretty'),name);b.Add(f)
f.SetReference('J2');f.SetValue(value);f.SetFPID(p.LIB_ID(lib,name));f.SetPath(old.GetPath());f.SetSheetfile(old.GetSheetfile());f.SetSheetname(old.GetSheetname());f.SetPosition(p.VECTOR2I(*(p.FromMM(100+x) for x in origin)))
for q in f.Pads():q.SetNet(b.FindNet(j['pins'][q.GetNumber()]))
b.DeleteNative(old)
for item in list(b.GetDrawings()):
 if isinstance(item,p.PCB_TEXT):b.DeleteNative(item)
base=S/'whole-board-cp/problem.json';d=json.loads(base.read_text());original=json.loads(base.read_text())
camera_shift_um=300
for ob in d['fixed']:
 if ob['ref'].startswith('CAM_'):
  ob['rect'][1]+=camera_shift_um;ob['rect'][3]+=camera_shift_um
  ob['kind']+='; rigid +0.300mm Y shift, optics/case/window unqualified'
 # Reserve the full cable projection on F, including cut/placement tolerance.
 if ob['ref']=='J2':
  ob.update(rect=[16000,21175,math.ceil((formed['tail_end_x_mm']+.2)*1000),26175],kind='J2 + full formed battery FPC projection, 0.1mm edge and0.1mm placement tolerance each direction; no under-path components')
support=[math.floor((formed['bend_end_x_mm']-.25)*1000),21175,math.ceil((formed['tail_end_x_mm']+.2)*1000),26175]
d['fixed'].append(dict(ref='J2_ASSEMBLY_SUPPORT',side='B',rect=support,kind='Opposite-face no-component/no-copper insulating assembly support reserve; assumed process, not qualified',fixed=True))
d['candidate_only_refs']=[v for v in d['candidate_only_refs'] if v!='J2']
d.update(scope='Full242-part custom lap candidate with entire FPC projection and B support; camera rigidshift conditional; J701 still envelope',native_candidate_folder='flex-lap-candidate',base_problem_sha256=hashlib.sha256(base.read_bytes()).hexdigest(),battery_flex_fully_reserved=True,battery_assembly_qualified=False,camera_translation_um=[0,300],full_fit_proven=False)
for ob in d['fixed']:
 if ob['ref'].startswith('CAM_') or ob['ref'].startswith('J2'):
  sh=p.PCB_SHAPE();sh.SetShape(p.SHAPE_T_RECT);sh.SetStart(p.VECTOR2I(*[(100000+v)*1000 for v in ob['rect'][:2]]));sh.SetEnd(p.VECTOR2I(*[(100000+v)*1000 for v in ob['rect'][2:]]));sh.SetLayer(p.Dwgs_User);sh.SetWidth(p.FromMM(.08));b.Add(sh)
t=p.PCB_TEXT(b);t.SetText('242-PART CUSTOM BATTERY LAP STUDY\nJ2 THREE NETS PRESERVED; COMPLETE FPC AND B SUPPORT RESERVED\nCAMERA OUTLINE SHIFT ONLY; FULL PLACEMENT INCOMPLETE / NOT FOR MANUFACTURE');t.SetPosition(p.VECTOR2I(p.FromMM(123),p.FromMM(94)));t.SetTextSize(p.VECTOR2I(p.FromMM(.65),p.FromMM(.65)));t.SetLayer(p.Dwgs_User);b.Add(t)
p.SaveBoard(str(O/'rehber-pico1.kicad_pcb'),b)
files=[bp,S/'design.json',base,F/'design.json',F/'formed-flex-review.scad',F/'RehberBatteryFlex.pretty'/(name+'.kicad_mod'),Path(__file__)]+[S/n for n in changed]
manifest=dict(scope='242-part J2-only native substitution; conditional mechanical path, not approved assembly',changed_native_refs=['J2'],unchanged_native_refs=241,changed_schematic_sheets=changed,source_sha256={str(v.relative_to(R)):hashlib.sha256(v.read_bytes()).hexdigest() for v in files},J2_origin_mm=origin,FPC_Y_translation_mm=dy,camera_Y_translation_mm=.3,opposite_face_support_required=True,full_fit_proven=False,physical_test=False)
(O/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
d['source_sha256'].update({str(v.relative_to(R)):hashlib.sha256(v.read_bytes()).hexdigest() for v in [base,O/'rehber-pico1.kicad_pcb',O/'manifest.json',O/'design.json',Path(__file__)]})
problem=O/'whole-board-cp/problem.json';problem.write_text(json.dumps(d,indent=2)+'\n')
hint=json.loads((S/'whole-board-cp/initial-hint.json').read_text());hint.update(problem_sha256=hashlib.sha256(problem.read_bytes()).hexdigest(),scope='Historical movable coordinates only; changed fixed cable/camera may conflict. Not a feasible solution.')
(O/'whole-board-cp/initial-hint.json').write_text(json.dumps(hint,indent=2)+'\n')
(O/'formed-flex-review.scad').write_text(f'use <../battery-flex-2layer/formed-flex-review.scad>\ntranslate([0,{dy},0])flex_review();\n')
print('242-part J2 lap candidate; whole-FPC reservation and B-side support; shifted provisional camera; no full fit')
