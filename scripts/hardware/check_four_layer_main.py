import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import os,json,hashlib,copy,collections,tempfile,xml.etree.ElementTree as E
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/rehber-four-check-'+k.lower())
import pcbnew as p
from kicad_sexpr import parse,child,children
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/thin-fixed-main';O=R/'hardware/v10/research/four-layer-thin-main';assert not(O/'review-manifest.json').exists();sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();old=S/'rehber-v29-thin-main.kicad_pcb';new=O/'rehber-v30-four-layer-main.kicad_pcb';before=parse(old.read_text());after=parse(new.read_text())
def transform(node):
 if not isinstance(node,list):return 'In2.Cu' if node=='In4.Cu' else node
 if node and node[0]=='layers':
  if len(node)>1 and isinstance(node[1],list):
   result=['layers']
   for q in node[1:]:
    if q[1] in ['In2.Cu','In3.Cu']:continue
    v=copy.deepcopy(q)
    if v[1]=='In4.Cu':v[0]='6';v[1]='In2.Cu'
    result.append(v)
   return result
  return [transform(q) for q in node if q not in ['In2.Cu','In3.Cu']]
 return [transform(q) for q in node]
for doc in [before,after]:
 setup=child(doc,'setup');setup.remove(child(setup,'stackup'))
assert transform(before)==after
source=p.LoadBoard(str(old));board=p.LoadBoard(str(new));assert source.GetCopperLayerCount()==6 and board.GetCopperLayerCount()==4 and board.GetDesignSettings().GetBoardThickness()==400000;assert board.GetDesignSettings().m_HasStackup
assert len(list(board.GetFootprints()))==295 and len(list(board.GetTracks()))==60
def graph(path):
 x=E.parse(path).getroot();return {v.get('ref'):v for v in x.findall('./components/comp')},{(v.get('ref'),v.get('pin')):(n.get('name'),v.get('pinfunction'),v.get('pintype')) for n in x.findall('./nets/net') for v in n.findall('node')}
a,on=graph(S/'netlist.xml');b,nn=graph(O/'netlist.xml');assert on==nn and set(a)==set(b)
for ref,c in b.items():
 for tag in ['value','fields','footprint','datasheet']:
  x,y=c.find(tag),a[ref].find(tag);assert (E.tostring(x) if x is not None else None)==(E.tostring(y) if y is not None else None)
def neighbours(board):
 board.BuildConnectivity();cn=board.GetConnectivity();items=[v for f in board.GetFootprints() for v in f.Pads()]+list(board.GetTracks());result={}
 for q in items:
  result[q.m_Uuid.AsString()]={'pads':sorted(v.m_Uuid.AsString() for v in cn.GetConnectedPads(q)),'tracks':sorted(v.m_Uuid.AsString() for v in cn.GetConnectedTracks(q))}
 return result
oldneighbours=neighbours(source);newneighbours=neighbours(board);assert oldneighbours==newneighbours
oldtracks={v.m_Uuid.AsString():v for v in source.GetTracks()};newtracks={v.m_Uuid.AsString():v for v in board.GetTracks()};assert oldtracks.keys()==newtracks.keys();layer=lambda s:s.replace('In4.Cu','In2.Cu');via_pairs=[]
for uid,t in oldtracks.items():
 q=newtracks[uid];assert t.GetNetname()==q.GetNetname() and layer(source.GetLayerName(t.GetLayer()))==board.GetLayerName(q.GetLayer())
 if isinstance(t,p.PCB_VIA):
  assert isinstance(q,p.PCB_VIA) and t.GetViaType()==q.GetViaType();a,b=source.GetLayerName(t.TopLayer()),source.GetLayerName(t.BottomLayer());A,B=board.GetLayerName(q.TopLayer()),board.GetLayerName(q.BottomLayer());assert (layer(a),layer(b))==(A,B);via_pairs.append((a,b,A,B))
for f in board.GetFootprints():
 for pad in f.Pads():
  if pad.GetNumber():assert pad.GetNetname().replace('{slash}','/')==nn[f.GetReference(),pad.GetNumber()][0]
spec=json.loads((O/'build-check.json').read_text());raw=parse(new.read_text());ls=children(child(child(raw,'setup'),'stackup'),'layer');actual=[(q[1],child(q,'type')[1],float(child(q,'thickness')[1])) for q in ls];assert actual==[(q['name'],q['type'],q['thickness_mm']) for q in spec['physical_layers']] and len(ls)==9
with tempfile.TemporaryDirectory(prefix='rehber-four-stack-') as tmp:
 f=Path(tmp)/'roundtrip.kicad_pcb';p.SaveBoard(str(f),board);again=children(child(child(parse(f.read_text()),'setup'),'stackup'),'layer');assert [(q[1],child(q,'type')[1],float(child(q,'thickness')[1])) for q in again]==actual
dr=json.loads((O/'drc.json').read_text());old_dr=json.loads((S/'drc.json').read_text());normalize=lambda q:json.dumps(q,sort_keys=True).replace('In2.Cu','In4.Cu');assert collections.Counter(normalize(q) for q in dr['violations'])==collections.Counter(json.dumps(q,sort_keys=True) for q in old_dr['violations']);assert len(dr['violations'])==181 and not dr['schematic_parity']
er=json.loads((O/'erc.json').read_text());viol=[q for s in er['sheets'] for q in s.get('violations',[])];assert len(viol)==4 and all(q['severity']=='warning' and q['type']=='global_label_dangling' for q in viol)
board.GetConnectivity().RecalculateRatsnest();unrouted=board.GetConnectivity().GetUnconnectedCount(False);assert unrouted==750
fpbefore=children(parse(old.read_text()),'footprint');fpafter=children(parse(new.read_text()),'footprint');assert len(fpbefore)==len(fpafter)==295;changed=sum(x!=y for x,y in zip(fpbefore,fpafter));assert changed==2
sources=[Path(__file__),R/'scripts/hardware/build_four_layer_main.py',R/'scripts/common/kicad_sexpr.py',old,S/'netlist.xml',S/'drc.json',S/'native-check.json',O/'build-check.json']
report={'status':'PASS_NATIVE4L295REF_OCCUPIED_COPPER_MAPPING_AND_PAD_TRACK_NEIGHBOURS_PRESERVED','refs':295,'pin_nodes':len(nn),'copper_layers':4,'thickness_nominal_mm':.4,'physical_stack_entries':9,'all_other_PCB_tokens_equal_under_explicit_empty_layer_removal_and_In4_to_In2_map':True,'footprint_blocks_byte_identical':293,'two_footprint_keepout_layer_lists_restricted_not_removed':2,'native_pad_track_neighbour_items_compared':len(oldneighbours),'native_pad_track_neighbours_identical':True,'filled_zone_geometry_tokens_and_netnames_preserved_under_layer_map':True,'all60_copper_object_UUIDs_and_nets_preserved':True,'via_mapping_counts':dict(collections.Counter(' -> '.join(q) for q in via_pairs)),'native_stackup_roundtrip_verified':True,'no_GPIO_or_sensor_firmware_pin_binding_changed':True,'ERC_errors':0,'ERC_warnings':4,'DRC_violations':181,'DRC_violations_equal_after_layer_name_mapping':True,'unrouted_edges':750,'no_new_part_placement_or_full_route_done':True,'topology_not_SI_PI_impedance_strength_or_manufacturing_acceptance':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):sha(f) for f in sources}}
(O/'native-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:report[k] for k in ['status','native_pad_track_neighbour_items_compared','DRC_violations','unrouted_edges']}))
