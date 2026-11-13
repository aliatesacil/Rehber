"""Validate exported functional rules without OR-Tools or native PCB mutation."""
def check_functional_solution(problem, result):
    chosen = {p['ref']: p for p in result['placements']}
    entries = {e['ref']: e for e in problem['entries']}
    points = {}
    for name, point in problem.get('functional_points', {}).items():
        if 'fixed_um' in point:
            points[name] = (*point['fixed_um'], point['side'])
        else:
            c = chosen[point['entry']]
            o = point['options'][c['option']]
            points[name] = (c['x'] + o['offset_um'][0], c['y'] + o['offset_um'][1], o['side'])
    pairs = []
    for rule in problem.get('functional_pairs', []):
        ax, ay, sa = points[rule['from']]; bx, by, sb = points[rule['to']]
        distance = abs(ax-bx) + abs(ay-by)
        assert sa == sb and distance <= rule['max_L1_um'] - 2, (rule, distance)
        pairs.append(dict(rule, actual_L1_um=distance))
    for rule in problem.get('functional_gaps', []):
        ar, br = rule['entries']; a, b = chosen[ar], chosen[br]
        ao, bo = entries[ar]['options'][a['option']], entries[br]['options'][b['option']]
        g = max(b['x']-a['x']-ao['w'], a['x']-b['x']-bo['w'],
                b['y']-a['y']-ao['h'], a['y']-b['y']-bo['h'])
        assert g >= rule['min_um'], (rule, g)
    return pairs
