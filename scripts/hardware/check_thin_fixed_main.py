import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import os,json,hashlib,xml.etree.ElementTree as E,copy,tempfile
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/rehber-thin-check-'+k.lower())
import pcbnew as p
from kicad_sexpr import parse,child,children
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/health-host-main';O=R/'hardware/v10/research/thin-fixed-main';assert not(O/'review-manifest.json').exists(),'Frozen stage';sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();old=S/'rehber-v28-health-host-main.kicad_pcb';new=O/'rehber-v29-thin-main.kicad_pcb';before=parse(old.read_text());after=parse(new.read_text());expected=copy.deepcopy(before);child(child(expected,'general'),'thickness')[1]='0.4';setup=child(after,'setup');stack=child(setup,'stackup');assert stack is not None;normalized=copy.deepcopy(after);child(normalized,'setup').remove(child(child(normalized,'setup'),'stackup'));assert normalized==expected
spec=json.loads((O/'stackup-proposal.json').read_text());layers=children(stack,'layer');assert len(layers)==13 and len([v for v in layers if child(v,'type')[1]=='copper'])==6
actual=[{'name':q[1],'type':child(q,'type')[1],'thickness_mm':float(child(q,'thickness')[1]),**({'material':child(q,'material')[1]} if children(q,'material') else {})} for q in layers];assert actual==spec['layers'] and abs(sum(v['thickness_mm'] for v in actual)-.4)<1e-12
def graph(path):
 x=E.parse(path).getroot();return {c.get('ref'):c for c in x.findall('./components/comp')},{(v.get('ref'),v.get('pin')):(n.get('name'),v.get('pinfunction'),v.get('pintype')) for n in x.findall('./nets/net') for v in n.findall('node')}
a,n=graph(S/'netlist.xml');b,nn=graph(O/'netlist.xml');assert set(a)==set(b) and len(b)==295 and n==nn
for ref,c in b.items():
 for tag in ['value','fields','footprint','datasheet']:
  x,y=c.find(tag),a[ref].find(tag);assert (E.tostring(x) if x is not None else None)==(E.tostring(y) if y is not None else None),(ref,tag)
board=p.LoadBoard(str(new));assert len(list(board.GetFootprints()))==295 and board.GetCopperLayerCount()==6 and board.GetDesignSettings().GetBoardThickness()==400000
assert board.GetDesignSettings().m_HasStackup
with tempfile.TemporaryDirectory(prefix='rehber-thin-native-stack-') as tmp:
 saved=Path(tmp)/'roundtrip.kicad_pcb';p.SaveBoard(str(saved),board);roundtrip=child(child(parse(saved.read_text()),'setup'),'stackup');again=children(roundtrip,'layer')
 assert [(v[1],child(v,'type')[1],float(child(v,'thickness')[1])) for v in again]==[(v['name'],v['type'],v['thickness_mm']) for v in actual]
for f in board.GetFootprints():
 for pad in f.Pads():
  if pad.GetNumber():assert pad.GetNetname().replace('{slash}','/')==nn[f.GetReference(),pad.GetNumber()][0]
dr=json.loads((O/'drc.json').read_text());old_dr=json.loads((S/'drc.json').read_text());er=json.loads((O/'erc.json').read_text());v=[v for s in er['sheets'] for v in s.get('violations',[])];assert len(v)==4 and all(q['severity']=='warning' and q['type']=='global_label_dangling' for q in v);assert not dr['schematic_parity'] and dr['violations']==old_dr['violations'] and len(dr['violations'])==181
board.BuildConnectivity();board.GetConnectivity().RecalculateRatsnest();unrouted=board.GetConnectivity().GetUnconnectedCount(False);assert unrouted==750
sources=[Path(__file__),R/'scripts/hardware/build_thin_fixed_main.py',R/'scripts/common/kicad_sexpr.py',old,S/'netlist.xml',S/'drc.json',S/'native-check.json',O/'stackup-proposal.json']
report={'status':'PASS_NATIVE295_ONLY_GENERAL_THICKNESS_AND_EXPLICIT_STACKUP_CHANGED','refs':295,'native_pin_nodes_preserved':len(nn),'native_thickness_mm':.4,'copper_layers':6,'explicit_physical_stack_layers':13,'all_other_PCB_tokens_including295footprints60copper_objects_unchanged':True,'all_values_fields_and_pin_net_function_types_preserved':True,'ERC_errors':0,'ERC_warnings':4,'DRC_violations':181,'DRC_report_violations_identical_to_parent':True,'unrouted_edges':unrouted,'new_routing_or_part_relocation_done':False,'stackup_material_impedance_manufacturing_strength_and_tolerances_unqualified':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):sha(f) for f in sources}}
report['native_stackup_recognized_and13layers_survive_native_save_reload']=True
(O/'native-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:report[k] for k in ['status','refs','native_thickness_mm','copper_layers','native_pin_nodes_preserved','DRC_violations','unrouted_edges']}))
