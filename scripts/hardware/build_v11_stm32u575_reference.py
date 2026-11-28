#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native 90-ball pin/domain reference; no power bypass, escape or full-board claim."""
from pathlib import Path
import hashlib,json,math,subprocess,xml.etree.ElementTree as E
import pcbnew as p
from kicad_sexpr import parse,child,children,emit
from kicad_sheet_writer import box_symbol,write_sheet,ident

R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/stm32u575-io-domain'
F=O/'native-reference';F.mkdir(exist_ok=True)
d=json.loads((O/'pin-domain-check.json').read_text());balls=d['balls'];mapping=d['pin_nets'];roles={a['ball']:a for a in d['allocations']}
name='rehber-v11-u575-pin-reference';libname='RehberU575';item='ST_WLCSP90_B01C_DS13737_R10_REVIEW'
b=p.BOARD();b.SetCopperLayerCount(6);b.GetDesignSettings().SetBoardThickness(p.FromMM(.6))
f=p.FOOTPRINT(b);f.SetReference('U1101');f.SetValue('STM32U575OIY6Q / CANDIDATE');f.SetAttributes(p.FP_SMD);f.SetFPID(p.LIB_ID(libname,item))
f.Reference().SetVisible(False);f.Value().SetVisible(False)
for ball,q in balls.items():
 for layer,diameter in [(p.F_Cu,.225),(p.F_Mask,.290),(p.F_Paste,.250)]:
  a=p.PAD(f);a.SetAttribute(p.PAD_ATTRIB_SMD);a.SetShape(p.PAD_SHAPE_CIRCLE);a.SetNumber(ball if layer==p.F_Cu else '')
  a.SetSize(p.VECTOR2I(p.FromMM(diameter),p.FromMM(diameter)));a.SetPosition(p.VECTOR2I(p.FromMM(q['x_mm']),p.FromMM(q['y_mm'])))
  ls=p.LSET();ls.AddLayer(layer);a.SetLayerSet(ls);f.Add(a)
for layer,w,h in [(p.F_Fab,4.2,3.95),(p.F_CrtYd,4.71,4.47)]:
 s=p.PCB_SHAPE();s.SetShape(p.SHAPE_T_RECT);s.SetStart(p.VECTOR2I(p.FromMM(-w/2),p.FromMM(-h/2)));s.SetEnd(p.VECTOR2I(p.FromMM(w/2),p.FromMM(h/2)));s.SetLayer(layer);s.SetWidth(p.FromMM(.05));f.Add(s)
# A1 marker, matching the manufacturer's TOP view, at upper left.
s=p.PCB_SHAPE();s.SetShape(p.SHAPE_T_CIRCLE);s.SetCenter(p.VECTOR2I(p.FromMM(-1.7),p.FromMM(-1.559)));s.SetEnd(p.VECTOR2I(p.FromMM(-1.55),p.FromMM(-1.559)));s.SetLayer(p.F_Fab);s.SetWidth(p.FromMM(.05));f.Add(s)
f.SetLibDescription('ST DS13737 Rev10 B01C WLCSP90 staggered top view;90 numbered225um Cu circles,290um mask,250um paste/100um stencil. Conditional fabrication/assembly, no escape/bypass qualification.')
plug=p.PCB_IO_MGR.PluginFind(p.PCB_IO_MGR.KICAD_SEXP);lib=F/(libname+'.pretty');lib.mkdir(exist_ok=True);plug.FootprintSave(str(lib),f)
for n in sorted(set(v for v in mapping.values() if v)):b.Add(p.NETINFO_ITEM(b,n))
b.Add(f);f.SetPosition(p.VECTOR2I(p.FromMM(100),p.FromMM(100)))
for a in f.Pads():
 if a.GetNumber() and mapping[a.GetNumber()]:a.SetNet(b.FindNet(mapping[a.GetNumber()]))
for start,end in [((96,96),(104,96)),((104,96),(104,104)),((104,104),(96,104)),((96,104),(96,96))]:
 s=p.PCB_SHAPE();s.SetShape(p.SHAPE_T_SEGMENT);s.SetStart(p.VECTOR2I(*(p.FromMM(x) for x in start)));s.SetEnd(p.VECTOR2I(*(p.FromMM(x) for x in end)));s.SetLayer(p.Edge_Cuts);s.SetWidth(p.FromMM(.05));b.Add(s)
path=F/(name+'.kicad_pcb');p.SaveBoard(str(path),b)
base=R/'hardware/v10/research/nrf9151-joint-layout/dtq-full-candidate/rehber-v11-dtq-candidate.kicad_pro'
path.with_suffix('.kicad_pro').write_bytes(base.read_bytes())
path.with_suffix('.kicad_dru').write_text('''(version 1)
# Only package-internal copper pairs. Manufacturer0.4mm pitch -0.225mm land=0.175mm nominal.
# A1nm native grid may round diagonal center distance;1um guard used for this isolated reference.
# This does not qualify the fabricator or relax external tracks, holes or other components.
(rule "WLCSP90 internal copper land pairs"
 (condition "A.Type == 'Pad' && B.Type == 'Pad' && A.memberOfFootprint('U1101') && B.memberOfFootprint('U1101')")
 (constraint clearance (min 0.174mm)))
''')
(F/'fp-lib-table').write_text(f'(fp_lib_table (version 7) (lib (name "{libname}") (type "KiCad") (uri "${{KIPRJMOD}}/{libname}.pretty") (options "") (descr "STsource90ballreference")))\n')

defs=[]
for ball,q in balls.items():
 kind=roles[ball]['direction'] if ball in roles else 'power_out' if ball=='A17' else 'power_in' if mapping[ball] else 'passive'
 defs.append((ball,q['name'],kind))
libid=libname+':STM32U575_WLCSP90_REVIEW';sym=box_symbol(libid,defs)
(F/(libname+'.kicad_sym')).write_text('(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor") '+emit([*sym[:1],sym[1].split(':')[1],*sym[2:]])+')\n')
flagsource=R/'hardware/v02/libraries/power.kicad_sym';flag=next(s for s in children(parse(flagsource.read_text()),'symbol') if s[1]=='PWR_FLAG');flag[1]='power:PWR_FLAG'
(F/'power.kicad_sym').write_bytes(flagsource.read_bytes())
(F/'sym-lib-table').write_text(f'(sym_lib_table (version 7) (lib (name "{libname}") (type "KiCad") (uri "${{KIPRJMOD}}/{libname}.kicad_sym") (options "") (descr "ST pin domain reference")) (lib (name "power") (type "KiCad") (uri "${{KIPRJMOD}}/power.kicad_sym") (options "") (descr "Retained power symbols")))\n')
part=dict(ref='U1101',value='STM32U575OIY6Q / CONDITIONAL',lib=libid,footprint=libname+':'+item,pins=mapping,xy=[127.0,114.3],source='https://www.st.com/resource/en/datasheet/stm32u575oi.pdf')
rootid=ident(name);sid=ident('u575-pin-sheet');parts=[part]
external_power=sorted(set(v for v in mapping.values() if v and v.startswith('HOST_') and v in ['HOST_1V8','HOST_IO2_3V3','HOST_USB_3V3','HOST_VDDA_3V3']))+['GND']
for i,n in enumerate(external_power):parts.append(dict(ref=f'#FLG11{i:02}',lib='power:PWR_FLAG',value='PWR_FLAG',footprint='',pins={'1':n},xy=[254.0,38.1+i*30.48]))
write_sheet(F/'io-plan.kicad_sch',name,rootid,sid,parts,{libid:sym,'power:PWR_FLAG':flag},[
 'PIN/DOMAIN ENGINEERING REFERENCE ONLY:46 allocated pins; no complete power, clocks, reset or peripheral circuits.',
 'VDD11 uses internal LDO in this reference. VDDSMPS/VLXSMPS/VSSSMPS GND. Required core/bypass capacitors absent.',
 'Camera12parts +SCCB3parts reduction is conditional. Motor/control buffers, off-state safety and ARM port unresolved.',
 'Active full238part board and ESP32/Nordic firmware preserved.47x41x9.85mm/60g target unproven.'])
(F/(name+'.kicad_sch')).write_text(f'''(kicad_sch (version 20250114) (generator "eeschema") (uuid {rootid}) (paper "A3")
 (title_block (title "REHBER / CONDITIONAL STM32U575 PIN AND DOMAIN REFERENCE") (rev "v11-study"))
 (lib_symbols)
 (sheet (at 70 70) (size 100 35) (stroke (width 0) (type default)) (fill (color 0 0 0 0)) (uuid {sid})
  (property "Sheetname" "46 pin simultaneous allocation / isolated90ball package" (at 70 68.73 0) (effects (font (size 1.27 1.27)) (justify left bottom)))
  (property "Sheetfile" "io-plan.kicad_sch" (at 70 106.27 0) (effects (font (size 1.27 1.27)) (justify left top)))
  (instances (project "{name}" (path "/{rootid}" (page "2")))))
 (text "ENGINEERING REFERENCE: one chip only; bypass,1.8V supply,clock/reset,escape and complete product not implemented." (at 15 130 0) (effects (font (size 1.1 1.1)) (justify left)))
 (embedded_fonts no))\n''')
def run(args):
 r=subprocess.run(['kicad-cli',*args],capture_output=True,text=True);assert r.returncode==0,(r.stdout,r.stderr)
run(['sch','export','netlist','--format','kicadxml','-o',str(F/'netlist.xml'),str(F/(name+'.kicad_sch'))])
run(['sch','erc','--format','json','-o',str(F/'erc.json'),str(F/(name+'.kicad_sch'))])
run(['pcb','drc','--format','json','-o',str(F/'drc.json'),str(path)])
erc=json.loads((F/'erc.json').read_text());drc=json.loads((F/'drc.json').read_text())
violations=[v for s in erc['sheets'] for v in s['violations']]
# The outside camera/UART/buttons/ADC drivers are intentionally absent from a
# one-chip pin reference. Preserve their actual ERC findings; never fabricate
# driver symbols merely to make an incomplete circuit look ERC-clean.
assert all(v['type'] in ['pin_not_driven','global_label_dangling'] for v in violations),[(v['type'],v['description']) for v in violations]
assert not drc['violations'],drc['violations'][:8]
nt=E.parse(F/'netlist.xml').getroot();nets={n.get('pin'):net.get('name') for net in nt.findall('nets/net') for n in net.findall('node') if n.get('ref')=='U1101' and not net.get('name').startswith('unconnected-')}
assert nets=={k:v for k,v in mapping.items() if v}
native=p.LoadBoard(str(path));chip=next(iter(native.GetFootprints()));pads={a.GetNumber():a for a in chip.Pads() if a.GetNumber()}
assert len(pads)==90 and {k:a.GetNetname() for k,a in pads.items() if a.GetNetname()}==nets
native_dist=min(math.hypot(a.GetPosition().x-z.GetPosition().x,a.GetPosition().y-z.GetPosition().y)/1e6 for i,a in enumerate(pads.values()) for j,z in enumerate(pads.values()) if i<j)
assert abs(native_dist-.4)<.000002
record=dict(status='NATIVE90BALL_PIN_NET_AND_PACKAGE_REFERENCE_PASS',physical_parts=1,numbered_copper_pads=90,separate_mask_pads=90,separate_paste_pads=90,connected_pin_nets=len(nets),unused_NC_pins=90-len(nets),allocated_functional_pins=d['allocated_pins'],ERC_errors=sum(v['severity']=='error' for v in violations),ERC_warnings=sum(v['severity']=='warning' for v in violations),ERC_boundary_findings=len(violations),ERC_complete_circuit=False,DRC=0,unconnected=len(drc['unconnected_items']),
 nearest_actual_native_center_distance_mm=native_dist,nearest_actual_copper_gap_mm=native_dist-.225,package_only_clearance_rule_mm=.174,
 ordinary_clearance_mm=.2,board_reference_size_mm=[8,8],bypass_or_escape_tracks=0,source_sha256={str(z.relative_to(R)):hashlib.sha256(z.read_bytes()).hexdigest() for z in [Path(__file__),O/'pin-domain-check.json',base,flagsource,R/'scripts/common/kicad_sheet_writer.py',R/'scripts/common/kicad_sexpr.py']},
 full_fit_proven=False,full_product_pin_nets_preserved=False,active_hardware_changed=False,active_firmware_changed=False,assembly_qualified=False,goal_complete=False)
(O/'native-reference-check.json').write_text(json.dumps(record,indent=2)+'\n')
print(f'Native90ball, {len(nets)} connected pin-nets, ERC{record["ERC_errors"]}errors/{record["ERC_warnings"]}boundarywarnings, DRC0/{record["unconnected"]}open; one-chip isolated reference only.')
