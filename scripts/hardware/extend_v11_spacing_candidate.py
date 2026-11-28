#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Explicit revision of contradictory project distance assumptions; not RF approval."""
from pathlib import Path
import copy,hashlib,json
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research'
I=B/'nrf9151-packing-extension/rotation-candidate';O=B/'nrf9151-packing-extension/spacing-candidate'
O.mkdir(parents=True,exist_ok=True)
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
p=read(I/'problem.json');old=copy.deepcopy(p)
targets={('D901:1','J901:1'):2104,('C926:1','J901:1'):2064,('C929:1','J902:1'):2064}
changes=[]
for rule in p['functional_pairs']:
 pair=(rule['from'],rule['to'])
 if pair not in targets:continue
 assert rule['numeric_limit_is_project_assumption'] and rule.get('same_face',True)
 before=rule['max_L1_um'];rule['max_L1_um']=3000
 rule['revision_reason']='Original pin-centre limit was below the global same-face nonoverlap minimum. New3mm project placement budget; short routed connection and RF/ESD validation still required. Not a manufacturer-approved length.'
 changes.append(dict(pair=list(pair),old_budget_um=before,old_guarded_limit_um=before-2,
                     physical_minimum_um=targets[pair],new_budget_um=3000,new_guarded_limit_um=2998))
assert len(changes)==3
for key in old:
 if key!='functional_pairs':assert p[key]==old[key],key
for before,after in zip(old['functional_pairs'],p['functional_pairs']):
 if (before['from'],before['to']) not in targets:assert before==after
inputs=[Path(__file__),I/'problem.json',I/'initial-hint.json',I/'validation.json',
 B/'nrf9151-packing-extension/reports/connector-pair-proof-summary.json']
record=dict(status='PROJECT_ASSUMPTION_REVISION',changes=changes,
 retained_functional_pairs=47,total_functional_pairs=50,all_functional_gaps_retained=7,
 all_185_entry_geometry_preserved_from_rotation_candidate=True,hardware_nets_changed=False,
 independent_geometric_proof='reports/connector-pair-proof-summary.json',
 source_guidance=[dict(url='https://www.ti.com/lit/ds/symlink/tpd1e01b04.pdf',location='Section10.1, page14',
  interpretation='Place TVS as close to connector as possible; use straight protected traces, avoid sharp corners. No1.5mm or3mm pin-centre maximum is specified by this guidance.'),
 dict(url='https://docs.nordicsemi.com/r/bundle/nwp_056/page/wp/nwp_054/ant_if.html',
  interpretation='50ohm transmission line, short routing and continuous reference plane; antenna matching must be optimized per design. Does not approve the project3mm budget.')],
 explicit_limitations=['3mm is a revised placement search budget, not RF/ESD validation or guaranteed trace length.',
 'Route must exit actual connector signal land without crossing ground lands or manufacturer keepouts.',
 'Diode and matching component ground paths, actual stackup, impedance and full RF performance remain to be verified.'],
 full_fit_proven=False,RF_ESD_validated=False,physical_test=False,
 source_sha256={str(f.relative_to(R)):sha(f) for f in inputs})
(O/'problem.json').write_text(json.dumps(p,indent=2)+'\n')
hint=read(I/'initial-hint.json');hint['problem_sha256']=sha(O/'problem.json')
(O/'initial-hint.json').write_text(json.dumps(hint,indent=2)+'\n')
(O/'spacing-revision.json').write_text(json.dumps(record,indent=2)+'\n')
print('Revised exactly3 contradictory project pin-centre limits; all185entries/238parts retained; no RF approval.')
