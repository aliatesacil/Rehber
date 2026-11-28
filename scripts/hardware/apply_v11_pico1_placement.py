#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Validate solver boxes, then transform only the 242-part native SiP candidate."""
from pathlib import Path
import argparse,copy,hashlib,json,os,re
import pcbnew as p
from functional_placement import check_functional_solution
from review_folder import select_review_folder

ROOT=Path(__file__).resolve().parents[2];SRC=ROOT/'hardware/v10/research/pico1-candidate'
ap=argparse.ArgumentParser();ap.add_argument('--solution',default='solution-anchored.json');ap.add_argument('--review-folder');args=ap.parse_args()
STUDY=select_review_folder(ROOT,SRC,args.review_folder)
if args.review_folder in ("service-pad-candidate","supervisor-drv-candidate"):SRC=STUDY
assert Path(args.solution).name==args.solution
problem=STUDY/'whole-board-cp/problem.json';d=json.loads(problem.read_text())
sp=problem.with_name(args.solution);r=json.loads(sp.read_text())
assert r['status'] in ['FEASIBLE','OPTIMAL'],'No feasible solution; no output changed'
assert r['problem_sha256']==hashlib.sha256(problem.read_bytes()).hexdigest()
for name,sha in d['source_sha256'].items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==sha,name
entries={a['ref']:a for a in d['entries']};chosen={a['ref']:a for a in r['placements']}
assert len(chosen)==len(r['placements']) and len(set(r['unplaced']))==len(r['unplaced'])
assert set(chosen).isdisjoint(r['unplaced']) and set(chosen)|set(r['unplaced'])==set(entries)
assert all(a['ref'] in chosen for a in d['entries'] if a['mandatory'])
check_functional_solution(d,r)
def contains(a,b):return a[0]<=b[0] and a[1]<=b[1] and a[2]>=b[2] and a[3]>=b[3]
def overlap(a,b):return a[0]<b[2] and b[0]<a[2] and a[1]<b[3] and b[1]<a[3]
placed=copy.deepcopy(d['fixed']);shadows=[]
for ref,c in chosen.items():
 a=entries[ref];assert type(c['option']) is int and 0<=c['option']<len(a['options'])
 o=a['options'][c['option']];x,y=c['x'],c['y'];assert type(x) is int and type(y) is int
 envelope=[x,y,x+o['w'],y+o['h']];assert contains([2000,2000,45000,39000],envelope)
 if a.get('region'):assert contains(a['region'],envelope)
 for member,shadow in [(v,False) for v in o['members']]+[(v,True) for v in o['shadows']]:
  v=copy.deepcopy(member);xx,yy,x2,y2=v['rect'];v['rect']=[x+xx,y+yy,x+x2,y+y2];v['fixed']=False
  assert contains([2000,2000,45000,39000],v['rect']) and not any(overlap(v['rect'],e) for e in d['exclusions']),ref
  (shadows if shadow else placed).append(v)
allboxes=placed+shadows
assert len({v['ref'] for v in placed})==len(placed)
for i,a in enumerate(allboxes):
 for z in allboxes[i+1:]:assert a['side']!=z['side'] or not overlap(a['rect'],z['rect']),(a['ref'],z['ref'])
source=SRC/'rehber-pico1.kicad_pcb';b=p.LoadBoard(str(source));fps={f.GetReference():f for f in b.GetFootprints()}
assert len(fps)==242
candidates=set(d['candidate_only_refs']);inside={a['ref'] for a in placed}&set(fps)-candidates
def court(f):
 layer=p.B_CrtYd if f.GetLayer()==p.B_Cu else p.F_CrtYd
 bs=[v.GetBoundingBox() for v in f.GraphicalItems() if v.GetLayer()==layer]
 return [min(v.GetLeft() for v in bs)//1000,min(v.GetTop() for v in bs)//1000,-(-max(v.GetRight() for v in bs)//1000),-(-max(v.GetBottom() for v in bs)//1000)]
for a in placed:
 ref=a['ref']
 if ref not in inside or a.get('fixed'):continue
 f=fps[ref]
 if ('B' if f.GetLayer()==p.B_Cu else 'F')!=a['side']:f.Flip(f.GetPosition(),False)
 f.SetOrientation(p.EDA_ANGLE(a['absolute_angle'],p.DEGREES_T));c=court(f)
 f.Move(p.VECTOR2I((100000+a['rect'][0]+2-c[0])*1000,(100000+a['rect'][1]+2-c[1])*1000))
 assert contains([v+100000 for v in a['rect']],court(f)),ref
# Stage every excluded real footprint, including unresolved interface envelopes.
for i,ref in enumerate(sorted(set(fps)-inside)):
 fps[ref].SetPosition(p.VECTOR2I(p.FromMM(165+(i%8)*10),p.FromMM(100+(i//8)*10)))
for item in list(b.GetDrawings()):
 if isinstance(item,p.PCB_TEXT):b.DeleteNative(item)
t=p.PCB_TEXT(b);t.SetText(f'PICO1-N8R2 PLACEMENT REVIEW: {len(inside)} INSIDE / {242-len(inside)} STAGED\n242 COMPONENTS RETAINED; NO ROUTES; NOT FOR MANUFACTURE');t.SetPosition(p.VECTOR2I(p.FromMM(102),p.FromMM(94)));t.SetTextSize(p.VECTOR2I(p.FromMM(.7),p.FromMM(.7)));t.SetLayer(p.Dwgs_User);b.Add(t)
OUT=STUDY/'joint-placement';OUT.mkdir(exist_ok=True)
p.SaveBoard(str(OUT/'rehber-pico1-placement.kicad_pcb'),b)
(OUT/'rehber-pico1-placement.kicad_pro').write_text(json.dumps({'meta':{'filename':'rehber-pico1-placement.kicad_pro','version':1}},indent=2)+'\n')
table=(SRC/'fp-lib-table').read_text()
for uri in re.findall(r'\(uri "([^"]+)"\)',table):
 if '${KIPRJMOD}' in uri:
  absolute=Path(uri.replace('${KIPRJMOD}',str(SRC))).resolve();table=table.replace(uri,'${KIPRJMOD}/'+os.path.relpath(absolute,OUT))
(OUT/'fp-lib-table').write_text(table)
report=dict(scope='Conditional native XY placement, not full fit or routed hardware',placements=placed,shadows=shadows,
 inside_native_refs=sorted(inside),staged_native_refs=sorted(set(fps)-inside),candidate_only_refs=sorted(candidates),
 problem_sha256=r['problem_sha256'],solution_file=args.solution,solution_sha256=hashlib.sha256(sp.read_bytes()).hexdigest(),
 source_board_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),full_fit_proven=False,physical_test=False)
(OUT/'placement.json').write_text(json.dumps(report,indent=2)+'\n')
print(len(inside),'inside;',242-len(inside),'staged; native readback audit still required')
