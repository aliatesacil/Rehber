#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native readback of every additional inline six-contact orientation."""
from pathlib import Path
import hashlib,json
import pcbnew as p
from extend_v11_rotation_options import courtyard
R=Path(__file__).resolve().parents[2];B=R/'hardware/v10/research/nrf9151-packing-extension'
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();read=lambda f:json.loads(f.read_text())
model=read(B/'inline-candidate/problem.json');source=B/'spacing-candidate/rehber-v11-spacing.kicad_pcb'
b=p.LoadBoard(str(source));fps={f.GetReference():f for f in b.GetFootprints()};e=next(e for e in model['entries'] if e['ref']=='NRF_DEBUG');rows=[]
for index in range(4,8):
 o=e['options'][index];centres=[]
 for m in o['members']:
  f=fps[m['ref']].Duplicate();b.Add(f)
  try:
   if f.GetLayer()!=p.B_Cu:f.Flip(f.GetPosition(),False)
   assert f.GetLayer()==p.B_Cu
   f.SetOrientation(p.EDA_ANGLE(m['absolute_angle'],p.DEGREES_T));x,y,_,_=courtyard(f)
   l,t,r,d=m['rect'];f.Move(p.VECTOR2I((100000+l+2-x)*1000,(100000+t+2-y)*1000))
   assert courtyard(f)==[100000+l+2,100000+t+2,100000+r-2,100000+d-2]
   pads=list(f.Pads());assert len(pads)==1 and pads[0].GetNumber()=='1'
   a=pads[0];pos=[round(a.GetPosition().x/1000)-100000,round(a.GetPosition().y/1000)-100000]
   assert pos==[(l+r)//2,(t+d)//2]
   assert a.GetNetname()==list(fps[m['ref']].Pads())[0].GetNetname()
   assert a.GetSize().x==a.GetSize().y==p.FromMM(1)
   centres.append(pos);rows.append(dict(option=index,ref=m['ref'],courtyard_um=m['rect'],pad_center_um=pos,net=a.GetNetname(),pad_diameter_mm=1))
  finally:b.DeleteNative(f)
 assert all(sum(abs(x-y) for x,y in zip(a,b))==2500 for a,b in zip(centres,centres[1:]))
 assert o['shadows'][0]['rect']==[0,0,o['w'],o['h']] and o['shadows'][0]['side']=='F'
assert len(list(b.GetFootprints()))==238 and len(rows)==24
files=[Path(__file__),R/'scripts/hardware/extend_v11_rotation_options.py',source,B/'inline-candidate/problem.json',R/'scripts/hardware/extend_v11_inline_contacts.py',B/'reports/native-inline-check.json']
out=dict(status='PASS',additional_options=4,native_contact_courtyard_and_pad_net_checks=24,preserved_diameter_mm=1,preserved_pitch_mm=2.5,complete_opposite_face_support_retained=True,existing_four_3x2_options_retained=True,rows=rows,physical_fixture_qualified=False,full_fit_proven=False,source_sha256={str(f.relative_to(R)):sha(f) for f in files})
(B/'inline-candidate/validation.json').write_text(json.dumps(out,indent=2)+'\n')
print('PASS:24native contact checks,1mm diameter and2.5mm pitch retained; inline fixture unqualified.')
