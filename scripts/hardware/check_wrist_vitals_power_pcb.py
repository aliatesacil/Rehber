import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import os,json,hashlib,xml.etree.ElementTree as E,itertools,re,math
os.environ.setdefault('XDG_CONFIG_HOME','/tmp/rehber-health-power-config');os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
import pcbnew as p
from shapely.geometry import Polygon
from kicad_sexpr import parse,children
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/wrist-vitals/compact-interfaces';O=R/'hardware/v10/research/wrist-vitals/power-footprints';old='rehber-v14-health-compact';name='rehber-v15-health-power'
def xml(path):
 r=E.parse(path).getroot();nodes={};functions={}
 for net in r.findall('./nets/net'):
  for n in net.findall('node'):nodes[n.get('ref'),n.get('pin')]=net.get('name');functions[n.get('ref'),n.get('pin')]=n.get('pinfunction')
 return {c.get('ref'):c for c in r.findall('./components/comp')},nodes,functions
base,oldnets,oldfun=xml(S/'netlist.xml');cs,nets,fun=xml(O/'netlist.xml');assert nets==oldnets and fun==oldfun and len(cs)==341
for ref,c in cs.items():
 if ref not in ['U1505','U1506','U1507']:assert c.findtext('value')==base[ref].findtext('value') and c.findtext('footprint')==base[ref].findtext('footprint')
assert cs['U1505'].findtext('value')=='SN74LVC1G07DPWR'
b=p.LoadBoard(str(O/(name+'.kicad_pcb')));before=p.LoadBoard(str(S/(old+'.kicad_pcb')));fs={f.GetReference():f for f in b.GetFootprints()};bs={f.GetReference():f for f in before.GetFootprints()};assert len(fs)==315 and len(bs)==312
pt=lambda v:(v.x,v.y)
def physical(f):return (pt(f.GetPosition()),f.GetOrientationDegrees(),f.GetLayer(),f.GetValue(),f.GetFPID().GetUniStringLibId(),f.GetPath().AsString(),f.GetAttributes(),sorted((x.GetNumber(),pt(x.GetPosition()),pt(x.GetSize()),pt(x.GetDrillSize()),x.GetShape(),x.GetNetname(),tuple(x.GetLayerSet().Seq()))for x in f.Pads()))
for ref,f in bs.items():assert physical(fs[ref])==physical(f),ref
assert children(parse((O/(name+'.kicad_pcb')).read_text()),'zone')==children(parse((S/(old+'.kicad_pcb')).read_text()),'zone')
def tracks(board):return sorted((t.GetClass(),pt(t.GetStart()),pt(t.GetEnd()),t.GetWidth(t.GetLayer())if isinstance(t,p.PCB_VIA)else t.GetWidth(),t.GetDrillValue()if isinstance(t,p.PCB_VIA)else 0,t.GetLayer(),t.GetNetname())for t in board.GetTracks())
assert tracks(b)==tracks(before)
for ref in ['U1505','U1506','U1507']:
 f=fs[ref];pads=[x for x in f.Pads()if x.GetNumber()];assert len(pads)==(4 if ref=='U1507'else 5)
 for pad in pads:assert pad.GetNetname().replace('{slash}','/')==nets[ref,pad.GetNumber()]
 assert f.GetPosition().x==p.FromMM(256)
 for pad in f.Pads():
  if not pad.GetNumber():assert pad.GetNetCode()==0
# GetEffectivePolygon returns real KiCad world coordinates, independent of source generator.
def poly(pad,layer):
 ps=pad.GetEffectivePolygon(layer);assert ps.OutlineCount()==1
 line=ps.COutline(0);return Polygon([(p.ToMM(line.CPoint(i).x),p.ToMM(line.CPoint(i).y))for i in range(line.PointCount())])
f=fs['U1505'];cu={q.GetNumber():q for q in f.Pads()if q.GetNumber()};masks=[q for q in f.Pads()if not q.GetNumber()and q.GetLayerSet().Contains(p.F_Mask)];pastes=[q for q in f.Pads()if not q.GetNumber()and q.GetLayerSet().Contains(p.F_Paste)];assert len(masks)==len(pastes)==5
expected={'1':(-.39,-.24),'2':(-.39,.24),'3':(0,0),'4':(.39,.24),'5':(.39,-.24)}
for pin,q in cu.items():
 assert pt(q.GetPosition()-f.GetPosition())==tuple(p.FromMM(v)for v in expected[pin]);assert set(q.GetLayerSet().Seq())=={p.F_Cu}
for pin in ['1','2','4','5']:
 q=cu[pin];mask=next(x for x in masks if pt(x.GetPosition())==pt(q.GetPosition()));paste=next(x for x in pastes if pt(x.GetPosition())==pt(q.GetPosition()))
 bounds=poly(mask,p.F_Mask).bounds;assert abs(bounds[2]-bounds[0]-.42)<.000003 and abs(bounds[3]-bounds[1]-.22)<.000003
 assert poly(mask,p.F_Mask).symmetric_difference(poly(paste,p.F_Paste)).area<1e-10
 assert poly(q,p.F_Cu).covers(poly(mask,p.F_Mask))
assert cu['3'].GetOrientationDegrees()==45 and pt(cu['3'].GetSize())==(p.FromMM(.35),p.FromMM(.35))
groundMask=next(x for x in masks if pt(x.GetPosition())==pt(f.GetPosition()));groundPaste=next(x for x in pastes if pt(x.GetPosition())==pt(f.GetPosition()))
assert pt(groundMask.GetSize())==(p.FromMM(.25),p.FromMM(.25));assert pt(groundPaste.GetSize())==(p.FromMM(.24),p.FromMM(.24))
assert nets['U1505','3']=='GND' and not list(q for q in f.Pads()if q.GetAttribute()!=p.PAD_ATTRIB_SMD)
clearance=min(poly(a,p.F_Cu).distance(poly(z,p.F_Cu))for a,z in itertools.combinations(cu.values(),2));assert clearance>=.1,clearance
ratio=poly(groundPaste,p.F_Paste).area/poly(groundMask,p.F_Mask).area;assert .91<ratio<.93
# Same exact DQN source footprint as existing U701, including all copper/mask/paste shapes.
for file in ['TI_DQN0004A_TPS7A20.kicad_mod']:
 assert (O/'project-libraries/RehberCamera.pretty'/file).read_bytes()==(S/'project-libraries/RehberCamera.pretty'/file).read_bytes()
f=fs['U1506'];assert nets['U1506','1']=='PPG_1V8' and nets['U1506','4']=='MCU_3V3' and nets['U1506','2']==nets['U1506','5']=='GND'
f=fs['U1507'];cu7={x.GetNumber():x for x in f.Pads()if x.GetNumber()};assert set(cu7)=={'A1','A2','B1','B2'}
for pin,(x,y)in {'A1':(-.2,-.2),'A2':(.2,-.2),'B1':(-.2,.2),'B2':(.2,.2)}.items():
 q=cu7[pin];assert pt(q.GetPosition()-f.GetPosition())==(p.FromMM(x),p.FromMM(y));assert pt(q.GetSize())==(p.FromMM(.23),p.FromMM(.23));assert q.GetLocalSolderMaskMargin()==p.FromMM(.03)
assert len([x for x in f.Pads()if not x.GetNumber()])==4
for q in f.Pads():
 if not q.GetNumber():assert set(q.GetLayerSet().Seq())=={p.F_Paste}and pt(q.GetSize())==(p.FromMM(.25),p.FromMM(.25))and q.GetRoundRectCornerRadius()==p.FromMM(.05)
fw=R/'firmware/stm32u575/RehberU575VitalsPins/BoardPins.h';bindings=re.findall(r'static const RehberPin (\w+) = \{GPIO([A-Z]),GPIO_PIN_(\d+),(\d+)\}; /\* ([A-Z]\d+)',fw.read_text());assert len(bindings)==56
for role,port,bit,af,ball in bindings:assert fun['U201',ball]=='P'+port+bit and next(x for x in fs['U201'].Pads()if x.GetNumber()==ball).GetNetname()==nets['U201',ball]
missing=sorted(set(cs)-set(fs));assert len(missing)==26
oldrules=(S/(old+'.kicad_dru')).read_text();newrules=(O/(name+'.kicad_dru')).read_text();assert newrules.startswith(oldrules)
files=[Path(__file__),R/'scripts/hardware/build_wrist_vitals_power_lands.py',R/'scripts/hardware/build_wrist_vitals_power_pcb.py',S/'netlist.xml',S/(old+'.kicad_pcb'),O/'netlist.xml',O/(name+'.kicad_pcb'),O/(name+'.kicad_dru'),O/'source-review.json',O/'land-geometry.json',fw,*O.glob('*.kicad_sch'),*list((O/'RehberVitalsPower.pretty').glob('*.kicad_mod'))]
out=dict(status='PASS_POWER_FOOTPRINTS_NATIVE_GEOMETRY_AND_MAPPING',schematic_refs=341,PCB_footprints=315,prior_312_footprints_pads_nets_positions_preserved=True,tracks_and_zones_preserved=True,all_schematic_pin_function_net_pairs_preserved=True,new_numbered_lands=14,DPW_Cu_lands=5,DPW_mask_apertures=5,DPW_paste_apertures=5,DPW_central_GND_pin3=True,DPW_min_native_Cu_clearance_mm=clearance,DPW_native_ground_paste_mask_area_ratio=ratio,DPW_via_not_added=True,DQN_exact_existing_part_land_pattern_reused=True,YFP_four_Cu_and_four_paste_apertures_checked=True,firmware_GPIO_pin_pad_matches=56,missing_health_footprints=missing,new_ICs_staged_x_mm=256,old_rules_prefix_preserved=True,new_package_only_conditional_pad_clearances_mm={'U1505':.1,'U1506':.1,'U1507':.15},global_and_track_clearances_not_changed=True,DPW_pin_and_drawing_local_PDF_visual_review=True,DQN_and_YFP_local_PDF_visual_review_pending=True,fabricator_assembly_escape_noise_thermal_and_fullfit_qualified=False,mass_and_runtime_not_measured=True,physical_test=False,goal_complete=False,source_sha256={str(x.relative_to(R)):hashlib.sha256(x.read_bytes()).hexdigest()for x in files})
(O/'native-check.json').write_text(json.dumps(out,indent=2)+'\n');print('PASS:315PCB footprints;14newnamedlands;DPW Cu minimum',clearance,'mm;26health footprints still missing.')
