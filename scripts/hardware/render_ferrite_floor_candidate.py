import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
from pathlib import Path
import os,json,hashlib,subprocess,xml.etree.ElementTree as E,copy
import cairosvg
R=Path(__file__).resolve().parents[2];O=R/'hardware/v10/research/ferrite-floor-candidate';assert not(O/'review-manifest.json').exists();sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();env={**os.environ,'LD_LIBRARY_PATH':'/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu','QT_QPA_PLATFORM':'offscreen','XDG_CONFIG_HOME':'/tmp/rehber-rear-svg-config','XDG_CACHE_HOME':'/tmp/rehber-rear-svg-cache','XDG_DATA_HOME':'/tmp/rehber-rear-svg-data'};out=O/'preview';out.mkdir(exist_ok=True);board=O/'rehber-v36-ferrite-floor.kicad_pcb';artifacts={};geometry={}
for face in ['F','B','In1','In2']:
 svg=out/(face+'-native-full.svg');p=subprocess.run(['/tmp/rehber-build-tools/kicad/usr/bin/kicad-cli','pcb','export','svg','--layers',(face+'.Cu,'+face+'.Fab,'+face+'.CrtYd,Edge.Cuts')if face in ['F','B']else(face+'.Cu,Edge.Cuts'),'--black-and-white','--exclude-drawing-sheet','--page-size-mode','1','-o',str(svg),str(board)],env=env,capture_output=True,text=True);assert p.returncode==0,p.stdout+p.stderr
 root=E.parse(svg).getroot();root.set('viewBox','123 105 17 18');root.set('width','17mm');root.set('height','18mm')
 for child in list(root):
  if child.tag.rsplit('}',1)[-1]=='title':root.remove(child)
 cropped=out/(face+'-native-body.svg');E.ElementTree(root).write(cropped,encoding='utf-8',xml_declaration=True);png=cropped.with_suffix('.png');cairosvg.svg2png(url=str(cropped),write_to=str(png),output_width=1100,background_color='white');geometry[face]=sha(cropped)
 for f in [svg,cropped,png]:artifacts[str(f.relative_to(R))]=sha(f)
report={'status':'NATIVE_F_B_In1_In2_PARALLEL_BULK_CROPS_RENDERED','view_is_top_XY_B_NOT_mirrored_bottom_assembly_instruction':True,'RF_local_crop_not_full_assembly_fullSVG_preserved':True,'cut_window_NOT_drawn_into_native_board':True,'normalized_cropped_svg_geometry_hash':geometry,'source_sha256':{str(p.relative_to(R)):sha(p)for p in [Path(__file__),board,O/'native-check.json']},'artifacts':artifacts,'physical_test':False,'goal_complete':False};(O/'render-check.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'])
# Local X/Z section at ferrite center Y; modeled dimensions, not a photograph.
geo=json.loads((O/'geometry-check.json').read_text())
parts=['<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="650" viewBox="0 0 1100 650">',
 '<rect width="1100" height="650" fill="white"/>',
 '<defs><pattern id="removed" width="8" height="8" patternUnits="userSpaceOnUse"><path d="M0 8L8 0" stroke="#dd7f18" stroke-width="2"/></pattern></defs>',
 '<g font-family="sans-serif" fill="#1c2d3c">',
 '<text x="35" y="38" font-size="25">Ferrit altında yerel taban oyuğu — v36 aday kesiti</text>',
 '<text x="35" y="68" font-size="16">Y = 7,40 mm; X/Z ölçüleri mm. Gösterilen ferrit, montaj ve konum paylarını içeren zarftır.</text>']
def section_rect(x1,x2,z1,z2,fill,stroke='#394d5c',dashed=False):
 dash=' stroke-dasharray="6 4"' if dashed else ''
 return f'<rect x="{80+(x1-23.8)*200}" y="{560-z2*200}" width="{(x2-x1)*200}" height="{(z2-z1)*200}" fill="{fill}" stroke="{stroke}" stroke-width="1.5"{dash}/>'
parts += [section_rect(23.8,26.8,0,.3,'#a3aeb7'),section_rect(23.8,25,.3,.432,'#a99bd4'),
 section_rect(25,26.8,.3,.37,'#efc96f'),section_rect(23.8,24.5,.432,1,'#d9dfe3'),
 section_rect(24.5,25,.432,.7,'#d9dfe3'),section_rect(24.5,25,.7,1,'url(#removed)','#dd7f18',True),
 section_rect(24.665,25.695,.86,2.04,'#b5dcf5','#23678d')]
for z in [0,.3,.7,1,1.96,2.04]:
 y=560-z*200
 parts.append(f'<path d="M70 {y}H690" stroke="#9aabb4" stroke-dasharray="3 4"/><text x="18" y="{y+5}" font-size="13">{z:.2f}</text>')
for x in [23.8,24.5,25,25.7,26.3]:
 xx=80+(x-23.8)*200
 parts.append(f'<text x="{xx-18}" y="590" font-size="13">{x:.2f}</text>')
for y,color,label in [(170,'#b5dcf5','Ferrit + proje montaj zarfı'),(220,'#d9dfe3','Kalan polimer'),(270,'#dd7f18','Çıkarılan polimer (kesit)'),(320,'#a99bd4','Mevcut yapışma katmanı'),(370,'#a3aeb7','Mevcut çelik arka plaka')]:
 parts.append(f'<rect x="750" y="{y-16}" width="20" height="20" fill="{color}"/><text x="780" y="{y}" font-size="16">{label}</text>')
parts += ['<text x="750" y="430" font-size="17">Koşullu düşey boşluk: 0,12 mm</text>',
 '<text x="750" y="460" font-size="17">En ince polimer hesabı: 0,188 mm</text>',
 '<text x="750" y="490" font-size="16">Mukavemet ve üretim doğrulanmadı.</text>',
 '<text x="35" y="625" font-size="16">Oyuk köşeleri R0,10 mm; çelik ve yapışma geometrileri korunur. Tam gövde sığma veya güvenlik kanıtı değildir.</text>',
 '</g></svg>']
section=out/'ferrite-floor-section.svg';section.write_text('\n'.join(parts)+'\n')
section_png=section.with_suffix('.png');cairosvg.svg2png(url=str(section),write_to=str(section_png),background_color='white')
report['source_sha256'][str((O/'geometry-check.json').relative_to(R))]=sha(O/'geometry-check.json')
report['normalized_cropped_svg_geometry_hash']['ferrite_floor_section']=sha(section)
for f in [section,section_png]:report['artifacts'][str(f.relative_to(R))]=sha(f)
report['section_is_envelope_XZ_at_Y7p4_not_physical_sample']=True
(O/'render-check.json').write_text(json.dumps(report,indent=2)+'\n')
