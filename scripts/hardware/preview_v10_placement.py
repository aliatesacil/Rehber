#!/usr/bin/env python3
import sys as _rehber_sys
from pathlib import Path as _RehberPath
_rehber_scripts = _RehberPath(__file__).resolve().parents[1]
_rehber_sys.path[:0] = [str(_rehber_scripts)] + [str(_rehber_scripts / _n) for _n in ('common','hardware','mechanical','firmware','release','tests','android')]
from script_paths import script_path as _script_path
"""Render cropped KiCad copper views; never modify the actual board."""
from pathlib import Path
import json, re, subprocess, tempfile, xml.etree.ElementTree as ET
from kicad_sexpr import parse, emit, children, child

root = Path(__file__).resolve().parents[2]
out = root / 'hardware/v10/electrical'
selected = json.loads((out / 'placement.json').read_text())['placements']
source = (out / 'rehber-v10-electrical.kicad_pcb').read_text()
# Preserve exact KiCad token spelling/quoting while removing top-level elements.
spans, depth, start = [], 0, None
for token in re.finditer(r'"(?:\\.|[^"\\])*"|[()]', source):
    if token.group() == '(':
        depth += 1
        if depth == 2:
            start = token.start()
    elif token.group() == ')':
        if depth == 2:
            spans.append((start, token.end()))
        depth -= 1
filtered, top_filtered, cursor = [], [], 0
for begin, end in spans:
    entry = parse(source[begin:end])
    keep = entry[0] != 'gr_text'
    top_keep = keep
    if entry[0] == 'footprint':
        props = {a[1]: a[2] for a in children(entry, 'property')}
        keep = props.get('Reference') in selected and child(entry, 'layer')[1] == 'B.Cu'
        top_keep = props.get('Reference') in selected and child(entry, 'layer')[1] == 'F.Cu'
    filtered.append(source[cursor:begin])
    if keep:
        filtered.append(source[begin:end])
    top_filtered.append(source[cursor:begin])
    if top_keep:
        top_filtered.append(source[begin:end])
    cursor = end
filtered.append(source[cursor:])
top_filtered.append(source[cursor:])
with tempfile.TemporaryDirectory(prefix='rehber-local-placement-') as tmp:
    board = Path(tmp) / 'preview-only.kicad_pcb'
    raw = Path(tmp) / 'bottom.svg'
    board.write_text(''.join(filtered))
    run = subprocess.run(['kicad-cli', 'pcb', 'export', 'svg', str(board),
                          '-o', str(raw), '--layers', 'B.Cu,B.Fab,B.CrtYd,Edge.Cuts',
                          '--mode-single', '--page-size-mode', '2', '--exclude-drawing-sheet'],
                         capture_output=True, text=True)
    assert run.returncode == 0 and raw.exists(), run.stdout + run.stderr
    drawing = ET.fromstring(raw.read_text())
    drawing.set('x', '75'); drawing.set('y', '170')
    drawing.set('width', '1130'); drawing.set('height', '970')
    drawing.set('preserveAspectRatio', 'xMidYMid meet')
    # Top-view projection, intentionally NOT mirrored, matches placement JSON/CAD XY.
    report=json.loads((out/'reports/board-import.json').read_text())
    bottom_count=sum(v[2]=='B' for v in selected.values())
    unconnected=json.loads((out/'reports/connectivity.json').read_text())['board_unconnected_ratsnest_count']
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="1300" viewBox="0 0 1280 1300">
<rect width="1280" height="1300" fill="#fafbfd"/>
<g font-family="DejaVu Sans,sans-serif" fill="#18364a">
<text x="55" y="55" font-size="29">REHBER • İşlemci, güç ve saat yerleşimi</text>
<text x="55" y="98" font-size="20">47 × 41 × 9,85 mm kasa hedefi / 43 × 37 mm L biçimli PCB</text>
<text x="55" y="132" font-size="18">Alt yüz katmanları • üstten izdüşüm • KiCad geometrisinden üretilmiştir</text>
<text x="55" y="1180" font-size="19">{bottom_count} alt yüz adayı; üstteki {len(selected)-bottom_count} aday ve {report['outside_outline_staging']} dış parça gizlendi.</text>
<text x="55" y="1215" font-size="19">{report['track_count']} yol segmenti / {report['via_count']} via / {unconnected} eksik bağlantı / iç katman yolları gizli.</text>
<text x="55" y="1250" font-size="19">Üretim çizimi değildir. Tam yerleşim, RF, ısıl ve kasa uyumu doğrulanmadı.</text>
</g>'''
    (out / 'preview/placement-bottom.svg').write_text(svg + ET.tostring(drawing, encoding='unicode') + '</svg>')
    inner = Path(tmp) / 'inner.svg'
    run = subprocess.run(['kicad-cli','pcb','export','svg',str(board),'-o',str(inner),
                          '--layers','In2.Cu,Edge.Cuts','--mode-single','--page-size-mode','2','--exclude-drawing-sheet'],
                         capture_output=True,text=True)
    assert run.returncode==0 and inner.exists(),run.stdout+run.stderr
    inner_drawing=ET.fromstring(inner.read_text())
    for name,value in [('x','75'),('y','170'),('width','1130'),('height','970'),('preserveAspectRatio','xMidYMid meet')]:inner_drawing.set(name,value)
    inner_svg=svg.replace('İşlemci, güç ve saat yerleşimi','Modem ana güç koridoru')
    inner_svg=inner_svg.replace('Alt yüz katmanları • üstten izdüşüm • KiCad geometrisinden üretilmiştir','In2.Cu • 2,0 mm ana yol • KiCad geometrisinden üretilmiştir')
    inner_svg=inner_svg.replace(f'{bottom_count} alt yüz adayı; üstteki {len(selected)-bottom_count} aday ve {report["outside_outline_staging"]} dış parça gizlendi.','Ana koridor 11,6 mm; kısa pin çıkışları ve via geçişleri henüz nitelendirilmedi.')
    inner_svg=inner_svg.replace('iç katman yolları gizli.','yalnız In2.Cu gösterilir.')
    (out/'preview/power-inner.svg').write_text(inner_svg+ET.tostring(inner_drawing,encoding='unicode')+'</svg>')
    top_board=Path(tmp)/'top-preview-only.kicad_pcb'
    top_board.write_text(''.join(top_filtered))
    top=Path(tmp)/'top.svg'
    run=subprocess.run(['kicad-cli','pcb','export','svg',str(top_board),'-o',str(top),
                        '--layers','F.Cu,F.Fab,Edge.Cuts','--mode-single','--page-size-mode','2','--exclude-drawing-sheet'],
                       capture_output=True,text=True)
    assert run.returncode==0 and top.exists(),run.stdout+run.stderr
    top_drawing=ET.fromstring(top.read_text())
    for name,value in [('x','75'),('y','170'),('width','1130'),('height','970'),('preserveAspectRatio','xMidYMid meet')]:top_drawing.set(name,value)
    top_svg=svg.replace('İşlemci, güç ve saat yerleşimi','Modem toprak bağlantıları')
    top_svg=top_svg.replace('Alt yüz katmanları • üstten izdüşüm • KiCad geometrisinden üretilmiştir','Üst yüz / F.Cu • 24 modem GND pedi • tek yerel dolgu adası')
    top_svg=top_svg.replace(f'{bottom_count} alt yüz adayı; üstteki {len(selected)-bottom_count} aday ve {report["outside_outline_staging"]} dış parça gizlendi.','Modem dolgusu 26 mevcut GND via ile In4.Cu düzlemine bağlı.')
    top_svg=top_svg.replace('iç katman yolları gizli.','alt ve iç katmanlar gizli.')
    (out/'preview/modem-ground.svg').write_text(top_svg+ET.tostring(top_drawing,encoding='unicode')+'</svg>')
print('KiCad bottom, inner-power and modem-ground previews written; actual board unchanged')
