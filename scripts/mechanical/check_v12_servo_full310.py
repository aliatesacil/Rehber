import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Read native refs/pads, compare model preservation; independent integer area proof."""
from pathlib import Path
import copy,hashlib,json,math
import pcbnew
from placement_fixed_union import disjoint_union
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research';O=B/'servo-full310'
read=lambda p:json.loads(p.read_text())
p=read(O/'full310-problem.json');base=read(B/'stm32u575-usb-vbus/full252-problem.json')
spec=read(B/'servo-camera-circuit/circuit-spec.json')
pcb=B/'servo-camera-circuit/full-candidate/rehber-v12-servo.kicad_pcb'
board=pcbnew.LoadBoard(str(pcb));fps=list(board.GetFootprints())
native={f.GetReference():f for f in fps};assert len(native)==len(fps)==310
refs=[]
for e in p['entries']:
    first={v['ref'] for v in e['options'][0]['members']};refs.extend(first)
    assert all({v['ref'] for v in o['members']}==first for o in e['options'])
refs += ['J2','LS401']
assert len(refs)==len(set(refs))==310 and set(refs)==set(native)
assert len(p['entries'])==255 and len(p['functional_pairs'])==104
expected=copy.deepcopy(base['entries'])
for e in expected:
    for o in e['options']:
        for v in o['edge_copper_rects']:
            if v['ref']=='U201' and v['number'] in spec['MCU_allocation']:
                v['net']=spec['MCU_allocation'][v['number']]['net']
assert p['entries'][:197]==expected
for key in ['exclusions','functional_gaps','hard_nonoverlap_pairs']:
    assert p[key]==base[key]
assert p['fixed'][:-1]==base['fixed']
assert p['functional_pairs'][:71]==base['functional_pairs']
for k,v in base['functional_points'].items():assert p['functional_points'][k]==v
newpad=0
for item in spec['new_parts']:
    ref=item['ref'];e=next(e for e in p['entries']if e['ref']==ref)
    pads={v.GetNumber():v.GetNetname() for v in native[ref].Pads() if v.GetNumber()}
    # The circuit specification marks deliberate NC as None; KiCad uses ''
    # for that pad's netname. U1409 INT is deliberately unconnected.
    assert pads=={n:(v or '') for n,v in item['pins'].items()},ref
    assert e['height_max_mm']==item['height_max_mm']
    assert len(e['options'])==8
    for o in e['options']:
        assert {v['number']:v['net'] for v in o['edge_copper_rects']}==pads
    newpad+=len(pads)
def area(rs,bounds):return sum((c-a)*(d-b) for a,b,c,d in disjoint_union(rs,bounds))
tables={};minimum=0
for e in p['entries']:
    rows=[]
    for i,o in enumerate(e['options']):
        values=[area([v['rect']for v in o['members']+o['shadows']if v['side']==s],(0,0,o['w'],o['h']))for s in ['F','B']]
        rows.append([i,*values])
    tables[e['ref']]=rows;minimum+=min(v[1]+v[2]for v in rows)
saved=read(O/'volume-area-audit.json')
assert all(tables[r]==a['options_area_um2']for r,a in saved['entry_areas'].items())
def capacities(m):
    return {s:43_000*37_000-area(m['exclusions']+[v['rect']for v in m['fixed']if v['side']==s],(2000,2000,45000,39000)) for s in ['F','B']}
current=capacities(p);assert minimum-sum(current.values())==58_271_056
assert current=={s:round(saved['available_optimistic_area_mm2'][s]*1e6) for s in ['F','B']}
no_servo=copy.deepcopy(p);no_servo['fixed']=p['fixed'][:-1]
assert minimum-sum(capacities(no_servo).values())==34_421_056
study=read(O/'unselected-strap-battery-problem.json')
assert study['entries']==p['entries'] and study['fixed']==p['fixed'][:-1]
for k in ['functional_points','functional_pairs','functional_gaps','hard_nonoverlap_pairs']:assert study[k]==p[k]
assert study['exclusions']==[[2000,2000,24500,17300]]+p['exclusions'][1:]
assert sum(capacities(study).values())-minimum==459_488_319
assert not study['architecture_selected']
geometry=read(R/'mechanical/v12-servo-inside/reports/geometry.json')
bat=next(v for v in read(R/'mechanical/v11/interface.json')['items']if v['ref']=='BAT')
a=bat['origin'];aa=[v+w for v,w in zip(a,bat['size'])]
b=geometry['servo_location_mm'];bb=[v+w for v,w in zip(b,geometry['servo_body_mm'])]
volume=math.prod(max(0,min(x,y)-max(z,t)) for x,y,z,t in zip(aa,bb,a,b))
assert abs(volume-1510.5)<1e-8
solver=read(O/'unselected-study-solve.json')
assert solver['status']=='UNKNOWN' and solver['solver_run'] and not solver['domain_empty_refs']
assert solver['all_entries_searched']==255 and not solver['native_applied']
assert not (O/'unselected-study-2D-placement.json').exists()
paths=[Path(__file__),pcb,B/'servo-camera-circuit/circuit-spec.json',B/'stm32u575-usb-vbus/full252-problem.json',R/'mechanical/v11/interface.json',R/'mechanical/v12-servo-inside/reports/geometry.json',R/'scripts/common/placement_fixed_union.py',O/'full310-problem.json',O/'volume-area-audit.json',O/'architecture-screen.json',O/'unselected-strap-battery-problem.json',O/'unselected-study-solve.json']
d=dict(status='PASS_NATIVE310_PRESERVATION_AND_INDEPENDENT_INTEGER_AREA_PROOF',native_parts=310,modeled_physical_parts=310,entries=255,new_numbered_pads_matched=newpad,parent_197_entries_preserved_except_12_previously_NC_MCU_nets=True,all_prior_fixed_reserves_and_71_pairs_7_gaps_3_hard_rules_preserved=True,new_33_pairs_present=True,independent_exact_integer_minimum_area_um2=minimum,current_model_area_deficit_um2=58_271_056,historical_without_any_servo_deficit_um2=34_421_056,unselected_study_area_margin_um2=459_488_319,old_battery_servo_bbox_overlap_mm3=volume,unselected_study_solver='UNKNOWN',native_PCB_changed=False,architecture_selected=False,complete_height_audit=False,physical_fit=False,pinch_safety_or_durability_proven=False,actual_mass_g=None,manufacturing_ready=False,goal_complete=False,source_sha256={str(f.relative_to(R)):hashlib.sha256(f.read_bytes()).hexdigest()for f in paths})
(O/'native-area-check.json').write_text(json.dumps(d,indent=2)+'\n')
print('PASS:310native physicalrefs;all prior geometry/rules retained;integer area deficits58.271056/34.421056mm2;unselectedstudy UNKNOWN. Fullfit incomplete.',flush=True)
