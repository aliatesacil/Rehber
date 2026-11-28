#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Code-native view of the joint XY report; source rectangles are not a render mockup."""
import html,json,argparse
from pathlib import Path
from review_folder import select_review_folder
root=Path(__file__).resolve().parents[2]
parser=argparse.ArgumentParser();parser.add_argument('--compact-resistors',action='store_true');parser.add_argument('--compact-rf',action='store_true');parser.add_argument('--esim-envelope',action='store_true');parser.add_argument('--compact-camera-charge',action='store_true');parser.add_argument('--compact-speaker',action='store_true');parser.add_argument('--ov3660-outline',action='store_true');parser.add_argument('--assembly-clearance',action='store_true');parser.add_argument('--search-corners',action='store_true');parser.add_argument('--switch-clearance',action='store_true');parser.add_argument('--motor-egress',action='store_true');parser.add_argument('--passive-repack',action='store_true');parser.add_argument('--passive-pool',action='store_true');parser.add_argument('--camera-bypass',action='store_true');parser.add_argument('--camera-power-groups',action='store_true');parser.add_argument('--modem-tolerance',action='store_true');parser.add_argument('--ldo-caps',action='store_true');parser.add_argument('--lte-bypass',action='store_true');parser.add_argument('--power-groups',action='store_true');parser.add_argument('--compact-charger','--compact-power',dest='compact_charger',action='store_true');parser.add_argument('--review-folder');args=parser.parse_args()
if args.compact_charger:args.power_groups=True
if args.power_groups:args.lte_bypass=True
if args.lte_bypass:args.ldo_caps=True
if args.ldo_caps:args.modem_tolerance=True
if args.modem_tolerance:args.camera_power_groups=True
if args.camera_power_groups:args.camera_bypass=True
if args.camera_bypass:args.passive_pool=True
if args.passive_pool:args.motor_egress=True
if args.passive_repack:args.motor_egress=True
if args.motor_egress:args.switch_clearance=True
if args.switch_clearance:args.search_corners=True
if args.search_corners:args.assembly_clearance=True
if args.assembly_clearance:args.ov3660_outline=True
if args.ov3660_outline:args.compact_speaker=True
if args.compact_speaker:args.compact_camera_charge=True
if args.compact_camera_charge:args.esim_envelope=True
if args.esim_envelope:args.compact_rf=True
if args.compact_rf:args.compact_resistors=True
out=root/('hardware/v10/research/compact-esim/joint-placement' if args.esim_envelope else ('hardware/v10/research/compact-interfaces/joint-placement' if args.compact_rf else ('hardware/v10/research/compact-passives/joint-placement' if args.compact_resistors else 'hardware/v10/research/joint-placement')))
if args.compact_camera_charge:
 out=root/'hardware/v10/research/combined-compact/joint-placement';out.mkdir(parents=True,exist_ok=True)
if args.compact_speaker:
 out=root/'hardware/v10/research/compact-speaker/joint-placement';out.mkdir(parents=True,exist_ok=True)
if args.ov3660_outline:
 out=root/'hardware/v10/research/ov3660-camera/joint-placement';out.mkdir(parents=True,exist_ok=True)
if args.assembly_clearance:
 out=root/'hardware/v10/research/assembly-clearance/joint-placement';out.mkdir(parents=True,exist_ok=True)
if args.search_corners:
 out=root/'hardware/v10/research/corner-search/joint-placement';out.mkdir(parents=True,exist_ok=True)
if args.switch_clearance:
 out=root/'hardware/v10/research/switch-clearance/joint-placement';out.mkdir(parents=True,exist_ok=True)
if args.motor_egress:
 out=root/'hardware/v10/research/motor-egress/joint-placement';out.mkdir(parents=True,exist_ok=True)
if args.passive_repack:
 out=root/'hardware/v10/research/passive-repack/joint-placement'
if args.passive_pool:
 out=root/'hardware/v10/research/passive-pool/joint-placement';out.mkdir(parents=True,exist_ok=True)
if args.camera_bypass:
 out=root/'hardware/v10/research/camera-bypass/joint-placement';out.mkdir(parents=True,exist_ok=True)
if args.camera_power_groups:
 out=root/'hardware/v10/research/camera-power-groups/joint-placement';out.mkdir(parents=True,exist_ok=True)
if args.modem_tolerance:
 out=root/'hardware/v10/research/modem-tolerance/joint-placement';out.mkdir(parents=True,exist_ok=True)
if args.ldo_caps:
 out=root/'hardware/v10/research/camera-ldo-packing/joint-placement';out.mkdir(parents=True,exist_ok=True)
if args.lte_bypass:
 out=root/'hardware/v10/research/lte-bypass-packing/joint-placement';out.mkdir(parents=True,exist_ok=True)
if args.power_groups:
 out=root/'hardware/v10/research/power-groups/joint-placement';out.mkdir(parents=True,exist_ok=True)
if args.compact_charger:
 out=root/'hardware/v10/research/power-groups-compact/joint-placement';out.mkdir(parents=True,exist_ok=True)
out=select_review_folder(root,out.parent,args.review_folder)/'joint-placement'
d=json.loads((out/'joint-xy.json').read_text());c=json.loads((out/'readback-check.json').read_text());m=json.loads((root/'mechanical/v11/interface.json').read_text())
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="900" viewBox="0 0 1280 900">','<rect width="1280" height="900" fill="#f7fafc"/>','<g font-family="DejaVu Sans,sans-serif" fill="#19394b">','<text x="38" y="46" font-size="26">REHBER • Bütün parça listesiyle birlikte yerleşim denemesi</text>','<text x="38" y="81" font-size="18">47 × 41 × 9,85 mm • Geometrik araştırma; üretim PCB’si değildir.</text>']
for side,ox in [('F',50),('B',675)]:
 oy=150;scale=11
 pts=' '.join(f'{ox+x*scale},{oy+y*scale}' for x,y in m['board']['outline_xy'])
 svg.append(f'<text x="{ox}" y="128" font-size="22">{"Üst yüz" if side=="F" else "Alt yüz — üstten izdüşüm"}</text>')
 svg.append(f'<polygon points="{pts}" fill="#fff" stroke="#334f63" stroke-width="2"/>')
 for a in d['placements']:
  if a['side']!=side:continue
  x,y,x2,y2=a['rect_mm'];fill='#9dc6d8' if a['fixed'] else '#c8d8b4'
  if a['ref'] in ({'J1','J2','J701'}|set(d.get('candidate_only_refs',[]))) or (a['ref']=='J202' and not args.compact_rf):fill='#f3c986'
  if a['ref'].startswith('CAM_'):fill='#e9b3ba'
  svg.append(f'<rect x="{ox+x*scale:.2f}" y="{oy+y*scale:.2f}" width="{(x2-x)*scale:.2f}" height="{(y2-y)*scale:.2f}" fill="{fill}" stroke="#52636e" stroke-width=".5"/>')
  if x2-x>=3 and y2-y>=2:
   svg.append(f'<text x="{ox+(x+x2)/2*scale:.2f}" y="{oy+(y+y2)/2*scale+3:.2f}" text-anchor="middle" font-size="9">{html.escape(a["ref"])}</text>')
 for a in d.get('crossface_RF_reservations',[])+d.get('crossface_hole_reservations',[]):
  if a['side']!=side:continue
  x,y,x2,y2=a['rect_mm']
  svg.append(f'<rect x="{ox+x*scale:.2f}" y="{oy+y*scale:.2f}" width="{(x2-x)*scale:.2f}" height="{(y2-y)*scale:.2f}" fill="#ed7c79" stroke="#ad2520" stroke-width="1"/>')
svg += [f'<text x="38" y="640" font-size="20">{c["placed_actual_footprints"]} gerçek footprint içeride; {c["staged_actual_footprints"]} footprint dışarıda. Tam yerleşim bulunamadı.</text>',f'<text x="38" y="677" font-size="19">Montaj kutuları alan açığı: {d["area_screen"]["minimum_area_deficit_mm2"]:.1f} mm²; köşe alanı geri verilse bile ≥ {d["area_screen"]["optimistic_real_outline_deficit_mm2"]:.1f} mm².</text>','<text x="38" y="714" font-size="17">Yeşil: taşınabilir parçalar. Mavi: sabit parçalar. Pembe: kamera gövde izdüşümü.</text>','<text x="38" y="745" font-size="17">Turuncu: aday/eksik arayüz hacimleri; doğrulanmış pinli konnektörler değildir.</text>','<text x="38" y="792" font-size="17">252 footprint ve bütün pin-net eşleşmeleri korunur; önceki yollar yalnız inceleme kopyasında kaldırıldı.</text>','<text x="38" y="824" font-size="17">Yükseklik, FPC, montaj, bypass yakınlığı, RF ve güzergâh çözümü doğrulanmadı.</text>','<text x="38" y="856" font-size="17">Bu kutu modeli fiziksel imkânsızlık kanıtı değildir. Aktif elektrik PCB’si değiştirilmedi.</text>','</g></svg>']
if args.compact_rf:
 svg=[s.replace('252 footprint ve bütün pin-net eşleşmeleri korunur;','252 footprint korunur, J202 eklenir;').replace('Turuncu: aday/eksik arayüz hacimleri; doğrulanmış pinli konnektörler değildir.','Turuncu: arayüz yer tutucuları. Kırmızı: karşı yüz RF bakır yasağı.') for s in svg]
if args.compact_resistors:svg.insert(4,'<text x="700" y="81" font-size="17">63 direnç: Panasonic ERJ1RH adayı</text>')
if args.compact_rf:svg=[s.replace('63 direnç: Panasonic ERJ1RH adayı','63 küçük direnç + 3 MHF4 RF adayı') for s in svg]
if args.esim_envelope:svg=[s.replace('63 küçük direnç + 3 MHF4 RF adayı','Direnç/RF + küçük eSIM alan adayı').replace('Turuncu: arayüz yer tutucuları. Kırmızı: karşı yüz RF bakır yasağı.','Turuncu: pinli parça yerine alan tahsisi; U604 dahil. Kırmızı: RF yasağı.') for s in svg]
if args.compact_camera_charge:
 svg=[v.replace('Direnç/RF + küçük eSIM alan adayı','Direnç/RF + DTR + J1 + eSIM adayı').replace('252 footprint korunur, J202 eklenir;','252 footprint korunur, J1/J202 eklenir;').replace('Turuncu: pinli parça yerine alan tahsisi; U604 dahil. Kırmızı: RF yasağı.','Turuncu: aday arayüz; J1 pinlidir, tutucusu yoktur. Kırmızı: RF yasağı.') for v in svg]
if args.compact_speaker:
 svg=[v.replace('Direnç/RF + DTR + J1 + eSIM adayı','Küçük hoparlör + önceki adaylar').replace('Montaj kutuları alan açığı:', 'Montaj kutuları alan açığı:') for v in svg]
 svg=[v.replace('Bu kutu modeli fiziksel imkânsızlık kanıtı değildir. Aktif elektrik PCB’si değiştirilmedi.','Hoparlörün 2 cm³ ölçüm hacmi ayrılmadı; alan kutuları akustik uyumu kanıtlamaz.') for v in svg]
if args.ov3660_outline:
 svg=[v.replace('Küçük hoparlör + önceki adaylar','OV3660 kablo şekli + önceki adaylar').replace('Hoparlörün 2 cm³ ölçüm hacmi ayrılmadı; alan kutuları akustik uyumu kanıtlamaz.','OV3660: mevcut 1,3 V besleme ve firmware uyumsuz. Mekanik aday incelemesidir.') for v in svg]
if args.assembly_clearance:
 svg=[v.replace('OV3660 kablo şekli + önceki adaylar','Delik boşlukları + iki yükseklik kuralı').replace('Kırmızı: RF yasağı.','Kırmızı: RF/delik karşı yüz rezervleri.').replace('OV3660: mevcut 1,3 V besleme ve firmware uyumsuz. Mekanik aday incelemesidir.','U202/U501 üst yüzde; diğer yükseklikler ve tam montaj henüz doğrulanmadı.') for v in svg]
if args.switch_clearance:
 svg=[v.replace('Delik boşlukları + iki yükseklik kuralı','Delik boşlukları + beş yükseklik kuralı').replace('U202/U501 üst yüzde; diğer yükseklikler ve tam montaj henüz doğrulanmadı.','Üç düğme ve iki entegre üst yüzde; basıcılar, diğer yükseklikler ve tam montaj açık.') for v in svg]
if args.motor_egress:
 svg=[v.replace('Delik boşlukları + beş yükseklik kuralı','Düğmeler + motor bağlantı bölgeleri').replace('Üç düğme ve iki entegre üst yüzde; basıcılar, diğer yükseklikler ve tam montaj açık.','M501/M502 sol/sağ kenarlarda; kablo yolu ve tutucular henüz tamamlanmadı.') for v in svg]
if args.passive_repack or args.passive_pool:
 svg=[v.replace('Düğmeler + motor bağlantı bölgeleri','193 pasif parçayı birlikte yerleştirme').replace('M501/M502 sol/sağ kenarlarda; kablo yolu ve tutucular henüz tamamlanmadı.','Boyutlar ve boşluklar korundu; bypass yakınlığı ve tam devre yerleşimi henüz çözülmedi.') for v in svg]
if args.camera_bypass:
 svg=[v.replace('193 pasif parçayı birlikte yerleştirme','Kamera: dört çevirici + sekiz bypass').replace('Boyutlar ve boşluklar korundu; bypass yakınlığı ve tam devre yerleşimi henüz çözülmedi.','Sekiz bypass pedi çeviriciye ≤1,2 mm; yollar, diğer bypass ve tam yerleşim henüz çözülmedi.') for v in svg]
if args.camera_power_groups:
 svg=[v.replace('Kamera: dört çevirici + sekiz bypass','Kamera: sekiz entegre + 16 kondansatör').replace('Sekiz bypass pedi çeviriciye ≤1,2 mm; yollar, diğer bypass ve tam yerleşim henüz çözülmedi.','16 besleme/kondansatör çifti yakın yerleşti; toprak dönüşü, FFC ve tam devre henüz çözülmedi.') for v in svg]
if args.modem_tolerance:
 svg=[v.replace('Kamera: sekiz entegre + 16 kondansatör','Modem toleransı + 16 kamera çifti').replace('Yükseklik, FPC, montaj, bypass yakınlığı, RF ve güzergâh çözümü doğrulanmadı.','Diğer bypasslar, tüm yükseklikler, FPC, RF ve bağlantı yolları henüz çözülmedi.') for v in svg]
if args.ldo_caps:
 svg=[v.replace('Modem toleransı + 16 kamera çifti','Üç küçük LDO çıkışı + 16 kamera çifti').replace('Diğer bypasslar, tüm yükseklikler, FPC, RF ve bağlantı yolları henüz çözülmedi.','0402 adayların etkin kapasitesi/ESR, tüm yükseklikler ve tam devre henüz doğrulanmadı.') for v in svg]
if args.lte_bypass:
 svg=[v.replace('Üç küçük LDO çıkışı + 16 kamera çifti','LTE: altı yakın kondansatör + kamera').replace('16 besleme/kondansatör çifti yakın yerleşti; toprak dönüşü, FFC ve tam devre henüz çözülmedi.','LTE: alt yüzde altı kondansatör; işlemci taşındı. Via ve akım döngüleri henüz çözülmedi.') for v in svg]
if args.power_groups:
 svg=[v.replace('LTE: altı yakın kondansatör + kamera','Dört güç grubu + LTE + kamera').replace('LTE: alt yüzde altı kondansatör; işlemci taşındı. Via ve akım döngüleri henüz çözülmedi.','29 güç parçası: 30 yakınlık koşulu; C1 karşı yüzde. Yollar ve tam devre henüz çözülmedi.') for v in svg]
if d.get('functional_proximity'):
 svg=[v.replace('Dört güç grubu + LTE + kamera','Güç + kamera + kristal/GNSS').replace('29 güç parçası: 30 yakınlık koşulu; C1 karşı yüzde. Yollar ve tam devre henüz çözülmedi.','Önceki güç koşulları + 7 yeni kristal/GNSS çifti. Yollar ve tam devre hâlâ eksik.') for v in svg]
 if len(d['functional_proximity']['pairs'])>7:
  count=len(d['functional_proximity']['pairs'])
  svg=[v.replace('Güç + kamera + kristal/GNSS','Güç + kamera + saat/GNSS + MCU besleme').replace('Önceki güç koşulları + 7 yeni kristal/GNSS çifti.',f'Önceki güç koşulları + {count} saat/GNSS/MCU pin çifti.') for v in svg]
(out/'preview.svg').write_text('\n'.join(svg))
print(out/'preview.svg')
