import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Technical exploded projection of actual separate STL parts; no invented geometry."""
from pathlib import Path
import json,trimesh,cairosvg
R=Path(__file__).resolve().parents[2];M=R/'mechanical/v13-servo-hinge'
load=lambda n:trimesh.load_mesh(M/'stl'/(n+'.stl'))
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="650" viewBox="0 0 1080 650"><rect width="1080" height="650" fill="#f5f7fa"/><g font-family="DejaVu Sans,sans-serif" fill="#1a3048">']
def text(x,y,t,size=18):svg.append(f'<text x="{x}" y="{y}" font-size="{size}">{t}</text>')
def draw(n,z,col):
 for tri in load(n).triangles:
  pts=' '.join(f'{35+v[0]*12:.2f},{490-(v[2]+z)*12:.2f}'for v in tri)
  svg.append(f'<polygon points="{pts}" fill="{col}"/>')
text(30,38,'REHBER • Menteşe montaj sırası',28)
text(30,69,'Gerçek STL izdüşümü; gösterim için parçalar dikey ayrıldı.',17)
draw('base_assembly',0,'#b0bfcd')
draw('moving',8,'#6caecd');draw('pin',8,'#566577')
draw('keeper_left',13,'#cf587c');draw('keeper_right',13,'#cf587c')
draw('roof',18,'#668ca9')
for x,y in [(270,178),(294,281),(290,350)]:
 svg.append(f'<path d="M{x},{y}v30m-5,-6l5,6l5,-6" stroke="#344c64" stroke-width="2" fill="none"/>')
text(640,170,'4 • Sabit üst kapağı sabitle',22)
text(640,207,'Tutucular nominal olarak içeride kalır.',17)
text(640,250,'3 • İki üst tutucuyu yerleştir',22)
text(640,288,'Kılavuz payı0,05 mm; tolerans açık.',17)
text(640,345,'2 • Taşıyıcı + pimi yukarıdan indir',22)
text(640,383,'Kamera taşıyıcısı pime önceden geçirilir.',17)
text(640,428,'1 • Tabana bağlı alt yataklar',22)
text(640,466,'Sol yatak artık boşlukta durmuyor.',17)
text(30,552,'Bu resimde elektronik, batarya, FPC, körük ve kavrama yoktur.',19)
text(30,590,'Nominal montaj yolu denetlendi; gerçek tutma kuvveti / dayanıklılık ölçülmedi.',17)
text(30,622,'Kapalı sınır47 × 41 × 9,85 mm; bu ayrılmış görünüş kapalı cihaz yüksekliği değildir.',16)
svg.append('</g></svg>');(M/'preview/assembly-sequence.svg').write_text('\n'.join(svg)+'\n')
cairosvg.svg2png(url=str(M/'preview/assembly-sequence.svg'),write_to=str(M/'preview/assembly-sequence.png'))
print('Separate STL assembly sequence projected;physical qualification unresolved.',flush=True)
