import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent component/pin contract and filled-copper graph checks for prototype."""
from pathlib import Path
import os,json,collections,math,hashlib,subprocess,tempfile,xml.etree.ElementTree as E
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/blade-native-'+k.lower())
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
import pcbnew as p
from shapely.geometry import Point,box
from vertical_esim_fingerprint import fingerprint
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/power-blade-prototype';D=O/'card';assert not(O/'review-manifest.json').exists();source=R/'hardware/v10/research/sim-host-routing/host/rehber-v42-sim-host.kicad_pcb';target=D/'rehber-power-blade.kicad_pcb';sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();selected={'U3','R11','R12','C13','C14','C17','C18','C902'}
cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli'
for label,args in [('netlist',['sch','export','netlist','--format','kicadxml','-o',str(D/'netlist.xml'),str(target.with_suffix('.kicad_sch'))]),('erc',['sch','erc','--format','json','-o',str(D/'erc.json'),str(target.with_suffix('.kicad_sch'))]),('drc',['pcb','drc','--format','json','--schematic-parity','-o',str(D/'drc.json'),str(target)])]:
 q=subprocess.run([cli,*args],capture_output=True,text=True,timeout=120);(D/(label+'.log')).write_text(q.stdout+q.stderr);assert q.returncode==0,(label,q.stdout,q.stderr)
A=p.LoadBoard(str(source));B=p.LoadBoard(str(target));af={f.GetReference():f for f in A.GetFootprints()};bf={f.GetReference():f for f in B.GetFootprints()};assert bf.keys()==selected|{'J2102'}
for ref in selected:
 a=af[ref];b=bf[ref];assert a.m_Uuid.AsString()==b.m_Uuid.AsString();assert a.GetValue()==b.GetValue();assert a.GetFPID().GetUniStringLibId()==b.GetFPID().GetUniStringLibId()
 assert {q.GetName():q.GetText()for q in a.GetFields()}=={q.GetName():q.GetText()for q in b.GetFields()}
 pa=lambda f:{q.m_Uuid.AsString():(q.GetNumber(),q.GetNetname(),q.GetPinFunction(),q.GetPinType(),q.GetShape(),q.GetSize().x,q.GetSize().y)for q in f.Pads()};assert pa(a)==pa(b)
 assert b.GetLayer()==p.F_Cu
assert len({q.m_Uuid.AsString()for ref in selected for q in bf[ref].Pads()})==22
old=E.parse(R/'hardware/v10/research/vertical-esim/host/netlist.xml').getroot();new=E.parse(D/'netlist.xml').getroot()
def nodes(root):return{(q.get('ref'),q.get('pin')):(n.get('name'),q.get('pinfunction'),q.get('pintype'))for n in root.findall('./nets/net')for q in n.findall('node')}
a=nodes(old);c=nodes(new);assert {k:v for k,v in a.items()if k[0]in selected}=={k:v for k,v in c.items()if k[0]in selected}
components=lambda root:{q.get('ref'):q for q in root.findall('./components/comp')}
co,cn=components(old),components(new)
for ref in selected:
 for tag in ['value','footprint','datasheet']:assert (co[ref].findtext(tag)or'')==(cn[ref].findtext(tag)or'')
 fields=lambda q:{v.get('name'):v.text or''for v in q.findall('./fields/field')};assert fields(co[ref])==fields(cn[ref]),(ref,fields(co[ref]),fields(cn[ref]))
spec=json.loads((O/'build-check.json').read_text());ports=spec['ports_by_pin'];assert {q.GetNumber():q.GetNetname()for q in bf['J2102'].Pads()}==ports
source_settings=json.loads(source.with_suffix('.kicad_pro').read_text());target_settings=json.loads(target.with_suffix('.kicad_pro').read_text());source_settings.get('meta',{}).pop('filename',None);target_settings.get('meta',{}).pop('filename',None);assert source_settings==target_settings
assert B.GetCopperLayerCount()==4 and abs(p.ToMM(B.GetDesignSettings().GetBoardThickness())-.4)<1e-8
Drc=json.loads((D/'drc.json').read_text());Erc=json.loads((D/'erc.json').read_text());erc=Erc.get('violations',[])or[v for s in Erc.get('sheets',[])for v in s.get('violations',[])];assert not erc;assert not Drc['violations']and not Drc['schematic_parity']and not Drc['unconnected_items']
def graph(board):
 board.BuildConnectivity();nc=board.GetConnectivity();items={q.m_Uuid.AsString():q for q in [q for f in board.GetFootprints()for q in f.Pads()]+list(board.GetTracks())};adj=collections.defaultdict(set);pads={q.m_Uuid.AsString():(f.GetReference(),q.GetNumber(),q.GetNetname())for f in board.GetFootprints()for q in f.Pads()}
 for u,q in items.items():
  for v in [*nc.GetConnectedPads(q),*nc.GetConnectedTracks(q)]:
   if q.GetNetname()==v.GetNetname():w=v.m_Uuid.AsString();adj[u].add(w);adj[w].add(u)
 for zi,z in enumerate(board.Zones()):
  assert z.GetNetname()=='GND'and not z.GetIsRuleArea();l=z.GetLayer();fs=z.GetFilledPolysList(l)
  for i in range(fs.OutlineCount()):
   node='fill_'+str(zi)+'_'+str(i)
   for u,q in items.items():
    if q.GetNetname()!='GND'or not q.IsOnLayer(l):continue
    if isinstance(q,p.PAD):hit=fs.Contains(q.GetPosition(),i) # full pad connection, not thermal assumption
    elif isinstance(q,p.PCB_VIA):
     v=q.GetPosition();r=(q.GetWidth(l)+q.GetDrillValue())/4;hit=sum(bool(fs.Contains(p.VECTOR2I(round(v.x+r*math.cos(k*math.pi/4)),round(v.y+r*math.sin(k*math.pi/4))),i))for k in range(8))>=4
    else:continue
    if hit:adj[u].add(node);adj[node].add(u)
 owner={};groups=[]
 for u in items:
  if u in owner:continue
  todo=[u];seen=set()
  while todo:
   w=todo.pop()
   if w in seen:continue
   seen.add(w);todo.extend(adj[w]-seen)
  k=len(groups)
  for w in seen:owner[w]=k
  groups.append(seen)
 nets=collections.defaultdict(lambda:collections.defaultdict(list))
 for u,(ref,pin,net)in pads.items():nets[net][owner[u]].append(ref+'.'+pin)
 return {net:[sorted(v)for v in sub.values()]for net,sub in nets.items()}
netgroups=graph(B);assert len(netgroups)==7 and all(len(v)==1 for v in netgroups.values()),netgroups
assert B.GetConnectivity().GetUnconnectedCount(False)==0
# Regression witness: a laser-only return leaves the switch's isolated GND
# pocket without a connection to the two lower planes. Refills are never bypassed.
mut=p.LoadBoard(str(target));matches=[v for v in mut.GetTracks()if isinstance(v,p.PCB_VIA)and v.GetNetname()=='GND'and math.hypot(p.ToMM(v.GetPosition().x)-107.7,p.ToMM(v.GetPosition().y)-105.4)<1e-7];assert len(matches)==1;v=matches[0]
v.SetViaType(p.VIATYPE_MICROVIA);v.SetLayerPair(p.F_Cu,p.In1_Cu);v.SetDrill(p.FromMM(.1))
for l in [p.F_Cu,p.In1_Cu,p.In2_Cu,p.B_Cu]:v.SetWidth(l,p.FromMM(.3))
p.ZONE_FILLER(mut).Fill(mut.Zones());bad=graph(mut);assert len(bad['GND'])>1;assert mut.GetConnectivity().GetUnconnectedCount(False)>0
pad=next(q for q in bf['U3'].Pads()if q.GetNumber()=='4');bb=pad.GetBoundingBox();g=box(p.ToMM(bb.GetLeft())-100,p.ToMM(bb.GetTop())-100,p.ToMM(bb.GetRight())-100,p.ToMM(bb.GetBottom())-100);area=Point(7.7,5.4).buffer(.25,resolution=128).intersection(g).area;assert area>0
report={'status':'PASS_STANDALONE_9_REF_POWER_BLADE_7_NETS_WITH_REQUIRED_THROUGH_RETURN_NOT_HOST_INTEGRATION','refs':9,'copied_original_refs':sorted(selected),'original_pin_UUIDs_and_contracts_retained':22,'new_lap_pads':12,'native_ERC':0,'native_DRC':0,'schematic_parity':0,'native_unrouted':0,'native_copper_items':len(B.GetTracks()),'fully_connected_pad_groups_by_net':netgroups,'rules_and_netclasses_unchanged':True,'canonical_native_geometry_sha256':fingerprint(B),'GND_regression_laser_only_instead_of_through_return':{'GND_groups':bad['GND'],'ratsnest':mut.GetConnectivity().GetUnconnectedCount(False),'expected_rejection_detected':True},'U3_GND_via_to_pad4_paste_bbox_overlap_mm2':area,'U3_GND_return_requires_filled_capped_and_assembly_process_qualification':True,'MCAD_height_and_12pin_lap_are_project_assumptions_not_manufacturer_acceptance':True,'source_main_8_original_parts_and_old_copper_NOT_migrated':True,'prototype_NOT_added_to_system_ref_count':True,'physical_test':False,'goal_complete':False}
report['source_sha256']={str(f.relative_to(R)):sha(f)for f in [Path(__file__),R/'scripts/hardware/build_power_blade_prototype.py',R/'scripts/hardware/route_power_blade_prototype.py',R/'scripts/common/kicad_sheet_writer.py',R/'scripts/common/kicad_sexpr.py',R/'scripts/common/vertical_esim_fingerprint.py',source,target,D/'netlist.xml',D/'erc.json',D/'drc.json',O/'build-check.json',O/'route-check.json']}
(O/'native-check.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'])
