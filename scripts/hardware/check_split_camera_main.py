import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent native338 + isolated moving65 graph/geometry retention audit."""
from pathlib import Path
import os,json,hashlib,re,collections,xml.etree.ElementTree as E
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/rehber-split-check-'+k.lower())
import pcbnew as p
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/serial-bridge-host-circuit';M=R/'hardware/v10/research/compact-moving-camera';O=R/'hardware/v10/research/split-camera-main';assert not(O/'review-manifest.json').exists(),'Frozen stage'
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
def graph(f):
 x=E.parse(f).getroot()
 return {c.get('ref'):c for c in x.findall('./components/comp')},{(v.get('ref'),v.get('pin')):(n.get('name'),v.get('pinfunction'),v.get('pintype')) for n in x.findall('./nets/net') for v in n.findall('node')}
a,n=graph(S/'netlist.xml');c,nn=graph(O/'netlist.xml');mc,mn=graph(M/'netlist.xml')
removed=set(a)-set(c);assert len(a)==384 and len(c)==338 and len(removed)==46
assert removed=={ref for ref,part in a.items() if 'camera_' in part.find('sheetpath').get('names')}
assert nn=={k:v for k,v in n.items() if k[0] not in removed}
for ref,part in c.items():
 for tag in ['value','footprint','datasheet']:assert part.findtext(tag)==a[ref].findtext(tag),(ref,tag)
 assert E.tostring(part.find('fields'))==E.tostring(a[ref].find('fields')),ref
# Product connectivity is two isolated namespaces joined ONLY by four ports.
# Same-spelled CAM nets on the main and moving board are NOT implicitly joined.
renames={'MCU_3V3':'BRIDGE_3V3','PWR_SDA':'BRIDGE_CAM_SDA','PWR_SCL':'BRIDGE_CAM_SCL'}
for k,v in n.items():
 if k[0] in removed:assert mn[k]==(renames.get(v[0],v[0]),v[1],v[2]),k
ports=[]
for pin in ['1','2','3','4']:
 host=nn['J1702',pin][0];move=mn['J1801',pin][0];assert host==move
 ports.append({'pin':pin,'fixed_ref':'J1702','moving_ref':'J1801','net':host,'physical_interconnect_qualified':False})
def fpblocks(raw):
 result={}
 for match in re.finditer(r'\(footprint\s+"',raw):
  depth=0;quoted=False;escaped=False
  for end in range(match.start(),len(raw)):
   ch=raw[end]
   if quoted:
    if escaped:escaped=False
    elif ch=='\\':escaped=True
    elif ch=='"':quoted=False
   elif ch=='"':quoted=True
   elif ch=='(':depth+=1
   elif ch==')':
    depth-=1
    if depth==0:break
  block=raw[match.start():end+1];ref=re.search(r'\(property "Reference" "([^"]+)"',block)[1];result[ref]=block
 return result
before=fpblocks((S/'rehber-v26-serial-bridge-host.kicad_pcb').read_text());after=fpblocks((O/'rehber-v27-split-camera-main.kicad_pcb').read_text())
assert set(after)==set(c) and all(after[ref]==before[ref] for ref in c)
board=p.LoadBoard(str(O/'rehber-v27-split-camera-main.kicad_pcb'));parent=p.LoadBoard(str(S/'rehber-v26-serial-bridge-host.kicad_pcb'));fps={f.GetReference():f for f in board.GetFootprints()};oldfps={f.GetReference():f for f in parent.GetFootprints()};assert set(fps)==set(c)
def rect(bb):return [round(p.ToMM(bb.GetLeft())-100,6),round(p.ToMM(bb.GetTop())-100,6),round(p.ToMM(bb.GetRight())-100,6),round(p.ToMM(bb.GetBottom())-100,6)]
geo=[];legacy_missing_type_metadata=0
for ref,f in sorted(fps.items()):
 for pad in f.Pads():
  if not pad.GetNumber():continue
  oldpad=next(v for v in oldfps[ref].Pads() if v.GetNumber()==pad.GetNumber())
  assert (pad.GetNetname(),pad.GetPinFunction(),pad.GetPinType())==(oldpad.GetNetname(),oldpad.GetPinFunction(),oldpad.GetPinType())
  net,func,typ=nn[ref,pad.GetNumber()];assert pad.GetNetname().replace('{slash}','/')==net
  if ref in json.loads((S/'pin-plan.json').read_text())['new_refs']:assert pad.GetPinFunction()==(func or '') and pad.GetPinType()==(typ or '')
  elif pad.GetPinFunction()!=(func or '') or pad.GetPinType()!=(typ or ''):legacy_missing_type_metadata+=1
 boxes=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer() in [p.F_CrtYd,p.B_CrtYd]]
 court=[min(p.ToMM(v.GetLeft()) for v in boxes)-100,min(p.ToMM(v.GetTop()) for v in boxes)-100,max(p.ToMM(v.GetRight()) for v in boxes)-100,max(p.ToMM(v.GetBottom()) for v in boxes)-100] if boxes else None
 geo.append({'ref':ref,'value':c[ref].findtext('value'),'sheet':c[ref].find('sheetpath').get('names'),'face':'F' if f.GetLayer()==p.F_Cu else 'B','courtyard_body_XY_mm':court,'pads':[{'pin':pad.GetNumber(),'net':pad.GetNetname(),'bbox_body_XY_mm':rect(pad.GetBoundingBox())} for pad in f.Pads() if pad.GetNumber()]})
assert len(list(board.GetTracks()))==len(list(parent.GetTracks()))
outline=p.SHAPE_POLY_SET();oldoutline=p.SHAPE_POLY_SET();assert board.GetBoardPolygonOutlines(outline) and parent.GetBoardPolygonOutlines(oldoutline)
def points(poly):
 assert poly.OutlineCount()==1;q=poly.Outline(0);return [[p.ToMM(q.CPoint(i).x)-100,p.ToMM(q.CPoint(i).y)-100] for i in range(q.PointCount())]
assert points(outline)==points(oldoutline)
er=json.loads((O/'erc.json').read_text());viol=[v for sheet in er['sheets'] for v in sheet.get('violations',[])];errors=[v for v in viol if v['severity']=='error'];dr=json.loads((O/'drc.json').read_text());assert not errors and not dr['schematic_parity']
board.BuildConnectivity();board.GetConnectivity().RecalculateRatsnest();unrouted=board.GetConnectivity().GetUnconnectedCount(False)
sources=[Path(__file__),R/'scripts/hardware/build_split_camera_main.py',S/'netlist.xml',S/'rehber-v26-serial-bridge-host.kicad_pcb',M/'netlist.xml',M/'native-check.json']
sources.extend([S/'pin-plan.json',S/'drc.json'])
old_drc={json.dumps(v,sort_keys=True) for v in json.loads((S/'drc.json').read_text())['violations']}
new_violations=[v for v in dr['violations'] if json.dumps(v,sort_keys=True) not in old_drc]
assert len(new_violations)==5 and all(v['type']=='track_dangling' for v in new_violations)
report={'status':'PASS_NATIVE338_FIXED_PLUS65_MOVING_CONNECTIVITY_PARTITION_NOT_ASSEMBLED_FIT','fixed_refs':338,'moving_refs':65,'total_board_refs':403,'retained_non_camera_footprint_blocks_byte_identical':338,'retained_XML_pin_net_function_type_nodes':len(nn),'native_legacy_pad_function_type_metadata_disagrees_with_XML_inherited_unchanged_count':legacy_missing_type_metadata,'migrated_camera_refs':sorted(removed),'all_remaining_non_camera_values_fields_and_connectivity_preserved':True,'four_wire_ports':ports,'net_names_are_board_scoped_other_same_names_not_implicitly_connected':True,'native_board_outline_unchanged_body_XY_mm':points(outline),'native_track_via_count_unchanged':len(list(board.GetTracks())),'ERC_errors':len(errors),'ERC_warnings':len(viol)-len(errors),'DRC_geometry_violations':len(dr['violations']),'schematic_parity_violations':0,'native_unrouted_edges':unrouted,'fixed_geometry':geo,'no_window_cut_no_parts_relocated':True,'old_IO_expander_camera_commands_remain_unloaded_not_rebound_to_moving_camera':True,'physical_test':False,'goal_complete':False,'source_sha256':{str(f.relative_to(R)):sha(f) for f in sources}}
report['new_track_dangling_warnings_after_camera_migration']=new_violations
report['migration_copper_cleanup_and_rerouting_incomplete']=True
health=sorted(ref for ref,part in c.items() if 'health' in part.find('sheetpath').get('names').lower())
assert len(health)==44 and {'U1501','U1502','U1561'}<=set(health)
report['health44_refs_retained_with_identical_fields_pin_graph_and_native_footprint_blocks']=health
report['health44_retention_is_not_validated_HR_or_SpO2_measurement']=True
(O/'native-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:report[k] for k in ['status','fixed_refs','moving_refs','ERC_errors','ERC_warnings','DRC_geometry_violations','native_unrouted_edges']}))
