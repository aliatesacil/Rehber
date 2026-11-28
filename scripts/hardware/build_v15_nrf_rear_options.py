import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Actual native backside nRF options and isolated orientation probes.
All310 parts remain mandatory in the study; probes are NOT complete circuits.
"""
from pathlib import Path
import copy,hashlib,json,math
import pcbnew as k
from shapely.geometry import Polygon
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'servo-nrf-pocket';O.mkdir(exist_ok=True)
assert not (O/'validation.json').exists(),'Frozen stage:do not rerun writer'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();read=lambda p:json.loads(p.read_text())
source=B/'servo-camera-circuit/full-candidate/rehber-v12-servo.kicad_pcb';board=k.LoadBoard(str(source));original=next(f for f in board.GetFootprints()if f.GetReference()=='U901')
m=read(B/'servo-internal-battery/all310-problem.json');p=copy.deepcopy(m);e=next(e for e in p['entries']if e['ref']=='U901');old=copy.deepcopy(e['options']);assert len(old)==4
points={n:v for n,v in p['functional_points'].items()if v.get('entry')=='U901'}
# Reference copper union for each of113 pins, including DK pad1's separate
# unnumbered corner. Normalize both physical module origins before rotation.
ref_file=B/'stm32u575-nrf-ground-reference/nordic-nrf9151-dk-inspection.kicad_pcb';reference=k.LoadBoard(str(ref_file));rf=next(f for f in reference.GetFootprints()if f.GetReference()=='M1');rf.SetPosition(k.VECTOR2I(0,0))
rpads={v.GetNumber():v for v in rf.Pads()if v.GetNumber()};extras=[v for v in rf.Pads()if not v.GetNumber()and v.IsOnLayer(k.F_Cu)];assert len(extras)==1

def polygon(pad,layer):
 s=k.SHAPE_POLY_SET();pad.TransformShapeToPolygon(s,layer,0,1,k.ERROR_OUTSIDE);assert s.OutlineCount()==1 and not s.HasHoles();c=s.Outline(0);return Polygon([(c.CPoint(i).x,c.CPoint(i).y)for i in range(c.PointCount())])
reference_shapes={n:polygon(v,k.F_Cu).union(polygon(extras[0],k.F_Cu))if n=='1'else polygon(v,k.F_Cu)for n,v in rpads.items()}
def coords(poly):
 # All reference copper unions are single polygons without holes.
 assert poly.geom_type=='Polygon' and not poly.interiors
 return list(poly.exterior.coords)[:-1]

def transformed(poly,rot):
 out=[]
 for x,y in coords(poly):
  # Reference copper normalized at the module origin aligns with F0.
  # The frozen comparison used the populated F90 pose; here F0 is explicit.
  x=-x # Native Flip(origin,False) mirrors X, not Y. Verified against pad polygons.
  for _ in range(rot):x,y=y,-x
  out.append((x,y))
 return Polygon(out)

probes=[];module_pad_items=len(list(original.Pads()));compares=[]
for rot in range(4):
 q=k.BOARD();q.SetCopperLayerCount(6);q.GetDesignSettings().SetBoardThickness(k.FromMM(.6));f=original.Duplicate();q.Add(f);f.SetPosition(k.VECTOR2I(0,0));f.SetOrientationDegrees(0)
 if f.GetLayer()==k.B_Cu:f.Flip(k.VECTOR2I(0,0),False)
 f.Flip(k.VECTOR2I(0,0),False);f.Rotate(k.VECTOR2I(0,0),k.EDA_ANGLE(rot*90,k.DEGREES_T))
 pads={v.GetNumber():v for v in f.Pads()if v.GetNumber()};assert set(pads)==set(rpads)=={str(i)for i in range(1,114)} and len(list(f.Pads()))==module_pad_items
 # Copy native names into this independent probe's own net table.
 names={v.GetNetname()for v in f.Pads()if v.GetNetname()}
 for n in names:q.Add(k.NETINFO_ITEM(q,n))
 for v in f.Pads():v.SetNet(q.FindNet(v.GetNetname())if v.GetNetname()else q.FindNet(0))
 boxes=[v.GetBoundingBox()for v in f.GraphicalItems()if v.GetLayer()==k.B_CrtYd];assert boxes
 l=min(v.GetLeft()for v in boxes)//1000-2;t=min(v.GetTop()for v in boxes)//1000-2;r=-(-max(v.GetRight()for v in boxes)//1000)+2;b=-(-max(v.GetBottom()for v in boxes)//1000)+2
 copper=[]
 for j,v in enumerate(f.Pads()):
  if not v.GetNumber():continue
  bb=v.GetBoundingBox();copper.append(dict(ref='U901',pad_item=j,number=v.GetNumber(),net=v.GetNetname(),rect=[bb.GetLeft()//1000-l,bb.GetTop()//1000-t,-(-bb.GetRight()//1000)-l,-(-bb.GetBottom()//1000)-t]))
  actual=polygon(v,k.B_Cu);expected=transformed(reference_shapes[v.GetNumber()],rot)
  assert expected.difference(actual.buffer(1000)).area==0 and actual.difference(expected.buffer(1000)).area==0,(rot,v.GetNumber())
  compares.append(dict(rotation=rot,pin=v.GetNumber(),mutual_1um_containment=True))
 w,h=r-l,b-t
 opt=dict(side='B',rotation=rot,w=w,h=h,members=[dict(ref='U901',side='B',rect=[0,0,w,h],center_um=[-l,-t],absolute_angle=f.GetOrientationDegrees(),rotate_relative=False,kind='Actual native mirrored courtyard/stroke+2um;localrear pocket required')],shadows=[dict(ref='U901_GROUND',side='F',rect=[0,0,w,h],kind='Same full courtyard opposite-face ground/via access;retained completely. Copper-only shadow may overlap servo component-only mechanical bay.')],edge_copper_rects=copper,option_region_um=[25000,5000,39000,18000],height_max_with_solder_allocation_mm=1.45,height_qualified=False)
 assert w*h==old[0]['w']*old[0]['h'] and len(copper)==113
 for n,pt in points.items():
  pin=pt['pin'];pad=pads[pin];pt['options'].append(dict(offset_um=[round(pad.GetPosition().x/1000)-l,round(pad.GetPosition().y/1000)-t],side=1))
 e['options'].append(opt)
 # Isolated14x13 pocket probe with native copper/paste/mask shapes; full310
 # placement is untouched. Only inspect orientation/coordinate preservation.
 origin=[25000+(14000-w)//2,5000+(13000-h)//2];f.Move(k.VECTOR2I((origin[0]-l)*1000,(origin[1]-t)*1000))
 for a,b1,c,d in [(25,5,39,5),(39,5,39,18),(39,18,25,18),(25,18,25,5)]:
  line=k.PCB_SHAPE(q);line.SetShape(k.SHAPE_T_SEGMENT);line.SetLayer(k.Edge_Cuts);line.SetStart(k.VECTOR2I(k.FromMM(a),k.FromMM(b1)));line.SetEnd(k.VECTOR2I(k.FromMM(c),k.FromMM(d)));line.SetWidth(k.FromMM(.05));q.Add(line)
 text=k.PCB_TEXT(q);text.SetText('BACKSIDE MODULE GEOMETRY PROBE ONLY\nNO BYPASS / RF / COMPLETE310 CIRCUIT');text.SetPosition(k.VECTOR2I(k.FromMM(32),k.FromMM(22)));text.SetTextSize(k.VECTOR2I(k.FromMM(.7),k.FromMM(.7)));text.SetLayer(k.Dwgs_User);q.Add(text)
 folder=O/'native-probes'/f'back-r{rot*90}';folder.mkdir(parents=True,exist_ok=True);path=folder/'nrf-rear-probe.kicad_pcb';k.SaveBoard(str(path),q)
 (folder/'nrf-rear-probe.kicad_pro').write_text(json.dumps(dict(meta=dict(filename='nrf-rear-probe.kicad_pro',version=1)),indent=2)+'\n')
 reopened=k.LoadBoard(str(path));fp=next(iter(reopened.GetFootprints()));assert fp.GetLayer()==k.B_Cu and len(list(reopened.GetFootprints()))==1 and len(list(fp.Pads()))==module_pad_items
 assert {v.GetNumber():v.GetNetname()for v in fp.Pads()if v.GetNumber()}=={v.GetNumber():v.GetNetname()for v in f.Pads()if v.GetNumber()}
 probes.append(dict(rotation=rot*90,path=str(path.relative_to(R)),all_pad_items_preserved=module_pad_items,numbered_pins=113,body_courtyard_origin_um=origin,footprint_center_mm=[fp.GetPosition().x/1e6,fp.GetPosition().y/1e6],file_sha256=sha(path)))
assert e['options'][:4]==old and len(e['options'])==8
for e1,e0 in zip(p['entries'],m['entries']):
 if e1['ref']!='U901':assert e1==e0
for n,v in m['functional_points'].items():
 if v.get('entry')=='U901':assert p['functional_points'][n]['options'][:4]==v['options']
 else:assert p['functional_points'][n]==v
for n in ['fixed','exclusions','functional_pairs','functional_gaps','hard_nonoverlap_pairs']:assert p[n]==m[n]
p.update(scope='All310 retained;adds4actualnativeU901backsideoptions in localrear pocket. Typed groundshadow may sharecomponent-onlyservobay;fullshadow neverremoved. No completeplacement/copper/multiPCB/routing/height/RF/retention qualification.',nrf_height_screen=dict(package_max_mm=1.3,solder_allocation_mm=.15,backside_only_inside_rear_pocket=True,local_main_board_bottom_mm=2.15,metal_nominal_top_mm=.3,insulation_nominal_top_mm=.37,nominal_assembly_bottom_mm=.7,nominal_gap_mm=.33,actual_height_qualified=False),nrf_ground_shadow_exception=dict(ref='U901_GROUND',mechanical_reservation='SERVO_BAY_F',scope='Ground/via access only;no F physical component added under servo. Native component-only bay permits tracks/vias/pads/pour. Real3D/thermal/RF/retention unqualified.'),native_applied=False,complete_height_audit=False)
p['servo_assembly_revision']['old_nrf_F_only_rule_retained']=False
p['servo_assembly_revision']['new_nrf_B_options_require_local_rear_pocket']=True
p['nrf_height_screen']['allowed_sides']=['F','B only inside qualified future pocket']
files=[Path(__file__),source,ref_file,B/'servo-internal-battery/all310-problem.json',R/'mechanical/v15-nrf-pocket/rehber_nrf_pocket.scad']
p['source_sha256'].update({str(f.relative_to(R)):sha(f)for f in files});(O/'all310-rear-options.json').write_text(json.dumps(p,indent=2)+'\n')
(O/'native-option-check.json').write_text(json.dumps(dict(status='PASS4_NATIVE_BACK_ROTATIONS_452_VENDOR_COPPER_CHECKS',parent_native_parts=310,mandatory_model_parts=310,original4Foptions_byte_preserved=True,added_B_options=4,all_opposite_ground_shadows_full_size=True,copper_pin_comparisons=len(compares),all113_vendorlands_match_B_within1um_each_rotation=True,all_pad_items_per_module_preserved=module_pad_items,other254entries_and_all104_7_3rules_preserved=True,probes=probes,full_native_candidate_unchanged=True,probe_is_complete_circuit=False,physical_test=False,goal_complete=False,source_sha256={str(f.relative_to(R)):sha(f)for f in files+[O/'all310-rear-options.json']}),indent=2)+'\n');print('PASS4native back rotations,452direct official113copper checks;all310/rules retained;probes isolated,notcompletecircuit.',flush=True)
