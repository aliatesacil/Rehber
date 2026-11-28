#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent dimensions read from native lands; deliberately no electrical mapping."""
from pathlib import Path
import json,hashlib,math
import pcbnew as p
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/bm25-battery-interface/land-review';bp=O/'bm25-land-review.kicad_pcb';b=p.LoadBoard(str(bp));fps={f.GetReference():f for f in b.GetFootprints()};assert set(fps)=={'RCP','HDR'}
assert not list(b.GetTracks()) and not list(b.Zones())
rows=[];plots=[]
for ref,f in fps.items():
 vals=[]
 for q in f.Pads():
  assert q.GetNumber()=='' and q.GetNetname()=='' and q.GetNetCode()==0
  assert not q.GetLayerSet().Contains(p.F_Paste)
  x=p.ToMM(q.GetPosition().x-f.GetPosition().x);y=p.ToMM(q.GetPosition().y-f.GetPosition().y);w=p.ToMM(q.GetSize().x);h=p.ToMM(q.GetSize().y)
  vals.append(tuple(round(v,6) for v in (x,y,w,h)))
 assert len(vals)==(16 if ref=='RCP' else 10)
 sig=sorted(v for v in vals if v[2]==.23);assert len(sig)==4
 assert {v[0] for v in sig}=={-.2,.2}
 assert len(set(vals))==len(vals)
 assert all((-x,y,w,h) in vals and (x,-y,w,h) in vals for x,y,w,h in vals)
 extents=[min(v[0]-v[2]/2 for v in vals),min(v[1]-v[3]/2 for v in vals),max(v[0]+v[2]/2 for v in vals),max(v[1]+v[3]/2 for v in vals)]
 if ref=='RCP':
  assert {v[1] for v in sig}=={-1.185,1.185}
  assert set(v[2:] for v in vals)=={(.23,.53),(.56,.53),(1.16,.53),(.29,.58)}
  assert all(math.isclose(a,z,abs_tol=1e-7) for a,z in zip(extents,[-2.46,-1.45,2.46,1.45]))
  assert math.isclose(min(v[1]-v[3]/2 for v in vals if v[1]>1),.92)
  assert sorted({abs(v[0]) for v in vals if v[2]==.56})==[.85]
  assert sorted({abs(v[0]) for v in vals if v[2]==1.16})==[1.88]
  assert sorted({(abs(v[0]),abs(v[1])) for v in vals if v[2]==.29})==[(2.315,.395)]
 else:
  assert {v[1] for v in sig}=={-1.035,1.035}
  assert set(v[2:] for v in vals)=={(.23,.83),(.64,.83),(.38,.5)}
  assert sorted({abs(v[0]) for v in vals if v[2]==.64})==[.85]
  assert sorted({abs(v[0]) for v in vals if v[2]==.38})==[1.735]
  assert math.isclose(min(v[1]-v[3]/2 for v in vals if v[1]>1),.62)
 rows.append(dict(ref=ref,copper_lands=len(vals),signal_lands=4,nominal_copper_extent_mm=[round(v,6) for v in extents],no_number_net_or_paste=True))
 plots.append((ref,vals))
# Render actual native land coordinates, not a separate illustrative placement.
s=['<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="650" viewBox="0 0 1100 650">','<rect width="1100" height="650" fill="#f7f9fc"/>','<g font-family="sans-serif" fill="#17364d">','<text x="40" y="46" font-size="27">Pil soketi lehim alanları — KiCad geometri incelemesi</text>','<text x="40" y="80" font-size="18">Hirose katalog (51), sayfa 3 • üstten görünüş • pin numaraları atanmamıştır</text>']
for ref,vals in plots:
 cx=285 if ref=='RCP' else 805;cy=285;scale=80
 s.append(f'<text x="{cx}" y="145" text-anchor="middle" font-size="21">{ref}: {len(vals)} lehim alanı</text>')
 for x,y,w,h in vals:
  color='#3183a6' if w==.23 else '#cc933a'
  s.append(f'<rect x="{cx+(x-w/2)*scale}" y="{cy+(y-h/2)*scale}" width="{w*scale}" height="{h*scale}" fill="{color}"/>')
 s.append(f'<text x="{cx}" y="435" text-anchor="middle" font-size="18">{"Ana kart soketi" if ref=="RCP" else "Esnek devre fişi"}</text>')
for y,t in [(492,'Mavi: dört sinyal alanı. Sarı: güç kontaklarının lehim alanları.'),(529,'Güncel (53) sürümüyle eşdeğerlik ve uçların elektriksel eşleşmesi henüz doğrulanmadı.'),(566,'Padler bağlantısızdır; pasta açıklığı üretilmedi. Ana PCB ve esnek devre değiştirilmedi.'),(607,'Bu dosya üretim veya bütün bilekliğin sığdığına dair onay değildir.')]:s.append(f'<text x="40" y="{y}" font-size="18">{t}</text>')
s.append('</g></svg>');(O/'land-review.svg').write_text('\n'.join(s))
r=dict(native_lands=rows,board_sha256=hashlib.sha256(bp.read_bytes()).hexdigest(),script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),manufacturer_terminal_map_verified=False,variant53_qualified=False,electrical_candidate_applied=False,paste_or_mask_manufacturing_qualified=False,full_fit_proven=False,physical_test=False)
(O/'native-check.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
