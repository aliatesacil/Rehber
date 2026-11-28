#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Deterministic whole-BOM rectangle packing, not routing or manufacturing approval.
Uses courtyard bounding boxes. Candidate interfaces are explicitly non-electrical
reservations. Keeps the active board untouched. Run under scripts/env.sh.
"""
import argparse, hashlib, json, math, random
from pathlib import Path
import pcbnew as p
root=Path(__file__).resolve().parents[2]
parser=argparse.ArgumentParser();parser.add_argument('--trials',type=int,default=None);parser.add_argument('--compact-resistors',action='store_true');parser.add_argument('--compact-rf',action='store_true');parser.add_argument('--esim-envelope',action='store_true');parser.add_argument('--compact-camera-charge',action='store_true');parser.add_argument('--compact-speaker',action='store_true');parser.add_argument('--ov3660-outline',action='store_true');parser.add_argument('--assembly-clearance',action='store_true');parser.add_argument('--search-corners',action='store_true');parser.add_argument('--switch-clearance',action='store_true');parser.add_argument('--motor-egress',action='store_true');parser.add_argument('--passive-pool',action='store_true');parser.add_argument('--camera-bypass',action='store_true');parser.add_argument('--camera-power-groups',action='store_true');parser.add_argument('--modem-tolerance',action='store_true');parser.add_argument('--ldo-caps',action='store_true');parser.add_argument('--lte-bypass',action='store_true');parser.add_argument('--power-groups',action='store_true');parser.add_argument('--compact-charger','--compact-power',dest='compact_charger',action='store_true');args=parser.parse_args()
if args.compact_charger:args.power_groups=True
if args.power_groups:args.lte_bypass=True
if args.lte_bypass:args.ldo_caps=True
if args.ldo_caps:args.modem_tolerance=True
if args.modem_tolerance:args.camera_power_groups=True
if args.camera_power_groups:args.camera_bypass=True
if args.camera_bypass:args.passive_pool=True
if args.passive_pool:args.motor_egress=True
if args.motor_egress:args.switch_clearance=True
if args.switch_clearance:args.search_corners=True
if args.search_corners:args.assembly_clearance=True
if args.assembly_clearance:args.ov3660_outline=True
if args.ov3660_outline:args.compact_speaker=True
if args.compact_speaker:args.compact_camera_charge=True
if args.compact_camera_charge:args.esim_envelope=True
if args.esim_envelope:args.compact_rf=True
if args.compact_rf:args.compact_resistors=True
if args.trials is None:args.trials=512 if args.passive_pool else (160 if args.search_corners else 80)
assert args.trials>0
out=root/('hardware/v10/research/compact-esim/joint-placement' if args.esim_envelope else ('hardware/v10/research/compact-interfaces/joint-placement' if args.compact_rf else ('hardware/v10/research/compact-passives/joint-placement' if args.compact_resistors else 'hardware/v10/research/joint-placement')));out.mkdir(parents=True,exist_ok=True)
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
boardpath=root/'hardware/v10/electrical/rehber-v10-electrical.kicad_pcb'
compact=json.loads((root/'hardware/v10/research/compact-passives/manifest.json').read_text()) if args.compact_resistors else None
substitutions={v['ref']:v for v in compact['selected']} if compact else {}
rf_manifest=json.loads((root/'hardware/v10/research/compact-interfaces/manifest.json').read_text()) if args.compact_rf else None
rf_refs={'J301','J601'} if rf_manifest else set()
def rf_footprint():
 return p.FootprintLoad(str(root/'hardware/v10/research/compact-interfaces/RehberCompactRF.pretty'),'IPEX_20449_MHF4_Mated_REVIEW')
dtr_refs={'U704','U705','U706','U707'} if args.compact_camera_charge else set()
def dtr_footprint():
 return p.FootprintLoad(str(root/'hardware/v10/research/txu-dtr-candidate/RehberCandidates.pretty'),'TI_DTR0012A_TXU0104_REFERENCE_ONLY')
speaker_refs={'LS401'} if args.compact_speaker else set()
def speaker_footprint():
 return p.FootprintLoad(str(root/'hardware/v10/research/compact-speaker/RehberSpeaker.pretty'),'PUI_AS01208MS_SC12_REVIEW')
def substitute(board):
 if args.lte_bypass:
  from lte_bypass_geometry import place
  place(board)
 if args.ldo_caps:
  from ldo_caps_geometry import substitute_outputs
  substitute_outputs(board)
 if args.modem_tolerance:
  from modem_tolerance_geometry import amend
  amend(next(f for f in board.GetFootprints() if f.GetReference()=='U601'))
 for old in list(board.GetFootprints()):
  ref=old.GetReference()
  if ref not in substitutions and ref not in rf_refs and ref not in dtr_refs and ref not in speaker_refs:continue
  s=substitutions.get(ref,dict(mpn='TXU0104DTRR' if ref in dtr_refs else '20449-001E-03'))
  new=rf_footprint() if ref in rf_refs else p.FootprintLoad(str(root/'hardware/v10/research/compact-passives/RehberCompact.pretty'),'Panasonic_ERJ1RH_0201')
  if ref in dtr_refs:new=dtr_footprint()
  if ref in speaker_refs:new=speaker_footprint();s=dict(mpn='AS01208MS-SC12-WP-R')
  board.Add(new)
  new.SetReference(ref);new.SetValue(s['mpn'] if ref in rf_refs else old.GetValue());new.SetFPID(p.LIB_ID('RehberCompactRF','IPEX_20449_MHF4_Mated_REVIEW') if ref in rf_refs else p.LIB_ID('RehberCompact','Panasonic_ERJ1RH_0201'));new.SetPosition(old.GetPosition())
  if ref in dtr_refs:new.SetValue('TXU0104DTRR');new.SetFPID(p.LIB_ID('RehberCandidates','TI_DTR0012A_TXU0104_REFERENCE_ONLY'))
  if ref in speaker_refs:new.SetValue('AS01208MS-SC12-WP-R');new.SetFPID(p.LIB_ID('RehberSpeaker','PUI_AS01208MS_SC12_REVIEW'))
  if old.GetLayer()==p.B_Cu:new.Flip(new.GetPosition(),False)
  field=p.PCB_FIELD(new,new.GetNextFieldId(),'MPN');field.SetText(s['mpn']);field.SetVisible(False);new.AddField(field)
  new.SetOrientation(old.GetOrientation());nets={q.GetNumber():q.GetNet() for q in old.Pads()}
  for q in new.Pads():
   if q.GetNumber():q.SetNet(nets[q.GetNumber()])
  board.DeleteNative(old)
 if rf_manifest:
  f=rf_footprint();board.Add(f);f.SetReference('J202');f.SetValue('20449-001E-03');f.SetFPID(p.LIB_ID('RehberCompactRF','IPEX_20449_MHF4_Mated_REVIEW'))
  fld=p.PCB_FIELD(f,f.GetNextFieldId(),'MPN');fld.SetText('20449-001E-03');fld.SetVisible(False);f.AddField(fld)
  for q in f.Pads():
   if q.GetNumber():q.SetNet(board.FindNet('WIFI_RF_50R' if q.GetNumber()=='1' else 'GND'))
 if args.compact_camera_charge:
  f=p.FootprintLoad(str(root/'hardware/v10/research/charge-contacts/RehberCharge.pretty'),'Rehber_Charge_2Pads_REVIEW');board.Add(f);f.SetReference('J1');f.SetFPID(p.LIB_ID('RehberCharge','Rehber_Charge_2Pads_REVIEW'))
  for q in f.Pads():q.SetNet(board.FindNet('CHARGE_5V' if q.GetNumber()=='1' else 'GND'))
b=p.LoadBoard(str(boardpath));substitute(b);fps={f.GetReference():f for f in b.GetFootprints()}
design={a['ref']:a for a in json.loads((root/'hardware/v10/electrical/design.json').read_text())}
mech=json.loads((root/'mechanical/v11/interface.json').read_text())
# Integer 0.001mm geometry, round rectangles outward.
S=1000
rect=lambda x,y,w,h:(round(x*S),round(y*S),round((x+w)*S),round((y+h)*S))
def intersects(a,b):return a[0]<b[2] and b[0]<a[2] and a[1]<b[3] and b[1]<a[3]
def contains(a,b):return a[0]<=b[0] and a[1]<=b[1] and a[2]>=b[2] and a[3]>=b[3]
def cut(free,used):
 new=[]
 for a in free:
  if not intersects(a,used):new.append(a);continue
  if a[0]<used[0]<a[2]:new.append((a[0],a[1],used[0],a[3]))
  if a[0]<used[2]<a[2]:new.append((used[2],a[1],a[2],a[3]))
  if a[1]<used[1]<a[3]:new.append((a[0],a[1],a[2],used[1]))
  if a[1]<used[3]<a[3]:new.append((a[0],used[3],a[2],a[3]))
 new=list(dict.fromkeys(new))
 return [a for i,a in enumerate(new) if not any(i!=j and contains(b,a) for j,b in enumerate(new))]
def courtyard(f):
 layer=p.B_CrtYd if f.GetLayer()==p.B_Cu else p.F_CrtYd
 bs=[s.GetBoundingBox() for s in f.GraphicalItems() if s.GetLayer()==layer];assert bs
 assert p.FromMM(1)==1000000
 vals=(min(a.GetLeft() for a in bs),min(a.GetTop() for a in bs),max(a.GetRight() for a in bs),max(a.GetBottom() for a in bs))
 return tuple(v//1000 if i<2 else -(-v//1000) for i,v in enumerate(vals))
rows={}
for ref,f in fps.items():
 a=courtyard(f);rows[ref]=dict(ref=ref,w=a[2]-a[0]+4,h=a[3]-a[1]+4,group=design[ref].get('group','control'),kind='active courtyard',angle=f.GetOrientationDegrees(),source_rect=a)
for ref in substitutions:
 if round(fps[ref].GetOrientationDegrees())%180==90:rows[ref].update(w=904,h=1404)
 else:rows[ref].update(w=1404,h=904)
for ref in rf_refs|({'J202'} if rf_manifest else set()):
 if round(fps[ref].GetOrientationDegrees())%180==90:rows[ref].update(w=5004,h=3204)
 else:rows[ref].update(w=3204,h=5004)
# Conservatively square off all 2mm corner chamfers: no position can occupy a
# diagonal corner accidentally. Shape is a subset of the real board polygon.
base=[rect(2,2,43,37)]
for r in [rect(2,2,21,29),rect(43,2,2,2),rect(43,37,2,2),rect(2,37,2,2)]:base=cut(base,r)
def make_fixed():
 fixed={'F':[], 'B':[]}
 # Preserve actual modules; LTE-bypass variant releases the MCU XY. Existing courtyard
 # overhang is retained and reported, never treated as board-fit approval.
 for ref in (['U601','U301','U604'] if args.lte_bypass else ['U601','U201','U301','U604']):
  f=fps[ref];a=courtyard(f);side='B' if f.GetLayer()==p.B_Cu else 'F'
  fixed[side].append(dict(ref=ref,rect=tuple(v-100*S for v in a),kind='fixed active courtyard'))
 if args.lte_bypass:
  from lte_bypass_geometry import POSITIONS
  for ref in POSITIONS:
   a=courtyard(fps[ref]);fixed['B'].append(dict(ref=ref,rect=tuple(v-100*S for v in a),kind='fixed LTE supply capacitor; opposite-face vias/loop unqualified'))
 cam=next(a for a in mech['items'] if a['ref']=='CAM')
 fixed['F'].append(dict(ref='CAM_BODY',rect=rect(*cam['origin'][:2],*cam['size'][:2]),kind='camera volume projection'))
 # Speaker rotated180: contacts face inward. Body position remains at SPK;
 # unlike former blanket SPK exclusion, LS401 owns its own reservation.
 f=fps['LS401'].Duplicate();f.SetOrientation(p.EDA_ANGLE(180,p.DEGREES_T))
 # Footprint fab body is centred at its origin; body dimensions15x8mm.
 f.SetPosition(p.VECTOR2I(p.FromMM(111.6),p.FromMM(135.3)))
 if args.compact_speaker:f.SetOrientation(p.EDA_ANGLE(0,p.DEGREES_T));f.SetPosition(p.VECTOR2I(p.FromMM(111.6),p.FromMM(134)))
 a=courtyard(f)
 fixed['F'].append(dict(ref='LS401',rect=tuple(v-100*S for v in a),kind='speaker courtyard; body/contacts need revalidation',position_mm=[111.6,134 if args.compact_speaker else 135.3],angle=0 if args.compact_speaker else 180))
 # Existing battery FPC connector reservation, not a vetted replacement footprint.
 bc=next(a for a in mech['items'] if a['ref']=='BATCONN')
 fixed['F'].append(dict(ref='J2',rect=rect(*bc['origin'][:2],*bc['size'][:2]),kind='BM25 candidate envelope, not active DF65'))
 return fixed
for ref in dtr_refs:rows[ref]['kind']='TXU0104DTRR reference courtyard; assembly unqualified'
fixed=make_fixed()
camera_extra_refs=set()
if args.ov3660_outline:
 camera_source=json.loads((root/'hardware/v10/research/ov3660-camera/source.json').read_text())
 fixed['F']=[v for v in fixed['F'] if v['ref']!='CAM_BODY']
 for part in camera_source['allocation_rectangles_mm']:
  fixed['F'].append(dict(ref=part['ref'],rect=tuple(round(v*S) for v in part['rect']),kind='OV3660 provisional unfolded outline allocation'))
 camera_extra_refs={'CAM_NECK','CAM_TAIL'}
if args.esim_envelope:
 esim=json.loads((root/'hardware/v10/research/compact-esim/screen.json').read_text())
 for side,rs in fixed.items():
  for row in rs:
   if row['ref']=='U604':
    x,y,x2,y2=row['rect'];w,h=esim['candidate_envelope_mm'];cx=(x+x2)/(2*S);cy=(y+y2)/(2*S)
    row['rect']=rect(cx-w/2,cy-h/2,w,h);row['kind']='ST4SIM300M WLCSP envelope only; no pin orientation/escape qualification'
candidate_only={'J2','J701'}|({'U604'} if args.esim_envelope else set())
fixed_refs={v['ref'] for items in fixed.values() for v in items}
items=[dict(a) for ref,a in rows.items() if ref not in fixed_refs]
for a in items:
 if a['ref']=='J701':a.update(w=14800,h=6800,kind='FH34SRJ candidate + provisional cable access',sides=['B'])
 elif a['ref']=='J1':a.update(kind='two charge pads; full restraint/sealing NOT reserved',sides=['B'])
 elif args.lte_bypass and a['ref']=='U201':a['sides']=['B']
 else:a['sides']=['F','B']
if args.assembly_clearance:
 assembly=json.loads((root/('hardware/v10/research/switch-clearance/constraints.json' if args.switch_clearance else 'hardware/v10/research/assembly-clearance/constraints.json')).read_text())
 for rule in assembly['height_constraints']:
  next(v for v in items if v['ref']==rule['ref'])['sides']=rule['allowed_sides']
motor_rules={}
if args.motor_egress:
 motor_constraints=json.loads((root/'hardware/v10/research/motor-egress/constraints.json').read_text())
 motor_rules={v['ref']:v for v in motor_constraints['terminations']}
 for a in items:
  if a['ref'] in motor_rules:
   a['sides']=['B']
   a['region']=tuple(round(v*S) for v in motor_rules[a['ref']]['region_mm'])
   # Both existing solder-land footprints start at 0 degrees; flipping can
   # reverse the angle, but a relative quarter-turn gives a vertical column.
   assert round(fps[a['ref']].GetOrientationDegrees())%180==0
   a['rotations']=[True]
# Missing connections have explicit space reservations, not invented pad geometries.
if not args.compact_camera_charge:items += [dict(ref='J1',w=6000,h=4000,kind='unqualified charge-contact envelope',group='charger',sides=['B'])]
if not rf_manifest:items.append(dict(ref='J202',w=4350,h=5050,kind='unqualified WiFi RF interface envelope',group='service_and_rf',sides=['B']))
physical_items=[dict(a) for a in items]
camera_cells={}
if args.camera_bypass:
 cell_source=json.loads((root/('hardware/v10/research/camera-ldo-packing/cells.json' if args.ldo_caps else 'hardware/v10/research/camera-power-groups/cells.json' if args.camera_power_groups else 'hardware/v10/research/camera-bypass/cells.json')).read_text())
 camera_cells={v['ref']:v for v in cell_source['cells']}
 if args.power_groups:
  power_source=json.loads((root/('hardware/v10/research/power-groups-compact/cells.json' if args.compact_charger else 'hardware/v10/research/power-groups/cells.json')).read_text())
  camera_cells.update({v['ref']:v for v in power_source['cells']})
 cell_caps={r for v in camera_cells.values() for r in v.get('members_refs',v['capacitors'])}
 items=[a for a in items if a['ref'] not in cell_caps]
 for a in items:
  if a['ref'] in camera_cells:
   template=camera_cells[a['ref']]['variants']['F:0']
   a.update(w=template['w'],h=template['h'])
   if args.power_groups and a['ref'] in {'U1','U2','U3','U4'}:a['rotations']=[0,1,2,3]
# Reserve the RF no-copper central bounding box on the opposite face too.
# Precompute offsets using actual KiCad transformations, including a flipped
# asymmetric cable courtyard. The conservative rectangle encloses the polygon.
rf_offsets={}
if rf_manifest:
 for ref in rf_refs|{'J202'}:
  for side in ('F','B'):
   for rotate in (False,True):
    f=fps[ref].Duplicate();b.Add(f)
    if ('B' if f.GetLayer()==p.B_Cu else 'F')!=side:f.Flip(f.GetPosition(),False)
    if rotate:f.Rotate(f.GetPosition(),p.EDA_ANGLE(90,p.DEGREES_T))
    c=courtyard(f);cx=round(p.ToMM(f.GetPosition().x)*S);cy=round(p.ToMM(f.GetPosition().y)*S)
    w,h=(1580,1500) if round(f.GetOrientationDegrees())%180==90 else (1500,1580)
    rf_offsets[(ref,side,rotate)]=(cx-w//2-c[0],cy-h//2-c[1],cx+w//2-c[0],cy+h//2-c[1])
    b.DeleteNative(f)
# Drill bounds transformed through the actual flipped/rotated KiCad footprint.
# Reserve the opposite face so neither a module nor a camera/FPC block covers it.
hole_offsets={}
if args.assembly_clearance:
 for ref,original in fps.items():
  if not any(q.GetDrillSize().x for q in original.Pads()):continue
  for side in ('F','B'):
   for rotate in (False,True):
    f=original.Duplicate();b.Add(f)
    if ('B' if f.GetLayer()==p.B_Cu else 'F')!=side:f.Flip(f.GetPosition(),False)
    if rotate:f.Rotate(f.GetPosition(),p.EDA_ANGLE(90,p.DEGREES_T))
    c=courtyard(f);rs=[];margin=assembly['hole_clearance_mm']*S
    for q in f.Pads():
     if not q.GetDrillSize().x:continue
     assert q.GetDrillSize().x==q.GetDrillSize().y, 'Slot needs separate transformed drill geometry'
     cx=p.ToMM(q.GetPosition().x)*S;cy=p.ToMM(q.GetPosition().y)*S
     radius=p.ToMM(q.GetDrillSize().x)*S/2+margin
     rs.append((math.floor(cx-radius)-c[0],math.floor(cy-radius)-c[1],math.ceil(cx+radius)-c[0],math.ceil(cy+radius)-c[1]))
    hole_offsets[(ref,side,rotate)]=rs;b.DeleteNative(f)


def run(seed):
 rng=random.Random(seed);free={s:list(base) for s in ('F','B')};placed=[]
 # First 80 trials reproduce the prior search exactly. Further trials evaluate
 # all free-rectangle corners and vary the fit score; dimensions never shrink.
 corners=args.search_corners and seed>=80
 mode=(seed-80)%4 if corners else 0
 for side,rs in fixed.items():
  for a in rs:free[side]=cut(free[side],a['rect']);placed.append(dict(a,side=side,fixed=True))
 def order_priority(a):
  if args.power_groups and a['ref']=='U1':return -1 # bootstrap consumes a narrow opposite-face slot
  if corners and a['sides']==['F']:return 0
  if args.motor_egress and a['ref'] in motor_rules:return 1
  if rf_manifest and a['ref'] in rf_refs|{'J202'}|({'J201'} if args.assembly_clearance else set()):return (2 if args.motor_egress else 1) if corners else 0
  # Allocate components restricted to the scarce upper face before movable
  # two-sided passives. Otherwise a high count can strand required regulators.
  if corners:return 3 if args.motor_egress else 2
  return 2 if args.motor_egress else 1
 order=sorted(items,key=lambda a:(order_priority(a),-(a['w']*a['h'])*((1 if seed==0 else rng.uniform(.65,1.35)))))
 unplaced=[]
 for a in order:
  candidates=[]
  for side in a['sides']:
   for rotate in a.get('rotations',[False,True]):
    w,h=(a['h'],a['w']) if int(rotate)%2 else (a['w'],a['h'])
    for fr in free[side]:
     if 'region' in a:
      region=a['region']
      fr=(max(fr[0],region[0]),max(fr[1],region[1]),min(fr[2],region[2]),min(fr[3],region[3]))
     fw,fh=fr[2]-fr[0],fr[3]-fr[1]
     if w>fw or h>fh:continue
     anchors=[(fr[0],fr[1])]
     if corners:anchors=sorted(set((x,y) for x in (fr[0],fr[2]-w) for y in (fr[1],fr[3]-h)))
     if args.power_groups and a['ref'] in camera_cells:
      # Opposite-face members need their own anchor edges. Main-face corners
      # alone can miss a bootstrap slot between modem and camera projections.
      variant=camera_cells[a['ref']]['variants'][f'{side}:{int(rotate)}']
      for member in variant['members']:
       if member.get('side',side)==side:continue
       mx,my,mx2,my2=member['rect']
       for ofr in free[member['side']]:
        xs={fr[0],fr[2]-w,ofr[0]-mx,ofr[2]-mx2}
        ys={fr[1],fr[3]-h,ofr[1]-my,ofr[3]-my2}
        anchors += [(x,y) for x in xs for y in ys if fr[0]<=x<=fr[2]-w and fr[1]<=y<=fr[3]-h]
      anchors=sorted(set(anchors))
     for ax,ay in anchors:
      if a['ref'] in camera_cells:
       variant=camera_cells[a['ref']]['variants'][f'{side}:{int(rotate)}']
       opposite_members=[m for m in variant['members'] if m.get('side',side)!=side]
       if any(not any(contains(fr2,(ax+m['rect'][0],ay+m['rect'][1],ax+m['rect'][2],ay+m['rect'][3])) for fr2 in free[m['side']]) for m in opposite_members):continue
      if (a['ref'],side,rotate) in rf_offsets:
       ox,oy,ox2,oy2=rf_offsets[(a['ref'],side,rotate)]
       ko=(ax+2+ox,ay+2+oy,ax+2+ox2,ay+2+oy2)
       other='B' if side=='F' else 'F'
       if not any(contains(c,ko) for c in free[other]):continue
      if (a['ref'],side,rotate) in hole_offsets:
       other='B' if side=='F' else 'F'
       boxes=[(ax+2+x,ay+2+y,ax+2+x2,ay+2+y2) for x,y,x2,y2 in hole_offsets[(a['ref'],side,rotate)]]
       if any(not any(contains(c,ko) for c in free[other]) for ko in boxes):continue
      short,long=min(fw-w,fh-h),max(fw-w,fh-h)
      area=fw*fh-w*h
      metrics=((short,area),(area,short),(long,short),(ay+h,ax+w))[mode]
      # Prefer opposing boundaries in alternate trials to reduce repeated strips.
      tie_y=-ay if corners and seed%8>=4 else ay
      tie_x=-ax if corners and seed%16>=8 else ax
      score=(*metrics,tie_y,tie_x,side,rotate)
      candidates.append((score,side,rotate,(ax,ay,ax+w,ay+h)))
  if not candidates:unplaced.append(a['ref']);continue
  _,side,rotate,r=min(candidates)
  if a['ref'] not in camera_cells:free[side]=cut(free[side],r)
  if (a['ref'],side,rotate) in rf_offsets:
   ox,oy,ox2,oy2=rf_offsets[(a['ref'],side,rotate)]
   ko=(r[0]+2+ox,r[1]+2+oy,r[0]+2+ox2,r[1]+2+oy2)
   free['B' if side=='F' else 'F']=cut(free['B' if side=='F' else 'F'],ko)
  for x,y,x2,y2 in hole_offsets.get((a['ref'],side,rotate),[]):
   free['B' if side=='F' else 'F']=cut(free['B' if side=='F' else 'F'],(r[0]+2+x,r[1]+2+y,r[0]+2+x2,r[1]+2+y2))
  if a['ref'] in camera_cells:
   variant=camera_cells[a['ref']]['variants'][f'{side}:{int(rotate)}']
   assert variant['w']==r[2]-r[0] and variant['h']==r[3]-r[1]
   for member in variant['members']:
    x,y,x2,y2=member['rect'];child=(r[0]+x,r[1]+y,r[0]+x2,r[1]+y2)
    member_side=member.get('side',side);free[member_side]=cut(free[member_side],child)
    placed.append(dict(ref=member['ref'],rect=child,side=member_side,rotate_relative=False,absolute_angle=member['absolute_angle'],cell_parent=a['ref'],kind=rows[member['ref']]['kind'],fixed=False))
  else:placed.append(dict(ref=a['ref'],rect=r,side=side,rotate_relative=rotate,kind=a['kind'],fixed=False))
 if camera_cells:
  unplaced += [ref for parent in list(unplaced) if parent in camera_cells for ref in camera_cells[parent].get('members_refs',camera_cells[parent]['capacitors'])]
 if args.passive_pool and not any(not ref.startswith(('R','C')) for ref in unplaced):
  from passive_packing import pack_pool
  pool=[a for a in items if a['ref'].startswith(('R','C'))]
  assert all(a['sides']==['F','B'] and a['ref'] not in motor_rules and not any(k[0]==a['ref'] for k in hole_offsets) for a in pool)
  pool_refs={a['ref'] for a in pool}
  anchors=[a for a in placed if a['ref'] not in pool_refs]
  shadows=[]
  for a in anchors:
   key=(a['ref'],a['side'],a.get('rotate_relative',False));r=a['rect'];other='B' if a['side']=='F' else 'F'
   offsets=hole_offsets.get(key,[])+([rf_offsets[key]] if key in rf_offsets else [])
   for x,y,x2,y2 in offsets:shadows.append(dict(side=other,rect=(r[0]+2+x,r[1]+2+y,r[0]+2+x2,r[1]+2+y2)))
  for mode in range(6):
   repair,missing=pack_pool(pool,base,anchors,shadows,seed*6+mode)
   if (len(missing),sum(rows[r]['w']*rows[r]['h'] for r in missing))<(len(unplaced),sum(rows[r]['w']*rows[r]['h'] for r in unplaced)):
    placed,unplaced=anchors+repair,missing
 return placed,unplaced
best=None
required_inside={a['ref'] for a in items if not a['ref'].startswith(('R','C'))} if args.search_corners else set()
for seed in range(args.trials):
 placed,unplaced=run(seed)
 if seed and seed%64==0:print('progress',seed,'/',args.trials,flush=True)
 key=(len(required_inside & set(unplaced)),len(unplaced),sum(rows[r]['w']*rows[r]['h'] for r in unplaced if r in rows))
 if best is None or key<best[0]:best=(key,seed,placed,unplaced);print('seed',seed,'unplaced',len(unplaced),'required unplaced',key[0],flush=True)
 if not unplaced:break
if args.search_corners and best[0][0]:
 if args.power_groups:
  (out/'search-failure.json').write_text(json.dumps(dict(seed=best[1],unplaced=best[3],required_missing=sorted(required_inside & set(best[3])),trials=args.trials,source_PCB_preserved=True,full_fit_proven=False),indent=2)+'\n')
 raise SystemExit('No trial retained all required non-R/C parts; existing review files preserved. Increase trials or change placement constraints.')
_,seed,placed,unplaced=best
hole_shadows=[]
for a in placed:
 key=(a['ref'],a['side'],a.get('rotate_relative',False));r=a['rect']
 for x,y,x2,y2 in hole_offsets.get(key,[]):
  hole_shadows.append(dict(ref=a['ref'],side='B' if a['side']=='F' else 'F',rect=(r[0]+2+x,r[1]+2+y,r[0]+2+x2,r[1]+2+y2)))
if args.assembly_clearance:assert len(hole_shadows)==3, 'All three service holes must be reserved'
rf_shadows=[]
for a in placed:
 key=(a['ref'],a['side'],a.get('rotate_relative',False))
 if key in rf_offsets:
  x,y,x2,y2=rf_offsets[key];r=a['rect']
  rf_shadows.append(dict(ref=a['ref'],side='B' if a['side']=='F' else 'F',rect=(r[0]+2+x,r[1]+2+y,r[0]+2+x2,r[1]+2+y2)))
if rf_manifest:assert len(rf_shadows)==3,'All RF ports must be allocated for shadow area audit'
for shadow in rf_shadows+hole_shadows:
 for a in placed:
  if shadow['side']==a['side']:assert not intersects(shadow['rect'],a['rect']),(shadow,a)
# Independent pairwise box validation, including fixed/fixed conflicts.
conflicts=[]
for i,a in enumerate(placed):
 for c in placed[i+1:]:
  if a['side']==c['side'] and intersects(a['rect'],c['rect']):conflicts.append([a['ref'],c['ref']])
# Mapped electrical footprints retain all pads/nets but NO previous copper after relocation.
candidate=p.LoadBoard(str(boardpath));substitute(candidate)
for t in list(candidate.GetTracks()):candidate.DeleteNative(t)
for z in list(candidate.Zones()):candidate.DeleteNative(z)
lookup={f.GetReference():f for f in candidate.GetFootprints()}
for i,ref in enumerate(sorted(set(unplaced)|candidate_only)):
 if ref in lookup:lookup[ref].SetPosition(p.VECTOR2I(p.FromMM(160+(i%12)*12),p.FromMM(105+(i//12)*12)))
for a in placed:
 ref=a['ref']
 if ref not in lookup or ref in candidate_only:continue
 f=lookup[ref]
 if a['fixed']:
  if ref=='LS401':f.SetOrientation(p.EDA_ANGLE(a['angle'],p.DEGREES_T));f.SetPosition(p.VECTOR2I(*(p.FromMM(v) for v in a['position_mm'])))
  continue
 if ('B' if f.GetLayer()==p.B_Cu else 'F')!=a['side']:f.Flip(f.GetPosition(),False)
 if 'absolute_angle' in a:f.SetOrientation(p.EDA_ANGLE(a['absolute_angle'],p.DEGREES_T))
 elif a['rotate_relative']:f.Rotate(f.GetPosition(),p.EDA_ANGLE(90,p.DEGREES_T))
 got=courtyard(f);dest=a['rect'];dx=dest[0]+100*S+2-got[0];dy=dest[1]+100*S+2-got[1]
 f.Move(p.VECTOR2I(p.FromMM(dx/S),p.FromMM(dy/S)))
 actual=courtyard(f);assert contains(tuple(v+100*S for v in dest),actual),(ref,actual,dest)
# Annotate only projections/placeholder interfaces on Dwgs.User. Active incompatible
# J2/J701 footprints stay outside the board, visibly not substituted silently.
for a in placed:
 if a['ref'] not in {'CAM_BODY','J1','J2','J202','J701'}|candidate_only|camera_extra_refs:continue
 if rf_manifest and a['ref']=='J202':continue
 if args.compact_camera_charge and a['ref']=='J1':continue
 x,y,x2,y2=[100+v/S for v in a['rect']]
 sh=p.PCB_SHAPE();sh.SetShape(p.SHAPE_T_RECT);sh.SetStart(p.VECTOR2I(p.FromMM(x),p.FromMM(y)));sh.SetEnd(p.VECTOR2I(p.FromMM(x2),p.FromMM(y2)));sh.SetLayer(p.Dwgs_User);sh.SetWidth(p.FromMM(.12));candidate.Add(sh)
text=p.PCB_TEXT(candidate);text.SetText('V11 JOINT XY STUDY - NOT ROUTED / NOT FIT APPROVED\n'+('/'.join(sorted(candidate_only)))+' are candidate boxes only; active footprints remain outside');text.SetPosition(p.VECTOR2I(p.FromMM(123),p.FromMM(95)));text.SetTextSize(p.VECTOR2I(p.FromMM(.8),p.FromMM(.8)));text.SetLayer(p.Dwgs_User);candidate.Add(text)
if args.ov3660_outline:
 note=p.PCB_TEXT(candidate);note.SetText('OV3660 MECHANICAL STUDY ONLY - current 1.3V core / firmware NOT compatible');note.SetPosition(p.VECTOR2I(p.FromMM(123),p.FromMM(92)));note.SetTextSize(p.VECTOR2I(p.FromMM(.8),p.FromMM(.8)));note.SetLayer(p.Dwgs_User);candidate.Add(note)
p.SaveBoard(str(out/'joint-xy-review.kicad_pcb'),candidate)
def union_area(rs):
 xs=sorted(set(v for a in rs for v in (a[0],a[2])));total=0
 for x,x2 in zip(xs,xs[1:]):
  ys=sorted((a[1],a[3]) for a in rs if a[0]<=x and a[2]>=x2)
  length=0;end=None
  for y,y2 in ys:
   if end is None or y>end:length+=y2-y;end=y2
   elif y2>end:length+=y2-end;end=y2
  total+=(x2-x)*length
 return total/S**2
initial_free={side:list(base) for side in ('F','B')}
for side,rs in fixed.items():
 for a in rs:initial_free[side]=cut(initial_free[side],a['rect'])
free_area={side:union_area(rs) for side,rs in initial_free.items()}
required=sum(a['w']*a['h']/S**2 for a in physical_items)+sum((a['rect'][2]-a['rect'][0])*(a['rect'][3]-a['rect'][1])/S**2 for a in rf_shadows+hole_shadows)
real_outline_area=abs(sum(ax*cy-cx*ay for (ax,ay),(cx,cy) in zip(mech['board']['outline_xy'],mech['board']['outline_xy'][1:]+mech['board']['outline_xy'][:1])))/2
chamfer_credit=2*(real_outline_area-union_area(base))
area_screen=dict(optimistic_real_outline_deficit_mm2=round(max(0,required-sum(free_area.values())-chamfer_credit),4),all_corner_area_credit_mm2=chamfer_credit,board_subset_area_per_face_mm2=union_area(base),available_after_fixed_mm2=free_area,movable_required_mm2=round(required,4),minimum_area_deficit_mm2=round(max(0,required-sum(free_area.values())),4),scope='exact area bound for this conservative rectangular model only, not physical impossibility')
# Sensitivity only: stock0201 rectangles, not approved electrical substitutions.
libroot=root/'.tools/kicad/usr/share/kicad/footprints'
small=p.FootprintLoad(str(libroot/'Resistor_SMD.pretty'),'R_0201_0603Metric');sr=courtyard(small);small_area=(sr[2]-sr[0])*(sr[3]-sr[1])/S**2
sensitivity=[]
for label,refs in [('100 resistor footprints',[r for r in rows if r.startswith('R')]),('100nF 10V capacitors',[r for r in rows if r.startswith('C') and design[r]['value']=='100nF 10V'])]:
 saving=sum(rows[r]['w']*rows[r]['h']/S**2-small_area for r in refs)
 sensitivity.append(dict(case=label,refs=sorted(refs),count=len(refs),hypothetical_0201_courtyard_area_mm2=small_area,area_saving_mm2=round(saving,4),approved=False))
report=dict(candidate_only_refs=sorted(candidate_only),esim_envelope_only=args.esim_envelope,crossface_RF_reservations=[dict(a,rect_mm=[v/S for v in a['rect']]) for a in rf_shadows],rf_substitutions=sorted(rf_refs),added_interfaces=['J202'] if rf_manifest else [],resistor_substitutions=list(substitutions),variant='63 compact resistors + 3 MHF4 RF candidates' if rf_manifest else ('63 Panasonic ERJ1RH resistor candidates' if compact else 'baseline courtyards'),passive_size_sensitivity=sensitivity,area_screen=area_screen,scope='joint conservative courtyard-box XY heuristic with provisional connectors; not an electrical/height/assembly fit proof',board_sha256=hashlib.sha256(boardpath.read_bytes()).hexdigest(),body_mm=mech['body_mm'],seed=seed,trials_requested=args.trials,trials_run=seed+1 if not unplaced else args.trials,placements=[dict(a,rect_mm=[v/S for v in a['rect']]) for a in placed],unplaced_refs=unplaced,pairwise_box_conflicts=conflicts,BOM_footprints_accounted_for=len(fps),missing_interfaces_reserved=['J1'] if rf_manifest else ['J1','J202'],candidate_interfaces=['J2/BM25','J701/FH34SRJ'],substituted_translators=False,full_XY_allocation=not unplaced and not conflicts,full_fit_proven=False,active_PCB_modified=False,manufacturing_ready=False,limitations=['Active J2 and J701 remain staged outside in review PCB; candidate boxes have no electrical pads.','Fixed module/speaker courtyard overhang kept; no assembly clearance approval.','Movable component heights, FPC path, latch/service access and enclosure mounts not checked.','No decoupling distance, current-loop, RF, antenna or route feasibility guarantee.','No circuit component omitted to force fit; J1/J202 provisional areas are not validated footprints.','Rotated speaker body/contact alignment needs dedicated verification before adoption.','Heuristic failure is not proof of impossibility; only enumerated placements are evidence.'])
if args.esim_envelope:
 report['variant']='63 compact resistors + 3 MHF4 candidates + non-electrical eSIM envelope'
 report['limitations'].append('U604 WLCSP is a non-electrical envelope. Old MFF2 footprint remains outside. Exact SKU, pin orientation, unused pins, fine-line/microvia escape and profile provisioning unresolved; no guaranteed usable area gain.')
if rf_manifest:
 report['limitations']=[v.replace('J1/J202 provisional areas','J1 provisional area') for v in report['limitations']]
 report['limitations'] += [v for v in rf_manifest['limitations'] if 'Joint XY packing' not in v]
 report['limitations'].append('RF central no-copper polygon bounded conservatively on opposite face; full RF transitions still unqualified.')
if args.compact_camera_charge:
 report.update(variant='63 compact resistors + 3 MHF4 + 4 DTR translators + charge pads + eSIM envelope',added_interfaces=['J1','J202'],missing_interfaces_reserved=[],substituted_translators=True,translator_substitutions=sorted(dtr_refs),charge_contact_footprint=True)
 report['limitations']=[v.replace('J1 provisional area','J1 contact footprint') for v in report['limitations']]
 report['limitations'].append('J1 pad footprint includes no upper PCB restraint, dock key, seals or ESD/polarity protection. DTR source is a reference land trace, not an assembly-qualified footprint. This is not a complete mechanical allocation.')
if args.compact_speaker:
 report['speaker_substitution']='AS01208MS-SC12-WP-R'
 report['variant']+=' + PUI compact speaker reference'
 report['limitations'].append('Speaker body-relative pad datum, polarity, gasket-tab extension and preload are provisional; 2cc measurement cavity is NOT reserved. Required acoustic enclosure cannot be inferred from 13x8mm footprint. Firmware/power limiting and actual intelligibility remain unqualified.')
if args.ov3660_outline:
 report['camera_outline_candidate']='Seeed-linked OV3660 module';report['mechanical_only_refs']=['CAM_BODY','CAM_NECK','CAM_TAIL']
 report['limitations'].append('OV3660 outline only: active1.3V camera core and OV2640 firmware are incompatible. Tail contact pitch/width drawing ambiguous, purchase SKU unknown, mounting/optics/FPC-to-J701 unresolved. No camera electrical substitution.')
if args.assembly_clearance:
 report['assembly_constraints']=assembly;report['crossface_hole_reservations']=[dict(a,rect_mm=[v/S for v in a['rect']]) for a in hole_shadows]
 report['limitations'].append('Only U202/U501 assembled height side limits checked. Three service drill boxes reserve opposite-face copper/component area; probe pin protrusion and complete fixture access not designed. Other heights still unqualified.')
if args.search_corners:
 report['search_method']='First80 legacy trials, then upper-only parts before two-sided parts, four anchors per free rectangle with short-side/area/long-side/bottom-left scores and reflected coordinate ties. Same physical constraints.'
 report['selected_search_method']='legacy' if seed<80 else 'four-corner mode '+str((seed-80)%4)
 report['required_inside_refs']=sorted(required_inside)
 report['required_inside_missing']=sorted(required_inside & set(unplaced))
 report['limitations'].append('Ranking first retains all non-R/C movable footprints; remaining R/C are still circuit requirements, not optional omissions. Count is not a functional-completion metric.')
if args.switch_clearance:
 report['limitations']=[v for v in report['limitations'] if not v.startswith('Only U202/U501')]
 report['limitations'].append('Five upper-face height rules applied: U202/U501 and SW1/SW201/SW202. Switch actuator reach, lateral space, overload stop and sealing are not designed. Remaining BOM heights are unqualified.')
if args.motor_egress:
 report['motor_egress_constraints']=motor_constraints
 report['limitations'].append('M501/M502 are unchanged solder lands, now constrained to B-side left/right exit regions with vertical pad columns. Regions do not reserve full wire paths, insulation/bend dimensions, strain relief or enclosure attachment.')
if args.passive_pool:
 report['passive_pool_search']=dict(eligible_refs=sorted(a['ref'] for a in items if a['ref'].startswith(('R','C'))),modes_per_valid_trial=6,method='After each complete non-R/C placement, repack all two-sided no-drill R/C as grouped geometry at four corners. Preserve trial if repair is worse.',unchanged_dimensions=True,decoupling_and_routing_qualified=False)
 report['limitations'].append('Global R/C pool improves box allocation only; equal-size reference ordering is arbitrary and cannot qualify bypass proximity or functional routing.')
if args.camera_bypass:
 report['camera_bypass_cells']=cell_source
 report['limitations'].append('U704-U707 remain grouped with their eight existing100nF capacitors within a chosen1.2mm supply-pad-center target. This is not a trace-length or loop-impedance qualification. Other camera bypass/coupling/FFC proximity remains unqualified.')
if args.camera_power_groups:
 report['camera_power_groups']=True
 report['limitations'].append('Three camera LDOs and SCCB now move with eight more input/output supply capacitors;1.35/1.5mm geometric targets. Thermal vias,copper,ground return and FFC bypass remain unresolved. All16grouped caps retain original footprints.')
if args.modem_tolerance:
 report['modem_tolerance_courtyard']=dict(ref='U601',maximum_body_mm=[16.0,17.9,2.6],per_side_assembly_clearance_mm=3,centerline_WH_mm=[22.0,23.9],stroke_mm=.05,bounding_WH_at90deg_mm=[23.95,22.05],source='https://quectel.com/content/uploads/2024/04/Quectel_EG800Q_Series_Hardware_Design_V1.1.pdf',printed_page=56)
 report['limitations'].append('U601 courtyard includes maximum body tolerance and3mm centerline gap. Courtyard extends outside PCB;case/assembly service access and full height stack remain unqualified.')
if args.ldo_caps:
 report['conditional_capacitor_substitutions']=['C702','C705','C708']
 report['variant']+=' + three conditional0402 LDO output capacitors'
 report['limitations']=[v.replace('All16grouped caps retain original footprints.','Three output capacitors use conditional0402 footprints; other13grouped caps unchanged.') for v in report['limitations']]
 report['limitations'].append('C702/C705/C708 effective capacitance,ESR,aging and load transients not qualified. Area changes are conditional geometry only.')
if args.lte_bypass:
 report['lte_bypass_group']=dict(refs=sorted(['C15','C16','C17','C601','C602','C603']),side='B',numeric_limits_are_design_choices=True,HF_pad_XY_limit_mm=1.6,bulk_pad_XY_limit_mm=2.5,modem_fixed=True,MCU_relocated_on_backside=True,source='https://quectel.com/content/uploads/2024/04/Quectel_EG800Q_Series_Hardware_Design_V1.1.pdf',printed_pages=[27,28],loop_routing_qualified=False)
 report['limitations'].append('C15/C16/C17/C601/C602/C603 fixed on B close in XY to modem VBAT42/43 on F. Vias,loop impedance,effective capacitance,thermal/height and2A transient performance unqualified. U201 now movable on B; old mechanical positions no longer match.')
if args.power_groups:
 report['power_cells']=power_source
 report['limitations'].append('U1-U4 move with25support parts including3inductors;30chosenXYpair targets. C1oppositeU1. All footprints unchanged;short/wide traces,thermal vias,EMI,effectiveC,assembly and full routing not qualified.')
(out/'joint-xy.json').write_text(json.dumps(report,indent=2)+'\n')
print('Result',len(placed),'allocated boxes;',len(unplaced),'unplaced;',len(conflicts),'conflicts; active board unchanged')
