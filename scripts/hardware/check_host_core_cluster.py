import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent real-v48 geometry, library, pin contracts, MPN and old-connectivity audit."""
from pathlib import Path
import json,math,copy,ast,collections,xml.etree.ElementTree as E
import pcbnew as p
from shapely.geometry import box,Point,LineString,Polygon
from shapely.ops import unary_union,polygonize
from power_host_native_utils import sha,copper,partition
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/host-core-cluster';H=O/'host';assert not(O/'review-manifest.json').exists();source=R/'hardware/v10/research/host-mcu-inside/host/rehber-v47-mcu-inside.kicad_pcb';target=H/'rehber-v48-core-cluster.kicad_pcb';a=p.LoadBoard(str(source));b=p.LoadBoard(str(target));af={f.GetReference():f for f in a.GetFootprints()};fs={f.GetReference():f for f in b.GetFootprints()};specfile=O/'component-candidates.json';spec={q['ref']:q for q in json.loads(specfile.read_text())['parts']};assert len(af)==len(fs)==284 and af.keys()==fs.keys()and len(spec)==16;xy=lambda v:(p.ToMM(v.x)-100,p.ToMM(v.y)-100)
def contract(f):return{q.m_Uuid.AsString():(q.GetNumber(),q.GetNetname(),q.GetPinFunction(),q.GetPinType())for q in f.Pads()}
def geos(f):return{q.m_Uuid.AsString():(q.GetPosition().x,q.GetPosition().y,q.GetOrientationDegrees(),q.GetShape(),q.GetSize().x,q.GetSize().y,list(q.GetLayerSet().Seq()))for q in f.Pads()}
for ref,f in af.items():
 g=fs[ref];assert f.m_Uuid.AsString()==g.m_Uuid.AsString()and contract(f)==contract(g)
 if ref=='U201':
  assert f.GetValue()==g.GetValue()and f.GetFPID().GetUniStringLibId()==g.GetFPID().GetUniStringLibId()and {q.GetName():q.GetText()for q in f.GetFields()}=={q.GetName():q.GetText()for q in g.GetFields()}
  assert f.GetLayer()==g.GetLayer()==p.B_Cu and f.GetOrientationDegrees()==g.GetOrientationDegrees();dq=g.GetPosition()-f.GetPosition();oldpads={q.m_Uuid.AsString():q for q in f.Pads()}
  for q in g.Pads():
   v=oldpads[q.m_Uuid.AsString()];assert q.GetPosition()==v.GetPosition()+dq and q.GetSize()==v.GetSize()and q.GetShape()==v.GetShape()and list(q.GetLayerSet().Seq())==list(v.GetLayerSet().Seq())
 elif ref not in spec:
  assert geos(f)==geos(g)and f.GetPosition()==g.GetPosition()and f.GetOrientationDegrees()==g.GetOrientationDegrees()and f.GetLayer()==g.GetLayer();assert f.GetValue()==g.GetValue()and f.GetFPID().GetUniStringLibId()==g.GetFPID().GetUniStringLibId();assert{q.GetName():q.GetText()for q in f.GetFields()}=={q.GetName():q.GetText()for q in g.GetFields()}
assert copper(a)==copper(b)and len(b.GetTracks())==512
helper=R/'scripts/hardware/check_merged_power_host.py';tree=ast.parse(helper.read_text());exec(compile(ast.Module(body=[q for q in tree.body if isinstance(q,ast.FunctionDef)and q.name=='zone_contract'],type_ignores=[]),str(helper),'exec'));assert zone_contract(a)==zone_contract(b)
def config(f):
 d=json.loads(f.read_text());d.get('meta',{}).pop('filename',None);return d
assert config(source.with_suffix('.kicad_pro'))==config(target.with_suffix('.kicad_pro'));assert source.with_suffix('.kicad_dru').read_text().replace('rehber-v47-mcu-inside','rehber-v48-core-cluster')==target.with_suffix('.kicad_dru').read_text();assert b.GetCopperLayerCount()==a.GetCopperLayerCount()==4 and b.GetDesignSettings().GetBoardThickness()==a.GetDesignSettings().GetBoardThickness()
edges=lambda z:sorted((q.m_Uuid.AsString(),q.GetShape(),q.GetStart().x,q.GetStart().y,q.GetEnd().x,q.GetEnd().y,q.GetWidth())for q in z.GetDrawings()if q.GetLayer()==p.Edge_Cuts);assert edges(a)==edges(b)
xmlsource=R/'hardware/v10/research/power-host-routing/host/netlist.xml'
def nodes(file):return{(q.get('ref'),q.get('pin')):(n.get('name'),q.get('pinfunction'),q.get('pintype'))for n in E.parse(file).getroot().findall('./nets/net')for q in n.findall('node')}
assert nodes(xmlsource)==nodes(H/'netlist.xml');components={q.get('ref'):q for q in E.parse(H/'netlist.xml').getroot().findall('./components/comp')}
# Normalize copies on F at0deg, verify exact real library land sizes and geometry.
temps=[];lib_files=[]
for ref,s in spec.items():
 f=fs[ref];temp=p.BOARD();g=f.Duplicate();temp.Add(g);temps.append(temp)
 if g.GetLayer()==p.B_Cu:g.Flip(g.GetPosition(),False)
 g.SetOrientation(p.EDA_ANGLE(0,p.DEGREES_T));g.SetPosition(p.VECTOR2I(0,0));lib=p.FootprintLoad(str(H/'RehberCore48.pretty'),s['lib']);assert lib is not None;lib_files.append(H/'RehberCore48.pretty'/(s['lib']+'.kicad_mod'))
 def lands(fp):return sorted((q.GetNumber(),q.GetPosition().x,q.GetPosition().y,q.GetSize().x,q.GetSize().y,q.GetShape(),list(q.GetLayerSet().Seq()))for q in fp.Pads())
 assert lands(g)==lands(lib),(ref,lands(g),lands(lib));assert all(not x.GetText().startswith('REVIEW')for x in f.GetFields());assert f.GetFPID().GetUniStringLibId()=='RehberCore48:'+s['lib']
 le,wi,gap=s['land'];assert all(abs(p.ToMM(q.GetSize().x)-le)<1e-6 and abs(p.ToMM(q.GetSize().y)-wi)<1e-6 for q in g.Pads());ps=sorted(p.ToMM(q.GetPosition().x)for q in g.Pads());assert abs(ps[1]-ps[0]-le-gap)<1e-6
 limits=([.25,.35],[.20,.30],[.25,.35])if s['capacity_uF']==.1 else([.30,.50],[.35,.45],[.40,.60]);assert limits[0][0]<=gap<=limits[0][1]and limits[1][0]<=le<=limits[1][1]and limits[2][0]<=wi<=limits[2][1]
 fields={q.GetName():q.GetText()for q in f.GetFields()};c=components[ref];xf={q.get('name'):q.text for q in c.findall('./fields/field')};assert fields['MPN']==xf['MPN']==s['MPN']and fields['Manufacturer']==xf['Manufacturer']=='TDK';assert fields['Qualification']==xf['Qualification']==s['qualification'];assert c.findtext('value')==f.GetValue()==s['value']and c.findtext('footprint')==f.GetFPID().GetUniStringLibId()and c.findtext('datasheet')==fields['Datasheet']==s['datasheet']
board=unary_union(list(polygonize([LineString([xy(q.GetStart()),xy(q.GetEnd())])for q in b.GetDrawings()if q.GetLayer()==p.Edge_Cuts])));courts={}
for ref,f in fs.items():
 gs=[q.GetBoundingBox()for q in f.GraphicalItems()if q.GetLayer()==(p.F_CrtYd if f.GetLayer()==p.F_Cu else p.B_CrtYd)]or[f.GetBoundingBox(False,False)];courts[ref]=box(min(p.ToMM(q.GetLeft())-100 for q in gs),min(p.ToMM(q.GetTop())-100 for q in gs),max(p.ToMM(q.GetRight())-100 for q in gs),max(p.ToMM(q.GetBottom())-100 for q in gs))
gaps=[];clearance=[];pairs=[('A1','C202'),('B18','C1101'),('J1','C1102'),('K16','C1103'),('C1','C1104'),('A11','C1105'),('C17','C1106'),('J17','C1107'),('J17','C1108'),('H16','C1109'),('H16','C1110'),('A17','C1111'),('K2','C1112'),('A17','C1113'),('K2','C1114'),('G17','C211')];distances=[]
for ref in spec:
 f=fs[ref];g=courts[ref];assert board.buffer(-.2).covers(g)
 if f.GetLayer()==p.F_Cu:assert g.distance(box(23.8,3.6,45,18.6))>=.04999
 for r,t in courts.items():
  if r!=ref and fs[r].GetLayer()==f.GetLayer():d=g.distance(t);assert d>=.04999,(ref,r,d);gaps.append(d)
 for z in[*b.Zones(),*[z for ff in fs.values()for z in ff.Zones()]]:
  if z.GetIsRuleArea()and z.IsOnLayer(f.GetLayer())and z.GetDoNotAllowPads():
   for i in range(z.Outline().OutlineCount()):
    r=z.Outline().COutline(i);q=Polygon([xy(r.CPoint(k))for k in range(r.PointCount())]);assert g.distance(q)>=.04999
 for q in f.Pads():
  z=q.GetBoundingBox();gq=box(p.ToMM(z.GetLeft())-100,p.ToMM(z.GetTop())-100,p.ToMM(z.GetRight())-100,p.ToMM(z.GetBottom())-100);obs=[]
  for ff in fs.values():
   if ff.GetReference()==ref:continue
   for pp in ff.Pads():
    if pp.IsOnLayer(f.GetLayer())and pp.GetNetname()!=q.GetNetname():
     z=pp.GetBoundingBox();obs.append(box(p.ToMM(z.GetLeft())-100,p.ToMM(z.GetTop())-100,p.ToMM(z.GetRight())-100,p.ToMM(z.GetBottom())-100))
  for t in b.GetTracks():
   if t.IsOnLayer(f.GetLayer())and t.GetNetname()!=q.GetNetname():obs.append(Point(xy(t.GetPosition())).buffer(p.ToMM(t.GetWidth(f.GetLayer()))/2)if isinstance(t,p.PCB_VIA)else LineString([xy(t.GetStart()),xy(t.GetEnd())]).buffer(p.ToMM(t.GetWidth())/2))
  d=gq.distance(unary_union(obs));assert d>=.19999,(ref,d);clearance.append(d)
for ball,ref in pairs:
 q=next(q for q in fs[ref].Pads()if q.GetNumber()=='1');ballpad=next(q for q in fs['U201'].Pads()if q.GetNumber()==ball);assert q.GetNetname()==ballpad.GetNetname();d=sum(abs(c-v)for c,v in zip(xy(q.GetPosition()),xy(ballpad.GetPosition())));assert d<=1.498001,(ref,d);distances.append({'ref':ref,'ball':ball,'net':q.GetNetname(),'projected_L1_mm':d})
pre=partition(a);post=partition(b);assert all(any(set(g)<=set(h)for h in post[n])for n,groups in pre.items()for g in groups)
# Physical-pad UUIDs avoid conflating multiple copper lands with the same pin
# label and exclude mask/paste apertures from the electrical graph audit.
graph_source=R/'scripts/hardware/check_power_blade_native.py';raw=graph_source.read_text();tree=ast.parse(raw);fn=ast.get_source_segment(raw,next(q for q in tree.body if isinstance(q,ast.FunctionDef)and q.name=='graph'));fn=fn.replace('def graph(board):','def uuid_graph(board):').replace("assert z.GetNetname()=='GND'and not z.GetIsRuleArea();l=z.GetLayer();fs=z.GetFilledPolysList(l)","if z.GetIsRuleArea():continue\n  assert z.GetNetname()=='GND';l=z.GetLayer();fs=z.GetFilledPolysList(l)");fn=fn.replace("for u,(ref,pin,net)in pads.items():nets[net][owner[u]].append(ref+'.'+pin)","for u,(ref,pin,net)in pads.items():\n  if net and any(p.IsCopperLayer(l)for l in items[u].GetLayerSet().Seq()):nets[net][owner[u]].append(u)");exec(fn,globals());upre=uuid_graph(a);upost=uuid_graph(b);assert all(any(set(g)<=set(h)for h in upost[n])for n,groups in upre.items()for g in groups)
labels={q.m_Uuid.AsString():f.GetReference()+'.'+q.GetNumber()for f in b.GetFootprints()for q in f.Pads()};merges=[]
for net,groups in upost.items():
 for g in groups:
  oldgroups=[h for h in upre[net]if set(h)<=set(g)]
  if len(oldgroups)>1:merges.append({'net':net,'source_group_sizes':[len(h)for h in oldgroups],'new_group_size':len(g),'selected_core_pads_in_group':[labels[u]for u in g if labels[u].split('.')[0]in set(spec)|{'U201'}]})
ug=O/'physical-pad-uuid-groups.json';ug.write_text(json.dumps({'source':upre,'current':upost,'same_net_merges':merges,'all_old_assigned_net_copper_pad_UUID_groups_NO_splits':True},indent=2)+'\n')

drc=json.loads((O/'native-all-tracks.json').read_text());ids={q.m_Uuid.AsString()for r in set(spec)|{'U201'}for q in[fs[r],*list(fs[r].Pads())]};assert not[q for q in drc['violations']if any(t['uuid']in ids for t in q['items'])]and not drc['schematic_parity'];erc=json.loads((H/'erc.json').read_text());ev=erc.get('violations',[])+[v for s in erc.get('sheets',[])for v in s.get('violations',[])];assert len(ev)==4 and not[q for q in ev if q['severity']=='error']
report={'status':'PASS_REAL16CAP_NATIVE_LIBRARY_SCHEMA_MPN_AND_XY_NOT_CORE_ROUTING_OR_HEIGHT_ACCEPTANCE','native_refs':284,'all1444_pad_UUID_number_net_function_type_contracts_preserved':True,'unchanged_other_footprints_excluding_MCU_and_caps':267,'MCU_B_translation_preserves_all90_ball_and180_aperture_geometry_and_contracts':True,'all512_source_copper_unchanged':True,'source_pad_groups_NO_splits':True,'physical_assigned_net_copper_pad_UUID_groups_NO_splits':True,'physical_copper_pad_UUIDs_checked':sum(len(g)for groups in upre.values()for g in groups),'same_net_group_merges':merges,'all16_real_library_lands_match_board_and_TDK_PA_PB_PC_ranges':True,'all16_XML_and_PCB_MPN_value_footprint_datasheet_fields_match':True,'all_schematic_pin_net_function_type_nodes_unchanged':True,'native_ERC_errors_warnings':[0,4],'native_selected17_core_all_track_DRC':0,'native_whole_DRC_ratsnest':[len(drc['violations']),b.GetConnectivity().GetUnconnectedCount(False)],'schematic_parity':0,'min_same_face_courtyard_gap_mm':min(gaps),'min_foreign_copper_gap_mm':min(clearance),'all16_projected_pairs':distances,'C1110_adjusted_body_XY_mm':xy(fs['C1110'].GetPosition()),'rules_stack_keepouts_zone_outlines_and_edges_unchanged':True,'effectiveC_ESR_PDN_HDI_and_actual_routes_NOT_qualified':True,'full_fit_mass_force_life_runtime_vitals_NOT_qualified':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):sha(f)for f in[Path(__file__),graph_source,ug,R/'scripts/common/power_host_native_utils.py',helper,source,target,source.with_suffix('.kicad_pro'),target.with_suffix('.kicad_pro'),source.with_suffix('.kicad_dru'),target.with_suffix('.kicad_dru'),xmlsource,H/'netlist.xml',H/'erc.json',O/'native-all-tracks.json',specfile,*set(lib_files)]}};(O/'independent-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k not in['source_sha256','all16_projected_pairs']},indent=2))
