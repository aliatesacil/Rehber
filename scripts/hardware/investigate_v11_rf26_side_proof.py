#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent arithmetic certificate for the added radio side implications."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research/molex-camera-candidate'
O=R/'hardware/v10/research/nrf9151-full-packing/reports'
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
full=read(B/'problem.json');report=read(O/'investigate-radio-full26.json')
entries={e['ref']:e for e in full['entries']};points=full['functional_points']
assert report['status']=='UNKNOWN' and not report['frozen_refs']
assert not report['fixed_options']
for e in report['problem']['entries']:
    assert e==entries[e['ref']]
for name,point in report['problem']['functional_points'].items():
    assert point==points[name]
    if 'entry' in point:assert len(point['options'])==len(entries[point['entry']]['options'])
solution={s['ref']:s for s in report.get('solution',[])}
for ref,index in report['fixed_options'].items():
    assert solution[ref]['option']==index
    assert report['problem']['entries'][next(i for i,e in enumerate(report['problem']['entries']) if e['ref']==ref)]['options'][index]==entries[ref]['options'][index]
table=[]
for item in report['analytically_implied_sides']:
    rule=item['rule'];a=points[rule['from']];b=points[rule['to']]
    mp,cp=(a,b) if a['entry']=='U901' else (b,a)
    i=item['module_option'];m=entries['U901']['options'][i]
    px,py=mp['options'][i]['offset_um'];face=mp['options'][i]['side']
    assert rule.get('same_face',True)
    assert len(m['members'])==1 and m['members'][0]['rect']==[0,0,m['w'],m['h']]
    margins=[]
    for o,point in zip(entries[cp['entry']]['options'],cp['options']):
        if point['side']!=face:continue
        assert len(o['members'])==1 and not o['shadows']
        assert o['members'][0]['rect']==[0,0,o['w'],o['h']]
        x,y=point['offset_um'];assert 0<=x<=o['w'] and 0<=y<=o['h']
        margins.append([o['w']-x,x,o['h']-y,y])
    edge=[px,m['w']-px,py,m['h']-py]
    minimum_pad_margins=[min(v[k] for v in margins) for k in range(4)]
    lower=[edge[k]+minimum_pad_margins[k] for k in range(4)]
    names=['left','right','above','below'];limit=rule['max_L1_um']-2
    excluded=[k for k,s in enumerate(names) if s not in item['allowed_sides']]
    assert all(edge[k]>limit and lower[k]>limit for k in excluded)
    assert item['module_pin_to_boundary_um']==dict(zip(names,edge))
    table.append(dict(entry=cp['entry'],module_option=i,pin=rule['from'] if a['entry']=='U901' else rule['to'],
        max_L1_um=limit,module_pin_to_boundary_um=dict(zip(names,edge)),
        minimum_paired_pad_margin_um=dict(zip(names,minimum_pad_margins)),
        independent_minimum_L1_by_separation_side_um=dict(zip(names,lower)),
        excluded_sides=[names[k] for k in excluded],retained_sides=item['allowed_sides'],
        every_excluded_side_exceeds_limit=True))
assert len(table)==32
# No option list is filtered, reordered, or remapped by orientation branching.
# The constraints bind the original option variable directly to original IDs.
camera=entries['J701'];canonical=[]
assert not any(p.get('entry')=='J701' for p in points.values())
assert not any('J701' in r['entries'] for r in full.get('functional_gaps',[]))
for first,second in [(0,2),(1,3)]:
    for index in [first,second]:
        o=camera['options'][index];rs=[m['rect'] for m in o['members']+o['shadows']]
        assert all(m['side']=='F' for m in o['members']+o['shadows'])
        assert all(0<=l<r<=o['w'] and 0<=t<b<=o['h'] for l,t,r,b in rs)
        assert sum((r-l)*(b-t) for l,t,r,b in rs)==o['w']*o['h']
        for n,a in enumerate(rs):
            for b in rs[n+1:]:assert not(a[0]<b[2] and b[0]<a[2] and a[1]<b[3] and b[1]<a[3])
    assert camera['options'][first]['w']==camera['options'][second]['w']
    assert camera['options'][first]['h']==camera['options'][second]['h']
    canonical.append(dict(options=[first,second],union='same full F-face bounding rectangle',
        physical_cable_orientation_or_mating_equivalence_claimed=False))
files=[Path(__file__),B/'problem.json',O/'investigate-radio-full26.json',
       R/'scripts/common/investigate_v11_radio_solver.py',R/'scripts/common/investigate_v11_radio_sides.py',
       R/'scripts/hardware/investigate_v11_radio_branches.py']
out=dict(source_sha256={str(f.relative_to(R)):sha(f) for f in files},certificate_status='PASS',
    proof='Same-face disjoint occupied rectangles imply at least one separating side. The module pin-to-boundary distance plus the smallest paired-pad margin is a lower bound on total L1 distance for that side. Every side excluded by the added constraint exceeds the unchanged limit, even before its nonnegative pad margin is included.',
    tables=table,original_entry_options_preserved=True,original_functional_point_arrays_preserved=True,
    original_option_ids_preserved=True,restriction_mechanism='Equality on original U901/J701 option variable; no option filtering or ID remapping.',
    fixed_options=report['fixed_options'],camera_union_equivalence=canonical,
    search_scope='Original necessary 26-entry RF model remains UNKNOWN; no feasible placement or infeasibility claim. This certificate proves only the logical redundancy of added constraints.',
    full_fit_proven=False,applied=False)
(O/'investigate-radio-full26-side-proof.json').write_text(json.dumps(out,indent=2)+'\n')
print('PASS: 32 independently bounded RF26 implications; original option arrays/IDs preserved',flush=True)
