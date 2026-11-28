import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Verify two-board migration and the original pin contract, separately from routing."""
from pathlib import Path
import os,json,hashlib,collections,xml.etree.ElementTree as E
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/check-vertical-'+k.lower())
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
import pcbnew as p
from vertical_esim_fingerprint import fingerprint
from kicad_sexpr import parse,child,children
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/vertical-esim';S=R/'hardware/v10/research/main-camera-reservation';assert not(O/'review-manifest.json').exists();sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();spec=json.loads((O/'build-check.json').read_text());moved=set(spec['migrated_refs']);old=S/'rehber-v39-camera-motion-reservation.kicad_pcb';main=O/'host/rehber-v41-esim-host.kicad_pcb';card=O/'card/rehber-vertical-esim.kicad_pcb'
def without(doc,refs):
 return[q for q in parse(doc.read_text())if not(isinstance(q,list)and q[0]=='footprint'and any(v[1]=='Reference'and v[2]in refs for v in children(q,'property')))]
assert without(old,moved)==without(main,{'J2001'})
def xml(f):
 d=E.parse(f).getroot();return {c.get('ref'):c for c in d.findall('./components/comp')},{(q.get('ref'),q.get('pin')):(n.get('name'),q.get('pinfunction'),q.get('pintype'))for n in d.findall('./nets/net')for q in n.findall('node')}
a,an=xml(S/'netlist.xml');h,hn=xml(O/'host/netlist.xml');d,dn=xml(O/'card/netlist.xml');assert len(h)==291 and len(d)==8;assert set(h)&set(d)==set();assert(set(h)|set(d))-{'J2001','J2002'}==set(a)
for r in a:
 c=h[r]if r in h else d[r]
 for tag in ['value','footprint','datasheet','fields']:
  v,w=a[r].find(tag),c.find(tag);assert(E.tostring(v)if v is not None else None)==(E.tostring(w)if w is not None else None),(r,tag)
for k,v in an.items():assert(hn if k[0]in h else dn)[k]==v,(k,v)
for n,net in spec['ports_by_pin'].items():assert hn['J2001',n][0]==dn['J2002',n][0]==net
A=p.LoadBoard(str(old));H=p.LoadBoard(str(main));D=p.LoadBoard(str(card));allfps={f.GetReference():f for b in [H,D]for f in b.GetFootprints()};assert len(allfps)==299
for f in A.GetFootprints():
 g=allfps[f.GetReference()];assert f.m_Uuid.AsString()==g.m_Uuid.AsString();assert f.GetValue()==g.GetValue()and f.GetFPID().GetUniStringLibId()==g.GetFPID().GetUniStringLibId();pads=lambda f:{q.m_Uuid.AsString():[q.GetNumber(),q.GetNetname(),q.GetPinFunction(),q.GetPinType()]for q in f.Pads()};assert pads(f)==pads(g)
common=[q.m_Uuid.AsString()for f in A.GetFootprints()for q in f.Pads()];got=[q.m_Uuid.AsString()for b in [H,D]for f in b.GetFootprints()for q in f.Pads()];assert len(common)==1466 and len(got)==1482 and len(set(got))==1482 and set(common)<=set(got)
assert len(list(A.GetTracks()))==len(list(H.GetTracks()))==794
stats={}
for name,b,folder in [('host',H,O/'host'),('card',D,O/'card')]:
 e=json.loads((folder/'erc.json').read_text());erc=collections.Counter(q['severity']for s in e['sheets']for q in s['violations']);r=json.loads((folder/'drc.json').read_text());assert not r['schematic_parity'];assert not erc['error'];b.BuildConnectivity();c=b.GetConnectivity();c.RecalculateRatsnest();stats[name]={'refs':len(list(b.GetFootprints())),'ERC':dict(erc),'DRC':len(r['violations']),'DRC_types':dict(collections.Counter(q['type']for q in r['violations'])),'schematic_parity':0,'unrouted_edges':c.GetUnconnectedCount(False)}
 port='J2001'if name=='host'else'J2002';ids={q.m_Uuid.AsString()for f in b.GetFootprints()if f.GetReference()==port for q in [f,*f.Pads()]};assert not[q for q in r['violations']if any(i['uuid']in ids for i in q['items'])]
# Accept route results only when full native DRC and ratsnest agree.
routing_complete=stats['card']['DRC']==0 and stats['card']['unrouted_edges']==0
sources=[Path(__file__),R/'scripts/common/vertical_esim_fingerprint.py',R/'scripts/common/kicad_sexpr.py',O/'build-check.json',old,main,card,*[folder/f for folder in [S,O/'host',O/'card']for f in ['netlist.xml','erc.json','drc.json']]]
report={'status':'PASS_ORIGINAL297_COMPONENTS_AND_PIN_NODES_PARTITIONED_WITH_MATCHED_STATIC_PORTS','original_main_refs':297,'host_and_card_refs':[291,8],'system_refs_with_health45_camera65':409,'original_pad_UUIDs_preserved_once':1466,'two_new_ports_add16pad_UUIDs':16,'main794_copper_items_and_all_unmigrated_raw_objects_preserved':True,'all_original_component_values_fields_FPIDs_pin_nets_functions_unchanged':True,'interface_same_pin_same_net_verified':spec['ports_by_pin'],'native':stats,'card_routing_complete_by_native_DRC_and_ratsnest':routing_complete,'canonical_native_host_geometry_SHA256':fingerprint(H),'canonical_native_card_geometry_SHA256':fingerprint(D),'host_new_port_wiring_NOT_routed':True,'old_main_slab_motion_interferences_NOT_resolved':True,'no_live_network_operator_or_functional_device_proof':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):sha(f)for f in sources}}
(O/'native-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'status':report['status'],'native':stats,'card_routing_complete':routing_complete}))
