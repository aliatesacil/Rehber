#!/usr/bin/env python3
"""Independent bounds for every LNA side implication in the revised RF model."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[1]
B=R/'hardware/v10/research/nrf9151-packing-extension/spacing-candidate'
O=R/'hardware/v10/research/nrf9151-packing-extension/reports'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
p=json.loads((B/'problem.json').read_text());entries={e['ref']:e for e in p['entries']}
points=p['functional_points'];rows=[]
for rule in p['functional_pairs']:
    a=points[rule['from']];b=points[rule['to']]
    if a.get('entry')=='U907':mp,cp=a,b
    elif b.get('entry')=='U907':mp,cp=b,a
    else:continue
    assert rule.get('same_face',True)
    entry=entries[cp['entry']]
    assert all(len(o['members'])==1 and not o['shadows'] and
               o['members'][0]['rect']==[0,0,o['w'],o['h']] for o in entry['options'])
    for i,o in enumerate(entries['U907']['options']):
        assert len(o['members'])==1 and o['members'][0]['rect']==[0,0,o['w'],o['h']]
        x,y=mp['options'][i]['offset_um'];face=mp['options'][i]['side']
        assert 0<=x<=o['w'] and 0<=y<=o['h']
        edge=[x,o['w']-x,y,o['h']-y];margins=[]
        for co,point in zip(entry['options'],cp['options']):
            if point['side']!=face:continue
            cx,cy=point['offset_um'];assert 0<=cx<=co['w'] and 0<=cy<=co['h']
            margins.append([co['w']-cx,cx,co['h']-cy,cy])
        limit=rule['max_L1_um']-2;excluded=[k for k,d in enumerate(edge) if d>limit]
        lower=[edge[k]+min(m[k] for m in margins) for k in range(4)]
        assert all(lower[k]>limit for k in excluded)
        names=['left','right','above','below']
        rows.append(dict(module='U907',module_option=i,entry=cp['entry'],rule=rule,
            raw_boundary_distance_um=dict(zip(names,edge)),
            independent_total_L1_lower_bounds_um=dict(zip(names,lower)),
            excluded_sides=[names[k] for k in excluded],
            allowed_sides=[names[k] for k in range(4) if k not in excluded]))
assert len(rows)==56
files=[Path(__file__),B/'problem.json',R/'scripts/extend_v11_lna_sides.py',
       R/'scripts/extend_v11_radio_solver.py',R/'scripts/investigate_v11_radio_solver.py',
       R/'scripts/investigate_v11_radio_sides.py']
out=dict(status='PASS',implications=rows,source_sha256={str(f.relative_to(R)):sha(f) for f in files},
    proof='Same-face nonoverlap requires a separating rectangle side. Sides whose module-pin-to-boundary distance already exceeds the original limit remain impossible after adding the nonnegative paired-pad edge margin. These constraints are logically redundant and preserve all original options and geometry.',
    implication_count=len(rows),full_fit_proven=False,applied=False)
(O/'revised-lna-side-proof.json').write_text(json.dumps(out,indent=2)+'\n')
print('PASS:56 original-option LNA side implications independently bounded',flush=True)
