import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Before/after native readback, keeping failed case-height acceptance visible."""
from pathlib import Path
import os,json,hashlib,html,subprocess
for k in ['CONFIG','CACHE','DATA']:os.environ.setdefault('XDG_'+k+'_HOME','/tmp/render-esim-clear-'+k.lower())
os.environ.setdefault('KICAD9_SYMBOL_DIR','/tmp/rehber-build-tools/kicad/usr/share/kicad/symbols')
import pcbnew as p,cairosvg
from shapely.geometry import shape,box
R=Path(__file__).resolve().parents[2];S=R/'hardware/v10/research/main-camera-reservation';O=R/'hardware/v10/research/esim-camera-clearance';assert not(O/'review-manifest.json').exists();out=O/'preview';out.mkdir(exist_ok=True);sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();spec=json.loads((O/'build-check.json').read_text());check=json.loads((O/'native-check.json').read_text());height=json.loads((O/'height-check.json').read_text());floor=json.loads((O/'floor-audit.json').read_text());audit=json.loads((O/'connectivity-audit.json').read_text());zone=shape(json.loads((S/'build-check.json').read_text())['native_reservation_XY_mm']);old=S/'rehber-v39-camera-motion-reservation.kicad_pcb';new=O/'rehber-v40-esim-clearance.kicad_pcb';A=p.LoadBoard(str(old));B=p.LoadBoard(str(new));moved=set(check['moved_refs'])
assert floor['case_overlap_total_mm3']>0 and not height['all6_native_queries_empty'];assert height['all15_continuous_box_sweep_overlaps_empty'];assert not audit['comparison']['old_common_pad_component_splits']and not audit['comparison']['old_common_pad_component_merges']
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1240" height="950" viewBox="0 0 1240 950"><rect width="1240" height="950" fill="white"/><g font-family="DejaVu Sans,sans-serif" fill="#17364d">']
def text(x,y,t,size=17,color='#17364d'):svg.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}">{html.escape(t)}</text>')
text(28,35,'eSIM çevresinde 15 parça taşındı; kasa yüksekliği nedeniyle aday kabul edilmedi',24)
text(28,65,'Paket ve elektrik şeması korunuyor. Native pad/yerleşim kontrolü geçer; kasa rezervi hâlâ çakışır.',17)
for board,ox,title in [(A,35,'Önce: v39'),(B,655,'Sonra: v40 adayı')]:
 text(ox,108,title,21);scale=20;tx=lambda x:ox+(x-23)*scale;ty=lambda y:140+(y-2)*scale
 svg.append(f'<defs><clipPath id="clip{ox}"><rect x="{ox}" y="140" width="530" height="540"/></clipPath></defs><g clip-path="url(#clip{ox})">')
 main=shape(json.loads((S/'build-check.json').read_text())['native_main_outline_XY_mm']).intersection(box(23,2,46,29));points=' '.join(f'{tx(x):.4f},{ty(y):.4f}'for x,y in main.exterior.coords);svg.append(f'<polygon points="{points}" fill="#e9f0ec" stroke="#527968"/>')
 q=zone.intersection(box(23,2,46,29))
 if not q.is_empty:
  for piece in getattr(q,'geoms',[q]):
   if not hasattr(piece,'exterior'):continue
   pts=' '.join(f'{tx(x):.4f},{ty(y):.4f}'for x,y in piece.exterior.coords);svg.append(f'<polygon points="{pts}" fill="#f8c3b4" stroke="#c45637"/>')
 for f in sorted(board.GetFootprints(),key=lambda f:f.GetReference()):
  if f.GetLayer()!=p.B_Cu:continue
  gs=[g.GetBoundingBox()for g in f.GraphicalItems()if g.GetLayer()==p.B_CrtYd]
  if not gs:continue
  x=min(p.ToMM(g.GetLeft())-100 for g in gs);y=min(p.ToMM(g.GetTop())-100 for g in gs);X=max(p.ToMM(g.GetRight())-100 for g in gs);Y=max(p.ToMM(g.GetBottom())-100 for g in gs)
  fill='#efb05b'if f.GetReference()=='U910'else'#9dc7df'if f.GetReference()in moved else'#dae0e4';stroke='#7f4d0b'if f.GetReference()=='U910'else'#245c7d'if f.GetReference()in moved else'#aab6bf'
  svg.append(f'<rect x="{tx(x):.4f}" y="{ty(y):.4f}" width="{(X-x)*scale:.4f}" height="{(Y-y)*scale:.4f}" fill="{fill}" stroke="{stroke}" stroke-width="1"/>')
  if f.GetReference()in moved or f.GetReference()=='U901':
   cx=tx((x+X)/2);cy=ty((y+Y)/2);turn=f' transform="rotate(-90 {cx:.4f} {cy:.4f})"'if X-x<1.3 and Y-y>1.3 else'';svg.append(f'<text x="{cx:.4f}" y="{cy+3:.4f}" text-anchor="middle" font-size="10"{turn}>{f.GetReference()}</text>')
 svg.append('</g>')
text(35,704,'Üstten koordinat izdüşümü: mavi taşınan parçalar, turuncu eSIM, kırmızı hareket rezervi.',16)
text(35,731,'R107/R111 de taşındı; yakın plan dışındalar. Dört parça kart dışındaki park konumundan içeri alındı.',15)
text(35,770,'Native sonuç: seçilen 15 parça/pad için DRC 0 · toplam DRC 354 → 348 · 729 çizilmemiş bağlantı.',16)
text(35,802,'1466 ortak pad kimliğinin CAD bağlantı gruplarında ayrılma/birleşme yok; 794 bakır öğesi korundu.',16)
text(35,842,f'KABUL EDİLMEDİ: kasa tabanıyla {floor["case_overlap_total_mm3"]:.6f} mm³ rezerv çakışması',21,'#b42c20')
text(35,875,'eSIM bölgesinde proje yüksekliği bütçesi 0,86 mm; yayımlanan paket üst sınırı + proje lehim payı 1,05 mm.',15)
text(35,906,'Taban kesilmedi. Kuvvet/ömür, gerçek montaj, 47 × 41 × 9,85 mm, 60 g ve pil süresi hâlâ doğrulanmadı.',15)
svg.append('</g></svg>');file=out/'esim-before-after.svg';file.write_text('\n'.join(svg)+'\n');png=file.with_suffix('.png');cairosvg.svg2png(url=str(file),write_to=str(png))
native=out/'native-B-Cu.svg';q=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli','pcb','export','svg','--layers','B.Cu,Edge.Cuts','--mode-single','--mirror','--page-size-mode','2','--exclude-drawing-sheet','-o',str(native),str(new)],capture_output=True,text=True,timeout=120);(out/'native-svg.log').write_text(q.stdout+q.stderr);assert q.returncode==0 and native.exists()
report={'status':'REJECTED_HEIGHT_CANDIDATE_BEFORE_AFTER_NATIVE_VIEW_NOT_ADOPTED','case_failure_visible':True,'not_mirrored_coordinate_diagram_native_bottom_export_mirrored':True,'source_sha256':{str(f.relative_to(R)):sha(f)for f in [Path(__file__),O/'build-check.json',O/'native-check.json',O/'height-check.json',O/'floor-audit.json',O/'connectivity-audit.json',S/'build-check.json',old,new]},'artifacts':{str(f.relative_to(R)):sha(f)for f in [file,png,native]},'physical_test':False,'goal_complete':False}
(O/'render-check.json').write_text(json.dumps(report,indent=2)+'\n');print('rendered',png)
