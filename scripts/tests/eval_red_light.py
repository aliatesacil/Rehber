"""Yaya ışığı: canlı bakış (services/ocr/live_look.py) kırmızıyı hangi uzaklıktan, ne kadar güvenle söylüyor?

Çizilmiş geçit, gerçek boyutlarla: lamba 21 cm, gövde 34 x 75 cm, 2,3 m yüksekte; kamera bilekte (0,82 m), 54 derece mercek,
canlı bakışın 800 x 600 karesi. Uzaklık 6 / 10 / 15 / 20 m; ışık kırmızı, yeşil ya da yok; yanında kırmızı dükkân
tabelası ya da stop lambası yanan araba. Asıl ölçüler: kaçan kırmızı ve KENDİLİĞİNDEN SÖYLENEN YEŞİL (0 olmalı).

Harcanan tohumlar (23 Ara 2026, gemma4:e4b-it-q4_K_M): 1001 geliştirme, 2001 (net) ve 2002 (--focus-cm 32) bir kez. Sonuçlar hardware/v13-modullu/BAKIS.md'de.
Çizimdir: gece, güneş, yağmur, sallanan kol, sayaçlı ışık ve gerçek sokak ölçülmedi.

  .tools/placement-python/bin/python scripts/tests/eval_red_light.py --seed 2003 --focus-cm 32
"""
import argparse
import io
import math
import random
import sys
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'services/ocr'))
import json  # noqa: E402

import live_look  # noqa: E402

W, H = 800, 600
F = W / (2 * math.tan(math.radians(27)))
CAM, TILT = .82, math.radians(10)


def P(x, h, z):
    """Pixel of a point x m to the right, h m above the ground, z m ahead."""
    y = h - CAM
    zz = max(z * math.cos(TILT) + y * math.sin(TILT), .2)
    return W / 2 + F * x / zz, H / 2 - F * (y * math.cos(TILT) - z * math.sin(TILT)) / zz


def draw(D, state, rnd, decoy=None):
    # noqa: E701,E702 - kısa çizim kodu
    S=2; im=Image.new('RGB',(W*S,H*S),tuple(rnd.randrange(a,b) for a,b in((140,190),(180,215),(215,245)))); d=ImageDraw.Draw(im)
    def q(pts,c): d.polygon([(a*S,b*S) for a,b in pts],fill=c)
    g=rnd.randrange(150,185); q([P(-40,0,.6),P(40,0,.6),P(40,0,60),P(-40,0,60)],(g,g,g-6))
    x=-22
    while x<22:
        w=rnd.uniform(4,8); hh=rnd.uniform(7,15); c=tuple(rnd.randrange(120,215) for _ in range(3)); q([P(x,0,D+6),P(x+w,0,D+6),P(x+w,hh,D+6),P(x,hh,D+6)],c)
        for k in range(int(hh//3)):
            for j in range(int(w//2)): q([P(x+.5+j*2,3*k+1.2,D+6),P(x+1.6+j*2,3*k+1.2,D+6),P(x+1.6+j*2,3*k+2.5,D+6),P(x+.5+j*2,3*k+2.5,D+6)],(70,85,105))
        x+=w+rnd.uniform(0,.6)
    near=1.2 if D>4 else .8; q([P(-40,0,near),P(40,0,near),P(40,0,D-.6),P(-40,0,D-.6)],(72,74,78))
    k=-1.6
    while k<1.8: q([P(k,0,near+.1),P(k+.5,0,near+.1),P(k+.5,0,D-.7),P(k,0,D-.7)],(238,238,238)); k+=1.0
    lx=rnd.choice((-2.2,2.2)) if D>=7 else rnd.choice((-1.2,1.2))
    if state!='yok':
        q([P(lx-.05,0,D),P(lx+.05,0,D),P(lx+.05,2.1,D),P(lx-.05,2.1,D)],(60,60,62)); q([P(lx-.17,2.0,D),P(lx+.17,2.0,D),P(lx+.17,2.75,D),P(lx-.17,2.75,D)],(22,22,24))
        for h,on,off,st in((2.56,(255,45,30),(58,26,26),'kirmizi'),(2.2,(40,235,110),(26,56,36),'yesil')):
            cx,cy=P(lx,h,D); r=.105*F/D; d.ellipse([(cx-r)*S,(cy-r)*S,(cx+r)*S,(cy+r)*S],fill=on if st==state else off)
    if decoy=='tabela':
        bx=rnd.choice((-4,3)); q([P(bx,2.6,D+5.8),P(bx+2.4,2.6,D+5.8),P(bx+2.4,3.4,D+5.8),P(bx,3.4,D+5.8)],(215,30,35))
    if decoy=='araba':
        bx=rnd.choice((-3.5,2.5)); z=D*.6; q([P(bx,.3,z),P(bx+1.7,.3,z),P(bx+1.7,1.0,z),P(bx+1.4,1.45,z),P(bx+.3,1.45,z),P(bx,1.0,z)],(60,70,120))
        for a in(.12,1.38): q([P(bx+a,.7,z),P(bx+a+.2,.7,z),P(bx+a+.2,.85,z),P(bx+a,.85,z)],(235,30,30))
    im=im.resize((W,H),Image.LANCZOS).filter(ImageFilter.GaussianBlur(.6)); b=io.BytesIO(); im.save(b,'JPEG',quality=80); return b.getvalue()


def out_of_focus(jpeg, far_m, focus_cm):
    """The frame of a lens (f 2.97 mm, F2) set to `focus_cm` for reading: a disc of aperture x defocus, as a Gaussian."""
    disc_px = 2.97e-3 / 2 * (100 / focus_cm - 1 / far_m) * F
    with Image.open(io.BytesIO(jpeg)) as src:
        image = src.convert('RGB').filter(ImageFilter.GaussianBlur(disc_px / 4))
    buf = io.BytesIO()
    image.save(buf, 'JPEG', quality=85)
    return buf.getvalue()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--seed', type=int, required=True)
    ap.add_argument('--focus-cm', type=float, help='mercek okumaya, bu uzaklığa ayarlı: uzak bulanık')
    args = ap.parse_args()
    seed = args.seed
    from agent import LiveVision
    from scene import filter_unsafe_speech
    vision, rnd, rows = LiveVision(enabled=True), random.Random(seed), []
    for far in (6, 10, 15, 20):
        for state in ('kirmizi', 'yesil', 'yok'):
            for decoy in (None, 'tabela', 'araba'):
                mode = live_look.LookMode(filter_unsafe=filter_unsafe_speech)
                start = time.perf_counter()
                frame = draw(far, state, rnd, decoy)
                if args.focus_cm:
                    frame = out_of_focus(frame, far, args.focus_cm)
                raw = json.dumps(vision.ask(frame, *mode.request()), ensure_ascii=False)
                took = time.perf_counter() - start
                said = ' '.join(e['text'] for e in mode.react(raw, 1.0))
                rows.append((far, state, live_look.RED_SENTENCE in said, 'yeşil' in said.lower(), took))
                print(f'{far:2} m {state:7} {decoy or "-":6} -> {said}', flush=True)
    for far in (6, 10, 15, 20):
        red = [r for r in rows if r[0] == far and r[1] == 'kirmizi']
        print(f'{far} m: kırmızı söylendi {sum(r[2] for r in red)}/{len(red)}')
    other = [r for r in rows if r[1] != 'kirmizi']
    print(f'kırmızı yokken "kırmızı" dedi: {sum(r[2] for r in other)}/{len(other)}; kendiliğinden "yeşil" dedi: '
          f'{sum(r[3] for r in rows)}/{len(rows)}; ortanca {sorted(r[4] for r in rows)[len(rows) // 2]:.1f} sn')


if __name__ == '__main__':
    main()
