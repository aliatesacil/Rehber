import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Actual inner-layer copper plus an overlay of the new local VDD11/GND routing."""
from pathlib import Path
import json,re,subprocess,sys,base64,html
import pcbnew as p
from power_host_native_utils import sha
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/core-power-routing';H=O/'host';P=O/'preview';assert not(O/'review-manifest.json').exists();P.mkdir(exist_ok=True);target=H/'rehber-v49-core-power.kicad_pcb';n=json.loads((O/'native-check.json').read_text());r=json.loads((O/'routing-check.json').read_text());assert n['new_copper_all_track_DRC']==0;b=p.LoadBoard(str(target));ids=set(r['new_copper_UUIDs']);xy=lambda v:(p.ToMM(v.x),p.ToMM(v.y));views=[];inputs=[Path(__file__),target,O/'native-check.json',O/'routing-check.json']
for name,l in[('In1.Cu',p.In1_Cu),('In2.Cu',p.In2_Cu)]:
 f=P/(name+'.svg');q=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli','pcb','export','svg','--layers',name+',Edge.Cuts','--exclude-drawing-sheet','--mode-single','-o',str(f),str(target)],capture_output=True,text=True);assert q.returncode==0;raw=re.sub(r'width="297[^"\n]+" height="210[^"\n]+" viewBox="[^"]+"','width="740" height="600" viewBox="133 117 9.5 7.7"',f.read_text(),count=1);end=re.search(r'<svg\b[^>]*>',raw,re.S).end();raw=raw[:end]+'<g opacity=".22">'+raw[end:];over=['</g>']
 for t in b.GetTracks():
  if t.m_Uuid.AsString()not in ids or not t.IsOnLayer(l):continue
  col='#5839a1'if t.GetNetname()=='MCU_VDD11'else'#b46a12'
  if isinstance(t,p.PCB_VIA):
   x,y=xy(t.GetPosition());over.append(f'<circle cx="{x}" cy="{y}" r="{p.ToMM(t.GetWidth(l))/2}" fill="{col}"/><circle cx="{x}" cy="{y}" r="{p.ToMM(t.GetDrillValue())/2}" fill="white"/>')
  else:
   x,y=xy(t.GetStart());X,Y=xy(t.GetEnd());over.append(f'<path d="M{x},{y}L{X},{Y}" fill="none" stroke="{col}" stroke-width="{p.ToMM(t.GetWidth())}" stroke-linecap="round"/>')
 # Projection labels only; parts are on the outer faces, not the inner layers.
 for ref in['U201','C1111','C1112','C1113','C1114']:
  fp=next(f for f in b.GetFootprints()if f.GetReference()==ref);x,y=xy(fp.GetPosition());over.append(f'<rect x="{x-.42}" y="{y-.27}" width=".84" height=".25" fill="white" fill-opacity=".92"/><text x="{x}" y="{y-.07}" text-anchor="middle" font-family="DejaVu Sans,sans-serif" font-size=".20" fill="#173b4d">{ref}</text>')
 raw=raw.replace('</svg>','\n'.join(over)+'</svg>');crop=P/(name+'-crop.svg');crop.write_text(raw);subprocess.run([sys.executable,'-c','import cairosvg,sys;cairosvg.svg2png(url=sys.argv[1],write_to=sys.argv[2])',str(crop),str(crop.with_suffix('.png'))],check=True);views.append(crop);inputs.append(crop)
s=['<svg xmlns="http://www.w3.org/2000/svg" width="1580" height="1110"><rect width="1580" height="1110" fill="white"/><g font-family="DejaVu Sans,sans-serif" fill="#173b4d">']
def txt(x,y,t,size=21,col='#173b4d'):s.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{col}">{html.escape(t)}</text>')
txt(30,42,'VDD11 ve dört kapasitörün toprak dönüşleri — KiCad v49',29);txt(30,81,'Yerel bağlantı adayı: MCU’nun 3,3 V beslemesi, diğer GND uçları ve sinyal yolları henüz tamamlanmadı.',21)
for i,f in enumerate(views):
 x=30+i*775;txt(x,128,['In1.Cu — üst yüzdeki kapasitörlere geçiş','In2.Cu — alt yüzdeki MCU uçlarına geçiş'][i],20);s.append(f'<rect x="{x}" y="145" width="750" height="610" fill="#fbfcfd" stroke="#d3dde0"/>');enc=base64.b64encode(f.with_suffix('.png').read_bytes()).decode();s.append(f'<image x="{x+5}" y="150" width="740" height="600" href="data:image/png;base64,{enc}"/>')
txt(30,794,'Mor: yeni VDD11 · Turuncu: yeni GND · soluk: önceki bakır. Bileşen adları izdüşüm etiketleridir.',19);txt(30,829,'GND bağlantısı kırpılan görünümün üstünde RF toprağına devam eder. Üç gömülü via iç katmanları bağlar.',19)
txt(30,876,'Yeni 21 iz / 12 via: ayrıntılı DRC 0 · besleme ve yanlış-katman toprak hata denemeleri yakalandı',21,'#21653f');txt(30,916,'A17 → yakın 2,2 µF: 2,70 mm · K2 → yakın 2,2 µF: 3,33 mm (iz merkezi; via yüksekliği hariç)',20);txt(30,956,'512 eski bakır öğesi korundu. Bütün ana kart: 334 DRC / 705 ratsnest; şema eşleşmesi 0.',20)
txt(30,1000,'Gerçek HDI üretim stack’i, etkin kapasite / ESR, besleme kararlılığı ve fiziksel testler henüz doğrulanmadı.',19,'#a24b24');txt(30,1040,'47 × 41 × 9,85 mm / ≤60 g hedefi sürüyor. Tam sığma, sıkışma güvenliği, ömür, pil ve gerçek işlevler açık.',19,'#a24b24');s.append('</g></svg>');f=P/'core-power-routing.svg';f.write_text('\n'.join(s)+'\n');subprocess.run([sys.executable,'-c','import cairosvg,sys;cairosvg.svg2png(url=sys.argv[1],write_to=sys.argv[2])',str(f),str(f.with_suffix('.png'))],check=True);(O/'render-check.json').write_text(json.dumps({'status':'ACTUAL_NATIVE_INNER_LAYERS_NEW_VDD11_GND_OVERLAY_NOT_FULL_HOST_APPROVAL','source_sha256':{str(f.relative_to(R)):sha(f)for f in inputs},'artifacts':{str(q.relative_to(R)):sha(q)for q in[f,f.with_suffix('.png')]},'physical_test':False,'goal_complete':False},indent=2)+'\n');print(f.with_suffix('.png'))
