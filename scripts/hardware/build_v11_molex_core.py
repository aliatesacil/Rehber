#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Apply only the proven seven-entry witness to a clearly separate diagnostic."""
from pathlib import Path
import hashlib,json
import pcbnew as p
from refine_v11_nrf9151_placement import project,CORE
from nrf_placement_audit import audit
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/molex-camera-candidate'
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
problem=read(O/'problem.json');record=read(O/'reports/search-core.json')
assert record['status'] in ['OPTIMAL','FEASIBLE']
for rel,h in record['source_sha256'].items():assert sha(R/rel)==h,rel
subset=project(problem,CORE);poses={a['ref']:a for a in record['solution']}
assert set(poses)==CORE and not audit(subset,record['solution'])['violations']
entries={e['ref']:e for e in subset['entries']}
source=O/'rehber-molex-camera.kicad_pcb';source_hash=sha(source)
b=p.LoadBoard(str(source))
padnets={f.GetReference():sorted((a.GetNumber(),a.GetNetname()) for a in f.Pads()) for f in b.GetFootprints()}

def court(f):
    layer=p.B_CrtYd if f.GetLayer()==p.B_Cu else p.F_CrtYd
    boxes=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==layer]
    return [min(z.GetLeft() for z in boxes)//1000,min(z.GetTop() for z in boxes)//1000,
            -(-max(z.GetRight() for z in boxes)//1000),-(-max(z.GetBottom() for z in boxes)//1000)]

for f in list(b.GetFootprints()):
    ref=f.GetReference()
    if ref not in CORE:b.DeleteNative(f);continue
    a=poses[ref];o=entries[ref]['options'][a['option']];assert len(o['members'])==1
    m=o['members'][0]
    if ('B' if f.GetLayer()==p.B_Cu else 'F')!=m['side']:f.Flip(f.GetPosition(),False)
    f.SetOrientation(p.EDA_ANGLE(m['absolute_angle'],p.DEGREES_T));x,y,_,_=court(f)
    f.Move(p.VECTOR2I((100000+a['x']+m['rect'][0]+2-x)*1000,
                     (100000+a['y']+m['rect'][1]+2-y)*1000))
path=O/'camera-core-diagnostic.kicad_pcb';p.SaveBoard(str(path),b)
(O/'camera-core-diagnostic.kicad_pro').write_bytes((O/'rehber-molex-camera.kicad_pro').read_bytes())
out=p.LoadBoard(str(path));fps={f.GetReference():f for f in out.GetFootprints()}
assert set(fps)==CORE and not out.GetTracks()
for ref,f in fps.items():
    assert sorted((a.GetNumber(),a.GetNetname()) for a in f.Pads())==padnets[ref]
    a=poses[ref];m=entries[ref]['options'][a['option']]['members'][0];l,t,r,d=m['rect']
    assert court(f)==[100000+a['x']+l+2,100000+a['y']+t+2,100000+a['x']+r-2,100000+a['y']+d-2]
pinchecks=[]
for rule in subset['functional_pairs']:
    points=[]
    for name in [rule['from'],rule['to']]:
        ref,num=name.split(':');pad=next(a for a in fps[ref].Pads() if a.GetNumber()==num)
        xy=[round(p.ToMM(v)*1000)-100000 for v in [pad.GetPosition().x,pad.GetPosition().y]]
        a=poses[ref];offset=subset['functional_points'][name]['options'][a['option']]['offset_um']
        assert xy==[a['x']+offset[0],a['y']+offset[1]] and pad.GetNetname()==rule['net']
        points.append(xy)
    d=sum(abs(a-b) for a,b in zip(*points));assert d<=rule['max_L1_um']-2
    pinchecks.append(dict(rule,actual_L1_um=d))
assert sha(source)==source_hash
result=dict(footprints=7,omitted_physical_parts=231,tracks=0,native_courtyard_checks=7,
    native_pad_items_checked=sum(len(list(f.Pads())) for f in fps.values()),
    numbered_copper_pad_net_checks=sum(bool(a.GetNumber()) and (a.GetLayerSet().Contains(p.F_Cu) or a.GetLayerSet().Contains(p.B_Cu)) for f in fps.values() for a in f.Pads()),
    native_functional_pairs=pinchecks,full_fit_proven=False,camera_mating_verified=False,
    full_cable_path_verified=False,production_ready=False,
    scope='Seven actual parts only; 231 other parts omitted from this diagnostic. Full238part candidate remains unchanged and unrouted. No physical cable path is implied by this witness.',
    source_sha256={str(f.relative_to(R)):sha(f) for f in [source,O/'problem.json',O/'reports/search-core.json',path,Path(__file__)]})
(O/'reports/native-core-check.json').write_text(json.dumps(result,indent=2)+'\n')
print('Seven-part native diagnostic:',result['numbered_copper_pad_net_checks'],'numbered copper pad/net checks,5native proximities. Full board unchanged.')
