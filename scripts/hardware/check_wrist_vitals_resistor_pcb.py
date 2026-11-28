import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import os,json,xml.etree.ElementTree as E,hashlib
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols');os.environ.setdefault('XDG_CONFIG_HOME','/tmp/rehber-health-resistor-config');os.environ.setdefault('XDG_CACHE_HOME','/tmp/rehber-health-resistor-cache');os.environ.setdefault('XDG_DATA_HOME','/tmp/rehber-health-resistor-data')
from kicad_sexpr import parse,children,child
import pcbnew as p
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/wrist-vitals/resistor-footprints';S=O.parent/'sensor-footprints';name='rehber-v17-health-resistors';old='rehber-v16-health-sensors'
def nets(path):
 r=E.parse(path).getroot();return {c.get('ref'):c for c in r.findall('./components/comp')},{(n.get('ref'),n.get('pin')):(n.get('pinfunction'),net.get('name'))for net in r.findall('./nets/net')for n in net.findall('node')}
cs,ns=nets(O/'netlist.xml');before,bn=nets(S/'netlist.xml');assert len(cs)==len(before)==341 and ns==bn
for ref,c in before.items():assert cs[ref].findtext('value')==c.findtext('value')
new=parse((O/(name+'.kicad_pcb')).read_text());oldpcb=parse((S/(old+'.kicad_pcb')).read_text())
def refs(doc):return {next(v[2]for v in children(f,'property')if v[1]=='Reference'):f for f in children(doc,'footprint')}
a,z=refs(new),refs(oldpcb);assert len(a)==322 and len(z)==317
for ref,obj in z.items():assert a[ref]==obj,ref
for kind in ['segment','via','zone','gr_line','gr_arc']:assert children(new,kind)==children(oldpcb,kind)
assert (O/(name+'.kicad_dru')).read_bytes()==(S/'rehber-v16-health-sensors.kicad_dru').read_bytes()
# Independent numeric fixture: Vishay source p2 a=.28,b=.43,l=.23,centers=(l+a)/2.
mpns={'R1501':'CRCW020110K0FKED','R1511':'CRCW0201100RFKED','R1512':'CRCW0201100KFKED','R1513':'CRCW0201100KFKED','R1514':'CRCW0201100KFKED'}
b=p.LoadBoard(str(O/(name+'.kicad_pcb')));fs={f.GetReference():f for f in b.GetFootprints()}
for i,(ref,mpn)in enumerate(mpns.items()):
 fields={v.get('name'):v.text for v in cs[ref].findall('./fields/field')};assert fields['MPN']==mpn and fields['Tolerance']=='1%' and fields['TCR']=='100ppm/K'
 f=fs[ref];assert f.GetPosition().x==p.FromMM(268)and f.GetPosition().y==p.FromMM(150+3*i)
 pads={q.GetNumber():q for q in f.Pads()};assert set(pads)=={'1','2'}
 for pin,x in [('1',-.255),('2',.255)]:
  q=pads[pin];delta=q.GetPosition()-f.GetPosition();assert(delta.x,delta.y)==(p.FromMM(x),0)
  assert q.GetShape()==p.PAD_SHAPE_RECT and(q.GetSize().x,q.GetSize().y)==(p.FromMM(.28),p.FromMM(.43))
  assert set(q.GetLayerSet().Seq())=={p.F_Cu,p.F_Mask,p.F_Paste}
  assert q.GetLocalSolderMaskMargin()==p.FromMM(.025)and q.GetLocalSolderPasteMargin()==0
  assert q.GetNetname()==ns[ref,pin][1]
 gap=p.ToMM(pads['2'].GetPosition().x-pads['1'].GetPosition().x-pads['1'].GetSize().x);assert abs(gap-.23)<1e-8
missing=sorted(set(cs)-set(fs));assert len(missing)==19 and len([x for x in missing if x.startswith('C')])==18 and missing[-1]=='Y1501'
files=[Path(__file__),R/'scripts/hardware/build_wrist_vitals_resistor_pcb.py',O/'netlist.xml',O/(name+'.kicad_pcb'),O/(name+'.kicad_dru'),O/'parts.json',*O.glob('*.kicad_sch'),O/'RehberVitalsResistor.pretty/Vishay_CRCW0201.kicad_mod']
out=dict(status='PASS_NATIVE_RESISTOR_GEOMETRY_AND_MAPPING',schematic_refs=341,PCB_footprints=322,prior317_full_footprint_ASTs_preserved=True,all_pin_function_net_pairs_and_values_preserved=True,tracks_vias_zones_edges_and_rules_preserved=True,new_numbered_lands=10,new_resistors=list(mpns),new_resistor_staging_x_mm=268,pad_size_mm=[.28,.43],pad_Cu_gap_mm=.23,mask_radial_margin_project_choice_mm=.025,paste_1_to_1_provisional=True,body_max_mm=[.63,.33,.26],five_resistors_typical_vendor_mass_mg=.85,not_measured_mass=True,missing_footprints=missing,physical_test=False,complete_placement_routing_bodyfit_mass_runtime_and_health_measurement=False,goal_complete=False,sha256={str(f.relative_to(R)):hashlib.sha256(f.read_bytes()).hexdigest()for f in files});(O/'native-check.json').write_text(json.dumps(out,indent=2)+'\n');print('PASS322PCB/341refs;all317prior footprints exact;allpinfunctionnets/values preserved;5MPNs/10lands;19missing.')
