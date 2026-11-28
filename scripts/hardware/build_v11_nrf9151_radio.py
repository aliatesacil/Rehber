#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native RF/eSIM review, extending (never regenerating) the sequenced reference."""
from pathlib import Path
import copy, csv, hashlib, json
import pcbnew as p
from kicad_sheet_writer import box_symbol, write_sheet, ident
from kicad_sexpr import parse, children, emit

R=Path(__file__).resolve().parents[2]
SRC=R/'hardware/v10/research/nrf9151-sequenced'
BASE=R/'hardware/v10/research/resistor-array-candidate'
O=R/'hardware/v10/research/nrf9151-radio'
NAME='nrf9151-radio-review'; LIBNAME='RehberRadio'; PREFIX=LIBNAME+':'
LIB=O/(LIBNAME+'.pretty')
for d in [O,LIB,O/'reports',O/'sources',O/'preview']:d.mkdir(parents=True,exist_ok=True)
dump=lambda f,v:f.write_text(json.dumps(v,indent=2,ensure_ascii=False)+'\n')
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
mm=p.FromMM; pt=lambda x,y:p.VECTOR2I(mm(x),mm(y))
b=p.BOARD();b.SetCopperLayerCount(4)
plugin=p.PCB_IO_MGR.PluginFind(p.PCB_IO_MGR.KICAD_SEXP)
custom={}
for path in [*SRC.glob('*.kicad_sch'),*BASE.glob('*.kicad_sch')]:
    for libs in children(parse(path.read_text()),'lib_symbols'):
        for s in children(libs,'symbol'):custom[s[1]]=s
sources={f.stem:f for f in (SRC/'RehberSequence.pretty').glob('*.kicad_mod')}
sources.update({
 'LDO_DQN':R/'hardware/v10/research/motor-dqn-candidate/RehberMotorSmall.pretty/TI_DQN0004A_TPS7A02_REVIEW.kicad_mod',
 'ST_MFF2':R/'hardware/v10/electrical/footprints/RehberLTE.pretty/ST_MFF2_6x5_ENGINEERING.kicad_mod',
 'MHF4':R/'hardware/v10/research/compact-interfaces/RehberCompactRF.pretty/IPEX_20449_MHF4_Mated_REVIEW.kicad_mod',
 'L_0402':R/'hardware/v10/electrical/footprints/Inductor_SMD.pretty/L_0402_1005Metric.kicad_mod',
})
for name,src in sources.items():
    f=p.FootprintLoad(str(src.parent),src.stem);assert f,src
    f.SetFPID(p.LIB_ID(LIBNAME,name));f.Models().clear()
    # I-PEX drawing explicitly removes resist between four separated lands.
    # Only this connector permits common mask apertures; copper stays separate.
    if name=='MHF4':f.SetAttributes(f.GetAttributes()|p.FP_ALLOW_SOLDERMASK_BRIDGES)
    plugin.FootprintSave(str(LIB),f)

def rect(f,layer,w,h):
    s=p.PCB_SHAPE();s.SetShape(p.SHAPE_T_RECT);s.SetLayer(layer)
    s.SetStart(pt(-w/2,-h/2));s.SetEnd(pt(w/2,h/2));s.SetWidth(mm(.05));f.Add(s)
def pad(f,n,x,y,w,h,layers,mask=0,radius=0):
    q=p.PAD(f);q.SetNumber(str(n));q.SetAttribute(p.PAD_ATTRIB_SMD)
    q.SetShape(p.PAD_SHAPE_ROUNDRECT if radius else p.PAD_SHAPE_RECT)
    if radius:q.SetRoundRectRadiusRatio(radius/min(w,h))
    q.SetPosition(pt(x,y));q.SetSize(pt(w,h));ls=p.LSET()
    for z in layers:ls.AddLayer(z)
    q.SetLayerSet(ls);q.SetLocalSolderMaskMargin(mm(mask));f.Add(q);return q
def poly_aperture(f,x,y,points,layer):
    q=p.PAD(f);q.SetNumber('');q.SetAttribute(p.PAD_ATTRIB_SMD);q.SetShape(p.PAD_SHAPE_CUSTOM)
    q.SetPosition(pt(x,y));q.SetSize(pt(.05,.05));ls=p.LSET();ls.AddLayer(layer);q.SetLayerSet(ls)
    q.AddPrimitivePoly(layer,[pt(a,c) for a,c in points],0,True);f.Add(q)

# SKY65943-11: top-view terminal locations agree with Nordic DK U2 import.
# Reconstructed layer separation; rectangular copper center from DK, not an
# assertion that this draft has the complete Figure7 ground plane/via design.
f=p.FOOTPRINT(b);f.SetFPID(p.LIB_ID(LIBNAME,'SKY65943_11_REVIEW'));f.SetAttributes(p.FP_SMD)
f.SetReference('U');f.SetValue('SKY65943-11')
for n,x,y,h in [(1,-1.1875,-1.1435,.515),(2,-1.1875,-.5,.275),
               (3,-1.1875,0,.275),(4,-1.1875,.5,.275),(5,-1.1875,1.1435,.515),
               (6,1.1875,1.1435,.515),(7,1.1875,.5,.275),(8,1.1875,0,.275),
               (9,1.1875,-.5,.275),(10,1.1875,-1.1435,.515)]:
    pad(f,n,x,y,.425,h,[p.F_Cu])
    # Separate masks: side allowance 0.05, intermediate terminals +0.05 y.
    pad(f,'',x,y,.525,h if n in [1,5,6,10] else h+.1,[p.F_Mask])
    pad(f,'',x,y,.425*.9,h*.9,[p.F_Paste])
pad(f,11,0,0,1.45,2.802,[p.F_Cu])
poly_aperture(f,0,0,[(-.725,-1.3),(-.575,-1.45),(.725,-1.45),(.725,1.45),(-.725,1.45)],p.F_Mask)
poly_aperture(f,0,-.8775,[(-.6975,-.20025),(-.5625,-.33525),(.6975,-.33525),(.6975,.33525),(-.6975,.33525)],p.F_Paste)
for y,h in [(0,.67),(.8775,.745)]:
    pad(f,'',0,y,1.55*.9,h*.9,[p.F_Paste])
rect(f,p.F_Fab,2.5,2.5);rect(f,p.F_CrtYd,3.35,3.35)
f.SetLibDescription('SKY204404H + NordicDK U2 terminal geometry; split paste. Draft ground/vias/stencil require assembly review.')
plugin.FootprintSave(str(LIB),f)

# TI DPY0002A4224561/C: preferred SMD exposed0.3x0.5, pitch0.7.
# Copper extends0.07 beyond mask; independent paste matches exposed pad.
f=p.FOOTPRINT(b);f.SetFPID(p.LIB_ID(LIBNAME,'TI_DPY0002A_TPD1E01B04'))
f.SetAttributes(p.FP_SMD);f.SetReference('D');f.SetValue('TPD1E01B04DPYR')
for n,x in [(1,-.35),(2,.35)]:
    pad(f,n,x,0,.44,.64,[p.F_Cu],radius=.12)
    pad(f,'',x,0,.3,.5,[p.F_Paste,p.F_Mask],radius=.05)
rect(f,p.F_Fab,1,.6);rect(f,p.F_CrtYd,1.65,1.25)
plugin.FootprintSave(str(LIB),f)

groups={name:[] for name in ['module','sequencer','uart','reset','gnss_power','gnss_rf','lte_rf','esim','boundary']}
old=json.loads((SRC/'design.json').read_text())
for part in old:
    if part['ref'].startswith('#'):continue
    part['footprint']=PREFIX+part['footprint'].split(':')[1]
    if part['ref']=='C908':
        part['sheet']='esim';part['xy']=[215.9,170.18]
    groups[part['sheet']].append(part)
def ic(group,ref,name,mpn,fp,defs,pins,xy,url):
    lib=PREFIX+name;custom[lib]=box_symbol(lib,defs)
    groups[group].append(dict(ref=ref,value=mpn,lib=lib,footprint=PREFIX+fp,
        pins={str(k):v for k,v in pins.items()},xy=xy,mpn=mpn,source=url))
def passive(group,ref,value,a,c,xy,mpn='',fp='DK_0201',dnp=False):
    groups[group].append(dict(ref=ref,value=value,lib='Device:'+{'C':'C','L':'L'}.get(ref[0],'R'),
        footprint=PREFIX+fp,pins={'1':a,'2':c},xy=xy,mpn=mpn,dnp=dnp,source=''))
TI='https://www.ti.com/lit/ds/symlink/'
SKY='https://www.skyworksinc.com/-/media/SkyWorks/Documents/Products/2801-2900/SKY65943-11_204404H.pdf'
ic('gnss_power','U908','TPS7A02_DQN','TPS7A0218PDQNR','LDO_DQN',
   [(1,'OUT','power_out'),(2,'GND','power_in'),(3,'EN','input'),(4,'IN','power_in'),(5,'EP','power_in')],
   {1:'LNA_1V8',2:'GND',3:'NRF_GPIO_3V3',4:'NRF_GPIO_3V3',5:'GND'},[76.2,66.04],TI+'tps7a02.pdf')
ic('gnss_power','U909','TXU0102_DTT','TXU0102DTTR','Translator_DTT',
   [(1,'B2Y','output'),(2,'GND','power_in'),(3,'VCCA','power_in'),(4,'A2','input'),(5,'A1','input'),(6,'OE','input'),(7,'VCCB','power_in'),(8,'B1Y','output')],
   {1:None,2:'GND',3:'NRF_GPIO_3V3',4:'GND',5:'LNA_EN_IN',6:'NRF_GPIO_3V3',7:'LNA_1V8',8:'LNA_EN_1V8'},[281.94,66.04],TI+'txu0102.pdf')
for i,(ref,value,net,mpn,fp) in enumerate([
    ('C919','1uF 10V','NRF_GPIO_3V3','GRM155R61A105KE15','C_0402_1005Metric'),
    ('C920','1uF 10V / Ceff>=0.5uF','LNA_1V8','GRM155R61A105KE15','C_0402_1005Metric'),
    ('C921','100nF 6.3V','NRF_GPIO_3V3','GRM033R60J104ME19','DK_0201'),
    ('C922','100nF 6.3V','LNA_1V8','GRM033R60J104ME19','DK_0201')]):
    passive('gnss_power',ref,value,net,'GND',[63.5+i*76.2,121.92],mpn,fp)
passive('gnss_power','R915','100k 1%','GNSS_LNA_EN','GND',[63.5,182.88],'RC0201FR-07100KL')
passive('gnss_power','R916','100R 1%','GNSS_LNA_EN','LNA_EN_IN',[165.1,182.88],'RC0201FR-07100RL')
passive('gnss_power','R917','100k 1%','LNA_EN_1V8','GND',[281.94,182.88],'RC0201FR-07100KL')

ic('gnss_rf','U907','SKY65943_11','SKY65943-11','SKY65943_11_REVIEW',
   [(1,'GND','power_in'),(2,'VEN','input'),(3,'VCC','power_in'),(4,'GND','power_in'),(5,'RF_IN','passive'),(6,'GND','power_in'),(7,'FILT_OUT','passive'),(8,'AMP_IN','passive'),(9,'GND','power_in'),(10,'RF_OUT','passive'),(11,'EP_GND','power_in')],
   {1:'GND',2:'LNA_EN_1V8',3:'LNA_1V8',4:'GND',5:'GNSS_LNA_IN',6:'GND',7:'GNSS_FILTER_OUT',8:'GNSS_AMP_IN',9:'GND',10:'GNSS_LNA_OUT',11:'GND'},[88.9,66.04],SKY)
for row in [
 ('L901','9.1nH 5%','GNSS_FILTER_OUT','GNSS_AMP_IN',[190.5,66.04],'LQW15AN9N1J00D','L_0402'),
 ('C923','100nF 6.3V','LNA_1V8','GND',[63.5,121.92],'GRM033R60J104ME19'),
 ('C924','100pF C0G','LNA_1V8','GND',[139.7,121.92],'GRM0335C1H101JA01'),
 ('C925','39pF C0G / DC block','GNSS_LNA_OUT','GPS_RF_50R',[215.9,121.92],'GRM0335C1H390JA01'),
 ('R918','0R / tune with antenna','GNSS_ANT','GNSS_LNA_IN',[292.1,121.92],'RC0201JR-070RL'),
]:passive('gnss_rf',*row)
passive('gnss_rf','C926','DNP / RF match','GNSS_ANT','GND',[63.5,185.42],dnp=True)
passive('gnss_rf','C927','DNP / RF match','GNSS_LNA_IN','GND',[139.7,185.42],dnp=True)
ic('gnss_rf','D901','ESD_BIDIR','TPD1E01B04DPYR','TI_DPY0002A_TPD1E01B04',[(1,'IO','passive'),(2,'GND','passive')],
   {1:'GNSS_ANT',2:'GND'},[281.94,66.04],TI+'tpd1e01b04.pdf')
base={q['ref']:q for q in json.loads((BASE/'design.json').read_text())}
for ref,oldref,group,net,xy in [('J901','J301','gnss_rf','GNSS_ANT',[281.94,190.5]),('J902','J601','lte_rf','LTE_ANT',[88.9,63.5])]:
    q=copy.deepcopy(base[oldref]);q.update(ref=ref,footprint=PREFIX+'MHF4',pins={'1':net,'2':'GND'},xy=xy,
        mpn='20449-001E-03',source='https://www.i-pex.com/product/mhf-4',
        note='Passive antenna interface; mated connector/cable reserve included. Antenna and RF tuning unqualified.')
    groups[group].append(q)
passive('lte_rf','R919','0R / tune with antenna','LTE_RF_50R','LTE_ANT',[215.9,63.5],'RC0201JR-070RL')
passive('lte_rf','C928','DNP / RF match','LTE_RF_50R','GND',[88.9,121.92],dnp=True)
passive('lte_rf','C929','DNP / RF match','LTE_ANT','GND',[215.9,121.92],dnp=True)

q=copy.deepcopy(base['U604']);q.update(ref='U910',footprint=PREFIX+'ST_MFF2',
    pins={'1':'GND','2':None,'3':'ESIM_IO','4':None,'5':None,'6':'ESIM_CLK','7':'ESIM_RST','8':'SIM_1V8'},xy=[88.9,66.04],mpn='ST4SIM-200M / operator-provisioned SKU TBD')
groups['esim'].append(q)
for i,(a,z) in enumerate([('SIM_RST_1V8','ESIM_RST'),('SIM_IO_1V8','ESIM_IO'),('SIM_CLK_1V8','ESIM_CLK')]):
    passive('esim','R'+str(920+i),'0R',a,z,[190.5+i*63.5,66.04],'RC0201JR-070RL')
for i,net in enumerate(['ESIM_RST','ESIM_IO','ESIM_CLK']):
    passive('esim','C'+str(930+i),'10pF C0G',net,'GND',[63.5+i*76.2,121.92],'GRM0335C1H100JA01')
passive('esim','R923','20k 1%','SIM_1V8','ESIM_IO',[292.1,121.92],'RC0201FR-0720KL')
passive('esim','C933','1uF 10V / ST bypass','SIM_1V8','GND',[88.9,170.18],'GRM155R61A105KE15','C_0402_1005Metric')

# Boundary now contains only host, upstream power, debug and external antennas.
defs=[];pins={}
for net,kind in [('GND','power_out'),('VDD_SOURCE','power_out'),('NRF_VDD','power_out'),('MCU_3V3','power_out'),
    ('NRF_GPIO_REQ','output'),('NRF_GPIO_PG','input'),('NRF_UART_OE','output'),('NRF_FLOW_OE','output'),
    ('NRF_RESET_CMD','output'),('HOST_TX','output'),('HOST_RX','input'),('HOST_RTS','output'),('HOST_CTS','input'),
    ('NRF_SWDCLK','output'),('NRF_SWDIO','bidirectional')]:
    n=len(defs)+1;defs.append((n,net,kind));pins[str(n)]=net
lib=PREFIX+'External_contract';custom[lib]=box_symbol(lib,defs)
groups['boundary']=[dict(ref='#EXT901',value='HOST / UPSTREAM POWER / DEBUG CONTRACT ONLY',lib=lib,footprint='',pins=pins,xy=[170.18,101.6])]
notes={name:[t[1] for t in children(parse((SRC/(name+'.kicad_sch')).read_text()),'text')] for name in ['sequencer','uart','reset']}
notes.update({
 'module':['Preserved nRF9151 sequenced core; C908 SIM bypass moved to eSIM sheet.',
           'Terrestrial LTE-M/NB-IoT and GPS/QZSS candidate. No NTN isolation/switch or service claim.',
           'Main3.8V converter/switch, host MCU and debug fixture remain external.'],
 'gnss_power':['LNA VCC1.8V: direct3.3V rail plus tolerance exceeds SKY recommended maximum; do not bypass U908.',
     'COEX0 is VDD_GPIO-domain3.3V: U909 translates to same1.8V rail as SKY VEN. Unused A2=GND, B2Y=NC.',
     'R915100k mandatory default-low. R916100R series; no100nF filter. Total COEX0 load including route<=50pF.',
     'C920 effective minimum0.5uF needs DC-bias/temperature verification. LDO startup max1.2ms under TI conditions.',
     'Configure %XCOEX0 before GNSS starts. LNA ready timing/startup/off leakage require hardware qualification.'],
 'gnss_rf':['Passive antenna only. SKY prefilter +9.1nH interstage +LNA/postfilter; pin10 through39pF to DC-grounded nRF pin42.',
     'RF matching: C926/C927 DNP, R9180R are tuning starting points, not validated antenna values.',
     'D901 candidate receive-path ESD only; RF loss/clamp compatibility unmeasured. No active-antenna DC bias.',
     'SKY footprint has11project terminals; pad11=central ground. Ground plane/vias must follow vendor guidance.',
     'Review placement is exploded/unrouted. Continuous RF return, short50ohm paths, filled/capped thermal vias still required.'],
 'lte_rf':['50ohm connector boundary: C928/C929 DNP and R9190R reserve pi matching for selected antenna/coax.',
     'nRF pin35 is DC-grounded. Do not connect active/DC-biased antenna. Target PCB route loss<=0.5dB.',
     'LTE external ESD protection selection is OPEN; GNSS3.6V diode cannot be reused on23dBm LTE feed.',
     'Connector is NOT an antenna. Enclosed wrist RF tuning, SAR/coexistence, cable and antenna placement unqualified.'],
 'esim':['MFF2 top-view pin numbering:1GND,2SWIO NC,3IO,4/5NC,6CLK,7RST,8VCC. ClassC1.8V only.',
     'ST calls for100nF+1uF supply bypass. Nordic optional100..220nF is not an explicit maximum-load rating.',
     'Combined SIM supply load/startup/current compatibility remains OPEN; old Quectel680nF substitution is not carried over.',
     'Discrete signal bypass10pF each<=Nordic22pF recommendation. This does not prove total UICC AC loading.',
     'SGP.02 profile/bootstrap/APN/Turkey IMEI/operator acceptance and exact provisioned SKU remain unqualified.'],
 'boundary':['Nonphysical ERC contract only. Host, upstream converter/switch and debug are not instantiated here.',
     'RF/eSIM are now physical schematic parts. External antennas terminate at J901/J902; no hidden RF/eSIM drivers.',
     'Mainboard integration, RF routing and application/firmware migration remain unfinished.',
     'Target47x41x9.85mm and strap-included<=60g are unmeasured requirements, not this exploded review outline.']})
rootid=ident(NAME);sheetids={};parts=[]
root=[f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {rootid}) (paper "A3") (lib_symbols)',
 f'(text "nRF9151 + GNSS RF + eSIM / ELECTRICAL REVIEW / UNROUTED" (at 20 20 0) (effects (font (size 1.8 1.8)) (justify left)) (uuid {ident(NAME+"title")}))']
for i,(name,ps) in enumerate(groups.items()):
    sid=ident(NAME+'/'+name);sheetids[name]=sid
    write_sheet(O/(name+'.kicad_sch'),NAME,rootid,sid,ps,custom,notes[name])
    path=O/(name+'.kicad_sch');path.write_text(path.read_text().replace('0.10-electrical','0.11-radio-study'))
    x=20+(i//5)*195;y=45+(i%5)*37
    root.append(f'''(sheet (at {x} {y}) (size 165 22) (stroke (width 0) (type default)) (fill (color 0 0 0 0)) (uuid {sid})
      (property "Sheetname" "{name}" (at {x} {y-1.27} 0) (effects (font (size 1.27 1.27)) (justify left bottom)))
      (property "Sheetfile" "{name}.kicad_sch" (at {x} {y+23.27} 0) (effects (font (size 1.27 1.27)) (justify left top)))
      (instances (project "{NAME}" (path "/{rootid}" (page "{i+2}")))))''')
    for q in ps:q['sheet']=name
    parts+=ps
root.append('(sheet_instances (path "/" (page "1"))) (embedded_fonts no))')
(O/(NAME+'.kicad_sch')).write_text('\n'.join(root)+'\n')
libnames=sorted({q['lib'].split(':')[0] for q in parts})
for name in libnames:
    syms=[]
    for key in sorted({q['lib'] for q in parts if q['lib'].startswith(name+':')}):
        s=copy.deepcopy(custom[key]);s[1]=key.split(':')[1];syms.append(emit(s))
    (O/(name+'.kicad_sym')).write_text('(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor") '+' '.join(syms)+')\n')
(O/'fp-lib-table').write_text(f'(fp_lib_table (version 7) (lib (name "{LIBNAME}") (type "KiCad") (uri "${{KIPRJMOD}}/{LIBNAME}.pretty") (options "") (descr "RF/eSIM review")))\n')
(O/'sym-lib-table').write_text('(sym_lib_table (version 7) '+' '.join(f'(lib (name "{n}") (type "KiCad") (uri "${{KIPRJMOD}}/{n}.kicad_sym") (options "") (descr "Local symbols"))' for n in libnames)+')\n')
for net in sorted({n for q in parts for n in q['pins'].values() if n}):b.Add(p.NETINFO_ITEM(b,net))
previous=p.LoadBoard(str(SRC/'nrf9151-sequenced-review.kicad_pcb'))
poses={f.GetReference():(p.ToMM(f.GetPosition().x),p.ToMM(f.GetPosition().y)) for f in previous.GetFootprints()}
poses.update({'U908':(40,4),'U909':(47,4),'U907':(56,14),'J901':(63,14),'D901':(63,9),
    'L901':(56,9),'U910':(41,31),'J902':(61,32),'C908':(43,24)})
for group,origin,cols,step in [('gnss_power',(38,8),4,3),('gnss_rf',(51,19),5,3),
    ('lte_rf',(55,27),3,3),('esim',(37,23),5,3)]:
    for i,q in enumerate([q for q in groups[group] if q['ref'] not in poses]):
        poses[q['ref']]=(origin[0]+i%cols*step,origin[1]+i//cols*step)
for q in parts:
    if q['ref'].startswith('#'):continue
    f=p.FootprintLoad(str(LIB),q['footprint'].split(':')[1]);assert f
    f.SetReference(q['ref']);f.SetValue(q['value']);f.Reference().SetVisible(False);f.Value().SetVisible(False)
    f.SetPosition(pt(*poses[q['ref']]));f.SetPath(p.KIID_PATH('/'+rootid+'/'+sheetids[q['sheet']]+'/'+ident(q['ref'])))
    if q.get('dnp'):f.SetAttributes(f.GetAttributes()|p.FP_DNP)
    for z in f.Pads():
        if z.GetNumber():
            net=q['pins'][z.GetNumber()]
            if net:z.SetNet(b.FindNet(net))
    b.Add(f)
s=p.PCB_SHAPE();s.SetShape(p.SHAPE_T_RECT);s.SetStart(pt(0,0));s.SetEnd(pt(68,38));s.SetLayer(p.Edge_Cuts);s.SetWidth(mm(.05));b.Add(s)
p.SaveBoard(str(O/(NAME+'.kicad_pcb')),b)
project=json.loads((SRC/'nrf9151-sequenced-review.kicad_pro').read_text())
project['board']['design_settings']['drc_exclusions']=[]
project['board']['design_settings']['rules']['min_clearance']=.1
# Board minimum is manufacturing floor. Default spacing remains0.15mm; only
# internal U908 DQN lands use the reviewed0.10mm exception from TI geometry.
(O/(NAME+'.kicad_dru')).write_text('''(version 1)
(rule "General copper spacing" (constraint clearance (min 0.15mm)))
(rule "U908 internal DQN copper" (condition "A.Type == 'Pad' && B.Type == 'Pad' && A.Reference == 'U908' && B.Reference == 'U908'") (constraint clearance (min 0.10mm)))
''')
dump(O/(NAME+'.kicad_pro'),project);dump(O/'design.json',parts)
with (O/'bom.csv').open('w',newline='') as stream:
    fields=['ref','value','mpn','footprint','source','dnp'];w=csv.DictWriter(stream,fieldnames=fields);w.writeheader()
    w.writerows({k:q.get(k,'') for k in fields} for q in parts if not q['ref'].startswith('#'))
dump(O/'build.json',dict(components=len(poses),dnp=sum(bool(q.get('dnp')) for q in parts),tracks=0,
    exploded_review_board_mm=[68,38],target_body_mm=[47,41,9.85],target_mass_including_strap_g=60,
    full_fit_proven=False,physical_test=False,mainboard_changed=False,
    input_sha256={str(f.relative_to(R)):sha(f) for f in [SRC/'design.json',*sources.values()]}))
print(f'Created {len(poses)} physical footprints with RF/eSIM. Exploded review only, no tracks or product-fit claim.')
