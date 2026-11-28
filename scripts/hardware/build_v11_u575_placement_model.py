#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Complete248-part model delta from independently read native footprints.

Native courtyard/edge/proximity screening only; HDI paths and assembly remain
unqualified. All peripheral/flex/antenna/fixture reservations are preserved.
"""
from pathlib import Path
import copy,hashlib,json,itertools
import pcbnew as p
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-placement';O.mkdir(exist_ok=True)
source=B/'stm32u575-3v3-candidate';F=source/'full-candidate';mf=B/'nrf9151-joint-layout/dtq-group-problem.json'
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
old=read(mf);m=copy.deepcopy(old);d=read(source/'core-spec.json');removed=set(d['removed_ESP_only_parts']);added={x['ref'] for x in d['added_parts']}
b=p.LoadBoard(str(F/'rehber-v11-u575-3v3.kicad_pcb'));fps={f.GetReference():f for f in b.GetFootprints()}
assert len(fps)==248
newrefs=added|{'U201'}
m['entries']=[e for e in m['entries'] if e['ref'] not in removed|{'U201'}]
# Correct only intended old pad net labels; their physical reserves stay equal.
for e in m['entries']:
 for opt in e['options']:
  for q in opt['edge_copper_rects']:
   if e['ref']=='R203':q['net']='GND' if q['number']=='1' else 'MCU_BOOT0'
   elif e['ref']=='J201' and q['number']=='5':q['net']='MCU_BOOT0'

pairs=[('A1','C202'),('B18','C1101'),('J1','C1102'),('K16','C1103'),('C1','C1104'),('A11','C1105'),('C17','C1106'),('J17','C1107'),('J17','C1108'),('H16','C1109'),('H16','C1110'),('A17','C1111'),('K2','C1112'),('A17','C1113'),('K2','C1114'),('G17','C211')]
pointpins={r:set() for r in newrefs};pointpins['U201']={a for a,c in pairs}
for c in added:
 if c.startswith('C'):pointpins[c].add('1')
m['functional_points']={k:v for k,v in m['functional_points'].items() if v.get('entry') not in removed|{'U201'}}
m['functional_pairs']=[q for q in m['functional_pairs'] if q['from'] in m['functional_points'] and q['to'] in m['functional_points']]
temps=[]
for ref in sorted(newrefs):
 options=[];points={pin:[] for pin in pointpins[ref]}
 for side in ['F','B']:
  for rot in range(4):
   temp=p.BOARD();f=fps[ref].Duplicate();temp.Add(f);f.SetPosition(p.VECTOR2I(0,0));f.SetOrientation(p.EDA_ANGLE(0,p.DEGREES_T))
   if side=='B':f.Flip(p.VECTOR2I(0,0),False)
   f.Rotate(p.VECTOR2I(0,0),p.EDA_ANGLE(rot*90,p.DEGREES_T))
   layer=p.F_CrtYd if side=='F' else p.B_CrtYd
   boxes=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==layer];assert boxes,ref
   l=min(q.GetLeft() for q in boxes)//1000-2;t=min(q.GetTop() for q in boxes)//1000-2
   r=-(-max(q.GetRight() for q in boxes)//1000)+2;h=-(-max(q.GetBottom() for q in boxes)//1000)+2
   copper=[]
   for j,a in enumerate(f.Pads()):
    if not any(p.IsCopperLayer(z) for z in a.GetLayerSet().Seq()):continue
    q=a.GetBoundingBox();copper.append(dict(ref=ref,pad_item=j,number=a.GetNumber(),net=a.GetNetname(),rect=[q.GetLeft()//1000-l,q.GetTop()//1000-t,-(-q.GetRight()//1000)-l,-(-q.GetBottom()//1000)-t]))
    if a.GetNumber() in points:points[a.GetNumber()].append(dict(offset_um=[round(a.GetPosition().x/1000)-l,round(a.GetPosition().y/1000)-t],side=int(side=='B')))
   # Test fixture reserve follows the full native courtyard on the other face.
   shadows=[] if not ref.startswith('TP') else [dict(ref=ref,side='B' if side=='F' else 'F',rect=[0,0,r-l,h-t],kind='Opposite-face probe support reserve; project assumption, fixture unqualified')]
   options.append(dict(side=side,rotation=rot,w=r-l,h=h-t,members=[dict(ref=ref,side=side,rect=[0,0,r-l,h-t],center_um=[-l,-t],absolute_angle=f.GetOrientationDegrees(),rotate_relative=False,kind='Native courtyard/stroke plus2um guard; conditional component/process')],shadows=shadows,edge_copper_rects=copper))
   temps.append(temp)
 m['entries'].append(dict(ref=ref,mandatory=True,region=None,options=options))
 for pin,values in points.items():
  assert len(values)==8,(ref,pin)
  a=next(a for a in fps[ref].Pads() if a.GetNumber()==pin)
  m['functional_points'][ref+':'+pin]=dict(ref=ref,pin=pin,net=a.GetNetname(),entry=ref,options=values)
# C211 is now a specified local NRST capacitor; retain its native geometry.
reset=next(e for e in m['entries'] if e['ref']=='C211');reset['mandatory']=True
# C211 has four legacy orientations, not C202's eight. Read its own native pin.
reset_points=[]
for opt in reset['options']:
 temp=p.BOARD();f=fps['C211'].Duplicate();temp.Add(f);f.SetPosition(p.VECTOR2I(0,0))
 if f.GetLayer()==p.B_Cu:f.Flip(p.VECTOR2I(0,0),False)
 f.SetOrientation(p.EDA_ANGLE(0,p.DEGREES_T))
 if opt['side']=='B':f.Flip(p.VECTOR2I(0,0),False)
 f.Rotate(p.VECTOR2I(0,0),p.EDA_ANGLE(opt['rotation']*90,p.DEGREES_T));temps.append(temp)
 boxes=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==(p.F_CrtYd if opt['side']=='F' else p.B_CrtYd)]
 l=min(q.GetLeft() for q in boxes)//1000-2;t=min(q.GetTop() for q in boxes)//1000-2
 a=next(a for a in f.Pads() if a.GetNumber()=='1')
 reset_points.append(dict(offset_um=[round(a.GetPosition().x/1000)-l,round(a.GetPosition().y/1000)-t],side=int(opt['side']=='B')))
m['functional_points']['C211:1']=dict(ref='C211',pin='1',entry='C211',net='MCU_EN',options=reset_points)
for ball,cap in pairs:
 net=d['pin_nets'][ball];assert m['functional_points'][cap+':1']['net']==net
 m['functional_pairs'].append(dict(**{'from':'U201:'+ball,'to':cap+':1'},net=net,max_L1_um=1500,same_face=False,numeric_limit_is_project_assumption=True,
  scope='Pad-center projected L1 <=1.498mm after2um numerical guard. Either face allowed by AN5373; via stack/actual path and ground return still require native routing qualification.'))
m['functional_gaps']=[q for q in m['functional_gaps'] if not(set(q['entries'])&removed)]
m['hard_nonoverlap_pairs']=[q for q in m['hard_nonoverlap_pairs'] if not(set(q)&removed)]
m['functional_clusters']=[q for q in m['functional_clusters'] if not(set(q)&removed)]
m['functional_clusters'].append(['U201','C201','C202','C211',*sorted(added-{'TP1101','TP1102'})])
m['scope']='Complete248-part U5753.3V candidate,193entries/246movablephysical members+LS401/J2 fixedparts. All camera/FPC/LTE/GNSS/eSIM/IOX/audio/haptic/power/case/fixture reservations retained. New power/NRST anchors allow either face at1.5mm project projectedL1 limit; not routed loop/HDI or assembly qualification. No fullfit credit.'
m['native_candidate_folder']=str(F.relative_to(R));m['new_physical_ref_count']=248;m['parent_problem_sha256']=sha(mf)
m['u575_variant']=dict(full_candidate_check=str((source/'candidate-check.json').relative_to(R)),removed_ESP_only_parts=sorted(removed),added_parts=sorted(added),MCU_part='STM32U575OIY6Q / conditional',mode='3.3V / LDO only',new_supply_NRST_pairs=16,core_HDI_reserve_qualified=False,firmware_ported=False)
m['u575_height_scope']='Old complete_height_audit retained only as historical input. New WLCSP max0.59mm perDS13737; capacitor exactMPN/height/DCbias/ESR and assemblystack unqualified. No complete248 height audit.'
m['full_fit_proven']=False
expected=set(fps);actual={z['ref'] for e in m['entries'] for z in e['options'][0]['members']}|{'LS401','J2'}
assert actual==expected,(actual^expected)
assert len(m['entries'])==193 and sum(len(e['options'][0]['members']) for e in m['entries'])==246
assert old['fixed']==m['fixed'] and old['exclusions']==m['exclusions'] and old['functional_gaps']==m['functional_gaps']
assert all(q['from'] in m['functional_points'] and q['to'] in m['functional_points'] for q in m['functional_pairs'])
assert all(len(v['options'])==len(next(e for e in m['entries'] if e['ref']==v['entry'])['options']) for v in m['functional_points'].values() if 'entry' in v)
for e in old['entries']:
 if e['ref'] not in removed|{'U201','R203','J201','C211'}:assert e==next(x for x in m['entries'] if x['ref']==e['ref']),e['ref']
(O/'full248-problem.json').write_text(json.dumps(m,indent=2)+'\n')
inputs=[Path(__file__),mf,F/'rehber-v11-u575-3v3.kicad_pcb',source/'core-spec.json',source/'candidate-check.json']
record=dict(status='COMPLETE248_NATIVE_MODEL_DELTA_BUILT',entries=193,movable_physical_members=246,total_physical_parts=248,new_options_checked=136,new_projected_supply_reset_pairs=16,
 prior_fixed_flex_camera_antenna_and_exclusion_reservations_unchanged=True,prior_electrical_gaps_unchanged=True,body_target_mm=[47,41,9.85],mass_target_g_including_strap_buckle=60,
 projected_pad_distance_limit_um=1500,numerical_guard_um=2,new_power_pairs_can_cross_face=True,actual_route_or_loop_qualified=False,HDI_escape_reserve_qualified=False,full_fit_proven=False,goal_complete=False,
 source_sha256={str(f.relative_to(R)):sha(f) for f in inputs})
(O/'model-build-check.json').write_text(json.dumps(record,indent=2)+'\n')
print('Full248 model built:193entries,246movable members,16new power/reset proximity pairs; prior mechanical/RF constraints unchanged.')
