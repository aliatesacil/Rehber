#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native nRF9151 reference power block. Not a complete modem or mainboard."""
from pathlib import Path
import copy, csv, hashlib, json, math
import pcbnew as p
from kicad_sheet_writer import box_symbol, write_sheet, ident
from kicad_sexpr import parse, children, emit

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'hardware/v10/research/nrf9151-core'
LIB=OUT/'RehberNordic.pretty'
for d in [LIB,OUT/'reports',OUT/'preview']:d.mkdir(parents=True,exist_ok=True)
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
dump=lambda path,obj:path.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n')
PS='https://docs.nordicsemi.com/r/bundle/ps_nrf9151/page/'
WP='https://docs.nordicsemi.com/r/bundle/nwp_056/page/wp/'
SIP='nRF9151_LGA113_12p1x11p1'
PREFIX='RehberNordic:'
mm=p.FromMM
pt=lambda x,y:p.VECTOR2I(mm(x),mm(y))
plugin=p.PCB_IO_MGR.PluginFind(p.PCB_IO_MGR.KICAD_SEXP)

# Algebraic reconstruction, independent of the Altium importer. Coordinates
# below are in the DK's unrotated frame; (-y,x) puts pin1 at top left, TOP view.
pads=[]
def add(n,x,y,w,h,shape='rect'):
    pads.append(dict(pin=str(n),x=round(-y,6),y=round(x,6),w=h,h=w,shape=shape))
for n,x,y in [(1,-5,5.5),(20,5,5.5),(41,5,-5.5),(60,-5,-5.5)]:
    add(n,x,y,.7,.7,'chamfer_bottom_right' if n==1 else 'rect')
for n in range(2,20):add(n,-4.25+(n-2)*.5,5.625,.3,.45)
for n in range(21,41):add(n,5.125,4.75-(n-21)*.5,.45,.3)
for n in range(42,60):add(n,4.25-(n-42)*.5,-5.625,.3,.45)
for n in range(61,81):add(n,-5.125,-4.75+(n-61)*.5,.45,.3)
inner=[(-3.4,4.1),(-2.85,4.1),(-2.3,4.1),(-.55,4.1),(0,4.1),(.55,4.1),
       (2.3,4.1),(2.85,4.1),(3.4,4.1),(2.15,.55),(2.15,0),(2.15,-.55),
       (3.4,-4.1),(2.85,-4.1),(2.3,-4.1),(.55,-4.1),(0,-4.1),(-.55,-4.1),
       (-2.3,-4.1),(-2.85,-4.1),(-3.4,-4.1),(-2.15,-.55),(-2.15,0),(-2.15,.55)]
for n,(x,y) in enumerate(inner,81):add(n,x,y,.3,.3)
for n,(x,y,w,h) in enumerate([(-2.85,2.85,1.6,1.6),(0,2.85,1.6,1.6),
    (2.85,2.85,1.6,1.6),(3.575,0,1.95,1.6),(2.85,-2.85,1.6,1.6),
    (0,-2.85,1.6,1.6),(-2.85,-2.85,1.6,1.6),(-3.575,0,1.95,1.6),(0,0,1.6,1.6)],105):add(n,x,y,w,h)
pads.sort(key=lambda v:int(v['pin']))
assert len(pads)==113
dump(OUT/'land-pattern.json',dict(top_view=True,rotation_from_DK_degrees=90,
    nominal_body_mm=[12.1,11.1,1.156],max_body_mm=[12.2,11.2,1.3],
    max_courtyard_bbox_mm=[12.7,11.7],mask_expansion_mm=.05,
    pin1_chamfer_mm=.25,pads=pads,source=PS+'mec_spec.html'))

board=p.BOARD();board.SetCopperLayerCount(4)
def layers(*ids):
    out=p.LSET()
    for layer in ids:out.AddLayer(layer)
    return out
def rect(fp,layer,w,h,line=.05):
    s=p.PCB_SHAPE();s.SetShape(p.SHAPE_T_RECT);s.SetStart(pt(-w/2,-h/2));s.SetEnd(pt(w/2,h/2))
    s.SetWidth(mm(line));s.SetLayer(layer);fp.Add(s)
def base(name,value):
    f=p.FOOTPRINT(board);f.SetFPID(p.LIB_ID('RehberNordic',name));f.SetValue(value);f.SetReference('U')
    f.SetAttributes(p.FP_SMD);f.Reference().SetVisible(False);f.Value().SetVisible(False)
    return f
def pad(fp,n,x,y,w,h,lyr,rounded=False):
    q=p.PAD(fp);q.SetNumber(n);q.SetAttribute(p.PAD_ATTRIB_SMD)
    q.SetShape(p.PAD_SHAPE_ROUNDRECT if rounded else p.PAD_SHAPE_RECT)
    if rounded:q.SetRoundRectRadiusRatio(.12)
    q.SetSize(pt(w,h));q.SetPosition(pt(x,y));q.SetLayerSet(lyr)
    q.SetLocalSolderMaskMargin(mm(.05));q.SetLocalSolderPasteMargin(0);fp.Add(q);return q
f=base(SIP,'nRF9151-LACA / exact revision TBD')
# Copper pin1 chamfer differs from every other corner. Give the complete
# polygon one numbered pad; discard the importer's unnumbered copper fragment.
poly=[(-.35,-.35),(.35,-.35),(.35,.10),(.10,.35),(-.35,.35)]
for row in pads:
    n=int(row['pin']);x,y,w,h=[row[k] for k in ['x','y','w','h']]
    if n==1:
        q=pad(f,'1',x,y,.1,.1,layers(p.F_Cu,p.F_Mask));q.SetShape(p.PAD_SHAPE_CUSTOM)
        pts=p.VECTOR_VECTOR2I()
        for a,z in poly:pts.push_back(pt(a,z))
        q.AddPrimitivePoly(p.F_Cu,pts,0,True)
        # Uniform 0.866 scaling gives 75% paste area for the chamfer polygon.
        q=pad(f,'',x,y,.05,.05,layers(p.F_Paste));q.SetShape(p.PAD_SHAPE_CUSTOM)
        pts=p.VECTOR_VECTOR2I()
        for a,z in poly:pts.push_back(pt(a*math.sqrt(.75),z*math.sqrt(.75)))
        q.AddPrimitivePoly(p.F_Cu,pts,0,True)
    else:
        pad(f,str(n),x,y,w,h,layers(p.F_Cu,p.F_Mask))
        # Separate unnumbered paste aperture permits rounded stencil corners
        # without changing the copper lands. Not extra electrical terminals.
        if n in (20,41,60) or n>=105:pw,ph=w*math.sqrt(.76),h*math.sqrt(.76)
        elif 81<=n<=104:pw,ph=.27,.27
        else:pw,ph=(.45,.25) if w>h else (.25,.45)
        pad(f,'',x,y,pw,ph,layers(p.F_Paste),True)
rect(f,p.F_Fab,12.1,11.1)
rect(f,p.F_CrtYd,12.65,11.65) # stroke-inclusive12.7x11.7
mark=p.PCB_SHAPE();mark.SetShape(p.SHAPE_T_CIRCLE);mark.SetStart(pt(-5.5,-5));mark.SetEnd(pt(-5.4,-5));mark.SetLayer(p.F_Fab);mark.SetWidth(mm(.05));f.Add(mark)
plugin.FootprintSave(str(LIB),f)

# The DK provides source-controlled land coordinates for0201 and its0603 bead.
# Strip imported masks/layers. Larger capacitor lands reuse existing KiCad libs.
for name,body,xy,size in [('DK_0201',(.6,.3),.285,(.27,.3)),('DK_BLM18', (1.6,.8),.675,(.75,.8))]:
    fp=base(name,name)
    for n,x in [('1',-xy),('2',xy)]:pad(fp,n,x,0,*size,layers(p.F_Cu,p.F_Mask,p.F_Paste))
    rect(fp,p.F_Fab,*body);rect(fp,p.F_CrtYd,max(body[0],2*xy+size[0])+.6,max(body[1],size[1])+.6)
    plugin.FootprintSave(str(LIB),fp)
for name in ['C_0402_1005Metric','C_0603_1608Metric','C_0805_2012Metric']:
    src=ROOT/'hardware/v10/research/pico1-candidate/footprints/Capacitor_SMD.pretty'
    fp=p.FootprintLoad(str(src),name);assert fp
    fp.SetFPID(p.LIB_ID('RehberNordic',name));fp.Models().clear();plugin.FootprintSave(str(LIB),fp)

# Pin functions from the official product specification, NOT DK net names.
names={1:'GND',2:'P0.20/AIN7',3:'SWDCLK',4:'SWDIO',5:'P0.21',6:'P0.22',7:'GND',8:'P0.23',9:'nRESET',10:'ENABLE',11:'P0.24',12:'P0.25',13:'GND',14:'VDD',15:'GND',16:'SIM_RST',17:'SIM_IO',18:'SIM_CLK',19:'SIM_1V8',20:'GND',21:'MAGPIO0',22:'MAGPIO1',23:'MAGPIO2',24:'DEC0',25:'GND',26:'SIM_DET',27:'SDATA',28:'SCLK',29:'VIO',30:'GND',31:'RESERVED',32:'RESERVED',33:'RESERVED',34:'GND',35:'ANT',36:'GND',37:'AUX',38:'GND',39:'GND',40:'GND',41:'GND',42:'GPS',43:'GND',44:'P0.26',45:'P0.27',46:'GND',47:'P0.28',48:'P0.29',49:'P0.30',50:'P0.31',51:'GND',52:'COEX0',53:'COEX1',54:'COEX2',55:'GND',56:'P0.00',57:'P0.01',58:'P0.02',59:'P0.03',60:'GND',61:'P0.04',62:'P0.05',63:'P0.06',64:'P0.07',65:'VDD_GPIO',66:'GND',67:'P0.08',68:'P0.09',69:'P0.10',70:'P0.11',71:'GND',72:'P0.12',73:'P0.13/AIN0',74:'P0.14/AIN1',75:'P0.15/AIN2',76:'GND',77:'P0.16/AIN3',78:'P0.17/AIN4',79:'P0.18/AIN5',80:'P0.19/AIN6'}
names.update({i:'RESERVED' for i in range(81,105)});names.update({i:'GND' for i in range(105,114)})
netmap={i:'GND' if v=='GND' else None for i,v in names.items()}
netmap.update({3:'NRF_SWDCLK',4:'NRF_SWDIO',9:'NRF_RESET_OD',10:'NRF_ENABLE_OD',14:'NRF_VDD',16:'SIM_RST_1V8',17:'SIM_IO_1V8',18:'SIM_CLK_1V8',19:'SIM_1V8',24:'NRF_DEC0',35:'LTE_RF_50R',42:'GPS_RF_50R',52:'GNSS_LNA_EN',56:'NRF_TX_TO_HOST',57:'NRF_RX_FROM_HOST',58:'NRF_RTS_TO_HOST_CTS',59:'NRF_CTS_FROM_HOST_RTS',65:'NRF_GPIO_3V3'} )
def kind(n):
    if names[n] in ('GND','VDD','VDD_GPIO'):return 'power_in'
    if n in (19,24):return 'power_out'
    if names[n]=='RESERVED' or n==26:return 'no_connect'
    if n in (3,10):return 'input'
    if n in (35,37,42,29):return 'passive'
    return 'bidirectional'
dump(OUT/'pin-map.json',{str(n):dict(name=names[n],type=kind(n),net=netmap[n]) for n in names})
symname=PREFIX+'nRF9151';custom={symname:box_symbol(symname,[(n,names[n],kind(n)) for n in names])}
parts=[dict(ref='U901',value='nRF9151-LACA / revision TBD',lib=symname,footprint=PREFIX+SIP,
    xy=[81.28,127],pins={str(n):netmap[n] for n in names},mpn='nRF9151-LACA-R7',source=PS+'pin.html')]
# Use embedded project symbols to avoid relying on installed libraries.
baseline=ROOT/'hardware/v10/research/resistor-array-candidate'
for sch in baseline.glob('*.kicad_sch'):
    t=parse(sch.read_text())
    for libs in children(t,'lib_symbols'):
        for s in children(libs,'symbol'):
            if s[1] in ['Device:R','Device:C','Device:L']:custom[s[1]]=s
specs=[('C901','1uF 10V','DK_0201','VDD_SOURCE','GRM033R61A105ME15'),
       ('C902','1uF 10V','DK_0201','VDD_SOURCE','GRM033R61A105ME15'),
       ('C903','47uF 10V','C_0805_2012Metric','NRF_VDD','GRM21BR61A476ME15'),
       ('C904','10uF 10V','C_0603_1608Metric','NRF_VDD','GRM188R61A106MAAL'),
       ('C905','100nF 6.3V','DK_0201','NRF_GPIO_3V3','GRM033R60J104ME19'),
       ('C906','4.7uF 6.3V','C_0402_1005Metric','NRF_GPIO_3V3','GRM155R60J475ME47'),
       ('C907','4.7uF 6.3V','C_0402_1005Metric','NRF_DEC0','GRM155R60J475ME47'),
       ('C908','100nF 6.3V','DK_0201','SIM_1V8','GRM033R60J104ME19')]
for i,(ref,value,fp,net,mpn) in enumerate(specs):
    parts.append(dict(ref=ref,value=value,lib='Device:C',footprint=PREFIX+fp,pins={'1':net,'2':'GND'},
      xy=[190.5+(i%3)*63.5,40.64+(i//3)*50.8],mpn=mpn,source=WP+'nwp_054/schematic_design.html'))
parts += [dict(ref='FB901',value='22R@100MHz 6A 8mR',lib='Device:L',footprint=PREFIX+'DK_BLM18',pins={'1':'VDD_SOURCE','2':'NRF_VDD'},xy=[317.5,142.24],mpn='BLM18SD220SN1',source=WP+'nwp_054/schematic_design.html'),
          dict(ref='R901',value='10k 5%',lib='Device:R',footprint=PREFIX+'DK_0201',pins={'1':'NRF_VDD','2':'NRF_ENABLE_OD'},xy=[190.5,193.04],mpn='RC0201JR-0710KL',source=WP+'nwp_054/schematic_design.html')]
flag=PREFIX+'BoundarySupply';custom[flag]=box_symbol(flag,[('1','EXTERNAL_SUPPLY','power_out')])
for i,net in enumerate(['GND','NRF_VDD','NRF_GPIO_3V3']):
    parts.append(dict(ref='#FLG9'+str(i),value='External supply boundary',lib=flag,footprint='',pins={'1':net},xy=[254+(i%2)*76.2,193.04+(i//2)*30.48]))
rootid=ident('nrf9151-core-review');sid=ident('nrf9151-core-connections')
write_sheet(OUT/'core-connections.kicad_sch','nrf9151-core-review',rootid,sid,parts,custom,[
    'REFERENCE POWER BLOCK ONLY. External VDD_GPIO sequencer, host isolation, RF/LNA/filter and provisioned eSIM NOT included.',
    'VDD 3.0..5.5V including transients; keep existing3.8V converter until supply impedance/current tests justify a change.',
    'VDD_GPIO3.3V >=6ms after VDD+ENABLE. Host signals LOW before GPIO rail OFF, then ENABLE/VDD OFF.',
    'ENABLE is VDD-domain; drive via external open-drain/level shift. nRESET internal2.2V; never drive3.3V directly.',
    'SIM_DET/RESERVED NC. LTE-M and GPS time-multiplex: invalidate guidance during upload; reacquire fresh fix afterwards.',
    '47x41x9.85mm and <=60g remain full-device targets, NOT dimensions or mass qualified by this reference block.'])
sheet=OUT/'core-connections.kicad_sch'
sheet.write_text(sheet.read_text().replace('REHBER / core-connections / DRAFT','REHBER / nRF9151 core / DRAFT').replace('0.10-electrical','0.11-study'))
used={part['lib'] for part in parts if part['lib'].startswith(PREFIX)}
libtext=[]
for key in sorted(used):
    s=copy.deepcopy(custom[key]);s[1]=key.split(':')[1];libtext.append(emit(s))
(OUT/'RehberNordic.kicad_sym').write_text('(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor") '+' '.join(libtext)+')\n')
device=[]
for key in ['Device:R','Device:C','Device:L']:
    s=copy.deepcopy(custom[key]);s[1]=key.split(':')[1];device.append(emit(s))
(OUT/'Device.kicad_sym').write_text('(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor") '+' '.join(device)+')\n')
for table,ext in [('fp-lib-table','pretty'),('sym-lib-table','kicad_sym')]:
    kindname='fp_lib_table' if table.startswith('fp') else 'sym_lib_table'
    (OUT/table).write_text(f'({kindname} (version 7) (lib (name "RehberNordic") (type "KiCad") (uri "${{KIPRJMOD}}/RehberNordic.{ext}") (options "") (descr "nRF9151 reference core, not complete product")))\n')
table=OUT/'sym-lib-table';txt=table.read_text().rstrip()
table.write_text(txt[:-1]+' (lib (name "Device") (type "KiCad") (uri "${KIPRJMOD}/Device.kicad_sym") (options "") (descr "Embedded KiCad passive symbols")))\n')
(OUT/'nrf9151-core-review.kicad_sch').write_text(f'''(kicad_sch (version 20250114) (generator "eeschema") (uuid {rootid}) (paper "A4")
 (lib_symbols)
 (text "nRF9151 reference power block / NOT a complete wristband" (at 25.4 25.4 0) (effects (font (size 2 2)) (justify left)) (uuid {ident('nrf-title')}))
 (sheet (at 50.8 50.8) (size 127 50.8) (stroke (width 0) (type default)) (fill (color 0 0 0 0)) (uuid {sid})
 (property "Sheetname" "nRF9151 reference core" (at 50.8 49.53 0) (effects (font (size 1.27 1.27)) (justify left bottom)))
 (property "Sheetfile" "core-connections.kicad_sch" (at 50.8 102.87 0) (effects (font (size 1.27 1.27)) (justify left top)))
 (instances (project "nrf9151-core-review" (path "/{rootid}" (page "2")))))
 (sheet_instances (path "/" (page "1"))) (embedded_fonts no))\n''')
dump(OUT/'design.json',parts)
with (OUT/'bom.csv').open('w',newline='') as stream:
    fields=['ref','value','mpn','footprint','source'];writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader()
    writer.writerows({k:part.get(k,'') for k in fields} for part in parts if not part['ref'].startswith('#'))
for net in sorted({n for part in parts for n in part['pins'].values() if n}):board.Add(p.NETINFO_ITEM(board,net))
poses={'U901':(12,12),'C901':(3,21),'C902':(5,21),'C903':(3,16),'C904':(3,12),'C905':(12,3),'C906':(15,3),'C907':(8,21),'C908':(3,19),'FB901':(3,8),'R901':(3,4)}
for part in parts:
    if part['ref'].startswith('#'):continue
    fp=p.FootprintLoad(str(LIB),part['footprint'].split(':')[1]);fp.SetReference(part['ref']);fp.SetValue(part['value'])
    fp.SetFPID(p.LIB_ID('RehberNordic',part['footprint'].split(':')[1]));fp.SetPosition(pt(*poses[part['ref']]))
    fp.SetPath(p.KIID_PATH('/'+rootid+'/'+sid+'/'+ident(part['ref'])))
    for q in fp.Pads():
        if not q.GetNumber():continue
        net=part['pins'][q.GetNumber()]
        if net:q.SetNet(board.FindNet(net))
    board.Add(fp)
outline=p.PCB_SHAPE();outline.SetShape(p.SHAPE_T_RECT);outline.SetStart(pt(0,0));outline.SetEnd(pt(24,24));outline.SetLayer(p.Edge_Cuts);outline.SetWidth(mm(.05));board.Add(outline)
p.SaveBoard(str(OUT/'nrf9151-core-review.kicad_pcb'),board)
project=json.loads((baseline/'rehber-pico1.kicad_pro').read_text())
project['board']['design_settings']['drc_exclusions']=[]
for nc in project['net_settings']['classes']:nc.update(clearance=.15)
project['board']['design_settings']['rules'].update(min_clearance=.15,solder_mask_min_width=.08)
dump(OUT/'nrf9151-core-review.kicad_pro',project)
dump(OUT/'build.json',dict(components=len(poses),module_copper_terminals=113,module_paste_apertures=113,
    native_tracks=0,core_board_review_extent_mm=[24,24],full_fit_proven=False,mainboard_changed=False,
    external_blocks=['supply sequencer and host isolation','GNSS LNA/filter and antenna','LTE antenna/matching','provisioned eSIM and additional filtering','SWD fixture/connector'],
    source_sha256={str(Path(__file__).relative_to(ROOT)):sha(Path(__file__)),
      str((OUT/'sources/dk-imported-pads.json').relative_to(ROOT)):sha(OUT/'sources/dk-imported-pads.json')}))
print('Native113-terminal module and11-part power reference created; no mainboard fit or routing claim.')
