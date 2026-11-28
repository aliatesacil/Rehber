import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native retention plus board-scoped system net equivalence with port links."""
from pathlib import Path
import os,json,hashlib,re,collections,xml.etree.ElementTree as E
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/rehber-health-host-check-'+k.lower())
import pcbnew as p
from kicad_sexpr import parse
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/split-camera-main';A=R/'hardware/v10/research/under-battery-health';C=R/'hardware/v10/research/compact-moving-camera';O=R/'hardware/v10/research/health-host-main';assert not(O/'review-manifest.json').exists(),'Frozen stage';sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
def graph(path):
 x=E.parse(path).getroot();return {c.get('ref'):c for c in x.findall('./components/comp')},{(v.get('ref'),v.get('pin')):(n.get('name'),v.get('pinfunction'),v.get('pintype')) for n in x.findall('./nets/net') for v in n.findall('node')}
old,on=graph(S/'netlist.xml');cs,n=graph(O/'netlist.xml');aux,an=graph(A/'netlist.xml');cam,cn=graph(C/'netlist.xml');health={r for r,c in old.items() if 'health' in c.find('sheetpath').get('names').lower()};retained=set(old)-health
assert len(old)==338 and len(health)==44 and len(retained)==294 and set(cs)==retained|{'J1901'};assert set(aux)==health|{'J1902'} and len(cam)==65
assert set(cs).isdisjoint(aux) and set(cs).isdisjoint(cam) and set(aux).isdisjoint(cam)
assert {k:v for k,v in n.items() if k[0] in retained}=={k:v for k,v in on.items() if k[0] in retained}
assert {k:v for k,v in an.items() if k[0] in health}=={k:v for k,v in on.items() if k[0] in health}
for ref in retained:
 for tag in ['value','fields','footprint','datasheet']:
  a=cs[ref].find(tag);b=old[ref].find(tag);assert (E.tostring(a) if a is not None else None)==(E.tostring(b) if b is not None else None),(ref,tag)
ports=[]
for pin in map(str,range(1,17)):
 assert n['J1901',pin][0]==an['J1902',pin][0]
 ports.append({'pin':pin,'fixed_ref':'J1901','health_ref':'J1902','net':n['J1901',pin][0],'physical_interconnect_qualified':False})
# Canonical logical-net groups over all403 pre-existing component pin nodes.
# Connector pins are omitted from comparison, while all16 proposed contacts
# are explicitly linked. Same-spelled board-local nets never merge implicitly.
def equivalence(boards,links,original_refs,health_pin_map=None):
 parent={}
 def find(x):
  parent.setdefault(x,x)
  if parent[x]!=x:parent[x]=find(parent[x])
  return parent[x]
 def union(a,b):parent[find(a)]=find(b)
 for ba,ra,bb,rb,count in links:
  for pin in map(str,range(1,count+1)):
   dest=health_pin_map.get(pin,pin) if health_pin_map and rb=='J1902' else pin
   if dest is not None:union((ba,boards[ba][ra,pin][0]),(bb,boards[bb][rb,dest][0]))
 groups={}
 for board,nodes in boards.items():
  for key,v in nodes.items():
   if key[0] in original_refs:groups.setdefault(find((board,v[0])),[]).append(key)
 return sorted(tuple(sorted(g)) for g in groups.values())
original_refs=set(old)|set(cam);assert len(original_refs)==403
before=equivalence({'main':on,'camera':cn},[('main','J1702','camera','J1801',4)],original_refs)
after=equivalence({'main':n,'health':an,'camera':cn},[('main','J1702','camera','J1801',4),('main','J1901','health','J1902',16)],original_refs)
assert before==after
newboards={'main':n,'health':an,'camera':cn};newlinks=[('main','J1702','camera','J1801',4),('main','J1901','health','J1902',16)];mutants={'different_net_pin_swaps_rejected':0,'same_net_pin_swaps_intentionally_net_equivalent':0,'single_unique_contact_opens_rejected':0,'single_duplicate_contact_opens_not_detectable_by_net_topology':0}
for i in range(1,17):
 pin=str(i);same=equivalence(newboards,newlinks,original_refs,{pin:None})==before;duplicate=sum(v['net']==n['J1901',pin][0] for v in ports)>1;assert same==duplicate
 mutants['single_duplicate_contact_opens_not_detectable_by_net_topology' if same else 'single_unique_contact_opens_rejected']+=1
 for j in range(i+1,17):
  other=str(j);same=equivalence(newboards,newlinks,original_refs,{pin:other,other:pin})==before;assert same==(n['J1901',pin][0]==n['J1901',other][0])
  mutants['same_net_pin_swaps_intentionally_net_equivalent' if same else 'different_net_pin_swaps_rejected']+=1
def fpblocks(raw):
 result={}
 for match in re.finditer(r'\(footprint\s+"',raw):
  depth=0;quoted=False;escaped=False
  for i in range(match.start(),len(raw)):
   ch=raw[i]
   if quoted:
    if escaped:escaped=False
    elif ch=='\\':escaped=True
    elif ch=='"':quoted=False
   elif ch=='"':quoted=True
   elif ch=='(':depth+=1
   elif ch==')':
    depth-=1
    if not depth:break
  block=raw[match.start():i+1];ref=re.search(r'\(property "Reference" "([^"]+)"',block)[1];result[ref]=block
 return result
beforefp=fpblocks((S/'rehber-v27-split-camera-main.kicad_pcb').read_text());afterfp=fpblocks((O/'rehber-v28-health-host-main.kicad_pcb').read_text());assert set(afterfp)==set(cs) and all(afterfp[r]==beforefp[r] for r in retained)
b=p.LoadBoard(str(O/'rehber-v28-health-host-main.kicad_pcb'));source=p.LoadBoard(str(S/'rehber-v27-split-camera-main.kicad_pcb'));fps={f.GetReference():f for f in b.GetFootprints()};sourcefps={f.GetReference():f for f in source.GetFootprints()};assert set(fps)==set(cs)
def contour(board):
 poly=p.SHAPE_POLY_SET();assert board.GetBoardPolygonOutlines(poly) and poly.OutlineCount()==1;c=poly.Outline(0);return [[p.ToMM(c.CPoint(i).x)-100,p.ToMM(c.CPoint(i).y)-100] for i in range(c.PointCount())]
assert contour(b)==contour(source)
def copper_signature(path):
 doc=parse(path.read_text());return sorted(json.dumps(v) for v in doc if isinstance(v,list) and v and v[0] in ['segment','via','arc'])
assert copper_signature(O/'rehber-v28-health-host-main.kicad_pcb')==copper_signature(S/'rehber-v27-split-camera-main.kicad_pcb') and len(list(b.GetTracks()))==60
geometry=[];metadata_inherited=0
for ref,f in sorted(fps.items()):
 for pad in f.Pads():
  if not pad.GetNumber():continue
  value=n[ref,pad.GetNumber()];actual=(pad.GetNetname().replace('{slash}','/'),pad.GetPinFunction(),pad.GetPinType());assert actual[0]==value[0]
  if ref=='J1901':assert actual==tuple(v or '' for v in value)
  else:
   oldpad=next(q for q in sourcefps[ref].Pads() if q.GetNumber()==pad.GetNumber());assert (pad.GetNetname(),pad.GetPinFunction(),pad.GetPinType())==(oldpad.GetNetname(),oldpad.GetPinFunction(),oldpad.GetPinType())
   if actual!=tuple(v or '' for v in value):metadata_inherited+=1
 boxes=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer() in [p.F_CrtYd,p.B_CrtYd]];assert boxes
 rect=[min(p.ToMM(v.GetLeft()) for v in boxes)-100,min(p.ToMM(v.GetTop()) for v in boxes)-100,max(p.ToMM(v.GetRight()) for v in boxes)-100,max(p.ToMM(v.GetBottom()) for v in boxes)-100]
 geometry.append({'ref':ref,'face':'F' if f.GetLayer()==p.F_Cu else 'B','courtyard_body_XY_mm':rect,'value':cs[ref].findtext('value'),'sheet':cs[ref].find('sheetpath').get('names')})
dr=json.loads((O/'drc.json').read_text());er=json.loads((O/'erc.json').read_text());viol=[v for s in er['sheets'] for v in s.get('violations',[])];assert not [v for v in viol if v['severity']=='error'] and len(viol)==4 and all(v['type']=='global_label_dangling' for v in viol);assert not dr['schematic_parity']
assert not any('J1901' in item['description'] for v in dr['violations'] for item in v['items'])
assert len(dr['violations'])==181;oldviol={json.dumps(v,sort_keys=True) for v in json.loads((S/'drc.json').read_text())['violations']};assert all(json.dumps(v,sort_keys=True) in oldviol for v in dr['violations'])
b.BuildConnectivity();b.GetConnectivity().RecalculateRatsnest();unrouted=b.GetConnectivity().GetUnconnectedCount(False)
sources=[Path(__file__),R/'scripts/common/kicad_sexpr.py',R/'scripts/hardware/build_health_host_main.py',S/'netlist.xml',S/'rehber-v27-split-camera-main.kicad_pcb',S/'drc.json',A/'netlist.xml',A/'native-check.json',C/'netlist.xml']
report={'status':'PASS_NATIVE295_AND_403ORIGINAL_REF_SYSTEM_LOGICAL_NET_EQUIVALENCE_ASSUMING_PORT_LINKS','main_refs':295,'retained_main_refs':294,'health_refs':45,'camera_refs':65,'total_board_refs':405,'retained_main_footprint_blocks_byte_identical':294,'retained_main_XML_pin_nodes':len([k for k in n if k[0] in retained]),'retained_health_XML_pin_nodes':len([k for k in an if k[0] in health]),'old403ref_total_pin_nodes_compared':sum(len(g) for g in before),'old403ref_logical_net_groups_identical':len(before),'new_two_port_refs_excluded_from_original_node_comparison':['J1901','J1902'],'logical_equality_not_copper_routing_SI_PI_or_physical_interconnect_proof':True,'health_port16':ports,'native_legacy_pad_metadata_XML_disagreements_inherited':metadata_inherited,'native_copper_objects_unchanged':60,'native_board_outline_unchanged_body_XY_mm':contour(b),'fixed_geometry':geometry,'ERC_errors':0,'ERC_warnings':4,'DRC_violations':181,'DRC_new_geometry_or_port_violations':0,'five_inherited_after_camera_migration_dangling_copper_warnings_retained':True,'schematic_parity_violations':0,'native_unrouted_edges':unrouted,'all_required_health_camera_functions_preserved_in_board_scoped_intent_graph':True,'static_health_flex_and_full_body_fit_not_proven':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):sha(f) for f in sources}}
report['port_net_equivalence_mutation_cases']=mutants
report['port_topology_mutation_scope_not_contact_redundancy_current_return_or_parasitic_validation']=True
(O/'native-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:report[k] for k in ['status','main_refs','old403ref_total_pin_nodes_compared','old403ref_logical_net_groups_identical','ERC_warnings','DRC_violations','native_unrouted_edges']}));print(json.dumps(mutants))
