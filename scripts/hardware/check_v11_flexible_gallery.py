#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Read native gallery back, verify all pad nets/courts and format review labels."""
from pathlib import Path
import hashlib,json,math,re,uuid
import pcbnew as p
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/lte-flexible-power'
source=R/'hardware/v10/research/lte-inductor-2520/rehber-pico1.kicad_pcb'
a=p.LoadBoard(str(source));original={f.GetReference():f for f in a.GetFootprints()}
path=O/'u2-shapes-review.kicad_pcb'
# Gallery copies intentionally repeat references; UUIDs must remain unique.
path.write_text(re.sub(r'\(uuid "[^"]+"\)',lambda _: '(uuid "'+str(uuid.uuid4())+'")',path.read_text()))
b=p.LoadBoard(str(path));local=json.loads((O/'local/problem.json').read_text())
solutions=sorted((O/'local').glob('shape-*.json'));checks=[]
labels=sorted([v for v in b.GetDrawings() if v.GetText().startswith(('shape-','S'))],key=lambda v:v.GetPosition().x)
assert len(labels)==5
for index,solpath in enumerate(solutions):
 sol=json.loads(solpath.read_text());x0=15+index*15
 group={f.GetReference():f for f in b.GetFootprints() if abs(p.ToMM(f.GetPosition().x)-x0)<7.5};assert len(group)==7
 for row in sol['positions']:
  f=group[row['ref']];expected=original[row['ref']]
  pins=lambda q:sorted((v.GetNumber(),v.GetNetname()) for v in q.Pads())
  assert pins(f)==pins(expected)
  assert f.GetFPID().GetLibItemName()==expected.GetFPID().GetLibItemName()
  assert abs(p.ToMM(f.GetPosition().x)-x0-row['x_mm'])<1e-6
  assert abs(p.ToMM(f.GetPosition().y)-20-row['y_mm'])<1e-6
  f.Reference().SetVisible(False);f.Value().SetVisible(False)
  matches=[v for v in b.GetDrawings() if v.GetText()==row['ref'] and v.GetPosition()==f.GetPosition()]
  label=matches[0] if matches else p.PCB_TEXT(b);label.SetText(row['ref']);label.SetPosition(f.GetPosition());label.SetTextSize(p.VECTOR2I(p.FromMM(.28),p.FromMM(.28)));label.SetLayer(p.Dwgs_User)
  if not matches:b.Add(label)
 for rule in local['pairs']:
  aps=[q for q in group[rule['from_ref']].Pads() if q.GetNumber() in rule['from_pins']];cp=next(q for q in group[rule['to_ref']].Pads() if q.GetNumber()==rule['to_pin'])
  assert all(q.GetNetname()==rule['net']==cp.GetNetname() for q in aps)
  distance=min(math.hypot(p.ToMM(q.GetPosition().x-cp.GetPosition().x),p.ToMM(q.GetPosition().y-cp.GetPosition().y)) for q in aps)
  assert distance<=rule['XY_limit_mm'];checks.append(dict(shape=solpath.stem,rule=rule,distance_mm=distance))
 label=labels[index];label.SetText(f'S{index+1}: {sol["size_mm"][0]:.3f} x {sol["size_mm"][1]:.3f} mm\nLOCAL GEOMETRY ONLY');label.SetPosition(p.VECTOR2I(p.FromMM(x0),p.FromMM(12)));label.SetTextSize(p.VECTOR2I(p.FromMM(.45),p.FromMM(.45)));label.SetLayer(p.Dwgs_User)
assert len(b.GetFootprints())==35 and len(b.GetTracks())==0
p.SaveBoard(str(path),b)
r=dict(status='PASS',native_gallery_parts=35,pin_pairs=checks,repeated_refs_intentional=True,not_a_full_PCB=True,source_sha256={str(source.relative_to(R)):hashlib.sha256(source.read_bytes()).hexdigest(),str(Path(__file__).relative_to(R)):hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},gallery_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
(O/'gallery-check.json').write_text(json.dumps(r,indent=2)+'\n');print('35 native footprints read back; pin nets retained;35localpairs pass')
