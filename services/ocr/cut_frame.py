"""Kareden taşan sayı söylenmez.

İki okuma aynı kareye bakar: fiyatın ilk rakamı karenin dışında kaldıysa ikisi de "8,75" görür (kâğıtta 48,75), birbirini
onaylar ve yanlış değer söylenir. 27 Aralık 2026'da elle çizilmiş 40 kesik karenin 11'inde sunucu böyle yanlış değer söyledi.
Burada, kenara yarım rakam boyundan yakın olan ya da kenarla arasında mürekkep görünen sayı ikinci okumada yokmuş sayılır;
gerisini app.py'nin kendi kuralı yapar ("onaylanmayan sayı söylenmez"). Bedeli: tam görünen ama kenara çok yakın sayı ve
karedeki aynı kısa sayı ("50 mg" kesikse "50 tablet") da susar. Cevap, "sabit tut" yerine bileğin ne yana çevrileceğini
söyler. Yalnız susturur: hiçbir sayıyı eklemez ve değiştirmez. Göremediği: Tesseract'ın hiç bulamadığı kesik sayı.
Karenin kenarından sayıya uzanan parmak da kenar sayılır (_covered); her parmağı görmez. Aynı yer bilgisiyle fişin toplamı da
denetlenir (not_the_total).

app.py ve line_reader.py Deney A için donduruldu (docs/tubitak-2204a); bu yüzden second_look.py gibi dışarıdan takılır
(service.py ve scripts/hardware/rehber_masa.py). Deney A'nın sunucusu bunu takmaz, ölçülen kod aynı kalır."""
import re
from collections import Counter

import app
import line_reader
import scene

EDGE = app.FRAMING_EDGE_RATIO
_NUMBER_RE = re.compile(r'\d+(?:[ \t]?[.,/:\-][ \t]?\d+)*')      # it ends with its line
# Gemma may say a number in words: "elli miligram", "sekiz nokta yirmi yirmi sekiz"
_DIGIT = r'(?:sıfır|bir|iki|üç|dör[td]|beş|altı|yedi|sekiz|dokuz|on|yirmi|otuz|kırk|elli|altmış|yetmiş|seksen|doksan|yüz|bin)'
_UNIT = r'(?:tl|₺|türk lira|lira|kuruş|mg|miligram|mikrogram|gram|kilo|ml|mililitre|litre)'
_SAID_RE = re.compile(rf'\b{_DIGIT}(?:\s+{_DIGIT})*(?:\s+(?:nokta|virgül)(?:\s+{_DIGIT})+)+|\b{_DIGIT}(?:\s+(?:{_DIGIT}|buçuk))*(?=\s*{_UNIT})', re.I)
_MONEY_RE = re.compile(r'(?<![^\W\d_])(?:tl|₺|lira)', re.I)
# any number in words, with its endings: "yirmi sekiz", "otuzda", "yirmisekizinci", "dokuz buçukta"
_ENDING = r"(?:['’]?(?:(?:[yns]?[ıiuü]n?)?[dt][ae]n?|[yns]?[aeıiuü]|[ıiuü]n|[ıiuü]?nc[ıiuü]))?(?!\w)"
_WORDS_RE = re.compile(rf'\b{_DIGIT}(?:\s*{_DIGIT})*(?:\s+buçuk)?{_ENDING}', re.I)
_SIDES = ('left', 'right', 'up', 'down')
FINGER = 'Parmağın sayının bir kısmını kapatıyor olabilir; parmağını çekip tekrar oku.'
# what an answer advises when a number was not confirmed; the way to turn takes its place
_ADVICE = ('hold_steady', 'closer', 'more_light', 'remove_glare', 'center_object')


class Text(str):
    """What Tesseract read, with where it stood (.meta: 'layout' and 'cut')."""
    meta = None


def _groups(text):
    return tuple(int(part) for part in re.findall(r'\d+', text))


def _same(a, b):
    """The same printed number: "8.2028" and "08.2028", "03.27" and "03.2027"."""
    return len(a) == len(b) and all(x == y or len(a) > 1 and abs(x - y) == 2000 for x, y in zip(a, b))


def _part_of(a, b):
    """Is `a` a run of the groups of `b`? A lone digit is no evidence."""
    return (len(a) > 1 or a and a[0] > 9) and any(_same(a, b[i:i + len(a)]) for i in range(len(b) - len(a) + 1))


def _numbers(word):
    return [_groups(token) for token in _NUMBER_RE.findall(word[5])]


def _beside(word, words, step):
    """The next word of the line, away from the left (step 1) or the right (-1) edge, not farther than a letter's height."""
    left, _, width, height = word[:4]
    line = [w for w in line_reader._line_of(word, words) if w is not word]
    if step > 0:
        near = [(w[0] - left - width, w) for w in line if w[0] > left]
    else:
        near = [(left - w[0] - w[2], w) for w in line if w[0] < left]
    gap, other = min(near, key=lambda pair: pair[0], default=(None, None))
    return other if other is not None and gap <= max(height, other[3]) else None


def _page(image, layout):
    """The photo in grey, turned and sized as it was read."""
    page = image.convert('L')
    if layout.get('angle'):
        page = page.rotate(layout['angle'], expand=True)
    return page.resize(layout['size'])


def _covered(page, word, side):
    """Does something reach from the edge of the photo to the number, and only at its height? A finger over the first digit
    does; the table beside a label ends in a straight line, whatever the label's margin."""
    (width, height), (left, top, w, h) = page.size, word[:4]
    around = sorted(page.crop((max(0, left), max(0, top), min(width, left + max(1, w)), min(height, top + max(1, h)))).tobytes())
    if not around:
        return False
    paper = around[len(around) // 2]
    contrast = max(paper - around[len(around) // 50], around[-1 - len(around) // 50] - paper)
    if sum(abs(level - paper) <= 0.25 * contrast for level in around) < 0.4 * len(around):      # a shade, not print on paper
        return False

    def reach(y):
        """How far from the side of the photo the paper starts, on this row."""
        row = page.crop((0, int(y), width, int(y) + 1)).tobytes()[::1 if side == 'left' else -1]
        run = 0
        for x, level in enumerate(row):
            run = run + 1 if abs(level - paper) <= 0.25 * contrast else 0
            if run >= 4:
                return x - 3
        return width
    gap = left if side == 'left' else width - left - w
    here = min(reach(top + part * h) for part in (0.3, 0.5, 0.7))
    beside = [reach(y) for y in (top - 1.2 * h, top - 0.6 * h, top + 1.6 * h, top + 2.2 * h) if 0 <= y < height]
    return here >= gap - 0.45 * h and here > 0.3 * h and bool(beside) and min(beside) < here - 0.3 * h


def _ink_at_edge(page, word, side):
    """Is there print between the word and the edge of the photo? A digit that was cut in the middle touches the edge."""
    if page is None:
        return True
    size, (left, top, w, h) = page.size, word[:4]
    band = (top, min(size[1], top + max(1, h)))
    print_, near = page.crop((left, band[0], min(size[0], left + max(1, w)), band[1])), max(2, int(0.12 * h))
    edge = page.crop((0, band[0], near, band[1]) if side == 'left' else (size[0] - near, band[0], size[0], band[1]))
    levels = sorted(print_.tobytes())
    paper = levels[len(levels) // 2]
    contrast = max(paper - levels[len(levels) // 50], levels[-1 - len(levels) // 50] - paper)

    def dark(strip):
        return sum(abs(level - paper) > 0.4 * contrast for level in strip.tobytes()) / max(1, strip.width * strip.height)
    if dark(edge) < 0.05:
        return False
    # The table beside the label is dark above and below the number too; a digit is not.
    left, _, right, _ = (0, 0, near, 0) if side == 'left' else (size[0] - near, 0, size[0], 0)
    beyond = [page.crop((left, int(a), right, int(b))) for a, b in
              ((max(0, top - 0.6 * h), top - 0.2 * h), (top + 1.2 * h, min(size[1], top + 1.6 * h))) if int(b) > int(a)]
    return not (beyond and min(map(dark, (edge, *beyond))) >= 0.9)


def cut_words(layout, image=None):
    """[(word, side)]: the words with a number that the edge of the frame may have cut, in the layout's own direction;
    side 'finger': something covers it. image: the photo; without it a number near the edge counts as cut."""
    words, (width, height) = (layout or {}).get('words') or [], (layout or {}).get('size') or (0, 0)
    out, page = {}, _page(image, layout) if image is not None and words else None
    mx, my = max(2, EDGE * width), max(2, EDGE * height)

    def take(word, side):
        if word is not None and id(word) not in out and re.search(r'\d', word[5]):
            out[id(word)] = (word, side)
            return True
        return False
    for word in words:
        left, top, w, h, _conf, text = word
        gaps = {'left': left, 'right': width - left - w}
        letters = sum(ch.isalpha() for ch in text)
        for side, step in (('left', 1), ('right', -1)):
            if re.search(r'\d', text):
                # half a digit is often read as nothing: the rest then starts up to a digit's width from the edge
                near = gaps[side] <= max(mx, 0.5 * h) or gaps[side] <= h and _ink_at_edge(page, word, side)
                if near or page is not None and _covered(page, word, side):
                    take(word, side if near else 'finger')
                    other = _beside(word, words, step)      # "15.03." "2027": one number in pieces
                    while other is not None and not re.search(r'[^\W\d_]', other[5]) and (
                            take(other, side) or not re.search(r'\w', other[5])):      # "15 - 03 - 2027"
                        other = _beside(other, words, step)
            elif gaps[side] <= max(mx, 0.4 * h) and (letters <= 1 or side == 'right' and len(text) <= 4):
                # a piece of a digit read as "|"; "297,50 TL" of "297,50 TL/kg", "500 mg" of "500 mg/ml"
                take(_beside(word, words, step), side)
        if letters and gaps['left'] <= max(mx, 0.4 * h):      # "(Kilogram fi)yatı 297,50 TL"
            line = sorted(line_reader._line_of(word, words))
            for price, unit in zip(line, [*(w[5] for w in line[1:]), '']):
                if _MONEY_RE.search(price[5]) or _MONEY_RE.match(unit):
                    take(price, 'left')
        if top <= my:
            take(word, 'up')
        elif top + h >= height - my:
            take(word, 'down')
    return list(out.values())


def _whole(layout, cut):
    """The numbers that also stand somewhere away from the edge."""
    ids = {id(word) for word, _ in cut}
    return [n for word in (layout or {}).get('words') or [] if id(word) not in ids for n in _numbers(word)]


def _found(meta):
    """(cut words, whole numbers) of a reading; install_engine has left the first in its meta."""
    layout = (meta or {}).get('layout')
    cut = meta['cut'] if 'cut' in (meta or {}) else cut_words(layout)
    return cut, _whole(layout, cut)


def _hit(number, cut, whole):
    if len(number) > 1 and any(_same(number, n) for n in whole):      # "50" is not: "50 film tablet" beside "(2)50 mg"
        return False
    return any(_same(number, n) or _part_of(n, number) or _part_of(number, n) for word, _ in cut for n in _numbers(word))


def _doubtful(cut):
    """The part of each cut number that stands at the edge: the "5" of "(1)5.03.2027"."""
    out = set()
    for word, side in cut:
        groups = [g for number in _numbers(word) for g in number]
        out.update(groups[:1] if side == 'left' else groups[-1:] if side == 'right' else groups)
    return out


def is_cut(value, meta):
    """May the edge have cut one of the numbers of this value?"""
    cut, whole = _found(meta)
    return bool(cut) and any(_hit(_groups(token), cut, whole) for token in _NUMBER_RE.findall(value or ''))


_TOTAL_RE = re.compile(r'\W*(?:g\W?)?(?:toplam|odenecek)\W*')
_TOTAL_LINE_RE = re.compile(r'(?:\W|\d|g\W?toplam|genel|toplam|tutar|odenecek|kdv\W*dahil|tl|try)*')


def _belongs(amount, label):
    """May the amount be the label's: on its line, on a page tilted by up to 7 degrees, or just below it?"""
    tall = max(amount[3], label[3])
    down = amount[1] + amount[3] / 2 - label[1] - label[3] / 2
    apart = max(0, amount[0] - label[0] - label[2], label[0] - amount[0] - amount[2])
    return abs(down) <= 0.12 * apart + tall or 0 < down <= 3 * tall


def not_the_total(value, layout):
    """Is this amount another one than the total? The names and the amounts of a wide receipt are read as two columns, and
    then the first amount follows the word "TOPLAM"."""
    words, amounts, totals, want = (layout or {}).get('words') or [], [], [], _groups(value)
    for word in words:
        if _TOTAL_RE.fullmatch(scene.tr_fold(word[5])):
            line = ' '.join(w[5] for w in sorted(line_reader._line_of(word, words)))
            if _TOTAL_LINE_RE.fullmatch(scene.tr_fold(line)):      # not "Toplam yağ 3,50 g"
                totals.append(word)
                amounts += [n for n in map(_groups, _NUMBER_RE.findall(line)) if len(n) > 1]
    if amounts:
        return want not in amounts
    printed = [w for w in words if (n := _groups(w[5])) and n == want[:len(n)] and (len(n) > 1 or w[5][-1] in '.,')]
    return bool(totals and printed) and not any(_belongs(w, total) for w in printed for total in totals)


def without_cut(text, meta):
    """The second reading without the numbers the edge may have cut: it cannot confirm them."""
    cut, whole = _found(meta)
    if not cut or not text:
        return text
    return _NUMBER_RE.sub(lambda m: ' ' if _hit(_groups(m.group()), cut, whole) else m.group(), text)


def withhold(text, meta, second_text=None):
    """An answer without the numbers the edge may have cut (app.WITHHELD in their place), and without a number in words that
    may be one of them. second_text: a reading without them (without_cut); then only the numbers it also has may stay."""
    cut, whole = _found(meta)
    if not cut or not text:
        return text
    known = None if second_text is None else set(_groups(second_text))
    doubtful = _doubtful(cut)
    values = {g for word, _ in cut for number in _numbers(word) for g in number if g > 9} | doubtful - {1}     # "bir kutu"

    def keep(match):
        number = _groups(match.group())
        out = (_hit(number, cut, whole) or len(number) == 1 and number[0] in doubtful
               or known is not None and not known.issuperset(number))
        return app.WITHHELD if out else match.group()

    def said(match):
        words = [scene.tr_fold(w).replace('dord', 'dort') for w in re.findall(_DIGIT, match.group(), re.I)]
        runs = (words[i:j] for i in range(len(words)) for j in range(i + 1, len(words) + 1))
        return app.WITHHELD if any(scene._tr_words_to_number(' '.join(run)) in values for run in runs) else match.group()
    return _WORDS_RE.sub(said, _SAID_RE.sub(app.WITHHELD, _NUMBER_RE.sub(keep, text)))


def guard(speech, meta, profile, second_text=None):
    """withhold() for what is said aloud: it names what was left out and the way to turn."""
    kept = withhold(speech, meta, second_text)
    if kept == speech:
        return speech
    note = app.NUMBERS_NOTE.get(profile, app.NUMBERS_NOTE['yetiskin'])
    return with_way(kept if 'doğrulayamadım' in kept else f'{kept} {note}', meta, profile)


def _photo_side(side, size, photo, angle):
    """The side of the photo that is `side` of the page as it was read (turned by `angle`)."""
    width, height = size
    x, y = {'left': (0, height / 2), 'right': (width, height / 2), 'up': (width / 2, 0), 'down': (width / 2, height)}[side]
    left, top, _, _ = line_reader.unrotated_box((x, y, x, y), photo, angle)
    return min(_SIDES, key={'left': left, 'right': photo[0] - left, 'up': top, 'down': photo[1] - top}.get)


def way(meta, profile):
    """Which way to turn, '' without a cut number. The framing coach's own sentence."""
    layout, cut = (meta or {}).get('layout') or {}, _found(meta)[0]
    if not cut:
        return ''
    cut = [(word, side) for word, side in cut if side != 'finger']
    if not cut:
        return FINGER
    said = app.analyze_framing_hint((meta or {}).get('framing'), profile)
    if said and (meta['framing'].get('aim') in (*_SIDES, 'farther')):
        return said
    width, height = layout['size']
    if layout.get('angle') in (90, 270):
        width, height = height, width
    sides = Counter(_photo_side(side, layout['size'], (width, height), layout.get('angle') or 0) for _, side in cut)
    both = {'left', 'right'} <= sides.keys() or {'up', 'down'} <= sides.keys()
    return app.analyze_framing_hint({'aim': 'farther' if both else sides.most_common(1)[0][0]}, profile)


def with_way(answer, meta, profile):
    """The answer with the way to turn; it takes the place of "hold it steady", wherever that was said."""
    said = way(meta, profile)
    if not said:
        return answer
    for advice in _ADVICE:
        answer = answer.replace(app.retake_hint(advice, profile) or '\0', ' ')
    answer = re.sub(r' {2,}', ' ', answer).strip()
    return answer if said in answer else f'{answer} {said}'


# A sentence that runs over lines gets a full stop at each line's end in format_speech_text: "gömlek giymesini. rica ederiz."
_WRAPPED_RE = re.compile(r'(?:(?<=[^\W\d_]{4})|(?<=\bve)|(?<=\bbir)|(?<=\bile)|(?<=\bi\u00e7in)|(?<=\bd[ea])|(?<=\bbu))\. (?=[a-zçğıöşü])')


def flowing(speech):
    """The text without a stop in the middle of a sentence."""
    return _WRAPPED_RE.sub(' ', speech or '')


OTHER_AMOUNT = {'yetiskin': 'Etikette başka bir tutar daha var; onu doğrulayamadım.', 'uzman': 'Etikette başka tutar var, doğrulanmadı.'}


def other_amount(speech, values, profile):
    """scene.py verifies one price, the labelled one; the price per kilo or the old price beside it is a "conflict", and the
    price was followed by "Fiyat iki okumada farklı çıktı; doğrulayamadım. Biraz yaklaştırıp tekrar dene.", which is not so."""
    prices = [c for c in values if c.get('kind') == 'price']
    said = {scene._price_value(c['value']) for c in prices if c.get('verified') and scene._mentioned('price', c['value'], speech, None)}
    others = [c for c in prices if not c.get('verified')]
    if profile == 'cocuk' or not said or not others or any(scene._price_value(c['value']) in said for c in others):
        return speech
    for c in others:
        speech = speech.replace(scene.unverified_note('price', c['value'], c.get('status'), profile),
                                OTHER_AMOUNT.get(profile, OTHER_AMOUNT['yetiskin']))
    if not any(c.get('safety_critical') and not c.get('verified') and c.get('kind') != 'price' for c in values):
        for advice in _ADVICE:      # another photo would say the same
            speech = speech.replace(app.retake_hint(advice, profile) or '\0', '')
    return ' '.join(speech.split())


def install_engine(engine):
    """Put the rule into the reading of one app.Engine."""
    second_text, contradicts = engine._second_text, engine._line_contradicts
    offline_checked, checked_speech, run_scene = engine._offline_checked, engine._checked_speech, engine._run_scene
    extract = engine._extract_raw_text

    def read(image, *args, **kwargs):
        text, meta = extract(image, *args, **kwargs)
        return text, {**meta, 'cut': cut_words(meta.get('layout'), image)}

    def offline(qa, raw_text, second, prof, today, image=None, meta=None, rebuild=None):
        out = offline_checked(qa, raw_text, second, prof, today, image, meta, rebuild)
        answer = flowing(out['answer'])
        if out.get('offline_check') not in (None, 'agree'):
            answer = with_way(answer, meta, prof)
        if answer == out['answer']:
            return out
        first, _ = app.split_first_sentence(answer, max_chars=app.PROFILES[app.parse_profile(prof)]['chunk_max_chars'])
        return {**out, 'answer': answer, 'first_sentence': first}

    def speech(raw_text, spoken, rebuild, second, prof, today, image=None, meta=None):
        text, verdict = checked_speech(raw_text, spoken, rebuild, second, prof, today, image, meta)
        text = flowing(text)
        return (text if verdict in (None, 'agree') else with_way(text, meta, prof)), verdict

    def look(*args, **kwargs):
        out = run_scene(*args, **kwargs)
        meta, prof = out.get('meta'), app.parse_profile(kwargs.get('profile', 'yetiskin'))
        if not _found(meta)[0]:
            out['speech'] = other_amount(out['speech'], out.get('critical_values') or (), prof)
            return out
        out['speech'] = guard(out['speech'], meta, prof)
        for c in out.get('critical_values') or ():
            if c.get('verified') and is_cut(c.get('value'), meta):
                c.update(verified=False, status='unconfirmed')
        out['speech'] = other_amount(out['speech'], out.get('critical_values') or (), prof)
        if any(not c.get('verified') and is_cut(c.get('value'), meta) for c in out.get('critical_values') or ()):
            out['speech'] = with_way(out['speech'], meta, prof)
        text = withhold(out.get('full_text'), meta)      # and what the read memory may repeat later
        if text != out.get('full_text'):
            out['full_text'], out['highlights'] = text, app.extract_smart_highlights(text, today=kwargs.get('today'))
            engine.last_read_confirmed = withhold(engine.last_read_confirmed, meta)
        return out
    engine._second_text = lambda second, meta: without_cut(second_text(second, meta), meta)
    engine._line_contradicts = lambda kind, value, image, meta: (
        is_cut(value, meta) or kind == 'price' and not_the_total(value, (meta or {}).get('layout'))
        or contradicts(kind, value, image, meta))
    engine._offline_checked, engine._checked_speech, engine._run_scene = offline, speech, look
    engine._extract_raw_text = read
    return engine


def install(application):
    if isinstance(application.engine, app.Engine):      # not a test's own engine
        install_engine(application.engine)
    return application
