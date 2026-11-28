#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Conditional ST WLCSP24 escape coupon; NOT an approved package or mainboard substitution.

Top A1 placement is an explicit inference pending visual manufacturer confirmation.
All I/O (including the optional I2C) escapes to isolated test terminals; unused IO
remain isolated. This coupon does not resolve a provisioned order code or modem load.
"""
from pathlib import Path
import hashlib,json
import pcbnew as p
from kicad_sheet_writer import box_symbol,write_sheet,ident
from kicad_sexpr import emit
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/esim-wlcsp-escape'
L=O/'RehberEsimReview.pretty'
for d in [O,L,O/'reports',O/'preview']:d.mkdir(parents=True,exist_ok=True)
source=R/'hardware/v10/research/compact-esim/screen.json'
data=json.loads(source.read_text());functions=data['pin_functions']
plugin=p.PCB_IO_MGR.PluginFind(p.PCB_IO_MGR.KICAD_SEXP)
net_for={'VCC':'SIM_VCC','GND':'GND','ISO2_IO':'SIM_IO','ISO2_RST':'SIM_RST','ISO2_CLK':'SIM_CLK','I2C_SCL':'SIM_SCL','I2C_SDA':'SIM_SDA'}
b=p.BOARD();b.SetCopperLayerCount(4);origin=(20,20)
for net in net_for.values():b.Add(p.NETINFO_ITEM(b,net))
def point(v):return p.VECTOR2I(p.FromMM(v[0]),p.FromMM(v[1]))
def xy(v):return point((origin[0]+v[0],origin[1]+v[1]))
# Coupon plan uses conventional six rows/four columns, then exchanges axes to
# follow the text's E(horizontal six positions),D(vertical four positions).
def local(v):return (v[1],v[0])
def pos(v):return xy(local(v))
def graphic(fp,layer,a,z,width=.05):
 s=p.PCB_SHAPE();s.SetShape(p.SHAPE_T_RECT);s.SetStart(xy(a));s.SetEnd(xy(z));s.SetWidth(p.FromMM(width));s.SetLayer(layer);fp.Add(s)
f=p.FOOTPRINT(b);f.SetReference('U1');f.SetValue('ST4SIM-300M WLCSP24 ORIENTATION REVIEW');f.SetFPID(p.LIB_ID('RehberEsimReview','ST_WLCSP24_2p589x1p812_A1_REVIEW'));f.SetPosition(xy((0,0)));f.SetAttributes(p.FP_SMD)
f.Reference().SetVisible(False);f.Value().SetVisible(False)
for pin,fn in functions.items():
 row=ord(pin[0])-ord('A');col=int(pin[1])-1
 q=p.PAD(f);q.SetNumber(pin);q.SetAttribute(p.PAD_ATTRIB_SMD);q.SetShape(p.PAD_SHAPE_CIRCLE);q.SetSize(point((.225,.225)));q.SetPosition(pos((-.6+col*.4,-1+row*.4)))
 layers=p.LSET()
 for layer in [p.F_Cu,p.F_Paste,p.F_Mask]:layers.AddLayer(layer)
 q.SetLayerSet(layers);q.SetLocalSolderMaskMargin(p.FromMM(.025));q.SetLocalSolderPasteMargin(0)
 if fn!='unused':q.SetNet(b.FindNet(net_for[fn]))
 f.Add(q)
graphic(f,p.F_Fab,(-1.2945,-.906),(1.2945,.906),.05)
graphic(f,p.F_CrtYd,(-1.557,-1.1685),(1.557,1.1685),.05)
# A1 mark is intentionally on a review layer until the original image is seen.
t=p.PCB_TEXT(f);t.SetText('A1 ?');t.SetPosition(xy((-1.4,-.85)));t.SetLayer(p.Dwgs_User);t.SetTextSize(point((.2,.2)));t.SetTextThickness(p.FromMM(.04));f.Add(t)
b.Add(f);plugin.FootprintSave(str(L),f)
pad_by={q.GetNumber():q for q in f.Pads()}
def track(net,a,z,layer=p.In1_Cu,width=.08):
 if a==z:return
 t=p.PCB_TRACK(b);t.SetStart(pos(a));t.SetEnd(pos(z));t.SetWidth(p.FromMM(width));t.SetLayer(layer);t.SetNet(b.FindNet(net));b.Add(t)
def route(net,points,layer=p.In1_Cu,width=.08):
 for a,z in zip(points,points[1:]):track(net,a,z,layer,width)
def microvia(pin):
 q=pad_by[pin];v=p.PCB_VIA(b);v.SetPosition(q.GetPosition());v.SetViaType(p.VIATYPE_MICROVIA);v.SetLayerPair(p.F_Cu,p.In1_Cu);v.SetWidth(p.F_Cu,p.FromMM(.2));v.SetDrill(p.FromMM(.1));v.SetNet(q.GetNet());b.Add(v)
for pin in ['A2','C3','A3','B3','D1','D3','D4']:microvia(pin)
ports={'SIM_VCC':(-.2,-2.4),'SIM_SCL':(.6,-2.4),'SIM_SDA':(1.9,-1.3),'SIM_CLK':(1.9,.2),'SIM_RST':(1.9,1.7),'SIM_IO':(-1.9,.2),'GND':(-1.9,1.7)}
for i,(net,where) in enumerate(ports.items(),1):
 f=p.FOOTPRINT(b);f.SetReference('J'+str(i));f.SetValue(net);f.SetPosition(pos(where));f.SetAttributes(p.FP_THROUGH_HOLE);f.Reference().SetVisible(False);f.Value().SetVisible(False)
 # Plated terminal is also the signal exit from In1 to external test wiring.
 q=p.PAD(f);q.SetNumber('1');q.SetAttribute(p.PAD_ATTRIB_PTH);q.SetShape(p.PAD_SHAPE_CIRCLE);q.SetSize(point((.5,.5)));q.SetDrillSize(point((.25,.25)));q.SetPosition(pos(where));layers=p.LSET.AllCuMask();layers.AddLayer(p.F_Mask);layers.AddLayer(p.B_Mask);q.SetLayerSet(layers);q.SetNet(b.FindNet(net));f.Add(q);b.Add(f)
 f.SetFPID(p.LIB_ID('RehberEsimReview','TestTerminal_0p5_0p25'));plugin.FootprintSave(str(L),f)
route('SIM_VCC',[(-.2,-1),ports['SIM_VCC']])
route('SIM_VCC',[(.2,-.2),(-.2,-.2),(-.2,-1)])
route('SIM_SCL',[(.2,-1),(.2,-1.8),ports['SIM_SCL']])
route('SIM_SDA',[(.2,-.6),(.65,-.6),ports['SIM_SDA']])
route('SIM_CLK',[(.6,.2),ports['SIM_CLK']])
route('SIM_RST',[(.2,.2),(.2,.7),ports['SIM_RST']])
route('SIM_IO',[(-.6,.2),ports['SIM_IO']])
# Ground tree entirely on F.Cu; no GND microvias or hidden plane connections.
for path in [[(-.6,-1),(-.6,-.6),(-.2,-.6),(-.2,-.2),(-.2,.2),(-.2,.6),(-.2,1)],
             [(-.6,.6),(-.6,1),(-.2,1),(.2,1),(.6,1)],
             [(.6,-1),(1.05,-1),(1.05,1.12),(.6,1.12),(.6,1)],
             [(-.6,1),ports['GND']]]:route('GND',path,p.F_Cu,.08)
# 100nF +1uF are supplied by the external test fixture. Including neither in
# the area claim avoids silently keeping the old unapproved680nF substitution.
for a,z in [((-4,-4),(4,-4)),((4,-4),(4,4)),((4,4),(-4,4)),((-4,4),(-4,-4))]:
 s=p.PCB_SHAPE();s.SetShape(p.SHAPE_T_SEGMENT);s.SetStart(xy(a));s.SetEnd(xy(z));s.SetLayer(p.Edge_Cuts);s.SetWidth(p.FromMM(.05));b.Add(s)
path=O/'esim-escape-review.kicad_pcb';p.SaveBoard(str(path),b)
proj=json.loads((R/'hardware/v10/research/bias-consolidation/rehber-pico1.kicad_pro').read_text())
rules=proj['board']['design_settings']['rules'];rules.update(min_clearance=.075,min_track_width=.08,min_microvia_diameter=.2,min_microvia_drill=.1,min_via_annular_width=.05,min_via_diameter=.2,min_through_hole_diameter=.2,min_hole_clearance=.15,min_copper_edge_clearance=.25,solder_mask_min_width=.05)
proj['board']['design_settings']['drc_exclusions']=[]
for nc in proj['net_settings']['classes']:nc.update(clearance=.075,track_width=.08,via_diameter=.5,via_drill=.25,microvia_diameter=.2,microvia_drill=.1)
(O/'esim-escape-review.kicad_pro').write_text(json.dumps(proj,indent=2)+'\n')
(O/'fp-lib-table').write_text('(fp_lib_table (version 7) (lib (name "RehberEsimReview") (type "KiCad") (uri "${KIPRJMOD}/RehberEsimReview.pretty") (options "") (descr "UNQUALIFIED A1 and HDI review")))\n')
# Schematic expresses the coupon itself, including every exported test port.
lib='RehberEsimReview:ST4SIM_300M_WLCSP24_REVIEW'
symbol=box_symbol(lib,[(pin,fn,'power_in' if fn in ['VCC','GND'] else 'passive' if fn=='unused' else 'bidirectional' if fn in ['ISO2_IO','I2C_SDA'] else 'input') for pin,fn in functions.items()])
rootid=ident('esim-escape-review');sid=ident('wlcsp-connections')
parts=[dict(ref='U1',value='ST4SIM-300M WLCSP24 ORIENTATION REVIEW',lib=lib,footprint='RehberEsimReview:ST_WLCSP24_2p589x1p812_A1_REVIEW',xy=[88.9,88.9],pins={pin:net_for.get(fn) for pin,fn in functions.items()},source=data['source']['url'])]
portlib='RehberEsimReview:Terminal_1';flaglib='RehberEsimReview:FixtureSupplyFlag'
custom={lib:symbol,portlib:box_symbol(portlib,[('1','TEST','passive')]),flaglib:box_symbol(flaglib,[('1','EXTERNAL_SUPPLY','power_out')])}
for i,net in enumerate(ports,1):parts.append(dict(ref='J'+str(i),value=net,lib=portlib,footprint='RehberEsimReview:TestTerminal_0p5_0p25',xy=[190.5,35.56+i*20.32],pins={'1':net}))
for i,net in enumerate(['GND','SIM_VCC'],1):parts.append(dict(ref='#FLG0'+str(i),value='External fixture supply',lib=flaglib,footprint='',xy=[289.56,60.96+i*30.48],pins={'1':net}))
write_sheet(O/'wlcsp-connections.kicad_sch','esim-escape-review',rootid,sid,parts,custom,[
 'REVIEW ONLY: physical A1 orientation is inferred from text, NOT visually verified.',
 'Filled/capped F-In1 via-in-pad 0.20/0.10 mm and 0.08/0.075 mm track/clearance require fabricator approval.',
 'External 100 nF + 1 uF filtering required; exact SKU, unused-pin state, eSIM profile and modem compatibility unresolved.',
 'All seven test terminals belong to this isolated coupon. No whole-device fit or production approval.'])
(O/'RehberEsimReview.kicad_sym').write_text('(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor") '+' '.join(emit(s).replace('"'+key+'"','"'+key.split(':')[1]+'"',1) for key,s in custom.items())+')\n')
(O/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "RehberEsimReview") (type "KiCad") (uri "${KIPRJMOD}/RehberEsimReview.kicad_sym") (options "") (descr "Review only")))\n')
(O/'esim-escape-review.kicad_sch').write_text(f'''(kicad_sch (version 20250114) (generator "eeschema") (uuid {rootid}) (paper "A4")
 (lib_symbols)
 (sheet (at 50.8 50.8) (size 76.2 38.1) (stroke (width 0) (type default)) (fill (color 0 0 0 0)) (uuid {sid})
  (property "Sheetname" "eSIM escape REVIEW" (at 50.8 49.53 0) (effects (font (size 1.27 1.27)) (justify left bottom)))
  (property "Sheetfile" "wlcsp-connections.kicad_sch" (at 50.8 90.17 0) (effects (font (size 1.27 1.27)) (justify left top)))
  (instances (project "esim-escape-review" (path "/{rootid}" (page "2")))))
 (sheet_instances (path "/" (page "1"))) (embedded_fonts no))\n''')
inputs=[source,Path(__file__),R/'hardware/v10/research/bias-consolidation/rehber-pico1.kicad_pro']
manifest=dict(scope='Conditional electrical escape topology only; isolated coupon, not mainboard replacement',part='ST4SIM-300M WLCSP24',exact_SKU=None,
 source_url=data['source']['url'],source_revision='DB5207 Rev5',source_pages=[17,18,19,23],source_read='web text only; screenshot tool returned no usable image; PDF download failed',
 pin_functions=functions,physical_A1_orientation_verified=False,orientation_assumption='Top view A..F left to right on E axis,1..4 top to bottom on D axis; inferred from mirrored bottom-view text, MUST visually verify',
 microvia_technology='Proposed filled/capped F.Cu-In1.Cu laser via-in-pad,0.2mm land/0.1mm hole; not fabricator approved',
 track_mm=.08,clearance_mm=.075,package_copper_pad_mm=.225,package_mask_opening_mm=.275,
 port_nets=list(ports),unused_pins=[pin for pin,fn in functions.items() if fn=='unused'],unused_pin_electrical_state_qualified=False,
 decoupling='External test fixture100nF+1uF required; not present in coupon or mainboard area credit',
 mainboard_applied=False,mainboard_area_gain_credited_mm2=0,assembly_qualified=False,full_fit_proven=False,physical_test=False,
 source_sha256={str(x.relative_to(R)):hashlib.sha256(x.read_bytes()).hexdigest() for x in inputs})
(O/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print('24 conditional package pads /7 laser vias /7 test ports; A1,HDI,SKU and complete supply unresolved; no mainboard substitution.')
