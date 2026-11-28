import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Original15-part/two-port contract, six-layer copper connectivity and fault witness."""
from pathlib import Path
import os,json,math,hashlib,collections,ast,subprocess,xml.etree.ElementTree as E
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/merged-native-'+k.lower())
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
import pcbnew as p
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/merged-sim-power-routing';D=O/'card';assert not(O/'review-manifest.json').exists();name='rehber-merged-sim-power-routing';target=D/(name+'.kicad_pcb');sources=[R/'hardware/v10/research/vertical-esim/card/rehber-vertical-esim.kicad_pcb',R/'hardware/v10/research/power-blade-prototype/card/rehber-power-blade.kicad_pcb'];sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli'
for label,args in [('netlist',['sch','export','netlist','--format','kicadxml','-o',str(D/'netlist.xml'),str(target.with_suffix('.kicad_sch'))]),('erc',['sch','erc','--format','json','-o',str(D/'erc.json'),str(target.with_suffix('.kicad_sch'))]),('drc',['pcb','drc','--format','json','--schematic-parity','-o',str(D/'drc.json'),str(target)])]:
 q=subprocess.run([cli,*args],capture_output=True,text=True,timeout=120);(O/(label+'.log')).write_text(q.stdout+q.stderr);assert q.returncode==0,(label,q.stdout,q.stderr)
boards=[p.LoadBoard(str(f))for f in sources];old={f.GetReference():f for b in boards for f in b.GetFootprints()};b=p.LoadBoard(str(target));new={f.GetReference():f for f in b.GetFootprints()};assert old.keys()==new.keys()and len(new)==17
padcontract=lambda f:{q.m_Uuid.AsString():(q.GetNumber(),q.GetNetname(),q.GetPinFunction(),q.GetPinType(),q.GetShape(),q.GetSize().x,q.GetSize().y)for q in f.Pads()}
for ref,f in old.items():
 g=new[ref];assert f.m_Uuid.AsString()==g.m_Uuid.AsString();assert f.GetValue()==g.GetValue();assert f.GetFPID().GetUniStringLibId()==g.GetFPID().GetUniStringLibId();assert{q.GetName():q.GetText()for q in f.GetFields()}=={q.GetName():q.GetText()for q in g.GetFields()};assert padcontract(f)==padcontract(g),ref
 assert g.GetLayer()==(p.B_Cu if ref in ['J2002','J2102']else p.F_Cu)
assert len({q.m_Uuid.AsString()for f in b.GetFootprints()for q in f.Pads()})==62
un=p.LoadBoard(str(D/'unrouted.kicad_pcb'));u={f.GetReference():f for f in un.GetFootprints()}
for ref,f in new.items():
 assert f.GetPosition()==u[ref].GetPosition()and f.GetOrientationDegrees()==u[ref].GetOrientationDegrees()and f.GetLayer()==u[ref].GetLayer()
assert b.GetCopperLayerCount()==6 and abs(p.ToMM(b.GetDesignSettings().GetBoardThickness())-.4)<1e-8
A=json.loads(sources[1].with_suffix('.kicad_pro').read_text());B=json.loads(target.with_suffix('.kicad_pro').read_text());A.get('meta',{}).pop('filename',None);B.get('meta',{}).pop('filename',None);assert A==B
selected=set(new);oldnodes={};oldcomponents={}
for f in sources:
 root=E.parse(f.parent/'netlist.xml').getroot()
 oldnodes.update({(q.get('ref'),q.get('pin')):(n.get('name'),q.get('pinfunction'),q.get('pintype'))for n in root.findall('./nets/net')for q in n.findall('node')if q.get('ref')in selected});oldcomponents.update({q.get('ref'):q for q in root.findall('./components/comp')if q.get('ref')in selected})
root=E.parse(D/'netlist.xml').getroot();nn={(q.get('ref'),q.get('pin')):(n.get('name'),q.get('pinfunction'),q.get('pintype'))for n in root.findall('./nets/net')for q in n.findall('node')if q.get('ref')in selected};assert oldnodes==nn
for q in root.findall('./components/comp'):
 ref=q.get('ref')
 if ref not in selected:continue
 for tag in ['value','footprint','datasheet']:assert(q.findtext(tag)or'')==(oldcomponents[ref].findtext(tag)or'')
 fields=lambda v:{e.get('name'):e.text or''for e in v.findall('./fields/field')};assert fields(q)==fields(oldcomponents[ref])
drc=json.loads((D/'drc.json').read_text());erc=json.loads((D/'erc.json').read_text());ev=erc.get('violations',[])or[v for s in erc.get('sheets',[])for v in s.get('violations',[])];assert not ev;assert not drc['violations']and not drc['schematic_parity']and not drc['unconnected_items'],drc
# Existing pure graph includes every filled copper layer, including new In3/In4.
helper=R/'scripts/hardware/check_power_blade_native.py';tree=ast.parse(helper.read_text());exec(compile(ast.Module(body=[v for v in tree.body if isinstance(v,ast.FunctionDef)and v.name=='graph'],type_ignores=[]),str(helper),'exec'));groups=graph(b);functional={k:v for k,v in groups.items()if not k.startswith('unconnected-')};nc={k:v for k,v in groups.items()if k.startswith('unconnected-')};assert len(functional)==11 and len(nc)==3 and all(len(v)==1 for v in groups.values()),groups;assert b.GetConnectivity().GetUnconnectedCount(False)==0;assert not[t for t in b.GetTracks()if t.GetNetname().startswith('unconnected-')]
route=json.loads((O/'route-check.json').read_text());escape=next(q for q in route['component_laser_escape_paste_cases']if q['ref']=='C930'and q['pin']=='1')['microvia_mm'];bad=p.LoadBoard(str(target));matches=[q for q in bad.GetTracks()if isinstance(q,p.PCB_VIA)and q.GetViaType()==p.VIATYPE_MICROVIA and q.IsOnLayer(p.In1_Cu)and q.IsOnLayer(p.In2_Cu)and not q.IsOnLayer(p.F_Cu)and q.GetNetname()=='ESIM_RST'and math.dist([p.ToMM(q.GetPosition().x)-100,p.ToMM(q.GetPosition().y)-100],escape)<1e-7];assert len(matches)==1;bad.Remove(matches[0]);p.ZONE_FILLER(bad).Fill(bad.Zones());badgroups=graph(bad);assert len(badgroups['ESIM_RST'])>1 and bad.GetConnectivity().GetUnconnectedCount(False)>0
# Include every real copper layer and via type, not a four-layer-only digest.
layers=[p.F_Cu,p.In1_Cu,p.In2_Cu,p.In3_Cu,p.In4_Cu,p.B_Cu];xy=lambda v:[int(v.x),int(v.y)];rows=[]
for f in b.GetFootprints():
 for q in f.Pads():rows.append(['pad',f.GetReference(),q.m_Uuid.AsString(),q.GetNumber(),q.GetNetname(),xy(q.GetPosition()),xy(q.GetSize()),round(q.GetOrientationDegrees()%360,6),list(q.GetLayerSet().Seq()),q.GetShape()])
for t in b.GetTracks():
 if isinstance(t,p.PCB_VIA):rows.append(['via',t.GetNetname(),xy(t.GetPosition()),t.GetViaType(),t.GetDrillValue(),[(l,t.GetWidth(l))for l in layers if t.IsOnLayer(l)]])
 else:rows.append(['track',t.GetNetname(),t.GetLayer(),sorted([xy(t.GetStart()),xy(t.GetEnd())]),t.GetWidth()])
for q in b.GetDrawings():
 if q.GetLayer()==p.Edge_Cuts:rows.append(['edge',q.GetShape(),sorted([xy(q.GetStart()),xy(q.GetEnd())])])
fingerprint=hashlib.sha256(json.dumps(sorted(rows,key=lambda v:json.dumps(v)),separators=(',',':')).encode()).hexdigest();types=collections.Counter(str(t.GetViaType())for t in b.GetTracks()if isinstance(t,p.PCB_VIA))
parent=R/'hardware/v10/research/merged-sim-power-placement';assert sha(D/'unrouted.kicad_pcb')==sha(parent/'card/unrouted.kicad_pcb');inherited=json.loads((parent/'mechanical-check.json').read_text());assert all(sha(R/f)==h for f,h in inherited['source_sha256'].items())
report={'status':'PASS_17_REF_62_PAD_11_FUNCTIONAL_NET_MERGED_CARD_NOT_HOST_INTEGRATION','native_refs':17,'original_component_refs':sorted(selected-{'J2002','J2102'}),'original_component_pad_UUIDs_and_contracts':42,'matched_port_pad_UUIDs_and_contracts':20,'source_values_fields_and_FPIDs_preserved':True,'original3_NC_nets_preserved_and_not_routed':nc,'native_ERC':0,'native_DRC':0,'schematic_parity':0,'native_unrouted':0,'native_copper_items':len(b.GetTracks()),'via_types_native_enum_counts':dict(types),'copper_layers':6,'target_thickness_mm':.4,'source_rules_and_netclasses_NOT_relaxed':True,'six_layer_canonical_geometry_sha256':fingerprint,'functional_pad_groups':functional,'fault_witness_remove_C930_inner_stack':{'groups':badgroups['ESIM_RST'],'ratsnest':bad.GetConnectivity().GetUnconnectedCount(False),'missing_connection_detected':True},'physical_component_placements_equal_4layer_unrouted_MCAD_input':True,'parent_mechanical_source_hashes_verified':True,'native_via_span_counts':dict(collections.Counter('/'.join(b.GetLayerName(l)for l in layers if t.IsOnLayer(l))for t in b.GetTracks()if isinstance(t,p.PCB_VIA))),'microvia_paste_overlap_filled_capped_lamination_current_RF_NOT_qualified':True,'new_B_side_port_flex_and_main_host_migration_NOT_done':True,'prototype_NOT_added_to_system_reference_count':True,'physical_test':False,'goal_complete':False}
report['source_sha256']={str(f.relative_to(R)):sha(f)for f in [Path(__file__),helper,R/'scripts/hardware/solve_merged_sim_power_placement.py',R/'scripts/hardware/build_merged_sim_power_schematic.py',R/'scripts/hardware/route_merged_sim_power_v44.py',R/'scripts/hardware/finish_merged_sim_power_v44.py',O/'cleanup-check.json',*sources,*[f.parent/'netlist.xml'for f in sources],D/'unrouted.kicad_pcb',target,D/'netlist.xml',D/'erc.json',D/'drc.json',R/'hardware/v10/research/merged-sim-power-placement/placement-solution.json',R/'hardware/v10/research/merged-sim-power-placement/schematic-build.json',O/'build-check.json',O/'route-check.json']};(O/'native-check.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'])
