"""Whole310 packing investigation; no selection or native application."""
from pathlib import Path
import hashlib,json,time
from servo_study_edge_constraints import allowed_origins,edge_audit
from servo_study_solver import solve_subset
from audit_whole_placement import audit
R=Path(__file__).resolve().parents[1];O=R/'hardware/v10/research/servo-full310'
p=json.loads((O/'unselected-strap-battery-problem.json').read_text())
poses={}
for e in p['entries']:
    for k,o in enumerate(e['options']):
        ds=allowed_origins(p,e,o)
        if ds:
            x,y,_,_=ds[0];poses[e['ref']]=dict(ref=e['ref'],option=k,x=x,y=y);break
assert len(poses)==255
start=time.time()
result,record=solve_subset(p,poses,set(poses),seconds=60,workers=2,symmetry=True,compact=True,fixed_intervals=True)
record.update(scope='Whole310 two-face coordinate/proximity study for UNSELECTED strap-battery layout. Existing native PCB is untouched. UNKNOWN is no conclusion; INFEASIBLE only this fixed unselected model. 3D, wires, antenna/strain routing and body/strap construction not proved.',architecture_selected=False,physical_parts=310,all_entries_searched=255,native_applied=False,complete_height_audit=False,full_3D_fit=False,goal_complete=False,elapsed_s=time.time()-start)
sources=[Path(__file__),R/'scripts/servo_study_solver.py',R/'scripts/servo_study_edge_constraints.py',O/'unselected-strap-battery-problem.json']
record['source_sha256']={str(f.relative_to(R)):hashlib.sha256(f.read_bytes()).hexdigest()for f in sources}
if result:
    placement=list(result.values());a=audit(p,placement);c=edge_audit(p,placement)
    assert not a['violations'] and not c['violations']
    record['independent_geometry_audit']=a;record['independent_native_copper_edge_audit']=c
    (O/'unselected-study-2D-placement.json').write_text(json.dumps(dict(placements=placement,architecture_selected=False,native_applied=False,full_fit=False),indent=2)+'\n')
(O/'unselected-study-solve.json').write_text(json.dumps(record,indent=2)+'\n')
print(record['status'],record['elapsed_s'],'s; all310 retained,unselected,not applied,no3Dfit.',flush=True)
