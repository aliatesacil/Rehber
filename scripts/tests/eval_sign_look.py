"""Gemma 4 E4B'nin yol tabelası anlamasını ölçer (USB köprüsünün gerçek okuma yolu: OllamaReader + scene_look).

Veri: Wikimedia Commons'taki Türkiye trafik işareti çizimleri (CC BY-SA 4.0 / CC0; dosya, lisans ve sayfa adresi
.tools/datasets/tr-road-signs/commons_meta.json'da). Hangi kodun hangi tabela olduğu LABELS'ta, çizimlere bakılarak
elle yazıldı (10 Ara 2026). Her çizim kameranınki gibi 1600x1200 bir kareye yapıştırılır: yapay gökyüzü/sokak
arka planı, direk, rastgele boyut (karenin %14-%45'i), ±8° dönme, parlaklık, bulanıklık (net / 2,5 px), JPEG 70-90.
Ayrıca tabela olmayan 10 kare (dükkân tabelası, boş sahne): "none" beklenir.

Puanlama, kullanıcının duyduğuna göre:
- dogru: söylenen tabela beklenen (ya da kabul edilen) tabela; hız sınırında sayı, mecburi yönde yön de doğru.
- emin_degil: "bir trafik tabelası, hangisi olduğundan emin değilim" ya da "galiba ..." (yanlışsa bile tehlikesiz ıska).
- yanlis_kesin: başka bir tabela emin gibi söylendi (asıl tehlike).
- kacirdi: tabela hiç söylenmedi.
Yön tabelalarında: söylenen yerlerin kaçı doğru yerle ve doğru okla.

Harcanan tohumlar (aynı tohumla yeniden ölçme: istem bu karelere göre ayarlanmış olur):
- 31: geliştirme (10 Ara 2026). İlk istem: 158 tabela karesinin 59'u doğru, 79'u "emin değilim", 20'si emin gibi
  yanlış. Tabela sözlüğü + önce tarif: 128 doğru, 28 yanlış. Sağ/sol söylenmeyince, iki geçit birleşince, okunamayan
  hız sayısı çekinceli söylenince: 141 doğru, 13 yanlış (--regrade). Tabela olmayan 20 kare: 14 -> 20 doğru.
- 32: son kurallarla ilk kez görülen ölçüm (10 Ara 2026): 158 tabela karesinin 139'u doğru (net 66/79, bulanık
  73/79), 5 "emin değilim", 14 emin gibi yanlış; tabela olmayan 20/20; yön tabelası okları 29/36 doğru, 4 yanlış
  söylendi; sağ/sol (söylenmiyor) 10/18; medyan 1,5 s.
- 33: giysi rengi alanları (clothing/colors/pattern) eklendikten sonra tabelanın bozulmadığını görmek için, ilk kez
  görülen kareler (10 Ara 2026 akşam): 158 tabela karesinin 141'i doğru (net 70/79, bulanık 71/79), 3 "emin değilim",
  14 emin gibi yanlış (yine listede olmayan uyarı üçgenleri, B-2a, B-26, yön okları, "Hamilton"); tabela olmayan
  20/20; yön tabelası okları 29/35, 2 yanlış söylendi; medyan 1,9 s (5 canlı okuma aynı anda GPU'yu paylaştı).
  Sonraki tohum >= 34.

Örnek:
  .tools/placement-python/bin/python scripts/tests/eval_sign_look.py --seed 32 --out /tmp/sign-eval-32.json
"""
import argparse
import io
import json
import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts' / 'hardware'))
sys.path.insert(0, str(ROOT / 'services' / 'ocr'))
import local_vlm  # noqa: E402
import photo_enhance  # noqa: E402
import scene_look  # noqa: E402
import usb_read_bridge as ub  # noqa: E402

DATA = ROOT / '.tools' / 'datasets' / 'tr-road-signs'
SPENT_SEEDS = (31, 32, 33)
FRAME = (1600, 1200)
BLURS = (0.0, 2.5)

# code -> (accepted signs, extra). extra: speed value, mandatory direction, or direction-sign destinations.
_WARN_OTHER = {'other', 'general_danger'}   # an unlisted warning triangle: "dikkat" is not wrong
LABELS = {
    'T-1a': ({'dangerous_curve'}, None), 'T-1b': ({'dangerous_curve'}, None),
    'T-2a': ({'dangerous_curve'}, None), 'T-2b': ({'dangerous_curve'}, None),
    'T-8': ({'slippery_road'}, None), 'T-11': ({'pedestrian_crossing'}, None),
    'T-12': ({'school_crossing', 'pedestrian_crossing'}, None), 'T-15': ({'road_works'}, None),
    'T-16': ({'traffic_lights_ahead'}, None), 'T-20': ({'general_danger'}, None),
    'T-21': ({'intersection_ahead'}, None), 'T-22a': ({'intersection_ahead'}, None),
    'T-22b': ({'intersection_ahead'}, None), 'T-24': ({'roundabout'}, None),
    'T-3a': (_WARN_OTHER, None), 'T-4a': (_WARN_OTHER, None), 'T-7': (_WARN_OTHER, None),
    'T-14a': (_WARN_OTHER, None), 'T-26': (_WARN_OTHER, None),
    'TT-1': ({'give_way'}, None), 'TT-2': ({'stop'}, None), 'TT-4': ({'no_entry'}, None),
    'TT-5': ({'closed_to_vehicles'}, None), 'TT-12': ({'no_pedestrians'}, None),
    'TT-6': ({'other', 'closed_to_vehicles'}, None), 'TT-10a': ({'other', 'closed_to_vehicles'}, None),
    'TT-30': ({'other'}, None),
    # left/right is not spoken any more (scene_look.SIGNS): either no-turn key gives the same sentence
    'TT-26a': ({'no_right_turn', 'no_left_turn'}, 'right'), 'TT-26b': ({'no_left_turn', 'no_right_turn'}, 'left'),
    'TT-26c': ({'no_u_turn'}, None),
    'TT-27': ({'no_overtaking'}, None),
    'TT-29-30': ({'speed_limit'}, '30'), 'TT-29-50': ({'speed_limit'}, '50'), 'TT-29-70': ({'speed_limit'}, '70'),
    'TT-29-90': ({'speed_limit'}, '90'), 'TT-29-130': ({'speed_limit'}, '130'),
    'TT-33-50': ({'other'}, None),   # end of the 50 limit: "en fazla 50" would be wrong
    'TT-35a': ({'mandatory_direction'}, 'right'), 'TT-35b': ({'mandatory_direction'}, 'left'),
    'TT-35c': ({'mandatory_direction'}, 'ahead'), 'TT-35d': ({'mandatory_direction'}, 'ahead_or_right'),
    'TT-35e': ({'mandatory_direction'}, 'ahead_or_left'), 'TT-35g': ({'mandatory_direction'}, 'right'),
    'TT-35h': ({'mandatory_direction'}, 'left'),
    'TT-37': ({'roundabout'}, None), 'TT-38a': ({'bicycle_path'}, None), 'TT-39a': ({'pedestrian_path'}, None),
    'TT-44a': ({'pedestrian_path', 'bicycle_path'}, None), 'TT-45a': ({'pedestrian_path', 'bicycle_path'}, None),
    'B-14a': ({'pedestrian_crossing'}, None), 'B-14b': ({'school_crossing', 'pedestrian_crossing'}, None),
    'B-14c': ({'pedestrian_zone'}, None), 'B-14d': ({'pedestrian_zone'}, None),
    'B-15': ({'hospital'}, None), 'B-16': ({'one_way'}, None), 'B-16b': ({'one_way'}, None),
    'B-2a': ({'dead_end'}, None), 'B-17': ({'dead_end'}, None),
    'P-1': ({'no_parking'}, None), 'P-2': ({'no_stopping'}, None),
    'P-3a': ({'parking'}, None), 'P-3d': ({'parking'}, None),
    'B-23': ({'other'}, None), 'B-26': ({'other'}, None), 'B-29': ({'other'}, None),
    # direction signs: (place, arrow)
    'B-5a_01': ({'direction'}, [('Terminal', 'left')]),
    'B-5a_02': ({'direction'}, [('Ulukışla', 'ahead')]),
    'B-5a_03': ({'direction'}, [('Çatah', 'ahead_right')]),
    'B-5a_04': ({'direction'}, [('Poyrazköy', 'ahead'), ('Beykoz', 'ahead')]),
    'B-5a_05': ({'direction'}, [('Sarıyer', 'right'), ('Tünel', 'right')]),
    'B-5a_07': ({'direction'}, [('İstanbul', 'right')]),
    'B-5a_08': ({'direction'}, [('Edirne', 'right'), ('Ankara', 'right')]),
    'B-5a_09': ({'direction'}, [('Şehir Merkezi', 'right')]),
    'B-5b': ({'direction'}, [('Belkıs', 'right')]),
    'B-5d_01': ({'direction'}, [('Hamitler', 'right')]),
    'B-5d_02': ({'direction'}, [('Beşbıçak', 'right')]),
    'B-6a': ({'direction'}, [('Havalimanı', 'right')]),
    'B-6b': ({'direction'}, [('Havalimanı', 'left')]),
    'B-1a_02': ({'direction'}, [('Gürün', 'left'), ('Kayseri', 'right')]),
}
NEGATIVES = (('ECZANE', (20, 140, 60)), ('BAKKAL', (180, 40, 40)), ('KUAFÖR SALONU', (30, 30, 30)),
             ('Kahve Dünyası', (90, 50, 20)), ('İNDİRİM %50', (230, 200, 0)), ('', None), ('', None),
             ('MARKET 24 SAAT', (0, 80, 160)), ('Lokanta', (120, 0, 0)), ('', None))


def _font(size):
    from PIL import ImageFont
    return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', size)


def background(rng):
    """Yapay sokak: gökyüzü gradyanı, bina blokları, gri yol, gürültü. Gerçek fotoğraf değil (bilinçli sınır)."""
    from PIL import Image, ImageDraw, ImageFilter
    w, h = FRAME
    img = Image.new('RGB', FRAME)
    d = ImageDraw.Draw(img)
    top, bot = (rng.randint(110, 170), rng.randint(150, 200), rng.randint(200, 250)), (220, 225, 230)
    horizon = int(h * rng.uniform(0.55, 0.7))
    for y in range(horizon):
        t = y / horizon
        d.line([(0, y), (w, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(top, bot)))
    x = 0
    while x < w:
        bw, bh = rng.randint(120, 380), rng.randint(150, 500)
        c = rng.randint(90, 200)
        d.rectangle([x, horizon - bh, x + bw, horizon], fill=(c, c - rng.randint(0, 30), c - rng.randint(0, 40)))
        x += bw + rng.randint(0, 40)
    g = rng.randint(70, 120)
    d.rectangle([0, horizon, w, h], fill=(g, g, g + 5))
    noise = Image.effect_noise(FRAME, 18).convert('RGB')
    return Image.blend(img, noise, 0.08).filter(ImageFilter.GaussianBlur(1.2))


def place_sign(bg, sign, rng, blur):
    from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
    w, h = FRAME
    frac = rng.uniform(0.14, 0.45)
    sw = int(w * frac)
    sh = int(sign.height * sw / sign.width)
    if sh > h * 0.7:
        sh = int(h * 0.7)
        sw = int(sign.width * sh / sign.height)
    s = sign.resize((sw, sh)).rotate(rng.uniform(-8, 8), expand=True, resample=Image.BICUBIC)
    cx, cy = int(w * rng.uniform(0.35, 0.65)), int(h * rng.uniform(0.3, 0.55))
    d = ImageDraw.Draw(bg)
    d.rectangle([cx - 10, cy, cx + 10, h], fill=(110, 110, 115))   # pole
    bg.paste(s, (cx - s.width // 2, cy - s.height // 2), s)
    bg = ImageEnhance.Brightness(bg).enhance(rng.uniform(0.75, 1.2))
    if blur:
        bg = bg.filter(ImageFilter.GaussianBlur(blur))
    return bg


def negative(bg, text, color, rng, blur):
    from PIL import ImageDraw, ImageFilter
    if text:
        d = ImageDraw.Draw(bg)
        f = _font(rng.randint(70, 110))
        tw = d.textlength(text, font=f)
        x, y = int((FRAME[0] - tw) / 2), int(FRAME[1] * rng.uniform(0.25, 0.4))
        d.rectangle([x - 40, y - 30, x + tw + 40, y + f.size + 40], fill=color)
        d.text((x, y), text, font=f, fill=(255, 255, 255) if sum(color) < 450 else (0, 0, 0))
    return bg.filter(ImageFilter.GaussianBlur(blur)) if blur else bg


def jpeg(img, rng):
    buf = io.BytesIO()
    img.save(buf, 'JPEG', quality=rng.randint(70, 90))
    return buf.getvalue()


def load_sign(code):
    from PIL import Image
    p = DATA / 'png' / f'{code}.png'
    return Image.open(p).convert('RGBA')


def build(seed):
    rng = random.Random(seed)
    items = []
    for code, (accept, extra) in LABELS.items():
        sign = load_sign(code)
        for blur in BLURS:
            items.append({'code': code, 'blur': blur, 'accept': sorted(accept), 'extra': extra,
                          'jpeg': jpeg(place_sign(background(rng), sign, rng, blur), rng)})
    for i, (text, color) in enumerate(NEGATIVES):
        for blur in BLURS:
            items.append({'code': f'NEG-{i}', 'blur': blur, 'accept': ['none'], 'extra': text,
                          'jpeg': jpeg(negative(background(rng), text, color, rng, blur), rng)})
    return items


def grade(item, out):
    """Kullanıcının duyduğuna göre tek bir karenin sonucu."""
    look = out.get('look') or {}
    said = look.get('sign', 'none') if out.get('kind') in ('sign', 'direction', 'street') else 'none'
    if out.get('answer', '').startswith(scene_look.UNSURE_SIGN):
        said = 'other'
    unsure = look.get('confidence') == 'low' or out.get('answer', '').startswith('Galiba')   # hedged aloud
    accept, extra = set(item['accept']), item['extra']
    res = {'said': said, 'unsure': unsure}
    if accept == {'none'}:
        res['grade'] = 'dogru' if said == 'none' else ('emin_degil' if said == 'other' or unsure else 'yanlis_kesin')
        return res
    if said == 'none':
        res['grade'] = 'kacirdi'
        return res
    ok = said in accept
    if ok and said == 'speed_limit':
        ok = f'en fazla {extra} kilometre' in out['answer']
        res['speed_ok'] = ok
    if said == 'mandatory_direction':   # recorded, not spoken (left/right swaps, see scene_look.SIGNS)
        res['side_ok'] = look.get('mandatory') == extra
    if said in ('no_left_turn', 'no_right_turn'):
        res['side_ok'] = said == f'no_{extra}_turn'
    if said == 'direction' and 'direction' in accept:
        spoken = scene_look.fold(out['answer'])
        named = arrows = 0
        for place, arrow in extra:
            hit = [d for d in look.get('destinations', []) if scene_look.fold(place) in scene_look.fold(d['place'])]
            if scene_look.fold(place) in spoken:
                named += 1
                if hit and hit[0]['arrow'] == arrow:
                    arrows += 1
                elif hit and hit[0]['arrow'] != 'unknown' and scene_look.ARROWS[hit[0]['arrow']] in out['answer']:
                    res['arrow_wrong'] = res.get('arrow_wrong', 0) + 1
        res['places'] = f'{named}/{len(extra)}'
        res['arrows'] = f'{arrows}/{len(extra)}'
        ok = named == len(extra) and not res.get('arrow_wrong')
    if ok:
        res['grade'] = 'dogru'
    elif said == 'other' or unsure:
        res['grade'] = 'emin_degil'
    else:
        res['grade'] = 'yanlis_kesin'
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--seed', type=int)
    ap.add_argument('--out')
    ap.add_argument('--model', default=ub.VLM_DEFAULT)
    ap.add_argument('--save-frames', help='kareleri bu klasöre yaz (göz kontrolü için)')
    ap.add_argument('--only', help='yalnız bu kodlar (virgülle)')
    ap.add_argument('--compare-enhance', action='store_true',
                    help='her kareyi iki kez oku: ham ve photo_enhance sonrası (aynı karelerde eşli karşılaştırma)')
    ap.add_argument('--regrade', metavar='JSON',
                    help='modeli çalıştırmadan: kayıtlı bakışları bugünkü scene_look kurallarıyla yeniden sese çevir '
                         've puanla (yazı cevabı yerine ham yazı kullanılır)')
    ap.add_argument('--reuse-seed', action='store_true', help='harcanmış tohumu yine de kullan (geliştirme)')
    ap.add_argument('--text-from', metavar='JSON', help='istem sırası ölçümü (order_compare): yazılar bu kayıttan')
    args = ap.parse_args(argv)
    if args.regrade:
        return regrade(args.regrade)
    if args.seed is None or not args.out:
        ap.error('--seed ve --out gerekli')
    if args.seed in SPENT_SEEDS and not args.reuse_seed:
        ap.error(f'tohum {args.seed} harcandı: {SPENT_SEEDS}')
    if args.text_from:
        return order_compare(args)
    items = build(args.seed)
    if args.only:
        keep = set(args.only.split(','))
        items = [i for i in items if i['code'] in keep]
    reader = ub.OllamaReader(model=args.model)
    reader.check()
    reader.warm_up()
    variants = ('raw', 'enhanced') if args.compare_enhance else ('raw',)
    rows = {v: [] for v in variants}
    for n, item in enumerate(items, 1):
        if args.save_frames:
            Path(args.save_frames).mkdir(parents=True, exist_ok=True)
            (Path(args.save_frames) / f"{item['code']}_b{item['blur']}.jpg").write_bytes(item['jpeg'])
        for variant in variants:
            frame = photo_enhance.enhance(item['jpeg'])[0] if variant == 'enhanced' else item['jpeg']
            t = time.perf_counter()
            out = reader(frame)
            ms = round((time.perf_counter() - t) * 1000)
            g = grade(item, out)
            rows[variant].append({'code': item['code'], 'blur': item['blur'], 'accept': item['accept'],
                                  'extra': item['extra'], 'answer': out.get('answer'), 'look': out.get('look'),
                                  'text': out.get('full_text'), 'ms': ms, 'look_error': out.get('look_error'),
                                  'vlm_error': out.get('vlm_error'), **g})
            print(f"{n:3}/{len(items)} {variant[:3]} {item['code']:10} b{item['blur']} {g['grade']:12} "
                  f"said={g['said']:20} {ms:5} ms | {out.get('answer', '')[:80]}", flush=True)
    Path(args.out).write_text(json.dumps({'seed': args.seed, 'model': args.model, 'rows': rows['raw'],
                                          **({'rows_enhanced': rows['enhanced']} if args.compare_enhance else {})},
                                         ensure_ascii=False, indent=1), encoding='utf-8')
    for variant in variants:
        if args.compare_enhance:
            print(f'\n=== {variant} ===')
        report(rows[variant])


def order_compare(args):
    """The second look alone, twice per frame: the rules after the photo (`prompt`, as until 20 Dec 2026) and before it
    (scene_look.look_fields: `system`). The text comes from a saved run of the same seed, so only the order differs."""
    saved = {(r['code'], r['blur']): r for r in json.loads(Path(args.text_from).read_text(encoding='utf-8'))['rows']}
    rows = {'after': [], 'before': []}
    items = build(args.seed)
    for n, item in enumerate(items, 1):
        text = (saved.get((item['code'], item['blur'])) or {}).get('text') or ''
        for order in rows:
            fields, schema = scene_look.look_fields()
            if order == 'after':
                fields = {'prompt': fields['system']}
            body = {'model': args.model, **fields, 'images': [ub.base64.b64encode(item['jpeg']).decode('ascii')],
                    'stream': False, 'think': False, 'keep_alive': local_vlm.KEEP_ALIVE, 'format': schema,
                    'options': {'temperature': 0, 'num_predict': 330, 'num_ctx': local_vlm.env_num_ctx()}}
            t = time.perf_counter()
            reply = local_vlm.http_post(local_vlm.env_url() + '/api/generate', body, 60)
            ms = round((time.perf_counter() - t) * 1000)
            try:
                look = scene_look.parse_look(json.loads(reply.get('response') or ''))
            except ValueError:
                look = None
            kind, said = scene_look.compose(look, text, ' '.join(text.split()) + '.' if text else '')
            g = grade(item, {'answer': said, 'kind': kind, 'look': look})
            rows[order].append({'code': item['code'], 'blur': item['blur'], 'accept': item['accept'],
                                'extra': item['extra'], 'answer': said, 'look': look, 'text': text, 'ms': ms,
                                'prompt_ms': round(reply.get('prompt_eval_duration', 0) / 1e6), **g})
        a, b = rows['after'][-1], rows['before'][-1]
        print(f"{n:3}/{len(items)} {item['code']:10} b{item['blur']} {a['grade']:12} {b['grade']:12} "
              f"{a['ms']}/{b['ms']} ms", flush=True)
    Path(args.out).write_text(json.dumps({'seed': args.seed, 'model': args.model, 'rows_after': rows['after'],
                                          'rows_before': rows['before']}, ensure_ascii=False, indent=1),
                              encoding='utf-8')
    for order in rows:
        print(f'\n=== kurallar fotoğraftan {"sonra" if order == "after" else "önce"} ===')
        report(rows[order])
        ms = sorted(r['prompt_ms'] for r in rows[order])
        print(f'istem süresi medyan {ms[len(ms) // 2]} ms')


def regrade(path):
    data = json.loads(Path(path).read_text(encoding='utf-8'))
    rows = []
    for r in data['rows']:
        look = r['look']
        text = r.get('text') or ''
        kind, said = scene_look.compose(look, text, ' '.join(text.split()) + '.' if text else '')
        out = {'answer': said, 'kind': kind, 'look': look}
        accept, extra = LABELS.get(r['code'], (set(r['accept']), r['extra']))   # today's labels
        item = {'accept': sorted(accept), 'extra': [tuple(x) for x in extra] if isinstance(extra, list) else extra}
        rows.append({**r, 'answer': said, **grade(item, out)})
    report(rows)


def report(rows):
    def tally(sel):
        c = {}
        for r in sel:
            c[r['grade']] = c.get(r['grade'], 0) + 1
        return c
    signs = [r for r in rows if not r['code'].startswith('NEG')]
    for blur in BLURS:
        sel = [r for r in signs if r['blur'] == blur]
        print(f'tabela, bulanıklık {blur}: {len(sel)} kare', tally(sel))
    neg = [r for r in rows if r['code'].startswith('NEG')]
    print(f'tabela olmayan: {len(neg)} kare', tally(neg))
    wrong = [r for r in rows if r['grade'] == 'yanlis_kesin']
    print(f'emin gibi yanlış söylenen ({len(wrong)}):')
    for r in wrong:
        print(f"  {r['code']} b{r['blur']}: beklenen {r['accept']} {r['extra'] or ''} -> {r['said']} | {r['answer']}")
    sides = [r['side_ok'] for r in rows if 'side_ok' in r]
    if sides:
        print(f'sağ/sol (söylenmiyor, yalnız kayıt): {sum(sides)}/{len(sides)} doğru')
    arrows = [r['arrows'] for r in rows if 'arrows' in r]
    if arrows:
        got = sum(int(a.split('/')[0]) for a in arrows)
        total = sum(int(a.split('/')[1]) for a in arrows)
        print(f"yön tabelası okları: {got}/{total} doğru, yanlış söylenen {sum(r.get('arrow_wrong', 0) for r in rows)}")
    ms = sorted(r['ms'] for r in rows)
    print(f'süre medyan {ms[len(ms) // 2]} ms, en uzun {ms[-1]} ms')


if __name__ == '__main__':
    main()
