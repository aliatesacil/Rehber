import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Sound side implications from point-to-point L1 limits and body separation."""

def add_side_implications(model,problem,entries,free,xs,ys,opts):
    module='U907'
    if module not in free:return []
    records=[];points=problem['functional_points'];sizes={}
    for rule in problem['functional_pairs']:
        a=points[rule['from']];b=points[rule['to']]
        if a.get('entry')==module:mp,other=a,b
        elif b.get('entry')==module:mp,other=b,a
        else:continue
        ref=other.get('entry')
        if not rule.get('same_face',True) or ref not in free:continue
        entry=entries[ref]
        if not all(len(o['members'])==1 and not o['shadows'] and
                   o['members'][0]['rect']==[0,0,o['w'],o['h']] for o in entry['options']):continue
        assert all(len(o['members'])==1 and o['members'][0]['rect']==[0,0,o['w'],o['h']]
                   for o in entries[module]['options'])
        # The paired pad stays inside its occupied rectangle for every option.
        assert all(0<=v['offset_um'][0]<=o['w'] and 0<=v['offset_um'][1]<=o['h']
                   for v,o in zip(other['options'],entry['options']))
        if ref not in sizes:
            dims=[]
            for key in ('w','h'):
                values=[o[key] for o in entry['options']]
                v=model.new_int_var(min(values),max(values),ref+'_side_'+key)
                model.add_element(opts[ref],values,v);dims.append(v)
            sizes[ref]=dims
        ow,oh=sizes[ref]
        for index,o in enumerate(entries[module]['options']):
            px,py=mp['options'][index]['offset_um']
            assert 0<=px<=o['w'] and 0<=py<=o['h']
            distances=[px,o['w']-px,py,o['h']-py]
            limit=rule['max_L1_um']-2
            allowed=[i for i,d in enumerate(distances) if d<=limit]
            # NoOverlap2D requires at least one separation side. A side whose
            # boundary alone is farther than the whole L1 limit is impossible,
            # regardless of the other coordinate or the capacitor pad offset.
            selected=model.new_bool_var(f'{module}_{ref}_side_module_{index}')
            model.add(opts[module]==index).only_enforce_if(selected)
            model.add(opts[module]!=index).only_enforce_if(selected.Not())
            expressions=[xs[ref]+ow<=xs[module],xs[ref]>=xs[module]+o['w'],
                         ys[ref]+oh<=ys[module],ys[ref]>=ys[module]+o['h']]
            if len(allowed)==1:
                model.add(expressions[allowed[0]]).only_enforce_if(selected)
            else:
                choices=[]
                for i in allowed:
                    flag=model.new_bool_var(f'{module}_{ref}_side_{index}_{i}')
                    model.add(expressions[i]).only_enforce_if([selected,flag])
                    choices.append(flag)
                model.add_bool_or(choices).only_enforce_if(selected)
            records.append(dict(module=module,entry=ref,module_option=index,rule=rule,
                module_pin_to_boundary_um=dict(zip(['left','right','above','below'],distances)),
                allowed_sides=[['left','right','above','below'][i] for i in allowed],
                rule_unchanged=True,logically_redundant=True))
    return records
