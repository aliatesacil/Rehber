#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independently validate whole-board coordinates, then save a review PCB."""
from pathlib import Path
from review_folder import select_review_folder
from functional_placement import check_functional_solution
import sys,json,hashlib,copy,shutil
import argparse
ap=argparse.ArgumentParser();ap.add_argument('--compact-power',action='store_true');ap.add_argument('--solution',default='solution.json');ap.add_argument('--review-folder');ap.add_argument('--problem-file',type=Path);args=ap.parse_args();assert Path(args.solution).name==args.solution
root=Path(__file__).resolve().parents[2];folder=root/('hardware/v10/research/power-groups-compact' if args.compact_power else 'hardware/v10/research/power-groups');out=folder/'whole-board-cp'
problem=args.problem_file.resolve() if args.problem_file else out/'problem.json';out=problem.parent;d=json.loads(problem.read_text());r=json.loads((out/args.solution).read_text())
assert hashlib.sha256(problem.read_bytes()).hexdigest()==r['problem_sha256']
for rel,digest in d['source_sha256'].items():assert hashlib.sha256((root/rel).read_bytes()).hexdigest()==digest,rel
target=select_review_folder(root,folder,args.review_folder);auditout=target/'whole-board-cp';auditout.mkdir(parents=True,exist_ok=True)
if target!=folder:
 for rel in ['cells.json','joint-placement/joint-xy-review.kicad_pro','joint-placement/fp-lib-table']:
  destfile=target/rel;destfile.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(folder/rel,destfile)
 for name in ['problem.json',args.solution]:
  if (out/name).resolve()!=(auditout/name).resolve():shutil.copyfile(out/name,auditout/name)
audit=dict(status=r['status'],applied=False,full_fit_proven=False)
if r['status'] not in ['FEASIBLE','OPTIMAL']:
 audit['reason']='No feasible coordinates returned; existing PCB/report preserved.'
 (auditout/'apply-check.json').write_text(json.dumps(audit,indent=2)+'\n');print(audit);sys.exit(0)
entries={a['ref']:a for a in d['entries']};chosen={a['ref']:a for a in r['placements']}
assert len(chosen)==len(r['placements']) and len(set(r['unplaced']))==len(r['unplaced'])
assert set(chosen)|set(r['unplaced'])==set(entries) and not set(chosen)&set(r['unplaced'])
assert all(ref in chosen for ref,a in entries.items() if a['mandatory'])
functional_pairs=check_functional_solution(d,r)
def overlap(a,b):return a[0]<b[2] and b[0]<a[2] and a[1]<b[3] and b[1]<a[3]
def contains(a,b):return a[0]<=b[0] and a[1]<=b[1] and a[2]>=b[2] and a[3]>=b[3]
placed=copy.deepcopy(d['fixed']);shadows=[]
for ref,c in chosen.items():
 a=entries[ref];assert type(c['option']) is int and 0<=c['option']<len(a['options'])
 o=a['options'][c['option']];x,y=c['x'],c['y'];assert type(x) is int and type(y) is int
 envelope=[x,y,x+o['w'],y+o['h']];assert contains([2000,2000,45000,39000],envelope)
 if a.get('region'):assert contains(a['region'],envelope)
 for member,is_shadow in [(m,False) for m in o['members']]+[(m,True) for m in o['shadows']]:
  m=copy.deepcopy(member);xx,yy,x2,y2=m['rect'];m['rect']=[x+xx,y+yy,x+x2,y+y2];m['fixed']=False
  assert contains([2000,2000,45000,39000],m['rect'])
  assert not any(overlap(m['rect'],e) for e in d['exclusions']),m['ref']
  (shadows if is_shadow else placed).append(m)
assert len({a['ref'] for a in placed})==len(placed)
allboxes=placed+shadows
for i,a in enumerate(allboxes):
 for c in allboxes[i+1:]:
  assert a['side']!=c['side'] or not overlap(a['rect'],c['rect']),(a['ref'],c['ref'])
# Reuse only the native save/report stage after proving all placement geometry.
path=root/'scripts/hardware/pack_v11_joint.py';sys.argv=[str(path),'--compact-power' if args.compact_power else '--power-groups'];ns={'__file__':str(path)}
source=path.read_text();exec(compile(source.split('best=None\nrequired_inside=')[0],str(path),'exec'),ns)
ns['required_inside']={a['ref'] for a in ns['items'] if not a['ref'].startswith(('R','C'))}
ns['best']=((0,len(r['unplaced']),0),0,placed,r['unplaced'])
staging=target/'apply-staging';staging.mkdir(exist_ok=True);ns['out']=staging
save_source=source[source.index('_,seed,placed,unplaced=best'):]
# Solver coordinates and dx/dy are integer micrometres. Float FromMM(dx/S)
# truncates some exact translations by one KiCad nanometre, shifting RF shadows.
# Keep the historical inventory compiler intact; execute its save stage with
# exact units rather than weakening the independent RF geometry check.
old_move='p.FromMM(dx/S),p.FromMM(dy/S)'
assert save_source.count(old_move)==1
save_source=save_source.replace(old_move,'dx*1000,dy*1000')
exec(compile(save_source,str(path),'exec'),ns)
report=json.loads((staging/'joint-xy.json').read_text())
assert not report['pairwise_box_conflicts'] and not report['required_inside_missing']
report.update(seed=None,trials_requested=0,trials_run=0,search_method='Simultaneous CP-SAT with rigid functional groups and cross-face bootstrap',selected_search_method='Whole-board CP-SAT',whole_board_cp=dict(solution_file=args.solution,solution_sha256=hashlib.sha256((out/args.solution).read_bytes()).hexdigest(),problem_sha256=r['problem_sha256'],status=r['status'],time_limit_seconds=r['time_limit_seconds'],optimality_proven=r['optimality_proven'],mandatory_entries=sum(a['mandatory'] for a in entries.values()),placement_grid_um=r.get('placement_grid_um',1),hint_options_locked=r.get('hint_options_locked',False),placed_entries=len(chosen),physical_fit_proven=False))
report['passive_pool_search'].update(modes_per_valid_trial=0,method='Eligibility inventory only; this result placed R/C jointly in whole-board CP-SAT, not in the six-mode heuristic')
report['native_translation_arithmetic']='Integer nanometres from integer micrometres; no float FromMM conversion'
if functional_pairs:
 report['functional_proximity']=dict(pairs=functional_pairs,gaps=d['functional_gaps'],scope=d['functional_scope'])
 mandatory_rc={ref for ref,a in entries.items() if a['mandatory'] and ref.startswith(('R','C'))}
 pool=report['passive_pool_search'];pool['fixed_functional_RCs']=sorted(mandatory_rc)
 pool['eligible_refs']=[ref for ref in pool['eligible_refs'] if ref not in mandatory_rc]
if r.get('solver'):
 report.update(search_method=r['solver'],selected_search_method=r['solver'])
 report['whole_board_cp']['solver']=r['solver']
 report['passive_pool_search']['method']=r['solver']
(staging/'joint-xy.json').write_text(json.dumps(report,indent=2)+'\n')
# Save-stage pad readback catches orientation/polarity errors before promotion.
p=ns['p'];native=p.LoadBoard(str(staging/'joint-xy-review.kicad_pcb'));fps={f.GetReference():f for f in native.GetFootprints()}
assert set(fps)==set(ns['fps'])
for ref,f in fps.items():
 sig=lambda obj:sorted((q.GetNumber(),q.GetNetname(),q.GetSize().x,q.GetSize().y,q.GetShape()) for q in obj.Pads())
 assert sig(f)==sig(ns['fps'][ref]),ref
for a in placed:
 ref=a['ref']
 if ref not in fps or ref in ns['candidate_only']:continue
 f=fps[ref];got=ns['courtyard'](f);expected=[n+100000 for n in a['rect']]
 assert contains(expected,got),ref
 assert ('B' if f.GetLayer()==p.B_Cu else 'F')==a['side']
dest=target/'joint-placement';dest.mkdir(exist_ok=True)
for name in ['joint-xy-review.kicad_pcb','joint-xy.json']:
 if (dest/name).exists():
  baseline=auditout/'baseline';baseline.mkdir(exist_ok=True);shutil.copyfile(dest/name,baseline/name)
 (staging/name).replace(dest/name)
if not any(staging.iterdir()):staging.rmdir() # KiCad may also create a project file
audit.update(solution_file=args.solution,solution_sha256=hashlib.sha256((out/args.solution).read_bytes()).hexdigest(),saved_board_sha256=hashlib.sha256((dest/'joint-xy-review.kicad_pcb').read_bytes()).hexdigest(),placement_grid_um=r.get('placement_grid_um',1),hint_options_locked=r.get('hint_options_locked',False),minimum_optional_passives=r.get('minimum_optional_passives',0),optimality_proven=r['optimality_proven'],applied=True,all_mandatory_entries_present=True,independent_box_collision_check=True,native_pad_nets_and_courts_checked=True,placed_entries=len(chosen),unplaced_entries=len(r['unplaced']))
(auditout/'apply-check.json').write_text(json.dumps(audit,indent=2)+'\n');print(json.dumps(audit,indent=2))
