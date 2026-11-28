import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import os,json,hashlib,xml.etree.ElementTree as E,itertools
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols');os.environ.setdefault('XDG_CONFIG_HOME','/tmp/rehber-health-optics-config');os.environ.setdefault('XDG_CACHE_HOME','/tmp/rehber-health-optics-cache');os.environ.setdefault('XDG_DATA_HOME','/tmp/rehber-health-optics-data')
import pcbnew as p
from shapely.geometry import Polygon,box
from shapely.ops import unary_union
from kicad_sexpr import parse,children,child
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/wrist-vitals/optical-parts';S=O.parent/'supply-capacitors';name='rehber-v20-health-optics';old='rehber-v19-health-supply-caps'
def read(path):
 r=E.parse(path).getroot();return {c.get('ref'):c for c in r.findall('./components/comp')},{(n.get('ref'),n.get('pin')):(n.get('pinfunction'),net.get('name'))for net in r.findall('./nets/net')for n in net.findall('node')}
cs,ns=read(O/'netlist.xml');bc,bn=read(S/'netlist.xml');assert len(cs)==344 and len(bc)==341
for k,v in bn.items():assert ns[k]==v,k
for ref,c in bc.items():assert cs[ref].findtext('value')==c.findtext('value')and cs[ref].findtext('footprint')==c.findtext('footprint')
nd=parse((O/(name+'.kicad_pcb')).read_text());bd=parse((S/(old+'.kicad_pcb')).read_text())
def refs(doc):return {next(v[2]for v in children(f,'property')if v[1]=='Reference'):f for f in children(doc,'footprint')}
a,z=refs(nd),refs(bd);assert len(a)==343 and len(z)==340
for ref,f in z.items():assert a[ref]==f,ref
for kind in ['segment','via','zone','gr_line','gr_arc']:assert children(nd,kind)==children(bd,kind)
assert (O/(name+'.kicad_dru')).read_bytes()==(S/(old+'.kicad_dru')).read_bytes()
expected_led={'1':('K_IR_940','LED2_K'),'2':('A_COMMON','PPG_VLED'),'3':('K_GREEN_530','LED1_K'),'4':('K_RED_655','LED3_K'),'5':('A_COMMON','PPG_VLED')}
for pin,v in expected_led.items():assert ns['D1551',pin]==v
assert ns['D1551','6'][0]=='NC'and ns['D1551','6'][1].startswith('unconnected-')
b=p.LoadBoard(str(O/(name+'.kicad_pcb')));fs={f.GetReference():f for f in b.GetFootprints()}
def polygon(q,layer):
 ps=q.GetEffectivePolygon(layer);assert ps.OutlineCount()==1;line=ps.COutline(0);return Polygon([(p.ToMM(line.CPoint(i).x),p.ToMM(line.CPoint(i).y))for i in range(line.PointCount())])
for i,ref in enumerate(['D1551','D1552','D1553']):
 f=fs[ref];assert(f.GetPosition().x,f.GetPosition().y)==(p.FromMM(286),p.FromMM(145+8*i))
 for q in f.Pads():
  if q.GetNumber():assert q.GetNetname().replace('{slash}','/')==ns[ref,q.GetNumber()][1]
  else:assert q.GetNetCode()==0
for ref,net in [('D1552','PD1_K'),('D1553','PD2_K')]:
 f=fs[ref];pads={q.GetNumber():q for q in f.Pads()};assert len(pads)==8
 coords={'1':(-2,1.19),'2':(-.69,1.19),'3':(.69,1.19),'4':(2,1.19),'5':(2,-1.19),'6':(.69,-1.19),'7':(-.69,-1.19),'8':(-2,-1.19)}
 for pin,(x,y)in coords.items():
  q=pads[pin];delta=q.GetPosition()-f.GetPosition();assert(delta.x,delta.y)==(p.FromMM(x),p.FromMM(y))
  assert q.GetSize().x==p.FromMM(.54)and q.GetSize().y==p.FromMM(.55);assert set(q.GetLayerSet().Seq())=={p.F_Cu,p.F_Mask,p.F_Paste}
  assert ns[ref,pin]==('A','GND')if pin=='5'else ns[ref,pin]==('K',net)
f=fs['D1551'];cu={q.GetNumber():q for q in f.Pads()if q.GetNumber()};masks=[q for q in f.Pads()if not q.GetNumber()and q.GetLayerSet().Contains(p.F_Mask)];pastes=[q for q in f.Pads()if not q.GetNumber()and q.GetLayerSet().Contains(p.F_Paste)];assert len(cu)==6 and len(masks)==6 and len(pastes)==6
mask=unary_union([polygon(q,p.F_Mask)for q in masks]);assert abs(mask.area-6*.16)<1e-8
origin=f.GetPosition();ox,oy=p.ToMM(origin.x),p.ToMM(origin.y);original_common_window=box(ox-.85,oy-.775,ox+.85,oy+.775)
for q in cu.values():assert polygon(q,p.F_Cu).intersection(mask).symmetric_difference(polygon(q,p.F_Cu).intersection(original_common_window)).area<1e-8
maskgap=min(polygon(x,p.F_Mask).distance(polygon(y,p.F_Mask))for x,y in itertools.combinations(masks,2));assert maskgap>.24999
locations={'5':(-.65,-.575),'3':(0,-.575),'1':(.65,-.575),'6':(-.65,.575),'4':(0,.575),'2':(.65,.575)}
for pin,(x,y)in locations.items():
 q=cu[pin];assert set(q.GetLayerSet().Seq())=={p.F_Cu}
 paste=next(v for v in pastes if(v.GetPosition().x-f.GetPosition().x,v.GetPosition().y-f.GetPosition().y)==(p.FromMM(x),p.FromMM(y)))
 assert(paste.GetSize().x,paste.GetSize().y)==(p.FromMM(.3),p.FromMM(.3))
 exposed=polygon(q,p.F_Cu).intersection(mask);assert abs(exposed.area-.16)<1e-8
 assert exposed.covers(polygon(paste,p.F_Paste))
 assert abs(polygon(paste,p.F_Paste).area/exposed.area-.5625)<1e-8
clearance=min(polygon(x,p.F_Cu).distance(polygon(y,p.F_Cu))for x,y in itertools.combinations(cu.values(),2));assert clearance>.24999
missing=sorted(set(cs)-set(fs));assert missing==['Y1501']
files=[Path(__file__),R/'scripts/hardware/build_wrist_vitals_optical_parts.py',O/'netlist.xml',O/(name+'.kicad_pcb'),O/(name+'.kicad_dru'),*O.glob('*.kicad_sch'),*list((O/'RehberVitalsOptics.pretty').glob('*.kicad_mod'))]
out=dict(status='PASS_NATIVE_REAL_OPTICAL_CANDIDATES',schematic_refs=344,PCB_footprints=343,old340_full_footprint_ASTs_preserved=True,all_old_pin_function_nets_values_and_FPID_preserved=True,tracks_vias_zones_edges_rules_preserved=True,new_numbered_lands=22,LED_default_channel_mapping='LED1=green530/LED2=IR940/LED3=red655',LED_common_anodes_pins=[2,5],LED_pin6_NC=True,LED_Cu_min_gap_mm=clearance,LED_six_exposed_pad_areas_mm2=.16,LED_project_six_mask_apertures_instead_of_source_common_window=True,LED_all_exposedCu_equal_original_common_window=True,LED_mask_min_web_mm=maskgap,LED_six_paste_areas_mm2=.09,LED_Cu_envelope_project_interpretation_needs_assembly_review=True,PD_pin5_anode_other7pins_cathode=True,PD_PCB_Cu_lands=16,missing_footprints=missing,new_parts_staged_x_mm=286,IMU_not_yet_bound=True,crystal_SKU_unselected=True,physical_test=False,current_limits_thermal_exposure_optical_geometry_algorithm_calibration_fullfit_mass_runtime_qualified=False,goal_complete=False,sha256={str(f.relative_to(R)):hashlib.sha256(f.read_bytes()).hexdigest()for f in files});(O/'native-check.json').write_text(json.dumps(out,indent=2)+'\n');print('PASS343PCB/344refs;22newlands;LEDchannelmapping/commonanodes;PD16pads;prior340unchanged;crystalfootprintmissing.')
