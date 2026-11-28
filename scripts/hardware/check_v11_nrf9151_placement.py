#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Check coverage and transformed native geometry before a full search."""
from pathlib import Path
import hashlib,json,copy
import pcbnew as p
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/nrf9151-placement'
SRC=R/'hardware/v10/research/nrf9151-mainboard';BASE=R/'hardware/v10/research/resistor-array-candidate'
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
d=read(O/'problem.json');old=read(BASE/'problem.json');manifest=read(SRC/'integration.json')
parts={q['ref']:q for q in read(SRC/'design.json')};drop=set(manifest['base_removed_refs'])
board=p.LoadBoard(str(SRC/'rehber-nrf9151-mainboard.kicad_pcb'));fps={f.GetReference():f for f in board.GetFootprints()}
assert len(fps)==238 and len(d['entries'])==185
for rel,h in d['source_sha256'].items():assert sha(R/rel)==h,rel
assert d['exclusions']==old['exclusions']
assert d['fixed']==[q for q in old['fixed'] if q['ref'] not in drop|{'C15','C16','C17'}]
old_entries={e['ref']:e for e in old['entries']};es={e['ref']:e for e in d['entries']}
retained=[e for e in old['entries'] if e['ref']!='J701' and not ({m['ref'] for m in e['options'][0]['members']}&drop)]
assert len(retained)==110 and all(e==es[e['ref']] for e in retained),'Inherited reservation changed'
covered={q['ref'] for q in d['fixed'] if q['ref'] in fps}
for e in d['entries']:
    refs={m['ref'] for m in e['options'][0]['members']};assert not refs&covered
    assert all({m['ref'] for m in o['members']}==refs for o in e['options'])
    covered|=refs
assert covered==set(fps) and not covered&drop
assert {o['side'] for o in es['U901']['options']}=={'F'}
assert {o['side'] for o in es['J701']['options']}=={'F'} and not d['candidate_only_refs']
assert {o['side'] for o in es['NRF_DEBUG']['options']}=={'B'}
assert {m['ref'] for m in es['NRF_DEBUG']['options'][0]['members']}==set(manifest['added_debug_refs'])
assert len(d['functional_pairs'])==50 and len(d['functional_gaps'])==7
assert len([r for r in d['functional_pairs'] if not r['same_face']])==2
for r in d['functional_pairs']:
    a,ap=r['from'].split(':');b,bp=r['to'].split(':')
    assert parts[a]['pins'][ap]==parts[b]['pins'][bp]==r['net']
new_refs=set(manifest['added_debug_refs'])|{ref for ref,src in manifest['source_component_origin'].items() if src=='nrf9151-radio'}|{'C15','C16','C17','J701'}
options_checked=0;points_checked=0;pad_checks=0;internal_checks=0;all_options=0
for entry in d['entries']:
    new=bool({m['ref'] for m in entry['options'][0]['members']}&new_refs)
    for oi,o in enumerate(entry['options']):
        options_checked+=int(new);all_options+=1
        rectangles=o['members']+o['shadows']
        for q in rectangles:
            a,b,c,z=q['rect'];assert 0<=a<c<=o['w'] and 0<=b<z<=o['h'],(entry['ref'],q)
        for i,q in enumerate(rectangles):
            for v in rectangles[i+1:]:
                a,b,c,z=q['rect'];x,y,w,h=v['rect']
                assert q['side']!=v['side'] or not(a<w and x<c and b<h and y<z),(entry['ref'],q,v)
                internal_checks+=1
        for m in o['members']:
            ref=m['ref'];f=fps[ref].Duplicate();board.Add(f)
            if ('B' if f.GetLayer()==p.B_Cu else 'F')!=m['side']:f.Flip(f.GetPosition(),False)
            f.SetOrientation(p.EDA_ANGLE(m['absolute_angle'],p.DEGREES_T))
            layer=p.B_CrtYd if m['side']=='B' else p.F_CrtYd
            boxes=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==layer]
            x=min(q.GetLeft() for q in boxes)//1000;y=min(q.GetTop() for q in boxes)//1000
            x2=-(-max(q.GetRight() for q in boxes)//1000);y2=-(-max(q.GetBottom() for q in boxes)//1000)
            a,b,c,z=m['rect'];assert c-a>=x2-x+2 and z-b>=y2-y+2,(ref,oi)
            if new:assert c-a==x2-x+4 and z-b==y2-y+4,(ref,oi)
            # Physically move the native footprint to the advertised rectangle
            # in a fixture at board coordinate100mm, then read pin coordinates.
            dx=(100000+a+2-x)*1000;dy=(100000+b+2-y)*1000
            f.SetPosition(f.GetPosition()+p.VECTOR2I(dx,dy))
            for pad in f.Pads():
                if pad.GetNumber():
                    assert pad.GetNetname()==(parts[ref]['pins'][pad.GetNumber()] or ''),(ref,pad.GetNumber())
                    pad_checks+=1
                    name=ref+':'+pad.GetNumber()
                    if name in d['functional_points']:
                        expected=d['functional_points'][name]['options'][oi]
                        actual=[round(pad.GetPosition().x/1000)-100000,round(pad.GetPosition().y/1000)-100000]
                        assert actual==expected['offset_um'] and int(m['side']=='B')==expected['side'],(ref,oi,name)
                        points_checked+=1
            if ref in {'U901','U907'}:
                shadow=next(q for q in o['shadows'] if q['ref']==ref+'_GROUND')
                assert shadow['rect']==m['rect'] and shadow['side']!=m['side']
            board.DeleteNative(f)

for folder in ['resistor-array-candidate','nrf9151-core','nrf9151-sequenced','nrf9151-radio','nrf9151-mainboard']:
    for rel,h in read(R/'hardware/v10/research'/folder/'validation.json')['source_sha256'].items():assert sha(R/rel)==h,rel
oracle=read(O/'reports/solver-oracle.json');assert oracle['passed'] and oracle['cases']==48
result=dict(physical_parts=238,placement_entries=185,retained_entries_checked=110,
    retained_fixed_reservations=len(d['fixed']),retained_exclusions=len(d['exclusions']),
    new_or_released_option_checks=options_checked,all_entry_options_checked=all_options,native_pad_net_checks=pad_checks,
    native_functional_pin_checks=points_checked,internal_reservation_pair_checks=internal_checks,
    functional_proximity_rules=50,separation_rules=7,cross_face_proximity_rules=2,solver_oracle_cases=48,
    complete_part_coverage=True,native_camera_connector_corrected=True,previous_candidates_preserved=True,physical_test=False,
    complete_height_audit=False,antennas_and_full_cable_paths_reserved=False,full_fit_proven=False)
(O/'reports/model-check.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
