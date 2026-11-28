#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Full248 search branch using the verified native18-part power pattern.

Only relative coordinates are fixed in this branch. Product scope is intact.
"""
from pathlib import Path
import copy,hashlib,json
import pcbnew as p
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'stm32u575-placement';read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
m=read(O/'full248-problem.json');cn=read(O/'native-core-check.json');assert cn['parts']==18 and cn['DRC']==0 and cn['tracks_vias']==0
b=p.LoadBoard(str(O/'native-core/u575-core18.kicad_pcb'));fs={f.GetReference():f for f in b.GetFootprints()};refs=set(fs);assert len(refs)==18
old=copy.deepcopy(m);m['entries']=[e for e in m['entries'] if e['ref'] not in refs]
pointkeys={key for key,v in m['functional_points'].items() if v.get('entry') in refs};points={k:[] for k in pointkeys};options=[];temps=[]
for flip in [False,True]:
 for rot in range(4):
  temp=p.BOARD();group=[];origin=fs['U201'].GetPosition()
  for ref,source in fs.items():
   f=source.Duplicate();temp.Add(f);f.Move(-origin)
   if flip:f.Flip(p.VECTOR2I(0,0),False)
   f.Rotate(p.VECTOR2I(0,0),p.EDA_ANGLE(rot*90,p.DEGREES_T));group.append(f)
  courts={}
  for f in group:
   boxes=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==(p.F_CrtYd if f.GetLayer()==p.F_Cu else p.B_CrtYd)]
   courts[f.GetReference()]=[min(g.GetLeft() for g in boxes)//1000-2,min(g.GetTop() for g in boxes)//1000-2,-(-max(g.GetRight() for g in boxes)//1000)+2,-(-max(g.GetBottom() for g in boxes)//1000)+2]
  l=min(v[0] for v in courts.values());t=min(v[1] for v in courts.values());r=max(v[2] for v in courts.values());h=max(v[3] for v in courts.values());members=[];copper=[]
  for f in group:
   ref=f.GetReference();side='F' if f.GetLayer()==p.F_Cu else 'B';v=courts[ref]
   members.append(dict(ref=ref,side=side,rect=[v[0]-l,v[1]-t,v[2]-l,v[3]-t],center_um=[round(f.GetPosition().x/1000)-l,round(f.GetPosition().y/1000)-t],absolute_angle=f.GetOrientationDegrees(),rotate_relative=False,kind='Native18part power pattern; courtyard/stroke+2um guard; projected proximity only'))
   for j,a in enumerate(f.Pads()):
    if not a.GetNumber() or not any(p.IsCopperLayer(z) for z in a.GetLayerSet().Seq()):continue
    v=a.GetBoundingBox();copper.append(dict(ref=ref,pad_item=j,number=a.GetNumber(),net=a.GetNetname(),rect=[v.GetLeft()//1000-l,v.GetTop()//1000-t,-(-v.GetRight()//1000)-l,-(-v.GetBottom()//1000)-t]))
    key=ref+':'+a.GetNumber()
    if key in points:points[key].append(dict(offset_um=[round(a.GetPosition().x/1000)-l,round(a.GetPosition().y/1000)-t],side=int(side=='B')))
  main=next(f for f in group if f.GetReference()=='U201');options.append(dict(side='F' if main.GetLayer()==p.F_Cu else 'B',rotation=rot,w=r-l,h=h-t,members=members,shadows=[],edge_copper_rects=copper));temps.append(temp)
m['entries'].append(dict(ref='U201',mandatory=True,region=None,options=options))
for key,offsets in points.items():
 assert len(offsets)==8,key;m['functional_points'][key]['options']=offsets;m['functional_points'][key]['entry']='U201'
for q in m['functional_pairs']:
 if q['from'] in points and q['to'] in points:
  for i in range(8):
   a=points[q['from']][i];z=points[q['to']][i];dist=sum(abs(x-y) for x,y in zip(a['offset_um'],z['offset_um']))
   assert dist<=q['max_L1_um']-2,(q,i,dist)
   if q.get('same_face',True):assert a['side']==z['side']
# Internal nonoverlap has native DRC evidence. External entry rules remain.
m['hard_nonoverlap_pairs']=[q for q in m['hard_nonoverlap_pairs'] if not(set(q)<=refs)]
m['functional_clusters']=[q for q in m['functional_clusters'] if not(set(q)<=refs)]
assert not any(set(q['entries'])&refs for q in m['functional_gaps'])
assert len(m['entries'])==176 and sum(len(e['options'][0]['members']) for e in m['entries'])==246
assert m['fixed']==old['fixed'] and m['exclusions']==old['exclusions'] and m['functional_gaps']==old['functional_gaps']
assert {x['ref'] for e in m['entries'] for x in e['options'][0]['members']}|{'LS401','J2'}=={x['ref'] for e in old['entries'] for x in e['options'][0]['members']}|{'LS401','J2'}
m['u575_power_pattern_branch']=dict(native_parts=18,native_DRC=0,native_open=51,options=8,source_model_sha256=sha(O/'full248-problem.json'),all_product248_parts_retained=True,rigid_relative_pattern=True,unrestricted_infeasibility_not_implied=True,HDI_reservations_qualified=False)
m['scope']='Full248-part branch: native18-part supply pattern transforms as one rigid two-face cell with8poses. All other175entries, all248physicalparts and mechanical/RF constraints compulsory. This branch limits relative powercell coordinates only; failure does not exclude the unrestricted193entry model. No paths/HDI/fullfit qualification.'
(O/'full248-power-pattern-problem.json').write_text(json.dumps(m,indent=2)+'\n')
sources=[Path(__file__),O/'full248-problem.json',O/'native-core-check.json',O/'native-core/u575-core18.kicad_pcb']
(O/'power-pattern-check.json').write_text(json.dumps(dict(status='FULL248_NATIVE18_PATTERN_BRANCH_BUILT',entries=176,movable_members=246,total_parts=248,pattern_parts=18,pattern_options=8,native_DRC=0,native_open=51,internal_power_proximity_checks=17*8,full_fit_proven=False,goal_complete=False,source_sha256={str(f.relative_to(R)):sha(f) for f in sources}),indent=2)+'\n')
print('Full248 branch:176entries/246movable members; native18pattern8options/136internalproximitychecks; all product parts retained.')
