#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Draw native bottom-side supervisor/bypass and height comparison."""
from pathlib import Path
import json,hashlib
import pcbnew as p
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/supervisor-drv-candidate';path=O/'supervisor-bypass-cell.kicad_pcb';b=p.LoadBoard(str(path));fps={f.GetReference():f for f in b.GetFootprints()};assert set(fps)=={'U202','C210'}
want={'1':'MCU_3V3','2':'MCU_3V3','3':'','4':'MCU_MR_N','5':'GND','6':'MCU_EN','7':'GND'}
for ref,f in fps.items():
 assert f.GetLayer()==p.B_Cu
 for q in f.Pads():
  if not q.GetNumber():continue
  assert q.GetNetname()==(want[q.GetNumber()] if ref=='U202' else {'1':'MCU_3V3','2':'GND'}[q.GetNumber()]),(ref,q.GetNumber(),q.GetNetname())
q1=next(q for q in fps['U202'].Pads() if q.GetNumber()=='1');q2=next(q for q in fps['C210'].Pads() if q.GetNumber()=='1');dist=(abs(q1.GetPosition().x-q2.GetPosition().x)+abs(q1.GetPosition().y-q2.GetPosition().y))/1e6;assert abs(dist-1.075)<1e-6
s=['<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="800" viewBox="0 0 1100 800">','<rect width="1100" height="800" fill="#f6f8fc"/>','<g font-family="sans-serif" fill="#18384c">','<text x="40" y="46" font-size="27">İnce reset entegresi ve besleme kondansatörü</text>','<text x="40" y="80" font-size="18">KiCad alt katmanı, üstten görünüş • bütün karta yerleştirilmiş değildir</text>']
scale=92;X=lambda x:260+(x-100)*scale;Y=lambda y:300+(y-100)*scale
for ref,f in fps.items():
 for g in f.GraphicalItems():
  if g.GetLayer()!=p.B_CrtYd:continue
  bb=g.GetBoundingBox();x=p.ToMM(bb.GetLeft());y=p.ToMM(bb.GetTop());w=p.ToMM(bb.GetWidth());h=p.ToMM(bb.GetHeight());s.append(f'<rect x="{X(x)}" y="{Y(y)}" width="{w*scale}" height="{h*scale}" fill="none" stroke="#7e94af" stroke-dasharray="5 4"/>')
 for q in sorted(f.Pads(),key=lambda q:not bool(q.GetNumber())):
  x=p.ToMM(q.GetPosition().x);y=p.ToMM(q.GetPosition().y);w=p.ToMM(q.GetSize().x);h=p.ToMM(q.GetSize().y);pin=q.GetNumber();paste=not pin
  s.append(f'<rect x="{X(x-w/2)}" y="{Y(y-h/2)}" width="{w*scale}" height="{h*scale}" rx="4" fill="{"none" if paste else "#509bb8"}" stroke="{"#18384c" if paste else "#38738d"}" stroke-dasharray="{"4 3" if paste else "none"}"/>')
  if pin:s.append(f'<text x="{X(x)}" y="{Y(y)+5}" text-anchor="middle" font-size="14" fill="white">{pin}</text>')
 s.append(f'<text x="{X(p.ToMM(f.GetPosition().x))}" y="140" text-anchor="middle" font-size="20">{ref}</text>')
for x,y,t in [(625,155,'U202: TPS3808G33DRVR'),(625,194,'1 VDD / 2 SENSE - 3,3 V'),(625,230,'3 CT açık / 4 MR - reset düğmesi'),(625,266,'5 GND / 6 RESET - MCU_EN'),(625,302,'7 termal pad - GND'),(625,350,'C210: 100 nF; aynı yüzde zorunlu'),(625,386,'VDD–C210 pad mesafesi: 1,075 mm'),(40,498,'Grup rezervi: 4,919 × 2,604 mm • dört alt yüz dönüşü doğrulandı.'),(40,546,'Azami paket yüksekliği: eski SOT-23 1,45 mm - WSON 0,80 mm.'),(40,584,'0,15 mm lehim varsayımıyla toplam 0,95 mm; 1,40 mm alt yüz alanında 0,45 mm pay.'),(40,634,'Büyük merkez pedin iki kesikli bölgesi lehim pastası açıklıklarıdır.'),(40,679,'Termal toprak bağlantısı ve yollar çizilmedi; tüm pil yolu açıklıkları henüz doğrulanmadı.'),(40,738,'242 parçalı tam şema adayında 784 pin-net ve ERC 0 hata / 0 uyarı.')]:
 s.append(f'<text x="{x}" y="{y}" font-size="18">{t}</text>')
s.append('</g></svg>');(O/'preview/supervisor-cell.svg').write_text('\n'.join(s))
(O/'reports/cell-check.json').write_text(json.dumps(dict(refs=sorted(fps),B_side=True,nets_verified=True,VDD_bypass_L1_mm=dist,board_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),full_board_placement=False,routing_complete=False,physical_test=False),indent=2)+'\n');print('Native two-part cell: B-side, remapped nets, EP/GND,1.075mm bypass PASS')
