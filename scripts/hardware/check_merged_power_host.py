import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Verify exact cross-board component/pin partition; expose remaining copper splits."""
from pathlib import Path
import os,json,math,collections,hashlib,subprocess,shutil,ast,xml.etree.ElementTree as E
import pcbnew as p
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/merged-power-host';H=O/'host';S=R/'hardware/v10/research/sim-host-routing/host';V=R/'hardware/v10/research/vertical-esim';C=R/'hardware/v10/research/merged-sim-power-routing/card';assert not(O/'review-manifest.json').exists();source=S/'rehber-v42-sim-host.kicad_pcb';target=H/'rehber-v45-power-host.kicad_pcb';card=C/'rehber-merged-sim-power-routing.kicad_pcb';sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();selected={'U3','R11','R12','C13','C14','C17','C18','C902'}
old=p.LoadBoard(str(source));new=p.LoadBoard(str(target));cb=p.LoadBoard(str(card));sim=p.LoadBoard(str(V/'card/rehber-vertical-esim.kicad_pcb'));oldfp={f.GetReference():f for b in [old,sim]for f in b.GetFootprints()};newfp={f.GetReference():f for b in [new,cb]for f in b.GetFootprints()};assert len(oldfp)==299 and len(newfp)==301 and set(newfp)-set(oldfp)=={'J2101','J2102'}
def pads(f):return{q.m_Uuid.AsString():(q.GetNumber(),q.GetNetname(),q.GetPinFunction(),q.GetPinType(),q.GetShape(),q.GetSize().x,q.GetSize().y)for q in f.Pads()}
for ref,f in oldfp.items():
 g=newfp[ref];assert f.m_Uuid.AsString()==g.m_Uuid.AsString()and pads(f)==pads(g),ref;assert f.GetValue()==g.GetValue()and f.GetFPID().GetUniStringLibId()==g.GetFPID().GetUniStringLibId();assert{v.GetName():v.GetText()for v in f.GetFields()}=={v.GetName():v.GetText()for v in g.GetFields()}
 if ref not in selected and ref!='J2002'and ref not in {q.GetReference()for q in sim.GetFootprints()}:
  assert f.GetPosition()==g.GetPosition()and f.GetOrientationDegrees()==g.GetOrientationDegrees()and f.GetLayer()==g.GetLayer(),ref
oldids=[q.m_Uuid.AsString()for f in oldfp.values()for q in f.Pads()];newids=[q.m_Uuid.AsString()for f in newfp.values()for q in f.Pads()];assert len(oldids)==len(set(oldids))==1482 and len(newids)==len(set(newids))==1506 and set(oldids)<=set(newids)
def xmlmap(file):
 root=E.parse(file).getroot();nodes={(q.get('ref'),q.get('pin')):(n.get('name'),q.get('pinfunction'),q.get('pintype'))for n in root.findall('./nets/net')for q in n.findall('node')};comps={q.get('ref'):q for q in root.findall('./components/comp')};return nodes,comps
A,ac=xmlmap(V/'host/netlist.xml');B,bc=xmlmap(V/'card/netlist.xml');oldnodes={**A,**B};oldcomps={**ac,**bc};A,ac=xmlmap(H/'netlist.xml');B,bc=xmlmap(C/'netlist.xml');nn={**A,**B};newcomps={**ac,**bc};assert{q:n for q,n in nn.items()if q[0]not in ['J2101','J2102']}==oldnodes
for ref,q in oldcomps.items():
 g=newcomps[ref]
 for tag in ['value','footprint','datasheet']:assert(q.findtext(tag)or'')==(g.findtext(tag)or''),(ref,tag)
 fields=lambda q:{a.get('name'):a.text or''for a in q.findall('./fields/field')};assert fields(q)==fields(g),ref
for pin in map(str,range(1,13)):assert nn['J2101',pin][0]==nn['J2102',pin][0]
assert not[n for(n,pin),v in A.items()if v[0]in ['NRF_MAIN_CT','NRF_MAIN_QOD']]
def copper(b):
 out={}
 for t in b.GetTracks():
  if isinstance(t,p.PCB_VIA):v=('via',t.GetNetname(),t.GetPosition().x,t.GetPosition().y,t.GetDrillValue(),t.GetViaType(),tuple((l,t.GetWidth(l))for l in t.GetLayerSet().Seq()))
  else:v=('track',t.GetNetname(),t.GetStart().x,t.GetStart().y,t.GetEnd().x,t.GetEnd().y,t.GetWidth(),t.GetLayer())
  out[t.m_Uuid.AsString()]=v
 return out
a=copper(old);b=copper(new);assert len(a)==794 and len(b)==704 and all(a[k]==v for k,v in b.items());removed={k:v for k,v in a.items()if k not in b};assert collections.Counter(v[1]for v in removed.values())=={'NRF_MAIN_CT':33,'NRF_MAIN_QOD':57}
def zone_contract(b):
 rows=[]
 for z in b.Zones():
  ps=z.Outline();rings=[]
  for i in range(ps.OutlineCount()):
   ring=ps.COutline(i);rings.append([(ring.CPoint(j).x,ring.CPoint(j).y)for j in range(ring.PointCount())])
  rows.append((z.m_Uuid.AsString(),z.GetIsRuleArea(),z.GetNetname(),list(z.GetLayerSet().Seq()),rings))
 return sorted(rows)
assert zone_contract(old)==zone_contract(new)
# Use the exact same native refill and project rules for the before/after baseline.
ref=H/'source-refilled.kicad_pcb';shutil.copyfile(source.with_suffix('.kicad_pro'),ref.with_suffix('.kicad_pro'));shutil.copyfile(source.with_suffix('.kicad_dru'),ref.with_suffix('.kicad_dru'));p.ZONE_FILLER(old).Fill(old.Zones());p.SaveBoard(str(ref),old);cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli';q=subprocess.run([cli,'pcb','drc','--format','json','-o',str(O/'source-refilled-drc.json'),str(ref)],capture_output=True,text=True,timeout=180);assert q.returncode==0
before=json.loads((O/'source-refilled-drc.json').read_text());after=json.loads((H/'drc.json').read_text());erc=json.loads((H/'erc.json').read_text());ev=[v for s in erc.get('sheets',[])for v in s.get('violations',[])]+erc.get('violations',[]);assert not[v for v in ev if v['severity']=='error']and len(ev)==4;assert not after['schematic_parity'];assert not[v for v in after['violations']if any('J2101'in q['description']for q in v['items'])]
def signature(v):return(v['type'],tuple(sorted(q['uuid']for q in v['items'])))
aa={signature(v):v for v in before['violations']};bb={signature(v):v for v in after['violations']};delta={'removed':collections.Counter(aa[k]['type']for k in aa.keys()-bb.keys()),'added':collections.Counter(bb[k]['type']for k in bb.keys()-aa.keys())}
# Inspect physical pad-group changes separately from unchanged XML intent.
helper=R/'scripts/hardware/check_power_blade_native.py';raw=helper.read_text();tree=ast.parse(raw);fn=ast.get_source_segment(raw,next(q for q in tree.body if isinstance(q,ast.FunctionDef)and q.name=='graph'));fn=fn.replace("assert z.GetNetname()=='GND'and not z.GetIsRuleArea();l=z.GetLayer();fs=z.GetFilledPolysList(l)","if z.GetIsRuleArea():continue\n  assert z.GetNetname()=='GND';l=z.GetLayer();fs=z.GetFilledPolysList(l)");exec(fn,globals())
def projected(board,exclude):
 out={}
 for net,groups in graph(board).items():
  rows=[sorted(q for q in group if q.split('.')[0]not in exclude)for group in groups];out[net]=sorted(q for q in rows if q)
 return{net:rows for net,rows in out.items()if rows}
pa=projected(old,selected);pb=projected(new,{'J2101'});changes={}
for net in sorted(pa.keys()|pb.keys()):
 aa0=pa.get(net,[]);bb0=pb.get(net,[])
 if aa0==bb0:continue
 splits=[v for v in aa0 if sum(bool(set(v)&set(w))for w in bb0)>1];merges=[v for v in bb0 if sum(bool(set(v)&set(w))for w in aa0)>1];changes[net]={'source_groups':len(aa0),'host_groups':len(bb0),'original_groups_split':splits,'original_groups_merged':merges}
configa=json.loads(source.with_suffix('.kicad_pro').read_text());configb=json.loads(target.with_suffix('.kicad_pro').read_text());configa.get('meta',{}).pop('filename',None);configb.get('meta',{}).pop('filename',None);assert configa==configb;assert source.with_suffix('.kicad_dru').read_text().replace('rehber-v42-sim-host','rehber-v45-power-host')==target.with_suffix('.kicad_dru').read_text()
old_erc=json.loads((V/'host/erc.json').read_text());old_ev=[v for sh in old_erc.get('sheets',[])for v in sh.get('violations',[])]+old_erc.get('violations',[]);assert{signature(v)for v in ev}=={signature(v)for v in old_ev}
fp_rows=sorted((f.GetReference(),f.m_Uuid.AsString(),f.GetPosition().x,f.GetPosition().y,f.GetOrientationDegrees(),f.GetLayer(),sorted(pads(f).items()))for f in new.GetFootprints());fingerprint=hashlib.sha256(json.dumps([sorted(b.items()),fp_rows,zone_contract(new)],sort_keys=True,separators=(',',':')).encode()).hexdigest()
report={'status':'PASS_EXACT_ORIGINAL_CIRCUIT_AND_NATIVE_UUID_PARTITION_HOST_LAYOUT_STILL_INCOMPLETE','host_refs':284,'card_refs':17,'old_combined_refs':299,'new_combined_refs':301,'new_ports_only':['J2101','J2102'],'original_unique_pad_contracts_retained_once':1482,'new_unique_port_pads':24,'total_host_card_unique_pads':1506,'migrated_power_refs':sorted(selected),'migrated_power_pad_UUIDs':22,'all_original_XML_pin_function_type_net_and_fields_preserved':True,'remaining704_copper_UUID_geometry_and_nets_unchanged':True,'only_original_CT33_QOD57_copper_removed':True,'all_native_keepouts_zone_outlines_layers_nets_unchanged':True,'retained_pad_copper_group_changes':changes,'source_rules_and_netclasses_NOT_relaxed':True,'host_canonical_native_geometry_sha256':fingerprint,'host_ERC_errors':0,'host_ERC_existing_warnings':4,'host_schematic_parity':0,'new_host_port_selected_DRC':0,'source_refilled_native_DRC':len(before['violations']),'host_native_DRC':len(after['violations']),'DRC_delta_by_type':delta,'source_refilled_unconnected_groups':len(before['unconnected_items']),'host_unconnected_groups':len(after['unconnected_items']),'source_refilled_native_ratsnest':old.GetConnectivity().GetUnconnectedCount(False),'host_native_ratsnest':new.GetConnectivity().GetUnconnectedCount(False),'source_cached_fill_NOT_used_for_comparison':True,'baseline_DRC_uses_matching_local_libraries_and_dru':True,'circuit_intent_preserved_does_NOT_mean_old_copper_connections_preserved':True,'host_port_to_net_routes_flex_and_current_NOT_qualified':True,'main_camera_cut_and_remaining_layout_NOT_done':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):sha(f)for f in [Path(__file__),helper,source.with_suffix('.kicad_pro'),target.with_suffix('.kicad_pro'),source.with_suffix('.kicad_dru'),target.with_suffix('.kicad_dru'),V/'host/erc.json',source,card,V/'card/rehber-vertical-esim.kicad_pcb',target,H/'netlist.xml',H/'erc.json',H/'drc.json',V/'host/netlist.xml',V/'card/netlist.xml',C/'netlist.xml',O/'source-refilled-drc.json',O/'build-check.json',O/'port-placement-check.json']}};(O/'native-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
