"""Panel rehberinin (services/ocr/panel_guide.py) yerel Gemma ile ne kadar doğru yön verdiğini ölçer.

Kareler yapay: canlı önizleme boyunda (640x480) çizilmiş tuş takımı (3x4, İPTAL/TAMAM), asansör paneli (Z, 1-9, kat
düğmeleri iki sütun) ya da mikrodalga düğme sütunu (Başlat, Durdur, Isıt, Saat, Buz çöz); arka plan, düğme rengi,
yazı boyu, ±6° dönme, bulanıklık (0 / 1,5 px) ve JPEG kalitesi rastgele. Karelerin çoğunda alttan (bilekten) giren,
ten renginde bir parmak bir düğmenin üzerinde durur; bir kısmında parmak yoktur; bir kısmında aranan düğme panelde
yoktur (Gemma uydurmamalı). Model çağrısı üretimdekiyle aynıdır: PanelMode.request() istemi ve şeması, ModelChannel.

Puanlama (kare başına; üretimde yön ancak iki ardışık karede aynı çıkınca söylenir, burada o süzgeç yok; kesit
denetimi üretimdeki gibi her kutuda yapılır, yalnız aynı yerdeki kutunun sonucunu saklama burada yok):
- hedef: Gemma'nın hedef kutusunun merkezi gerçek düğmenin içinde (%10 pay) mi; panelde olmayan düğmeyi "gördü"
  mü (uydurma).
- parmak: finger_tip() süzgecinden sonra parmak doğru bulundu mu, uyduruldu mu, kaçtı mı; uç gerçek uca yakın mı.
- yön: hedef ve parmak doğruysa söylenecek yön (guide) gerçek kutulardan hesaplananla aynı mı; ters yön (sağ yerine
  sol, yukarı yerine aşağı) ayrıca sayılır. "Bas" (parmak düğmede) ayrıca.

Harcanan tohumlar (bu dizinin kendi tohumları; ses ve tabela ölçümlerinin tohumlarıyla ilgisi yok), 16 Ara 2026,
gemma4:e4b-it-q4_K_M, RTX 3070 Laptop (canlı köprü aynı GPU'daydı), 48 kare:
- 1: geliştirme. İlk istem: istenen ama panelde olmayan "12" için 8 karenin 4'ünde "1" görüldü; yön 17 doğru,
  4 yarı doğru (fazladan sağ/sol), ters yön 0; parmak 30/30, parmaksız 18 karede uydurulan parmak 0. Sonra kodda:
  etiket denetimi (label_matches), yalnız düğmenin dışında kalan eksene söz, under_finger alanı.
- 2: o kurallarla ilk bakış: düğme 33/46 (12 kaçtı: parmak yazının ucunu kapatıyordu, "Isı"), yön 14/14, bir kez
  under_finger'dan yanlış "bas". Sonra kodda: etiketin başı yeter (>= 3 harf, %60), under_finger yalnız "galiba".
  Bu kareler kuralları belirledi: geliştirme sayılır.
- 3: o kurallarla ilk bakış: düğme 33/41, panelde olmayan düğme 7/7 doğru, parmak 33/37 (uydurma 0), yön 21 doğru
  2 yarı 0 ters, "bas" 7/11, düğmede değilken "bas" 1 (uç düğmenin hemen altında, ON_MARGIN 0.15). Sonra ON_MARGIN
  0.0 seçildi (geliştirme tohumlarında fark yoktu; seçim bu tohumu gördükten sonra: geliştirme sayılır).
- 4: son kurallarla ilk kez görülen ölçüm: düğme 33/42 (4 kaçtı, 4 kez komşu düğmenin kutusu verildi), panelde
  olmayan düğme 6/6, parmak 30/31 (uydurma 0/17), yön 18 doğru 1 yarı 0 ters, "bas" 7/10, düğmede değilken "bas" 0,
  bir "galiba" doğru; medyan 1,06 s. Bilinen risk: kutu komşu düğmedeyse (≈10 karede 1) rehber parmağı oraya götürür;
  iki karede aynı çıkma kuralı bu ölçümde yok.
- 1-4 yeniden (17 Ara, geliştirme: kesit denetimi, panel_guide.check_verdict). 16 Ara kurallarıyla yeniden koşu: komşu
  kutu 2/0/3/4 = 9, "bas" 18/33. Önerilen kutu kareden kesilip (%15 pay, 3 kat) hedef söylenmeden okutulunca: komşu
  kutu 0 (9'u da yakalandı; 2'si "okunamadı" ile), doğru kutu elden giden 6 (2'si zaten kaçan "bas"), yön 71 -> 68
  doğru, "bas" 18/33 (değişmedi), düğmede değilken "bas" 0. Kesit çağrısı medyan 217-305 ms; denetimli karenin
  toplamı medyan 1,18-1,48 s (denetimsiz ~1,0-1,1 s). Bu tohumlarda seçilenler: pay ve büyütme (deneme: %10 / %30 /
  %15 x1 / %15 x3), parmak düğmede değilken "okunamadı" kutuyu düşürür.
- 5: o kurallarla ilk kez görülen ölçüm (17 Ara): düğme 30/41 (6 kaçtı, 1 "galiba"), komşu kutu 2 -> 0 (ikisi de
  yakalandı), doğru kutu elden giden 2, yön 20 doğru 0 ters (aynı cevaplar denetimsiz: 21 doğru 1 yarı, komşu 2),
  "bas" 3/9 (denetimsiz 4/9: parmağın altındaki "Başlat" kesitte "sł" okundu, "başka düğme" sayıldı), düğmede
  değilken "bas" 0; medyan 985 ms, kesit 253 ms, denetimli kare toplamı 1,22 s. Sonra kodda: bir sözcük düğmede iki
  harflik parça "okunamadı" sayılır (bu tohum görüldükten sonra seçildi: 5 bundan sonra geliştirme; yeniden
  puanlanınca "bas" 4/9, elden giden doğru kutu 1; geliştirme tohumlarında değişiklik yok). Bu kural için yeni tohum
  ölçülmedi. Sonraki tohum >= 6.
- 17 Ara güvenlik incelemesi (yeni tohum yok, kayıtlı koşular yeniden puanlandı): "evet" yalnız tama yakın eşleşmede
  (ortak başlangıç ve gevşek okuma artık "bilinmez": yalnız parmak düğmedeyken geçer), başarısız kesit çağrısı kutuyu
  hep düşürür. 1-4: komşu kutu 0 (9 yakalandı), elden giden doğru kutu 9 (önce 6), yön 66 doğru (önce 68), "bas"
  18/33 (aynı), yanlış "bas" 0. 5: komşu 0, elden giden 3 (önce 1), yön 20 (önce 21), "bas" 4/9, yanlış "bas" 0.
Gecikmeler paylaşılan GPU'da (canlı köprü 8090'da ve başka çalışmalar aynı Ollama'yı kullanıyordu): şişkin olabilir.
Kareler çizim; gerçek panelde, gerçek parmakla ve bilek kamerasıyla ölçülmedi. Kayıtlar: .tools/datasets/panel-eval/.

Örnek:
  .tools/placement-python/bin/python scripts/tests/eval_panel_guide.py --seed 6 --out .tools/datasets/panel-eval/s6.json
  .tools/placement-python/bin/python scripts/tests/eval_panel_guide.py --regrade .tools/datasets/panel-eval/heldout-seed5.json
"""
import argparse
import io
import json
import math
import random
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts' / 'hardware'))
sys.path.insert(0, str(ROOT / 'services' / 'ocr'))   # live_look, panel_guide (shared with the server)
import live_look  # noqa: E402
import local_vlm  # noqa: E402
import panel_guide  # noqa: E402
import usb_read_bridge as ub  # noqa: E402

SPENT_SEEDS = (1, 2, 3, 4, 5)
W, H = 640, 480
N_FRAMES = 48
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
SKIN = ((224, 172, 140), (198, 134, 96), (141, 85, 54), (241, 194, 170), (110, 70, 45))
PANELS = {
    'keypad': {'cols': 3, 'labels': ['1', '2', '3', '4', '5', '6', '7', '8', '9', 'İPTAL', '0', 'TAMAM']},
    'lift': {'cols': 2, 'labels': ['Z', '1', '2', '3', '4', '5', '6', '7', '8', '9']},
    'oven': {'cols': 1, 'labels': ['Başlat', 'Durdur', 'Isıt', 'Saat', 'Buz çöz']},
}
ABSENT = {'keypad': 'Sil', 'lift': '12', 'oven': 'Izgara'}   # asked for, but not on that panel


def _font(size):
    from PIL import ImageFont
    try:
        return ImageFont.truetype(FONT, size)
    except OSError:
        return ImageFont.load_default()


def draw(rnd, hide_finger=False):
    """(jpeg, item): one frame and its truth in 0..1000 [ymin, xmin, ymax, xmax] boxes. hide_finger: the same picture
    (and the same random numbers) before the finger came in."""
    from PIL import Image, ImageDraw, ImageFilter
    kind = rnd.choice(list(PANELS))
    spec = PANELS[kind]
    labels, cols = spec['labels'], spec['cols']
    rows = (len(labels) + cols - 1) // cols
    bg = tuple(rnd.randrange(80, 200) for _ in range(3))
    im = Image.new('RGB', (W, H), bg)
    d = ImageDraw.Draw(im)
    bw = rnd.randrange(70, 100) if cols > 1 else rnd.randrange(150, 210)
    bh = rnd.randrange(48, 64) if rows > 4 else rnd.randrange(60, 76)
    gap_x, gap_y = rnd.randrange(14, 26), rnd.randrange(10, 20)
    pw, ph = cols * bw + (cols - 1) * gap_x + 40, rows * bh + (rows - 1) * gap_y + 40
    px0 = rnd.randrange(20, max(21, W - pw - 20))
    py0 = rnd.randrange(10, max(11, H - ph - 10))
    plate = tuple(rnd.randrange(30, 90) for _ in range(3))
    d.rounded_rectangle([px0, py0, px0 + pw, py0 + ph], 14, fill=plate)
    key = tuple(rnd.randrange(170, 240) for _ in range(3))
    boxes = {}
    for i, label in enumerate(labels):
        r, c = divmod(i, cols)
        x0, y0 = px0 + 20 + c * (bw + gap_x), py0 + 20 + r * (bh + gap_y)
        d.rounded_rectangle([x0, y0, x0 + bw, y0 + bh], 9, fill=key)
        f = _font(26 if len(label) <= 2 else 17)
        tw = d.textlength(label, font=f)
        d.text((x0 + bw / 2 - tw / 2, y0 + bh / 2 - 14), label, fill=(15, 15, 15), font=f)
        boxes[label] = (x0, y0, x0 + bw, y0 + bh)
    absent = rnd.random() < 0.15
    goal = ABSENT[kind] if absent else rnd.choice(labels)
    finger = rnd.random() < 0.75
    tip_px = None
    on_target = False
    if finger:
        on_target = not absent and rnd.random() < 0.3
        at = goal if on_target else rnd.choice([lb for lb in labels if lb != goal])
        x0, y0, x1, y1 = boxes[at]
        tx = (x0 + x1) / 2 + rnd.uniform(-0.2, 0.2) * (x1 - x0)
        ty = (y0 + y1) / 2 + rnd.uniform(-0.2, 0.2) * (y1 - y0)
        fw = rnd.randrange(30, 46)
        skin = rnd.choice(SKIN)
        if not hide_finger:
            d.rounded_rectangle([tx - fw / 2, ty - fw / 4, tx + fw / 2, H + 60], fw // 2, fill=skin)
            nail = tuple(min(255, v + 30) for v in skin)
            d.ellipse([tx - fw / 3, ty - fw / 5, tx + fw / 3, ty + fw / 2.2], fill=nail)
        tip_px = (ty - fw / 4, tx)
    angle = rnd.uniform(-6, 6)
    im = im.rotate(angle, resample=Image.BICUBIC, fillcolor=bg)
    blur = rnd.choice((0.0, 1.5))
    if blur:
        im = im.filter(ImageFilter.GaussianBlur(blur))
    buf = io.BytesIO()
    im.save(buf, 'JPEG', quality=rnd.randrange(70, 92))

    th = math.radians(angle)   # PIL turns the picture counter-clockwise about its centre: the truth turns with it

    def turn(x, y):
        cx, cy = W / 2, H / 2
        return (cx + (x - cx) * math.cos(th) + (y - cy) * math.sin(th),
                cy - (x - cx) * math.sin(th) + (y - cy) * math.cos(th))

    def norm(box):   # the button's turned centre with its own size (a few degrees: close enough to grade)
        x0, y0, x1, y1 = box
        cx, cy = turn((x0 + x1) / 2, (y0 + y1) / 2)
        hw, hh = (x1 - x0) / 2, (y1 - y0) / 2
        return (round((cy - hh) / H * 1000), round((cx - hw) / W * 1000), round((cy + hh) / H * 1000),
                round((cx + hw) / W * 1000))
    tip = None
    if tip_px is not None:
        tx, ty = turn(tip_px[1], tip_px[0])
        tip = (round(ty / H * 1000), round(tx / W * 1000))
    item = {'kind': kind, 'goal': goal, 'absent': absent, 'finger': finger, 'on_target': on_target,
            'target': None if absent else norm(boxes[goal]), 'angle': round(angle, 1), 'blur': blur, 'tip': tip}
    return buf.getvalue(), item


def build(seed):
    rnd = random.Random(seed)
    return [draw(rnd) for _ in range(N_FRAMES)]


def build_pairs(seed):
    """(frame before the finger came in, seen from a slightly moved camera; the same frame as build(seed); item)."""
    from PIL import Image
    rnd, hand = random.Random(seed), random.Random(1000 + seed)
    out = []
    for _ in range(N_FRAMES):
        state = rnd.getstate()
        jpeg, item = draw(rnd)
        before = random.Random()
        before.setstate(state)
        with Image.open(io.BytesIO(draw(before, hide_finger=True)[0])) as im:
            im = im.convert('RGB')
            im = im.rotate(hand.uniform(-1.5, 1.5), resample=Image.BICUBIC, fillcolor=im.getpixel((2, 2)),
                           translate=(hand.randint(-40, 40), hand.randint(-30, 30)))
            buf = io.BytesIO()
            im.save(buf, 'JPEG', quality=80)
        out.append((buf.getvalue(), jpeg, item))
    return out


def _inside(point, box, pad=0.10):
    y, x = point
    y0, x0, y1, x1 = box
    py, px = (y1 - y0) * pad, (x1 - x0) * pad
    return y0 - py <= y <= y1 + py and x0 - px <= x <= x1 + px


def _words(guide):
    state, words = guide
    return state, frozenset(w for w in words.replace('biraz ', '').split(' ve ') if w)


_OPPOSITE = {'yukarı': 'aşağı', 'aşağı': 'yukarı', 'sağa': 'sola', 'sola': 'sağa'}


def _box_grade(item, box):
    cy, cx = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    return 'ok' if _inside((cy, cx), item['target']) else 'wrong_button'


def grade(item, data, check=None):
    """One frame judged as the guide judges it (panel_guide.read_frame, with the cut-out check when `check` is
    given) against the drawing's truth."""
    proposed = {}

    def checked(box):
        proposed['box'] = box
        return check(box)
    return grade_frame(item, panel_guide.read_frame(data, item['goal'], checked if check is not None else None),
                       proposed.get('box'))


def grade_frame(item, f, proposed=None):
    seen, tip = f['target'], f['tip']
    g = {'target_grade': None, 'finger_grade': None, 'direction': None, 'gemma_tip': tip, 'check': f['check']}
    if f['rejected']:   # the cut-out check took the box away: was it the neighbour (caught) or the right one (lost)?
        if item['absent']:
            g['target_grade'] = 'checked_out_invented'
        else:
            g['target_grade'] = 'checked_out_' + _box_grade(item, proposed)
    elif item['absent']:
        g['target_grade'] = 'invented' if seen else 'ok_absent'
    elif seen is None:
        g['target_grade'] = 'hidden_on' if f['state'] == 'on' else 'missed'
    else:
        g['target_grade'] = _box_grade(item, seen)
    if not item['finger']:
        g['finger_grade'] = 'invented' if tip is not None else 'ok_absent'
    elif tip is None:
        g['finger_grade'] = 'missed'
    else:
        dy, dx = abs(tip[0] - item['tip'][0]), abs(tip[1] - item['tip'][1])
        g['finger_grade'] = 'ok' if dy <= 90 and dx <= 70 else 'far'
    if f['state'] == 'on' and seen is None:   # only "galiba ... üzerinde" (hedged, not "bas") from the label under it
        g['direction'] = 'hedged_ok' if item['on_target'] else 'hedged_wrong'
        g['want'], g['got'] = (['bas'] if item['on_target'] else ['?']), ['galiba']
    elif g['target_grade'] == 'ok' and g['finger_grade'] == 'ok':
        want = _words(panel_guide.guide(item['target'], item['tip']))
        got = _words((f['state'], f['words']))
        if got == want:
            g['direction'] = 'ok'
        elif got[0] != want[0]:
            g['direction'] = 'press_wrong' if got[0] == 'on' else 'missed_press'
        elif any(_OPPOSITE[w] in want[1] for w in got[1]):
            g['direction'] = 'opposite'
        else:
            g['direction'] = 'partial'
        g['want'], g['got'] = sorted(want[1]) or ['bas'], sorted(got[1]) or ['bas']
    elif item['on_target'] and item['finger']:
        g['direction'] = 'missed_press'
    return g


def report(rows):
    def count(key):
        out = {}
        for r in rows:
            out[r[key]] = out.get(r[key], 0) + 1
        return dict(sorted(out.items(), key=lambda kv: str(kv[0])))
    print(f'\nkare: {len(rows)}')
    print('hedef düğme:', count('target_grade'))
    print('parmak (süzgeçten sonra):', count('finger_grade'))
    print('yön / bas:', {k: v for k, v in count('direction').items() if k is not None})
    on = [r for r in rows if r['on_target']]
    print(f"parmak düğmedeyken 'bas' denen: {sum(1 for r in on if r['direction'] == 'ok')}/{len(on)}; "
          f"düğmede değilken 'bas' denen: {sum(1 for r in rows if r['direction'] == 'press_wrong')}")
    print('medyan süre:', round(statistics.median(r['ms'] for r in rows)), 'ms')
    checked = [r for r in rows if r.get('check_ms')]
    if checked:
        check_ms = round(statistics.median(r['check_ms'] for r in checked))
        total_ms = round(statistics.median(r['ms'] + r['check_ms'] for r in checked))
        print(f"kesit denetimi: {len(checked)} karede; medyan {check_ms} ms; denetimli karenin medyan toplamı "
              f"{total_ms} ms; sonuç {count('check')}")


def run_sequence(seed, generate, ask):
    """The wristband's case: the button is read first (no finger), 3 s later the finger is on the panel and may cover
    the label. Graded on the second frame, as PanelMode.judge settles it; each answer is asked once and judged twice,
    with and without following the checked button (BoxTrack)."""
    rows = []
    for n, (before, jpeg, item) in enumerate(build_pairs(seed), 1):
        got = {}
        for name, frame in (('before', before), ('now', jpeg)):
            prompt, schema, tokens = panel_guide.PanelMode(item['goal']).request()
            t0 = time.perf_counter()
            try:
                raw = generate(frame, prompt, schema, tokens)
                data = json.loads(raw)
            except (OSError, ValueError) as e:
                raw, data = f'{type(e).__name__}: {e}', {}
            got[name] = (frame, data if isinstance(data, dict) else {}, raw, round((time.perf_counter() - t0) * 1000))
        cache, row = {}, {**item, 'raw_before': got['before'][2], 'raw': got['now'][2], 'ms': got['now'][3]}

        def cut(part, prompt, schema, tokens, _cache=cache):   # the same cut-out is read once for both rules
            key = hash(part)
            if key not in _cache:
                _cache[key] = ask(part, prompt, schema, tokens)
            return _cache[key]
        for rule in ('plain', 'track'):
            mode = panel_guide.PanelMode(item['goal'])
            if rule == 'plain':
                mode.track.set = lambda *a: None
            mode.judge(got['before'][1], 0.0, got['before'][0], cut)
            calls = mode.check_calls
            f = mode.judge(got['now'][1], 3.5, jpeg, cut)
            g = grade_frame(item, f, live_look.valid_box(got['now'][1].get('target_box')))
            row[rule] = {**g, 'followed': f['followed'], 'checks_now': mode.check_calls - calls,
                         'had': mode.track.box is not None}
        rows.append(row)
        print(f'{n:2} {item["kind"]:6} goal={item["goal"]:7} on={int(item["on_target"])} finger={int(item["finger"])} '
              f'plain={row["plain"]["target_grade"]}/{row["plain"]["direction"]} '
              f'track={row["track"]["target_grade"]}/{row["track"]["direction"]} '
              f'{"izlendi" if row["track"]["followed"] else ""}', flush=True)
    sequence_report(rows)
    return rows


def sequence_report(rows):
    for rule in ('plain', 'track'):
        gs = [r[rule] for r in rows]
        tally, targets = {}, {}
        for g in gs:
            tally[str(g['direction'])] = tally.get(str(g['direction']), 0) + 1
            targets[g['target_grade']] = targets.get(g['target_grade'], 0) + 1
        on = [r for r in rows if r['on_target']]
        print(f"{rule}: hedef {dict(sorted(targets.items()))}; yön {dict(sorted(tally.items()))}; 'bas' "
              f"{sum(1 for r in on if r[rule]['direction'] == 'ok')}/{len(on)}; yanlış 'bas' "
              f"{sum(1 for g in gs if g['direction'] == 'press_wrong')}; ters {tally.get('opposite', 0)}; kesit çağrısı "
              f"{sum(g['checks_now'] for g in gs)}; izlenen {sum(1 for g in gs if g['followed'])}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--seed', type=int)
    ap.add_argument('--out')
    ap.add_argument('--regrade', metavar='JSON', help='modeli çalıştırmadan kayıtlı cevapları bugünkü kurallarla puanla')
    ap.add_argument('--model', default=ub.VLM_DEFAULT)
    ap.add_argument('--save-frames', help='kareleri bu klasöre yaz (göz kontrolü için)')
    ap.add_argument('--reuse-seed', action='store_true', help='harcanmış tohumu yine de kullan (geliştirme)')
    ap.add_argument('--sequence', action='store_true', help='iki karelik dizi: düğme önce okunur, sonra parmak gelir')
    ap.add_argument('--no-check', action='store_true', help='kesit denetimi olmadan (16 Ara kuralları)')
    args = ap.parse_args(argv)
    if args.regrade:
        saved = json.loads(Path(args.regrade).read_text(encoding='utf-8'))
        rows = []
        for (_, item), r in zip(build(saved['seed']), saved['rows']):   # the frames come back from the seed
            try:
                data = json.loads(r['raw'])
            except ValueError:
                data = {}
            check = None
            if 'check_label' in r and not args.no_check:   # the cut-out was read in that run: judged by today's rule
                def check(box, _label=r['check_label'], _goal=item['goal']):
                    return 'failed' if _label is None else panel_guide.check_verdict(_label, _goal)
            rows.append({**item, **grade(item, data if isinstance(data, dict) else {}, check), 'ms': r['ms'],
                         'raw': r['raw'], 'check_ms': r.get('check_ms', 0) if check else 0})
        report(rows)
        return 0
    if args.seed is None or not args.out:
        ap.error('--seed ve --out gerekli')
    if args.seed in SPENT_SEEDS and not args.reuse_seed:
        ap.error(f'tohum {args.seed} harcandı: {SPENT_SEEDS}')
    reader = ub.OllamaReader(model=args.model, ocr=lambda *a: '')
    reader.check()
    reader.warm_up()
    channel = reader.channel(timeout=30)

    def ask(part, prompt, schema, tokens):   # the cut-out call, as LiveLoop makes it
        body = {'model': args.model, 'prompt': prompt, 'images': [ub.base64.b64encode(part).decode('ascii')],
                'stream': False, 'keep_alive': local_vlm.KEEP_ALIVE, 'format': schema,
                'options': {'temperature': 0, 'num_predict': tokens, 'num_ctx': local_vlm.env_num_ctx()}}
        return channel.generate(body).get('response') or ''
    if args.sequence:
        rows = run_sequence(args.seed, ask, ask)
        Path(args.out).write_text(json.dumps({'seed': args.seed, 'model': args.model, 'sequence': True, 'rows': rows},
                                             ensure_ascii=False, indent=1, default=list), encoding='utf-8')
        return 0
    rows = []
    for n, (jpeg, item) in enumerate(build(args.seed), 1):
        if args.save_frames:
            Path(args.save_frames).mkdir(parents=True, exist_ok=True)
            (Path(args.save_frames) / f'{n:02}_{item["kind"]}.jpg').write_bytes(jpeg)
        mode = panel_guide.PanelMode(item['goal'])
        prompt, schema, tokens = mode.request()
        body = {'model': args.model, 'prompt': prompt, 'images': [ub.base64.b64encode(jpeg).decode('ascii')],
                'stream': False, 'keep_alive': local_vlm.KEEP_ALIVE, 'format': schema,
                'options': {'temperature': 0, 'num_predict': tokens, 'num_ctx': local_vlm.env_num_ctx()}}
        t = time.perf_counter()
        try:
            raw = channel.generate(body).get('response') or ''
            data = json.loads(raw)
        except (OSError, ValueError) as e:
            raw, data = f'{type(e).__name__}: {e}', {}
        ms = round((time.perf_counter() - t) * 1000)
        extra = {}

        def check(box, _jpeg=jpeg, _goal=item['goal']):   # what PanelMode.checker does, without its cache
            t0 = time.perf_counter()
            label, check_raw = panel_guide.ask_label(_jpeg, box, ask)
            extra.update(check_label=label, check_raw=check_raw, check_ms=round((time.perf_counter() - t0) * 1000))
            return panel_guide.check_verdict(label or '', _goal)
        g = grade(item, data if isinstance(data, dict) else {}, None if args.no_check else check)
        rows.append({**item, **g, 'ms': ms, 'raw': raw, **extra})
        print(f'{n:2}/{N_FRAMES} {item["kind"]:6} goal={item["goal"]:7} finger={int(item["finger"])} '
              f'target={g["target_grade"]:12} finger={g["finger_grade"]:9} dir={g["direction"]} {ms} ms'
              + (f' kesit={extra["check_label"]!r} {extra["check_ms"]} ms' if extra else ''), flush=True)
    Path(args.out).write_text(json.dumps({'seed': args.seed, 'model': args.model, 'rows': rows}, ensure_ascii=False,
                                         indent=1, default=list), encoding='utf-8')
    report(rows)


if __name__ == '__main__':
    sys.exit(main())
