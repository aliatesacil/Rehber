"""Critical-line reader: a third, independent look at the one line a dose, date or price was read from.

Why: both offline channels are Tesseract, so a shared misread agrees with itself. In benchmark_dual_reader.py seed 46
(image 780, a clean frame) both read "2,5 mg" as "2,9 mg" and the wrong dose would have been spoken. A small
convolutional recognizer (PP-OCRv4 mobile, CTC; 10.9 MB ONNX, Apache-2.0) reads that line as "2,5 mg".

It can only take a value back, never confirm or supply one: its alphabet has no ç ğ ı ö ş İ ₺, it often loses a dot or
slash, and as a full second channel it withheld 10 % of the correct dates. So the rule is "contradicts": the line,
read with confidence >= CONTRADICT_CONF, shows the same kind of value with other digits. On 882 correct values of
seed 46 (development data) that withheld none (20 Dec 2026).

Optional: without onnxruntime/numpy or the model file (REHBER_LINE_MODEL) `available()` is False and the two Tesseract
channels decide alone, as before. The crop stays in memory; nothing is logged.
"""
import math
import os
import re
import threading

CONTRADICT_CONF = 0.90
LINE_HEIGHT = 48          # the model's input height
MIN_WIDTH = 320           # shorter lines are padded to this, as in the reference implementation
MAX_WIDTH = 1600          # a very long crop is squeezed, never an unbounded input

_NUMBER = r'\d+(?:[.,]\d+)*'
_TOKEN_RE = re.compile(r'\d+(?:[.,/-]\d+)*')
_UNITS = {'mg': r'mg', 'mcg': r'(?:mcg|µg|μg|ug)', 'g': r'(?:g|gr)', 'ml': r'ml', 'kg': r'kg', 'l': r'(?:l|lt)', 'iu': r'(?:iu|ui)'}
_VALUE_UNIT_RE = re.compile(r'\d\s*([a-zµμ]+)', re.I)
_PRICE_RE = re.compile(rf'(?<![\d.,])({_NUMBER})\s*tl(?![a-z])(?!\s*/)', re.I)
_DATE_RE = re.compile(r'(?<![\d./-])(?:(\d{1,2})\s?[./-]\s?)?(\d{1,2})\s?[./-]\s?(\d{4})(?!\d)')


def _digits(text):
    return re.sub(r'\D', '', text or '')


def _readings(token):
    """The amounts a printed number can stand for: "2,5" -> {2.5}; "1.250" -> {1250, 1.25} (thousands or decimals)."""
    parts = re.split(r'[.,]', token)
    if len(parts) == 1:
        return {float(token)}
    whole, last = ''.join(parts[:-1]), parts[-1]
    values = {float(f'{whole}.{last}')}
    if not token.startswith('0') and all(len(p) == 3 for p in parts[1:]):   # "0.125" is never 125
        values.add(float(whole + last))
    return values


def _amount_contradicts(value_token, line_tokens):
    mine = _readings(value_token)
    for token in line_tokens:
        if mine & _readings(token):
            return False
        if _digits(token) == _digits(value_token) and token.isdigit():
            return False   # the line reader lost the mark ("2,5" -> "25"): no evidence
    return bool(line_tokens)


def _dates(text):
    out = []
    for day, month, year in _DATE_RE.findall(text or ''):
        if 1 <= int(month) <= 12 and 2000 <= int(year) <= 2100 and (not day or 1 <= int(day) <= 31):
            out.append((int(day) if day else None, int(month), int(year)))
    return out


def contradicts(kind, value, line_text, conf):
    """True when the line was read confidently and shows another value of the same kind (never the same one too)."""
    if not line_text or not value or conf < CONTRADICT_CONF:
        return False
    if kind == 'expiry':
        mine, seen = _dates(value), _dates(line_text)
        if not mine or not seen:
            return False
        day, month, year = mine[0]
        return not any((m, y) == (month, year) and (d is None or day is None or d == day) for d, m, y in seen)
    number = re.search(_NUMBER, value)
    if number is None:
        return False
    if kind == 'price':
        return _amount_contradicts(number.group(), _PRICE_RE.findall(line_text))
    if kind == 'dosage':
        unit = _VALUE_UNIT_RE.search(value)
        pattern = _UNITS.get(unit.group(1).lower().replace('µg', 'mcg').replace('μg', 'mcg')) if unit else None
        if pattern is None:
            return False
        return _amount_contradicts(number.group(),
                                   re.findall(rf'(?<![\d.,])({_NUMBER})\s*{pattern}(?![a-z])', line_text, re.I))
    return False


def _line_of(anchor, words):
    middle = anchor[1] + anchor[3] / 2.0
    return [w for w in words if abs((w[1] + w[3] / 2.0) - middle) < 0.6 * max(anchor[3], w[3])]


def value_line_box(words, value, size):
    """(left, top, right, bottom) of the text line `value` was read from, with a margin; None when it is not there.

    `words` are parse_tesseract_tsv boxes in the coordinates of an image of `size` (width, height). When the number
    stands on several lines ("20 mg" and "20 tablet") the line that also carries the value's unit wins."""
    want = _digits(value)
    if not want:
        return None
    exact = [w for w in words if any(_digits(t) == want for t in _TOKEN_RE.findall(w[5]))]
    if not exact:   # a value repaired from split words ("02.08 2027"): its longest piece
        pieces = [w for w in words if len(_digits(w[5])) >= 2 and _digits(w[5]) in want]
        exact = sorted(pieces, key=lambda w: -len(_digits(w[5])))[:1]
    if not exact:
        return None
    unit = re.sub(r'[^a-zµμ]', '', value.lower())
    lines = [_line_of(w, words) for w in exact]
    line = next((ln for ln in lines if unit and unit in ''.join(w[5] for w in ln).lower()), lines[0])
    left, right = min(w[0] for w in line), max(w[0] + w[2] for w in line)
    top, bottom = min(w[1] for w in line), max(w[1] + w[3] for w in line)
    height = bottom - top
    return (max(0, int(left - 0.5 * height)), max(0, int(top - 0.3 * height)),
            min(size[0], int(math.ceil(right + 0.5 * height))), min(size[1], int(math.ceil(bottom + 0.3 * height))))


def upright_words(words, size):
    """(words, size, turn) with the boxes as if the page stood upright.

    Tesseract reads a page turned a quarter clockwise by itself and reports tall, thin boxes; its lines then run
    downwards. They are turned back here (`turn` = 90: PIL's rotate(90) makes the same image upright)."""
    shaped = [w for w in words if sum(ch.isalnum() for ch in w[5]) >= 3]
    if not shaped or 2 * sum(w[3] > 1.2 * w[2] for w in shaped) <= len(shaped):
        return words, size, 0
    width, height = size
    return [(top, width - left - w, h, w, conf, text) for left, top, w, h, conf, text in words], (height, width), 90


def unrotated_box(box, size, angle):
    """A box in `image.rotate(angle, expand=True)` -> the same place in `image`, whose size is `size`."""
    left, top, right, bottom = box
    width, height = size
    if angle == 90:
        return width - bottom, left, width - top, right
    if angle == 180:
        return width - right, height - bottom, width - left, height - top
    if angle == 270:
        return top, height - right, bottom, height - left
    return left, top, right, bottom


def value_line_image(image, layout, value):
    """The line `value` was read from, cut from the photo itself and upright; None when it cannot be located.

    layout: {'words': boxes, 'size': (w, h) of the image they belong to, 'angle': how far that image was turned from
    the photo with PIL's rotate}. That image is a smaller, filtered copy; the reader gets the photo's own pixels."""
    if image is None or not layout or not layout.get('words'):
        return None
    box = value_line_box(layout['words'], value, layout['size'])
    if box is None:
        return None
    width, height = layout['size']
    if layout['angle'] in (90, 270):
        width, height = height, width
    left, top, right, bottom = unrotated_box(box, (width, height), layout['angle'])
    sx, sy = image.width / float(width), image.height / float(height)
    crop = image.crop((max(0, int(left * sx)), max(0, int(top * sy)),
                       min(image.width, int(math.ceil(right * sx))), min(image.height, int(math.ceil(bottom * sy)))))
    if crop.width < 1 or crop.height < 1:
        return None
    return crop.rotate(layout['angle'], expand=True) if layout['angle'] else crop


def can_contradict(kind, value):
    """False for values this reader has nothing to say about ("Günde 2 kez", "1 tablet"): no need to read the line."""
    if kind != 'dosage':
        return bool(_digits(value))
    unit = _VALUE_UNIT_RE.search(value or '')
    return bool(unit) and unit.group(1).lower().replace('µg', 'mcg').replace('μg', 'mcg') in _UNITS


def runtime_available():
    try:
        import numpy  # noqa: F401, PLC0415
        import onnxruntime  # noqa: F401, PLC0415
    except ImportError:
        return False
    return True


class LineReader:
    """One text line (PIL image) -> (text, confidence). Loaded on first use; safe to share between threads."""

    def __init__(self, model_path, threads=1, infer=None, characters=None):
        self.model_path = model_path or ''
        self.threads = int(threads)
        self._infer = infer
        self._characters = ([''] + list(characters) + [' ']) if characters is not None else None
        self._lock = threading.Lock()
        self._failed = False

    def available(self):
        if self._infer is not None:
            return True
        return bool(not self._failed and self.model_path and os.path.isfile(self.model_path) and runtime_available())

    def _load(self):
        with self._lock:
            if self._infer is None:
                import onnxruntime  # noqa: PLC0415
                options = onnxruntime.SessionOptions()
                options.intra_op_num_threads = self.threads
                options.inter_op_num_threads = 1
                session = onnxruntime.InferenceSession(self.model_path, options, providers=['CPUExecutionProvider'])
                names = session.get_modelmeta().custom_metadata_map['character'].splitlines()
                name = session.get_inputs()[0].name
                self._characters = [''] + names + [' ']   # class 0 is the CTC blank
                self._infer = lambda batch: session.run(None, {name: batch})[0]
            return self._infer

    def warm_up(self):
        """Load the model before the first label needs it. False when the reader is off."""
        if not self.available():
            return False
        from PIL import Image  # noqa: PLC0415
        self.read(Image.new('RGB', (MIN_WIDTH, LINE_HEIGHT), (255, 255, 255)))
        return self.available()

    @staticmethod
    def _tensor(image):
        import numpy  # noqa: PLC0415
        rgb = image.convert('RGB')
        width = min(MAX_WIDTH, max(1, math.ceil(LINE_HEIGHT * rgb.width / float(rgb.height))))
        pixels = numpy.asarray(rgb.resize((width, LINE_HEIGHT), 2), dtype=numpy.float32)   # 2 = bilinear
        batch = numpy.zeros((1, 3, LINE_HEIGHT, max(MIN_WIDTH, width)), dtype=numpy.float32)
        batch[0, :, :, :width] = pixels[:, :, ::-1].transpose(2, 0, 1) / 127.5 - 1.0       # the model expects BGR
        return batch

    def read(self, image):
        """('', 0.0) when nothing was read, the model is missing or it failed: never an exception."""
        if not self.available():
            return '', 0.0
        try:
            scores = self._load()(self._tensor(image))[0]
            best, chars, confs, previous = scores.argmax(axis=1), [], [], 0
            for step, index in enumerate(best):
                if index != previous and index != 0 and index < len(self._characters):
                    chars.append(self._characters[index])
                    confs.append(float(scores[step, index]))
                previous = index
        except Exception:  # noqa: BLE001 - an optional check must never break a reading
            if self._infer is None:
                self._failed = True   # a broken model file: do not try to load it on every request
            return '', 0.0
        return ''.join(chars).strip(), (sum(confs) / len(confs) if confs else 0.0)


def from_env():
    """The server's reader: REHBER_LINE_MODEL names the ONNX file (Docker image: /ocr-models/...); empty = off."""
    return LineReader(os.environ.get('REHBER_LINE_MODEL', '').strip())
