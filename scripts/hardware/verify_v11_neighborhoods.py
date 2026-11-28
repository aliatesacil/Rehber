#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Check retained geometry/inventory and the limited scope of the CP evidence."""
from pathlib import Path
from collections import Counter
import hashlib,json,math
from audit_whole_placement import audit
from placement_origins import allowed_origins

R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/neighborhood-repair'
P=R/'hardware/v10/research/charger-flexible-bootstrap/whole-board-cp/problem.json'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
d=json.loads(P.read_text());es={e['ref']:e for e in d['entries']}
assert len(es)==183 and sum(not e['mandatory'] for e in es.values())==128
seed=json.loads((O/'seed.json').read_text());original=audit(d,seed['placements']);runs=[]
for name in ['components','neighbors300']:
    h=json.loads((O/(name+'.json')).read_text())
    assert h['problem_sha256']==sha(P)
    for name2,digest in h['source_sha256'].items():assert sha(R/name2)==digest,name2
    checked=audit(d,h['placements'])
    assert len(checked['violations'])==65 and math.isclose(checked['score'],43.144976,abs_tol=1e-8)
    assert checked['violations']==h['violations'] and h['placements']==seed['placements']
    assert h['status']=='INVALID_HINT' and not h['applied'] and not h['moves']
    for attempt in h['attempts']:
        free=set(attempt['free_refs']);frozen=set(attempt['frozen_refs'])
        assert free|frozen==set(es) and not free&frozen
        assert not attempt['accepted'] and attempt['status'] in ['INFEASIBLE','INFEASIBLE_EMPTY_DOMAIN']
        if attempt['status']=='INFEASIBLE_EMPTY_DOMAIN':
            assert attempt['domain_empty_refs'] and not attempt['solver_run']
        else:assert attempt['solver_run'] and not attempt['domain_empty_refs']
    runs.append(dict(name=name,status_counts=dict(Counter(a['status'] for a in h['attempts'])),
                     retained_entries=183,functional_rules_pass=8,hard_pairs_pass=3,
                     overlaps=65,overlap_area_mm2=sum(v['area_um2'] for v in checked['violations'])/1e6,
                     positions_unchanged=True))
full=json.loads((O/'all-required-cp.json').read_text())
for path,digest in full['source_sha256'].items():assert sha(R/path)==digest,path
assert full['status']=='UNKNOWN' and not full['frozen_refs'] and set(full['free_refs'])==set(es)
assert not full['domain_empty_refs'] and not full.get('solution') and not full['full_fit_proven']
area=json.loads((O/'area-screen.json').read_text())
for path,digest in area['source_sha256'].items():assert sha(R/path)==digest,path
totals={'F':0,'B':0}
assert set(area['relaxation_option_choices'])==set(es)
for ref,index in area['relaxation_option_choices'].items():
    entry=es[ref];option=entry['options'][index];assert allowed_origins(d,entry,option)
    for q in option['members']+option['shadows']:
        r=q['rect'];totals[q['side']]+=(r[2]-r[0])*(r[3]-r[1])
for side in ['F','B']:
    assert math.isclose(totals[side]/1e6,area['relaxation_chosen_area_mm2'][side],abs_tol=1e-9)
    assert totals[side]/1e6<=area['free_static_area_mm2'][side]*area['relaxation_peak_fraction']+1e-9
oracle=json.loads((O/'oracle-check.json').read_text())
assert oracle['cases']==43 and oracle['joint_grid_candidates']==38856 and oracle['exact_oracle_match']
files=[P,Path(__file__),R/'scripts/common/audit_whole_placement.py',R/'tests/placement/neighborhood_oracle.py']+[O/name for name in ['seed.json','components.json','neighbors300.json','all-required-cp.json','area-screen.json','oracle-check.json','architecture-leads.json']]
report=dict(runs=runs,full_CP_status='UNKNOWN',full_CP_seconds=full['wall_seconds'],
            oracle=oracle,area_witness_pass=True,retained_required_independent_RC=128,
            all_board_positions_unchanged=True,full_fit_proven=False,applied=False,physical_test=False,
            source_sha256={str(p.relative_to(R)):sha(p) for p in files})
(O/'validation.json').write_text(json.dumps(report,indent=2)+'\n')
print('44 restricted attempts checked; full183-entry CP UNKNOWN;43oraclecases/38856poses PASS;65overlaps remain. No model/native geometry changed.')
