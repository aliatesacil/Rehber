import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import os,json,hashlib,xml.etree.ElementTree as E
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols');os.environ.setdefault('XDG_CONFIG_HOME','/tmp/rehber-health-supplycaps-config');os.environ.setdefault('XDG_CACHE_HOME','/tmp/rehber-health-supplycaps-cache');os.environ.setdefault('XDG_DATA_HOME','/tmp/rehber-health-supplycaps-data')
from kicad_sexpr import parse,children,child
import pcbnew as p
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/wrist-vitals/supply-capacitors';S=O.parent/'capacitor-footprints';name='rehber-v19-health-supply-caps';old='rehber-v18-health-caps'
def read(path):
 root=E.parse(path).getroot();return {c.get('ref'):c for c in root.findall('./components/comp')},{(n.get('ref'),n.get('pin')):(n.get('pinfunction'),net.get('name'))for net in root.findall('./nets/net')for n in net.findall('node')}
cs,ns=read(O/'netlist.xml');bc,bn=read(S/'netlist.xml');assert len(cs)==len(bc)==341 and ns==bn
changes={'C1520':('2.2u nominal / input; effective >=0.47u','4.7u nominal / input; effective >=0.47u UNQUALIFIED'),'C1511':('1u / VDD pin11','1u / WLP VDD A3 bypass'),'C1512':('1u / VDD pin22','1u / extra PPG_1V8 bypass')}
for ref,c in bc.items():
 if ref in changes:assert(c.findtext('value'),cs[ref].findtext('value'))==changes[ref]
 else:assert c.findtext('value')==cs[ref].findtext('value')
a=parse((O/(name+'.kicad_pcb')).read_text());z=parse((S/(old+'.kicad_pcb')).read_text())
def refs(doc):return {next(v[2]for v in children(f,'property')if v[1]=='Reference'):f for f in children(doc,'footprint')}
af,zf=refs(a),refs(z);assert len(af)==340 and len(zf)==331
for ref,f in zf.items():assert af[ref]==f,ref
for kind in ['segment','via','zone','gr_line','gr_arc']:assert children(a,kind)==children(z,kind)
assert (O/(name+'.kicad_dru')).read_bytes()==(S/(old+'.kicad_dru')).read_bytes()
# Expected SKU/rating fixture, separate from builder's output.
expected={r:('C1005X5R1E105K050BC','25VDC','10%',1,.55)for r in ['C1505','C1511','C1512','C1513','C1522']};expected.update({'C1520':('C1005X5R1A475K050BC','10VDC','10%',4.7,.65),'C1521':('C1005X5R1C225K050BC','16VDC','10%',2.2,.55),'C1502':('GRM155R60J106ME47D','6.3VDC','20%',10,.5),'C1504':('GRM155R60J106ME47D','6.3VDC','20%',10,.5)})
b=p.LoadBoard(str(O/(name+'.kicad_pcb')));fs={f.GetReference():f for f in b.GetFootprints()};partdata=json.loads((O/'parts.json').read_text())['parts'];aperture={}
for i,(ref,(sku,v,t,cap,h))in enumerate(expected.items()):
 c=cs[ref];fields={f.get('name'):f.text for f in c.findall('./fields/field')};assert fields['MPN']==sku and fields['RatedVoltage']==v and fields['Tolerance']==t and fields['Dielectric']=='X5R'
 assert partdata[ref]['nominal_uF']==cap and partdata[ref]['height_max_mm']==h
 f=fs[ref];assert f.GetValue()==c.findtext('value')and f.GetPosition().x==p.FromMM(280)and f.GetPosition().y==p.FromMM(140+3*i)
 pads={q.GetNumber():q for q in f.Pads()};assert set(pads)=={'1','2'}
 bulk=ref in ['C1502','C1504'];cx=.48 if bulk else .4;sx,sy=(.56,.62)if bulk else(.4,.5)
 for pin,x in [('1',-cx),('2',cx)]:
  q=pads[pin];delta=q.GetPosition()-f.GetPosition();assert(delta.x,delta.y)==(p.FromMM(x),0)and(q.GetSize().x,q.GetSize().y)==(p.FromMM(sx),p.FromMM(sy))
  assert q.GetShape()==(p.PAD_SHAPE_ROUNDRECT if bulk else p.PAD_SHAPE_RECT)
  assert set(q.GetLayerSet().Seq())=={p.F_Cu,p.F_Mask,p.F_Paste};assert q.GetNetname()==ns[ref,pin][1]
  if not bulk:assert q.GetLocalSolderMaskMargin()==p.FromMM(.025)
 gap=p.ToMM(pads['2'].GetPosition().x-pads['1'].GetPosition().x-pads['1'].GetSize().x);assert abs(gap-.4)<1e-8
 q=pads['1'];mv=q.GetSolderPasteMargin(p.F_Cu);aperture[ref]={'mask_radial_mm':p.ToMM(q.GetSolderMaskExpansion(p.F_Cu)),'paste_margin_xy_mm':[p.ToMM(mv.x),p.ToMM(mv.y)]}
assert ns['C1520','1'][1]=='MCU_3V3' and ns['C1521','1'][1]=='PPG_1V8'
assert ns['C1513','1'][1]=='HUB_VCORE_BYPASS'and ns['C1513','2'][1]=='GND'
assert (O/'project-libraries/RehberLdoCaps.pretty/TDK_C1005_2u2_16V_REVIEW.kicad_mod').read_bytes()==(S/'project-libraries/RehberLdoCaps.pretty/TDK_C1005_2u2_16V_REVIEW.kicad_mod').read_bytes()
missing=sorted(set(cs)-set(fs));assert missing==['Y1501']
files=[Path(__file__),R/'scripts/hardware/build_wrist_vitals_supply_caps.py',O/'netlist.xml',O/(name+'.kicad_pcb'),O/(name+'.kicad_dru'),O/'parts.json',*O.glob('*.kicad_sch'),*list((O/'project-libraries/RehberLdoCaps.pretty').glob('*.kicad_mod'))]
out=dict(status='PASS_NATIVE_SUPPLY_CAP_CANDIDATES',schematic_refs=341,PCB_footprints=340,prior331_full_footprint_ASTs_preserved=True,all_pin_function_net_pairs_preserved=True,three_intentional_value_or_label_changes=changes,tracks_vias_zones_edges_and_rules_preserved=True,new_numbered_lands=18,new_caps=list(expected),Cu_gap_mm=.4,actual_mask_and_paste_margins=aperture,missing_footprints=missing,new_caps_staged_x_mm=280,output_cap_same_previously_reviewed_geometry=True,all_new_cap_heights_exceed_0_49mm_upperallocation=True,effective_capacitance_ESR_inrush_and_complete_bodyfit_qualified=False,physical_test=False,goal_complete=False,sha256={str(f.relative_to(R)):hashlib.sha256(f.read_bytes()).hexdigest()for f in files});(O/'native-check.json').write_text(json.dumps(out,indent=2)+'\n');print('PASS340PCB/341refs;331prior fullASTs preserved;9MPNs/18lands;onlycrystalfootprintmissing.')
