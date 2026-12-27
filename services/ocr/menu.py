"""Lokanta menüsü: yerel Gemma satır satır kopyalar, Tesseract fiyatları denetler, kullanıcı bölüm bölüm dinler.

Neden ayrı bir yol (23 Ara 2026): düz okuma bir menüde önce bütün adları, sonra bütün fiyatları söylüyordu. Gemma ise
satırları doğru eşliyor ama bir satırı atlayınca sonraki fiyatları kaydırabiliyor ("Çay 220", kâğıtta 320). Bu yüzden:
- Bir fiyat ancak ikinci okuyucu aynı adın satırında aynı sayıyı görürse söylenir; yoksa "fiyatından emin değilim".
- İkinci okuyucunun gördüğü ama Gemma'nın yazmadığı satır varsa "atlamış olabilirim" denir.
Menü yalnız bellekte, 10 dakika durur; fotoğraf saklanmaz. Ölçüm: scripts/tests/eval_menu.py.
"""
import difflib
import io
import re
import subprocess
import tempfile
import threading
import time
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

TTL_S = 600.0
DEADLINE_S = 25.0
TOKENS = 1200
SHORT_MENU = 6           # up to this many rows are read out at once instead of asking for a section
PROMPT = (
    "This is a photo of a restaurant menu held by a blind person. Copy it row by row. sections: the headings printed on "
    "the menu, in order, each with its rows (one section with an empty name if there are no headings). name: the dish or "
    "drink exactly as printed, in Turkish. price: the price printed on the same row, exactly as printed with its currency "
    "sign, or an empty string if that row has no price or you cannot read it clearly. Go through the rows one at a time "
    "and never skip one: a skipped row gives the next rows a wrong price. Never guess a price and never add a dish that "
    "is not printed. title: the restaurant's name if printed, else empty. menu: false if this is not a menu or a price "
    "list.")
_ROW = {'type': 'object', 'properties': {'name': {'type': 'string'}, 'price': {'type': 'string'}},
        'required': ['name', 'price']}
SCHEMA = {'type': 'object', 'properties': {
    'menu': {'type': 'boolean'}, 'title': {'type': 'string'},
    'sections': {'type': 'array', 'items': {'type': 'object', 'properties': {
        'name': {'type': 'string'}, 'rows': {'type': 'array', 'items': _ROW}}, 'required': ['name', 'rows']}}},
    'required': ['menu', 'title', 'sections']}

NOT_A_MENU = "Bu bir menüye benzemiyor. Yazıyı olduğu gibi okumam için 'oku' de."
NOT_READ = 'Menüyü okuyamadım. Saati menünün otuz santim üstünde tut, menünün tamamı görünsün, sonra yeniden iste.'
NO_MODEL = 'Menüyü şu an okuyamıyorum: yapay zekâ cevap vermiyor.'
UNSURE = 'fiyatından emin değilim'
SKIPPED = 'En az bir satırı atlamış olabilirim.'

_FOLD = str.maketrans('çğıöşüâîûÇĞİIÖŞÜÂÎÛ', 'cgiosuaiucgiiosuaiu')
_AMOUNT = r'\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?|\d+(?:[.,]\d{1,2})?'


def fold(text):
    return ' '.join(re.findall(r'[a-z0-9]+', (text or '').translate(_FOLD).lower()))


def sentence_case(text):
    """"KEBAPLAR" -> "Kebaplar"; mixed case stays."""
    if text != text.upper():
        return text
    low = text.replace('İ', 'i').replace('I', 'ı').lower()
    return ' '.join({'i': 'İ', 'ı': 'I'}.get(w[0], w[0].upper()) + w[1:] for w in low.split())


def amount(text):
    """The price in a text as a number of kuruş, or None ("350,00 TL" -> 35000, "1.250 ₺" -> 125000)."""
    found = re.findall(_AMOUNT, text or '')
    if len(found) != 1:
        return None
    whole, _, part = found[0].partition(',')
    if not part and re.search(r'\.\d{1,2}$', whole):
        whole, _, part = whole.rpartition('.')
    return int(whole.replace('.', '')) * 100 + int((part or '0').ljust(2, '0'))


def spoken_amount(kurus):
    lira, rest = divmod(kurus, 100)
    return f'{lira} lira' + (f' {rest} kuruş' if rest else '')


@dataclass
class Row:
    name: str
    price: int = None        # kuruş; None: not printed or not confirmed
    sure: bool = False       # the second reader saw the same amount on the row of the same name

    def say(self):
        return f'{self.name}, {spoken_amount(self.price)}.' if self.sure else f'{self.name}, {UNSURE}.'


@dataclass
class Menu:
    title: str = ''
    sections: list = field(default_factory=list)     # [(name, [Row])]
    skipped: bool = False
    way: str = ''            # which way to turn when prices stand at the edge of the photo

    def rows(self):
        return [row for _, rows in self.sections for row in rows]


# ------------------------------------------------------------------------------------------------ two readers
def tilt_of(image, most=10.0):
    """By how many degrees the lines of a page are turned (counter-clockwise), from the row means of a small copy."""
    from PIL import Image
    small = image.convert('L')
    small.thumbnail((480, 480), Image.LANCZOS)
    w, h = small.size

    def sharpness(angle):
        rows = small.rotate(-angle, resample=Image.BILINEAR, fillcolor=small.getpixel((w // 2, h - 1))) \
            .crop((w // 8, h // 8, w - w // 8, h - h // 8)).resize((1, h - 2 * (h // 8)), Image.BOX).tobytes()
        return sum((a - b) ** 2 for a, b in zip(rows, rows[1:]))
    steps = [n / 2 for n in range(int(-2 * most), int(2 * most) + 1)]
    return max(steps, key=lambda angle: (sharpness(angle), -abs(angle)))


def straighten(jpeg):
    """The photo with its lines level: on a page tilted by 4 degrees Gemma gave each dish the next row's price."""
    from PIL import Image
    try:
        with Image.open(io.BytesIO(jpeg)) as src:
            image = src.convert('RGB')
        tilt = tilt_of(image)
        if abs(tilt) < 0.5:
            return jpeg
        buf = io.BytesIO()
        image.rotate(-tilt, resample=Image.BICUBIC, fillcolor=image.getpixel((2, 2))).save(buf, 'JPEG', quality=92)
        return buf.getvalue()
    except (OSError, ValueError):
        return jpeg


def without_leaders(grey):
    """The page without its dotted lines ("Çay ........ 25 TL"), which Tesseract reads as noise. A dot goes only when
    nothing is next to it and at least four more stand on the same line nearby, so "1.250" and "i" keep theirs."""
    try:
        import numpy as np   # noqa: PLC0415 - with faster-whisper on the server; without it the page stays as it is
    except ImportError:
        return grey
    from PIL import Image, ImageFilter
    page = np.asarray(grey, dtype=np.int16)
    small = grey.resize((max(1, grey.width // 8), max(1, grey.height // 8)), Image.BOX).filter(ImageFilter.MedianFilter(5))
    paper = np.asarray(small.resize(grey.size, Image.BILINEAR), dtype=np.int16)      # its colour around each pixel
    ink = (np.abs(page - paper) > 28).astype(np.int32)

    def around(mask, ry, rx):
        total = np.pad(mask, ((ry + 1, ry), (rx + 1, rx))).cumsum(0).cumsum(1)
        h, w = 2 * ry + 1, 2 * rx + 1
        return total[h:, w:] - total[:-h, w:] - total[h:, :-w] + total[:-h, :-w]
    out = page.copy()
    for near, far in ((2, 4), (3, 6)):
        alone = ((ink > 0) & (around(ink, near, near) == around(ink, far, far))).astype(np.int32)
        starts = alone.copy()
        starts[:, 1:] &= 1 - alone[:, :-1]
        dots = around(starts, 0, 12 * far) >= 5
        spot = around((alone > 0) & dots, near, near) > 0
        out[spot] = paper[spot]
    return Image.fromarray(out.astype(np.uint8))


class _Lines(list):
    way = ''


def second_lines(jpeg, run=None):
    """The lines of the menu as Tesseract sees them, in three page modes / sizes run side by side. [] when it fails.

    A price that touches the edge of the photo is left out: of "95,00" only "9" may be in the picture, and both readers
    see that (27 Dec 2026: 7 of 7 prices wrong on a menu that ran out of the frame on the right; cut_frame.py)."""
    import cut_frame  # noqa: PLC0415 - it needs app.py, which loads this module
    from PIL import Image
    run = run or _tesseract
    with Image.open(io.BytesIO(jpeg)) as src:
        grey = without_leaders(src.convert('L'))
    big = grey.resize((grey.width * 3 // 2, grey.height * 3 // 2), Image.LANCZOS)
    with ThreadPoolExecutor(3) as pool:
        texts = list(pool.map(lambda job: run(*job), ((grey, 6), (big, 6), (big, 4))))
    seen = [getattr(text, 'meta', None) for text in texts]
    out = _Lines([line for line in cut_frame.without_cut(text, meta).splitlines() if line.strip()]
                 for text, meta in zip(texts, seen))
    out.way = next(filter(None, (cut_frame.way(meta, 'yetiskin') for meta in seen)), '')
    return out


def _tesseract(image, psm):
    buf = io.BytesIO()
    image.save(buf, 'PNG')
    import app  # noqa: PLC0415 - app.py loads this module
    import cut_frame  # noqa: PLC0415
    with tempfile.TemporaryDirectory(prefix='rehber-menu-') as tmp:
        out = Path(tmp) / 'out'
        try:
            subprocess.run(['tesseract', 'stdin', str(out), '-l', 'tur', '--psm', str(psm), 'txt', 'tsv'], input=buf.getvalue(),
                           capture_output=True, timeout=12, check=True)
            text = cut_frame.Text(out.with_suffix('.txt').read_text(encoding='utf-8', errors='replace'))
            words = app.parse_tesseract_tsv(out.with_suffix('.tsv').read_text(encoding='utf-8', errors='replace'))
        except (OSError, subprocess.SubprocessError):
            return ''
    layout = {'words': words, 'size': image.size, 'angle': 0}
    text.meta = {'layout': layout, 'cut': cut_frame.cut_words(layout, image)}
    return text


def _line_score(name, line):
    """How much of a row's name is in a line (0..1), each word allowed one or two wrong letters."""
    words, printed = fold(name).split(), fold(line).split()
    if not words or not printed:
        return 0.0
    return sum(max(difflib.SequenceMatcher(None, w, p).ratio() for p in printed) for w in words) / len(words)


def _names_line(name, line, names):
    """Is this the line of `name`? It belongs to the name it looks most like ("Kaşarlı" / "Kuşbaşılı Pide"), and to the
    longer one of two that are both in it ("Sütlaç" / "Fırın Sütlaç")."""
    def rank(one):
        return round(_line_score(one, line), 3), len(fold(one).split())
    mine = rank(name)
    return mine[0] >= 0.8 and not any(rank(other) >= mine for other in names if other != name)


def _agrees(name, price, line, lira_sign):
    """Does the line end with this price? The sign ₺ is read as one more digit ("220 ₺" -> "2205").
    None: the line shows no price; the "2" of "Çay 2 bardak" is not one."""
    tail = re.findall(_AMOUNT, line)
    if len(tail) <= len(re.findall(_AMOUNT, name)):
        return None
    if tail[-1].isdigit() and re.match(r'(?!\s*(?:tl|₺|lira)).*[^\W\d_]{3}', line[line.rfind(tail[-1]) + len(tail[-1]):], re.I):
        return None
    if amount(tail[-1]) == price:
        return True
    last = tail[-1]
    return bool(lira_sign and last.isdigit() and len(last) > 1 and last[-1] != '0' and int(last[:-1]) * 100 == price)


def confirm(menu, lines_by_pass, lira_sign):
    """Mark the prices that a second reader saw on the same row, and whether it saw rows that are missing."""
    rows = menu.rows()
    names = [row.name for row in rows]
    unmatched = []
    for lines in lines_by_pass:
        used = set()
        for row in rows:
            if row.price is None:
                continue
            mine = [i for i, line in enumerate(lines) if _names_line(row.name, line, names)]
            verdicts = {_agrees(row.name, row.price, lines[i], lira_sign) for i in mine}
            used.update(mine)
            if verdicts == {True} and names.count(row.name) == 1:
                row.sure = True
        unmatched.append({fold(re.sub(r'[\d.,:;_-].*', '', line)) for i, line in enumerate(lines)
                          if i not in used and re.search(r'\d{2,}\W*(?:tl)?\W*$', line, re.IGNORECASE)
                          and re.match(r'\W*[^\W\d_]{4,}', line)
                          and not any(_line_score(name, line) >= 0.6 for name in names)})
    # A row that two passes saw and the model did not write
    menu.skipped = any(a and b and difflib.SequenceMatcher(None, a, b).ratio() >= 0.8 for n, one in enumerate(unmatched)
                       for other in unmatched[n + 1:] for a in one for b in other)
    return menu


def from_model(data):
    """(Menu, printed with ₺?) of the model's JSON; None when it is not a menu or holds no row."""
    if not isinstance(data, dict) or data.get('menu') is False:
        return None, False
    menu, sign = Menu(title=sentence_case(' '.join(str(data.get('title') or '').split())[:60])), False
    for section in data.get('sections') if isinstance(data.get('sections'), list) else []:
        if not isinstance(section, dict):
            continue
        rows = []
        for item in section.get('rows') if isinstance(section.get('rows'), list) else []:
            name = ' '.join(str(item.get('name') or '').split())[:60] if isinstance(item, dict) else ''
            if name:
                sign = sign or '₺' in str(item.get('price'))
                rows.append(Row(sentence_case(name), amount(str(item.get('price') or ''))))
        if rows:
            menu.sections.append((sentence_case(' '.join(str(section.get('name') or '').split())[:40]), rows))
    return (menu if menu.sections else None), sign


def read(jpeg, ask, second=second_lines):
    """(Menu or None, what to say). `ask(jpeg, prompt, schema, tokens, deadline_s)` -> the local model's JSON."""
    jpeg = straighten(jpeg)
    with ThreadPoolExecutor(1) as pool:
        lines = pool.submit(second, jpeg)
        try:
            data = ask(jpeg, PROMPT, SCHEMA, TOKENS, deadline_s=DEADLINE_S)
        except Exception as error:  # noqa: BLE001 - LocalModelError and anything odd: the user hears a sentence
            return None, NOT_READ if getattr(error, 'reason', '') == 'malformed' else NO_MODEL
        menu, sign = from_model(data)
        if menu is None:
            return None, NOT_A_MENU if isinstance(data, dict) and data.get('menu') is False else NOT_READ
        try:
            confirm(menu, lines.result(), sign)
            if not all(row.sure for row in menu.rows() if row.price is not None):
                menu.way = getattr(lines.result(), 'way', '')
        except Exception:  # noqa: BLE001 - no second reader: no price is said
            for row in menu.rows():
                row.sure = False
    return menu, overview(menu)


# ------------------------------------------------------------------------------------------------ what is said
def _notes(menu):
    return ''.join(' ' + note for note in (SKIPPED if menu.skipped else '', menu.way) if note)


def overview(menu):
    head = f'Menü: {menu.title}. ' if menu.title else 'Bu bir menü. '
    if len(menu.rows()) <= SHORT_MENU or len(menu.sections) == 1:
        return head + ' '.join(section_speech(name, rows) for name, rows in menu.sections) + _notes(menu)
    names = [name or 'Başlıksız bölüm' for name, _ in menu.sections]
    return f"{head}{len(names)} bölüm var: {', '.join(names)}. Hangisini okuyayım?" + _notes(menu)


def section_speech(name, rows):
    return (f'{name}: ' if name else '') + ' '.join(row.say() for row in rows)


# ------------------------------------------------------------------------------------------------ what is asked
_REQUEST_RE = re.compile(r'^(?:(?:bu|su|lutfen|rehber|bana|onumdeki|elimdeki) )*(?:menuyu|menuye|menude|yemek listesi(?:ni|ne|nde))'
                         r'(?: (?:bana|bir|bolum|oku|okur|okuyun|okuyabilir|bak|bakar|anlat|soyle|ne|neler|var|yaziyor|misin|musun|lutfen))*$')
_FILLER = frozenset(
    'bana bir de peki lutfen oku okur okuyun okuyabilir soyle soyler anlat misin musun ne neler nedir var mi mu kac lira '
    'para tl kadar fiyat fiyati fiyatlari ucret ucreti bolumu bolumunu bolum bolumler bolumleri kismi kismini hangi hangisi hangileri olan en '
    'ucuz ucuzu pahali pahalisi icinde arasinda menude menudeki menu listede simdi ve ile icin rehber'.split())


def is_request(text):
    """"Menüyü oku", "Menüde neler var?": a photo of a menu is wanted ("yardım menüsü" is not)."""
    return bool(_REQUEST_RE.match(fold(text)))


def _stem(word):
    return re.sub(r'(?:lar|ler)(?:i|in|inin|dan|den|da|de)?$', '', word)


def _hears(said, printed):
    """Is a said word the printed one with a case ending ("künefenin" / "künefe", "çorbası" / "çorbaları")?"""
    a, b = _stem(said), _stem(printed)
    short, long = sorted((a, b), key=len)
    return len(short) >= 2 and long.startswith(short[:-1] if len(short) > 4 else short) and len(long) - len(short) <= 4


def answer(menu, text):
    """The spoken answer to a follow-up about the menu, or None when it is not (only) about the menu."""
    words = fold(text).split()
    if not words:
        return None
    rest = [w for w in words if w not in _FILLER]
    phrase = ' '.join(words)
    if not rest:
        if re.search(r'\b(?:bolum\w*|menude|neler var)\b', phrase):
            return overview(menu)
        if re.search(r'\ben (?:ucuz|pahali)\w*', phrase):
            return _extreme(menu.rows(), 'pahali' in phrase)
        return None
    if all(re.match(r'(?:hepsi|tamami|tumu)(?:ni|nu)?$', w) for w in rest):
        return ' '.join(section_speech(name, rows) for name, rows in menu.sections) + _notes(menu)
    sections = [(name, rows) for name, rows in menu.sections
                if name and all(any(_hears(w, p) for p in fold(name).split()) for w in rest)]
    items = [row for row in menu.rows() if all(any(_hears(w, p) for p in fold(row.name).split()) for w in rest)]
    exact = [row for row in items if len(fold(row.name).split()) == len(rest)]
    if re.search(r'\ben (?:ucuz|pahali)\w*', phrase):
        scope = [row for _, rows in sections for row in rows] or items
        return _extreme(scope, 'pahali' in phrase) if scope else None
    if sections:
        return ' '.join(section_speech(name, rows) for name, rows in sections)
    if exact or items:
        return ' '.join(row.say() for row in (exact or items)[:8])
    return None


def _extreme(rows, dearest):
    sure = [row for row in rows if row.sure]
    if not sure:
        return 'Fiyatlardan emin değilim, en uygununu söyleyemem.'
    price = (max if dearest else min)(row.price for row in sure)
    found = ' ve '.join(row.name for row in sure if row.price == price)
    lead = 'En pahalısı' if dearest else 'En ucuzu'
    if len(sure) < len(rows):
        lead = 'Emin olduğum fiyatlar içinde ' + ('en pahalısı' if dearest else 'en ucuzu')
    return f'{lead} {found}, {spoken_amount(price)}.'


class MenuStore:
    """The last menu of each wristband, for TTL_S seconds; RAM only."""

    def __init__(self, ttl_s=TTL_S, max_keys=32, clock=time.monotonic):
        self.ttl_s, self.max_keys, self.clock = ttl_s, max_keys, clock
        self._lock = threading.Lock()
        self._data = OrderedDict()

    def put(self, key, menu):
        with self._lock:
            self._data.pop(key, None)
            self._data[key] = (self.clock(), menu)
            while len(self._data) > self.max_keys:
                self._data.popitem(last=False)

    def get(self, key):
        with self._lock:
            at, menu = self._data.get(key, (None, None))
            if at is not None and self.clock() - at > self.ttl_s:
                del self._data[key]
                return None
            return menu

    def clear(self, key):
        with self._lock:
            self._data.pop(key, None)


def install(application):
    """Give the service (app.App) the camera turn mode 'menu'. The reading code of app.py stays as it was measured."""
    plain = application._look_audio

    def look_audio(mode, question, jpeg, profile, speech_rate, cloud_consent, gemma=None):
        if mode != 'menu':
            return plain(mode, question, jpeg, profile, speech_rate, cloud_consent, gemma)
        speech = application.agent.read_menu(application.request_key, jpeg)
        return application._speak(speech, speech_rate), False, speech
    application._look_audio = look_audio
    application.agent.menu_ready = True
    return application
