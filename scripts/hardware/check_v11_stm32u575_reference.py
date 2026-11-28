#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Independent native geometry/net audit and default-rule negative probe."""
from pathlib import Path
import csv,hashlib,json,math,shutil,subprocess,xml.etree.ElementTree as E
import pcbnew as p

R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/stm32u575-io-domain';F=O/'native-reference'
read=lambda f:json.loads(f.read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
d=read(O/'pin-domain-check.json');n=read(O/'native-reference-check.json');name='rehber-v11-u575-pin-reference';path=F/(name+'.kicad_pcb')
before={str(z.relative_to(R)):sha(z) for z in F.rglob('*') if z.is_file()}
assert n['ERC_errors']==23 and n['ERC_warnings']==46 and n['DRC']==0 and n['unconnected']==14
options=[]
for side in ['F','B']:
 for rot in range(4):
  b=p.LoadBoard(str(path));c=next(iter(b.GetFootprints()));origin=c.GetPosition()
  if side=='B':c.Flip(origin,False)
  c.Rotate(origin,p.EDA_ANGLE(rot*90,p.DEGREES_T));actual={a.GetNumber():a for a in c.Pads() if a.GetNumber()}
  assert len(actual)==90 and set(actual)==set(d['balls'])
  copper_layer=p.F_Cu if side=='F' else p.B_Cu
  unnamed=[a for a in c.Pads() if not a.GetNumber()]
  mask_layer=p.F_Mask if side=='F' else p.B_Mask;paste_layer=p.F_Paste if side=='F' else p.B_Paste
  assert len(unnamed)==180
  for layer,size in [(mask_layer,.290),(paste_layer,.250)]:
   lands=[a for a in unnamed if list(a.GetLayerSet().Seq())==[layer]]
   assert len(lands)==90
   assert {tuple(a.GetPosition()) for a in lands}=={tuple(a.GetPosition()) for a in actual.values()}
   assert all(tuple(a.GetSize())==(p.FromMM(size),p.FromMM(size)) for a in lands)
  for ball,a in actual.items():
   q=d['balls'][ball];x=round(q['x_mm']*1e6);y=round(q['y_mm']*1e6)
   if side=='B':x=-x
   for _ in range(rot):x,y=y,-x
   assert abs(a.GetPosition().x-origin.x-x)<=1 and abs(a.GetPosition().y-origin.y-y)<=1,(side,rot,ball)
   assert a.GetNetname()==(d['pin_nets'][ball] or '') and a.GetShape()==p.PAD_SHAPE_CIRCLE
   assert tuple(a.GetSize())==(225000,225000) and list(a.GetLayerSet().Seq())==[copper_layer]
  court=[s.GetBoundingBox() for s in c.GraphicalItems() if s.GetLayer()==(p.F_CrtYd if side=='F' else p.B_CrtYd)]
  assert len(court)==1
  court= court[0]; w=(court.GetWidth()+4000)/1e6;h=(court.GetHeight()+4000)/1e6
  options.append(dict(side=side,rotation_degrees=rot*90,numbered_pad_geometry_checks=90,mask_shape_checks=90,paste_shape_checks=90,
   courtyard_with_stroke_and_2um_external_guard_mm=[w,h],reserve_area_mm2=w*h))

# Re-run native DRC with manufacturer pitch/land exception removed. It must
# expose the real conflict with the old product's0.2mm interpad rule.
P=O/'negative-probes';P.mkdir(exist_ok=True);probe=P/'default-clearance.kicad_pcb'
probe.write_bytes(path.read_bytes());probe.with_suffix('.kicad_pro').write_bytes(path.with_suffix('.kicad_pro').read_bytes());probe.with_suffix('.kicad_dru').write_text('(version 1)\n')
(P/'fp-lib-table').write_text((F/'fp-lib-table').read_text().replace('${KIPRJMOD}/RehberU575.pretty','${KIPRJMOD}/../native-reference/RehberU575.pretty'))
r=subprocess.run(['kicad-cli','pcb','drc','--format','json','-o',str(P/'default-clearance-drc.json'),str(probe)],capture_output=True,text=True);assert r.returncode==0,r.stderr
dr=read(P/'default-clearance-drc.json');viol=dr['violations'];assert viol and all(v['type']=='clearance' for v in viol)
assert all('0.2000' in v['description'] for v in viol)

with (O/'pin-allocation.csv').open('w',newline='') as file:
 writer=csv.writer(file);writer.writerow(['net','ball','GPIO','peripheral','AF','voltage_domain','direction','required_follow_up'])
 for a in d['allocations']:writer.writerow([a['net'],a['ball'],a['pin'],a.get('function','GPIO'),a.get('AF',''),a['domain'],a['direction'],a['note']])

# Preview is plotted from reloaded native copper, not imagined package geometry.
b=p.LoadBoard(str(path));chip=next(iter(b.GetFootprints()));roles={a['ball']:a for a in d['allocations']}
palette={'camera':'#137ca8','io3':'#bd6006','radio':'#7154b3','other':'#64748b','power':'#dc2626','NC':'#d1d5db'}
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="760" viewBox="0 0 10.8 7.6">',
 '<rect width="10.8" height="7.6" fill="white"/>',
 '<text x=".35" y=".5" font-family="sans-serif" font-size=".22">STM32U575 / WLCSP90 — koşullu pin planı</text>',
 '<text x=".35" y=".8" font-family="sans-serif" font-size=".14">90 bacak / 46 işlev pini / gerçek KiCad bakır geometrisi, üst görünüş</text>',
 '<rect x=".9" y="1.45" width="4.2" height="3.95" rx=".07" fill="#f8fafc" stroke="#334155" stroke-width=".018"/>']
for a in chip.Pads():
 if not a.GetNumber():continue
 ball=a.GetNumber();role=roles.get(ball);net=a.GetNetname()
 key='camera' if net.startswith('CAM_') else 'io3' if role and role['domain']=='HOST_IO2_3V3' else 'radio' if net in ['HOST_TX','HOST_RX','HOST_CTS','HOST_RTS'] else 'other' if role else 'power' if net else 'NC'
 x=(a.GetPosition().x-chip.GetPosition().x)/1e6+3;y=(a.GetPosition().y-chip.GetPosition().y)/1e6+3.425
 svg.append(f'<circle cx="{x:.6f}" cy="{y:.6f}" r=".1125" fill="{palette[key]}"/><text x="{x:.6f}" y="{y+.032:.6f}" text-anchor="middle" fill="white" font-family="sans-serif" font-size=".076">{ball}</text>')
svg.append('<text x=".92" y="1.34" font-family="sans-serif" font-size=".12">A1 → sol üst; satırlar tek/çift sütunda şaşırtmalı</text>')
for i,(key,label) in enumerate([('camera','Kamera ve SCCB / 1,8 V'),('io3','Ses, güç I²C, IOX reset / 3,3 V'),('radio','Modem UART / 1,8 V, çeviriciler korunur'),('other','Diğer arayüz / gerilim koşulları açık'),('power','Besleme ve toprak'),('NC','Ayrılmamış / NC')]):
 y=1.65+i*.45;svg.append(f'<circle cx="5.65" cy="{y}" r=".075" fill="{palette[key]}"/><text x="5.85" y="{y+.045}" font-family="sans-serif" font-size=".133">{label}</text>')
svg.extend(['<text x="5.58" y="4.75" font-family="sans-serif" font-size=".14">Gövde: nominal 4,20 × 3,95 mm</text>',
 '<text x="5.58" y="5.03" font-family="sans-serif" font-size=".14">Azami paket yüksekliği: 0,59 mm</text>',
 '<text x=".35" y="6.05" font-family="sans-serif" font-size=".145">Bu dosya bir işlemci referansıdır. Bypass, saat, reset, güç kaynağı ve çevre devreleri eksiktir.</text>',
 '<text x=".35" y="6.35" font-family="sans-serif" font-size=".145">Gerçek ERC: 23 sürülmeyen giriş + 46 açık arayüz etiketi. Tam devre uygunluğu değildir.</text>',
 '<text x=".35" y="6.65" font-family="sans-serif" font-size=".145">47 × 41 × 9,85 mm / kordon-toka dâhil en fazla 60 g / pil ömrü henüz doğrulanmadı.</text>',
 '<text x=".35" y="6.95" font-family="sans-serif" font-size=".145">Üretim onayı, 1,8 V geçişi, kamera kapalıyken geri besleme ve ARM yazılımı açık.</text>','</svg>'])
(O/'pin-overview.svg').write_text('\n'.join(svg)+'\n')
import cairosvg
cairosvg.svg2png(url=str(O/'pin-overview.svg'),write_to=str(O/'pin-overview.png'))
old_model=read(R/'hardware/v10/research/nrf9151-joint-layout/dtq-group-problem.json');oldchip=next(e for e in old_model['entries'] if e['ref']=='U201')['options'][0]
oldarea=oldchip['w']*oldchip['h']/1e6;newarea=options[0]['reserve_area_mm2']
record=dict(status='EIGHT_NATIVE_STAGGERED_OPTIONS_AND_DEFAULT_RULE_NEGATIVE_PROBE_PASS',options=options,
 numbered_pad_checks=720,mask_checks=720,paste_checks=720,physical_parts=1,DRC=0,unconnected=14,
 expected_ERC_errors=23,expected_ERC_warnings=46,default_product_rule_negative_probe_violations=len(viol),
 prior_host_footprint_reserve_mm2=oldarea,new_isolated_host_footprint_reserve_mm2=newarea,
 conditional_host_only_reserve_difference_mm2=oldarea-newarea,
 conditional_camera_group_bbox_reserves_mm2=sum(g['old_model_bbox_area_mm2'] for g in d['camera_translator_and_SCCB_inventory']),
 camera_translation_parts_potentially_removed=15,camera_power_regulators_retained=True,
 scope='Only footprint-only/local bbox differences. New regulator/bypass/clock/reset/buffers/HDI escape not included; no whole-board free-area, mass or runtime gain credited.',
 full_fit_proven=False,full_circuit_ERC=False,assembly_qualified=False,firmware_ported=False,goal_complete=False,
 source_sha256={str(z.relative_to(R)):sha(z) for z in [Path(__file__),path,path.with_suffix('.kicad_pro'),path.with_suffix('.kicad_dru'),O/'pin-domain-check.json',O/'native-reference-check.json',R/'hardware/v10/research/nrf9151-joint-layout/dtq-group-problem.json']})
for rel,h in before.items():assert sha(R/rel)==h,rel
(O/'native-options-check.json').write_text(json.dumps(record,indent=2)+'\n')
print(f'8options x90 copper/mask/paste PASS; removed-rule probe {len(viol)} real0.2mm violations; host-only conditional reserve {oldarea-newarea:.6f}mm2. Full fit unproven.')
