#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""EVPBB1AAE000 READ/STOP candidate; retain wake switch and complete circuit."""
from pathlib import Path
import hashlib,json,os,re,shutil
import pcbnew as p
from kicad_sexpr import parse,emit,children
R=Path(__file__).resolve().parents[2]
S=R/'hardware/v10/research/precision-probe-candidate'
O=R/'hardware/v10/research/tactile-evpbb-candidate'
for n in ['whole-board-cp','reports','RehberTactile.pretty']:(O/n).mkdir(parents=True,exist_ok=True)
refs={'SW201','SW202'};lib='RehberTactile';name='Panasonic_EVPBB1AAE000';fid=lib+':'+name
url='https://industry.panasonic.com/ac/cdn/e/control/switch/light-touch/catalog/sw_lt_eng_2616s.pdf'
# Page 3 (printed 2): copper outer/inner X 3.2/2.1; outer/gap Y 1.3/0.2.
# Paste outer/inner X 3.1/2.2; outer/gap Y 1.2/0.3. Both share centres.
# Max body including 0.1mm film/gate each side: Y=1.6+0.1+0.2=1.9mm.
# Project courtyard >=0.25mm beyond max body and copper, plus 0.05mm stroke.
fp=f'''(footprint "{name}" (version 20241229) (generator "pcbnew") (layer "F.Cu")
 (descr "EVPBB1AAE000; Panasonic ANCTB13E202507 printed p2; reference land/stencil; case actuator unqualified")
 (attr smd)
 (fp_text reference "REF**" (at 0 -1.6) (layer "F.Fab") hide (effects (font (size .6 .6) (thickness .1))))
 (fp_text value "EVPBB1AAE000" (at 0 1.6) (layer "F.Fab") hide (effects (font (size .6 .6) (thickness .1))))
 (fp_rect (start -1.85 -1.2) (end 1.85 1.2) (stroke (width .05) (type solid)) (fill none) (layer "F.CrtYd"))
 (fp_rect (start -1.3 -.8) (end 1.3 .8) (stroke (width .05) (type solid)) (fill none) (layer "F.Fab"))
 (fp_circle (center 0 0) (end .455 0) (stroke (width .05) (type solid)) (fill none) (layer "F.Fab"))
'''
for number,x in [('1',-1.325),('2',1.325)]:
    for y in [-.375,.375]:
        fp+=f' (pad "{number}" smd rect (at {x} {y}) (size .55 .55) (layers "F.Cu" "F.Paste" "F.Mask") (solder_mask_margin .025) (solder_paste_margin -.05))\n'
# Central undersurface is prohibited exposed copper, solder and vias. Conservative
# all-copper exclusion avoids relying on soldermask coverage. Buried routing OK.
fp+=''' (zone (net 0) (net_name "") (layers "F.Cu") (hatch edge .5)
 (connect_pads (clearance 0)) (min_thickness .25) (filled_areas_thickness no)
 (keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) (footprints allowed))
 (polygon (pts (xy -1 -.8) (xy 1 -.8) (xy 1 .8) (xy -1 .8))))
)\n'''
(O/'RehberTactile.pretty'/(name+'.kicad_mod')).write_text(fp)
rows=json.loads((S/'design.json').read_text())
for r in rows:
    if r['ref'] in refs:
        r['value']=r['value'].replace('B3U-1000P','EVPBB1AAE000');r['footprint']=fid;r['source']=url
        r['note']='1N; 0.5+/-0.1mm height; 0.08mm travel; <=10ms bounce. 0.32mA steady/10mA nominal peak. Four physical terminals, two logical contacts. Large guided case plunger, seal and accessibility unqualified.'
    if r['ref'] in ['C214','C215']:r['note']='1ms nominal RC; firmware stable debounce must exceed 10ms switch bounce.'
byref={r['ref']:r for r in rows};(O/'design.json').write_text(json.dumps(rows,indent=2)+'\n')
changed=0
for src in S.glob('*.kicad_sch'):
    tree=parse(src.read_text());dirty=False
    for sym in children(tree,'symbol'):
        props={q[1]:q for q in children(sym,'property')};ref=props.get('Reference',[None,None,''])[2]
        if ref in refs:
            for prop,key in [('Value','value'),('Footprint','footprint'),('Datasheet','source')]:
                if prop in props:props[prop][2]=byref[ref][key]
            dirty=True;changed+=1
    (O/src.name).write_text(emit(tree)+'\n' if dirty else src.read_text())
assert changed==2
shutil.copyfile(S/'rehber-pico1.kicad_pro',O/'rehber-pico1.kicad_pro')
for table in ['fp-lib-table','sym-lib-table']:
    text=(S/table).read_text()
    for uri in re.findall(r'\(uri "([^"]+)"\)',text):
        if '${KIPRJMOD}' in uri:
            resolved=Path(uri.replace('${KIPRJMOD}',str(S))).resolve()
            text=text.replace(uri,'${KIPRJMOD}/'+os.path.relpath(resolved,O))
    if table=='fp-lib-table':
        i=text.rfind(')');text=text[:i]+f'(lib (name "{lib}") (type "KiCad") (uri "${{KIPRJMOD}}/RehberTactile.pretty") (options "") (descr "EVPBB reference land pattern"))'+text[i:]
    (O/table).write_text(text)
b=p.LoadBoard(str(S/'rehber-pico1.kicad_pcb'));fps={f.GetReference():f for f in b.GetFootprints()}
for ref in refs:
    old=fps[ref];f=p.FootprintLoad(str(O/'RehberTactile.pretty'),name);assert f is not None;b.Add(f)
    f.SetReference(ref);f.SetValue(byref[ref]['value']);f.SetFPID(p.LIB_ID(lib,name));f.SetPath(old.GetPath());f.SetSheetfile(old.GetSheetfile());f.SetSheetname(old.GetSheetname());f.SetPosition(old.GetPosition())
    if old.GetLayer()==p.B_Cu:f.Flip(f.GetPosition(),False)
    f.SetOrientationDegrees(old.GetOrientationDegrees())
    for pad in f.Pads():pad.SetNet(b.FindNet(byref[ref]['pins'][pad.GetNumber()]))
    b.DeleteNative(old)
for item in b.GetDrawings():
    if isinstance(item,p.PCB_TEXT):item.SetText('241-PART EVPBB READ/STOP CANDIDATE\nFULL PLACEMENT / ROUTING / CASE ACTUATORS NOT QUALIFIED')
p.SaveBoard(str(O/'rehber-pico1.kicad_pcb'),b)
d=json.loads((S/'whole-board-cp/problem.json').read_text())
for e in d['entries']:
    if e['ref'] not in refs:continue
    for o in e['options']:
        assert len(o['members'])==1 and not o['shadows']
        w,h=(3754,2454) if o['rotation']==0 else (2454,3754)
        o['w']=w;o['h']=h;o['members'][0]['rect']=[0,0,w,h]
        o['members'][0]['kind']='EVPBB courtyard with 0.25mm assembly margin; 0.05mm stroke and 2um guard each edge'
pdf=O/'sources/panasonic-evpbb.pdf'
manifest=dict(changed_refs=sorted(refs),unchanged_native_refs=239,components=241,connected_pin_nets=779,
 reserved_area_saving_mm2=2*(4.754*3.254-3.754*2.454),max_switch_height_mm=.6,
 source_url=url,source_pdf_sha256=hashlib.sha256(pdf.read_bytes()).hexdigest(),source_pdf_page=3,
 copper_pad_centres_mm=[[-1.325,-.375],[-1.325,.375],[1.325,-.375],[1.325,.375]],copper_pad_size_mm=[.55,.55],paste_size_mm=[.45,.45],
 recommended_stencil_thickness_mm=.08,recommended_stencil_tolerance_mm=.01,
 full_fit_proven=False,actuator_qualified=False,production_ready=False,
 required_firmware_folder='release/firmware/pico1-wlp-audio6',
 source_sha256={str(v.relative_to(R)):hashlib.sha256(v.read_bytes()).hexdigest() for v in [S/'rehber-pico1.kicad_pcb',S/'design.json',S/'whole-board-cp/problem.json',pdf,Path(__file__)]})
(O/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
d.update(scope='Full241part circuit; two EVPBB1AAE000 READ/STOP switches; wake retained; actuator unqualified',native_candidate_folder=O.name,full_fit_proven=False,actuator_qualified=False,base_problem_sha256=hashlib.sha256((S/'whole-board-cp/problem.json').read_bytes()).hexdigest())
d['source_sha256'].update({str(v.relative_to(R)):hashlib.sha256(v.read_bytes()).hexdigest() for v in [O/'rehber-pico1.kicad_pcb',O/'design.json',O/'manifest.json',Path(__file__)]})
(O/'whole-board-cp/problem.json').write_text(json.dumps(d,indent=2)+'\n')
hint=json.loads((S/'whole-board-cp/coupled-insertion-hint.json').read_text())
for v in hint['placements']:
    if v['ref'] in refs:
        dx,dy=(500,400) if v['option']==0 else (400,500)
        v['x']+=dx;v['y']+=dy
hint=dict(problem_sha256=hashlib.sha256((O/'whole-board-cp/problem.json').read_bytes()).hexdigest(),placements=hint['placements'],unplaced=hint['unplaced'],scope='Partial transferred hint; centres preserved; must independently validate',full_fit_proven=False)
(O/'whole-board-cp/initial-hint.json').write_text(json.dumps(hint,indent=2)+'\n')
print('Created 241-part candidate; conditional reserve saving',manifest['reserved_area_saving_mm2'],'mm2; full fit NOT proven.')
