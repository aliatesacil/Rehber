import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Exact option-selected rectangles, one slot per physical member/shadow.

The option index still selects every coordinate, size and copper face. A slot
absent from an option has face -1 and no active interval; no present body or
opposite-face reservation can disappear. This does not alter origin domains.
"""
from collections import defaultdict


def rectangle_slots(entry, valid):
    by_option=[];keys=set()
    for i,option in enumerate(entry['options']):
        selected={};occurrence=defaultdict(int)
        if i in valid:
            for role in ('members','shadows'):
                for member in option[role]:
                    stem=(role,member['ref']);key=(*stem,occurrence[stem]);occurrence[stem]+=1
                    a,b,c,d=member['rect']
                    assert a<c and b<d and member['side'] in ('F','B')
                    selected[key]=(a,b,c-a,d-b,int(member['side']=='B'))
        by_option.append(selected);keys.update(selected)
    return [(key,[option.get(key,(0,0,0,0,-1)) for option in by_option]) for key in sorted(keys)]


def add_compact_intervals(model,entry,valid,x,y,opt,bounds,intervals):
    slots=[]
    for index,(key,rows) in enumerate(rectangle_slots(entry,valid)):
        label=f"{entry['ref']}_body{index}"
        columns=list(zip(*rows));values=[]
        for axis,values_for_axis in enumerate(columns):
            v=model.new_int_var(min(values_for_axis),max(values_for_axis),label+'_geom'+str(axis))
            values.append(v)
        model.add_allowed_assignments([opt,*values],[[i,*row] for i,row in enumerate(rows)])
        a,b,w,h,side=values
        starts=[];ends=[]
        for axis,(origin,offset,size) in enumerate([(x,a,w),(y,b,h)]):
            starts.append(model.new_int_var(bounds[axis]+min(columns[axis]),bounds[axis+2]+max(columns[axis]),label+'_start'+str(axis)))
            edge=[row[axis]+row[axis+2] for row in rows]
            ends.append(model.new_int_var(bounds[axis]+min(edge),bounds[axis+2]+max(edge),label+'_end'+str(axis)))
            model.add(starts[-1]==origin+offset)
            model.add(ends[-1]==starts[-1]+size)
        for s in sorted(set(columns[4])-{ -1 }):
            present=model.new_bool_var(label+'_face'+str(s))
            model.add(side==s).only_enforce_if(present)
            model.add(side!=s).only_enforce_if(present.Not())
            ix=model.new_optional_interval_var(starts[0],w,ends[0],present,label+'_ix'+str(s))
            iy=model.new_optional_interval_var(starts[1],h,ends[1],present,label+'_iy'+str(s))
            name='B' if s else 'F';intervals[name][0].append(ix);intervals[name][1].append(iy)
        slots.append(dict(key=key,values=values,starts=starts,ends=ends))
    return slots
