import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native semantic pin remap, footprint geometry and preservation audit."""
from pathlib import Path
import os,json,hashlib,xml.etree.ElementTree as E
os.environ.setdefault('XDG_CONFIG_HOME','/tmp/rehber-health-compact-config')
import pcbnew as p
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/wrist-vitals/main-schematic';O=R/'hardware/v10/research/wrist-vitals/compact-interfaces';B=R/'hardware/v10/research/servo-camera-circuit/full-candidate';name='rehber-v14-health-compact'
def xml(path):
 r=E.parse(path).getroot();cs={c.get('ref'):c for c in r.findall('./components/comp')};nodes={};functions={}
 for net in r.findall('./nets/net'):
  for node in net.findall('node'):
   key=(node.get('ref'),node.get('pin'));assert key not in nodes;nodes[key]=net.get('name');functions[key]=node.get('pinfunction')
 return r,cs,nodes,functions
old,oc,on,of=xml(S/'netlist.xml');r,cs,nodes,functions=xml(O/'netlist.xml');remap={'1':'A1','2':'B1','3':'C1','4':'D1','5':'D2','6':'C2','7':'B2','8':'A2'}
assert len(cs)==len(oc)==341 and set(cs)==set(oc)
for key,net in on.items():
 ref,pin=key;new=(ref,remap[pin])if ref in ['U1503','U1504']else key
 assert functions[new]==of[key],(key,new)
 assert nodes[new]==net or (net.startswith('unconnected-')and nodes[new].startswith('unconnected-')),(key,new,net,nodes.get(new))
for ref,c in cs.items():
 if ref not in ['U1503','U1504']:
  assert c.findtext('value')==oc[ref].findtext('value')
  if ref not in ['C501','C502','C718','C719']:assert c.findtext('footprint')==oc[ref].findtext('footprint')
assert cs['U1503'].findtext('value')=='TCA9406YZPR' and cs['U1504'].findtext('value')=='TXS0102YZPR'
expected={'U1503':{'A1':'PWR_SDA','A2':'PWR_SCL','B1':'GND','B2':'MCU_3V3','C1':'PPG_1V8','C2':'VITALS_IO_ENABLE_3V3','D1':'HUB_SDA_1V8','D2':'HUB_SCL_1V8'},'U1504':{'A1':'VITALS_MFIO_3V3','A2':None,'B1':'GND','B2':'MCU_3V3','C1':'PPG_1V8','C2':'VITALS_IO_ENABLE_3V3','D1':'HUB_MFIO_1V8','D2':None}}
for ref,pins in expected.items():
 for pin,net in pins.items():assert nodes[ref,pin]==net if net is not None else nodes[ref,pin].startswith('unconnected-')
b=p.LoadBoard(str(O/(name+'.kicad_pcb')));base=p.LoadBoard(str(B/'rehber-v12-servo.kicad_pcb'));fs={f.GetReference():f for f in b.GetFootprints()};bf={f.GetReference():f for f in base.GetFootprints()};assert len(fs)==312 and len(bf)==310
pt=lambda v:(v.x,v.y)
def physical(f):return (pt(f.GetPosition()),f.GetOrientationDegrees(),f.GetLayer(),f.GetValue(),f.GetPath().AsString(),sorted((q.GetNumber(),pt(q.GetPosition()),pt(q.GetSize()),pt(q.GetDrillSize()),q.GetShape(),tuple(q.GetLayerSet().Seq()))for q in f.Pads()))
for ref,f in bf.items():
 assert physical(fs[ref])==physical(f),ref
 if ref=='U909':assert fs[ref].GetFPID().GetUniStringLibId()==cs[ref].findtext('footprint')
 else:assert fs[ref].GetFPID().GetUniStringLibId()==f.GetFPID().GetUniStringLibId()
 if ref in ['C501','C502','C718','C719']:assert cs[ref].findtext('footprint')==fs[ref].GetFPID().GetUniStringLibId()
 for pad in f.Pads():
  number=pad.GetNumber();new=next(q for q in fs[ref].Pads()if q.GetNumber()==number)
  if ref=='U201'and number in ['H8','J9','K8','J7','C15']:assert new.GetNetname().replace('{slash}','/')==nodes[ref,number]
  elif (ref,number)in nodes and nodes[ref,number].startswith('unconnected-'):assert new.GetNetname().replace('{slash}','/')==nodes[ref,number]
  else:assert new.GetNetname()==pad.GetNetname(),(ref,number)
def tracks(board):return sorted((str(t.GetClass()),pt(t.GetStart()),pt(t.GetEnd()),t.GetWidth(t.GetLayer())if isinstance(t,p.PCB_VIA)else t.GetWidth(),t.GetDrillValue()if isinstance(t,p.PCB_VIA)else 0,t.GetLayer(),t.GetNetname())for t in board.GetTracks())
assert tracks(b)==tracks(base)
from kicad_sexpr import parse,children
assert children(parse((O/(name+'.kicad_pcb')).read_text()),'zone')==children(parse((B/'rehber-v12-servo.kicad_pcb').read_text()),'zone')
# Drawing UUIDs and bounds preserve outline and mechanical/rule annotations.
def drawings(board):return {x.m_Uuid.AsString():(x.GetClass(),x.GetBoundingBox().GetX(),x.GetBoundingBox().GetY(),x.GetBoundingBox().GetWidth(),x.GetBoundingBox().GetHeight())for x in board.GetDrawings()}
for uid,shape in drawings(base).items():assert drawings(b)[uid]==shape
positions={row+str(col):(p.FromMM(-.25 if col==1 else .25),p.FromMM(-.75+i*.5))for i,row in enumerate('ABCD')for col in [1,2]}
for ref,pins in expected.items():
 f=fs[ref];cu=[q for q in f.Pads()if q.GetNumber()];paste=[q for q in f.Pads()if not q.GetNumber()];assert len(cu)==len(paste)==8
 for q in cu:
  pin=q.GetNumber();xy=positions[pin];assert pt(q.GetPosition()-f.GetPosition())==xy
  assert pt(q.GetSize())==(p.FromMM(.23),p.FromMM(.23)) and q.GetShape()==p.PAD_SHAPE_CIRCLE
  assert set(q.GetLayerSet().Seq())=={p.F_Cu,p.F_Mask}and q.GetLocalSolderMaskMargin()==p.FromMM(.04)
  assert q.GetNetname()==pins[pin]if pins[pin]is not None else q.GetNetname()==nodes[ref,pin]
 for q in paste:
  assert pt(q.GetPosition()-f.GetPosition())in positions.values()
  assert pt(q.GetSize())==(p.FromMM(.25),p.FromMM(.25))and set(q.GetLayerSet().Seq())=={p.F_Paste}
  assert q.GetRoundRectCornerRadius()==p.FromMM(.05)and q.GetNetCode()==0
 # All new schematic paths include main root UUID, hierarchy, and symbol UUID.
 from kicad_sexpr import parse,child
 mainid=child(parse((O/(name+'.kicad_sch')).read_text()),'uuid')[1]
 path='/'+mainid+cs[ref].find('sheetpath').get('tstamps')+cs[ref].findtext('tstamps')
 assert f.GetPath().AsString()==path
 assert f.GetPosition().x==p.FromMM(250),'New interfaces must remain visibly staged, not pretend to fit body'
# The current56 GPIO firmware assignments also match the new physical U201 pad nets.
import re
fw=R/'firmware/stm32u575/RehberU575VitalsPins/BoardPins.h'
bindings=re.findall(r'static const RehberPin (\w+) = \{GPIO([A-Z]),GPIO_PIN_(\d+),(\d+)\}; /\* ([A-Z]\d+)',fw.read_text());assert len(bindings)==56
for role,port,bit,af,ball in bindings:
 assert functions['U201',ball]=='P'+port+bit
 pad=next(q for q in fs['U201'].Pads()if q.GetNumber()==ball);assert pad.GetNetname()==nodes['U201',ball]
missing=sorted(set(cs)-set(fs));assert len(missing)==29 and all(not cs[ref].findtext('footprint')for ref in missing)
assert (O/(name+'.kicad_dru')).read_bytes()==(B/'rehber-v12-servo.kicad_dru').read_bytes()
files=[fw,O/(name+'.kicad_dru'),O/'pcb-synchronization.json',Path(__file__),R/'scripts/hardware/build_wrist_vitals_compact.py',S/'netlist.xml',B/'rehber-v12-servo.kicad_pcb',O/'netlist.xml',O/(name+'.kicad_pcb'),O/'compact-package-contract.json',O/'project-libraries/RehberSccb.pretty/TI_YZP0008_TCA9406.kicad_mod',*O.glob('*.kicad_sch')]
report=dict(status='PASS_COMPACT_PAIR_NATIVE_MAPPING_GEOMETRY_AND_PRESERVATION',schematic_references=341,PCB_footprints=312,firmware_GPIO_pin_pad_net_matches=56,previous_310_footprint_geometry_and_values_preserved=True,old_tracks_preserved=True,legacy_footprint_ID_metadata_synchronized=True,old_zone_definitions_and_drawing_bounds_preserved=True,five_U201_health_pad_nets_updated=True,isolated_NC_pad_names_and_BOM_attributes_synchronized=True,old_DRC_rules_unchanged=True,remapped_interface_terminals=16,numbered_copper_lands_checked=16,separate_unnumbered_paste_apertures_checked=16,paste_apertures_never_carry_nets=True,all_prior_schematic_function_to_net_pairs_preserved=True,new_interfaces_staged_x_mm=250,missing_health_PCB_references=missing,courtyard_comparison_mm2={'DCU_reference_centerline_bbox_each':4.56*2.5,'YZP_candidate_centerline_bbox_each':1.5*2.5,'pair_difference':2*(4.56*2.5-1.5*2.5),'not_whole_board_space_gain':True},package_height_max_mm=.5,upper_049mm_component_allowance_not_met=True,manufacturer_source_visual_crosscheck_pending=True,assembly_route_noise_loading_and_fullfit_not_qualified=True,mass_and_runtime_not_measured=True,physical_test=False,goal_complete=False,source_sha256={str(f.relative_to(R)):hashlib.sha256(f.read_bytes()).hexdigest()for f in files})
(O/'native-check.json').write_text(json.dumps(report,indent=2)+'\n');print('PASS:341schematic refs;312PCBfootprints;16remappedterminals+16copper+16paste lands;29healthfootprints missing;fullfitnotproved.')
