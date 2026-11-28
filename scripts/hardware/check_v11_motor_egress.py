#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent native-pad readback and original position illustration."""
from pathlib import Path
import argparse,hashlib,json,math
import pcbnew as p
ROOT=Path(__file__).resolve().parents[2]
ap=argparse.ArgumentParser();ap.add_argument('--passive-pool',action='store_true');args=ap.parse_args()
OUT=ROOT/('hardware/v10/research/passive-pool' if args.passive_pool else 'hardware/v10/research/motor-egress')
old_path=ROOT/'hardware/v10/research/switch-clearance/joint-placement/joint-xy-review.kicad_pcb'
new_path=OUT/'joint-placement/joint-xy-review.kicad_pcb'
rules=json.loads((ROOT/'hardware/v10/research/motor-egress/constraints.json').read_text())
mech=json.loads((ROOT/'mechanical/v11/interface.json').read_text())
boards={key:p.LoadBoard(str(path)) for key,path in [('old',old_path),('new',new_path)]}
fps={key:{f.GetReference():f for f in b.GetFootprints()} for key,b in boards.items()}
results=[]
for rule in rules['terminations']:
 ref=rule['ref'];row=dict(ref=ref,region_mm=rule['region_mm'])
 exit_x,exit_y=rule['case_inner_exit_xy_mm']
 port=next(v for v in mech['motor_wire_passages']['openings'] if v['side']==('left' if ref=='M501' else 'right'))
 assert port['origin_mm'][0] <= exit_x <= port['origin_mm'][0]+port['size_mm'][0]
 assert port['origin_mm'][1]+port['size_mm'][1]/2==exit_y
 for key in ('old','new'):
  f=fps[key][ref];pads={q.GetNumber():q for q in f.Pads()};assert set(pads)=={'1','2'}
  assert pads['1'].GetNetname()=='MOTOR_3V0'
  assert pads['2'].GetNetname()==('MOTOR_L_RETURN' if ref=='M501' else 'MOTOR_R_RETURN')
  xy=[[p.ToMM(pads[str(i)].GetPosition().x)-100,p.ToMM(pads[str(i)].GetPosition().y)-100] for i in (1,2)]
  center=[sum(q[n] for q in xy)/2 for n in (0,1)]
  row[key]=dict(pad_centers_mm=xy,center_mm=center,direct_distance_to_case_exit_mm=math.dist(center,[exit_x,exit_y]))
  for pad in pads.values():
   assert sorted([round(p.ToMM(pad.GetSize().x),6),round(p.ToMM(pad.GetSize().y),6)])==[1.5,2.0]
   assert pad.GetDrillSize().x==0
   assert not pad.GetLayerSet().Contains(p.F_Paste) and not pad.GetLayerSet().Contains(p.B_Paste)
  if key=='new':
   assert f.GetLayer()==p.B_Cu
   assert abs(xy[0][0]-xy[1][0])<1e-6 and abs(abs(xy[0][1]-xy[1][1])-2.5)<1e-6
   x,y,x2,y2=rule['region_mm']
   for pad in pads.values():
    bb=pad.GetBoundingBox()
    assert x<=p.ToMM(bb.GetLeft())-100 and p.ToMM(bb.GetRight())-100<=x2
    assert y<=p.ToMM(bb.GetTop())-100 and p.ToMM(bb.GetBottom())-100<=y2
 assert row['new']['direct_distance_to_case_exit_mm']<row['old']['direct_distance_to_case_exit_mm']
 row['case_exit_xy_mm']=[exit_x,exit_y];results.append(row)
report=dict(scope='Solder-pad positions and geometric straight-line distances only; not wire lengths',
 old_board_sha256=hashlib.sha256(old_path.read_bytes()).hexdigest(),new_board_sha256=hashlib.sha256(new_path.read_bytes()).hexdigest(),
 terminations=results,pad_sizes_nets_pitch_and_no_paste_preserved=True,
 wire_path_validated=False,wire_OD_and_bend_qualified=False,strain_relief_designed=False,
 full_fit_proven=False,physical_test=False)
(OUT/'egress-check.json').write_text(json.dumps(report,indent=2)+'\n')

scale=12;ox=45;oy=100
def xy(q):return ox+q[0]*scale,oy+q[1]*scale
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1140" height="690" viewBox="0 0 1140 690">',
 '<rect width="1140" height="690" fill="#f7fafc"/>','<g font-family="DejaVu Sans,sans-serif" fill="#203849">',
 '<text x="35" y="40" font-size="25">Motor kablolarının kart bağlantıları</text>',
 '<text x="35" y="73" font-size="16">47 × 41 × 9,85 mm • Alttaki lehim pedleri, üstten izdüşüm</text>',
 f'<rect x="{ox}" y="{oy}" width="{47*scale}" height="{41*scale}" rx="{5*scale}" fill="#e5eaf0" stroke="#7c8c99"/>']
pts=' '.join(f'{a},{b}' for a,b in map(xy,mech['board']['outline_xy']))
svg.append(f'<polygon points="{pts}" fill="#fff" stroke="#347155" stroke-width="2"/>')
bat=next(r for r in mech['items'] if r['ref']=='BAT');bx,by=xy(bat['origin'][:2]);bw,bh=bat['size'][:2]
svg.append(f'<rect x="{bx}" y="{by}" width="{bw*scale}" height="{bh*scale}" fill="#f2d89c" stroke="#aa8741"/>')
svg.append(f'<text x="{bx+50}" y="{by+160}" font-size="18">Pil alanı</text>')
for index,row in enumerate(results):
 x,y,x2,y2=row['region_mm'];px,py=xy([x,y])
 svg.append(f'<rect x="{px}" y="{py}" width="{(x2-x)*scale}" height="{(y2-y)*scale}" fill="none" stroke="#3679b0" stroke-width="2" stroke-dasharray="5 4"/>')
 for key,color in [('old','#b5bac1'),('new','#296b9d')]:
  for pt in row[key]['pad_centers_mm']:
   cx,cy=xy(pt);svg.append(f'<rect x="{cx-12}" y="{cy-9}" width="24" height="18" fill="{color}"/>')
 cx,cy=xy(row['new']['center_mm']);svg.append(f'<text x="{cx-22}" y="{cy+43}" font-size="13">{row["ref"]}</text>')
 ex,ey=xy(row['case_exit_xy_mm']);svg.append(f'<circle cx="{ex}" cy="{ey}" r="6" fill="#c05532"/>')
 ytext=155+index*140
 svg.append(f'<text x="655" y="{ytext}" font-size="21">{row["ref"]} — {"sol" if index==0 else "sağ"} motor</text>')
 svg.append(f'<text x="655" y="{ytext+33}" font-size="17">Açıklığa kuş uçuşu uzaklık:</text>')
 svg.append(f'<text x="655" y="{ytext+65}" font-size="22">{row["old"]["direct_distance_to_case_exit_mm"]:.1f} → {row["new"]["direct_distance_to_case_exit_mm"]:.1f} mm</text>')
svg.extend(['<text x="655" y="455" font-size="16">Mavi: yeni pedler. Gri: önceki pedler.</text>',
 '<text x="655" y="483" font-size="16">Kesik çerçeve: izin verilen yerleşim alanı.</text>',
 '<text x="655" y="511" font-size="16">Turuncu noktalar: kasa geçişleri.</text>',
 '<text x="35" y="631" font-size="17">Kablo güzergâhı çizilmedi. Uzaklıklar gerçek kablo boyu veya açıklık kanıtı değildir.</text>',
 '<text x="35" y="660" font-size="17">Sol kablonun pil çevresindeki dönüşü, tutucular ve diğer parçalarla uyumu henüz çözülmedi.</text>',
 '</g></svg>'])
(OUT/'egress.svg').write_text('\n'.join(svg)+'\n')
print(json.dumps(results,indent=2))
