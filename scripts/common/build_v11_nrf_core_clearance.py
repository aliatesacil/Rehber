#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native six-part RF diagnostic, with independent source-pad readback."""
from pathlib import Path
import copy,hashlib,json,os,re
import pcbnew as p
from refine_v11_nrf9151_placement import BASE,OUT,CORE,project
from nrf_placement_audit import audit
R=Path(__file__).resolve().parents[2]
read=lambda f:json.loads(f.read_text())
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
record=read(OUT/'reports/seven-minus-J701.json');problem=read(BASE/'problem.json')
refs=CORE-{'J701'};poses={a['ref']:a for a in record['solution']}
assert set(poses)==refs and record['source_problem_sha256']==sha(BASE/'problem.json')
subset=project(problem,refs);check=audit(subset,record['solution']);assert not check['violations']
source=BASE/'rehber-nrf-controls-review.kicad_pcb';b=p.LoadBoard(str(source))
old={f.GetReference():f for f in b.GetFootprints()}
padnets={ref:sorted((a.GetNumber(),a.GetNetname()) for a in old[ref].Pads()) for ref in refs}
entries={e['ref']:e for e in subset['entries']}

def court(f):
    layer=p.B_CrtYd if f.GetLayer()==p.B_Cu else p.F_CrtYd
    boxes=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==layer]
    return [min(z.GetLeft() for z in boxes)//1000,min(z.GetTop() for z in boxes)//1000,
            -(-max(z.GetRight() for z in boxes)//1000),-(-max(z.GetBottom() for z in boxes)//1000)]
for f in list(b.GetFootprints()):
    ref=f.GetReference()
    if ref not in refs:b.DeleteNative(f);continue
    pose=poses[ref];o=entries[ref]['options'][pose['option']];m=o['members'][0]
    assert len(o['members'])==1 and m['rect']==[0,0,o['w'],o['h']]
    if ('B' if f.GetLayer()==p.B_Cu else 'F')!=m['side']:f.Flip(f.GetPosition(),False)
    f.SetOrientation(p.EDA_ANGLE(m['absolute_angle'],p.DEGREES_T));a,y,_,_=court(f)
    f.Move(p.VECTOR2I((100000+pose['x']+2-a)*1000,(100000+pose['y']+2-y)*1000))
path=OUT/'rf-core-clearance.kicad_pcb';p.SaveBoard(str(path),b)
(OUT/'rf-core-clearance.kicad_pro').write_text((BASE/'rehber-nrf-controls-review.kicad_pro').read_text())
text=(BASE/'fp-lib-table').read_text()
for uri in re.findall(r'\(uri "([^\"]+)"\)',text):
    dest=Path(uri.replace('${KIPRJMOD}',str(BASE))).resolve()
    text=text.replace(uri,'${KIPRJMOD}/'+os.path.relpath(dest,OUT))
(OUT/'fp-lib-table').write_text(text)
out=p.LoadBoard(str(path));fps={f.GetReference():f for f in out.GetFootprints()}
assert set(fps)==refs and not out.GetTracks()
count=0
for ref,f in fps.items():
    assert sorted((a.GetNumber(),a.GetNetname()) for a in f.Pads())==padnets[ref]
    pose=poses[ref];o=entries[ref]['options'][pose['option']]
    assert court(f)==[100000+pose['x']+2,100000+pose['y']+2,
                       100000+pose['x']+o['w']-2,100000+pose['y']+o['h']-2]
    count+=len(list(f.Pads()))
pinchecks=[]
for rule in subset['functional_pairs']:
    points=[]
    for name in [rule['from'],rule['to']]:
        ref,num=name.split(':');pad=next(a for a in fps[ref].Pads() if a.GetNumber()==num)
        xy=[round(p.ToMM(pad.GetPosition().x)*1000)-100000,round(p.ToMM(pad.GetPosition().y)*1000)-100000]
        point=subset['functional_points'][name];pose=poses[ref];offset=point['options'][pose['option']]['offset_um']
        assert xy==[pose['x']+offset[0],pose['y']+offset[1]],name
        assert pad.GetNetname()==rule['net'];points.append(xy)
    distance=sum(abs(a-b) for a,b in zip(*points));assert distance<=rule['max_L1_um']-2
    pinchecks.append(dict(rule,actual_L1_um=distance))
result=dict(scope='Six native footprints for seven-minus-J701 necessary-core witness;232remaining physical footprints omitted from this diagnostic, including camera connector. Parent238part design is unchanged.',
    footprints=6,native_pad_items_checked=count,
    numbered_copper_pad_net_checks=sum(bool(a.GetNumber()) and (a.GetLayerSet().Contains(p.F_Cu) or a.GetLayerSet().Contains(p.B_Cu)) for f in fps.values() for a in f.Pads()),
    native_functional_pairs=pinchecks,
    native_courtyard_checks=6,tracks=0,full_fit_proven=False,manufacturing_ready=False,
    parent_pcb_sha256=sha(source),native_pcb_sha256=sha(path),source_problem_sha256=sha(BASE/'problem.json'))
(OUT/'reports/native-core-check.json').write_text(json.dumps(result,indent=2)+'\n')
print('Six-part native diagnostic:',count,'pad items including paste;',result['numbered_copper_pad_net_checks'],'numbered copper pad/net checks;',len(pinchecks),'native proximity pairs. Full parent unchanged; not a complete RF layout.')
