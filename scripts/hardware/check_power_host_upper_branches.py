import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent pad contracts, layer clearance, selected branch graphs and fault witnesses."""
from pathlib import Path
import json,collections,subprocess,math,shutil,ast,hashlib,xml.etree.ElementTree as E
import pcbnew as p
from shapely.geometry import Point,LineString,box,Polygon
from shapely.ops import unary_union
from power_host_native_utils import sha,partition,copper,erase_copper
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/power-host-routing';H=O/'host';S=R/'hardware/v10/research/merged-power-host';assert not(O/'review-manifest.json').exists();source=S/'host/rehber-v45-power-host.kicad_pcb';target=H/'rehber-v46-power-host.kicad_pcb';b=p.LoadBoard(str(target));old=p.LoadBoard(str(source));a={f.GetReference():f for f in old.GetFootprints()};bb={f.GetReference():f for f in b.GetFootprints()};assert a.keys()==bb.keys()and len(a)==284
def pad_contract(f):return{q.m_Uuid.AsString():(q.GetNumber(),q.GetNetname(),q.GetPinFunction(),q.GetPinType(),q.GetShape(),q.GetSize().x,q.GetSize().y,q.GetPosition().x,q.GetPosition().y,q.GetOrientationDegrees(),list(q.GetLayerSet().Seq()))for q in f.Pads()}
for ref,f in a.items():
 g=bb[ref];assert f.m_Uuid.AsString()==g.m_Uuid.AsString()and pad_contract(f)==pad_contract(g);assert f.GetPosition()==g.GetPosition()and f.GetOrientationDegrees()==g.GetOrientationDegrees()and f.GetLayer()==g.GetLayer();assert f.GetValue()==g.GetValue()and f.GetFPID().GetUniStringLibId()==g.GetFPID().GetUniStringLibId();assert{q.GetName():q.GetText()for q in f.GetFields()}=={q.GetName():q.GetText()for q in g.GetFields()}
cl=json.loads((O/'cleanup-check.json').read_text());orphan=json.loads((O/'orphan-check.json').read_text());route=json.loads((O/'routing-check.json').read_text());removed={q['uuid']for q in cl['removed_source_copper']}|{u for q in orphan['removed_components']for u in q['removed_copper_UUIDs']};oldcu=copper(old);newcu=copper(b);newids=set(route['new_copper_UUIDs']);assert len(removed)==236 and len(newids)==44 and len(newcu)==512;assert set(oldcu)-set(newcu)==removed and set(newcu)-set(oldcu)==newids and all(newcu[k]==v for k,v in oldcu.items()if k not in removed)
def config(f):
 v=json.loads(f.read_text());v.get('meta',{}).pop('filename',None);return v
assert config(source.with_suffix('.kicad_pro'))==config(target.with_suffix('.kicad_pro'));assert source.with_suffix('.kicad_dru').read_text().replace('rehber-v45-power-host','rehber-v46-power-host')==target.with_suffix('.kicad_dru').read_text()
cli='/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli'
for label,args in [('netlist',['sch','export','netlist','--format','kicadxml','-o',str(H/'netlist.xml'),str(target.with_suffix('.kicad_sch'))]),('erc',['sch','erc','--format','json','-o',str(H/'erc.json'),str(target.with_suffix('.kicad_sch'))])]:
 q=subprocess.run([cli,*args],capture_output=True,text=True,timeout=180);(H/(label+'.log')).write_text(q.stdout+q.stderr);assert q.returncode==0
def xml_contract(file):
 root=E.parse(file).getroot();nodes={(q.get('ref'),q.get('pin')):(n.get('name'),q.get('pinfunction'),q.get('pintype'))for n in root.findall('./nets/net')for q in n.findall('node')};fields={q.get('ref'):(q.findtext('value'),q.findtext('footprint'),q.findtext('datasheet'),{v.get('name'):v.text or''for v in q.findall('./fields/field')})for q in root.findall('./components/comp')};return nodes,fields
assert xml_contract(H/'netlist.xml')==xml_contract(S/'host/netlist.xml')
helper=R/'scripts/hardware/check_merged_power_host.py';tree=ast.parse(helper.read_text());exec(compile(ast.Module(body=[q for q in tree.body if isinstance(q,ast.FunctionDef)and q.name=='zone_contract'],type_ignores=[]),str(helper),'exec'));assert zone_contract(old)==zone_contract(b)
assert b.GetCopperLayerCount()==old.GetCopperLayerCount()==4 and b.GetDesignSettings().GetBoardThickness()==old.GetDesignSettings().GetBoardThickness()
edges=lambda board:sorted((q.m_Uuid.AsString(),q.GetShape(),q.GetStart().x,q.GetStart().y,q.GetEnd().x,q.GetEnd().y,q.GetWidth())for q in board.GetDrawings()if q.GetLayer()==p.Edge_Cuts);assert edges(old)==edges(b)
erc=json.loads((H/'erc.json').read_text());ev=[q for s in erc.get('sheets',[])for q in s.get('violations',[])]+erc.get('violations',[]);assert len(ev)==4 and not[q for q in ev if q['severity']=='error'];drc=json.loads((O/'upper-final-drc.json').read_text());full=json.loads((O/'upper-attempt-all-tracks.json').read_text());assert not drc['schematic_parity']and not[q for q in full['violations']if any(t['uuid']in newids for t in q['items'])]
# Independent conservative rectangle/capsule clearance screen on each real layer.
layers=[p.F_Cu,p.In1_Cu,p.In2_Cu,p.B_Cu];xy=lambda v:(p.ToMM(v.x),p.ToMM(v.y));tracks=list(b.GetTracks());pads=[q for f in b.GetFootprints()for q in f.Pads()]
def shape(t,l):
 if isinstance(t,p.PAD):
  z=t.GetBoundingBox();return box(p.ToMM(z.GetLeft()),p.ToMM(z.GetTop()),p.ToMM(z.GetRight()),p.ToMM(z.GetBottom()))
 if isinstance(t,p.PCB_VIA):return Point(xy(t.GetPosition())).buffer(p.ToMM(t.GetWidth(l))/2,resolution=64)
 return LineString([xy(t.GetStart()),xy(t.GetEnd())]).buffer(p.ToMM(t.GetWidth())/2,resolution=64)
clearances=[];hole_margins=[]
for t in tracks:
 if t.m_Uuid.AsString()not in newids:continue
 for l in layers:
  if not t.IsOnLayer(l):continue
  foreign=unary_union([shape(q,l)for q in [*pads,*tracks]if q.GetNetname()!=t.GetNetname()and q.IsOnLayer(l)]);d=shape(t,l).distance(foreign);assert d>=.19999,(t.GetNetname(),b.GetLayerName(l),d);clearances.append(d)
 if isinstance(t,p.PCB_VIA):
  for q in tracks:
   if not isinstance(q,p.PCB_VIA)or q.m_Uuid.AsString()==t.m_Uuid.AsString()or not any(t.IsOnLayer(l)and q.IsOnLayer(l)for l in layers):continue
   margin=math.dist(xy(t.GetPosition()),xy(q.GetPosition()))-(p.ToMM(t.GetDrillValue())+p.ToMM(q.GetDrillValue()))/2;assert margin>=.24999,margin;hole_margins.append(margin)
# Check every applicable native track/via keepout directly as well as the DRC report.
keepout_gaps=[];keepouts=[]
for owner,zs in [('BOARD',b.Zones())]+[(f.GetReference(),f.Zones())for f in b.GetFootprints()]:
 for z in zs:
  if not z.GetIsRuleArea():continue
  ps=z.Outline()
  for i in range(ps.OutlineCount()):
   ring=ps.COutline(i);keepouts.append((owner,z,Polygon([(p.ToMM(ring.CPoint(j).x),p.ToMM(ring.CPoint(j).y))for j in range(ring.PointCount())])))
for t in tracks:
 if t.m_Uuid.AsString()not in newids:continue
 for owner,z,g in keepouts:
  forbidden=z.GetDoNotAllowVias()if isinstance(t,p.PCB_VIA)else z.GetDoNotAllowTracks()
  if not forbidden:continue
  for l in layers:
   if t.IsOnLayer(l)and z.IsOnLayer(l):
    gap=shape(t,l).distance(g);assert gap>=.19999,(owner,t.GetNetname(),gap);keepout_gaps.append(gap)
pg=partition(b);before=p.LoadBoard(str(O/'orphan-cleaned-host.kicad_pcb'));base=partition(before);assert all(any(set(g)<=set(h)for h in pg[net])for net,groups in base.items()for g in groups)
def together(groups,net,refs):return any(set(refs)<=set(g)for g in groups[net])
assert together(pg,'PRE_3V8',['J2101.1','J2101.2','J1901.3']);assert together(pg,'NRF_MAIN_3V8',['J2101.5','J2101.6','FB901.1']);assert together(pg,'NRF_MAIN_PG',['J2101.11','R13.1']);assert together(pg,'GND',['J2101.'+n for n in ['3','4','7','8','10','12']]+['J1901.'+n for n in ['1','4','14','15']]+['U901.105'])
# Real missing feed and missing return witnesses, not a net-name-only test.
spec_by_id=dict(zip(route['new_copper_UUIDs'],route['new_geometry_specs']));feed=next(u for u,s in spec_by_id.items()if s[0]=='track'and s[1]=='PRE_3V8'and s[2]==p.In2_Cu);ret=next(u for u,s in spec_by_id.items()if s[0]=='via'and s[1]=='GND'and s[2]==[26.75,6.0]);witness=[]
for label,uid,net,nodes in [('PRE_health_feed',feed,'PRE_3V8',['J2101.1','J1901.3']),('power_ground_return',ret,'GND',['J2101.3','U901.105'])]:
 f=O/(label+'-fault.kicad_pcb');f.write_text(erase_copper(target.read_text(),{uid}));mut=p.LoadBoard(str(f));p.ZONE_FILLER(mut).Fill(mut.Zones());groups=partition(mut);assert not together(groups,net,nodes);p.SaveBoard(str(f),mut);witness.append({'removed':label,'uid':uid,'required_branch_split_detected':True,'fault_board_sha256':sha(f),'native_ratsnest':mut.GetConnectivity().GetUnconnectedCount(False)})
assert not together(pg,'NRF_MAIN_REQ',['J2101.9','U201.D8'])and not together(pg,'NRF_MAIN_PG',['J2101.11','U201.B6'])and not together(pg,'PRE_3V8',['J2101.1','U2.E2'])
cu_bounds=[]
for t in tracks:
 if t.m_Uuid.AsString()not in newids:continue
 g=shape(t,t.GetLayer());cu_bounds.append(g.bounds)
body_bounds=[[min(v[i]for v in cu_bounds)-100 for i in [0,1]],[max(v[i]for v in cu_bounds)-100 for i in [2,3]]];assert 0<=body_bounds[0][0]<body_bounds[1][0]<=47 and 0<=body_bounds[0][1]<body_bounds[1][1]<=41
unrouted_coordinates={ref+'.'+pin:[p.ToMM(next(q for q in bb[ref].Pads()if q.GetNumber()==pin).GetPosition().x)-100,p.ToMM(next(q for q in bb[ref].Pads()if q.GetNumber()==pin).GetPosition().y)-100]for ref,pin in [('U201','D8'),('U201','B6'),('U2','E2')]}
fp_rows=sorted((f.GetReference(),f.m_Uuid.AsString(),f.GetPosition().x,f.GetPosition().y,f.GetOrientationDegrees(),f.GetLayer(),sorted(pad_contract(f).items()))for f in b.GetFootprints());canonical=hashlib.sha256(json.dumps([sorted(newcu.items()),fp_rows,zone_contract(b),edges(b)],sort_keys=True,separators=(',',':')).encode()).hexdigest()
fingerprint=sha(target);report={'status':'PASS_LOCAL_UPPER_BRANCHES_AND_FAULT_WITNESSES_HOST_LAYOUT_STILL_INCOMPLETE','host_refs':284,'host_pad_count':sum(len(list(f.Pads()))for f in b.GetFootprints()),'all_original_footprint_pad_contracts_fields_and_poses_unchanged':True,'source_copper':704,'dangling_copper_removed':163,'introduced_nonGND_unanchored_copper_removed':73,'remaining_original_copper_unchanged':468,'new_copper':44,'final_copper':512,'native_ERC_errors_warnings':[0,4],'native_whole_DRC':len(drc['violations']),'native_whole_ratsnest':b.GetConnectivity().GetUnconnectedCount(False),'native_new_copper_DRC_all_track_errors':0,'new_copper_min_foreign_clearance_mm':min(clearances),'new_via_min_hole_gap_mm':min(hole_margins),'new_copper_min_track_via_keepout_gap_mm':min(keepout_gaps),'all_applicable_board_and_footprint_rule_areas_geometrically_screened':True,'old_pad_groups_NO_splits':True,'local_power_and_return_branches':route['goals'],'fault_witnesses':witness,'unrouted_offbody_MCU_REQ_PG_and_lower_buck_feed_confirmed':True,'branch_pad_groups':{n:pg[n]for n in ['PRE_3V8','NRF_MAIN_3V8','NRF_MAIN_REQ','NRF_MAIN_PG']},'schematic_XML_pin_contracts_and_fields_unchanged':True,'all_source_keepouts_zone_outlines_and_board_edges_unchanged':True,'new_copper_body_XY_bounds_mm':body_bounds,'unrouted_endpoint_body_XY_mm':unrouted_coordinates,'main_hardware_and_full_enclosure_NOT_qualified':True,'physical_test':False,'goal_complete':False,'native_target_sha256':fingerprint,'canonical_footprints_conductors_zone_outlines_sha256':canonical,'source_sha256':{str(f.relative_to(R)):sha(f)for f in [Path(__file__),helper,S/'host/netlist.xml',R/'scripts/common/power_host_native_utils.py',R/'scripts/hardware/check_power_blade_native.py',source,target,source.with_suffix('.kicad_pro'),target.with_suffix('.kicad_pro'),source.with_suffix('.kicad_dru'),target.with_suffix('.kicad_dru'),H/'netlist.xml',H/'erc.json',O/'cleanup-check.json',O/'orphan-check.json',O/'routing-check.json',O/'upper-final-drc.json',O/'upper-attempt-all-tracks.json']}};(O/'native-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:report[k]for k in ['status','native_whole_DRC','native_whole_ratsnest','new_copper_min_foreign_clearance_mm','new_via_min_hole_gap_mm','fault_witnesses']},indent=2))
