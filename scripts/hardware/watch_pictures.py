#!/usr/bin/env python3
"""İki saatin (v13 modüllü, v14 tek kartlı) resimleri: dıştan ve katman katman. Parçaların yeri ve boyu dizme.json kayıtlarındandır.

İki saatin kabuğu, arka kapağı ve tuş zarı baskı dosyalarının çizimidir (v13-modullu/kasa/kasa.scad, v14-anakart/kasa/kasa.scad). Renkler ve kayış temsilîdir. Fotoğraf değildir.
  OPENSCAD=openscad .tools/placement-python/bin/python scripts/hardware/watch_pictures.py    hardware/gorseller/*.png'yi yazar
"""
from concurrent.futures import ThreadPoolExecutor
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v14_case as case  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'hardware' / 'gorseller'
V13 = json.loads((ROOT / 'hardware/v13-modullu/dizme.json').read_text(encoding='utf-8'))
V14 = json.loads((ROOT / 'hardware/v14-anakart/dizme.json').read_text(encoding='utf-8'))
OUTLINE = [(6.5, 0.3), (34.98, 0.3), (55.1, 20.42), (55.1, 35.7), (31.3, 35.7), (31.3, 20.3), (6.5, 20.3)]   # v14_fit.py
WALL, BACK = 2.0, 1.6
SHELL, SKIN, STRAP = '[0.20,0.24,0.31]', '[0.88,0.84,0.80]', '[0.93,0.52,0.13]'
READ, STOP, GLASS, METAL = '[0.98,0.80,0.15]', '[0.93,0.94,0.96]', '[0.03,0.04,0.07]', '[0.72,0.75,0.79]'
PCB, BATTERY, NEW = '[0.08,0.42,0.27]', '[0.45,0.62,0.86]', '[0.86,0.18,0.24]'
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans{}.ttf'

LIB = '''$fn=64;
module arm(l){color(%s)translate([0,20,-19])hull(){translate([l/2+52,0,0])scale([1,25,19])rotate([0,90,0])cylinder(r=1,h=.1);
  translate([-52,0,-2])scale([1,29,22])rotate([0,90,0])cylinder(r=1,h=.1);}}
module band(w=26,o=0){color(%s)translate([29.7-w/2,20,0]){difference(){translate([0,0,-19])rotate([0,90,0])scale([21.5,27.5,1])cylinder(r=1,h=w);
  translate([-1,0,-19])rotate([0,90,0])scale([19,25,1])cylinder(r=1,h=w+2);translate([-1,-50,-12])cube([w+2,100,70]);}
  for(m=[0,1])mirror([0,m,0])hull(){translate([0,20+o,1])cube([w,2.6,4]);translate([0,23.3,-12.2])cube([w,2.6,.2]);}}}
use <%s>
'''
LIB13, LIB14 = (LIB % (SKIN, STRAP, ROOT / 'hardware' / d / 'kasa/kasa.scad') for d in ('v13-modullu', 'v14-anakart'))     # iki dosyada aynı adlı modüller var: ayrı çizilirler


def c(color, body):
    return f'color({color}){{{body}}}\n'


def cube(at, size):
    return 'translate([{:.2f},{:.2f},{:.2f}])cube([{:.2f},{:.2f},{:.2f}]);'.format(*at, *size)


def disc(x, y, z, r, h, axis=''):
    return f'translate([{x:.2f},{y:.2f},{z:.2f}]){axis}cylinder(r={r},h={h});'


def cap(x, y, z, color):
    return c(color, f'translate([{x},{y},{z - 0.6}])hull(){{cylinder(r=4,h=1.4);cylinder(r=3.4,h=1.9);}}')


# ---- v13
def v13_box(name, lift=0.0):
    p = V13['parcalar'][name]
    return [p['kose'][0] + WALL, p['kose'][1] + WALL, p['kose'][2] + BACK + lift], p['boyut']


def centre(at, size):
    return tuple(a + s / 2 for a, s in zip(at, size))


T13 = V13['ic_mm'][2] + BACK + V13['kapak_mm']
CASE13 = V13['kasa']['olcu']
TOP13 = BACK + sum(q[2] for q in (V13['parcalar']['kamera']['kose'], V13['parcalar']['kamera']['boyut'])) + CASE13['mercek_halkasi'] + CASE13['pencere_yuvasi'][1]      # kamera sırtının üstü
DEEP13 = TOP13 + CASE13['surgu_bosluk'] + CASE13['surgu_et']                                                    # sürgülü kapağın üstü
OPEN13 = CASE13['surgu_kapali_on'] - CASE13['surgu_yol']


def v13_shell():
    """Baskı dosyasının çizimi; kamera kapağı açık durur."""
    cam = centre(*v13_box('kamera'))
    lens = c(GLASS, disc(cam[0], cam[1], TOP13 - 0.02, CASE13['pencere'][0] / 2, 0.05)) + c('[0.30,0.36,0.46]', disc(cam[0], cam[1], TOP13 + 0.02, 1.4, 0.06))
    body = c(SHELL, 'render()shell();stop();') + c(READ, 'render()mat(true);') + c(STOP, 'render()mat(false);') + c('[1,1,0.92]', 'led();') + c('[0.42,0.47,0.55]', f'render()cover({OPEN13});')
    return f'translate([{WALL},{WALL},{BACK}]){{{body}}}' + lens


# ---- v14
T14 = V14['dis_mm'][2]
TILT = math.radians(50)


def corner(a, z):
    """Kamera köşesinden köşegen boyunca a mm içeride, z yükseklikteki nokta (dış eksen)."""
    return 55.4 + WALL - a / math.sqrt(2), WALL + a / math.sqrt(2), z + BACK


def v14_facet(up=0.0, side=0.0):
    """Eğik yüzdeki nokta (kasa.scad'ın aim'i): kameranın ortasından `up` mm yukarıda, başparmak kenarına `side` mm."""
    d = case.S['FACET']
    a, z = case.S['CAM_A'] - d * math.sin(TILT) + up * math.cos(TILT), case.S['CAM_Z'] + d * math.cos(TILT) + up * math.sin(TILT)
    x, y, h = corner(a, z)
    return x - side / math.sqrt(2), y - side / math.sqrt(2), h


def aim(at, body):
    return f'translate([{at[0]:.2f},{at[1]:.2f},{at[2]:.2f}])rotate([0,0,-45])rotate([0,50,0]){{{body}}}'


def own(body):
    """kasa.scad'ın sıfırı iç boşluğun köşesi, buradaki sıfır kabuğun dış köşesi."""
    return f'translate([{WALL},{WALL},{BACK}]){{{body}}}'


def v14_shell():
    lens = c(GLASS, f'aim({case.S["FACET"] - 0.3})cylinder(d={case.S["CAM_GLASS"][0]},h=.31);') + c('[0.30,0.36,0.46]', f'aim({case.S["FACET"]})cylinder(r=1.4,h=.05);')
    return own(c(SHELL, 'render()shell();') + c(READ, 'render()keymat();') + lens + c('[1,1,0.92]', 'led();'))


def v14_back():
    x, y = case.S['EYE']
    return own(c('[0.42,0.47,0.55]', 'render()back();') + c(NEW, f'translate([{x},{y},{-BACK - case.S["RING"] - 0.02}])window_pulse();'))


def v14_part(name, lift=0.0):
    p = V14['parcalar'][name]
    x0, y0, x1, y1 = p['x0y0x1y1']
    return [x0 + WALL, y0 + WALL, p['z'][0] + BACK + lift], [x1 - x0, y1 - y0, p['z'][1] - p['z'][0]]


# ---- katmanlar: (scad, [(etiket, nokta, vurgulu mu)])
def open13():
    out, tags = own(c('[0.42,0.47,0.55]', 'render()back();')), []
    rows = [('pil', 16, BATTERY, 'Pil, 450 mAh'), ('xiao', 16, PCB, 'İşlemci kartı (hazır modül)'), ('ivme', 16, '[0.16,0.36,0.62]', 'Hareket sensörü'),
            ('yukseltec', 30, '[0.16,0.36,0.62]', 'Ses yükselteci'), ('ara_kart_1', 30, PCB, None), ('ara_kart_2', 30, PCB, None),
            ('hoparlor', 38, METAL, 'Hoparlör'), ('kamera', 30, GLASS, 'Kamera, düz yukarı'), ('tus_oku', 30, READ, None), ('tus_dur', 30, STOP, None), ('led', 30, '[1,1,0.9]', None)]
    for name, lift, col, text in rows:
        at, size = v13_box(name, lift)
        out += c(col, cube(at, size))
        if text:
            tags.append((text, centre(at, size), False))
    at, size = v13_box('motor', 30)
    out += c(METAL, disc(at[0] + 5, at[1] + 5, at[2], 5, 3.2))
    tags.append(('Titreşim motoru', centre(at, size), False))
    out += f'translate([0,0,60]){{{v13_shell()}}}'
    tags += [('OKU ve DUR tuşları', (*centre(*v13_box('tus_dur'))[:2], T13 + 61), False), ('Kamera kapağı, açık', (OPEN13 + WALL - 7, centre(*v13_box('kamera'))[1], DEEP13 + 60), False)]
    return out, tags


def open14():
    pts = ','.join(f'[{x + WALL},{y + WALL}]' for x, y in OUTLINE)
    out = v14_back()
    tags = []
    rows = [('nabız kartı', 5, NEW, 'Nabız ölçer (deriye bakar)', True), ('pil', 17, BATTERY, 'Pil, 450 mAh', False), ('hoparlör', 21, METAL, 'Hoparlör', False),
            ('konum alıcısı', 33, NEW, 'GPS alıcısı (kart altında)', True), ('işlemci modülü', 42, METAL, 'İşlemci', False),
            ('OKU tuşu', 42, READ, None, False), ('DUR tuşu', 42, STOP, None, False)]
    for name, lift, col, text, new in rows:
        at, size = v14_part(name, lift)
        out += c(col, cube(at, size))
        if text:
            tags.append((text, centre(at, size), new))
    at, size = v14_part('titreşim motoru', 17)
    out += c(METAL, disc(at[0] + 5, at[1] + 5, at[2], 5, 3.2))
    tags.append(('Titreşim motoru', centre(at, size), False))
    out += c(PCB, f'translate([0,0,{6.2 + BACK + 42}])linear_extrude(.8)polygon([{pts}]);')
    tags.append(('Anakart (tek kart)', (30, 14, 6.6 + BACK + 42), False))
    a, z = 9.19, 5.3
    x, y, h = corner(a, z)
    out += aim((x, y, h + 42), c(GLASS, 'translate([-4.25,-4.25,-2.75])cube([8.5,8.5,5.5]);'))
    tags.append(('Kamera, köşede 50° eğik', (x, y, h + 42), False))
    out += f'translate([0,0,60]){{{v14_shell()}}}'
    tags.append(('GPS anteni (kapak içinde)', (55.6, 26, T14 + 60), True))
    return out, tags


def render(body, view, size, lib=LIB14):
    """view: (merkez, rx, rz, uzaklık); dikey (perspektifsiz) görünüş -> resim ve 3B noktayı piksele çeviren işlev."""
    (tx, ty, tz), rx, rz, dist = view
    with tempfile.TemporaryDirectory() as tmp:
        src, png = Path(tmp) / 'a.scad', Path(tmp) / 'a.png'
        src.write_text(lib + body, encoding='utf-8')
        subprocess.run([os.environ.get('OPENSCAD', 'openscad'), '-o', str(png), f'--imgsize={2 * size[0]},{2 * size[1]}', '--projection=o',
                        f'--camera={tx},{ty},{tz},{rx},0,{rz},{dist}', '--colorscheme=Tomorrow', str(src)], check=True, capture_output=True)
        img = Image.open(png).convert('RGB')
    back = img.getpixel((2, 2))
    img = Image.composite(Image.new('RGB', img.size, 'white'), img, Image.eval(Image.merge('RGB', [Image.eval(b, lambda v, k=k: 255 if abs(v - k) < 3 else 0) for b, k in zip(img.split(), back)]).convert('L'), lambda v: 255 if v == 255 else 0))
    img = img.resize(size, Image.LANCZOS)
    a, b, k = math.radians(rx), math.radians(rz), size[1] / (2 * dist * math.tan(math.radians(11.25)))

    def pixel(p):
        x, y, z = p[0] - tx, p[1] - ty, p[2] - tz
        right = x * math.cos(b) + y * math.sin(b)
        up = (-x * math.sin(b) + y * math.cos(b)) * math.cos(a) + z * math.sin(a)
        return size[0] / 2 + k * right, size[1] / 2 - k * up
    return img, pixel


def text(draw, at, words, size=22, bold=False, fill='#1d2430', anchor='lm'):
    draw.text(at, words, font=ImageFont.truetype(FONT.format('-Bold' if bold else ''), size), fill=fill, anchor=anchor)


def label(draw, pixel, origin, words, point, at, new=False):
    """Kutusuz yazı ve ince çizgi; at: yazının sol ya da sağ ucu (işarete göre)."""
    x, y = pixel(point)
    x, y = x + origin[0], y + origin[1]
    col = '#c1121f' if new else '#1d2430'
    side = 'rm' if at[0] < x else 'lm'
    draw.line([(at[0] + (6 if side == 'rm' else -6), at[1]), (x, y)], fill=col, width=2)
    draw.ellipse([x - 4, y - 4, x + 4, y + 4], fill=col, outline='white')
    text(draw, at, words, 21, new, col, side)


def outside():
    view = ((30, 20, -6), 52, 38, 330)
    body13, body14 = 'arm(60);band();' + v13_shell(), 'arm(60);band(22,2.6);' + v14_shell() + v14_back()
    under = 'rotate([180,0,0])translate([0,-40,0]){' + v14_shell() + v14_back() + '}'
    with ThreadPoolExecutor(3) as ex:
        a, b, u = ex.map(lambda j: render(*j), [(body13, view, (900, 760), LIB13), (body14, view, (900, 760)), (under, ((30, 20, -6), 48, 30, 215), (520, 400))])
    W, H = 1800, 1330
    img = Image.new('RGB', (W, H), 'white')
    img.paste(a[0], (0, 120)), img.paste(b[0], (900, 120)), img.paste(u[0], (1100, 900))
    d = ImageDraw.Draw(img)
    text(d, (450, 50), 'v13: sunulacak saat', 36, True, anchor='mm')
    text(d, (450, 96), 'hazır modüllerle, GPS ve nabız yok', 23, anchor='mm')
    text(d, (1350, 50), 'v14: sonraki saat', 36, True, anchor='mm')
    text(d, (1350, 96), 'tek kartlı, GPS ve nabız var', 23, fill='#c1121f', anchor='mm')
    d.line([(900, 30), (900, 1250)], fill='#d5d9e0', width=2)
    cam, led, read, stop = (centre(*v13_box(n)) for n in ('kamera', 'led', 'tus_oku', 'tus_dur'))
    for args in [('Kamera, düz yukarı bakar', (cam[0], cam[1], TOP13), (590, 800)), ('Kamera kapağı (sürgülü, açık)', (OPEN13 + WALL - 7, cam[1], DEEP13), (330, 850)), ('Okuma ışığı', (led[0], led[1], T13 + 1), (700, 235)),
                 ('OKU tuşu', (read[0], read[1], T13 + 1), (420, 180)), ('DUR tuşu', (stop[0], stop[1], T13 + 1), (560, 205)), ('Hoparlör', (10, 10, T13), (150, 330))]:
        label(d, a[1], (0, 120), *args)
    for args in [('Kamera, 50° eğik: yola bakar', v14_facet(), (1420, 800)), ('Mikrofon', (34, 5, T14), (1060, 740)),
                 ('OKU tuşu', (41.5, 31.3, T14 + 1), (1320, 180)), ('DUR tuşu', (52, 31.3, T14 + 1), (1500, 205)), ('Hoparlör', (16, 29, T14), (1040, 330)),
                 ('Okuma ışığı', v14_facet(*case.S['LED']), (1130, 800))]:
        label(d, b[1], (900, 120), *args)
    label(d, u[1], (1100, 900), 'Nabız penceresi', (43.4, 40 - 18.3, 0.7), (1130, 975), True)
    for x in (815, 1715):
        text(d, (x, 640), 'el', 23, True, '#5b6472', 'mm')
    text(d, (1360, 1290), 'v14, alttan (deriye bakan yüz)', 21, anchor='mm')
    tr = lambda v: f'{v:.1f}'.replace('.', ',')
    size13, size14 = [V13['ic_mm'][0] + 2 * WALL, V13['ic_mm'][1] + 2 * WALL, T13], V14['dis_mm']
    for y, line in enumerate([f"v13: {' × '.join(map(tr, size13))} mm; kamera kapağında {tr(DEEP13)} mm", f"v14: {' × '.join(map(tr, size14))} mm; kayış kulaklarıyla 49,0 mm"]):
        text(d, (60, 960 + 36 * y), line, 23, True)
    for y, line in enumerate(['Bilgisayar çizimi, fotoğraf değil. Saatler üretilmedi.', 'Ölçüler ve parça yerleri kayıtlardan;', 'kabuklar baskı dosyasının kendisi, renkler temsilî.']):
        text(d, (60, 1070 + 34 * y), line, 21, fill='#5b6472')
    img.save(OUT / 'iki-saat-dis.png')


def inside():
    (body13, tags13), (body14, tags14) = open13(), open14()
    with ThreadPoolExecutor(2) as ex:
        a, b = ex.map(lambda j: render(*j), [(body13, ((30, 20, 33), 62, 35, 330), (1150, 1000), LIB13), (body14, ((30, 20, 38), 62, 35, 330), (1150, 1000))])
    img = Image.new('RGB', (2340, 1230), 'white')
    img.paste(a[0], (0, 130)), img.paste(b[0], (1150, 130))
    d = ImageDraw.Draw(img)
    for x, title, sub, col in ((575, 'v13: sunulacak saat', 'ayrı hazır kartlar, tellerle bağlı', '#1d2430'), (1725, 'v14: sonraki saat', 'tek anakart; kırmızılar yeni', '#c1121f')):
        text(d, (x, 50), title, 36, True, anchor='mm')
        text(d, (x, 96), sub, 23, fill=col, anchor='mm')
    d.line([(1150, 30), (1150, 1160)], fill='#d5d9e0', width=2)
    for (pic, pixel), tags, ox in ((a, tags13, 0), (b, tags14, 1150)):
        left, right = [], []
        for t in tags:
            (left if pixel(t[1])[0] < 575 else right).append(t)
        for group, x in ((left, ox + 305), (right, ox + 845)):
            last = 0
            for words, point, new in sorted(group, key=lambda t: pixel(t[1])[1]):
                y = max(last + 34, pixel(point)[1] + 130)
                last = y
                label(d, pixel, (ox, 130), words, point, (x, y), new)
    text(d, (1150, 1200), 'Bilgisayar çizimi: parçalar görünsün diye katmanlar ayrıldı. Saatler üretilmedi.', 21, fill='#5b6472', anchor='mm')
    img.save(OUT / 'iki-saat-ic.png')


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    with ThreadPoolExecutor(2) as pool:
        for job in [pool.submit(outside), pool.submit(inside)]:
            job.result()
    print('yazıldı:', *sorted(p.name for p in OUT.glob('*.png')))
