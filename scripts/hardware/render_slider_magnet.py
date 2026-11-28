import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Scientific SVG/PNG plots from the audited ideal field samples."""
from pathlib import Path
import json,numpy as np,cairosvg
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/slider-magnetic-study';d=json.loads((O/'screen.json').read_text());a=json.loads((O/'small-candidate-check.json').read_text())
x=np.asarray(d['axis_position_mm']);f=np.asarray(d['small_magnet_comparison']['features_mT']);diff=f[:,:2]-f[:,2:];theta=np.degrees(np.unwrap(np.arctan2(diff[:,0],diff[:,1])))
s=['<svg xmlns="http://www.w3.org/2000/svg" width="1400" height="900" viewBox="0 0 1400 900"><rect width="1400" height="900" fill="#f5f7fa"/><g font-family="DejaVu Sans,sans-serif" fill="#173047"><text x="40" y="45" font-size="26">Servo giriş konumu: iki Hall sensörü ve küçük mıknatıs adayı</text><text x="40" y="80" font-size="17">İdeal serbest alan modeli; motor çeliği, menteşe mıknatısı, sıcaklık ve gerçek montaj doğrulanmadı</text>']
def chart(left,top,w,h,ys,labels,colors,ylo,yhi,title,ylabel):
 def point(xx,yy):return left+(xx+4.5)/9*w,top+h-(yy-ylo)/(yhi-ylo)*h
 s.append(f'<text x="{left}" y="{top-26}" font-size="20">{title}</text>')
 for yy in np.linspace(ylo,yhi,5):
  px,py=point(-4.5,yy);s.append(f'<path d="M {left} {py:.1f} H {left+w}" stroke="#d2dce5"/><text x="{left-10}" y="{py+5:.1f}" text-anchor="end" font-size="13">{yy:.1f}</text>')
 for xx in [-4.5,-2.25,0,2.25,4.5]:
  px,py=point(xx,ylo);s.append(f'<text x="{px:.1f}" y="{py+22:.1f}" text-anchor="middle" font-size="13">{xx:g}</text>')
 for values,label,color in zip(ys,labels,colors):
  pts=' '.join(f'{px:.2f},{py:.2f}'for px,py in [point(xx,yy)for xx,yy in zip(x,values)])
  s.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2.5"/>')
 for i,(label,color)in enumerate(zip(labels,colors)):
  s.append(f'<text x="{left+i*145}" y="{top+h+62}" fill="{color}" font-size="14">{label}</text>')
 s.append(f'<text x="{left}" y="{top+h+42}" font-size="14">Strok orta noktasına göre konum (mm)</text><text x="{left}" y="{top-6}" font-size="13">{ylabel}</text>')
chart(75,155,560,260,f.T,['Sol Bx','Sol Bz','Sağ Bx','Sağ Bz'],['#da6d2f','#ac375b','#158a88','#3d6db5'],-10,20,'İki aktif noktadaki alan bileşenleri','mT')
chart(790,155,530,260,[theta],['Sabit dalda açı'],['#7b56a5'],-240,90,'Fark alanının açısı → mutlak konum','Derece; ardışık ölçüme bağlı açma yapılmaz')
s+=['<text x="40" y="535" font-size="20">Ön tasarım aralığı (kasa yerleşimi onayı değildir)</text>','<path d="M 160 595 H 1200" stroke="#667d91" stroke-width="3"/>','<rect x="445" y="580" width="270" height="30" rx="15" fill="#c78a36"/><text x="755" y="575" font-size="17">S-02-0.7-N: Ø2 × 0,7 mm; katalog kütlesi 16,7 mg</text>','<path d="M 325 620 V 685 M 835 620 V 685" stroke="#173047" stroke-dasharray="5 5"/><rect x="305" y="685" width="40" height="22" fill="#158a88"/><rect x="815" y="685" width="40" height="22" fill="#158a88"/>','<text x="230" y="741" font-size="16">Sol Z aktif noktası: −2,25 mm</text><text x="740" y="741" font-size="16">Sağ Z aktif noktası: +2,25 mm</text>','<text x="430" y="664" font-size="17">Mıknatıs alt yüzü → aktif nokta: 2,5 mm</text>','<text x="40" y="800" font-size="17">Nominal tipik gürültü hesabı: 3σ ≈ 0,0074 mm; bu, toplam doğruluk veya güvenlik sınırı değildir.</text>',f'<text x="40" y="838" font-size="17">Kalibrasyonsuz geometri hatası {a["max_uncalibrated_geometry_inverse_error_mm"]:.3f} mm; ayrı cihaz ofsetleriyle {a["max_uncalibrated_offset_inverse_error_mm"]:.3f} mm: aday henüz kabul edilmedi.</text>','<text x="40" y="876" font-size="16">Çizimde mesafeler şematiktir. Sensörler ve mıknatıs mevcut KiCad / mekanik modele henüz eklenmedi.</text></g></svg>']
(O/'magnetic-study.svg').write_text(''.join(s));cairosvg.svg2png(url=str(O/'magnetic-study.svg'),write_to=str(O/'magnetic-study.png'));print('Audited field plots rendered.')
