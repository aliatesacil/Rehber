import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import os,json,hashlib,xml.etree.ElementTree as E,collections
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/rehber-compact-readback-'+k.lower())
import pcbnew as p
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/compact-moving-camera';O=R/'hardware/v10/research/front-socket-clearance-moving';assert not(O/'review-manifest.json').exists(),'Frozen stage';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
x=json.loads((O/'placement.json').read_text());changed=set(x['changed_capacitors'])
def graph(f):
 z=E.parse(f).getroot();return {c.get('ref'):c for c in z.findall('./components/comp')},{(v.get('ref'),v.get('pin')):(n.get('name'),v.get('pinfunction'),v.get('pintype'))for n in z.findall('./nets/net')for v in n.findall('node')}
a,n=graph(S/'netlist.xml');c,nn=graph(O/'netlist.xml');assert nn==n and set(c)==set(a)and len(c)==65
for ref,v in c.items():
 assert v.findtext('value')==('5034802400 / FLAT CAMERA REVIEW'if ref=='J701'else a[ref].findtext('value'))
 if ref in changed:
  assert v.findtext('footprint')=='MovingBridge:BridgePower__TDK_C0603_0201_REVIEW';assert next(t.text for t in v.findall('./fields/field')if t.get('name')=='MPN')=='C0603X5R1A104K030BC'
 else:assert v.findtext('footprint')==a[ref].findtext('footprint')
b=p.LoadBoard(str(O/'rehber-clearance-moving-camera.kicad_pcb'));fps={f.GetReference():f for f in b.GetFootprints()};assert set(fps)==set(c);assert b.GetDesignSettings().GetBoardThickness()==400000
rects=[]
for ref,f in fps.items():
 face='F'if f.GetLayer()==p.F_Cu else'B';boxes=[g.GetBoundingBox()for g in f.GraphicalItems()if g.GetLayer()==(p.F_CrtYd if face=='F'else p.B_CrtYd)];assert boxes
 rect=[min(z.GetLeft()for z in boxes)/1000,min(z.GetTop()for z in boxes)/1000,max(z.GetRight()for z in boxes)/1000,max(z.GetBottom()for z in boxes)/1000];margin=350 if ref.startswith('R')else 300
 assert rect[0]>=margin-1 and rect[1]>=margin-1 and rect[2]<=21700-margin+1 and rect[3]<=15200-margin+1,(ref,rect)
 assert rect[2]+rect[3]<=34900-(495 if margin==350 else 425)+1,(ref,'chamfer',rect)
 if face=='B':assert rect[3]<=14551,(ref,'B rear motion allowance')
 planned=next(q for q in x['placements']if q['ref']==ref);assert planned['face']==face and abs(rect[0]-planned['rect_um'][0])<1 and abs(rect[1]-planned['rect_um'][1])<1
 for pad in f.Pads():
  if not pad.GetNumber():continue
  v=nn[ref,pad.GetNumber()];assert pad.GetNetname().replace('{slash}','/')==v[0] and pad.GetPinFunction()==(v[1]or'') and pad.GetPinType()==(v[2]or'')
 rects.append({'ref':ref,'face':face,'rect_um':rect})
for i,a in enumerate(rects):
 for z in rects[i+1:]:
  if a['face']!=z['face']:continue
  l,t,r,bo=a['rect_um'];u,v,w,y=z['rect_um'];assert min(r,w)-max(l,u)<=1 or min(bo,y)-max(t,v)<=1,(a['ref'],z['ref'])
j=fps['J701'];assert j.GetLayer()==p.F_Cu and j.GetOrientationDegrees()==90
assert [round(p.ToMM(v),6)for v in j.GetPosition()]==[1.075,7.6]
assert not[g for g in fps['U701'].GraphicalItems()if isinstance(g,p.PCB_SHAPE)and g.GetLayer()==p.B_SilkS and g.GetShape()==p.SHAPE_T_CIRCLE]
assert [g for g in fps['U701'].GraphicalItems()if isinstance(g,p.PCB_SHAPE)and g.GetLayer()==p.B_Fab and g.GetShape()==p.SHAPE_T_CIRCLE]
entry=[5204,325,7704,14879]
for q in rects:
 if q['face']!='F' or q['ref']=='J701':continue
 l,t,r,bo=q['rect_um'];u,v,w,y=entry;assert min(r,w)-max(l,u)<=1 or min(bo,y)-max(t,v)<=1,q['ref']
motion=json.loads((O/'motion-keepout.json').read_text())['rect_um']
for q in rects:
 if q['face']!='F':continue
 l,t,r,bo=q['rect_um'];u,v,w,y=motion;assert min(r,w)-max(l,u)<=1 or min(bo,y)-max(t,v)<=1,('motion',q['ref'])
source_board=p.LoadBoard(str(S/'rehber-compact-moving-camera.kicad_pcb'))
src={f.GetReference():f for f in source_board.GetFootprints()}
for ref,f in fps.items():
 assert sorted((z.GetNumber(),z.m_Uuid.AsString())for z in f.Pads())==sorted((z.GetNumber(),z.m_Uuid.AsString())for z in src[ref].Pads()),ref
 assert {z.GetName():z.GetText()for z in f.GetFields()if not(ref=='J701'and z.GetName()=='Value')}=={z.GetName():z.GetText()for z in src[ref].GetFields()if not(ref=='J701'and z.GetName()=='Value')},ref
er=json.loads((O/'erc.json').read_text());dr=json.loads((O/'drc.json').read_text());assert not[v for s in er['sheets']for v in s.get('violations',[])];assert not dr['schematic_parity'] and len(dr['violations'])==8 and all(v['type']=='clearance'for v in dr['violations']);assert not list(b.GetTracks())
b.BuildConnectivity();b.GetConnectivity().RecalculateRatsnest();edges=b.GetConnectivity().GetUnconnectedCount(False);assert edges==182
def violations(d):
 return collections.Counter((v['type'],tuple(sorted(q['uuid']for q in v['items'])))for v in d['violations'])
assert violations(dr)==violations(json.loads((S/'drc.json').read_text()))
outlines=p.SHAPE_POLY_SET();assert b.GetBoardPolygonOutlines(outlines)and outlines.OutlineCount()==1
outline=outlines.Outline(0);points={(round(p.ToMM(outline.CPoint(i).x),4),round(p.ToMM(outline.CPoint(i).y),4))for i in range(outline.PointCount())};assert points=={(0.,0.),(21.7,0.),(21.7,13.2),(19.7,15.2),(0.,15.2)}
report={'status':'PASS_NATIVE65_FRONT_SOCKET_ROT90_SAMPLED_MOTION_KEEPOUT_NOT_FULL_MATING_OR_FIT','board_mm':[21.7,15.2],'thickness_candidate_mm':.4,'rear_right_chamfer_mm':2.0,'J701_FPC_entry_strip_not_full_cable_route':True,'native_refs':65,'changed_capacitors':sorted(changed),'inherited_cap_height_max_mm':.33,'J701_F_rotation_deg':90,'entry_strip_um':entry,'same_face_entry_strip_conflicts':0,'sampled_front_motion_keepout_um':motion,'same_face_motion_keepout_conflicts':0,'B_rear_courtyard_limit_um':14550,'DRC_exact_type_UUID_pair_multiset_matches_parent':True,'U701_pin1_circle_retained_on_B_Fab_instead_of_silkscreen':True,'all65_pad_UUIDs_and_custom_fields_preserved':True,'J701_value_label_generic_review_only':True,'all_original_values_pin_nets_functions_types_preserved':True,'faces':dict(collections.Counter(v['face']for v in rects)),'same_face_courtyard_box_overlaps':0,'ERC_errors':0,'ERC_warnings':0,'DRC_geometry_violations':8,'new_copper_edge_violations':0,'schematic_parity_violations':0,'unrouted_edges':edges,'tracks_vias':0,'native_rectangles':sorted(rects,key=lambda v:v['ref']),'height_or_access_or_route_fit_proven':False,'physical_test':False,'goal_complete':False,'source_sha256':{str(p.relative_to(R)):sha(p)for p in [Path(__file__),S/'netlist.xml',S/'drc.json',S/'rehber-compact-moving-camera.kicad_pcb',O/'rehber-clearance-moving-camera.kicad_pcb',O/'placement.json',O/'motion-keepout.json',O/'drc.json',O/'erc.json',O/'netlist.xml',*map(lambda name:R/'scripts'/_script_path(name),['place_clearance_moving.py','prepare_clearance_moving.py','apply_clearance_moving.py'])]}}
(O/'native-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:report[k]for k in ['status','faces','DRC_geometry_violations','unrouted_edges']}))
