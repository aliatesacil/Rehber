#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Engineering preview derived from native pads. No product-render fit claim."""
from pathlib import Path
import html,json,math
import pcbnew as p
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/nrf9151-core'
b=p.LoadBoard(str(O/'nrf9151-core-review.kicad_pcb'))
out=['<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="860" viewBox="0 0 1280 860">',
 '<rect width="1280" height="860" fill="#f3f6fa"/><g font-family="DejaVu Sans,sans-serif" fill="#183044">']
def txt(x,y,s,size=18,color='#183044'):
    out.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}">{html.escape(s)}</text>')
txt(40,48,'LTE-M + GPS için nRF9151 bağlantı çekirdeği',29)
txt(40,84,'47 × 41 × 9,85 mm bileklik hedefi için ayrı KiCad incelemesi',20)
for x in [30,650]:out.append(f'<rect x="{x}" y="115" width="600" height="590" rx="12" fill="white" stroke="#cedae3"/>')
txt(50,151,'113 bakır ped • üst görünüş',23);txt(670,151,'11 parçalı güç referansı • 24 × 24 mm',21)
colors={'GND':'#8b78b1','NRF_VDD':'#d37832','NRF_GPIO_3V3':'#d37832','NRF_DEC0':'#d37832','SIM_1V8':'#d37832'}
def fpdraw(f,ox,oy,scale,relative=False,labels=False):
    origin=f.GetPosition() if relative else p.VECTOR2I(0,0)
    for q in f.Pads():
        if not q.IsOnLayer(p.F_Cu):continue
        x=p.ToMM(q.GetPosition().x-origin.x);y=p.ToMM(q.GetPosition().y-origin.y)
        w=p.ToMM(q.GetSize().x);h=p.ToMM(q.GetSize().y)
        if round(q.GetOrientation().AsDegrees())%180:w,h=h,w
        color=colors.get(q.GetNetname(),'#aab4bc' if not q.GetNetname() else '#268c95')
        if f.GetReference()=='U901' and q.GetNumber()=='1':
            pts=[(-.35,-.35),(.35,-.35),(.35,.1),(.1,.35),(-.35,.35)]
            out.append('<polygon points="'+' '.join(f'{ox+(x+a)*scale},{oy+(y+z)*scale}' for a,z in pts)+f'" fill="{color}"/>')
        else:out.append(f'<rect x="{ox+(x-w/2)*scale}" y="{oy+(y-h/2)*scale}" width="{w*scale}" height="{h*scale}" fill="{color}"/>')
        if labels:
            n=int(q.GetNumber());dx=dy=0
            if n<=20:dx=-.6
            elif n<=41:dy=.55
            elif n<=60:dx=.6
            elif n<=80:dy=-.55
            out.append(f'<text x="{ox+(x+dx)*scale}" y="{oy+(y+dy)*scale+3}" text-anchor="middle" font-size="9">{n}</text>')
    for g in f.GraphicalItems():
        if g.GetLayer()!=p.F_CrtYd:continue
        z=g.GetBoundingBox();x=p.ToMM(z.GetLeft()-origin.x);y=p.ToMM(z.GetTop()-origin.y)
        out.append(f'<rect x="{ox+x*scale}" y="{oy+y*scale}" width="{p.ToMM(z.GetWidth())*scale}" height="{p.ToMM(z.GetHeight())*scale}" fill="none" stroke="#879cae" stroke-width="1" stroke-dasharray="4,3"/>')
f=next(f for f in b.GetFootprints() if f.GetReference()=='U901')
fpdraw(f,330,408,38,True,True)
txt(50,673,'Azami gövde: 12,2 × 11,2 × 1,3 mm',18)
out.append('<rect x="716" y="194" width="456" height="456" fill="#f5fafa" stroke="#2d6972" stroke-width="2"/>')
for f in b.GetFootprints():
    fpdraw(f,716,194,19)
    x=p.ToMM(f.GetPosition().x);y=p.ToMM(f.GetPosition().y)
    txt(716+x*19-14,194+y*19-15,f.GetReference(),10)
txt(670,673,'Yollar çizilmedi; dış devreler bu kartta yok.',17,'#963f2b')
txt(40,744,'Doğrulama: 68 pin–ağ eşleşmesi, 112 konum karşılaştırması, ped kuponunda DRC 0.',19)
txt(40,781,'Eksik: güç sıralama, anten/LNA/filtre, eSIM, ana karta entegrasyon ve yeni sürücü.',18)
txt(40,823,'14 açık şema uyarısı ve 48 bağlantısız öğe var. Tam sığma, ≤60 g ve pil süresi doğrulanmadı.',17,'#963f2b')
out.append('</g></svg>');(O/'preview/core.svg').write_text('\n'.join(out)+'\n')
print(O/'preview/core.svg')
