import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Standalone engineering chart from the analytic endpoint-distance bound."""
from pathlib import Path
import json,hashlib,math
import cairosvg
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/camera-flex-kinematics';p=O/'screen.json';d=json.loads(p.read_text());L=d['closed_flat_nominal_neck_length_mm'];rows=[r for r in d['sampled_filament_rows']if r['angle_deg']==45]
x=lambda a:90+a/45*740
y=lambda v:420-(v-9)/4*320
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="610" viewBox="0 0 1100 610"><rect width="1100" height="610" fill="white"/><g font-family="DejaVu Sans,sans-serif" fill="#1c2939">','<text x="40" y="34" font-size="22">Düz kamera boynu — sabit uç varsayımının hareket hesabı</text>','<text x="40" y="61" font-size="13">Eğri uzunluğu ≥ uçlar arası doğru mesafe. Bu grafik bir bükülme veya yorulma modeli değildir.</text>']
for v in [9,10,11,12,13]:svg.append(f'<path d="M90 {y(v)} H830" stroke="#dde4ec"/><text x="51" y="{y(v)+5}" font-size="13">{v}</text>')
for a in [0,15,30,45]:svg.append(f'<path d="M{x(a)} 100 V420" stroke="#dde4ec"/><text x="{x(a)-8}" y="447" font-size="13">{a}°</text>')
svg+=['<text x="90" y="86" font-size="13">En kısa uç mesafesi (mm)</text>','<text x="670" y="474" font-size="13">Kapak açısı</text>',f'<path d="M90 {y(L)} H830" stroke="#c73537" stroke-dasharray="6 4" stroke-width="2"/>','<text x="850" y="410" font-size="13" fill="#c73537">Düz boyun: 9,20 mm</text>']
ys=sorted(set(r['Y_mm']for r in rows));zs=sorted(set(r['Z_mm']for r in rows));colors=['#249264','#2878b5','#d67d21']
for r in rows:
 color=colors[ys.index(r['Y_mm'])];dash=''if r['Z_mm']==zs[0]else' stroke-dasharray="5 4"'
 points=' '.join(f'{x(a):.3f},{y(math.hypot(L,2*r["radius_mm"]*math.sin(math.radians(a)/2))):.3f}'for a in range(46))
 svg.append(f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="2.2"{dash}/>')
for i,(color,name)in enumerate(zip(colors,['Menteşeye yakın kenar','Boyun orta çizgisi','Menteşeden uzak kenar'])):
 yy=142+i*32;svg.append(f'<path d="M850 {yy} h22" stroke="{color}" stroke-width="3"/><text x="880" y="{yy+4}" font-size="12">{name}</text>')
svg+=['<text x="850" y="272" font-size="12">Düz: Z=4,15 mm</text>','<text x="850" y="294" font-size="12">Kesik: Z=4,45 mm*</text>','<text x="40" y="518" font-size="14">45° için ek yol alt sınırı: örnek çizgilerde 0,68–3,28 mm. Bu, bakır uzaması değildir.</text>','<text x="40" y="548" font-size="12">* Z aralığı yalnız yerleşim örneğidir; 0,30 mm takviyeli uç kalınlığı, esnek boyun katman yapısı değildir.</text>','<text x="40" y="574" font-size="12">Soket konumu, önceden verilmiş boşluk ve gerçek bükülme yarıçapı tasarlanmadı; alan rezervi azaltılmadı.</text>','</g></svg>']
f=O/'chord-bound.svg';f.write_text('\n'.join(svg));cairosvg.svg2png(url=str(f),write_to=str(O/'chord-bound.png'))
(O/'render-check.json').write_text(json.dumps({'method':'Analytic sqrt(L²+4r²sin²(theta/2));not a dynamic flex path','source_sha256':{str(q.relative_to(R)):hashlib.sha256(q.read_bytes()).hexdigest()for q in [Path(__file__),p]},'physical_test':False,'goal_complete':False},indent=2)+'\n');print(f)
