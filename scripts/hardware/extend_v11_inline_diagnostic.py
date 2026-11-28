#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Read back actual pads/courtyards of a separately labeled subset diagnostic."""
from pathlib import Path
import argparse,hashlib,json
import pcbnew as p
from refine_v11_nrf9151_placement import project
from nrf_placement_audit import audit
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research/nrf9151-packing-extension/spacing-candidate'
O=R/'hardware/v10/research/nrf9151-packing-extension'
a=argparse.ArgumentParser();a.add_argument('--report',default='revised-inline-28.json');args=a.parse_args()
assert '/' not in args.report
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
record=read(O/'reports'/args.report);assert record['status'] in ['OPTIMAL','FEASIBLE']
assert not record.get('variant',False)
for rel,h in record['source_sha256'].items():assert sha(R/rel)==h,rel
poses={q['ref']:q for q in record['solution']}
subset=project(read(O/'inline-candidate/problem.json'),set(poses));assert subset==record['problem']
assert not audit(subset,record['solution'])['violations']
members={m['ref']:(pose,e['options'][pose['option']],m)
 for e in subset['entries'] for pose in [poses[e['ref']]] for m in e['options'][pose['option']]['members']}
source=B/'rehber-v11-spacing.kicad_pcb';before=sha(source)
b=p.LoadBoard(str(source));padnets={f.GetReference():sorted((a.GetNumber(),a.GetNetname()) for a in f.Pads()) for f in b.GetFootprints()}
def court(f):
 layer=p.B_CrtYd if f.GetLayer()==p.B_Cu else p.F_CrtYd
 boxes=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==layer]
 return [min(z.GetLeft() for z in boxes)//1000,min(z.GetTop() for z in boxes)//1000,
         -(-max(z.GetRight() for z in boxes)//1000),-(-max(z.GetBottom() for z in boxes)//1000)]
for f in list(b.GetFootprints()):
 ref=f.GetReference()
 if ref not in members:b.DeleteNative(f);continue
 pose,option,m=members[ref]
 if ('B' if f.GetLayer()==p.B_Cu else 'F')!=m['side']:f.Flip(f.GetPosition(),False)
 assert 'absolute_angle' in m,ref
 f.SetOrientation(p.EDA_ANGLE(m['absolute_angle'],p.DEGREES_T));x,y,_,_=court(f)
 if ref in subset.get('native_centered_refs',[]):
  l,t,r,d=m['rect']
  f.SetPosition(p.VECTOR2I((100000+pose['x']+(l+r)//2)*1000,(100000+pose['y']+(t+d)//2)*1000))
 else:
  f.Move(p.VECTOR2I((100000+pose['x']+m['rect'][0]+2-x)*1000,
                   (100000+pose['y']+m['rect'][1]+2-y)*1000))
note=p.PCB_TEXT(b)
note.SetText(f'{len(members)}-PART REVISED RF DIAGNOSTIC - NOT A COMPLETE CIRCUIT\n{238-len(members)} parts omitted; no tracks; full fit and cable path UNPROVEN')
note.SetPosition(p.VECTOR2I(p.FromMM(123.5),p.FromMM(96)))
note.SetTextSize(p.VECTOR2I(p.FromMM(.65),p.FromMM(.65)));note.SetLayer(p.Dwgs_User);b.Add(note)
path=O/'inline-radio-diagnostic.kicad_pcb';p.SaveBoard(str(path),b)
(O/'inline-radio-diagnostic.kicad_pro').write_bytes((B/'rehber-v11-spacing.kicad_pro').read_bytes())
# Keep project-relative footprint libraries resolvable in the new directory.
table=(B/'fp-lib-table').read_text().replace('${KIPRJMOD}/footprints/', '${KIPRJMOD}/spacing-candidate/footprints/')
(O/'fp-lib-table').write_text(table)
out=p.LoadBoard(str(path));fps={f.GetReference():f for f in out.GetFootprints()}
assert set(fps)==set(members) and not out.GetTracks()
assert out.GetDesignSettings().GetBoardThickness()==p.FromMM(.6) and out.GetCopperLayerCount()==6
for ref,f in fps.items():
 assert sorted((a.GetNumber(),a.GetNetname()) for a in f.Pads())==padnets[ref]
 pose,option,m=members[ref];l,t,r,d=m['rect']
 expected=[100000+pose['x']+l+2,100000+pose['y']+t+2,100000+pose['x']+r-2,100000+pose['y']+d-2]
 if ref in subset.get('native_centered_refs',[]):
  actual=court(f)
  assert actual[0]>=expected[0] and actual[1]>=expected[1] and actual[2]<=expected[2] and actual[3]<=expected[3]
  assert list(f.GetPosition())==[(100000+pose['x']+(l+r)//2)*1000,(100000+pose['y']+(t+d)//2)*1000]
 else:assert court(f)==expected,(ref,court(f),expected)
pinchecks=[]
for rule in subset['functional_pairs']:
 points=[]
 for name in [rule['from'],rule['to']]:
  ref,num=name.split(':');pad=next(a for a in fps[ref].Pads() if a.GetNumber()==num)
  point=subset['functional_points'][name];pose=poses[point['entry']]
  xy=[round(p.ToMM(v)*1000)-100000 for v in [pad.GetPosition().x,pad.GetPosition().y]]
  offset=point['options'][pose['option']]['offset_um']
  assert xy==[pose['x']+offset[0],pose['y']+offset[1]] and pad.GetNetname()==rule['net']
  points.append(xy)
 d=sum(abs(a-b) for a,b in zip(*points));assert d<=rule['max_L1_um']-2
 pinchecks.append(dict(rule,actual_L1_um=d))
assert sha(source)==before
result=dict(status='PASS',footprints=len(fps),entries=len(poses),omitted_physical_parts=238-len(fps),
 tracks=0,native_courtyard_checks=len(fps),native_pad_items_checked=sum(len(list(f.Pads())) for f in fps.values()),
 numbered_copper_pad_net_checks=sum(bool(a.GetNumber()) and (a.GetLayerSet().Contains(p.F_Cu) or a.GetLayerSet().Contains(p.B_Cu)) for f in fps.values() for a in f.Pads()),
 native_functional_pairs=pinchecks,full_fit_proven=False,camera_mating_verified=False,
 full_cable_path_verified=False,production_ready=False,complete_circuit=False,
 board_thickness_mm=.6,copper_layers=6,stackup_qualified=False,RF_ESD_validated=False,
 scope='Separate revised-model subset diagnostic. Three documented connector pin-distance budgets are3mm; an additional inline six-contact fixture arrangement keeps2.5mm pitch and full opposite-face support. Other rules unchanged. Omitted parts required for complete circuit. Full238part candidate remains unplaced/unrouted.',
 selected_search_report=args.report,
 source_sha256={str(f.relative_to(R)):sha(f) for f in [source,O/'inline-candidate/problem.json',O/'reports'/args.report,path,O/'inline-radio-diagnostic.kicad_pro',O/'fp-lib-table',Path(__file__)]})
(O/'reports/native-inline-check.json').write_text(json.dumps(result,indent=2)+'\n')
print('PASS:',len(fps),'native parts;',result['numbered_copper_pad_net_checks'],'numbered copper pad/net checks;',len(pinchecks),'native proximity checks. Full board unchanged.')
