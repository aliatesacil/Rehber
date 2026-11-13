#!/usr/bin/env python3
"""Read solved CP variables for every real option and compare its exact boxes.

Also cover absent/duplicate/opposite-face shadow slots. This test does not use
rectangle_slots to compute expected geometry, and never mutates the board.
"""
from collections import Counter
from pathlib import Path
import hashlib,json,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts'))
from ortools.sat.python import cp_model
from placement_intervals import add_compact_intervals

ROOT=Path(__file__).resolve().parents[2]
problem=ROOT/'hardware/v10/research/bias-consolidation/problem.json'
entries=json.loads(problem.read_text())['entries']
synthetic=dict(ref='FIXTURE',options=[
 dict(w=3,h=2,members=[dict(ref='body',side='F',rect=[-1,0,1,1])],shadows=[dict(ref='shadow',side='B',rect=[0,0,2,2]),dict(ref='shadow',side='F',rect=[2,0,3,1])]),
 dict(w=3,h=2,members=[dict(ref='body',side='B',rect=[0,0,1,2]),dict(ref='extra',side='F',rect=[1,1,2,2])],shadows=[]),
 dict(w=3,h=2,members=[dict(ref='body',side='F',rect=[0,0,2,1])],shadows=[dict(ref='shadow',side='B',rect=[1,0,3,2])])])

total=0;shadows=0;rectangle_occurrences=0
class Oracle(cp_model.CpSolverSolutionCallback):
    def __init__(self,entry,opt,slots,origin):
        super().__init__();self.entry=entry;self.opt=opt;self.slots=slots;self.origin=origin;self.seen=set()
    def on_solution_callback(self):
        i=self.value(self.opt);assert i not in self.seen;self.seen.add(i)
        expected=Counter()
        for q in self.entry['options'][i]['members']+self.entry['options'][i]['shadows']:
            a,b,c,d=q['rect'];expected[(q['side'],a+self.origin[0],b+self.origin[1],c+self.origin[0],d+self.origin[1])]+=1
        actual=Counter()
        for slot in self.slots:
            side=self.value(slot['values'][4])
            if side==-1:continue
            a,b=[self.value(v) for v in slot['starts']];c,d=[self.value(v) for v in slot['ends']]
            assert c>a and d>b
            actual[('B' if side else 'F',a,b,c,d)]+=1
        assert actual==expected,(self.entry['ref'],i,actual,expected)

for e in entries+[synthetic]:
    model=cp_model.CpModel();n=len(e['options']);opt=model.new_int_var(0,n-1,'option');origin=(17,29)
    x=model.new_int_var(origin[0],origin[0],'x');y=model.new_int_var(origin[1],origin[1],'y')
    intervals={s:([],[]) for s in ['F','B']}
    slots=add_compact_intervals(model,e,set(range(n)),x,y,opt,(0,0,50000,50000),intervals)
    solver=cp_model.CpSolver();solver.parameters.enumerate_all_solutions=True;solver.parameters.num_search_workers=1
    callback=Oracle(e,opt,slots,origin);status=solver.solve(model,callback)
    assert status==cp_model.OPTIMAL and callback.seen==set(range(n)),e['ref']
    total+=n;shadows+=sum(len(o['shadows']) for o in e['options']);rectangle_occurrences+=sum(len(o['members'])+len(o['shadows']) for o in e['options'])

print(json.dumps(dict(real_entries=len(entries),synthetic_entries=1,options_read_from_solved_CP_variables=total,rectangle_occurrences=rectangle_occurrences,shadow_occurrences=shadows,all_coordinates_sizes_faces_multiplicities_equal=True,absent_duplicate_and_opposite_face_shadow_cases=True,problem_sha256=hashlib.sha256(problem.read_bytes()).hexdigest())))
