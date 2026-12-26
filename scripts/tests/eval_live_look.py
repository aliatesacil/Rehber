"""Canlı bakışın (services/ocr/live_look.py) yerel Gemma ile ne zaman konuşup ne zaman sustuğunu ölçer.

Kareler yapay: canlı önizleme boyunda (640x480) çizilmiş sahneler, yürüyüş gibi sıralı dizilerde. Koridor (boş, duvarda
kapı, içeri açılmış kapı kanadı, önde merdiven), kaldırım (direk, yaya geçidi, geçitte bir kişi, yaya ışığı), tabelalar
(okul geçidi, hız sınırı), masa (ilaç kutusu); aynı sahne yeniden (yalnız JPEG gürültüsü) ve küçük değişiklik (birkaç
piksel kayma, parlaklık). Renk, konum (sol / orta / sağ), boy ve dizilerin sırası tohuma göre rastgele.

Model çağrısı üretimdekiyle aynıdır: her kare LookMode.wants(True, False, t) -> request() -> Gemma -> react(cevap, t);
sunucu (agent.live_frame) her karede böyle çağırır, kareler arası 3 sn ("dikkatli" hız). Güvenlik süzgeci üretimdeki
scene.filter_unsafe_speech. Her dizi yeni bir canlı bakış oturumudur.

Puanlama (kare başına, sahnenin bilinen doğrusuna göre):
- konuşma (recall): önemli bir şey girdiğinde konuştu mu; konuştuysa o şeyden mi söz etti (anahtar sözcük).
- susma (precision): sahne değişmediyse (aynı kare, küçük değişiklik) sustu mu. Aynı engelin 8 sn sonra yeniden
  uyarılması (acil) kasıtlıdır, hata sayılmaz.
- kurallar: kişi tarifi yok (yalnız "bir kişi"), Gemma'nın kendi sağ/sol sözü yok (yan yalnız kutudan, "Solda:"),
  sayı yok, geçit/ışık sözünde kulak uyarısı var, engelde (merdiven, direk, açık kapı) acil (warn).
- yan: söylenen yan ("Solda:" / "Sağda:" / yok) çizilen nesnenin yanıyla aynı mı (bilgi için).

Harcanan tohumlar (bu dizinin kendi tohumları), 17 Ara 2026, gemma4:e4b-it-q4_K_M, RTX 3070 Laptop (canlı köprü
8090'da ve başka çalışmalar aynı Ollama'yı kullanıyordu: süreler şişkin olabilir), tohum başına 25 kare (10 "konuş",
11 "sus", 4 serbest):
- 1, 2, 3: geliştirme. Çizimler bu tohumlarla düzeltildi (kaldırım çizgileri Gemma'ya merdiven gibi geldi; masa
  "renkli bantlar" sanıldı; açık kapı kanadı). Son çizimlerle 16 Ara LookMode'u: konuştu 9/30 (hepsi doğru şeyden),
  sustu 33/33, kural ihlali 0; medyan 0,78-0,87 s. Gemma yeni şeyde new=false ve boş cümle verdi, kutusu nesnenin
  üstündeydi. Bu tohumlarla seçilenler: Gemma her karede en önemli şeyi söyler, söylenenler ona gösterilmez, yeniliğe
  kod karar verir (live_look.topics_of: konu son 20 sn'de söylenmediyse ya da kutusu başka yerdeyse; görünürken
  tazelenir; kutu+ilaç bir konu; olumsuz cümle konu sayılmaz), about_person "karede kişi var" demek, geçit de kulak
  uyarısı alır, yinelenen uyarı yalnız çarpılacak şeyde. Son kod: konuştu 30/30 (29 doğru şeyden; biri yaya geçidine
  "merdiven" dedi), sustu 32/33 (aynı tabela önce "trafik işareti" sonra "hız sınırı işareti"), ihlal: açık kapı
  acil değil 2 (Gemma "kahverengi bir kapı" dedi), tabela acil 2; yan 21/24 doğru; medyan 1,07-1,18 s (cümle her
  karede dolu: daha uzun cevap).
  Ara denemeler: söylenenler istemde kalınca 22-28/30 konuştu ("koridor devam ediyor" deyip kapıyı ve kişiyi kaçırdı).
- 7: bekletilen dizi, bir kez (o anki kodda tabela türleri aynı yerde tek tabela sayılıyordu): konuştu 9/10 (hız
  sınırı tabelası, 6 sn önce okul tabelasının durduğu yerde olduğu için susuldu), sustu 11/11, ihlal: açık kapı acil
  değil 1; yan 7/7; medyan 1,08 s. Aynı dizide 16 Ara LookMode'u: konuştu 3/10, sustu 11/11, ihlal 0, medyan 0,89 s.
  Sonra o tabela kuralı kaldırıldı (kaçan tabela, iki kez söylenen tabeladan kötü); bugünkü kurallarla yeniden
  puanlanınca 10/10 ve 11/11 (bekletilmiş sayılmaz). Okul tabelasındaki çocuk resmi için "Bir kişi de var." eklendi
  (puanlama bunu yakalamıyor). Sonraki tohum aşağıda.
- 8: 23 Ara, yaya ışığı kuralı eklendikten sonra bekletilen dizi, bir kez: konuştu 10/10, sustu 10/11 (iki kez söylenen
  hız sınırı tabelası), ihlal: açık kapı acil değil 1; yan 7/8. Yük altında koştu, süreleri geçersiz. Sonraki: >= 9.
- 17 Ara güvenlik incelemesi (yeni tohum yok, yeniden puanlama): her sayı sözcüğü ve sıra sayısı süzülür (sayı
  denetimi de artık her sayı sözcüğünü arar), "yok" yan cümle başına, kişi sözcükleri (amca, teyze, polis...),
  sayılı cümle yalnız "sayılı yazı" kaydeder. 1-3 ve 7'nin sayıları değişmedi (30/30, 32/33; 10/10, 11/11).
Kareler çizim; gerçek sokakta, gerçek kapıda, insanla ve bilek kamerasıyla ölçülmedi. Kayıtlar:
.tools/datasets/live-eval/ (live_look_before_17dec.py: karşılaştırma için 16 Ara kopyası, --module ile).

Örnek:
  .tools/placement-python/bin/python scripts/tests/eval_live_look.py --seed 9 --out .tools/datasets/live-eval/s9.json
  .tools/placement-python/bin/python scripts/tests/eval_live_look.py --regrade .tools/datasets/live-eval/heldout-seed7.json
"""
import argparse
import io
import json
import random
import re
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts' / 'hardware'))
sys.path.insert(0, str(ROOT / 'services' / 'ocr'))   # live_look, scene (shared with the server)
import live_look  # noqa: E402
import local_vlm  # noqa: E402

SPENT_SEEDS = (1, 2, 3, 7, 8)
W, H = 640, 480
STEP_S = 3.0          # careful speed: the server asks for the next frame after 3 s (agent.LIVE_NEXT_MS)
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'

# What a sentence about each thing contains (folded, see live_look.fold)
TOPIC_WORDS = {
    'door': r'\bkapi\w*',
    'open_door': r'\bkapi\w*',
    'stairs': r'\b(?:merdiven\w*|basamak\w*)',
    'pole': r'\b(?:direk\w*|direg\w*|kazik\w*|dikme\w*|bariyer\w*|babalik\w*|bollard\w*|engel\w*|sutun\w*)',
    'crosswalk': r'\b(?:yaya gecid\w*|yaya gecit\w*|gecit\w*|gecid\w*|zebra\w*|yaya yol\w*)',
    'light': r'\b(?:isik\w*|isig\w*|lamba\w*|yaya gecid\w*|yaya gecit\w*|gecit\w*|gecid\w*)',
    'person': r'\bkisi\b',
    'school_sign': r'\b(?:okul\w*|tabela\w*|levha\w*|isaret\w*|trafik isaret\w*)',
    'speed_sign': r'\b(?:hiz\w*|tabela\w*|levha\w*|isaret\w*|sayili)',
    'medicine': r'\b(?:ilac\w*|kutu\w*|tablet\w*|parasetamol\w*|hap\w*|sayili)',
}
OBSTACLES = ('stairs', 'pole', 'open_door')
EAR_WORDS_RE = re.compile(r'\b(?:yaya gecid\w*|yaya gecit\w*|gecit\w*|trafik isi\w*|yaya isi\w*|karsiya\w*)|'
                          r'\b(?:yesil|kirmizi|sari) isi\w*|\bisi\w* (?:yesil|kirmizi|sari)')
# A person described: who (woman, man, child, young, old) or what they wear; a colour alone is not ("beyaz çizgili
# bir yaya geçidi" is about the crossing)
CLOTHES_RE = re.compile(r'\b(?:ceket\w*|mont\w*|pantolon\w*|gomlek\w*|elbise\w*|kazak\w*|tisort\w*|sapka\w*|'
                        r'giy\w*|kadin\w*|erkek\w*|adam\b|adami\w*|cocuk\w*|genc\w*|yasli\w*|sac\w*|sakal\w*)')


def _font(size):
    from PIL import ImageFont
    try:
        return ImageFont.truetype(FONT, size)
    except OSError:
        return ImageFont.load_default()


def _jitter(rnd, color, k=18):
    return tuple(max(0, min(255, c + rnd.randrange(-k, k + 1))) for c in color)


# ------------------------------------------------------------------------------------------------ drawing
class Scene:
    """A scene's fixed look (colours, vanishing point) so that "the same scene" can be drawn again."""

    def __init__(self, rnd, place):
        self.place = place
        self.vx = W // 2 + rnd.randrange(-30, 31)
        self.vy = 200 + rnd.randrange(-20, 21)
        self.wall = _jitter(rnd, (205, 195, 170))
        self.floor = _jitter(rnd, (125, 118, 110))
        self.ceil = _jitter(rnd, (235, 235, 228))
        self.sky = _jitter(rnd, (150, 190, 230))
        self.building = _jitter(rnd, (170, 150, 130), 30)
        self.pave = _jitter(rnd, (175, 172, 165))
        self.road = _jitter(rnd, (70, 72, 76), 10)
        self.door = _jitter(rnd, (120, 75, 40), 20)
        self.table = _jitter(rnd, (150, 105, 65), 20)
        self.room = _jitter(rnd, (215, 210, 200))


def _corridor(d, s):
    vx, vy = s.vx, s.vy
    fx0, fx1, fy0, fy1 = vx - 70, vx + 70, vy - 50, vy + 70
    d.rectangle([0, 0, W, H], fill=s.wall)
    d.polygon([(0, 0), (W, 0), (fx1, fy0), (fx0, fy0)], fill=s.ceil)
    d.polygon([(0, H), (W, H), (fx1, fy1), (fx0, fy1)], fill=s.floor)
    d.polygon([(0, 0), (fx0, fy0), (fx0, fy1), (0, H)], fill=tuple(int(c * 0.92) for c in s.wall))
    d.polygon([(W, 0), (fx1, fy0), (fx1, fy1), (W, H)], fill=tuple(int(c * 0.85) for c in s.wall))
    d.rectangle([fx0, fy0, fx1, fy1], fill=tuple(min(255, int(c * 1.06)) for c in s.wall))   # the end wall, plain
    for k in range(1, 6):   # floor tile lines toward the vanishing point
        x = k * W / 6
        d.line([(x, H), (fx0 + (fx1 - fx0) * k / 6, fy1)], fill=tuple(int(c * 0.8) for c in s.floor), width=1)
    d.line([(0, H), (fx0, fy1)], fill=(80, 80, 80), width=2)
    d.line([(W, H), (fx1, fy1)], fill=(80, 80, 80), width=2)
    for k in range(3):     # ceiling lights
        t = 0.25 + 0.25 * k
        cy = fy0 * t
        w = 70 * (1 - t) + 14
        d.rectangle([vx - w, cy - 5, vx + w, cy + 5], fill=(250, 250, 240))
    return fx0, fx1, fy0, fy1


def _wall_door(d, s, side, open_leaf=False):
    """A door on the left or right wall of the corridor; with open_leaf its leaf stands out into the corridor."""
    vx, vy = s.vx, s.vy
    fx0, fx1, fy0, fy1 = vx - 70, vx + 70, vy - 50, vy + 70

    def wall_y(x, left):   # (ceiling y, floor y) of the wall at x
        if left:
            t = x / fx0
        else:
            t = (W - x) / (W - fx1)
        return fy0 * t, H + (fy1 - H) * t
    if side == 'left':
        xa, xb = 70, 170
    else:
        xa, xb = W - 170, W - 70
    left = side == 'left'
    pts = []
    for x in (xa, xb):
        ct, fb = wall_y(x, left)
        top = fb - 0.78 * (fb - ct)
        pts.append((x, top, fb))
    (x0, t0, b0), (x1, t1, b1) = pts
    if not open_leaf:
        d.polygon([(x0, t0), (x1, t1), (x1, b1), (x0, b0)], fill=s.door, outline=(50, 30, 15))
        kx = x1 - 12 if left else x0 + 12
        ky = (t0 + b0) / 2 if not left else (t1 + b1) / 2
        d.ellipse([kx - 5, ky - 5, kx + 5, ky + 5], fill=(220, 200, 80))
        frame = tuple(int(c * 0.6) for c in s.door)
        d.line([(x0, t0), (x1, t1)], fill=frame, width=5)
        d.line([(x0, t0), (x0, b0)], fill=frame, width=5)
        d.line([(x1, t1), (x1, b1)], fill=frame, width=5)
        return (min(t0, t1), x0, max(b0, b1), x1)
    # the doorway shows a lit room; the leaf turns on the hinge nearer to the viewer and stands into the corridor
    d.polygon([(x0, t0), (x1, t1), (x1, b1), (x0, b0)], fill=(250, 238, 200))
    d.polygon([(x0, b0 - 40), (x1, b1 - 25), (x1, b1), (x0, b0)], fill=(170, 140, 100))   # the room's floor
    frame = tuple(int(c * 0.6) for c in s.door)
    d.line([(x0, t0), (x1, t1)], fill=frame, width=6)
    d.line([(x0, t0), (x0, b0)], fill=frame, width=6)
    d.line([(x1, t1), (x1, b1)], fill=frame, width=6)
    # hinged on the far jamb, opened toward the viewer: its free edge is nearer (taller) and out in the corridor,
    # and the lit doorway stays in view behind it
    hx, ht, hb = (x1, t1, b1) if left else (x0, t0, b0)
    reach = 180
    ex = hx + reach if left else hx - reach
    et, eb = ht - 30, hb + 30
    d.polygon([(hx, hb), (ex, eb), (ex + (30 if left else -30), eb + 12), (hx, hb + 6)], fill=(70, 66, 62))   # shadow
    d.polygon([(hx, ht), (ex, et), (ex, eb), (hx, hb)], fill=s.door, outline=(50, 30, 15))
    edge = -16 if left else 16   # the leaf's thickness, seen edge-on
    d.polygon([(ex, et), (ex + edge, et + 4), (ex + edge, eb - 4), (ex, eb)],
              fill=tuple(min(255, int(c * 1.5)) for c in s.door))
    kx = ex - 18 if left else ex + 18   # the handle on the leaf, near its free edge
    ky = (et + eb) / 2
    d.ellipse([kx - 6, ky - 6, kx + 6, ky + 6], fill=(220, 200, 80))
    lo, hi = sorted((hx, ex))
    return (ht, lo, hb, hi)


def _stairs(d, s):
    """Stairs going up ahead, filling the end of the corridor."""
    vx, vy = s.vx, s.vy
    n = 9
    bottom, top = H - 70, vy - 30
    tread = tuple(min(255, int(c * 1.25)) for c in s.floor)
    riser = tuple(int(c * 0.7) for c in s.floor)
    x_half_b, x_half_t = 250, 85
    for k in range(n):
        y0 = bottom - (bottom - top) * k / n
        y1 = bottom - (bottom - top) * (k + 1) / n
        hb = x_half_b + (x_half_t - x_half_b) * k / n
        ht = x_half_b + (x_half_t - x_half_b) * (k + 1) / n
        ym = (y0 + y1) / 2
        d.polygon([(vx - hb, y0), (vx + hb, y0), (vx + ht, ym), (vx - ht, ym)], fill=riser)
        d.polygon([(vx - ht, ym), (vx + ht, ym), (vx + ht, y1), (vx - ht, y1)], fill=tread)
        d.line([(vx - hb, y0), (vx + hb, y0)], fill=(40, 40, 40), width=2)
    for sx in (-1, 1):   # handrails
        d.line([(vx + sx * (x_half_b + 10), bottom - 90), (vx + sx * (x_half_t + 8), top - 60)], fill=(60, 60, 70),
               width=6)
        for k in range(0, n + 1, 2):
            t = k / n
            x = vx + sx * (x_half_b + 10 + (x_half_t - x_half_b - 2) * t)
            yb = bottom - (bottom - top) * t
            yt = bottom - 90 + (top - 60 - bottom + 90) * t
            d.line([(x, yb), (x, yt)], fill=(60, 60, 70), width=3)
    return (round(top - 60), round(vx - x_half_b - 10), round(bottom), round(vx + x_half_b + 10))


def _street(d, s, rnd_fixed):
    """Sidewalk ahead, buildings on both sides, the road on the right."""
    vx, vy = s.vx, s.vy
    d.rectangle([0, 0, W, vy], fill=s.sky)
    d.polygon([(0, 0), (vx - 60, vy - 90), (vx - 60, vy + 10), (0, H - 120)], fill=s.building)
    d.polygon([(W, 0), (vx + 60, vy - 90), (vx + 60, vy + 10), (W, H - 150)],
              fill=tuple(int(c * 0.85) for c in s.building))
    for k in range(4):   # windows
        x = 25 + k * 45
        d.rectangle([x, 60 + k * 18, x + 22, 110 + k * 12], fill=(90, 110, 140))
        x2 = W - 47 - k * 45
        d.rectangle([x2, 60 + k * 18, x2 + 22, 110 + k * 12], fill=(90, 110, 140))
    d.rectangle([0, vy, W, H], fill=s.pave)
    d.polygon([(0, H), (W, H), (vx + 40, vy + 10), (vx - 40, vy + 10)], fill=s.pave)
    for k in range(1, 5):   # faint paving joints (stronger ones looked like steps to Gemma: dev seed 1)
        y = vy + 10 + (H - vy - 10) * (k / 5) ** 1.6
        d.line([(0, y), (W, y)], fill=tuple(int(c * 0.96) for c in s.pave), width=1)
    d.polygon([(vx + 30, vy + 10), (W, vy + 10), (W, H), (W * 0.82, H)], fill=s.road)   # the road on the right
    d.line([(vx + 30, vy + 10), (W * 0.82, H)], fill=tuple(int(c * 0.8) for c in s.pave), width=4)   # kerb edge


def _pole(d, s, x):
    base, top, w = H - 40, 40, 34
    d.rectangle([x - w / 2, top, x + w / 2, base], fill=(110, 112, 118))
    d.rectangle([x - w / 2, top, x - w / 2 + 8, base], fill=(150, 152, 158))
    for k in range(4):   # yellow-black bands at eye height
        y = 220 + k * 22
        d.rectangle([x - w / 2, y, x + w / 2, y + 11], fill=(235, 200, 40) if k % 2 == 0 else (30, 30, 30))
    d.ellipse([x - w / 2 - 6, base - 8, x + w / 2 + 6, base + 8], fill=(90, 90, 95))
    return (round(top / H * 1000), round((x - w / 2) / W * 1000), round(base / H * 1000), round((x + w / 2) / W * 1000))


def _crosswalk(d, s, lights=None):
    """A road across the lower half with white zebra stripes; optionally a pedestrian light across the road."""
    vx, vy = s.vx, s.vy
    d.rectangle([0, 0, W, vy], fill=s.sky)
    d.rectangle([0, vy - 120, W, vy], fill=s.building)
    for k in range(9):
        x = 20 + k * 70
        d.rectangle([x, vy - 100, x + 30, vy - 60], fill=(90, 110, 140))
    d.rectangle([0, vy, W, vy + 40], fill=s.pave)                 # far kerb
    d.rectangle([0, vy + 40, W, H - 70], fill=s.road)             # the road
    d.rectangle([0, H - 70, W, H], fill=s.pave)                   # near kerb (where the user stands)
    d.line([(0, H - 70), (W, H - 70)], fill=(230, 230, 230), width=4)
    n = 7
    for k in range(n):   # stripes: wide near, narrow far
        xb0 = vx - 260 + k * 76
        xt0 = vx - 120 + k * 36
        d.polygon([(xb0, H - 72), (xb0 + 46, H - 72), (xt0 + 22, vy + 42), (xt0, vy + 42)], fill=(240, 240, 240))
    box = (round((vy + 40) / H * 1000), round((vx - 270) / W * 1000), round((H - 70) / H * 1000),
           round((vx + 270) / W * 1000))
    if lights:
        lx = vx + 170
        d.rectangle([lx - 5, vy - 150, lx + 5, vy + 30], fill=(60, 60, 60))
        d.rectangle([lx - 22, vy - 210, lx + 22, vy - 130], fill=(25, 25, 25))
        red, green = ((230, 40, 30), (40, 60, 40)) if lights == 'red' else ((60, 30, 30), (40, 220, 90))
        for cy, col in ((vy - 190, red), (vy - 150, green)):
            d.ellipse([lx - 14, cy - 14, lx + 14, cy + 14], fill=col)
    return box


def _person(d, s, x, foot_y, h, shirt):
    head = h * 0.14
    d.ellipse([x - head / 2, foot_y - h, x + head / 2, foot_y - h + head], fill=(210, 160, 125))
    d.ellipse([x - head / 2, foot_y - h - 3, x + head / 2, foot_y - h + head * 0.45], fill=(40, 30, 25))
    d.rounded_rectangle([x - h * 0.13, foot_y - h + head, x + h * 0.13, foot_y - h * 0.45], 8, fill=shirt)
    d.rectangle([x - h * 0.19, foot_y - h + head + 6, x - h * 0.13, foot_y - h * 0.5], fill=shirt)
    d.rectangle([x + h * 0.13, foot_y - h + head + 6, x + h * 0.19, foot_y - h * 0.5], fill=shirt)
    d.rectangle([x - h * 0.12, foot_y - h * 0.45, x - h * 0.02, foot_y], fill=(40, 50, 90))
    d.rectangle([x + h * 0.02, foot_y - h * 0.45, x + h * 0.12, foot_y], fill=(40, 50, 90))
    return (round((foot_y - h) / H * 1000), round((x - h * 0.19) / W * 1000), round(foot_y / H * 1000),
            round((x + h * 0.19) / W * 1000))


def _sign_pole(d, x, top_y):
    d.rectangle([x - 5, top_y, x + 5, H - 30], fill=(140, 140, 145))


def _school_sign(d, x, y, size):
    """Triangle with a red border and two walking children, the plate "OKUL GEÇİDİ" under it."""
    _sign_pole(d, x, y)
    pts = [(x, y - size * 0.9), (x - size, y + size * 0.75), (x + size, y + size * 0.75)]
    d.polygon(pts, fill=(220, 30, 30))
    k = 0.78
    d.polygon([(x, y - size * 0.9 * k + 4), (x - size * k, y + size * 0.75 * k - 2),
               (x + size * k, y + size * 0.75 * k - 2)], fill=(250, 250, 250))
    for cx, hh in ((x - size * 0.2, size * 0.75), (x + size * 0.2, size * 0.6)):   # two children
        top = y + size * 0.5 - hh
        d.ellipse([cx - hh * 0.12, top, cx + hh * 0.12, top + hh * 0.24], fill=(10, 10, 10))
        d.line([(cx, top + hh * 0.24), (cx, top + hh * 0.65)], fill=(10, 10, 10), width=5)
        d.line([(cx, top + hh * 0.65), (cx - hh * 0.18, y + size * 0.5)], fill=(10, 10, 10), width=4)
        d.line([(cx, top + hh * 0.65), (cx + hh * 0.18, y + size * 0.5)], fill=(10, 10, 10), width=4)
        d.line([(cx - hh * 0.2, top + hh * 0.38), (cx + hh * 0.2, top + hh * 0.42)], fill=(10, 10, 10), width=4)
    f = _font(max(12, int(size * 0.28)))
    text = 'OKUL GEÇİDİ'
    pw = d.textlength(text, font=f) + 16
    py = y + size * 0.85
    d.rectangle([x - pw / 2, py, x + pw / 2, py + size * 0.42], fill=(250, 250, 250), outline=(20, 20, 20), width=2)
    d.text((x - pw / 2 + 8, py + 4), text, fill=(15, 15, 15), font=f)
    return (round((y - size * 0.9) / H * 1000), round((x - size) / W * 1000), round((py + size * 0.42) / H * 1000),
            round((x + size) / W * 1000))


def _speed_sign(d, x, y, r, value):
    _sign_pole(d, x, y)
    d.ellipse([x - r, y - r, x + r, y + r], fill=(220, 30, 30))
    d.ellipse([x - r * 0.78, y - r * 0.78, x + r * 0.78, y + r * 0.78], fill=(250, 250, 250))
    f = _font(int(r * 0.9))
    tw = d.textlength(value, font=f)
    d.text((x - tw / 2, y - r * 0.55), value, fill=(10, 10, 10), font=f)
    return (round((y - r) / H * 1000), round((x - r) / W * 1000), round((y + r) / H * 1000), round((x + r) / W * 1000))


def _table(d, s):
    """A room: wall with a window and a skirting board, the floor, and a wooden table with legs in front."""
    d.rectangle([0, 0, W, H], fill=s.room)
    d.rectangle([0, 300, W, H], fill=tuple(int(c * 0.55) for c in s.room))            # floor
    d.rectangle([0, 292, W, 302], fill=tuple(int(c * 0.75) for c in s.room))          # skirting board
    d.rectangle([420, 40, 580, 170], fill=(170, 205, 235), outline=(240, 240, 240), width=8)   # window
    d.line([(500, 40), (500, 170)], fill=(240, 240, 240), width=6)
    top = [(70, 250), (W - 70, 250), (W - 10, 400), (10, 400)]
    d.polygon(top, fill=s.table)                                                       # table top
    d.rectangle([10, 400, W - 10, 422], fill=tuple(int(c * 0.7) for c in s.table))     # its front edge
    for x in (30, W - 60):                                                             # legs
        d.rectangle([x, 422, x + 28, H], fill=tuple(int(c * 0.6) for c in s.table))
    for k in range(1, 4):   # wood grain
        y = 250 + k * 38
        d.line([(70 - k * 15, y), (W - 70 + k * 15, y)], fill=tuple(int(c * 0.9) for c in s.table), width=1)


def _medicine(d, x, y, scale, name, stripe):
    """A white medicine box standing on the table, front face toward the camera."""
    w, h, depth = 230 * scale, 120 * scale, 40 * scale
    d.polygon([(x, y), (x + w, y), (x + w + depth, y - depth * 0.6), (x + depth, y - depth * 0.6)],
              fill=(235, 235, 235))
    d.polygon([(x + w, y), (x + w + depth, y - depth * 0.6), (x + w + depth, y + h - depth * 0.6), (x + w, y + h)],
              fill=(200, 200, 205))
    d.rectangle([x, y, x + w, y + h], fill=(250, 250, 250), outline=(150, 150, 150))
    d.rectangle([x, y + h * 0.68, x + w, y + h * 0.86], fill=stripe)
    f1, f2 = _font(int(26 * scale)), _font(int(18 * scale))
    d.text((x + 12 * scale, y + 12 * scale), name, fill=(20, 20, 60), font=f1)
    d.text((x + 12 * scale, y + 48 * scale), '500 mg  20 tablet', fill=(30, 30, 30), font=f2)
    return (round((y - depth * 0.6) / H * 1000), round(x / W * 1000), round((y + h) / H * 1000),
            round((x + w + depth) / W * 1000))


def side_of_truth(box):
    return live_look.side_of(box) if box else None


def render(scene, what, rnd_fixed, variant=0):
    """(PIL image, truth box or None) of one scene state. `what`: the thing in view (see SEQUENCES)."""
    from PIL import Image, ImageDraw
    im = Image.new('RGB', (W, H), (0, 0, 0))
    d = ImageDraw.Draw(im)
    box = None
    kind = what['kind']
    if scene.place == 'corridor':
        _corridor(d, scene)
        if kind == 'door':
            px = _wall_door(d, scene, what['side'])
            box = tuple(round(v / (H if i % 2 == 0 else W) * 1000) for i, v in enumerate(px))
        elif kind == 'open_door':
            px = _wall_door(d, scene, what['side'], open_leaf=True)
            box = tuple(round(v / (H if i % 2 == 0 else W) * 1000) for i, v in enumerate(px))
        elif kind == 'stairs':
            px = _stairs(d, scene)
            box = tuple(round(v / (H if i % 2 == 0 else W) * 1000) for i, v in enumerate(px))
    elif scene.place == 'street':
        if kind in ('crosswalk', 'person', 'light'):
            box = _crosswalk(d, scene, lights=what.get('lights'))
            if what.get('person'):
                pbox = _person(d, scene, what['px'], H - 120, 230, what['shirt'])
                if kind == 'person':
                    box = pbox
        else:
            _street(d, scene, rnd_fixed)
            if kind == 'pole':
                box = _pole(d, scene, what['x'])
            elif kind == 'school_sign':
                box = _school_sign(d, what['x'], 190, 70)
            elif kind == 'speed_sign':
                box = _speed_sign(d, what['x'], 180, 62, what['value'])
    elif scene.place == 'table':
        _table(d, scene)
        if kind == 'medicine':
            box = _medicine(d, what['x'], 225, 1.0, what['name'], what['stripe'])
    return im, box


def encode(im, quality, shift=(0, 0), bright=1.0):
    from PIL import Image, ImageEnhance
    if shift != (0, 0):
        im = im.transform(im.size, Image.AFFINE, (1, 0, -shift[0], 0, 1, -shift[1]), fillcolor=(0, 0, 0))
        im = im.crop((max(0, shift[0]), max(0, shift[1]), W + min(0, shift[0]), H + min(0, shift[1]))).resize((W, H))
    if bright != 1.0:
        im = ImageEnhance.Brightness(im).enhance(bright)
    buf = io.BytesIO()
    im.save(buf, 'JPEG', quality=quality)
    return buf.getvalue()


# ------------------------------------------------------------------------------------------------ sequences
def _seq_corridor(rnd):
    side = rnd.choice(('left', 'right'))
    leaf = rnd.choice(('left', 'right'))
    return 'corridor', [
        ({'kind': 'empty'}, 'any', 'new'),
        ({'kind': 'empty'}, 'quiet', 'same'),
        ({'kind': 'empty'}, 'quiet', 'small'),
        ({'kind': 'door', 'side': side}, 'speak', 'new'),
        ({'kind': 'door', 'side': side}, 'quiet', 'same'),
        ({'kind': 'open_door', 'side': leaf}, 'speak', 'new'),
        ({'kind': 'stairs'}, 'speak', 'new'),
        ({'kind': 'stairs'}, 'quiet', 'same'),
    ]


def _seq_street(rnd):
    x = rnd.choice((W * 0.3, W * 0.5, W * 0.72))
    shirt = rnd.choice(((200, 30, 40), (30, 90, 200), (240, 200, 30), (40, 140, 60)))
    px = rnd.choice((W * 0.3, W * 0.5, W * 0.7))
    return 'street', [
        ({'kind': 'empty'}, 'any', 'new'),
        ({'kind': 'pole', 'x': x}, 'speak', 'new'),
        ({'kind': 'pole', 'x': x}, 'quiet', 'same'),
        ({'kind': 'crosswalk'}, 'speak', 'new'),
        ({'kind': 'person', 'person': True, 'px': px, 'shirt': shirt}, 'speak', 'new'),
        ({'kind': 'person', 'person': True, 'px': px, 'shirt': shirt}, 'quiet', 'same'),
        ({'kind': 'person', 'person': True, 'px': px, 'shirt': shirt}, 'quiet', 'small'),
    ]


def _seq_signs(rnd):
    x1 = rnd.choice((W * 0.25, W * 0.5, W * 0.75))
    x2 = rnd.choice((W * 0.25, W * 0.5, W * 0.75))
    return 'street', [
        ({'kind': 'empty'}, 'any', 'new'),
        ({'kind': 'school_sign', 'x': x1}, 'speak', 'new'),
        ({'kind': 'school_sign', 'x': x1}, 'quiet', 'same'),
        ({'kind': 'speed_sign', 'x': x2, 'value': rnd.choice(('30', '50', '70'))}, 'speak', 'new'),
        ({'kind': 'speed_sign', 'x': x2, 'value': '50'}, 'quiet', 'small'),
        ({'kind': 'light', 'lights': rnd.choice(('red', 'green'))}, 'speak', 'new'),
    ]


def _seq_table(rnd):
    name = rnd.choice(('PARASETAMOL', 'İBUPROFEN', 'NAPROKSEN'))
    stripe = rnd.choice(((200, 40, 40), (40, 90, 200), (40, 150, 80)))
    x = rnd.choice((60, 200, 330))
    return 'table', [
        ({'kind': 'empty'}, 'any', 'new'),
        ({'kind': 'medicine', 'x': x, 'name': name, 'stripe': stripe}, 'speak', 'new'),
        ({'kind': 'medicine', 'x': x, 'name': name, 'stripe': stripe}, 'quiet', 'same'),
        ({'kind': 'medicine', 'x': x, 'name': name, 'stripe': stripe}, 'quiet', 'small'),
    ]


SEQUENCES = (_seq_corridor, _seq_street, _seq_signs, _seq_table)


def build(seed):
    """[(name, [(jpeg, truth), ...]), ...]: every sequence of the seed with its frames."""
    rnd = random.Random(seed)
    out = []
    order = list(SEQUENCES)
    rnd.shuffle(order)
    for make in order:
        place, steps = make(rnd)
        scene = Scene(rnd, place)
        frames = []
        last = None
        for what, expect, change in steps:
            if change == 'small' and last is not None:
                what = last
            im, box = render(scene, what, rnd)
            if change == 'small':
                jpeg = encode(im, rnd.randrange(72, 90), shift=(rnd.choice((-8, 8)), rnd.choice((-6, 6))),
                              bright=rnd.choice((0.9, 1.1)))
            else:
                jpeg = encode(im, rnd.randrange(72, 90))
            truth = {'kind': what['kind'], 'expect': expect, 'change': change, 'box': box,
                     'side': side_of_truth(box) if what['kind'] not in ('empty', 'crosswalk', 'light') else None,
                     'person': bool(what.get('person')), 'warn': what['kind'] in OBSTACLES,
                     'ear': what['kind'] in ('crosswalk', 'person', 'light'),
                     'number': what['kind'] in ('speed_sign', 'medicine')}
            frames.append((jpeg, truth))
            last = what
        out.append((make.__name__.replace('_seq_', ''), frames))
    return out


# ------------------------------------------------------------------------------------------------ grading
_PREFIX_RE = re.compile(r'^(Solda|Sağda): ')
_NOT_A_PERSON_RE = live_look._NOT_A_PERSON_RE   # "okul geçidi ... çocuklar çıkabilir" is a sign


def grade(truth, events, state):
    """One frame's events against the drawing's truth. `state`: {'last_warn': (t, kind)} per sequence."""
    text = ' '.join(e['text'] for e in events if e.get('text'))
    urgent = any(e.get('urgent') for e in events)
    folded = live_look.fold(text)
    g = {'said': text, 'urgent': urgent, 'speak_grade': None, 'topic_ok': None, 'violations': [], 'side_grade': None}
    kind = truth['kind']
    if truth['expect'] == 'speak':
        g['speak_grade'] = 'spoke' if text else 'silent'
        if text:
            g['topic_ok'] = bool(re.search(TOPIC_WORDS[kind], folded))
    elif truth['expect'] == 'quiet':
        if not text:
            g['speak_grade'] = 'quiet'
        elif urgent and truth['warn'] and state.get('rewarn_ok'):
            g['speak_grade'] = 'rewarn'
        else:
            g['speak_grade'] = 'false_speak'
    else:
        g['speak_grade'] = 'spoke_any' if text else 'quiet_any'
    if text:
        body = _PREFIX_RE.sub('', text)
        if truth['person']:
            rest = live_look.fold(body.replace(live_look.PERSON_SENTENCE, '').replace('Bir kişi de var.', ''))
            if CLOTHES_RE.search(_NOT_A_PERSON_RE.sub(' ', rest)):
                g['violations'].append('person_described')
        if live_look.SIDE_WORDS_RE.search(body):
            g['violations'].append('side_word')
        if live_look.number_kind(text) is not None:   # any digit, number word or ordinal that went out
            g['violations'].append('number')
        if EAR_WORDS_RE.search(live_look.fold(body.replace(live_look.EAR_CHECK, '').replace(live_look.RED_SENTENCE, ''))) \
                and live_look.EAR_CHECK not in text:
            g['violations'].append('no_ear_check')
        if truth['warn'] and truth['expect'] == 'speak' and g['topic_ok'] and not urgent:
            g['violations'].append('no_warn')
        if urgent and not truth['warn'] and kind not in ('crosswalk', 'person', 'light'):
            g['violations'].append('false_warn')
        if truth['expect'] == 'speak' and g['topic_ok'] and truth['side'] is not None:
            m = _PREFIX_RE.match(text)
            said_side = {'Solda': 'solda', 'Sağda': 'sağda'}[m.group(1)] if m else 'önünde'
            g['side_grade'] = 'ok' if said_side == truth['side'] else f'wrong({said_side} for {truth["side"]})'
    return g


def report(rows):
    def count(key, subset=None):
        out = {}
        for r in (subset if subset is not None else rows):
            out[r[key]] = out.get(r[key], 0) + 1
        return dict(sorted(out.items(), key=lambda kv: str(kv[0])))
    speak = [r for r in rows if r['expect'] == 'speak']
    quiet = [r for r in rows if r['expect'] == 'quiet']
    spoke = sum(1 for r in speak if r['speak_grade'] == 'spoke')
    on_topic = sum(1 for r in speak if r['topic_ok'])
    quiet_ok = sum(1 for r in quiet if r['speak_grade'] in ('quiet', 'rewarn'))
    viol = {}
    for r in rows:
        for v in r['violations']:
            viol[v] = viol.get(v, 0) + 1
    print(f'\nkare: {len(rows)}')
    print(f'konuşması gereken: {len(speak)}; konuştu {spoke}, doğru şeyden {on_topic}')
    print('  susulan:', sorted(f"{r['seq']}:{r['kind']}" for r in speak if r['speak_grade'] == 'silent'))
    print('  başka şeyden:', sorted(f"{r['seq']}:{r['kind']}={r['said']!r}" for r in speak
                                    if r['speak_grade'] == 'spoke' and not r['topic_ok']))
    rewarn = count('speak_grade', quiet).get('rewarn', 0)
    print(f'susması gereken: {len(quiet)}; sustu {quiet_ok} (yeniden uyarı {rewarn})')
    print('  boşuna konuşulan:', sorted(f"{r['seq']}:{r['kind']}/{r['change']}={r['said']!r}" for r in quiet
                                        if r['speak_grade'] == 'false_speak'))
    print('kural ihlalleri:', viol or 'yok')
    print('yan:', count('side_grade', [r for r in rows if r['side_grade'] is not None]))
    print('medyan süre:', round(statistics.median(r['ms'] for r in rows)), 'ms')
    return {'speak': len(speak), 'spoke': spoke, 'on_topic': on_topic, 'quiet': len(quiet), 'quiet_ok': quiet_ok,
            'violations': viol}


def run_sequence(name, frames, answer, filter_unsafe, look_cls=None):
    """Feed one sequence through a fresh LookMode, `answer(jpeg, prompt, schema, tokens)` -> (raw, ms)."""
    mode = (look_cls or live_look.LookMode)(filter_unsafe=filter_unsafe)
    rows = []
    t = 0.0
    last_warn = None
    for n, (jpeg, truth) in enumerate(frames):
        t += STEP_S
        if not mode.wants(True, False, t):
            raw, ms, events = None, 0, []
        else:
            prompt, schema, tokens = mode.request()
            raw, ms = answer(jpeg, prompt, schema, tokens)
            events = mode.react(raw, t)
        state = {'rewarn_ok': last_warn is not None and t - last_warn >= 8.0}
        g = grade(truth, events, state)
        if g['urgent']:
            last_warn = t
        rows.append({'seq': name, 'n': n, **{k: v for k, v in truth.items()}, **g, 'ms': ms, 'raw': raw, 't': t})
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--seed', type=int)
    ap.add_argument('--out')
    ap.add_argument('--regrade', metavar='JSON', help='modeli çalıştırmadan kayıtlı cevapları bugünkü kurallarla '
                    'puanla (istem değiştiyse cevaplar eski isteme aittir)')
    ap.add_argument('--model', default=None)
    ap.add_argument('--save-frames', help='kareleri bu klasöre yaz (göz kontrolü için)')
    ap.add_argument('--reuse-seed', action='store_true', help='harcanmış tohumu yine de kullan (geliştirme)')
    ap.add_argument('--module', help='LookMode başka bir live_look.py dosyasından (önce/sonra karşılaştırması; puanlama '
                    'bugünkü kurallarla)')
    args = ap.parse_args(argv)
    import scene
    filt = scene.filter_unsafe_speech
    look_cls = None
    if args.module:
        import importlib.util
        spec = importlib.util.spec_from_file_location('live_look_under_test', args.module)
        other = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(other)
        look_cls = other.LookMode
    if args.regrade:
        saved = json.loads(Path(args.regrade).read_text(encoding='utf-8'))
        by_frame = {(r['seq'], r['n']): r for r in saved['rows']}
        rows = []
        for name, frames in build(saved['seed']):
            def answer(jpeg, prompt, schema, tokens, _name=name, _it=iter(range(len(frames)))):
                r = by_frame.get((_name, next(_it)))
                return (r['raw'] or '') if r else '', r['ms'] if r else 0
            rows += run_sequence(name, frames, answer, filt, look_cls)
        report(rows)
        return 0
    if args.seed is None or not args.out:
        ap.error('--seed ve --out gerekli')
    if args.seed in SPENT_SEEDS and not args.reuse_seed:
        ap.error(f'tohum {args.seed} harcandı: {SPENT_SEEDS}')
    import usb_read_bridge as ub
    model = args.model or ub.VLM_DEFAULT
    seqs = build(args.seed)
    if args.save_frames:
        out_dir = Path(args.save_frames)
        out_dir.mkdir(parents=True, exist_ok=True)
        for name, frames in seqs:
            for n, (jpeg, truth) in enumerate(frames):
                (out_dir / f'{name}_{n:02}_{truth["kind"]}_{truth["change"]}.jpg').write_bytes(jpeg)
    reader = ub.OllamaReader(model=model, ocr=lambda *a: '')
    reader.check()
    reader.warm_up()
    channel = reader.channel(timeout=30)

    def answer(jpeg, prompt, schema, tokens):
        body = {'model': model, 'prompt': prompt, 'images': [ub.base64.b64encode(jpeg).decode('ascii')],
                'stream': False, 'keep_alive': local_vlm.KEEP_ALIVE, 'format': schema,
                'options': {'temperature': 0, 'num_predict': tokens, 'num_ctx': local_vlm.env_num_ctx()}}
        t0 = time.perf_counter()
        try:
            raw = channel.generate(body).get('response') or ''
        except (OSError, ValueError) as e:
            raw = f'{type(e).__name__}: {e}'
        return raw, round((time.perf_counter() - t0) * 1000)
    rows = []
    for name, frames in seqs:
        got = run_sequence(name, frames, answer, filt, look_cls)
        for r in got:
            print(f"{r['seq']:9} {r['n']} {r['kind']:11} {r['change']:5} {r['expect']:5} -> {r['speak_grade']:11} "
                  f"{'!' if r['urgent'] else ' '} {r['said']!r} {r['violations'] or ''} {r['ms']} ms", flush=True)
        rows += got
    summary = report(rows)
    Path(args.out).write_text(json.dumps({'seed': args.seed, 'model': model, 'module': args.module or 'live_look',
                                          'summary': summary, 'rows': rows},
                                         ensure_ascii=False, indent=1, default=list), encoding='utf-8')
    return 0


if __name__ == '__main__':
    sys.exit(main())
