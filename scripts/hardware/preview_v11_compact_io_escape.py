#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Native B/In4 copper escape and the actual placed three-part group."""
from pathlib import Path
import html
import pcbnew as p
import cairosvg

ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'hardware/v10/research/nrf9151-compact-io-escape'
escape=p.LoadBoard(str(OUT/'compact-io-escape-back.kicad_pcb'))
placed=p.LoadBoard(str(OUT/'compact-io-82.kicad_pcb'))
s=['<svg xmlns="http://www.w3.org/2000/svg" width="1320" height="650" viewBox="0 0 1320 650">',
 '<rect width="1320" height="650" fill="#101923"/><g font-family="DejaVu Sans,sans-serif" fill="#e8eef5">',
 '<text x="34" y="38" font-size="23">47 × 41 × 9,85 mm — küçük kontrol entegresi için PCB adayı</text>',
 '<text x="34" y="69" font-size="15">Koşullu tasarım: lazer mikrovia ve yeni firmware gerekir. Üretim / tam sığma doğrulanmadı.</text>',
 '<text x="340" y="110" font-size="20" text-anchor="middle">Gerçek pad–via–yol bağlantıları</text>',
 '<text x="1020" y="110" font-size="20" text-anchor="middle">82 parçalık karttaki yeni üçlü grup</text>']
def panel(board,refs,cx,cy,scale,origin,tracks=False):
 def xy(pos):return cx+(pos.x/1e6-origin[0])*scale,cy+(pos.y/1e6-origin[1])*scale
 if tracks:
  for t in board.GetTracks():
   if isinstance(t,p.PCB_VIA):continue
   a,z=xy(t.GetStart()),xy(t.GetEnd());inner=t.GetLayer()==p.In4_Cu
   s.append(f'<line x1="{a[0]}" y1="{a[1]}" x2="{z[0]}" y2="{z[1]}" stroke="{"#f2b267" if inner else "#65cbd0"}" stroke-width="{t.GetWidth()/1e6*scale}" {"stroke-dasharray=\"4 3\"" if inner else ""}/>')
 for f in board.GetFootprints():
  ref=f.GetReference()
  if refs and ref not in refs:continue
  for g in f.GraphicalItems():
   if g.GetLayer()!=p.B_CrtYd:continue
   box=g.GetBoundingBox();x,y=xy(p.VECTOR2I(box.GetLeft(),box.GetTop()))
   s.append(f'<rect x="{x}" y="{y}" width="{box.GetWidth()/1e6*scale}" height="{box.GetHeight()/1e6*scale}" fill="none" stroke="#457c91" stroke-dasharray="5 4"/>')
  for a in f.Pads():
   if not a.GetNumber():continue
   x,y=xy(a.GetPosition());box=a.GetBoundingBox();left,top=xy(p.VECTOR2I(box.GetLeft(),box.GetTop()))
   if a.GetShape()==p.PAD_SHAPE_CIRCLE:s.append(f'<circle cx="{x}" cy="{y}" r="{a.GetSize().x/1e6*scale/2}" fill="#60bfc7"/>')
   else:s.append(f'<rect x="{left}" y="{top}" width="{box.GetWidth()/1e6*scale}" height="{box.GetHeight()/1e6*scale}" fill="#60bfc7"/>')
   if ref=='U101':s.append(f'<text x="{x}" y="{y+3}" text-anchor="middle" font-size="8" fill="#101923">{html.escape(a.GetNumber())}</text>')
   elif ref.startswith('P_'):
    large=a.GetSize().x>p.FromMM(.25)
    s.append(f'<text x="{x+(32 if large else 10)}" y="{y-(2 if large else 9)}" font-size="10">{ref[2:]}</text>')
  if ref.startswith('C'):
   x,y=xy(f.GetPosition());value='100 nF' if ref=='C101' else '1 µF'
   s.append(f'<text x="{x}" y="{y+85}" font-size="13" text-anchor="middle">{ref}</text><text x="{x}" y="{y+100}" font-size="12" text-anchor="middle">{value}</text>')
 if tracks:
  for v in board.GetTracks():
   if not isinstance(v,p.PCB_VIA):continue
   x,y=xy(v.GetPosition());micro=v.GetViaType()==p.VIATYPE_MICROVIA
   s.append(f'<circle cx="{x}" cy="{y}" r="{v.GetWidth(p.B_Cu)/1e6*scale/2}" fill="none" stroke="#f2b267" stroke-width="2"/>')
   if not micro:s.append(f'<circle cx="{x}" cy="{y}" r="{v.GetDrill()/1e6*scale/2}" fill="#101923"/>')
panel(escape,None,340,335,66,(10,10),True)
group=[f for f in placed.GetFootprints() if f.GetReference() in ['U101','C101','C102']]
boxes=[g.GetBoundingBox() for f in group for g in f.GraphicalItems() if g.GetLayer()==p.B_CrtYd]
origin=((min(b.GetLeft() for b in boxes)+max(b.GetRight() for b in boxes))/2e6,
        (min(b.GetTop() for b in boxes)+max(b.GetBottom() for b in boxes))/2e6)
panel(placed,{'U101','C101','C102'},1020,340,75,origin)
s.extend(['<text x="80" y="567" font-size="14">Turkuaz: B.Cu · Kesikli turuncu: In4.Cu · 6 mikrovia</text>',
 '<text x="820" y="567" font-size="14">İki bypass korundu · Grup: 2,764 × 4,669 mm</text>',
 '<text x="34" y="605" font-size="16">Yerel çıkış: DRC 0 / 2 açık · 82 parçalık yerleşim: DRC 0 / 212 açık</text>',
 '<text x="34" y="631" font-size="14">Tam 238 parçalı aday: ERC 0, DRC 287 / 499 açık; soldaki çıkış kartı tam devrenin yerleşimi değildir.</text>',
 '</g></svg>'])
(OUT/'preview.svg').write_text('\n'.join(s)+'\n');cairosvg.svg2png(url=str(OUT/'preview.svg'),write_to=str(OUT/'preview.png'))
print('Native back-face escape and actual three-component placement preview written.')
