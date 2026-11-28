import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Full model solver with complete unconstrained-group geometry symmetry.

Derived from frozen nrf_placement_solver.py; no geometry/rule changes.

nRF full-board solver fork: proximity can cross faces; supports minimum gaps.

Joint exact subset packing while unaffected entries remain frozen.

Frozen entries may already overlap each other in an INVALID_HINT. They are
obstacles for every moved entry, but are not mutually constrained here. This
solver proves only the selected subset's feasibility; callers must audit the
complete state and report all remaining frozen-frozen conflicts.
"""
import copy
from ortools.sat.python import cp_model
from edge_placement_constraints import allowed_origins, BOUNDS, add_edge_constraints


def face_code(value):
    """Native functional points use 0/1; legacy fixtures use F/B."""
    if type(value) is int and value in (0, 1):
        return value
    if value in ('F', 'B'):
        return int(value == 'B')
    raise ValueError(f'Unsupported functional face: {value!r}')


def rectangles(problem, poses):
    entries = {e['ref']: e for e in problem['entries']}
    result = []
    for ref, pose in poses.items():
        option = entries[ref]['options'][pose['option']]
        for member in option['members'] + option['shadows']:
            a,b,c,d = member['rect']; x,y = pose['x'],pose['y']
            result.append(dict(entry=ref,ref=member['ref'],side=member['side'],rect=[a+x,b+y,c+x,d+y]))
    return result


def solve_subset(problem, poses, free, seconds=3, workers=8, bounds=BOUNDS, symmetry=False, compact=False, fixed_intervals=False, fixed_options=None, held_poses=None):
    entries = {e['ref']:e for e in problem['entries']}
    assert set(poses) == set(entries) and set(free) <= set(entries)
    free = set(free)
    frozen = {ref:pose for ref,pose in poses.items() if ref not in free}
    obstacles = dict(problem)
    obstacles['fixed'] = problem['fixed'] + rectangles(problem, frozen)
    domains = {}
    for ref in sorted(free):
        domains[ref] = [[index,*cell] for index,option in enumerate(entries[ref]['options'])
                        for cell in allowed_origins(obstacles, entries[ref], option, bounds)]
    empty = [ref for ref,rows in domains.items() if not rows]
    record = dict(free_refs=sorted(free), frozen_refs=sorted(frozen),
                  domain_cells={ref:len(rows) for ref,rows in domains.items()},
                  domain_empty_refs=empty, max_seconds=seconds,
                  all_other_entries_retained=True, scope='Selected subset only, not whole-board feasibility')
    if empty:
        return None, dict(record,status='INFEASIBLE_EMPTY_DOMAIN',solver_run=False)

    # Permute only complete equal-geometry groups outside every external
    # functional/gap/region difference; fixed-orientation branches excluded.
    classes=[]
    if symmetry:
        from placement_geometry_symmetry import interchangeable_geometry
        from placement_symmetry import canonical_hint
        classes=interchangeable_geometry(problem,free,domains,fixed_options)
        poses=canonical_hint(poses,classes,bounds)
    record['symmetry_classes']=classes
    record['interval_encoding']='option-selected variable rectangles' if compact else 'one fixed rectangle per option'

    model = cp_model.CpModel()
    xs,ys,opts = {},{},{}
    intervals = {side:([],[]) for side in ['F','B']}
    for ref in sorted(free):
        entry = entries[ref]; count = len(entry['options'])
        x = model.new_int_var(bounds[0],bounds[2],ref+'_x')
        y = model.new_int_var(bounds[1],bounds[3],ref+'_y')
        opt = model.new_int_var(0,count-1,ref+'_option')
        limits = [model.new_int_var(bounds[i%2],bounds[2+i%2],ref+'_limit'+str(i)) for i in range(4)]
        model.add_allowed_assignments([opt,*limits], domains[ref])
        model.add(x>=limits[0]);model.add(y>=limits[1]);model.add(x<=limits[2]);model.add(y<=limits[3])
        xs[ref],ys[ref],opts[ref] = x,y,opt
        valid = {row[0] for row in domains[ref]}
        if compact:
            from placement_union_intervals import add_union_intervals
            add_union_intervals(model,entry,valid,x,y,opt,bounds,intervals)
        else:
            for index,option in enumerate(entry['options']):
                if index not in valid:continue
                present = model.new_bool_var(ref+'_choose'+str(index))
                model.add(opt==index).only_enforce_if(present)
                model.add(opt!=index).only_enforce_if(present.Not())
                for j,member in enumerate(option['members']+option['shadows']):
                    a,b,c,d=member['rect']; label=f'{ref}_{index}_{j}'
                    ix=model.new_optional_fixed_size_interval_var(x+a,c-a,present,label+'_ix')
                    iy=model.new_optional_fixed_size_interval_var(y+b,d-b,present,label+'_iy')
                    intervals[member['side']][0].append(ix);intervals[member['side']][1].append(iy)
        model.add_hint(x,poses[ref]['x']);model.add_hint(y,poses[ref]['y']);model.add_hint(opt,poses[ref]['option'])
    record['fixed_interval_rectangles']=0
    if fixed_intervals:
        from placement_fixed_union import add_fixed_intervals
        record['fixed_interval_rectangles']=add_fixed_intervals(model,obstacles,bounds,intervals)
    for ix,iy in intervals.values():
        if ix:model.add_no_overlap_2d(ix,iy)
    record['interval_rectangles']=sum(len(ix) for ix,iy in intervals.values())

    from placement_area_constraints import add_area_constraints
    record['occupied_area_constraints']=add_area_constraints(model,problem,entries,free,opts,obstacles,bounds)

    # Candidate orientation restrictions are recorded, never treated as an
    # unrestricted-model infeasibility result.
    for ref,index in (fixed_options or {}).items():
        assert ref in free
        model.add(opts[ref]==index)
    record['fixed_options']=fixed_options or {}
    from investigate_v11_radio_sides import add_side_implications
    record['analytically_implied_sides']=add_side_implications(
        model,problem,entries,free,xs,ys,opts)

    from extend_v11_lna_sides import add_side_implications as add_lna_sides
    record['analytically_implied_sides']+=add_lna_sides(
        model,problem,entries,free,xs,ys,opts)

    hold_indices={}
    for ref,pose in (held_poses or {}).items():
        assert ref in free
        flag=model.new_bool_var('hold_'+ref)
        model.add(xs[ref]==pose['x']).only_enforce_if(flag)
        model.add(ys[ref]==pose['y']).only_enforce_if(flag)
        model.add(opts[ref]==pose['option']).only_enforce_if(flag)
        model.add_assumption(flag);hold_indices[flag.index]=ref
    record['held_poses']=held_poses or {}
    stride=bounds[2]-bounds[0]+1
    for group in classes:
        for a,b in zip(group,group[1:]):
            model.add(xs[a]+stride*ys[a]<=xs[b]+stride*ys[b])

    points={}
    for name,point in problem.get('functional_points',{}).items():
        if 'fixed_um' in point:
            points[name]=[*point['fixed_um'],face_code(point['side'])]
        elif point['entry'] not in free:
            pose=poses[point['entry']];offset=point['options'][pose['option']]
            points[name]=[pose['x']+offset['offset_um'][0],pose['y']+offset['offset_um'][1],face_code(offset['side'])]
        else:
            ref=point['entry'];values=[]
            for axis in range(3):
                offsets=[q['offset_um'][axis] if axis<2 else face_code(q['side']) for q in point['options']]
                value=model.new_int_var(min(offsets),max(offsets),name+'_offset'+str(axis))
                model.add_element(opts[ref],offsets,value);values.append(value)
            points[name]=[xs[ref]+values[0],ys[ref]+values[1],values[2]]
    for pair in problem.get('functional_pairs',[]):
        ax,ay,sa=points[pair['from']];bx,by,sb=points[pair['to']]
        if pair.get('same_face',True):model.add(sa==sb)
        # Exact L1 diamond with the same2um numerical guard as the original solver.
        for u,v in [(1,1),(1,-1),(-1,1),(-1,-1)]:
            model.add(u*(ax-bx)+v*(ay-by)<=pair['max_L1_um']-2)
    record['native_copper_diagonal_constraints']=add_edge_constraints(model,problem,entries,free,xs,ys,opts)

    # Project-assumed noise/SIM separation, measured between entire entry
    # bounding boxes regardless of face. Frozen and variable shapes both apply.
    def geometry(ref):
        if ref not in free:
            pose=poses[ref];o=entries[ref]['options'][pose['option']]
            return pose['x'],pose['y'],o['w'],o['h']
        sizes=[]
        for key in ['w','h']:
            vals=[o[key] for o in entries[ref]['options']]
            value=model.new_int_var(min(vals),max(vals),ref+'_gap_'+key)
            model.add_element(opts[ref],vals,value);sizes.append(value)
        return xs[ref],ys[ref],*sizes
    for i,rule in enumerate(problem.get('functional_gaps',[])):
        a,b=rule['entries'];ax,ay,aw,ah=geometry(a);bx,by,bw,bh=geometry(b)
        gap=rule['min_um'];choices=[]
        for k,expr in enumerate([bx-ax-aw,ax-bx-bw,by-ay-ah,ay-by-bh]):
            flag=model.new_bool_var(f'gap_{i}_{k}')
            model.add(expr>=gap).only_enforce_if(flag);choices.append(flag)
        model.add_bool_or(choices)
    # Every moving pair is already constrained by NoOverlap2D; moving-frozen
    # hard pairs by domains. Frozen hard-pair validity is checked by the caller.
    solver=cp_model.CpSolver()
    solver.parameters.max_time_in_seconds=seconds
    solver.parameters.num_search_workers=workers
    solver.parameters.random_seed=47041985
    solver.parameters.stop_after_first_solution=True
    solver.parameters.use_timetabling_in_no_overlap_2d=True
    solver.parameters.use_energetic_reasoning_in_no_overlap_2d=True
    solver.parameters.use_area_energetic_reasoning_in_no_overlap_2d=True
    record['solver_parameters']=dict(workers=workers,random_seed=47041985,
        stop_after_first_solution=True,use_timetabling_in_no_overlap_2d=True,
        use_energetic_reasoning_in_no_overlap_2d=True,
        use_area_energetic_reasoning_in_no_overlap_2d=True)
    record['origin_resolution_um']=1
    error=model.validate()
    assert not error,error
    status=solver.solve(model)
    record.update(status=solver.status_name(status),solver_run=True,
                  wall_seconds=solver.wall_time,conflicts=solver.num_conflicts,branches=solver.num_branches,
                  booleans=solver.num_booleans,model_stats=model.model_stats())
    if status==cp_model.INFEASIBLE:
        indices=solver.sufficient_assumptions_for_infeasibility()
        assert all(index in hold_indices for index in indices),indices
        record['sufficient_held_pose_core']=[hold_indices[index] for index in indices]
    if status not in (cp_model.FEASIBLE,cp_model.OPTIMAL):return None,record
    result=copy.deepcopy(poses)
    for ref in free:
        result[ref]=dict(ref=ref,option=solver.value(opts[ref]),x=solver.value(xs[ref]),y=solver.value(ys[ref]))
    return result,record
