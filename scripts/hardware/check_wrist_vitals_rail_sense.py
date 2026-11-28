import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import os,json,hashlib,copy,xml.etree.ElementTree as E
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
for k,v in [('CONFIG','config'),('CACHE','cache'),('DATA','data')]:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/rehber-health-sense-'+v)
from kicad_sexpr import parse,children,child
import pcbnew as p
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/wrist-vitals/rail-sense';S=O.parent/'motion-sensor';name='rehber-v22-health-sense';old='rehber-v21-health-motion'
def read(path):
 r=E.parse(path).getroot();return {c.get('ref'):c for c in r.findall('./components/comp')},{(n.get('ref'),n.get('pin')):(n.get('pinfunction'),net.get('name'))for net in r.findall('./nets/net')for n in net.findall('node')}
cs,ns=read(O/'netlist.xml');bc,bn=read(S/'netlist.xml');assert len(cs)==354 and len(bc)==348
bind={'H12':('PA5','VITALS_LOGIC_SENSE'),'K14':('PA7','VITALS_LED_SENSE')}
for k,v in bn.items():
 if k[0]=='U201'and k[1]in bind:assert v[0]==bind[k[1]][0]and v[1].startswith('unconnected-')and ns[k]==bind[k[1]]
 else:assert ns[k]==v,k
for ref,c in bc.items():assert cs[ref].findtext('value')==c.findtext('value')and cs[ref].findtext('footprint')==c.findtext('footprint')
fixture={
 'R1571':('PPG_1V8','VITALS_LOGIC_SENSE','CRCW020110K0FKED'),
 'R1572':('VITALS_LOGIC_SENSE','GND','CRCW020110K0FKED'),
 'C1571':('VITALS_LOGIC_SENSE','GND','C0603X5R1A104K030BC'),
 'R1573':('PPG_VLED','VITALS_LED_SENSE','CRCW020110K0FKED'),
 'R1574':('VITALS_LED_SENSE','GND','CRCW020110K0FKED'),
 'C1572':('VITALS_LED_SENSE','GND','C0603X5R1A104K030BC')}
for ref,(a,b,mpn)in fixture.items():
 assert ns[ref,'1']==('1',a)and ns[ref,'2']==('2',b),(ref,ns[ref,'1'])
 fields={v.get('name'):v.text for v in cs[ref].findall('./fields/field')};assert fields['MPN']==mpn
# Only four nodes on each ADC net: upperR/lowerR/filterC/oneMCUpin.
for net,want in [('VITALS_LOGIC_SENSE',{('U201','H12'),('R1571','2'),('R1572','1'),('C1571','1')}),('VITALS_LED_SENSE',{('U201','K14'),('R1573','2'),('R1574','1'),('C1572','1')})]:assert {k for k,v in ns.items()if v[1]==net}==want
nd=parse((O/(name+'.kicad_pcb')).read_text());bd=parse((S/(old+'.kicad_pcb')).read_text())
def refs(doc):return {next(v[2]for v in children(f,'property')if v[1]=='Reference'):f for f in children(doc,'footprint')}
a,z=refs(nd),refs(bd);assert len(a)==352 and len(z)==346
for ref,f in z.items():
 if ref!='U201':assert a[ref]==f,ref
 else:
  new=copy.deepcopy(a[ref]);prior=copy.deepcopy(f)
  for obj in [new,prior]:
   for pad in children(obj,'pad'):
    if pad[1]in bind:
     pad[:]=[v for v in pad if not(isinstance(v,list)and v[0]in['net','pintype'])]
  assert new==prior,'U201 changed beyond two authorized net/type fields'
for kind in ['segment','via','zone','gr_line','gr_arc']:assert children(nd,kind)==children(bd,kind),kind
assert (O/(name+'.kicad_dru')).read_bytes()==(S/(old+'.kicad_dru')).read_bytes()
b=p.LoadBoard(str(O/(name+'.kicad_pcb')));fs={f.GetReference():f for f in b.GetFootprints()}
for i,ref in enumerate(fixture):
 f=fs[ref];assert f.GetPosition().x==p.FromMM(302)and f.GetPosition().y==p.FromMM(140+4*i);pads={q.GetNumber():q for q in f.Pads()};assert set(pads)=={'1','2'}
 cx,sx,sy=(.255,.28,.43)if ref[0]=='R'else(.275,.25,.30)
 for pin,x in [('1',-cx),('2',cx)]:
  q=pads[pin];delta=q.GetPosition()-f.GetPosition();assert(delta.x,delta.y)==(p.FromMM(x),0)and(q.GetSize().x,q.GetSize().y)==(p.FromMM(sx),p.FromMM(sy));assert q.GetNetname()==ns[ref,pin][1]
for q in fs['U201'].Pads():
 if q.GetNumber()in bind:assert q.GetNetname()==bind[q.GetNumber()][1]and q.GetPinType()=='bidirectional'
missing=sorted(set(cs)-set(fs));assert missing==['U1561','Y1501']
# Full native ratsnest graph count, separately from the capped DRC listing.
b.BuildConnectivity();b.GetConnectivity().RecalculateRatsnest();unrouted=b.GetConnectivity().GetUnconnectedCount(False)
prior_board=p.LoadBoard(str(S/(old+'.kicad_pcb')));prior_board.BuildConnectivity();prior_board.GetConnectivity().RecalculateRatsnest();prior_unrouted=prior_board.GetConnectivity().GetUnconnectedCount(False)
assert prior_unrouted==894 and unrouted==906
files=[Path(__file__),R/'scripts/hardware/build_wrist_vitals_rail_sense.py',O/'netlist.xml',O/(name+'.kicad_pcb'),O/(name+'.kicad_dru'),*O.glob('*.kicad_sch')]
out=dict(status='PASS_TWO_RAIL_ADC_CANDIDATE_PIN_CIRCUITS',schematic_refs=354,PCB_footprints=352,old345_full_footprint_ASTs_preserved=True,U201_only_two_pad_net_type_fields_changed=True,other_old_pin_function_nets_values_and_FPID_preserved=True,tracks_vias_zones_edges_rules_preserved=True,new_two_divider_node_fixture_matched=True,added_parts=list(fixture),new_numbered_lands=12,previous_whole_native_unrouted_graph_edges=prior_unrouted,whole_native_unrouted_graph_edges=unrouted,DRC_listing_is_not_whole_graph=True,new_MCU_pins=bind,firmware_ADC_pins_bound=False,missing_footprints=missing,off_state_backfeed_injection_ADCerror_faultcoverage_settling_and_fast_transient_detection_not_qualified=True,powersequence_not_implemented=True,physical_test=False,full_bodyfit_mass_runtime_and_measurement=False,goal_complete=False,sha256={str(f.relative_to(R)):hashlib.sha256(f.read_bytes()).hexdigest()for f in files});(O/'native-check.json').write_text(json.dumps(out,indent=2)+'\n');print('PASS354refs/352PCB;2raildividers;345fulloldfootprints+U201geometrypreserved;12newlands;missingU1561+Y1501.')
