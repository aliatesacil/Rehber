#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Bottom-only WSON supervisor plus mandatory local bypass, all prior rules kept."""
from pathlib import Path
import copy,hashlib,json
import pcbnew as p
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/supervisor-drv-candidate';O=S/'whole-board-cp';O.mkdir(exist_ok=True)
base=R/'hardware/v10/research/service-pad-candidate/whole-board-cp/problem.json';d=json.loads(base.read_text());bp=S/'rehber-pico1.kicad_pcb';b=p.LoadBoard(str(bp));fps={f.GetReference():f for f in b.GetFootprints()};refs={'U202','C210'}
def court(f):
 bs=[v.GetBoundingBox() for v in f.GraphicalItems() if v.GetLayer()==(p.B_CrtYd if f.GetLayer()==p.B_Cu else p.F_CrtYd)]
 return [min(v.GetLeft() for v in bs)//1000,min(v.GetTop() for v in bs)//1000,-(-max(v.GetRight() for v in bs)//1000),-(-max(v.GetBottom() for v in bs)//1000)]
# Build canonical top geometry, then mirror whole group onto B.
for ref,xy,angle in [('U202',(0,0),0),('C210',(-2.53,-.65),180)]:
 f=fps[ref]
 if f.GetLayer()!=p.F_Cu:f.Flip(f.GetPosition(),False)
 f.SetOrientation(p.EDA_ANGLE(angle,p.DEGREES_T));f.SetPosition(p.VECTOR2I(*(p.FromMM(v) for v in xy)));f.Flip(p.VECTOR2I(0,0),False)
entry=dict(ref='U202',mandatory=True,region=None,options=[])
for name in ['U202:1','C210:1']:
 ref,pin=name.split(':');d['functional_points'][name]=dict(ref=ref,pin=pin,net='MCU_3V3',entry='U202',options=[])
for rotation,angle in enumerate([0,90,180,-90]):
 members={}
 for ref in sorted(refs):
  f=fps[ref].Duplicate();b.Add(f);f.Rotate(p.VECTOR2I(0,0),p.EDA_ANGLE(angle,p.DEGREES_T));members[ref]=f
 cs={ref:court(f) for ref,f in members.items()};x0=min(v[0] for v in cs.values())-2;y0=min(v[1] for v in cs.values())-2;rows=[]
 for ref,f in members.items():
  c=cs[ref];rows.append(dict(ref=ref,side='B',rect=[c[0]-x0-2,c[1]-y0-2,c[2]-x0+2,c[3]-y0+2],kind='native WSON supervisor and mandatory bypass',rotate_relative=False,absolute_angle=round(f.GetOrientationDegrees(),6)))
 entry['options'].append(dict(side='B',rotation=rotation,w=max(v['rect'][2] for v in rows),h=max(v['rect'][3] for v in rows),members=rows,shadows=[]))
 for name in ['U202:1','C210:1']:
  ref,pin=name.split(':');q=next(v for v in members[ref].Pads() if v.GetNumber()==pin)
  d['functional_points'][name]['options'].append(dict(side=1,offset_um=[round(q.GetPosition().x/1000)-x0,round(q.GetPosition().y/1000)-y0]))
 for f in members.values():b.DeleteNative(f)
d['entries']=[a for a in d['entries'] if a['ref'] not in refs]+[entry]
d['functional_pairs'].append(dict(**{'from':'U202:1','to':'C210:1'},net='MCU_3V3',max_L1_um=1200,same_face=True,numeric_limit_is_project_assumption=True))
d.update(scope='242-part circuit; WSON U202/C210 mandatory B-side cell, real MFF2 and supported service pads; J2/J701 still envelopes',native_candidate_folder='supervisor-drv-candidate',base_problem_sha256=hashlib.sha256(base.read_bytes()).hexdigest(),grouped_refs=sorted(set(d.get('grouped_refs',[]))|refs),supervisor_height_screen=dict(part='TPS3808G33DRVR',max_package_mm=.8,solder_assumed_mm=.15,B_allocation_mm=1.4,conditional_margin_mm=.45,allowed_sides=['B'],physical_test=False),battery_flex_fully_reserved=False)
d['source_sha256'].update({str(v.relative_to(R)):hashlib.sha256(v.read_bytes()).hexdigest() for v in [base,bp,S/'design.json',S/'manifest.json',Path(__file__)]})
path=O/'problem.json';path.write_text(json.dumps(d,indent=2)+'\n');h=json.loads((base.parent/'initial-hint.json').read_text());h['placements']=[v for v in h['placements'] if v['ref'] not in refs];h.update(problem_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),unplaced=sorted({a['ref'] for a in d['entries']}-{v['ref'] for v in h['placements']}),all_mandatory_present=False,scope='Prior coordinates excluding changed supervisor group and unresolved service/eSIM; not a placement')
(O/'initial-hint.json').write_text(json.dumps(h,indent=2)+'\n');print(len(d['entries']),'entries;',sum(v['mandatory'] for v in d['entries']),'mandatory;',[(o['w'],o['h']) for o in entry['options']])
# Separate native gallery: only U202/C210, not the complete board.
gallery=p.BOARD();origin=p.VECTOR2I(p.FromMM(100),p.FromMM(100))
for ref in sorted(refs):
 f=fps[ref].Duplicate();gallery.Add(f);f.Move(origin)
 for q in f.Pads():
  if q.GetNumber() and q.GetNetname():
   n=gallery.FindNet(q.GetNetname())
   if not n:n=p.NETINFO_ITEM(gallery,q.GetNetname());gallery.Add(n)
   q.SetNet(n)
p.SaveBoard(str(S/'supervisor-bypass-cell.kicad_pcb'),gallery)
