import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
import os
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/bank-partition-'+k.lower())
import pcbnew as p,collections,math,json,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[2]
O=R/'hardware/v10/research/bank-pocket-clearance'
assert not (O/'review-manifest.json').exists()
def graph(rel):
 b=p.LoadBoard(str(R/rel));b.BuildConnectivity();cn=b.GetConnectivity();items={q.m_Uuid.AsString():q for q in [v for f in b.GetFootprints()for v in f.Pads()]+list(b.GetTracks())};adj=collections.defaultdict(set)
 pads={q.m_Uuid.AsString():(f.GetReference(),q.GetNumber(),q.GetNetname()) for f in b.GetFootprints()for q in f.Pads()}
 for u,q in items.items():
  for v in [*cn.GetConnectedPads(q),*cn.GetConnectedTracks(q)]:
   if q.GetNetCode()==v.GetNetCode():w=v.m_Uuid.AsString();adj[u].add(w);adj[w].add(u)
 for layer in [p.F_Cu,p.In1_Cu,p.In2_Cu,p.B_Cu]:
  copper=p.SHAPE_POLY_SET()
  for z in b.Zones():
   if z.GetNetname()=='GND'and not z.GetIsRuleArea()and z.GetLayer()==layer:copper.BooleanAdd(z.GetFilledPolysList(layer))
  for u,v in items.items():
   if not isinstance(v,p.PCB_VIA)or v.GetNetname()!='GND'or not v.IsOnLayer(layer):continue
   center=v.GetPosition();radius=(v.GetWidth(layer)+v.GetDrillValue())/4
   for i in range(copper.OutlineCount()):
    count=0
    for k in range(8):
     ang=math.pi*k/4;pt=p.VECTOR2I(round(center.x+radius*math.cos(ang)),round(center.y+radius*math.sin(ang)));count+=bool(copper.Contains(pt,i))
    if count>=4:node='filled_'+str(layer)+'_'+str(i);adj[u].add(node);adj[node].add(u)
 owner={};groups=[]
 for start in sorted(items):
  if start in owner:continue
  todo=[start];seen=set()
  while todo:
   u=todo.pop()
   if u in seen:continue
   seen.add(u);todo.extend(adj[u]-seen)
  k=len(groups)
  for u in seen:owner[u]=k
  groups.append(seen)
 return pads,owner,groups

def compare(old,new):
 A,ao,ag=graph(old);B,bo,bg=graph(new)
 common=A.keys()&B.keys()
 assert all(A[u]==B[u]for u in common)
 def differences(groups,owner):
  result=[]
  for group in groups:
   ps=group&common;sub=collections.defaultdict(list)
   for u in ps:sub[owner[u]].append(A[u])
   if len(sub)>1:result.append(sorted([sorted(v)for v in sub.values()]))
  return sorted(result)
 return {'old':old,'new':new,'common_pad_UUIDs':len(common),
         'old_common_pad_component_splits':differences(ag,bo),
         'old_common_pad_component_merges':differences(bg,ao)}
source='hardware/v10/research/vdd-filter-route/rehber-v33-vdd-filter.kicad_pcb'
previous='hardware/v10/research/parallel-bulk-candidate/rehber-v34-parallel-bulk.kicad_pcb'
current='hardware/v10/research/bank-pocket-clearance/rehber-v35-bank-clearance.kicad_pcb'
old=compare(source,previous)
assert len(old['old_common_pad_component_splits'])==1
assert any(('C902','1','NRF_MAIN_3V8')in group for group in old['old_common_pad_component_splits'][0])
checks=[compare(source,current),compare(previous,current)]
assert all(not q['old_common_pad_component_splits']for q in checks)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
report={'status':'PASS_ALL_COMMON_PAD_GROUPS_PRESERVED_C902_SPLIT_REPAIRED',
        'method':'native direct pad-track-via plus unioned filled GND copper components and 4of8 annulus samples',
        'limitations':'CAD graph only; direct SMD-to-plane contact without a via is not independently modeled; no impedance/physical proof',
        'previous_regression':old,'current_comparisons':checks,
        'source_sha256':{str(p.relative_to(R)):sha(p)for p in [Path(__file__),R/source,R/previous,R/current]},
        'physical_test':False,'goal_complete':False}
(O/'connectivity-audit.json').write_text(json.dumps(report,indent=2)+'\n')
print(report['status'])
