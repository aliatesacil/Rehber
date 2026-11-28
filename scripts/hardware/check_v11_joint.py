#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent readback of the whole-BOM XY study: geometry, completeness, net preservation."""
from pathlib import Path
from review_folder import select_review_folder
import hashlib,json,argparse
import pcbnew as p
root=Path(__file__).resolve().parents[2]
parser=argparse.ArgumentParser();parser.add_argument('--compact-resistors',action='store_true');parser.add_argument('--compact-rf',action='store_true');parser.add_argument('--esim-envelope',action='store_true');parser.add_argument('--compact-camera-charge',action='store_true');parser.add_argument('--compact-speaker',action='store_true');parser.add_argument('--ov3660-outline',action='store_true');parser.add_argument('--assembly-clearance',action='store_true');parser.add_argument('--search-corners',action='store_true');parser.add_argument('--switch-clearance',action='store_true');parser.add_argument('--motor-egress',action='store_true');parser.add_argument('--passive-repack',action='store_true');parser.add_argument('--passive-pool',action='store_true');parser.add_argument('--camera-bypass',action='store_true');parser.add_argument('--camera-power-groups',action='store_true');parser.add_argument('--modem-tolerance',action='store_true');parser.add_argument('--ldo-caps',action='store_true');parser.add_argument('--lte-bypass',action='store_true');parser.add_argument('--power-groups',action='store_true');parser.add_argument('--compact-charger','--compact-power',dest='compact_charger',action='store_true');parser.add_argument('--review-folder');args=parser.parse_args()
if args.compact_charger:args.power_groups=True
if args.power_groups:args.lte_bypass=True
if args.lte_bypass:args.ldo_caps=True
if args.ldo_caps:args.modem_tolerance=True
if args.modem_tolerance:args.camera_power_groups=True
if args.camera_power_groups:args.camera_bypass=True
if args.camera_bypass:args.passive_pool=True
if args.passive_pool:args.motor_egress=True
if args.passive_repack:args.motor_egress=True
if args.motor_egress:args.switch_clearance=True
if args.switch_clearance:args.search_corners=True
if args.search_corners:args.assembly_clearance=True
if args.assembly_clearance:args.ov3660_outline=True
if args.ov3660_outline:args.compact_speaker=True
if args.compact_speaker:args.compact_camera_charge=True
if args.compact_camera_charge:args.esim_envelope=True
if args.esim_envelope:args.compact_rf=True
if args.compact_rf:args.compact_resistors=True
out=root/('hardware/v10/research/compact-esim/joint-placement' if args.esim_envelope else ('hardware/v10/research/compact-interfaces/joint-placement' if args.compact_rf else ('hardware/v10/research/compact-passives/joint-placement' if args.compact_resistors else 'hardware/v10/research/joint-placement')))
if args.compact_camera_charge:
 out=root/'hardware/v10/research/combined-compact/joint-placement';out.mkdir(parents=True,exist_ok=True)
if args.compact_speaker:
 out=root/'hardware/v10/research/compact-speaker/joint-placement';out.mkdir(parents=True,exist_ok=True)
if args.ov3660_outline:
 out=root/'hardware/v10/research/ov3660-camera/joint-placement';out.mkdir(parents=True,exist_ok=True)
if args.assembly_clearance:
 out=root/'hardware/v10/research/assembly-clearance/joint-placement';out.mkdir(parents=True,exist_ok=True)
if args.search_corners:
 out=root/'hardware/v10/research/corner-search/joint-placement';out.mkdir(parents=True,exist_ok=True)
if args.switch_clearance:
 out=root/'hardware/v10/research/switch-clearance/joint-placement';out.mkdir(parents=True,exist_ok=True)
if args.motor_egress:
 out=root/'hardware/v10/research/motor-egress/joint-placement';out.mkdir(parents=True,exist_ok=True)
if args.passive_repack:
 out=root/'hardware/v10/research/passive-repack/joint-placement'
if args.passive_pool:
 out=root/'hardware/v10/research/passive-pool/joint-placement';out.mkdir(parents=True,exist_ok=True)
if args.camera_bypass:
 out=root/'hardware/v10/research/camera-bypass/joint-placement';out.mkdir(parents=True,exist_ok=True)
if args.camera_power_groups:
 out=root/'hardware/v10/research/camera-power-groups/joint-placement';out.mkdir(parents=True,exist_ok=True)
if args.modem_tolerance:
 out=root/'hardware/v10/research/modem-tolerance/joint-placement';out.mkdir(parents=True,exist_ok=True)
if args.ldo_caps:
 out=root/'hardware/v10/research/camera-ldo-packing/joint-placement';out.mkdir(parents=True,exist_ok=True)
if args.lte_bypass:
 out=root/'hardware/v10/research/lte-bypass-packing/joint-placement';out.mkdir(parents=True,exist_ok=True)
if args.power_groups:
 out=root/'hardware/v10/research/power-groups/joint-placement';out.mkdir(parents=True,exist_ok=True)
if args.compact_charger:
 out=root/'hardware/v10/research/power-groups-compact/joint-placement';out.mkdir(parents=True,exist_ok=True)
out=select_review_folder(root,out.parent,args.review_folder)/'joint-placement'
d=json.loads((out/'joint-xy.json').read_text())
active=root/'hardware/v10/electrical/rehber-v10-electrical.kicad_pcb'
assert hashlib.sha256(active.read_bytes()).hexdigest()==d['board_sha256']
a=p.LoadBoard(str(active));b=p.LoadBoard(str(out/'joint-xy-review.kicad_pcb'))
af={f.GetReference():f for f in a.GetFootprints()};bf={f.GetReference():f for f in b.GetFootprints()}
netmap=lambda f:sorted((v.GetNumber(),v.GetNetname()) for v in f.Pads() if v.GetNumber())
added=set(d.get('added_interfaces',[]));rf=set(d.get('rf_substitutions',[]))
assert set(af)|added==set(bf) and len(af)==252
assert added==({'J1','J202'} if args.compact_camera_charge else ({'J202'} if args.compact_rf else set()))
if args.compact_camera_charge:
 assert set(netmap(bf['J1']))=={('1','CHARGE_5V'),('2','GND')}
 assert d['translator_substitutions']==['U704','U705','U706','U707']
 for ref in d['translator_substitutions']:
  f=bf[ref];assert f.GetValue()=='TXU0104DTRR'
  numbered=[q for q in f.Pads() if q.GetNumber()]
  paste=[q for q in f.Pads() if not q.GetNumber()]
  assert len(numbered)==12 and len(paste)==12
  assert {q.GetNumber() for q in numbered}=={str(i) for i in range(1,13)}
  for q in numbered:assert not q.GetLayerSet().Contains(p.F_Paste) and not q.GetLayerSet().Contains(p.B_Paste)
  for q in paste:assert q.GetLayerSet().Contains(p.F_Paste) or q.GetLayerSet().Contains(p.B_Paste)
 f=bf['J1'];assert f.GetLayer()==p.B_Cu
 for q in f.Pads():
  assert abs(p.ToMM(q.GetSize().x)-2.2)<1e-6 and q.GetSize().x==q.GetSize().y
  assert not q.GetLayerSet().Contains(p.F_Paste) and not q.GetLayerSet().Contains(p.B_Paste)
for ref in af:
 if ref in rf:assert set(netmap(af[ref]))==set(netmap(bf[ref])),ref
 else:assert netmap(af[ref])==netmap(bf[ref]),ref
if added:assert set(netmap(bf['J202']))=={('1','WIFI_RF_50R'),('2','GND')}
if args.compact_speaker:
 f=bf['LS401'];assert f.GetValue()=='AS01208MS-SC12-WP-R' and f.GetLayer()==p.F_Cu
 assert set(netmap(f))=={('1','SPK_P'),('2','SPK_N')}
 for q in f.Pads():
  assert abs(p.ToMM(q.GetSize().x)-1.5)<1e-6 and q.GetSize().x==q.GetSize().y
  assert not q.GetLayerSet().Contains(p.F_Paste) and not q.GetLayerSet().Contains(p.B_Paste)
if args.modem_tolerance:
 assert str(bf['U601'].GetFPID().GetLibNickname())=='RehberTolerance'
 assert d['modem_tolerance_courtyard']['maximum_body_mm']==[16.0,17.9,2.6]
assert not list(b.GetTracks()) and not list(b.Zones())
rows=d['placements']
if args.ov3660_outline:
 src=json.loads((root/'hardware/v10/research/ov3660-camera/source.json').read_text())
 for part in src['allocation_rectangles_mm']:
  got=next(v for v in rows if v['ref']==part['ref']);assert got['rect_mm']==part['rect'] and got['side']=='F' and got['fixed']
byref={r['ref']:r for r in rows};assert len(byref)==len(rows)
missing=set(d['missing_interfaces_reserved']);candidates=set(d.get('candidate_only_refs',['J2','J701']))
if args.search_corners:
 essential={ref for ref in bf if not ref.startswith(('R','C'))}-candidates
 assert essential<=set(byref),sorted(essential-set(byref))
 assert not d['required_inside_missing']
if args.motor_egress:
 motor_rules=json.loads((root/'hardware/v10/research/motor-egress/constraints.json').read_text())
 assert d['motor_egress_constraints']==motor_rules
 for rule in motor_rules['terminations']:
  ref=rule['ref'];f=bf[ref];assert f.GetLayer()==p.B_Cu
  x,y,x2,y2=rule['region_mm'];a0,a1,a2,a3=byref[ref]['rect_mm']
  assert x<=a0<a2<=x2 and y<=a1<a3<=y2,ref
  pads={pad.GetNumber():pad for pad in f.Pads()}
  assert set(pads)=={'1','2'}
  assert pads['1'].GetPosition().x==pads['2'].GetPosition().x
  assert abs(abs(p.ToMM(pads['1'].GetPosition().y-pads['2'].GetPosition().y))-2.5)<1e-6
  for pad in pads.values():
   assert not pad.GetLayerSet().Contains(p.F_Paste) and not pad.GetLayerSet().Contains(p.B_Paste)
assert (set(byref)-set(d.get('mechanical_only_refs',['CAM_BODY'])))|set(d['unplaced_refs'])==set(bf)|missing
assert not (set(byref)&set(d['unplaced_refs']))
def box(f):
 layer=p.B_CrtYd if f.GetLayer()==p.B_Cu else p.F_CrtYd
 boxes=[s.GetBoundingBox() for s in f.GraphicalItems() if s.GetLayer()==layer]
 return [round(p.ToMM(v)-100,5) for v in (min(t.GetLeft() for t in boxes),min(t.GetTop() for t in boxes),max(t.GetRight() for t in boxes),max(t.GetBottom() for t in boxes))]
def overlap(a,c):return a[0]<c[2] and c[0]<a[2] and a[1]<c[3] and c[1]<a[3]
for i,r in enumerate(rows):
 for q in rows[i+1:]:
  if r['side']==q['side']:assert not overlap(r['rect_mm'],q['rect_mm']),(r['ref'],q['ref'])
 if r['ref'] in bf and r['ref'] not in candidates:
  f=bf[r['ref']];actual=box(f);expected=r['rect_mm']
  assert all(abs(u-v)<=.005001 for u,v in zip(actual,expected)),r['ref']
  assert actual[0]>=expected[0]-1e-6 and actual[1]>=expected[1]-1e-6 and actual[2]<=expected[2]+1e-6 and actual[3]<=expected[3]+1e-6,r['ref']
  assert ('B' if f.GetLayer()==p.B_Cu else 'F')==r['side']
for ref in set(d['unplaced_refs'])|candidates:
 if ref in bf:assert p.ToMM(bf[ref].GetPosition().x)>=160,ref
# Independent area audit using four disjoint rectangles, not the packer free-list.
base=[(23,2,43,4),(23,4,45,31),(2,31,45,37),(4,37,43,39)]
assert sum((x2-x)*(y2-y) for x,y,x2,y2 in base)==970
free={s:970.0 for s in ('F','B')}
for r in rows:
 if not r['fixed']:continue
 x,y,x2,y2=r['rect_mm']
 free[r['side']]-=sum(max(0,min(x2,c)-max(x,a))*max(0,min(y2,e)-max(y,b)) for a,b,c,e in base)
for side in free:assert abs(free[side]-d['area_screen']['available_after_fixed_mm2'][side])<1e-6
# Reconstruct required movable area from original courtyards and declared boxes.
# Quantization rounds out by at most 1um per edge; calculate using native integers.
def rounded_area(ref):
 if ref in rf|({'J202'} if args.compact_rf else set()):return 3.204*5.004
 if ref=='J1':return 7.004*4.004
 if ref in d.get('translator_substitutions',[]):f=p.FootprintLoad(str(root/'hardware/v10/research/txu-dtr-candidate/RehberCandidates.pretty'),'TI_DTR0012A_TXU0104_REFERENCE_ONLY')
 else:f=None
 if args.ldo_caps and ref in {'C702','C705','C708'}:f=p.FootprintLoad(str(root/'hardware/v10/research/camera-ldo-caps/RehberLdoCaps.pretty'),'TDK_C1005_2u2_16V_REVIEW')
 if f is None:f=p.FootprintLoad(str(root/'hardware/v10/research/compact-passives/RehberCompact.pretty'),'Panasonic_ERJ1RH_0201') if ref in d.get('resistor_substitutions',[]) else af[ref]
 layer=p.B_CrtYd if f.GetLayer()==p.B_Cu else p.F_CrtYd
 bs=[s.GetBoundingBox() for s in f.GraphicalItems() if s.GetLayer()==layer]
 vals=[min(t.GetLeft() for t in bs),min(t.GetTop() for t in bs),max(t.GetRight() for t in bs),max(t.GetBottom() for t in bs)]
 v=[n//1000 if i<2 else -(-n//1000) for i,n in enumerate(vals)]
 return (v[2]-v[0]+4)*(v[3]-v[1]+4)/1000000
fixed_electrical={r['ref'] for r in rows if r['fixed'] and r['ref'] in af}
required=sum(rounded_area(r) for r in bf if r not in fixed_electrical|{'J701'})+14.8*6.8+(0 if 'J1' in added else 6*4)+(0 if args.compact_rf else 4.35*5.05)
shadows=d.get('crossface_RF_reservations',[])
assert len(shadows)==(3 if added else 0)
for sh in shadows:
 f=bf[sh['ref']];cx=p.ToMM(f.GetPosition().x)-100;cy=p.ToMM(f.GetPosition().y)-100
 w,h=(1.58,1.5) if round(f.GetOrientationDegrees())%180==90 else (1.5,1.58)
 expected=[cx-w/2,cy-h/2,cx+w/2,cy+h/2]
 assert all(abs(u-v)<1e-6 for u,v in zip(sh['rect_mm'],expected))
 assert sh['side']==('F' if f.GetLayer()==p.B_Cu else 'B')
 for row in rows:
  if row['side']==sh['side']:assert not overlap(sh['rect_mm'],row['rect_mm'])
 required+=w*h
if args.assembly_clearance:
 constraints=json.loads((root/('hardware/v10/research/switch-clearance/constraints.json' if args.switch_clearance else 'hardware/v10/research/assembly-clearance/constraints.json')).read_text())
 for rule in constraints['height_constraints']:
  if rule['ref'] in byref:assert byref[rule['ref']]['side'] in rule['allowed_sides']
 holes=d['crossface_hole_reservations'];assert len(holes)==3
 found=[]
 for f in bf.values():
  if f.GetReference() not in byref:continue
  for pad in f.Pads():
   if not pad.GetDrillSize().x:continue
   assert pad.GetDrillSize().x==pad.GetDrillSize().y
   cx=p.ToMM(pad.GetPosition().x)-100;cy=p.ToMM(pad.GetPosition().y)-100
   radius=p.ToMM(pad.GetDrillSize().x)/2+constraints['hole_clearance_mm']
   other='F' if f.GetLayer()==p.B_Cu else 'B'
   matching=[h for h in holes if h['ref']==f.GetReference() and h['side']==other and all(abs(v-w)<.001001 for v,w in zip(h['rect_mm'],[cx-radius,cy-radius,cx+radius,cy+radius]))]
   assert len(matching)==1;h=matching[0];found.append(holes.index(h))
   for row in rows:
    if row['side']==other:assert not overlap(row['rect_mm'],h['rect_mm'])
   x,y,x2,y2=h['rect_mm'];required+=(x2-x)*(y2-y)
 assert sorted(found)==list(range(3))
assert abs(required-d['area_screen']['movable_required_mm2'])<.0001
assert abs(max(0,required-sum(free.values()))-d['area_screen']['minimum_area_deficit_mm2'])<.0001
assert abs(max(0,required-sum(free.values())-12)-d['area_screen']['optimistic_real_outline_deficit_mm2'])<.0001
# Test pad bounding-box corners against exact real outline. With this L polygon,
# the inward notch reaches both left/top edges; four inside corners cannot bridge it.
poly=json.loads((root/'mechanical/v11/interface.json').read_text())['board']['outline_xy']
def inside(x,y):
 inside=False
 for (ax,ay),(cx,cy) in zip(poly,poly[1:]+poly[:1]):
  if min(ax,cx)-1e-6<=x<=max(ax,cx)+1e-6 and min(ay,cy)-1e-6<=y<=max(ay,cy)+1e-6 and abs((x-ax)*(cy-ay)-(y-ay)*(cx-ax))<1e-6:return True
  if (ay>y)!=(cy>y) and x<(cx-ax)*(y-ay)/(cy-ay)+ax:inside=not inside
 return inside
outside=[];checked=0
for ref in (set(byref)&set(bf))-candidates:
 for pad in bf[ref].Pads():
  q=pad.GetBoundingBox();checked+=1
  for x in (p.ToMM(q.GetLeft())-100,p.ToMM(q.GetRight())-100):
   for y in (p.ToMM(q.GetTop())-100,p.ToMM(q.GetBottom())-100):
    if not inside(x,y):outside.append([ref,pad.GetNumber(),round(x,5),round(y,5)])
# This check can invalidate a fixed speaker/edge assumption, never hide it.
report=dict(speaker_substitution=d.get('speaker_substitution'),translator_substitutions=d.get('translator_substitutions',[]),charge_contact_pad_nets_checked='J1' in added,candidate_only_refs=sorted(candidates),opposite_face_RF_keepouts_checked=len(shadows),added_interface_pad_nets_checked=sorted(added),rf_logical_pin_nets_checked=sorted(rf),resistor_substitutions=len(d.get('resistor_substitutions',[])),independent_area_audit_passed=True,net_mapping_preserved=True,footprints_preserved=len(af),total_review_footprints=len(bf),all_refs_accounted_for=True,placed_actual_footprints=len((set(byref)&set(bf))-candidates),staged_actual_footprints=len((set(d['unplaced_refs'])|candidates)&set(bf)),pairwise_box_overlaps=0,checked_pads=checked,pad_corners_outside_real_board=outside,previous_routes_removed=True,active_board_unchanged=True,full_fit_proven=False,geometry_scope_passed=not outside)
if args.assembly_clearance:
 report['opposite_face_drill_boxes_checked']=len(found);report['height_side_rules_checked']=len(constraints['height_constraints']);report['complete_height_audit']=False
if args.motor_egress:report['motor_egress_domains_checked']=2;report['motor_pad_pitch_and_no_paste_preserved']=True
if args.modem_tolerance:
 actual=box(bf['U601']);assert all(abs(u-v)<1e-6 for u,v in zip(actual,[21.875,-.925,45.825,21.125]))
 report['modem_max_body_courtyard_checked']=True
 report['modem_courtyard_bounds_mm']=actual
if args.ldo_caps:
 assert d['conditional_capacitor_substitutions']==['C702','C705','C708']
 for ref in d['conditional_capacitor_substitutions']:
  assert str(bf[ref].GetFPID().GetLibNickname())=='RehberLdoCaps'
  assert bf[ref].GetFieldByName('MPN').GetText()=='C1005X5R1C225K050BC'
 report['conditional_capacitor_substitutions']=d['conditional_capacitor_substitutions']
(out/'readback-check.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2));assert not outside
