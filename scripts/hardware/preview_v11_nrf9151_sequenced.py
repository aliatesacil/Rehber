#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Scale drawing from native board pads and courtyards, not a product mockup."""
from pathlib import Path
import html
import pcbnew as p
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/nrf9151-sequenced'
b=p.LoadBoard(str(O/'nrf9151-sequenced-review.kicad_pcb'))
out=['<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="970" viewBox="0 0 1440 970">',
     '<rect width="1440" height="970" fill="#f4f7fa"/><g font-family="DejaVu Sans,sans-serif" fill="#173347">']
def text(x,y,s,size=19,color='#173347'):
    out.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}">{html.escape(s)}</text>')
text(40,48,'LTE/GPS modülünün güç sıralama ve UART devresi',30)
text(40,84,'47 × 41 × 9,85 mm / kordon dahil ≤60 g hedefi için elektrik incelemesi',21)
out.append('<rect x="30" y="110" width="800" height="715" rx="12" fill="white" stroke="#d2dee6"/>')
text(50,149,'KiCad üst görünüşü • 40 parça • inceleme kartı: 35 × 30 mm',22)
ox,oy,sc=75,184,20
out.append(f'<rect x="{ox}" y="{oy}" width="{35*sc}" height="{30*sc}" fill="#f1f9f8" stroke="#2e7180" stroke-width="2"/>')
for f in b.GetFootprints():
    for g in f.GraphicalItems():
        if g.GetLayer()!=p.F_CrtYd:continue
        z=g.GetBoundingBox();x=p.ToMM(z.GetLeft());y=p.ToMM(z.GetTop())
        out.append(f'<rect x="{ox+x*sc}" y="{oy+y*sc}" width="{p.ToMM(z.GetWidth())*sc}" height="{p.ToMM(z.GetHeight())*sc}" fill="none" stroke="#8ea5b0" stroke-width="1" stroke-dasharray="3,2"/>')
    for q in f.Pads():
        if not q.IsOnLayer(p.F_Cu):continue
        x=p.ToMM(q.GetPosition().x);y=p.ToMM(q.GetPosition().y)
        w=p.ToMM(q.GetSize().x);h=p.ToMM(q.GetSize().y)
        if round(q.GetOrientation().AsDegrees())%180:w,h=h,w
        color='#9a8eb8' if q.GetNetname()=='GND' else '#268c95' if q.GetNetname() else '#aab5ba'
        if f.GetReference()=='U901' and q.GetNumber()=='1':
            points=[(-.35,-.35),(.35,-.35),(.35,.1),(.1,.35),(-.35,.35)]
            out.append('<polygon points="'+' '.join(f'{ox+(x+a)*sc},{oy+(y+c)*sc}' for a,c in points)+f'" fill="{color}"/>')
        else:out.append(f'<rect x="{ox+(x-w/2)*sc}" y="{oy+(y-h/2)*sc}" width="{w*sc}" height="{h*sc}" fill="{color}"/>')
    x,y=[p.ToMM(v) for v in [f.GetPosition().x,f.GetPosition().y]]
    text(ox+x*sc-15,oy+y*sc-15,f.GetReference(),11)
text(860,157,'Eklenen devreler',24)
for i,s in enumerate(['U902: gerilim denetimi + gecikme','U903: düşük tüketimli tampon','U904: GPIO besleme anahtarı','U905/U906: UART ve akış kontrolü','Q901: açık drenajlı reset']):text(860,201+i*34,s,19)
text(860,418,'Doğrulananlar',24)
for i,s in enumerate(['150 pin–ağ eşleşmesi','Şema/ERC: 0 bulgu*','Geometrik DRC: 0 bulgu','112 yazılım hata/zamanlama senaryosu']):text(860,460+i*33,s,18)
text(860,645,'Henüz tamamlanmadı',24,'#963f2b')
for i,s in enumerate(['Yollar: 0 • bağlantısız öğe: 114','RF, eSIM ve ana kart entegrasyonu','Donanım üzerinde güç/rampa testleri','Tam kasa sığması, ağırlık ve pil süresi']):text(860,685+i*30,s,18,'#963f2b')
text(40,866,'* Şema, dış devreleri açık bir arayüz sözleşmesiyle temsil eder; ERC 0, bu devrelerin var olduğunu kanıtlamaz.',18)
text(40,906,'35 × 30 mm yalnız bu inceleme grubunun sınırıdır. Bilekliğin tüm elektroniği, pil ve antenler burada yoktur.',18)
text(40,945,'Deneysel güç sıralama yazılımı henüz ESP32 uygulamasına veya Nordic modüle bağlanmadı.',18,'#963f2b')
out.append('</g></svg>');(O/'preview/overview.svg').write_text('\n'.join(out)+'\n')
