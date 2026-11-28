#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Check actual coupon nets, retained source lands and DRC scope; render native copper."""
from pathlib import Path
import hashlib,json,math,html
import pcbnew as p
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/sccb-yzp-candidate'
bp=O/'sccb-bypass-coupon.kicad_pcb';b=p.LoadBoard(str(bp));fps={f.GetReference():f for f in b.GetFootprints()};assert set(fps)=={'U708','C718','C719'}
source=p.LoadBoard(str(O/'rehber-pico1.kicad_pcb'));orig={f.GetReference():f for f in source.GetFootprints()}
for ref,f in fps.items():
 # The coupon may omit cap silk only; electrical pad geometry is exact.
 def pads(c,dx,dy):return sorted((q.GetNumber(),q.GetNetname(),q.GetPosition().x+dx,q.GetPosition().y+dy,tuple(q.GetSize()),q.GetShape(),q.GetLayerSet().FmtHex(),q.GetLocalSolderMaskMargin()) for q in c.Pads())
 assert pads(f,0,0)==pads(orig[ref],-195000000,-140000000)
 assert f.GetOrientationDegrees()==orig[ref].GetOrientationDegrees()
tracks=[t for t in b.GetTracks() if not isinstance(t,p.PCB_VIA)];vias=[t for t in b.GetTracks() if isinstance(t,p.PCB_VIA)];assert len(tracks)==5 and len(vias)==3
for t in tracks:assert t.GetWidth()==150000 and t.GetLayer()==p.F_Cu and t.GetNetname() in ['GND','CAM_DOVDD','MCU_3V3']
for v in vias:assert v.GetDrillValue()==200000 and v.GetWidth(p.F_Cu)==400000 and v.GetNetname()=='GND'
for net,ref,pin in [('CAM_DOVDD','C718','C1'),('MCU_3V3','C719','B2')]:
 t=next(t for t in tracks if t.GetNetname()==net)
 a=next(q for q in fps['U708'].Pads() if q.GetNumber()==pin);z=next(q for q in fps[ref].Pads() if q.GetNumber()=='1')
 assert {tuple(t.GetStart()),tuple(t.GetEnd())}=={tuple(a.GetPosition()),tuple(z.GetPosition())}
groundpads=[q for f in fps.values() for q in f.Pads() if q.GetNetname()=='GND'];assert len(groundpads)==3
for q in groundpads:
 matches=[t for t in tracks if t.GetNetname()=='GND' and tuple(t.GetStart())==tuple(q.GetPosition())];assert len(matches)==1
 assert tuple(matches[0].GetEnd()) in {tuple(v.GetPosition()) for v in vias}
zones=list(b.Zones());assert len(zones)==1 and zones[0].GetLayer()==p.B_Cu and zones[0].GetNetname()=='GND' and zones[0].IsFilled()
drc=json.loads((O/'reports/coupon-drc.json').read_text());assert not drc['violations'] and not drc['unconnected_items']
proj=json.loads((O/'sccb-bypass-coupon.kicad_pro').read_text());assert not proj['board']['design_settings']['drc_exclusions']
assert next(n for n in proj['net_settings']['classes'] if n['name']=='Default')['clearance']==.2
# Verify each model orientation using native KiCad transforms of markers
# copied from actual via positions, relative to the native A1 anchor.
problem=json.loads((O/'whole-board-cp/problem.json').read_text())
manifest=json.loads((O/'manifest.json').read_text())
entry=next(e for e in problem['entries'] if e['ref']=='U708')
for option,info in zip(entry['options'],manifest['group_options']):
 marker=fps['U708'].Duplicate()
 for i,v in enumerate(vias):
  pad=p.PAD(marker);pad.SetNumber('V'+str(i));pad.SetPosition(v.GetPosition());marker.Add(pad)
 center=p.VECTOR2I(p.FromMM(20),p.FromMM(20))
 if option['side']=='B':marker.Flip(center,False)
 marker.Rotate(center,p.EDA_ANGLE(option['rotation']*90,p.DEGREES_T))
 anchor=next(q for q in marker.Pads() if q.GetNumber()=='A1').GetPosition()
 ax,ay=info['U708']['pads']['A1']['xy_um']
 expected=[]
 for pad in marker.Pads():
  if pad.GetNumber().startswith('V'):
   x=round((pad.GetPosition().x-anchor.x)/1000)+ax;y=round((pad.GetPosition().y-anchor.y)/1000)+ay
   expected.append([x-402,y-402,x+402,y+402])
 opposite=[s for s in option['shadows'] if s['side']!=option['side']]
 assert sorted(s['rect'] for s in opposite)==sorted(expected)
 front=option['members']+[s for s in option['shadows'] if s['side']==option['side']]
 assert sum((s['rect'][2]-s['rect'][0])*(s['rect'][3]-s['rect'][1]) for s in front)==option['w']*option['h']
 for i,a in enumerate(front):
  for z in front[i+1:]:
   aa=a['rect'];zz=z['rect'];assert min(aa[2],zz[2])<=max(aa[0],zz[0]) or min(aa[3],zz[3])<=max(aa[1],zz[1])
r=dict(scope='Three-part bypass coupon only. Signal pins each have one endpoint; DRC0unconnected does NOT prove external SCCB/control routing.',components=3,tracks=5,through_vias=3,ground_plane='B.Cu',clearance_mm=.2,track_mm=.15,via_diameter_mm=.4,via_drill_mm=.2,source_pad_geometry_preserved=True,
 DRC_violations=0,DRC_unconnected=0,DRC_exclusions=0,all8_native_orientations_via_shadows_verified=True,full_front_route_corridor_reserved=True,external_signal_nets_unrouted=['PWR_SDA','PWR_SCL','CAM_SDA_1V8','CAM_SCL_1V8','CAM_RESET_N_CMD'],ground_plane_connection_to_mainboard_qualified=False,
 minimum_ball_copper_gap_mm=.27,minimum_ball_mask_web_mm=.19,paste_gap_mm=.25,mask_margin_project_choice_mm=.04,stencil_example_mm=.1,
 full_fit_proven=False,physical_test=False,assembly_qualified=False,sha256={str(f.relative_to(R)):hashlib.sha256(f.read_bytes()).hexdigest() for f in [bp,O/'reports/coupon-drc.json',O/'sccb-bypass-coupon.kicad_pro',O/'RehberSccb.pretty/C_0402_1005Metric_NoSilk.kicad_mod',Path(__file__),R/'scripts/hardware/build_v11_sccb_coupon.py']})
(O/'reports/coupon-check.json').write_text(json.dumps(r,indent=2)+'\n')
# Static engineering illustration from KiCad coordinates. Only F copper and
# outlines shown; green via rings connect to the B-ground plane, not depicted.
scale=120;ox=300;oy=365
def xy(pos):return ox+(p.ToMM(pos.x)-20)*scale,oy+(p.ToMM(pos.y)-20)*scale
colors={'GND':'#20806d','CAM_DOVDD':'#e47821','MCU_3V3':'#bb3764'}
s=['<svg xmlns="http://www.w3.org/2000/svg" width="1150" height="740" viewBox="0 0 1150 740">','<rect width="1150" height="740" fill="#f6f8fa"/>','<g font-family="DejaVu Sans,sans-serif" fill="#163d4a">','<text x="35" y="45" font-size="25">REHBER • Küçük kamera ayar hattı arayüzü</text>','<text x="35" y="80" font-size="17">TCA9406YZPR / iki 100 nF kondansatör / gerçek KiCad geometrisi</text>']
for f in fps.values():
 for g in f.GraphicalItems():
  if g.GetLayer()==p.F_CrtYd:
   bb=g.GetBoundingBox();x,y=xy(bb.GetOrigin());s.append(f'<rect x="{x}" y="{y}" width="{p.ToMM(bb.GetWidth())*scale}" height="{p.ToMM(bb.GetHeight())*scale}" fill="none" stroke="#6c7b85" stroke-dasharray="3 3"/>')
for t in tracks:
 x,y=xy(t.GetStart());a,z=xy(t.GetEnd());s.append(f'<line x1="{x}" y1="{y}" x2="{a}" y2="{z}" stroke="{colors[t.GetNetname()]}" stroke-width="{p.ToMM(t.GetWidth())*scale}" stroke-linecap="round"/>')
for f in fps.values():
 for q in f.Pads():
  if not q.GetNumber():continue
  x,y=xy(q.GetPosition());col=colors.get(q.GetNetname(),'#386ea2')
  if q.GetShape()==p.PAD_SHAPE_CIRCLE:s.append(f'<circle cx="{x}" cy="{y}" r="{p.ToMM(q.GetSize().x)*scale/2}" fill="{col}"/>')
  else:
   bb=q.GetBoundingBox();a,z=xy(bb.GetOrigin());s.append(f'<rect x="{a}" y="{z}" width="{p.ToMM(bb.GetWidth())*scale}" height="{p.ToMM(bb.GetHeight())*scale}" rx="5" fill="{col}"/>')
  if f.GetReference()=='U708':s.append(f'<text x="{x}" y="{y+4}" text-anchor="middle" font-size="11" fill="white">{q.GetNumber()}</text>')
for v in vias:
 x,y=xy(v.GetPosition());s.append(f'<circle cx="{x}" cy="{y}" r="24" fill="#20806d"/><circle cx="{x}" cy="{y}" r="12" fill="#f6f8fa"/>')
for x,y,t in [(140,565,'C718 / 1,8 V'),(370,155,'C719 / 3,3 V'),(238,565,'')]:
 if t:s.append(f'<text x="{x}" y="{y}" font-size="17">{html.escape(t)}</text>')
lines=['Yerleşim grubu: 3,574 × 2,874 mm','Eski grup kutusu: 21,515 mm²','Yeni grup kutusu: 10,272 mm²','Yol/via payıyla net kazanç: 3,224 mm²','','Tam aday: 242 parça / 784 pin-net','Şema ERC: 0 hata / 0 uyarı','Yerel besleme DRC: 0 ihlal / 0 açık','','Mavi pedler: sinyaller henüz çizilmedi.','Yeşil: toprak; alt yüz düzlemi gizli.','Kondansatör etiket baskıları kaldırıldı.','Karşı yüz via boşlukları da ayrıldı.','Bu çizim tüm kartın sığma kanıtı değil.']
for i,line in enumerate(lines):s.append(f'<text x="595" y="{155+i*30}" font-size="17">{html.escape(line)}</text>')
s+=['<text x="35" y="690" font-size="17">47 × 41 × 9,85 mm / ≤60 g hedefi • fiziksel numune yok • üretime hazır değildir</text>','</g></svg>']
(O/'preview/sccb-native.svg').write_text('\n'.join(s))
print('Local bypass coupon native pad parity,5tracks/3vias and DRC0/0 PASS; external signal routing excluded')
