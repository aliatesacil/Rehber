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
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/wrist-vitals/capacitor-footprints';S=O.parent/'resistor-footprints';name='rehber-v18-health-caps';old='rehber-v17-health-resistors'
def nets(path):
 r=E.parse(path).getroot();return {c.get('ref'):c for c in r.findall('./components/comp')},{(n.get('ref'),n.get('pin')):(n.get('pinfunction'),net.get('name'))for net in r.findall('./nets/net')for n in net.findall('node')}
cs,ns=nets(O/'netlist.xml');before,bn=nets(S/'netlist.xml');assert len(cs)==len(before)==341 and ns==bn
for ref,c in before.items():assert cs[ref].findtext('value')==c.findtext('value')
new=parse((O/(name+'.kicad_pcb')).read_text());oldpcb=parse((S/(old+'.kicad_pcb')).read_text())
def refs(doc):return {next(v[2]for v in children(f,'property')if v[1]=='Reference'):f for f in children(doc,'footprint')}
a,z=refs(new),refs(oldpcb);assert len(a)==331 and len(z)==322
for ref,obj in z.items():assert a[ref]==obj,ref
for kind in ['segment','via','zone','gr_line','gr_arc']:assert children(new,kind)==children(oldpcb,kind)
assert (O/(name+'.kicad_dru')).read_bytes()==(S/'rehber-v17-health-resistors.kicad_dru').read_bytes()
# Independent expected part fixture and established TDK candidate land geometry.
mpns={r:'C0603X5R1A104K030BC'for r in ['C1501','C1503','C1514','C1515','C1516','C1517','C1518','C1519','C1523']}
b=p.LoadBoard(str(O/(name+'.kicad_pcb')));fs={f.GetReference():f for f in b.GetFootprints()}
for i,(ref,mpn)in enumerate(mpns.items()):
 fields={v.get('name'):v.text for v in cs[ref].findall('./fields/field')};assert fields['MPN']==mpn and fields['Tolerance']=='10%' and fields['RatedVoltage']=='10VDC' and fields['Dielectric']=='X5R'
 f=fs[ref];assert f.GetPosition().x==p.FromMM(274)and f.GetPosition().y==p.FromMM(150+2*i)
 pads={q.GetNumber():q for q in f.Pads()};assert set(pads)=={'1','2'}
 for pin,x in [('1',-.275),('2',.275)]:
  q=pads[pin];delta=q.GetPosition()-f.GetPosition();assert(delta.x,delta.y)==(p.FromMM(x),0)
  assert q.GetShape()==p.PAD_SHAPE_RECT and(q.GetSize().x,q.GetSize().y)==(p.FromMM(.25),p.FromMM(.30))
  assert set(q.GetLayerSet().Seq())=={p.F_Cu,p.F_Mask,p.F_Paste}
  assert q.GetLocalSolderMaskMargin()==p.FromMM(.025)and q.GetSolderPasteMargin(p.F_Cu).x==q.GetSolderPasteMargin(p.F_Cu).y==0
  assert q.GetNetname()==ns[ref,pin][1]
 gap=p.ToMM(pads['2'].GetPosition().x-pads['1'].GetPosition().x-pads['1'].GetSize().x);assert abs(gap-.30)<1e-8
missing=sorted(set(cs)-set(fs));assert len(missing)==10 and len([x for x in missing if x.startswith('C')])==9 and missing[-1]=='Y1501'
files=[Path(__file__),R/'scripts/hardware/build_wrist_vitals_cap_pcb.py',O/'netlist.xml',O/(name+'.kicad_pcb'),O/(name+'.kicad_dru'),O/'parts.json',*O.glob('*.kicad_sch'),O/'project-libraries/RehberCompact.pretty/TDK_C0603_0201_REVIEW.kicad_mod']
out=dict(status='PASS_NATIVE_CAPACITOR_GEOMETRY_AND_MAPPING',schematic_refs=341,PCB_footprints=331,prior322_full_footprint_ASTs_preserved=True,all_pin_function_net_pairs_and_values_preserved=True,tracks_vias_zones_edges_and_rules_preserved=True,new_numbered_lands=18,new_100nF_capacitors=list(mpns),new_capacitor_staging_x_mm=274,pad_size_mm=[.25,.30],pad_Cu_gap_mm=.30,mask_radial_margin_project_choice_mm=.025,paste_1_to_1_provisional=True,body_max_mm=[.63,.33,.33],effective_capacitance_assembly_and_actual_mass_unqualified=True,missing_footprints=missing,physical_test=False,complete_placement_routing_bodyfit_mass_runtime_and_health_measurement=False,goal_complete=False,sha256={str(f.relative_to(R)):hashlib.sha256(f.read_bytes()).hexdigest()for f in files});(O/'native-check.json').write_text(json.dumps(out,indent=2)+'\n');print('PASS331PCB/341refs;all322prior footprints exact;allpinfunctionnets/values preserved;9MPNs/18lands;10missing.')
