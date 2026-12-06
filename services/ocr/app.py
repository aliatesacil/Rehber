"""Low-latency JPEG -> Turkish visual Q&A / OCR -> MP3 service for REHBER.

Features:
- Fast (<10 ms) pre-flight image analyzer: dark, covered-lens, blurry, specular-glare,
  overexposed detection with actionable Turkish coaching before wasting OCR cycles.
- Automatic pure-Pillow low-light & glare-aware image enhancement (adaptive gamma LUT +
  fast Retinex local illumination normalization + mild denoising + edge enhancement).
- Question-intent fast routing (/v1/ask, /v1/ask/stream, /v1/read): instant zero-OCR
  routing for light/color questions, plus targeted direct-answer extraction FIRST for
  SKT/expiry (with expired & expiring-soon warnings), dosage/mg, price/TL, allergens,
  transit/door numbers, phone numbers, and product summaries.
- All-ages response & speech-rate adaptation (`cocuk`, `yetiskin`, `yasli`, `uzman`).
- Live progressive stage streaming (/v1/ask/stream NDJSON/SSE) and sentence-progressive
  MP3 streaming (/v1/read/stream), backed by leak-proof WSGI slot release & LRU caches.
- Full backwards compatibility for /v1/read, /v1/read/stream, /v1/light, /v1/color.
- Optional consented cloud scene tier (/v1/describe, free-form /v1/ask questions): Claude
  Opus 5.5 runs in parallel with Tesseract; safety-critical numbers are spoken only when both
  readers agree, safety assertions are filtered, and every failure degrades to the OCR answer
  (see scene.py).
"""
import base64
import calendar
from collections import OrderedDict
import colorsys
from concurrent.futures import ThreadPoolExecutor
import datetime
import hashlib
import hmac
import io
import json
import math
import os
from pathlib import Path
import re
import subprocess
import tempfile
import threading
import time
from urllib.parse import parse_qs, unquote
import wave

from PIL import Image, ImageChops, ImageFilter, ImageOps, ImageStat, UnidentifiedImageError

from scene import (
    SceneDescriber,
    SceneUnavailable,
    advice_for_quality,
    compose_speech,
    fallback_note,
    is_open_scene_question,
    prepare_vlm_jpeg,
    verify_critical_values,
    wants_detail,
)

MAX_JPEG = 2 * 1024 * 1024
MAX_AUDIO = 256000
MAX_OCR_EDGE = 1600
MAX_QUESTION_CHARS = 256
Image.MAX_IMAGE_PIXELS = 8_000_000

DEFAULT_SPEECH_RATE = 165
MIN_SPEECH_RATE = 100
MAX_SPEECH_RATE = 300

CANONICAL_INTENTS = (
    'expiry', 'price', 'dosage', 'allergen', 'phone',
    'number', 'color', 'light', 'summary', 'full',
)

STREAM_STAGES = (
    'quality_ok', 'quality_warn', 'quality_reject',
    'enhancing_low_light', 'ocr_started',
    'first_answer', 'full_text', 'audio_ready', 'done',
)

PROFILES = {
    'cocuk': {'speech_rate': 150, 'max_chars': 480, 'chunk_max_chars': 105},
    'yetiskin': {'speech_rate': 165, 'max_chars': 800, 'chunk_max_chars': 140},
    'yasli': {'speech_rate': 140, 'max_chars': 700, 'chunk_max_chars': 120},
    'uzman': {'speech_rate': 220, 'max_chars': 800, 'chunk_max_chars': 160},
}

_PROFILE_ALIASES = {
    'cocuk': 'cocuk',
    'child': 'cocuk',
    'kid': 'cocuk',
    'kids': 'cocuk',
    'yetiskin': 'yetiskin',
    'standard': 'yetiskin',
    'standart': 'yetiskin',
    'adult': 'yetiskin',
    'yasli': 'yasli',
    'senior': 'yasli',
    'kidemli': 'yasli',
    'elderly': 'yasli',
    'uzman': 'uzman',
    'expert': 'uzman',
    'fast': 'uzman',
    'hizli': 'uzman',
}

GUIDANCE_HINTS = {
    'dark': 'Ortam çok karanlık. Işığı açıyorum veya ışığa dönün.',
    'overexposed': 'Görüntü aşırı parlak. Işıktan hafifçe çevirin.',
    'glare': 'Parlama var. Bileğini hafif eğip tekrar dene.',
    'covered': 'Kamera kapalı veya parmak önünde olabilir. Lensi kontrol edin.',
    'blurry': 'Görüntü bulanık. Biraz daha uzaklaştırıp bileği bir saniye sabit tutun.',
    'no_text': 'Yazı görünmedi. Kâğıdı yirmi beş santimetre uzaklıkta düz tutun.',
}

_PROFILE_GUIDANCE = {
    'cocuk': {
        'dark': 'Burası çok karanlık. Işığı açalım ya da aydınlık tarafa dön.',
        'overexposed': 'Işık çok parlak oldu. Bileğini biraz çevir.',
        'glare': 'Üzerinde parlama var. Bileğini biraz eğip tekrar dene.',
        'covered': 'Kameranın önü kapalı gibi. Parmağını kenara çekip tekrar dene.',
        'blurry': 'Görüntü biraz bulanık. Biraz uzaklaştırıp elini bir saniye sabit tut.',
        'no_text': 'Yazı göremedim. Kâğıdı bir karış uzakta düz tut.',
    },
    'yetiskin': GUIDANCE_HINTS,
    'yasli': {
        'dark': 'Ortam çok karanlık. Işığı açın ya da aydınlık bir tarafa dönüp tekrar deneyin.',
        'overexposed': 'Görüntü aşırı parlak. Işıktan hafifçe yana çevirip tekrar deneyin.',
        'glare': 'Üzerinde parlama var. Bileğinizi hafifçe yana eğip tekrar deneyin.',
        'covered': 'Kamera kapalı veya parmak önünde olabilir. Lensi kontrol edip tekrar deneyin.',
        'blurry': 'Görüntü biraz bulanık. Biraz daha uzaklaştırıp bileğinizi bir saniye sabit tutun.',
        'no_text': 'Yazı görünmedi. Kâğıdı yaklaşık bir karış uzaklıkta düz tutun.',
    },
    'uzman': {
        'dark': 'Çok karanlık. Işık aç.',
        'overexposed': 'Aşırı parlak. Çevir.',
        'glare': 'Parlama var. Bileği eğ.',
        'covered': 'Kamera kapalı.',
        'blurry': 'Bulanık. Uzaklaştır, sabit tut.',
        'no_text': 'Yazı yok.',
    },
}

LIGHT_MESSAGES = {
    'dark': 'Ortam karanlık.',
    'dim': 'Ortam loş.',
    'bright': 'Ortam aydınlık.',
}

_PROFILE_LIGHT_MESSAGES = {
    'cocuk': {
        'dark': 'Burası karanlık, ışık kapalı.',
        'dim': 'Burası biraz loş.',
        'bright': 'Burası aydınlık, ışık açık.',
    },
    'yetiskin': LIGHT_MESSAGES,
    'yasli': {
        'dark': 'Ortam karanlık, ışık kapalı görünüyor.',
        'dim': 'Ortam loş, okuma için ışık açmanız iyi olur.',
        'bright': 'Ortam aydınlık, ışık açık.',
    },
    'uzman': {
        'dark': 'Karanlık.',
        'dim': 'Loş.',
        'bright': 'Aydınlık.',
    },
}

_TR_FOLD_TABLE = str.maketrans('çğıöşüâîû', 'cgiosuaiu')

_MONTH_NAMES = {
    'ocak': 1, 'oca': 1, 'jan': 1, 'january': 1,
    'subat': 2, 'sub': 2, 'feb': 2, 'february': 2,
    'mart': 3, 'mar': 3, 'march': 3,
    'nisan': 4, 'nis': 4, 'apr': 4, 'april': 4,
    'mayis': 5, 'may': 5,
    'haziran': 6, 'haz': 6, 'jun': 6, 'june': 6,
    'temmuz': 7, 'tem': 7, 'jul': 7, 'july': 7,
    'agustos': 8, 'agu': 8, 'aug': 8, 'august': 8,
    'eylul': 9, 'eyl': 9, 'sep': 9, 'sept': 9, 'september': 9,
    'ekim': 10, 'eki': 10, 'oct': 10, 'october': 10,
    'kasim': 11, 'kas': 11, 'nov': 11, 'november': 11,
    'aralik': 12, 'ara': 12, 'dec': 12, 'december': 12,
}

_EXPIRY_MONTH_RE = (
    r'(?:ocak|oca|şubat|subat|şub|sub|mart|mar|nisan|nis|mayıs|mayis|may|'
    r'haziran|haz|temmuz|tem|ağustos|agustos|ağu|agu|eylül|eylul|eyl|'
    r'ekim|eki|kasım|kasim|kas|aralık|aralik|ara|'
    r'jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|jun(?:e)?|jul(?:y)?|'
    r'aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)'
)
_EXPIRY_RE = re.compile(
    r'(?:S\.?\s*K\.?\s*T\.?|T\.?\s*E\.?\s*T\.?\s*T\.?|S\.?\s*T\.?\s*T\.?|EXP(?:IRY)?|'
    r'SON\s+KULLANMA(?:\s+TAR[İI]H[İI])?|T[ÜUİIıi]{1,2}KET[İI]M\s+TAR[İI]H[İI])\s*[:;,.\-]?\s*'
    r'(\d{1,2}\s?[./\-]\s?\d{1,2}\s?[./\-]\s?(?:\d{4}|\d{2})(?!\d)|\d{1,2}[./\-](?:\d{4}|\d{2})(?![ \t]?[./\-][ \t]?\d)|'
    r'\d{4}[./\-]\d{1,2}(?:[./\-]\d{1,2})?|'
    r'(?:\d{1,2}\s+)?' + _EXPIRY_MONTH_RE + r'\s+(?:\d{4}|\d{2}))',
    re.IGNORECASE,
)
# `(?!\d)` stops the thousands-grouped alternative from truncating unseparated amounts
# ("TOPLAM: 1000 TL" used to yield "100 TL"); the dual reader relies on exact OCR amounts.
_TOTAL_PRICE_RE = re.compile(
    r'(?:GENEL\s+TOPLAM|TOPLAM|TUTAR|ÖDENECEK|F[İI]YAT)\s*[:;,.\-]?\s*'
    r'(?:₺|TL)?\s*(\d{1,3}(?:[.,]\d{3})*(?:[.,]\d{1,2})?(?!\d)|\d+(?:[.,]\d{1,2})?)\s*(?:₺|TL)?',
    re.IGNORECASE,
)
_PER_UNIT_RE = re.compile(r'^\s*(?:₺|TL)?\s*/\s*(?:kg|g|gr|lt|l|ml|adet|ad|paket|m)\b', re.IGNORECASE)


def _labelled_price(text):
    """Etiketli fiyatı seç: birim fiyat ("Birim fiyat ... TL/kg") asla fiyat sayılmaz.

    Öncelik: genel toplam > toplam/ödenecek/tutar > fiyat. Ölçüm (scripts/tests/
    benchmark_dual_reader.py) eski "ilk eşleşme" kuralının raf etiketinde birim fiyatı
    söylediğini ve yanlış model okumasını "doğruladığını" gösterdi.
    """
    best = None
    for match in _TOTAL_PRICE_RE.finditer(text or ''):
        label = match.group(0)[:16].lower().replace('ı', 'i').replace('i̇', 'i')
        before = (text[max(0, match.start() - 8):match.start()]).lower().replace('ı', 'i').replace('i̇', 'i')
        if 'birim' in before or _PER_UNIT_RE.match(text[match.end():match.end() + 8]):
            continue
        rank = 0 if label.startswith('genel') else 1 if label.startswith(('toplam', 'ödenecek', 'odenecek', 'tutar')) else 2
        if best is None or rank < best[0]:
            best = (rank, match.group(1).strip())
    return best[1] if best else None


def _first_currency_amount(text):
    """İlk TL tutarı; birim fiyat satırı ("Birim fiyat ...") ve "TL/kg" gibi tutarlar atlanır."""
    for match in _CURRENCY_RE.finditer(text or ''):
        start = text.rfind('\n', 0, match.start()) + 1
        end = text.find('\n', match.end())
        line = text[start:end if end != -1 else len(text)].lower().replace('ı', 'i').replace('i̇', 'i')
        if 'birim' in line or _PER_UNIT_RE.match(text[match.end():match.end() + 8]):
            continue
        amount = (match.group(2) or match.group(3) or '').strip()
        if amount:
            return amount
    return None


_CURRENCY_RE = re.compile(
    r'(?:(₺|TL)\s*(\d{1,3}(?:[.,]\d{3})*(?:[.,]\d{1,2})?(?!\d)|\d+(?:[.,]\d{1,2})?)|'
    r'(\d{1,3}(?:[.,]\d{3})*(?:[.,]\d{1,2})?(?!\d)|\d+(?:[.,]\d{1,2})?)\s*(₺|TL(?![A-Za-zÇĞİÖŞÜçğıöşü])))',
    re.IGNORECASE,
)
_BANKNOTE_RE = re.compile(
    r'\b(5|10|20|50|100|200)\s*(?:TÜRK\s+L[İI]RASI|TURK\s+LIRASI|L[İI]RA)\b',
    re.IGNORECASE,
)
_PHONE_RE = re.compile(
    r'(?<!\d)(?:\+?90[\s\-]?)?(?:0?\s?[2-58]\d{2}[\s\-]?\d{3}[\s\-]?\d{2}[\s\-]?\d{2}|444[\s\-]?\d[\s\-]?\d{3})(?!\d)'
)
_DOSAGE_STRENGTH_RE = re.compile(
    r'\b(\d+(?:[.,]\d+)?\s*(?:mg|mcg|µg|g|ml|iu|ünite)(?:\s*/\s*\d*\s*(?:ml|g|tablet|kapsül))?)\b',
    re.IGNORECASE,
)
_DOSAGE_USAGE_RE = re.compile(
    r'\b(günde\s+(?:\d+|bir|iki|üç|dört)\s*(?:kez|defa|kere|tablet|kapsül|ölçek)?|'
    r'sabah\s+(?:ve\s+)?akşam|aç\s+karnına|tok\s+karnına|'
    r'\d+\s*saatte\s+bir|\d+\s*(?:tablet|kapsül|damla|ölçek))\b',
    re.IGNORECASE,
)
_TRANSIT_NUMBER_RE = re.compile(
    r'\b((?:kapı|peron|kat|daire|blok|hat|otobüs|durak|oda|salon|no)\s*[:.#\-]?\s*'
    r'(?:-?\d{1,4}[A-Za-z]{0,2}(?:/[A-Za-z0-9]{1,3})?|[A-Za-z]\b)|'
    r'[A-Z]\s+blok|'
    r'(?:M|T|F)\d{1,2}[A-Z]?|'
    r'E-\d{1,2}[A-Z]?|'
    r'\d{1,3}[A-Z]{1,2})\b',
    re.IGNORECASE,
)

_ALLERGEN_PATTERNS = (
    ('gluten', re.compile(r'\b(gluten|buğday|arpa|çavdar|yulaf)\b', re.IGNORECASE)),
    ('süt', re.compile(r'\b(süt|laktoz|peynir\s+altı|kazein|yoğurt|tereyağı)\b', re.IGNORECASE)),
    ('yer fıstığı', re.compile(r'\b(yer\s*fıstığı|yer\s*fistigi)\b', re.IGNORECASE)),
    ('fıstık', re.compile(r'\b(fıstık|antep\s+fıstığı|fistik)\b', re.IGNORECASE)),
    ('fındık', re.compile(r'\b(fındık|findik|badem|ceviz|kaju)\b', re.IGNORECASE)),
    ('yumurta', re.compile(r'\b(yumurta)\b', re.IGNORECASE)),
    ('soya', re.compile(r'\b(soya|lesitin)\b', re.IGNORECASE)),
    ('susam', re.compile(r'\b(susam|tahin)\b', re.IGNORECASE)),
    ('balık', re.compile(r'\b(balık|balik|kabuklu|karides|midye)\b', re.IGNORECASE)),
    ('şeker', re.compile(r'\b(şeker|seker|glikoz|fruktoz|sakkaroz)\b', re.IGNORECASE)),
)


def _tr_lower(text):
    return (text or '').replace('İ', 'i').replace('I', 'ı').lower().replace('\u0307', '')


def _tr_norm(text):
    return _tr_lower(text).translate(_TR_FOLD_TABLE)


class EngineError(Exception):
    pass


class NoTextError(ValueError):
    """Raised when OCR finds no readable text, carrying an actionable diagnosis."""
    def __init__(self, diagnosis='no_text', hint=None, telemetry=None):
        super().__init__('no_text')
        self.diagnosis = diagnosis if diagnosis in GUIDANCE_HINTS else 'no_text'
        self.hint = hint or GUIDANCE_HINTS[self.diagnosis]
        self.telemetry = dict(telemetry) if isinstance(telemetry, dict) else {}


class _BoundedLru:
    """Thread-safe small in-memory LRU cache (never persisted to disk)."""
    def __init__(self, maxsize=64):
        self._maxsize = max(1, int(maxsize))
        self._lock = threading.Lock()
        self._data = OrderedDict()

    def get(self, key):
        with self._lock:
            value = self._data.get(key)
            if value is not None:
                self._data.move_to_end(key)
            return value

    def put(self, key, value):
        with self._lock:
            self._data[key] = value
            self._data.move_to_end(key)
            while len(self._data) > self._maxsize:
                self._data.popitem(last=False)


class _SlotReleasingStream:
    """WSGI closeable iterable guaranteeing slot release even if never iterated."""
    def __init__(self, iterator, release_fn):
        self._iterator = iter(iterator)
        self._release_fn = release_fn
        self._lock = threading.Lock()
        self._released = False

    def _release(self):
        with self._lock:
            if not self._released:
                self._released = True
                self._release_fn()

    def __iter__(self):
        return self

    def __next__(self):
        try:
            return next(self._iterator)
        except BaseException:
            self._release()
            raise

    def close(self):
        try:
            close_fn = getattr(self._iterator, 'close', None)
            if close_fn is not None:
                close_fn()
        finally:
            self._release()

    def __del__(self):
        self._release()


def parse_profile(raw_value):
    norm = _tr_norm(str(raw_value or '').strip())
    return _PROFILE_ALIASES.get(norm, 'yetiskin')


def guidance_hint(code, profile='yetiskin'):
    prof = parse_profile(profile)
    table = _PROFILE_GUIDANCE.get(prof, GUIDANCE_HINTS)
    return table.get(code, table['no_text'])


def parse_speech_rate(raw_value, profile='yetiskin'):
    default_rate = PROFILES[parse_profile(profile)]['speech_rate']
    if raw_value is None or str(raw_value).strip() == '':
        return default_rate
    try:
        rate = int(str(raw_value).strip())
    except ValueError:
        return default_rate
    return max(MIN_SPEECH_RATE, min(MAX_SPEECH_RATE, rate))


def parse_read_mode(raw_value):
    val = str(raw_value or '').strip().lower()
    return val if val in ('full', 'smart', 'summary', 'qa') else 'full'


def _audio_gain():
    raw = os.environ.get('REHBER_AUDIO_GAIN', '0.85')
    try:
        val = float(raw)
    except ValueError:
        return '0.85'
    val = max(0.1, min(2.0, val))
    return f'{val:.2f}'


def _fast_thumbnail(image, max_w=160, max_h=120):
    """Box-reduce in C before bilinear resize (~3.5x faster than direct resize on 7.7 MP)."""
    w, h = image.size
    if w <= 0 or h <= 0:
        return image
    fx = max(1, w // max_w)
    fy = max(1, h // max_h)
    factor = min(fx, fy)
    thumb = image.reduce(factor) if factor > 1 else image
    if thumb.width > max_w or thumb.height > max_h:
        thumb = thumb.resize(
            (min(max_w, thumb.width), min(max_h, thumb.height)),
            Image.Resampling.BILINEAR,
        )
    return thumb


def _room_light_state(mean_luma):
    if mean_luma < 35.0:
        return 'dark'
    if mean_luma < 95.0:
        return 'dim'
    if mean_luma > 242.0:
        return 'overexposed'
    return 'bright'


def diagnose_image(image, profile='yetiskin'):
    """Fast (<10 ms) Pillow C-level luminance, blur, glare & covered-lens pre-flight analyzer."""
    prof = parse_profile(profile)
    if image.width <= 0 or image.height <= 0:
        return {
            'code': 'dark',
            'mean_luma': 0.0,
            'luma': 0.0,
            'std_luma': 0.0,
            'sharpness': 0.0,
            'glare_ratio': 0.0,
            'glare_detected': False,
            'torch_recommended': True,
            'low_light_candidate': False,
            'room_light_state': 'dark',
            'camera_covered_suspected': True,
            'profile': prof,
            'hint': guidance_hint('dark', prof),
        }

    small = _fast_thumbnail(image, 160, 120)
    gray = small.convert('L')
    stat = ImageStat.Stat(gray)
    mean_luma = float(stat.mean[0])
    std_luma = float(stat.stddev[0])

    hist = gray.histogram()
    total = max(1, gray.width * gray.height)
    glare_ratio = sum(hist[246:]) / float(total)

    edges = gray.filter(ImageFilter.FIND_EDGES)
    w, h = gray.size
    if w > 2 and h > 2:
        sharpness = float(ImageStat.Stat(edges.crop((1, 1, w - 1, h - 1))).mean[0])
    else:
        sharpness = float(ImageStat.Stat(edges).mean[0])

    # Inspect tiny RGB average to detect finger-over-lens warm-red uniform occlusion.
    rgb = small.convert('RGB')
    rgb_mean = ImageStat.Stat(rgb).mean
    mean_r, mean_g, mean_b = float(rgb_mean[0]), float(rgb_mean[1]), float(rgb_mean[2])

    room_state = _room_light_state(mean_luma)
    torch_recommended = mean_luma < 55.0
    low_light_candidate = 18.0 <= mean_luma < 90.0
    glare_detected = (
        mean_luma > 242.0
        or (glare_ratio >= 0.08 and mean_luma < 215.0)
        or (glare_ratio >= 0.25 and sharpness < 18.0)
    )
    camera_covered = (
        18.0 <= mean_luma < 150.0
        and sharpness < 4.5
        and std_luma < 14.0
        and mean_r > mean_g * 1.45
        and mean_r > mean_b * 1.60
    )
    camera_covered_suspected = camera_covered or (mean_luma < 10.0 and std_luma < 2.0)

    if mean_luma < 32.0:
        code = 'dark'
    elif mean_luma > 242.0:
        code = 'overexposed'
    elif camera_covered:
        code = 'covered'
    elif glare_detected and sharpness < 24.0:
        code = 'glare'
    elif sharpness < 4.5:
        code = 'blurry'
    else:
        code = 'ok'

    rounded_luma = round(mean_luma, 1)
    return {
        'code': code,
        'mean_luma': rounded_luma,
        'luma': rounded_luma,
        'std_luma': round(std_luma, 1),
        'sharpness': round(sharpness, 1),
        'glare_ratio': round(glare_ratio, 3),
        'glare_detected': bool(glare_detected),
        'torch_recommended': bool(torch_recommended),
        'low_light_candidate': bool(low_light_candidate),
        'room_light_state': room_state,
        'camera_covered_suspected': bool(camera_covered_suspected),
        'profile': prof,
        'hint': guidance_hint(code, prof),
    }


def should_fast_reject(image, diag):
    """Skip expensive OCR on pitch-black, blown-out, finger-covered, or empty-blur frames."""
    if min(image.width, image.height) < 32:
        return False
    if diag['mean_luma'] < 18.0 or diag['mean_luma'] > 250.0:
        return True
    if diag['code'] == 'covered':
        return True
    if diag['code'] == 'blurry' and diag['sharpness'] < 1.8 and diag.get('std_luma', 99.0) < 6.0:
        return True
    if diag['code'] == 'glare' and diag.get('glare_ratio', 0.0) >= 0.45 and diag['sharpness'] < 6.0:
        return True
    return False


def classify_light(image, profile='yetiskin'):
    """Classify ambient light level (<5 ms) for quick light detection."""
    prof = parse_profile(profile)
    small = _fast_thumbnail(image, 120, 90).convert('L')
    stat = ImageStat.Stat(small)
    luma = round(float(stat.mean[0]), 1)
    hist = small.histogram()
    total = max(1, small.width * small.height)
    glare_ratio = sum(hist[246:]) / float(total)
    room_state = _room_light_state(luma)
    if luma < 35.0:
        level = 'dark'
    elif luma < 95.0:
        level = 'dim'
    else:
        level = 'bright'
    messages = _PROFILE_LIGHT_MESSAGES.get(prof, LIGHT_MESSAGES)
    return {
        'level': level,
        'room_light_state': room_state,
        'mean_luma': luma,
        'luma': luma,
        'torch_recommended': luma < 55.0,
        'glare_detected': luma > 242.0 or (glare_ratio >= 0.08 and luma < 215.0),
        'profile': prof,
        'message': messages[level],
    }


def _rgb_to_turkish_color(r, g, b):
    h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
    if v < 0.16:
        return 'siyah'
    if s < 0.14 or (v > 0.88 and s < 0.12):
        if v > 0.82:
            return 'beyaz'
        if v < 0.42:
            return 'koyu gri'
        if v > 0.66:
            return 'açık gri'
        return 'gri'
    deg = h * 360.0
    if 15.0 <= deg < 48.0 and v < 0.56 and s > 0.22:
        return 'kahverengi'
    if 22.0 <= deg < 56.0 and v >= 0.66 and s < 0.42:
        return 'bej'
    if deg < 14.0 or deg >= 345.0:
        if v < 0.48:
            return 'bordo'
        if s < 0.45 and v > 0.72:
            return 'pembe'
        return 'kırmızı'
    if deg < 40.0:
        return 'turuncu'
    if deg < 68.0:
        return 'sarı'
    if deg < 165.0:
        if v < 0.45:
            return 'koyu yeşil'
        if v > 0.78 and s < 0.65:
            return 'açık yeşil'
        return 'yeşil'
    if deg < 198.0:
        return 'turkuaz'
    if deg < 252.0:
        if v < 0.42:
            return 'lacivert'
        if v > 0.76 and s < 0.58:
            return 'açık mavi'
        return 'mavi'
    if deg < 296.0:
        return 'mor'
    return 'pembe' if v > 0.62 else 'mor'


def classify_color(image, profile='yetiskin'):
    """Fast (<6 ms) center-region Turkish color classifier with warm-bulb cast awareness."""
    prof = parse_profile(profile)
    w, h = image.size
    if w <= 0 or h <= 0:
        return {
            'primary': 'bilinmiyor', 'secondary': None, 'patterned': False,
            'confidence': 0.0, 'mean_luma': 0.0, 'luma': 0.0,
            'room_light_state': 'dark', 'torch_recommended': True,
            'warm_light_cast': False, 'warm_light_compensated': False,
            'profile': prof, 'message': 'Renk algılanamadı.',
        }

    # O(1) 32x32 nearest-neighbor ambient sample (~0.04 ms even on 7.7 MP) for warm bulb cast.
    ambient = image.resize((min(32, w), min(32, h)), Image.Resampling.NEAREST).convert('RGB')
    ar, ag, ab = [float(x) for x in ImageStat.Stat(ambient).mean]
    _, ambient_sat, ambient_val = colorsys.rgb_to_hsv(ar / 255.0, ag / 255.0, ab / 255.0)
    ambient_luma = (77.0 * ar + 150.0 * ag + 29.0 * ab) / 256.0
    rb_ratio = ar / max(1.0, ab)
    warm_light_cast = (
        ar > ag > ab
        and rb_ratio >= 1.28
        and ambient_sat < 0.42
        and ambient_val >= 0.14
    )

    x0, x1 = int(w * 0.28), max(int(w * 0.72), int(w * 0.28) + 1)
    y0, y1 = int(h * 0.28), max(int(h * 0.72), int(h * 0.28) + 1)
    crop = image.resize(
        (min(48, x1 - x0), min(48, y1 - y0)),
        Image.Resampling.BILINEAR,
        box=(x0, y0, x1, y1),
    ).convert('RGB')

    # Apply mild clamped gray-world white-balance compensation when warm neutral ambient light
    # is clearly tinting the frame (prevents warm bulb turning white->beige or navy->black).
    cr, cg, cb = [float(x) for x in ImageStat.Stat(crop).mean]
    _, center_sat, _ = colorsys.rgb_to_hsv(cr / 255.0, cg / 255.0, cb / 255.0)
    warm_light_compensated = False
    gr = gg = gb = 1.0
    if warm_light_cast and (rb_ratio >= 1.38 and ambient_sat < 0.38 or abs(center_sat - ambient_sat) >= 0.08):
        avg = (ar + ag + ab) / 3.0
        gr = max(0.82, min(1.20, avg / max(1.0, ar)))
        gg = max(0.90, min(1.12, avg / max(1.0, ag)))
        gb = max(0.85, min(1.34, avg / max(1.0, ab)))
        warm_light_compensated = True

    raw = crop.tobytes()
    counts = {}
    total = len(raw) // 3
    if total == 0:
        return {
            'primary': 'bilinmiyor', 'secondary': None, 'patterned': False,
            'confidence': 0.0, 'mean_luma': 0.0, 'luma': 0.0,
            'room_light_state': 'dark', 'torch_recommended': True,
            'warm_light_cast': False, 'warm_light_compensated': False,
            'profile': prof, 'message': 'Renk algılanamadı.',
        }

    luma_sum = 0
    for i in range(0, len(raw), 3):
        r, g, b = raw[i], raw[i + 1], raw[i + 2]
        luma_sum += (77 * r + 150 * g + 29 * b) >> 8
        if warm_light_compensated:
            r = min(255, int(r * gr))
            g = min(255, int(g * gg))
            b = min(255, int(b * gb))
        name = _rgb_to_turkish_color(r, g, b)
        counts[name] = counts.get(name, 0) + 1

    mean_luma = luma_sum / float(total)
    ranked = sorted(counts.items(), key=lambda kv: kv[1], reverse=True)
    primary, primary_n = ranked[0]
    confidence = round(primary_n / float(total), 2)
    secondary = ranked[1][0] if len(ranked) > 1 and (ranked[1][1] / float(total)) >= 0.20 else None
    patterned = confidence < 0.58 and secondary is not None

    cap_primary = primary[0].upper() + primary[1:]
    if patterned:
        if prof == 'uzman':
            message = f'Desenli: {primary}, {secondary}.'
        else:
            message = f'Çok renkli veya desenli. Baskın renkler: {primary} ve {secondary}.'
    else:
        message = f'{cap_primary}.'

    if mean_luma < 30.0 and primary != 'siyah':
        prefix = 'Karanlık, renk belirsiz. ' if prof == 'uzman' else 'Ortam karanlık, renk belirsiz olabilir. '
        message = prefix + message
    elif mean_luma < 22.0 and primary == 'siyah':
        message = 'Siyah veya çok karanlık.' if prof == 'uzman' else 'Siyah veya ortam çok karanlık.'
    elif warm_light_cast and prof != 'uzman':
        message += ' Sarı ışık altında ton hafif kayabilir.'

    rounded_luma = round(mean_luma, 1)
    return {
        'primary': primary,
        'secondary': secondary,
        'patterned': patterned,
        'confidence': confidence,
        'mean_luma': rounded_luma,
        'luma': rounded_luma,
        'room_light_state': _room_light_state(ambient_luma),
        'torch_recommended': mean_luma < 45.0,
        'warm_light_cast': bool(warm_light_cast),
        'warm_light_compensated': bool(warm_light_compensated),
        'profile': prof,
        'message': message,
    }


def parse_expiry_date(date_text):
    """Parse common Turkish/EU/ISO SKT/TETT date strings into datetime.date (or None)."""
    s = (date_text or '').strip()
    if not s:
        return None
    # Numeric formats: DD.MM.YYYY, DD.MM.YY, MM.YYYY, MM.YY, YYYY.MM.DD, YYYY.MM
    m_num = re.fullmatch(r'(\d{1,4})[./\-](\d{1,4})(?:[./\-](\d{2,4}))?', s)
    if m_num:
        p1, p2, p3 = m_num.group(1), m_num.group(2), m_num.group(3)
        try:
            if p3 is None:
                a, b = int(p1), int(p2)
                if len(p1) == 4:
                    year, month = a, b
                else:
                    month = a
                    year = (2000 + b) if len(p2) == 2 else b
                if 1990 <= year <= 2100 and 1 <= month <= 12:
                    return datetime.date(year, month, calendar.monthrange(year, month)[1])
                return None
            if len(p1) == 4:
                year, month, day = int(p1), int(p2), int(p3)
            else:
                day, month = int(p1), int(p2)
                year = (2000 + int(p3)) if len(p3) == 2 else int(p3)
            if 1990 <= year <= 2100 and 1 <= month <= 12:
                max_day = calendar.monthrange(year, month)[1]
                if 1 <= day <= max_day:
                    return datetime.date(year, month, day)
        except ValueError:
            return None
        return None

    # Named month format: "[DD] <MonthName> YYYY"
    m_named = re.fullmatch(r'(?:(\d{1,2})\s+)?([A-Za-zÇĞİÖŞÜçğıöşü]{3,10})\s+(\d{2,4})', s)
    if m_named:
        day_s, month_s, year_s = m_named.group(1), m_named.group(2), m_named.group(3)
        month = _MONTH_NAMES.get(_tr_norm(month_s))
        if not month:
            return None
        year = (2000 + int(year_s)) if len(year_s) == 2 else int(year_s)
        if not (1990 <= year <= 2100):
            return None
        max_day = calendar.monthrange(year, month)[1]
        day = int(day_s) if day_s else max_day
        if 1 <= day <= max_day:
            return datetime.date(year, month, day)
    return None


def _extract_product_headline(raw_text):
    for raw_line in (raw_text or '').replace('\r\n', '\n').replace('\r', '\n').split('\n'):
        cleaned = ' '.join(raw_line.split()).strip(' .,:;-')
        if len(cleaned) < 2:
            continue
        low = _tr_norm(cleaned)
        if low.startswith(('skt', 'tett', 'stt', 'exp', 'son kullanma', 'toplam', 'genel toplam', 'tel', 'tarih')):
            continue
        if re.fullmatch(r'[\d\s.,:/\-₺]+', cleaned):
            continue
        return cleaned[:80]
    return ''


def extract_smart_highlights(raw_text, today=None):
    """Extract high-priority blind-user fields: SKT (+expiry check), price, dosage, allergens, numbers, phone."""
    text = raw_text or ''
    ref_day = today if isinstance(today, datetime.date) else datetime.date.today()
    highlights = {}

    expiry = _EXPIRY_RE.search(text)
    if expiry:
        exp_str = ' '.join(expiry.group(1).split()).strip()
        highlights['expiry'] = exp_str
        parsed_date = parse_expiry_date(exp_str)
        if parsed_date is not None:
            days_left = (parsed_date - ref_day).days
            highlights['expiry_iso'] = parsed_date.isoformat()
            highlights['expiry_days_remaining'] = days_left
            if days_left < 0:
                highlights['expiry_status'] = 'expired'
                highlights['expired'] = True
                highlights['expiring_soon'] = False
            elif days_left <= 30:
                highlights['expiry_status'] = 'expiring_soon'
                highlights['expired'] = False
                highlights['expiring_soon'] = True
            else:
                highlights['expiry_status'] = 'valid'
                highlights['expired'] = False
                highlights['expiring_soon'] = False
        else:
            highlights['expiry_status'] = 'unknown'
            highlights['expired'] = False
            highlights['expiring_soon'] = False

    total = _labelled_price(text)
    if total:
        highlights['price'] = total + ' TL'
    else:
        cur = _first_currency_amount(text)
        if cur:
            highlights['price'] = cur + ' TL'
        else:
            note = _BANKNOTE_RE.search(text)
            if note:
                highlights['price'] = note.group(1).strip() + ' TL'

    phone = _PHONE_RE.search(text)
    if phone:
        highlights['phone'] = ' '.join(phone.group(0).split())

    dosage_parts = []
    for match in _DOSAGE_STRENGTH_RE.finditer(text):
        part = ' '.join(match.group(1).split())
        if part not in dosage_parts:
            dosage_parts.append(part)
        if len(dosage_parts) >= 2:
            break
    for match in _DOSAGE_USAGE_RE.finditer(text):
        part = ' '.join(match.group(1).split())
        if part.lower() not in [p.lower() for p in dosage_parts]:
            dosage_parts.append(part)
        if len(dosage_parts) >= 4:
            break
    if dosage_parts:
        highlights['dosage'] = ', '.join(dosage_parts)

    allergens = []
    for label, pattern in _ALLERGEN_PATTERNS:
        for match in pattern.finditer(text):
            tail = text[match.end():match.end() + 32]
            if re.match(r'[\s,;:\-]*(?:içermez|icermez|yoktur|bulunmaz|bulunmamaktadır|bulunmamaktadir)\b', tail, re.IGNORECASE):
                continue
            allergens.append(label)
            break
    if allergens:
        highlights['allergens'] = allergens

    for match in _TRANSIT_NUMBER_RE.finditer(text):
        token = ' '.join(match.group(1).split())
        norm_tok = _tr_norm(token)
        # Skip common unit suffixes (e.g. "500MG", "1L", "10ML", "20TL", "16GB")
        if re.fullmatch(r'\d+\s*(?:mg|ml|tl|kg|gr|g|l|cm|mm|cl|cc|iu|hz|kw|gb|mb)', norm_tok):
            continue
        highlights['number'] = token
        break

    product = _extract_product_headline(text)
    if product:
        highlights['product'] = product

    return highlights


def _format_expiry_phrase(hi, profile='yetiskin'):
    exp = hi.get('expiry', '')
    if not exp:
        return ''
    status = hi.get('expiry_status', 'unknown')
    days = hi.get('expiry_days_remaining')
    prof = parse_profile(profile)
    if status == 'expired':
        if prof == 'cocuk':
            return f'Dikkat! Bunun tarihi geçmiş: {exp}. Kullanma ve bir büyüğüne sor.'
        if prof == 'yasli':
            return f'Dikkat, önemli uyarı! Son kullanma tarihi geçmiş: {exp}. Lütfen kullanmayın.'
        if prof == 'uzman':
            return f'Tarihi geçmiş: {exp}.'
        return f'Dikkat! Son kullanma tarihi geçmiş: {exp}. Kullanmayın.'
    if status == 'expiring_soon':
        day_note = f' ({days} gün kaldı)' if isinstance(days, int) and days >= 0 else ''
        if prof == 'uzman':
            return f'SKT yaklaşıyor: {exp}{day_note}.'
        if prof == 'cocuk':
            return f'Dikkat, son kullanma tarihi yaklaşıyor: {exp}{day_note}.'
        return f'Dikkat! Son kullanma tarihi yaklaşıyor: {exp}{day_note}.'
    if prof == 'uzman':
        return f'SKT {exp}.'
    return f'Son kullanma tarihi {exp}.'


def format_speech_text(raw_text, max_chars=800, mode='full', profile='yetiskin', today=None):
    """Preserve natural pauses at line/paragraph breaks and optionally lead with smart highlights."""
    prof = parse_profile(profile)
    prof_max = PROFILES[prof]['max_chars']
    effective_max = min(max_chars, prof_max) if max_chars == 800 else max_chars

    lines = []
    for raw_line in (raw_text or '').replace('\r\n', '\n').replace('\r', '\n').split('\n'):
        cleaned = ' '.join(raw_line.split())
        if not cleaned:
            continue
        if cleaned[-1] not in '.!?:;,':
            cleaned += '.'
        lines.append(cleaned)
    full_text = ' '.join(lines).strip()
    if not full_text:
        return ''

    norm_mode = (mode or 'full').strip().lower()
    if norm_mode in ('smart', 'summary'):
        hi = extract_smart_highlights(raw_text, today=today)
        lead_parts = []
        if 'expiry' in hi:
            lead_parts.append(_format_expiry_phrase(hi, profile=prof))
        if 'price' in hi:
            lead_parts.append(f"Tutar {hi['price']}." if prof != 'uzman' else f"{hi['price']}.")
        if 'dosage' in hi and norm_mode == 'summary':
            lead_parts.append(f"Doz {hi['dosage']}." if prof != 'uzman' else f"{hi['dosage']}.")
        if 'phone' in hi:
            lead_parts.append(f"Telefon {hi['phone']}." if prof != 'uzman' else f"Tel {hi['phone']}.")
        if norm_mode == 'summary':
            headline = lines[0][:80].rstrip(',;:')
            if headline and headline[-1] not in '.!?':
                headline += '.'
            parts = []
            if hi.get('expired'):
                parts.append(_format_expiry_phrase(hi, profile=prof))
                lead_parts = [p for p in lead_parts if p != parts[0]]
            if headline:
                parts.append(headline)
            parts.extend(lead_parts)
            if not lead_parts and len(lines) > 1:
                parts.append(lines[1][:100])
            text = ' '.join(parts).strip()
            effective_max = min(effective_max, 260)
        else:
            if lead_parts:
                if hi.get('expired'):
                    prefix = ' '.join(lead_parts) + ' '
                elif prof == 'uzman':
                    prefix = ' '.join(lead_parts) + ' '
                else:
                    prefix = 'Önemli bilgiler: ' + ' '.join(lead_parts) + ' '
            else:
                prefix = ''
            text = (prefix + full_text).strip()
    else:
        text = full_text

    if len(text) > effective_max:
        cut = text[:effective_max].rsplit(' ', 1)[0].rstrip(',;:')
        if cut and cut[-1] not in '.!?':
            cut += '.'
        cont = ' Devamı var.' if prof == 'uzman' else ' Metnin devamı var. Sayfanın alt kısmını okutun.'
        text = cut + cont
    return text


_INTENT_RULES = (
    ('light', re.compile(r'\b(?:isik\w*|lamba\w*|karanlik\w*|aydinlik\w*|flas\w*)\b')),
    ('color', re.compile(r'\b(?:renk\w*|rengi\w*|desen\w*)\b')),
    ('expiry', re.compile(
        r'\b(?:skt|tett|stt|son\s+kullanma\w*|tuketim\s+tarih\w*|'
        r'tarihi\s+gec\w*|gecmis\s+mi|bozuk\s+mu|ne\s+zamana\s+kadar|tarihi\s+ne\w*)\b'
    )),
    ('dosage', re.compile(
        r'\b(?:doz\w*|miligram\w*|mg|nasil\s+kullan\w*|gunde\s+kac|'
        r'ac\s+karn\w*|tok\s+karn\w*|ac\s+mi\s+tok\s+mu|kac\s+tablet|olcek\w*|kullanim\w*)\b'
    )),
    ('allergen', re.compile(
        r'\b(?:alerjen\w*|alerji\w*|gluten\w*|laktoz\w*|sut\s+(?:var|icer\w*)|'
        r'fistik\w*|findik\w*|yumurta\w*|soya\w*|susam\w*|seker\w*|'
        r'icindekiler|icinde\s+ne|uyari\w*)\b'
    )),
    ('price', re.compile(
        r'\b(?:fiyat\w*|kac\s+lira\w*|kac\s+tl|tutar\w*|toplam\w*|'
        r'ne\s+kadar|kac\s+para\w*|ucret\w*|banknot\w*|para|parasi|parayi|paralar\w*)\b'
    )),
    ('phone', re.compile(r'\b(?:telefon\w*|tel|arayacagim|cagri\s+merkezi\w*)\b')),
    ('number', re.compile(
        r'\b(?:otobus\w*|hat|hatti|hattin|kapi\w*|peron\w*|'
        r'kat|kati|katta|kacinci\s+kat\w*|daire\w*|durak\w*|tabela\w*|kac\s+numara\w*|numara\w*)\b'
    )),
    ('summary', re.compile(
        r'\b(?:ozet\w*|kisaca|bu\s+ne(?:\s+ilaci)?|hangi\s+ilac\w*|ne\s+ilaci|'
        r'urun\s+adi\w*|marka\w*|ne\s+yaziyor\w*)\b'
    )),
)


def classify_question_intent(question='', read_mode='full'):
    """Map Turkish user question to one of the 10 canonical intents (<0.1 ms)."""
    norm = _tr_norm(question).strip()
    if not norm:
        if read_mode == 'summary':
            return 'summary'
        return 'full'

    for intent, pattern in _INTENT_RULES:
        if pattern.search(norm):
            return intent
    return 'summary' if read_mode == 'summary' else 'full'


def answer_question(raw_text, question='', read_mode='full', profile='yetiskin', today=None):
    """Extract the direct question-first answer adapted for age profile, plus full structured metadata."""
    prof = parse_profile(profile)
    intent = classify_question_intent(question, read_mode=read_mode)
    hi = extract_smart_highlights(raw_text, today=today)
    full_speech = format_speech_text(
        raw_text,
        mode='smart' if read_mode == 'qa' else read_mode,
        profile=prof,
        today=today,
    )
    expired = bool(hi.get('expired', False))
    expiring_soon = bool(hi.get('expiring_soon', False))
    product = hi.get('product', '')

    def _with_product_fallback(not_found_msg):
        if product:
            if prof == 'uzman':
                return f'{not_found_msg} Görünen: {product}.'
            return f'{not_found_msg} Kutuda görünen: {product}.'
        return not_found_msg

    if intent == 'expiry':
        if 'expiry' in hi:
            answer = _format_expiry_phrase(hi, profile=prof)
            if hi.get('expiry_status') == 'valid' and prof == 'yasli':
                answer += ' Kullanım süresi uygun görünüyor.'
            elif hi.get('expiry_status') == 'valid' and prof == 'cocuk':
                answer += ' Tarihi henüz geçmemiş.'
        else:
            answer = _with_product_fallback('Son kullanma tarihi görünmedi.')
    elif intent == 'dosage':
        parts = []
        if expired:
            parts.append(_format_expiry_phrase(hi, profile=prof))
        if 'dosage' in hi:
            if prof == 'uzman':
                parts.append(f"{hi['dosage']}.")
            elif prof == 'yasli':
                lead = f'{product} için ' if product else ''
                parts.append(f"{lead}doz ve kullanım bilgisi: {hi['dosage']}.")
            else:
                lead = f'{product}: ' if product else ''
                parts.append(f"{lead}{hi['dosage']}.")
            answer = ' '.join(parts)
        else:
            parts.append(_with_product_fallback('Doz veya kullanım bilgisi görünmedi.'))
            answer = ' '.join(parts)
    elif intent == 'price':
        if 'price' in hi:
            if prof == 'uzman':
                answer = f"{hi['price']}."
            elif prof == 'cocuk':
                answer = f"Fiyatı {hi['price']}."
            elif prof == 'yasli':
                answer = f"Toplam tutar {hi['price']}."
            else:
                answer = f"Tutar {hi['price']}."
        else:
            answer = _with_product_fallback('Fiyat veya tutar görünmedi.')
    elif intent == 'allergen':
        q_norm = _tr_norm(question)
        found = hi.get('allergens', [])
        queried = [label for label, _ in _ALLERGEN_PATTERNS if _tr_norm(label) in q_norm]
        if queried:
            present = [a for a in queried if a in found]
            if present:
                joined = ', '.join(present)
                answer = (
                    f'Dikkat! {joined} içeriyor.'
                    if prof == 'uzman'
                    else f'Dikkat! Metinde {joined} geçiyor.'
                )
            else:
                joined = ', '.join(queried)
                answer = (
                    f'{joined} görülmedi. Etiketi tam okutun.'
                    if prof == 'uzman'
                    else f'Metinde {joined} görülmedi. Emin olmak için içindekiler kısmını yakından okutun.'
                )
        elif found:
            joined = ', '.join(found)
            answer = (
                f'Alerjenler: {joined}.'
                if prof == 'uzman'
                else f'Dikkat! Şunlar geçiyor: {joined}.'
            )
        else:
            answer = _with_product_fallback('Belirgin alerjen uyarısı görülmedi.')
    elif intent == 'number':
        if 'number' in hi:
            answer = f"{hi['number']}." if prof == 'uzman' else f"Numara: {hi['number']}."
        else:
            answer = _with_product_fallback('Numara veya tabela kodu görünmedi.')
    elif intent == 'phone':
        if 'phone' in hi:
            answer = f"{hi['phone']}." if prof == 'uzman' else f"Telefon numarası: {hi['phone']}."
        else:
            answer = _with_product_fallback('Telefon numarası görünmedi.')
    elif intent == 'summary':
        answer = format_speech_text(raw_text, mode='summary', profile=prof, today=today)
    else:
        answer = full_speech

    chunk_max = PROFILES[prof]['chunk_max_chars']
    first_sentence, _ = split_first_sentence(answer, max_chars=chunk_max)
    return {
        'intent': intent,
        'answer': answer,
        'first_sentence': first_sentence,
        'full_text': full_speech,
        'highlights': hi,
        'expired': expired,
        'expiring_soon': expiring_soon,
        'profile': prof,
    }


def split_first_sentence(text, min_chars=18, max_chars=140):
    """Split text into (first_chunk, remainder) so streaming TTS starts audio ASAP."""
    s = (text or '').strip()
    if len(s) <= max_chars:
        return s, ''
    window = s[:max_chars]
    for punct in ('. ', '! ', '? '):
        idx = window.find(punct, min_chars)
        if idx != -1:
            return s[:idx + 1].strip(), s[idx + 2:].strip()
    idx = window.rfind(' ', min_chars)
    if idx != -1:
        return s[:idx].strip(), s[idx + 1:].strip()
    return s[:max_chars].strip(), s[max_chars:].strip()


def _has_usable_text(raw_text, min_alnum=3):
    """OCR produced something worth answering from (not just stray glyphs like '|')."""
    return sum(ch.isalnum() for ch in (raw_text or '')) >= min_alnum


def _expiry_highlight(value, today=None):
    """Run the SKT extractor on a VLM-reported date so expiry status logic stays identical."""
    return extract_smart_highlights('SKT: ' + (value or ''), today=today)


def _verified_expiry_phrase(value, profile='yetiskin', today=None):
    hi = _expiry_highlight(value, today)
    if 'expiry' in hi:
        return _format_expiry_phrase(hi, profile=profile)
    return f'Son kullanma tarihi {value}.'


def _enhance_low_light_gray(gray, mean_luma, glare_detected=False):
    """Pure-Pillow C-speed adaptive gamma + Retinex local contrast + mild denoising."""
    target = 152.0
    luma_c = max(14.0, min(105.0, float(mean_luma)))
    gamma = max(0.38, min(0.84, math.log(target / 255.0) / math.log(luma_c / 255.0)))
    peak = 236.0 if glare_detected else 255.0
    lut = [min(255, max(0, int(round(((i / 255.0) ** gamma) * peak)))) for i in range(256)]
    lifted = gray.point(lut)

    # Smooth local illumination estimate (Retinex-style) to normalize flashlight/shadow gradients.
    bg_small = lifted.reduce(8) if min(lifted.width, lifted.height) >= 64 else lifted
    bg_small = bg_small.filter(ImageFilter.BoxBlur(4))
    bg = bg_small.resize(lifted.size, Image.Resampling.BILINEAR)
    local = ImageChops.subtract(lifted, bg, offset=128)
    blended = Image.blend(lifted, local, 0.45)

    # Mild denoise only on very dark high-ISO captures before edge enhancement.
    if mean_luma < 50.0:
        blended = blended.filter(ImageFilter.BoxBlur(0.8))
    out = ImageOps.autocontrast(blended, cutoff=1)
    return out.filter(ImageFilter.EDGE_ENHANCE)


def _compensate_glare_gray(gray):
    """Recover text next to specular glare hotspots via local illumination flattening."""
    bg_small = gray.reduce(8) if min(gray.width, gray.height) >= 64 else gray
    bg_small = bg_small.filter(ImageFilter.BoxBlur(4))
    bg = bg_small.resize(gray.size, Image.Resampling.BILINEAR)
    local = ImageChops.subtract(gray, bg, offset=128)
    blended = Image.blend(gray, local, 0.55)
    return ImageOps.autocontrast(blended, cutoff=2)


# --- Kadraj koçu (framing coach) ----------------------------------------------------------
# Görmeyen kullanıcı yazının kadraja sığıp sığmadığını bilemez. Tesseract'ın kelime kutularından
# yazının hangi kenarda kesildiğini ve yazının çok küçük olup olmadığını bulup tek bir kısa yön
# önerisi üretir. Görüntü koordinatlarıdır: bilekteki kamera ileriye baktığında görüntünün sağı
# kullanıcının sağıdır (kamera ters takılıysa cihaz yönü çevirir).
FRAMING_EDGE_RATIO = 0.015      # kenara bu oranda yakın kelime "kesilmiş" sayılır
FRAMING_MIN_CONF = 50           # Tesseract güveni bunun altındaki kelimeler yok sayılır
FRAMING_SMALL_TEXT_RATIO = 0.012  # ortanca kelime boyu görüntü boyunun %1,2'sinden küçükse "yaklaş"
FRAMING_AIMS = ('ok', 'left', 'right', 'up', 'down', 'closer', 'farther')

_FRAMING_HINTS = {
    'yetiskin': {
        'left': 'Yazının solu kadraj dışında kalmış; bileğini biraz sola çevirip tekrar oku.',
        'right': 'Yazının sağı kadraj dışında kalmış; bileğini biraz sağa çevirip tekrar oku.',
        'up': 'Yazının üstü kadraj dışında kalmış; bileğini biraz yukarı kaldırıp tekrar oku.',
        'down': 'Yazının altı kadraj dışında kalmış; bileğini biraz aşağı indirip tekrar oku.',
        'farther': 'Yazı kadraja sığmıyor; kâğıdı biraz uzaklaştırıp tekrar oku.',
        'closer': 'Yazı çok küçük görünüyor; kâğıdı biraz yaklaştırıp tekrar oku.',
    },
    'cocuk': {
        'left': 'Yazının bir kısmı solda kaldı. Bileğini biraz sola çevir.',
        'right': 'Yazının bir kısmı sağda kaldı. Bileğini biraz sağa çevir.',
        'up': 'Yazının bir kısmı yukarıda kaldı. Bileğini biraz kaldır.',
        'down': 'Yazının bir kısmı aşağıda kaldı. Bileğini biraz indir.',
        'farther': 'Yazı çok büyük. Kâğıdı biraz uzaklaştır.',
        'closer': 'Yazı çok küçük. Kâğıdı biraz yaklaştır.',
    },
    'yasli': {
        'left': 'Yazının sol tarafı görünmedi. Bileğinizi biraz sola çevirip tekrar deneyin.',
        'right': 'Yazının sağ tarafı görünmedi. Bileğinizi biraz sağa çevirip tekrar deneyin.',
        'up': 'Yazının üst tarafı görünmedi. Bileğinizi biraz yukarı kaldırıp tekrar deneyin.',
        'down': 'Yazının alt tarafı görünmedi. Bileğinizi biraz aşağı indirip tekrar deneyin.',
        'farther': 'Yazı görüntüye sığmıyor. Kâğıdı biraz uzaklaştırıp tekrar deneyin.',
        'closer': 'Yazı çok küçük görünüyor. Kâğıdı biraz yaklaştırıp tekrar deneyin.',
    },
    'uzman': {
        'left': 'Sol kesik; sola çevir.',
        'right': 'Sağ kesik; sağa çevir.',
        'up': 'Üst kesik; kaldır.',
        'down': 'Alt kesik; indir.',
        'farther': 'Sığmıyor; uzaklaştır.',
        'closer': 'Yazı küçük; yaklaştır.',
    },
}


def parse_tesseract_tsv(tsv_text):
    """Tesseract TSV çıktısından kelime kutularını çıkarır: (sol, üst, genişlik, yükseklik, güven, metin)."""
    words = []
    for line in (tsv_text or '').splitlines()[1:]:
        cols = line.split('\t')
        if len(cols) < 12 or cols[0] != '5':
            continue
        text = cols[11].strip()
        try:
            left, top, width, height = (int(cols[i]) for i in (6, 7, 8, 9))
            conf = float(cols[10])
        except ValueError:
            continue
        if not text or width <= 0 or height <= 0:
            continue
        words.append((left, top, width, height, conf, text))
    return words


FRAMING_INK_STRIP_RATIO = 0.02   # kenardan bakılan şerit kalınlığı (görüntü boyunun %2'si)
FRAMING_INK_MIN_TRANSITIONS = 3.0  # 100 px başına koyu/açık geçiş: yarım harf izi


def _edge_ink_sides(gray, words):
    """Kenar şeridinde, yazı bloğunun hizasında yarım harf izi olan kenarlar.

    Tesseract yatay kesilmiş satırı (harflerin yalnız alt/üst yarısı) kelime olarak tanımaz; bu
    yüzden kelime kutuları üst/alt kesilmeyi göremez (ölçüm: benchmark_framing.py, %5–23).
    Kesik harfler kenar şeridinde sık koyu/açık geçiş bırakır; düz bir gölge ya da kenar çizgisi
    bırakmaz.
    """
    if gray is None or not words:
        return set()
    w, h = gray.size
    x0 = max(0, min(wd[0] for wd in words) - 10)
    x1 = min(w, max(wd[0] + wd[2] for wd in words) + 10)
    y0 = max(0, min(wd[1] for wd in words) - 10)
    y1 = min(h, max(wd[1] + wd[3] for wd in words) + 10)
    stat = ImageStat.Stat(gray)
    mean, std = stat.mean[0], stat.stddev[0]
    if std < 8:
        return set()
    cut = mean - 0.9 * std
    strip_h = max(3, int(round(h * FRAMING_INK_STRIP_RATIO)))
    strip_w = max(3, int(round(w * FRAMING_INK_STRIP_RATIO)))
    sides = set()

    def textlike(row_values):
        n = len(row_values)
        if n < 40:
            return False
        dark = [v < cut for v in row_values]
        frac = sum(dark) / n
        transitions = sum(1 for a, b in zip(dark, dark[1:]) if a != b)
        return 0.03 <= frac <= 0.6 and transitions * 100.0 / n >= FRAMING_INK_MIN_TRANSITIONS

    def band_has_text(box, horizontal):
        band = gray.crop(box)
        bw, bh = band.size
        data = band.convert('L').tobytes()
        lines = ([data[r * bw:(r + 1) * bw] for r in range(bh)] if horizontal
                 else [data[c::bw] for c in range(bw)])
        hits = sum(1 for line in lines if textlike(line))
        return hits >= max(2, len(lines) // 2)

    if band_has_text((x0, 0, x1, strip_h), True):
        sides.add('up')
    if band_has_text((x0, h - strip_h, x1, h), True):
        sides.add('down')
    if band_has_text((0, y0, strip_w, y1), False):
        sides.add('left')
    if band_has_text((w - strip_w, y0, w, y1), False):
        sides.add('right')
    return sides


def analyze_framing(words, width, height, profile='yetiskin', gray=None):
    """Kelime kutularından tek bir hedefleme önerisi üretir; kelime yoksa None.

    Öncelik: iki yandan birden kesilmişse "uzaklaştır"; tek kenardan kesilmişse o yöne çevir;
    hiç kesilme yoksa ve yazı çok küçükse "yaklaştır"; yoksa "ok".
    """
    if width <= 0 or height <= 0:
        return None
    good = [w for w in words if w[4] >= FRAMING_MIN_CONF and len(w[5]) >= 2]
    if not good:
        return None
    mx = max(2, int(round(width * FRAMING_EDGE_RATIO)))
    my = max(2, int(round(height * FRAMING_EDGE_RATIO)))
    touch = {'left': 0, 'right': 0, 'up': 0, 'down': 0}
    for left, top, w, h, _conf, _text in good:
        if left <= mx:
            touch['left'] += 1
        if left + w >= width - mx:
            touch['right'] += 1
        if top <= my:
            touch['up'] += 1
        if top + h >= height - my:
            touch['down'] += 1
    # Tek bir gürültülü kelime yetmez; az kelimeli karede tek kelime yeter.
    need = 1 if len(good) <= 4 else 2
    # Yatay kesikte yalnız bir satır kenara değer ve kesik harfler çoğu kez tek, düşük güvenli
    # bir "çöp" kelime olur ("rindgik"). Üst/alt için kenara değen tek parça yeter (her güvende).
    for left, top, w, h, _conf, text in words:
        if not text.strip():
            continue
        if top <= my:
            touch['up'] = max(touch['up'], need)
        if top + h >= height - my:
            touch['down'] = max(touch['down'], need)
    for side in _edge_ink_sides(gray, good):
        touch[side] = max(touch[side], need)
    clipped = [side for side in ('left', 'right', 'up', 'down') if touch[side] >= need]
    heights = sorted(w[3] for w in good)
    median_h = heights[len(heights) // 2]
    text_height_ratio = median_h / float(height)
    x0 = min(w[0] for w in good)
    y0 = min(w[1] for w in good)
    x1 = max(w[0] + w[2] for w in good)
    y1 = max(w[1] + w[3] for w in good)
    coverage = ((x1 - x0) * (y1 - y0)) / float(width * height)

    if ('left' in clipped and 'right' in clipped) or ('up' in clipped and 'down' in clipped):
        aim = 'farther'
    elif clipped:
        aim = max(clipped, key=lambda side: touch[side])
    elif text_height_ratio < FRAMING_SMALL_TEXT_RATIO:
        aim = 'closer'
    else:
        aim = 'ok'
    prof = parse_profile(profile)
    hint = '' if aim == 'ok' else _FRAMING_HINTS.get(prof, _FRAMING_HINTS['yetiskin'])[aim]
    return {
        'aim': aim,
        'clipped': clipped,
        'words': len(good),
        'text_height_ratio': round(text_height_ratio, 4),
        'coverage': round(min(1.0, coverage), 3),
        'hint': hint,
    }


def analyze_framing_hint(framing, profile='yetiskin'):
    """Önbellekteki profil bağımsız kadraj sonucunu isteğin profiline göre cümleye çevirir."""
    aim = (framing or {}).get('aim', 'ok')
    if aim not in FRAMING_AIMS or aim == 'ok':
        return ''
    return _FRAMING_HINTS.get(parse_profile(profile), _FRAMING_HINTS['yetiskin'])[aim]


def prepare_for_ocr(image, max_edge=MAX_OCR_EDGE, diag=None, return_meta=False):
    """Fast grayscale + bounded downscale + automatic low-light/glare enhancement."""
    gray = image.convert('L')
    longest = max(gray.width, gray.height)
    if longest > max_edge:
        factor = int(longest // max_edge)
        if factor >= 2:
            gray = gray.reduce(factor)
            longest = max(gray.width, gray.height)
        if longest > max_edge:
            scale = max_edge / float(longest)
            gray = gray.resize(
                (max(1, int(round(gray.width * scale))), max(1, int(round(gray.height * scale)))),
                Image.Resampling.BILINEAR,
            )

    mean_luma = diag['mean_luma'] if isinstance(diag, dict) and 'mean_luma' in diag else float(ImageStat.Stat(gray).mean[0])
    glare_detected = bool(diag.get('glare_detected', False)) if isinstance(diag, dict) else False
    low_light_enhanced = False
    glare_compensated = False

    if 18.0 <= mean_luma < 90.0:
        prepped = _enhance_low_light_gray(gray, mean_luma, glare_detected=glare_detected)
        low_light_enhanced = True
        glare_compensated = glare_detected
    elif glare_detected and mean_luma <= 242.0:
        prepped = _compensate_glare_gray(gray)
        glare_compensated = True
    else:
        prepped = ImageOps.autocontrast(gray, cutoff=1)

    if return_meta:
        return prepped, {
            'low_light_enhanced': low_light_enhanced,
            'glare_compensated': glare_compensated,
        }
    return prepped


class Engine:
    def __init__(self, auto_rotate=True, tts_engine=None, piper_model=None,
                 enable_cache=True, fast_dark_reject=True, scene_describer=None):
        self.auto_rotate = auto_rotate
        # Cloud VLM tier; disabled unless REHBER_SCENE_ENABLED=1 (and per-request consent).
        self.scene = scene_describer if scene_describer is not None else SceneDescriber()
        self.tts_engine = (tts_engine or os.environ.get('REHBER_TTS_ENGINE', 'espeak')).strip().lower()
        self.piper_model = piper_model or os.environ.get('REHBER_PIPER_MODEL', '')
        self.enable_cache = enable_cache
        self.fast_dark_reject = fast_dark_reject
        self._audio_cache = _BoundedLru(128)
        self._read_cache = _BoundedLru(32)
        self._ocr_cache = _BoundedLru(32)
        self._local = threading.local()

    @property
    def last_timing(self):
        return getattr(self._local, 'last_timing', {})

    @last_timing.setter
    def last_timing(self, value):
        self._local.last_timing = value

    @property
    def last_telemetry(self):
        return getattr(self._local, 'last_telemetry', {})

    @last_telemetry.setter
    def last_telemetry(self, value):
        self._local.last_telemetry = value

    def _decode_jpeg(self, jpeg):
        try:
            with Image.open(io.BytesIO(jpeg)) as source:
                if source.format != 'JPEG' or source.width * source.height > 8_000_000:
                    raise ValueError('image')
                source.load()
                return ImageOps.exif_transpose(source).convert('RGB')
        except (UnidentifiedImageError, OSError, Image.DecompressionBombError,
                Image.DecompressionBombWarning) as error:
            raise ValueError('image') from error

    def _run_tesseract(self, prepped_gray, root, tag='ocr', with_words=False):
        # Uncompressed BMP writes in ~1 ms vs 80-250 ms for PNG zlib compression.
        img_path = root / f'{tag}.bmp'
        out_base = root / tag
        prepped_gray.save(img_path, format='BMP')
        cmd = ['tesseract', str(img_path), str(out_base), '-l', 'tur+eng', '--oem', '1', '--psm', '3']
        if with_words:
            # Same recognition pass, two renderers: plain text + word boxes for the framing coach.
            cmd += ['txt', 'tsv']
        subprocess.run(
            cmd, check=True, timeout=25, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            env={**os.environ, 'OMP_THREAD_LIMIT': '1'})
        txt_path = root / f'{tag}.txt'
        text = txt_path.read_text(encoding='utf-8') if txt_path.exists() else ''
        if not with_words:
            return text
        tsv_path = root / f'{tag}.tsv'
        words = parse_tesseract_tsv(tsv_path.read_text(encoding='utf-8')) if tsv_path.exists() else []
        return text, words

    def _synthesize_mp3(self, text, root, speech_rate=DEFAULT_SPEECH_RATE):
        cache_key = (text, int(speech_rate), self.tts_engine, _audio_gain())
        if self.enable_cache:
            cached = self._audio_cache.get(cache_key)
            if cached is not None:
                return cached
        speech_txt = root / 'speech.txt'
        speech_wav = root / 'speech.wav'
        speech_mp3 = root / 'speech.mp3'
        speech_txt.write_text(text, encoding='utf-8')
        if self.tts_engine == 'piper' and self.piper_model and Path(self.piper_model).is_file():
            length_scale = max(0.5, min(1.8, DEFAULT_SPEECH_RATE / float(speech_rate)))
            with speech_txt.open('rb') as stdin_file:
                subprocess.run(
                    ['piper', '--model', self.piper_model, '--length_scale', f'{length_scale:.2f}',
                     '--output_file', str(speech_wav)],
                    check=True, timeout=15, stdin=stdin_file,
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            subprocess.run(
                ['espeak-ng', '-v', 'tr', '-s', str(int(speech_rate)), '-f', str(speech_txt),
                 '-w', str(speech_wav)],
                check=True, timeout=10, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        with wave.open(str(speech_wav), 'rb') as wav:
            if wav.getnframes() / wav.getframerate() > 60:
                raise ValueError('text_too_long')
        # One thread each: container caps PIDs at 64 and CPU at 2.
        subprocess.run(
            ['ffmpeg', '-nostdin', '-v', 'error', '-filter_threads', '1',
             '-i', str(speech_wav), '-threads', '1',
             '-ar', '16000', '-ac', '1', '-codec:a', 'libmp3lame', '-b:a', '32k',
             '-af', f'volume={_audio_gain()}', '-write_xing', '0', '-id3v2_version', '0',
             str(speech_mp3)],
            check=True, timeout=10, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        audio = speech_mp3.read_bytes()
        if not 0 < len(audio) <= MAX_AUDIO:
            raise ValueError('text_too_long')
        if self.enable_cache and len(text) <= 240:
            self._audio_cache.put(cache_key, audio)
        return audio

    def _extract_raw_text(self, image, diag, root, img_digest=None, stage_cb=None):
        """Run pre-flight gate, low-light/glare prep, OCR cache, and auto-rotate."""
        if self.fast_dark_reject and should_fast_reject(image, diag):
            return '', {'low_light_enhanced': False, 'glare_compensated': False, 'ocr_cache_hit': False}

        if self.enable_cache and img_digest is not None:
            cached = self._ocr_cache.get(img_digest)
            if cached is not None:
                raw_text, meta = cached
                return raw_text, {**meta, 'ocr_cache_hit': True}

        if diag.get('low_light_candidate') and stage_cb is not None:
            stage_cb('enhancing_low_light', {
                'luma': diag['luma'],
                'glare_detected': diag['glare_detected'],
                'torch_recommended': diag['torch_recommended'],
                'message': 'Düşük ışık iyileştiriliyor.',
            })

        prepped, prep_meta = prepare_for_ocr(image, diag=diag, return_meta=True)
        if stage_cb is not None:
            stage_cb('ocr_started', {
                'low_light_enhanced': prep_meta['low_light_enhanced'],
                'glare_compensated': prep_meta['glare_compensated'],
            })

        raw_text, words = self._run_tesseract(prepped, root, 'ocr', with_words=True)
        framing = analyze_framing(words, prepped.width, prepped.height, gray=prepped) if raw_text.strip() else None
        prep_meta = {**prep_meta, 'framing': framing}
        if not raw_text.strip() and self.auto_rotate and diag['code'] not in ('dark', 'overexposed', 'covered'):
            # 180 deg (upside-down) is by far the most common rotation; check it first.
            cand_180 = self._run_tesseract(prepped.rotate(180, expand=True), root, 'ocr_180')
            if cand_180.strip():
                raw_text = cand_180
            else:
                # Check 90 and 270 deg in parallel across the container's 2 CPUs.
                with ThreadPoolExecutor(max_workers=2) as pool:
                    f90 = pool.submit(self._run_tesseract, prepped.rotate(90, expand=True), root, 'ocr_90')
                    f270 = pool.submit(self._run_tesseract, prepped.rotate(270, expand=True), root, 'ocr_270')
                    for fut in (f90, f270):
                        cand = fut.result()
                        if cand.strip():
                            raw_text = cand
                            break

        if self.enable_cache and img_digest is not None:
            self._ocr_cache.put(img_digest, (raw_text, prep_meta))
        return raw_text, {**prep_meta, 'ocr_cache_hit': False}

    def _extract_text(self, image, diag, root, read_mode='full', question='', profile='yetiskin',
                      img_digest=None, today=None):
        raw_text, meta = self._extract_raw_text(image, diag, root, img_digest=img_digest)
        if not raw_text.strip():
            return '', meta, None
        if question:
            qa = answer_question(raw_text, question=question, read_mode=read_mode, profile=profile, today=today)
            return qa['answer'], meta, qa
        formatted = format_speech_text(raw_text, mode=read_mode, profile=profile, today=today)
        framing = meta.get('framing')
        if framing and framing.get('aim') != 'ok' and formatted:
            hint = analyze_framing_hint(framing, profile)
            if hint and hint not in formatted:
                formatted = f'{formatted} {hint}'
        return formatted, meta, None

    def _build_telemetry(self, diag, low_light_enhanced=False, intent=None, profile='yetiskin', cache_hit=False,
                         framing=None):
        data = {
            'luma': diag['luma'],
            'mean_luma': diag['mean_luma'],
            'low_light_enhanced': bool(low_light_enhanced),
            'torch_recommended': bool(diag['torch_recommended']),
            'glare_detected': bool(diag['glare_detected']),
            'room_light_state': diag['room_light_state'],
            'quality_code': diag['code'],
            'profile': parse_profile(profile),
            'cache_hit': bool(cache_hit),
        }
        if intent:
            data['intent'] = intent
        if framing:
            data['aim'] = framing.get('aim', 'ok')
            data['framing'] = {k: framing[k] for k in ('aim', 'clipped', 'words', 'text_height_ratio', 'coverage')
                               if k in framing}
        return data

    def preflight(self, jpeg, profile='yetiskin'):
        t0 = time.perf_counter()
        image = self._decode_jpeg(jpeg)
        diag = diagnose_image(image, profile=profile)
        elapsed = round((time.perf_counter() - t0) * 1000, 1)
        rejected = self.fast_dark_reject and should_fast_reject(image, diag)
        result = {
            **diag,
            'quality_code': diag['code'],
            'fast_reject': bool(rejected),
            'low_light_enhanced': False,
            'timing_ms': {'total': elapsed},
        }
        self.last_timing = {'total': elapsed, 'decode': elapsed, 'ocr': 0.0, 'tts': 0.0, 'cache': 0}
        self.last_telemetry = self._build_telemetry(diag, profile=profile)
        return result

    def detect_light(self, jpeg, speech_rate=DEFAULT_SPEECH_RATE, want_audio=False, profile='yetiskin'):
        t0 = time.perf_counter()
        image = self._decode_jpeg(jpeg)
        info = classify_light(image, profile=profile)
        self.last_telemetry = {
            'luma': info['luma'],
            'low_light_enhanced': False,
            'torch_recommended': info['torch_recommended'],
            'glare_detected': info['glare_detected'],
            'room_light_state': info['room_light_state'],
            'quality_code': 'ok',
            'profile': info['profile'],
            'intent': 'light',
            'cache_hit': False,
        }
        if not want_audio:
            self.last_timing = {'total': round((time.perf_counter() - t0) * 1000, 1),
                                'decode': 0.0, 'ocr': 0.0, 'tts': 0.0, 'cache': 0}
            return info
        with tempfile.TemporaryDirectory(prefix='rehber-') as directory:
            try:
                audio = self._synthesize_mp3(info['message'], Path(directory), speech_rate)
            except (subprocess.SubprocessError, OSError, UnicodeDecodeError) as error:
                raise EngineError() from error
            self.last_timing = {'total': round((time.perf_counter() - t0) * 1000, 1),
                                'decode': 0.0, 'ocr': 0.0, 'tts': 0.0, 'cache': 0}
            return {**info, 'audio': audio}

    def detect_color(self, jpeg, speech_rate=DEFAULT_SPEECH_RATE, want_audio=False, profile='yetiskin'):
        t0 = time.perf_counter()
        image = self._decode_jpeg(jpeg)
        info = classify_color(image, profile=profile)
        self.last_telemetry = {
            'luma': info['luma'],
            'low_light_enhanced': False,
            'torch_recommended': info['torch_recommended'],
            'glare_detected': False,
            'room_light_state': info['room_light_state'],
            'quality_code': 'ok',
            'profile': info['profile'],
            'intent': 'color',
            'cache_hit': False,
        }
        if not want_audio:
            self.last_timing = {'total': round((time.perf_counter() - t0) * 1000, 1),
                                'decode': 0.0, 'ocr': 0.0, 'tts': 0.0, 'cache': 0}
            return info
        with tempfile.TemporaryDirectory(prefix='rehber-') as directory:
            try:
                audio = self._synthesize_mp3(info['message'], Path(directory), speech_rate)
            except (subprocess.SubprocessError, OSError, UnicodeDecodeError) as error:
                raise EngineError() from error
            self.last_timing = {'total': round((time.perf_counter() - t0) * 1000, 1),
                                'decode': 0.0, 'ocr': 0.0, 'tts': 0.0, 'cache': 0}
            return {**info, 'audio': audio}

    def _run_scene(self, image, diag, img_digest, question='', profile='yetiskin',
                   cloud_consent=False, today=None, precomputed=None):
        """Dual reader: the VLM call runs in a worker thread while Tesseract runs here.

        Never raises because of the cloud tier: any VLM failure returns the OCR answer with a
        short Turkish note (`source='ocr-fallback'`). Only an OCR subprocess failure with no
        VLM answer raises EngineError, exactly as the existing OCR endpoints do.
        """
        prof = parse_profile(profile)
        detail = wants_detail(question)
        quality_reject = self.fast_dark_reject and should_fast_reject(image, diag)
        status = self.scene.status() if cloud_consent else 'no_consent'
        if status == 'ok' and quality_reject:
            status = 'skipped_quality'  # pitch-black / covered lens: nothing worth paying for

        future = None
        t_vlm0 = time.perf_counter()
        if status == 'ok':
            vlm_jpeg, _ = prepare_vlm_jpeg(image)
            future = self.scene.submit(vlm_jpeg, question=question, profile=prof, detail=detail)

        ocr_error = None
        t_ocr0 = time.perf_counter()
        if precomputed is not None:
            raw_text, meta = precomputed
        else:
            with tempfile.TemporaryDirectory(prefix='rehber-') as directory:
                try:
                    raw_text, meta = self._extract_raw_text(image, diag, Path(directory), img_digest=img_digest)
                except (subprocess.SubprocessError, OSError, UnicodeDecodeError) as error:
                    ocr_error = error
                    raw_text = ''
                    meta = {'low_light_enhanced': False, 'glare_compensated': False, 'ocr_cache_hit': False}
        ocr_ms = 0.0 if precomputed is not None else round((time.perf_counter() - t_ocr0) * 1000, 1)

        scene = None
        if future is not None:
            try:
                scene = self.scene.wait(future, self.scene.deadline_s - (time.perf_counter() - t_vlm0))
            except SceneUnavailable as exc:
                status = exc.reason
        vlm_ms = round((time.perf_counter() - t_vlm0) * 1000, 1) if future is not None else 0.0
        if ocr_error is not None and scene is None:
            raise EngineError() from ocr_error

        has_text = bool(raw_text.strip())
        hi = extract_smart_highlights(raw_text, today=today) if has_text else {}
        base = {
            'highlights': hi,
            'meta': meta,
            'raw_text': raw_text,
            'ocr_ms': ocr_ms,
            'vlm_ms': vlm_ms,
            'detail': detail,
            'vlm_status': status,
            'full_text': format_speech_text(raw_text, mode='smart', profile=prof, today=today) if has_text else '',
        }

        if scene is not None:
            checked = verify_critical_values(
                scene['critical_values'], raw_text, hi, parse_date=parse_expiry_date)
            composed = compose_speech(
                scene, checked, profile=prof, detail=detail, quality_code=diag['code'],
                format_expiry=lambda value: _verified_expiry_phrase(value, prof, today),
                parse_date=parse_expiry_date,
            )
            expired = bool(hi.get('expired')) or any(
                c['kind'] == 'expiry' and c['verified'] and _expiry_highlight(c['value'], today).get('expired')
                for c in checked
            )
            return {
                **base,
                'ok': True,
                'source': 'vlm+ocr' if _has_usable_text(raw_text) else 'vlm',
                'speech': composed['speech'],
                'hazards': scene['hazards'],
                'visible_text': scene['visible_text'],
                'critical_values': checked,
                'confidence': scene['confidence'],
                'retake_advice': composed['retake_advice'],
                'safety_filtered': composed['safety_filtered'],
                'note': None,
                'expired': expired,
                'vlm_model': scene.get('model'),
                'vlm_tokens': scene.get('usage'),
            }

        # OCR fallback: the existing regex pipeline, prefixed with a short note.
        note = '' if quality_reject else fallback_note(status, prof, has_text=has_text)
        fallback = {
            **base,
            'source': 'ocr-fallback',
            'hazards': [],
            'visible_text': ' '.join(raw_text.split())[:600],
            'critical_values': [],
            'confidence': None,
            'safety_filtered': False,
            'note': note or None,
            'expired': bool(hi.get('expired')),
        }
        if has_text:
            mode = 'summary' if (not question.strip() or is_open_scene_question(question)) else 'smart'
            qa = answer_question(raw_text, question=question, read_mode=mode, profile=prof, today=today)
            return {**fallback, 'ok': True, 'speech': f"{note} {qa['answer']}".strip(), 'retake_advice': 'none'}
        reason = diag['code'] if diag['code'] != 'ok' else 'no_text'
        hint = guidance_hint(reason, prof)
        return {
            **fallback,
            'ok': False,
            'error': 'no_text',
            'diagnosis': reason,
            'hint': hint,
            'speech': f'{note} {hint}'.strip(),
            'retake_advice': advice_for_quality(reason),
        }

    def _finish_scene(self, out, intent, diag, prof, rate, want_audio, t0, t_dec, ocr_ms=None):
        """Shape a _run_scene outcome into the /v1/ask-compatible JSON (+ optional MP3)."""
        speech = out['speech']
        audio = None
        t_tts0 = time.perf_counter()
        if want_audio:
            with tempfile.TemporaryDirectory(prefix='rehber-') as directory:
                try:
                    audio = self._synthesize_mp3(speech, Path(directory), rate)
                except (subprocess.SubprocessError, OSError, UnicodeDecodeError) as error:
                    raise EngineError() from error
        t_end = time.perf_counter()
        meta = out['meta']
        timing = {
            'total': round((t_end - t0) * 1000, 1),
            'decode': round((t_dec - t0) * 1000, 1),
            'ocr': out['ocr_ms'] if ocr_ms is None else ocr_ms,
            'vlm': out['vlm_ms'],
            'tts': round((t_end - t_tts0) * 1000, 1) if want_audio else 0.0,
            'cache': int(bool(meta.get('ocr_cache_hit'))),
        }
        self.last_timing = timing
        telemetry = self._build_telemetry(
            diag, low_light_enhanced=meta.get('low_light_enhanced', False),
            intent=intent, profile=prof, cache_hit=meta.get('ocr_cache_hit', False),
            framing=meta.get('framing'),
        )
        self.last_telemetry = telemetry
        first_sentence, _ = split_first_sentence(speech, max_chars=PROFILES[prof]['chunk_max_chars'])
        hi = out['highlights']
        result = {
            'ok': out['ok'],
            'intent': intent,
            'answer': speech,
            'speech': speech,
            'first_sentence': first_sentence,
            'full_text': out['full_text'] or speech,
            'highlights': hi,
            'expired': out['expired'],
            'expiring_soon': bool(hi.get('expiring_soon', False)),
            'source': out['source'],
            'vlm_status': out['vlm_status'],
            'note': out['note'],
            'hazards': out['hazards'],
            'visible_text': out['visible_text'],
            'critical_values': out['critical_values'],
            'confidence': out['confidence'],
            'retake_advice': out['retake_advice'],
            'safety_filtered': out['safety_filtered'],
            'detail': out['detail'],
            'profile': prof,
            'speech_rate': rate,
            **telemetry,
            'timing_ms': timing,
        }
        for key in ('error', 'diagnosis', 'hint'):
            if key in out:
                result[key] = out[key]
        if out.get('vlm_model'):
            result['vlm_model'] = out['vlm_model']
        if out.get('vlm_tokens'):
            result['vlm_tokens'] = out['vlm_tokens']
        if audio is not None:
            result['audio'] = audio
        return result

    def describe(self, jpeg, question='', profile='yetiskin', speech_rate=None,
                 want_audio=False, cloud_consent=False, today=None):
        """Open-ended scene description (/v1/describe) with OCR dual-reader verification."""
        t0 = time.perf_counter()
        prof = parse_profile(profile)
        rate = parse_speech_rate(speech_rate, profile=prof)
        img_digest = hashlib.sha256(jpeg).digest()
        image = self._decode_jpeg(jpeg)
        t_dec = time.perf_counter()
        diag = diagnose_image(image, profile=prof)
        out = self._run_scene(image, diag, img_digest, question=question, profile=prof,
                              cloud_consent=cloud_consent, today=today)
        return self._finish_scene(out, 'scene', diag, prof, rate, want_audio, t0, t_dec)

    def ask(self, jpeg, question='', read_mode='smart', profile='yetiskin',
            speech_rate=None, want_audio=False, guidance_audio=False, today=None,
            cloud_consent=False):
        """Fast question-routed visual Q&A returning structured JSON (+ optional MP3)."""
        t0 = time.perf_counter()
        prof = parse_profile(profile)
        rate = parse_speech_rate(speech_rate, profile=prof)
        intent = classify_question_intent(question, read_mode=read_mode)
        img_digest = hashlib.sha256(jpeg).digest()

        image = self._decode_jpeg(jpeg)
        t_dec = time.perf_counter()
        diag = diagnose_image(image, profile=prof)

        # Fast zero-OCR vision routing for light & color questions (<10 ms!).
        if intent in ('light', 'color'):
            info = classify_light(image, profile=prof) if intent == 'light' else classify_color(image, profile=prof)
            msg = info['message']
            audio = None
            t_ocr = time.perf_counter()
            if want_audio:
                with tempfile.TemporaryDirectory(prefix='rehber-') as directory:
                    try:
                        audio = self._synthesize_mp3(msg, Path(directory), rate)
                    except (subprocess.SubprocessError, OSError, UnicodeDecodeError) as error:
                        raise EngineError() from error
            t_end = time.perf_counter()
            timing = {
                'total': round((t_end - t0) * 1000, 1),
                'decode': round((t_dec - t0) * 1000, 1),
                'ocr': 0.0,
                'tts': round((t_end - t_ocr) * 1000, 1) if want_audio else 0.0,
                'cache': 0,
            }
            self.last_timing = timing
            telemetry = self._build_telemetry(diag, low_light_enhanced=False, intent=intent, profile=prof)
            self.last_telemetry = telemetry
            result = {
                'ok': True,
                'intent': intent,
                'answer': msg,
                'first_sentence': msg,
                'full_text': msg,
                'highlights': {k: v for k, v in info.items() if k != 'message'},
                'expired': False,
                'expiring_soon': False,
                'profile': prof,
                'speech_rate': rate,
                **telemetry,
                'timing_ms': timing,
            }
            if audio is not None:
                result['audio'] = audio
            return result

        # Cloud scene tier only with per-request consent AND a configured describer. The fast
        # regex path stays first; the VLM is used for free-form questions or text-less frames.
        scene_status = self.scene.status() if cloud_consent else 'no_consent'

        # OCR path (with pre-flight reject & OCR text cache).
        with tempfile.TemporaryDirectory(prefix='rehber-') as directory:
            root = Path(directory)
            try:
                if scene_status == 'ok' and is_open_scene_question(question, intent):
                    # Free-form visual question: VLM + OCR in parallel (dual reader).
                    out = self._run_scene(image, diag, img_digest, question=question, profile=prof,
                                          cloud_consent=True, today=today)
                    if out['ok']:
                        return self._finish_scene(out, intent, diag, prof, rate, want_audio, t0, t_dec)
                    raw_text, meta = out['raw_text'], out['meta']  # no answer: legacy no-text path
                else:
                    raw_text, meta = self._extract_raw_text(image, diag, root, img_digest=img_digest)
                    if (scene_status == 'ok' and not _has_usable_text(raw_text)
                            and not (self.fast_dark_reject and should_fast_reject(image, diag))):
                        # OCR found no usable text on a well-exposed frame: ask the VLM.
                        ocr_ms = round((time.perf_counter() - t_dec) * 1000, 1)
                        out = self._run_scene(image, diag, img_digest, question=question, profile=prof,
                                              cloud_consent=True, today=today, precomputed=(raw_text, meta))
                        if out['source'] != 'ocr-fallback':
                            return self._finish_scene(out, intent, diag, prof, rate, want_audio,
                                                      t0, t_dec, ocr_ms=ocr_ms)
                t_ocr = time.perf_counter()
                if not raw_text.strip():
                    reason = diag['code'] if diag['code'] != 'ok' else 'no_text'
                    hint = guidance_hint(reason, prof)
                    telemetry = self._build_telemetry(
                        diag, low_light_enhanced=meta['low_light_enhanced'],
                        intent=intent, profile=prof, cache_hit=meta['ocr_cache_hit'],
                    )
                    self.last_telemetry = telemetry
                    if guidance_audio:
                        audio = self._synthesize_mp3(hint, root, rate)
                        t_end = time.perf_counter()
                        timing = {
                            'total': round((t_end - t0) * 1000, 1),
                            'decode': round((t_dec - t0) * 1000, 1),
                            'ocr': round((t_ocr - t_dec) * 1000, 1),
                            'tts': round((t_end - t_ocr) * 1000, 1),
                            'cache': int(meta['ocr_cache_hit']),
                        }
                        self.last_timing = timing
                        result = {
                            'ok': False,
                            'error': 'no_text',
                            'diagnosis': reason,
                            'hint': hint,
                            'intent': intent,
                            'answer': hint,
                            'first_sentence': hint,
                            'full_text': '',
                            'highlights': {},
                            'expired': False,
                            'expiring_soon': False,
                            'profile': prof,
                            'speech_rate': rate,
                            **telemetry,
                            'timing_ms': timing,
                            'audio': audio,
                        }
                        return result
                    raise NoTextError(reason, hint, telemetry=telemetry)

                qa = answer_question(raw_text, question=question, read_mode=read_mode, profile=prof, today=today)
                audio = None
                if want_audio:
                    audio = self._synthesize_mp3(qa['answer'], root, rate)
                t_end = time.perf_counter()
                timing = {
                    'total': round((t_end - t0) * 1000, 1),
                    'decode': round((t_dec - t0) * 1000, 1),
                    'ocr': round((t_ocr - t_dec) * 1000, 1),
                    'tts': round((t_end - t_ocr) * 1000, 1) if want_audio else 0.0,
                    'cache': int(meta['ocr_cache_hit']),
                }
                self.last_timing = timing
                telemetry = self._build_telemetry(
                    diag, low_light_enhanced=meta['low_light_enhanced'],
                    intent=qa['intent'], profile=prof, cache_hit=meta['ocr_cache_hit'],
                    framing=meta.get('framing'),
                )
                self.last_telemetry = telemetry
                result = {
                    'ok': True,
                    **qa,
                    'speech_rate': rate,
                    **telemetry,
                    'timing_ms': timing,
                }
                if audio is not None:
                    result['audio'] = audio
                return result
            except (subprocess.SubprocessError, OSError, UnicodeDecodeError) as error:
                raise EngineError() from error

    def ask_stream(self, jpeg, question='', read_mode='smart', profile='yetiskin',
                   speech_rate=None, want_audio=False, guidance_audio=False, today=None):
        """Yield live progressive stage dicts for /v1/ask/stream (NDJSON / SSE)."""
        t0 = time.perf_counter()
        prof = parse_profile(profile)
        rate = parse_speech_rate(speech_rate, profile=prof)
        intent = classify_question_intent(question, read_mode=read_mode)
        img_digest = hashlib.sha256(jpeg).digest()

        # Decode & pre-flight upfront so invalid JPEG returns HTTP 422 before streaming starts.
        image = self._decode_jpeg(jpeg)
        t_dec = time.perf_counter()
        diag = diagnose_image(image, profile=prof)
        self.last_telemetry = self._build_telemetry(diag, intent=intent, profile=prof)

        def _ev(stage, **payload):
            return {
                'stage': stage,
                'elapsed_ms': round((time.perf_counter() - t0) * 1000, 1),
                **payload,
            }

        def _gen():
            # 1. Instant zero-OCR light/color routing (works even on dark frames for "Işık açık mı?").
            if intent in ('light', 'color'):
                yield _ev(
                    'quality_ok' if diag['code'] == 'ok' or intent == 'light' else 'quality_warn',
                    quality_code=diag['code'],
                    luma=diag['luma'],
                    torch_recommended=diag['torch_recommended'],
                    glare_detected=diag['glare_detected'],
                    room_light_state=diag['room_light_state'],
                    intent=intent,
                    profile=prof,
                )
                info = classify_light(image, profile=prof) if intent == 'light' else classify_color(image, profile=prof)
                msg = info['message']
                yield _ev(
                    'first_answer',
                    intent=intent,
                    answer=msg,
                    first_sentence=msg,
                    expired=False,
                    expiring_soon=False,
                    profile=prof,
                    cache_hit=False,
                )
                yield _ev(
                    'full_text',
                    text=msg,
                    highlights={k: v for k, v in info.items() if k != 'message'},
                    expired=False,
                    expiring_soon=False,
                    low_light_enhanced=False,
                )
                t_tts0 = time.perf_counter()
                if want_audio:
                    with tempfile.TemporaryDirectory(prefix='rehber-') as td:
                        try:
                            audio = self._synthesize_mp3(msg, Path(td), rate)
                        except (subprocess.SubprocessError, OSError, UnicodeDecodeError, ValueError):
                            yield _ev('done', ok=False, error='engine', cache_hit=False)
                            return
                    yield _ev(
                        'audio_ready',
                        audio_format='mp3_16000_mono',
                        audio_bytes=len(audio),
                        audio_b64=base64.b64encode(audio).decode('ascii'),
                    )
                t_end = time.perf_counter()
                yield _ev(
                    'done',
                    ok=True,
                    intent=intent,
                    profile=prof,
                    cache_hit=False,
                    timing_ms={
                        'total': round((t_end - t0) * 1000, 1),
                        'decode': round((t_dec - t0) * 1000, 1),
                        'ocr': 0.0,
                        'tts': round((t_end - t_tts0) * 1000, 1) if want_audio else 0.0,
                    },
                )
                return

            # 2. Fast pre-flight rejection before OCR.
            if self.fast_dark_reject and should_fast_reject(image, diag):
                reason = diag['code'] if diag['code'] != 'ok' else 'no_text'
                hint = guidance_hint(reason, prof)
                yield _ev(
                    'quality_reject',
                    quality_code=reason,
                    hint=hint,
                    luma=diag['luma'],
                    torch_recommended=diag['torch_recommended'],
                    glare_detected=diag['glare_detected'],
                    room_light_state=diag['room_light_state'],
                    intent=intent,
                    profile=prof,
                )
                if guidance_audio:
                    with tempfile.TemporaryDirectory(prefix='rehber-') as td:
                        try:
                            audio = self._synthesize_mp3(hint, Path(td), rate)
                            yield _ev(
                                'audio_ready',
                                audio_format='mp3_16000_mono',
                                audio_bytes=len(audio),
                                audio_b64=base64.b64encode(audio).decode('ascii'),
                            )
                        except (subprocess.SubprocessError, OSError, UnicodeDecodeError, ValueError):
                            pass
                yield _ev(
                    'done',
                    ok=False,
                    error='no_text',
                    diagnosis=reason,
                    hint=hint,
                    cache_hit=False,
                    timing_ms={
                        'total': round((time.perf_counter() - t0) * 1000, 1),
                        'decode': round((t_dec - t0) * 1000, 1),
                        'ocr': 0.0,
                        'tts': 0.0,
                    },
                )
                return

            # 3. Emit live quality stage (`quality_ok` or `quality_warn`).
            q_stage = 'quality_ok' if (diag['code'] == 'ok' and not diag['low_light_candidate'] and not diag['glare_detected']) else 'quality_warn'
            yield _ev(
                q_stage,
                quality_code=diag['code'],
                hint=diag['hint'] if q_stage == 'quality_warn' else '',
                luma=diag['luma'],
                torch_recommended=diag['torch_recommended'],
                glare_detected=diag['glare_detected'],
                room_light_state=diag['room_light_state'],
                low_light_candidate=diag['low_light_candidate'],
                intent=intent,
                profile=prof,
            )

            with tempfile.TemporaryDirectory(prefix='rehber-') as td:
                root = Path(td)
                # Emit low-light / ocr_started BEFORE running Tesseract so client gets live feedback.
                cached_ocr = self._ocr_cache.get(img_digest) if self.enable_cache else None
                if cached_ocr is None:
                    if diag.get('low_light_candidate'):
                        yield _ev(
                            'enhancing_low_light',
                            luma=diag['luma'],
                            glare_detected=diag['glare_detected'],
                            torch_recommended=diag['torch_recommended'],
                            message='Düşük ışık iyileştiriliyor.',
                        )
                    yield _ev('ocr_started', intent=intent, profile=prof)

                try:
                    raw_text, meta = self._extract_raw_text(image, diag, root, img_digest=img_digest)
                except (subprocess.SubprocessError, OSError, UnicodeDecodeError):
                    yield _ev('done', ok=False, error='engine', cache_hit=False)
                    return

                t_ocr = time.perf_counter()
                if not raw_text.strip():
                    reason = diag['code'] if diag['code'] != 'ok' else 'no_text'
                    hint = guidance_hint(reason, prof)
                    yield _ev(
                        'quality_reject',
                        quality_code=reason,
                        hint=hint,
                        luma=diag['luma'],
                        torch_recommended=diag['torch_recommended'],
                        glare_detected=diag['glare_detected'],
                        room_light_state=diag['room_light_state'],
                    )
                    if guidance_audio:
                        try:
                            audio = self._synthesize_mp3(hint, root, rate)
                            yield _ev(
                                'audio_ready',
                                audio_format='mp3_16000_mono',
                                audio_bytes=len(audio),
                                audio_b64=base64.b64encode(audio).decode('ascii'),
                            )
                        except (subprocess.SubprocessError, OSError, UnicodeDecodeError, ValueError):
                            pass
                    yield _ev(
                        'done',
                        ok=False,
                        error='no_text',
                        diagnosis=reason,
                        hint=hint,
                        cache_hit=bool(meta['ocr_cache_hit']),
                        timing_ms={
                            'total': round((time.perf_counter() - t0) * 1000, 1),
                            'decode': round((t_dec - t0) * 1000, 1),
                            'ocr': round((t_ocr - t_dec) * 1000, 1),
                            'tts': 0.0,
                        },
                    )
                    return

                qa = answer_question(raw_text, question=question, read_mode=read_mode, profile=prof, today=today)
                yield _ev(
                    'first_answer',
                    intent=qa['intent'],
                    answer=qa['answer'],
                    first_sentence=qa['first_sentence'],
                    expired=qa['expired'],
                    expiring_soon=qa['expiring_soon'],
                    profile=prof,
                    cache_hit=bool(meta['ocr_cache_hit']),
                )
                yield _ev(
                    'full_text',
                    text=qa['full_text'],
                    highlights=qa['highlights'],
                    expired=qa['expired'],
                    expiring_soon=qa['expiring_soon'],
                    low_light_enhanced=bool(meta['low_light_enhanced']),
                )

                t_tts0 = time.perf_counter()
                if want_audio:
                    try:
                        audio = self._synthesize_mp3(qa['answer'], root, rate)
                    except (subprocess.SubprocessError, OSError, UnicodeDecodeError, ValueError):
                        yield _ev('done', ok=False, error='engine', cache_hit=bool(meta['ocr_cache_hit']))
                        return
                    yield _ev(
                        'audio_ready',
                        audio_format='mp3_16000_mono',
                        audio_bytes=len(audio),
                        audio_b64=base64.b64encode(audio).decode('ascii'),
                    )

                t_end = time.perf_counter()
                yield _ev(
                    'done',
                    ok=True,
                    intent=qa['intent'],
                    profile=prof,
                    low_light_enhanced=bool(meta['low_light_enhanced']),
                    cache_hit=bool(meta['ocr_cache_hit']),
                    timing_ms={
                        'total': round((t_end - t0) * 1000, 1),
                        'decode': round((t_dec - t0) * 1000, 1),
                        'ocr': round((t_ocr - t_dec) * 1000, 1),
                        'tts': round((t_end - t_tts0) * 1000, 1) if want_audio else 0.0,
                    },
                )

        return diag, intent, _gen()

    def convert(self, jpeg, speech_rate=None, guidance_audio=False, read_mode='full',
                question='', profile='yetiskin', today=None):
        t0 = time.perf_counter()
        prof = parse_profile(profile)
        rate = parse_speech_rate(speech_rate, profile=prof)
        intent = classify_question_intent(question, read_mode=read_mode) if question else read_mode
        img_digest = hashlib.sha256(jpeg).digest()
        cache_key = (
            img_digest,
            int(rate),
            bool(guidance_audio),
            read_mode,
            question,
            prof,
            self.tts_engine,
            _audio_gain(),
        )
        if self.enable_cache:
            cached = self._read_cache.get(cache_key)
            if cached is not None:
                audio, cached_telemetry = cached
                self.last_timing = {
                    'total': round((time.perf_counter() - t0) * 1000, 1),
                    'decode': 0.0, 'ocr': 0.0, 'tts': 0.0, 'cache': 1,
                }
                self.last_telemetry = {**cached_telemetry, 'cache_hit': True}
                return audio

        image = self._decode_jpeg(jpeg)
        t_dec = time.perf_counter()
        diag = diagnose_image(image, profile=prof)

        # Fast zero-OCR routing when a light/color question is asked via /v1/read.
        if question and intent in ('light', 'color'):
            info = classify_light(image, profile=prof) if intent == 'light' else classify_color(image, profile=prof)
            with tempfile.TemporaryDirectory(prefix='rehber-') as directory:
                try:
                    t_ocr = time.perf_counter()
                    audio = self._synthesize_mp3(info['message'], Path(directory), rate)
                except (subprocess.SubprocessError, OSError, UnicodeDecodeError) as error:
                    raise EngineError() from error
            t_tts = time.perf_counter()
            self.last_timing = {
                'total': round((t_tts - t0) * 1000, 1),
                'decode': round((t_dec - t0) * 1000, 1),
                'ocr': 0.0,
                'tts': round((t_tts - t_ocr) * 1000, 1),
                'cache': 0,
            }
            telemetry = self._build_telemetry(diag, intent=intent, profile=prof)
            self.last_telemetry = telemetry
            if self.enable_cache:
                self._read_cache.put(cache_key, (audio, telemetry))
            return audio

        with tempfile.TemporaryDirectory(prefix='rehber-') as directory:
            root = Path(directory)
            try:
                text, meta, qa = self._extract_text(
                    image, diag, root, read_mode=read_mode, question=question,
                    profile=prof, img_digest=img_digest, today=today,
                )
                t_ocr = time.perf_counter()
                telemetry = self._build_telemetry(
                    diag,
                    low_light_enhanced=meta['low_light_enhanced'],
                    intent=(qa['intent'] if qa else intent),
                    profile=prof,
                    cache_hit=meta['ocr_cache_hit'],
                    framing=meta.get('framing'),
                )
                self.last_telemetry = telemetry
                if not text:
                    reason = diag['code'] if diag['code'] != 'ok' else 'no_text'
                    hint = guidance_hint(reason, prof)
                    if guidance_audio:
                        audio = self._synthesize_mp3(hint, root, rate)
                        t_tts = time.perf_counter()
                        self.last_timing = {
                            'total': round((t_tts - t0) * 1000, 1),
                            'decode': round((t_dec - t0) * 1000, 1),
                            'ocr': round((t_ocr - t_dec) * 1000, 1),
                            'tts': round((t_tts - t_ocr) * 1000, 1),
                            'cache': 0,
                        }
                        if self.enable_cache:
                            self._read_cache.put(cache_key, (audio, telemetry))
                        return audio
                    raise NoTextError(reason, hint, telemetry=telemetry)
                audio = self._synthesize_mp3(text, root, rate)
                t_tts = time.perf_counter()
                self.last_timing = {
                    'total': round((t_tts - t0) * 1000, 1),
                    'decode': round((t_dec - t0) * 1000, 1),
                    'ocr': round((t_ocr - t_dec) * 1000, 1),
                    'tts': round((t_tts - t_ocr) * 1000, 1),
                    'cache': int(meta['ocr_cache_hit']),
                }
                if self.enable_cache:
                    self._read_cache.put(cache_key, (audio, telemetry))
                return audio
            except (subprocess.SubprocessError, OSError, UnicodeDecodeError) as error:
                raise EngineError() from error

    def convert_stream(self, jpeg, speech_rate=None, guidance_audio=False,
                       read_mode='full', question='', profile='yetiskin', today=None):
        """Yields (first_mp3_chunk, rest_iterator) so audio starts after sentence 1."""
        t0 = time.perf_counter()
        prof = parse_profile(profile)
        rate = parse_speech_rate(speech_rate, profile=prof)
        intent = classify_question_intent(question, read_mode=read_mode) if question else read_mode
        img_digest = hashlib.sha256(jpeg).digest()
        cache_key = (
            img_digest, int(rate), bool(guidance_audio),
            read_mode, question, prof, self.tts_engine, _audio_gain(),
        )
        if self.enable_cache:
            cached = self._read_cache.get(cache_key)
            if cached is not None:
                audio, cached_telemetry = cached
                self.last_timing = {
                    'total': round((time.perf_counter() - t0) * 1000, 1),
                    'decode': 0.0, 'ocr': 0.0, 'tts': 0.0, 'cache': 1,
                }
                self.last_telemetry = {**cached_telemetry, 'cache_hit': True}
                return audio, iter(())

        image = self._decode_jpeg(jpeg)
        t_dec = time.perf_counter()
        diag = diagnose_image(image, profile=prof)

        if question and intent in ('light', 'color'):
            info = classify_light(image, profile=prof) if intent == 'light' else classify_color(image, profile=prof)
            with tempfile.TemporaryDirectory(prefix='rehber-') as directory:
                try:
                    first_audio = self._synthesize_mp3(info['message'], Path(directory), rate)
                except (subprocess.SubprocessError, OSError, UnicodeDecodeError) as error:
                    raise EngineError() from error
            telemetry = self._build_telemetry(diag, intent=intent, profile=prof)
            self.last_telemetry = telemetry
            self.last_timing = {
                'total': round((time.perf_counter() - t0) * 1000, 1),
                'decode': round((t_dec - t0) * 1000, 1), 'ocr': 0.0, 'tts': 0.0, 'cache': 0,
            }
            if self.enable_cache:
                self._read_cache.put(cache_key, (first_audio, telemetry))
            return first_audio, iter(())

        chunk_max = PROFILES[prof]['chunk_max_chars']
        with tempfile.TemporaryDirectory(prefix='rehber-') as directory:
            root = Path(directory)
            try:
                text, meta, qa = self._extract_text(
                    image, diag, root, read_mode=read_mode, question=question,
                    profile=prof, img_digest=img_digest, today=today,
                )
                t_ocr = time.perf_counter()
                telemetry = self._build_telemetry(
                    diag,
                    low_light_enhanced=meta['low_light_enhanced'],
                    intent=(qa['intent'] if qa else intent),
                    profile=prof,
                    cache_hit=meta['ocr_cache_hit'],
                    framing=meta.get('framing'),
                )
                self.last_telemetry = telemetry
                if not text:
                    reason = diag['code'] if diag['code'] != 'ok' else 'no_text'
                    hint = guidance_hint(reason, prof)
                    if guidance_audio:
                        first_audio = self._synthesize_mp3(hint, root, rate)
                        if self.enable_cache:
                            self._read_cache.put(cache_key, (first_audio, telemetry))
                        return first_audio, iter(())
                    raise NoTextError(reason, hint, telemetry=telemetry)
                first_part, remainder = split_first_sentence(text, max_chars=chunk_max)
                first_audio = self._synthesize_mp3(first_part, root, rate)
                t_tts1 = time.perf_counter()
                self.last_timing = {
                    'total': round((t_tts1 - t0) * 1000, 1),
                    'decode': round((t_dec - t0) * 1000, 1),
                    'ocr': round((t_ocr - t_dec) * 1000, 1),
                    'tts': round((t_tts1 - t_ocr) * 1000, 1),
                    'cache': int(meta['ocr_cache_hit']),
                }
            except (subprocess.SubprocessError, OSError, UnicodeDecodeError) as error:
                raise EngineError() from error

        if not remainder:
            if self.enable_cache:
                self._read_cache.put(cache_key, (first_audio, telemetry))
            return first_audio, iter(())

        def _rest_gen():
            with tempfile.TemporaryDirectory(prefix='rehber-') as rest_dir:
                try:
                    rest_audio = self._synthesize_mp3(remainder, Path(rest_dir), rate)
                except (subprocess.SubprocessError, OSError, UnicodeDecodeError, ValueError):
                    return
                if len(first_audio) + len(rest_audio) <= MAX_AUDIO:
                    if self.enable_cache:
                        self._read_cache.put(cache_key, (first_audio + rest_audio, telemetry))
                    yield rest_audio

        return first_audio, _rest_gen()


def _read_body_exact(stream, length):
    """Read exactly length bytes from wsgi.input even across partial reads."""
    chunks = []
    remaining = length
    while remaining > 0:
        chunk = stream.read(remaining)
        if not chunk:
            break
        chunks.append(chunk)
        remaining -= len(chunk)
    return b''.join(chunks)


def _decode_header_utf8(raw):
    if not raw:
        return ''
    val = str(raw)
    try:
        val = val.encode('latin-1').decode('utf-8')
    except (UnicodeEncodeError, UnicodeDecodeError):
        pass
    if '%' in val:
        val = unquote(val)
    return val.strip()[:MAX_QUESTION_CHARS]


def _parse_bool(raw):
    return str(raw or '').strip().lower() in ('1', 'true', 'yes', 'on')


class App:
    _VALID_PATHS = (
        '/v1/read', '/v1/read/stream',
        '/v1/ask', '/v1/ask/stream',
        '/v1/preflight',
        '/v1/light', '/v1/color',
        '/v1/describe',
    )

    def __init__(self, token, engine=None):
        if len(token) < 32 or not token.isascii() or any(c.isspace() for c in token):
            raise ValueError('REHBER_TOKEN must be a random ASCII token of at least 32 characters')
        self.authorization = ('Bearer ' + token).encode('ascii')
        self.engine = engine or Engine()
        self.slot = threading.BoundedSemaphore(1)
        self._fast_slot = threading.BoundedSemaphore(2)

    def _timing_header(self):
        timing = getattr(self.engine, 'last_timing', None)
        if not isinstance(timing, dict) or not timing:
            return []
        parts = [f'{k}={timing[k]}' for k in ('total', 'decode', 'ocr', 'vlm', 'tts', 'cache') if k in timing]
        return [('X-Timing-Ms', ','.join(parts))] if parts else []

    @staticmethod
    def _scene_headers(result):
        if not isinstance(result, dict) or 'source' not in result:
            return []
        return [('X-Answer-Source', str(result['source'])), ('X-Vlm-Status', str(result.get('vlm_status', '')))]

    def _telemetry_headers(self, telemetry=None):
        t = telemetry if isinstance(telemetry, dict) else getattr(self.engine, 'last_telemetry', None)
        if not isinstance(t, dict) or not t:
            return []
        headers = []
        if 'luma' in t:
            headers.append(('X-Luma', str(t['luma'])))
        if 'low_light_enhanced' in t:
            headers.append(('X-Low-Light-Enhanced', '1' if t['low_light_enhanced'] else '0'))
        if 'torch_recommended' in t:
            headers.append(('X-Torch-Recommended', '1' if t['torch_recommended'] else '0'))
        if 'glare_detected' in t:
            headers.append(('X-Glare-Detected', '1' if t['glare_detected'] else '0'))
        if 'room_light_state' in t:
            headers.append(('X-Room-Light-State', str(t['room_light_state'])))
        if 'quality_code' in t:
            headers.append(('X-Quality-Code', str(t['quality_code'])))
        if 'profile' in t:
            headers.append(('X-Profile', str(t['profile'])))
        if 'intent' in t:
            headers.append(('X-Detected-Intent', str(t['intent'])))
        if 'cache_hit' in t:
            headers.append(('X-Cache-Hit', '1' if t['cache_hit'] else '0'))
        if t.get('aim') in FRAMING_AIMS:
            headers.append(('X-Aim', t['aim']))
        return headers

    def __call__(self, env, start_response):
        def respond(code, body, content_type='application/json', extra=()):
            headers = [('Content-Type', content_type), ('Content-Length', str(len(body))),
                       ('Cache-Control', 'no-store'), ('X-Content-Type-Options', 'nosniff')]
            start_response(code, headers + list(extra))
            return [body]

        def error(code, reason, extra_fields=None, extra_headers=()):
            payload = {'error': reason}
            if extra_fields:
                payload.update(extra_fields)
            return respond(code, json.dumps(payload, ensure_ascii=False).encode('utf-8'),
                           'application/json; charset=utf-8', extra_headers)

        path = env.get('PATH_INFO')
        if path not in self._VALID_PATHS or env.get('REQUEST_METHOD') != 'POST':
            return error('404 Not Found', 'endpoint')
        auth = env.get('HTTP_AUTHORIZATION', '').encode('utf-8')
        if not hmac.compare_digest(auth, self.authorization):
            return error('401 Unauthorized', 'authorization')
        request_id = env.get('HTTP_X_REQUEST_ID', '')
        if not re.fullmatch('[a-f0-9]{32}', request_id):
            return error('400 Bad Request', 'request_id')
        # Media type only; parameters such as "; charset=..." are allowed (RFC 9110 §8.3).
        if env.get('CONTENT_TYPE', '').split(';', 1)[0].strip().lower() != 'image/jpeg':
            return error('415 Unsupported Media Type', 'jpeg_required')
        try:
            length = int(env.get('CONTENT_LENGTH', ''))
        except ValueError:
            return error('411 Length Required', 'length')
        if not 0 < length <= MAX_JPEG:
            return error('413 Payload Too Large', 'length')
        # Read the body before taking the slot: a slow cellular upload must not make
        # every other client see "busy" while no OCR is running.
        jpeg = _read_body_exact(env['wsgi.input'], length)
        if len(jpeg) != length:
            return error('400 Bad Request', 'incomplete')

        query = parse_qs(env.get('QUERY_STRING', ''), keep_blank_values=False)

        def _param(qkey, hkey, default=''):
            if qkey in query and query[qkey]:
                return query[qkey][0]
            return env.get(hkey, default)

        profile = parse_profile(_param('profile', 'HTTP_X_PROFILE', 'yetiskin'))
        raw_rate = _param('speech_rate', 'HTTP_X_SPEECH_RATE', '')
        speech_rate = parse_speech_rate(raw_rate, profile=profile)
        guidance_audio = _parse_bool(_param('guidance_audio', 'HTTP_X_GUIDANCE_AUDIO', ''))
        want_audio = _parse_bool(_param('audio', 'HTTP_X_WANT_AUDIO', ''))
        # Explicit per-request consent for sending this frame to the cloud VLM.
        cloud_consent = _parse_bool(_param('cloud', 'HTTP_X_CLOUD_CONSENT', ''))
        default_mode = 'smart' if path in ('/v1/ask', '/v1/ask/stream') else 'full'
        raw_mode = _param('mode', 'HTTP_X_READ_MODE', '')
        read_mode = parse_read_mode(raw_mode) if raw_mode else default_mode

        if 'question' in query and query['question']:
            question = str(query['question'][0]).strip()[:MAX_QUESTION_CHARS]
        else:
            question = _decode_header_utf8(env.get('HTTP_X_QUESTION', ''))

        accept = str(env.get('HTTP_ACCEPT', '')).lower()
        response_fmt = str(_param('format', 'HTTP_X_RESPONSE_FORMAT', '')).strip().lower()
        want_sse = 'text/event-stream' in accept
        want_stream = (
            path == '/v1/read/stream'
            or _parse_bool(_param('stream', 'HTTP_X_STREAM_AUDIO', ''))
        )

        # Fast non-subprocess vision endpoints (/v1/preflight and JSON-only /v1/light, /v1/color)
        # use the lightweight slot so an in-flight OCR call never blocks <10 ms framing checks.
        is_fast_vision = (
            path == '/v1/preflight'
            or (path in ('/v1/light', '/v1/color') and not guidance_audio)
        )
        active_slot = self._fast_slot if is_fast_vision else self.slot
        if not active_slot.acquire(blocking=False):
            return error('503 Service Unavailable', 'busy')

        slot_released = False
        try:
            if path == '/v1/preflight':
                try:
                    info = self.engine.preflight(jpeg, profile=profile)
                except ValueError:
                    return error('422 Unprocessable Entity', 'image')
                except EngineError:
                    return error('503 Service Unavailable', 'engine')
                extra = [('X-Request-Id', request_id)] + self._telemetry_headers() + self._timing_header()
                return respond('200 OK', json.dumps(info, ensure_ascii=False).encode('utf-8'),
                               'application/json; charset=utf-8', extra)

            if path in ('/v1/light', '/v1/color'):
                try:
                    if path == '/v1/light':
                        info = self.engine.detect_light(
                            jpeg, speech_rate=speech_rate, want_audio=guidance_audio, profile=profile
                        )
                    else:
                        info = self.engine.detect_color(
                            jpeg, speech_rate=speech_rate, want_audio=guidance_audio, profile=profile
                        )
                except ValueError:
                    return error('422 Unprocessable Entity', 'image')
                except EngineError:
                    return error('503 Service Unavailable', 'engine')
                extra = [('X-Request-Id', request_id)] + self._telemetry_headers()
                if guidance_audio and 'audio' in info:
                    extra = [
                        ('X-Audio-Format', 'mp3_16000_mono'),
                        ('X-Request-Id', request_id),
                    ] + self._telemetry_headers()
                    if 'level' in info:
                        extra.append(('X-Light-Level', _tr_norm(info['level'])))
                    if 'primary' in info:
                        extra.append(('X-Color-Primary', _tr_norm(info['primary'])))
                    return respond('200 OK', info['audio'], 'audio/mpeg', extra)
                return respond('200 OK', json.dumps(info, ensure_ascii=False).encode('utf-8'),
                               'application/json; charset=utf-8', extra)

            if path == '/v1/ask/stream':
                try:
                    diag, intent, event_iter = self.engine.ask_stream(
                        jpeg,
                        question=question,
                        read_mode=read_mode,
                        profile=profile,
                        speech_rate=speech_rate,
                        want_audio=want_audio,
                        guidance_audio=guidance_audio,
                    )
                except ValueError as exc:
                    reason = str(exc)
                    if reason not in ('image', 'no_text', 'text_too_long'):
                        reason = 'image'
                    return error('422 Unprocessable Entity', reason)
                except EngineError:
                    return error('503 Service Unavailable', 'engine')

                content_type = 'text/event-stream; charset=utf-8' if want_sse else 'application/x-ndjson; charset=utf-8'
                headers = [
                    ('Content-Type', content_type),
                    ('Cache-Control', 'no-store'),
                    ('X-Content-Type-Options', 'nosniff'),
                    ('X-Accel-Buffering', 'no'),
                    ('X-Request-Id', request_id),
                    ('X-Stream-Mode', 'stage-progressive'),
                ] + self._telemetry_headers()
                start_response('200 OK', headers)

                def _encoded_events():
                    for event in event_iter:
                        line = json.dumps(event, ensure_ascii=False)
                        if want_sse:
                            yield f"event: {event['stage']}\ndata: {line}\n\n".encode('utf-8')
                        else:
                            yield (line + '\n').encode('utf-8')

                slot_released = True
                return _SlotReleasingStream(_encoded_events(), active_slot.release)

            if path == '/v1/describe':
                want_mp3_resp = want_audio or ('audio/mpeg' in accept) or (response_fmt == 'audio')
                try:
                    result = self.engine.describe(
                        jpeg,
                        question=question,
                        profile=profile,
                        speech_rate=speech_rate,
                        want_audio=want_mp3_resp,
                        cloud_consent=cloud_consent,
                    )
                except ValueError as exc:
                    reason = str(exc)
                    if reason not in ('image', 'text_too_long'):
                        reason = 'image'
                    return error('422 Unprocessable Entity', reason)
                except EngineError:
                    return error('503 Service Unavailable', 'engine')

                extra = ([('X-Request-Id', request_id)] + self._scene_headers(result)
                         + self._telemetry_headers() + self._timing_header())
                if want_mp3_resp and 'audio' in result:
                    return respond('200 OK', result['audio'], 'audio/mpeg',
                                   [('X-Audio-Format', 'mp3_16000_mono')] + extra)
                payload = {k: v for k, v in result.items() if k != 'audio'}
                return respond('200 OK', json.dumps(payload, ensure_ascii=False).encode('utf-8'),
                               'application/json; charset=utf-8', extra)

            if path == '/v1/ask':
                want_mp3_resp = ('audio/mpeg' in accept) or (response_fmt == 'audio')
                ask_kwargs = {}
                if cloud_consent:  # only passed when set, so simple engines keep working
                    ask_kwargs['cloud_consent'] = True
                try:
                    result = self.engine.ask(
                        jpeg,
                        question=question,
                        read_mode=read_mode,
                        profile=profile,
                        speech_rate=speech_rate,
                        want_audio=(want_mp3_resp or want_audio),
                        guidance_audio=guidance_audio,
                        **ask_kwargs,
                    )
                except NoTextError as exc:
                    return error(
                        '422 Unprocessable Entity',
                        'no_text',
                        {'diagnosis': exc.diagnosis, 'hint': exc.hint, **exc.telemetry},
                        self._telemetry_headers(exc.telemetry),
                    )
                except ValueError as exc:
                    reason = str(exc)
                    if reason not in ('image', 'no_text', 'text_too_long'):
                        reason = 'image'
                    return error('422 Unprocessable Entity', reason)
                except EngineError:
                    return error('503 Service Unavailable', 'engine')

                extra = ([('X-Request-Id', request_id)] + self._scene_headers(result)
                         + self._telemetry_headers() + self._timing_header())
                if want_mp3_resp and 'audio' in result:
                    return respond('200 OK', result['audio'], 'audio/mpeg',
                                   [('X-Audio-Format', 'mp3_16000_mono')] + extra)
                payload = dict(result)
                if 'audio' in payload:
                    raw_audio = payload.pop('audio')
                    payload['audio_format'] = 'mp3_16000_mono'
                    payload['audio_bytes'] = len(raw_audio)
                    payload['audio_b64'] = base64.b64encode(raw_audio).decode('ascii')
                return respond('200 OK', json.dumps(payload, ensure_ascii=False).encode('utf-8'),
                               'application/json; charset=utf-8', extra)

            if want_stream and hasattr(self.engine, 'convert_stream'):
                try:
                    first_chunk, rest_iter = self.engine.convert_stream(
                        jpeg,
                        speech_rate=speech_rate,
                        guidance_audio=guidance_audio,
                        read_mode=read_mode,
                        question=question,
                        profile=profile,
                    )
                except NoTextError as exc:
                    return error(
                        '422 Unprocessable Entity',
                        'no_text',
                        {'diagnosis': exc.diagnosis, 'hint': exc.hint, **exc.telemetry},
                        self._telemetry_headers(exc.telemetry),
                    )
                except ValueError as exc:
                    reason = str(exc)
                    if reason not in ('image', 'no_text', 'text_too_long'):
                        reason = 'image'
                    return error('422 Unprocessable Entity', reason)
                except EngineError:
                    return error('503 Service Unavailable', 'engine')

                headers = [
                    ('Content-Type', 'audio/mpeg'),
                    ('Cache-Control', 'no-store'),
                    ('X-Content-Type-Options', 'nosniff'),
                    ('X-Accel-Buffering', 'no'),
                    ('X-Audio-Format', 'mp3_16000_mono'),
                    ('X-Request-Id', request_id),
                    ('X-Stream-Mode', 'sentence-progressive'),
                ] + self._telemetry_headers() + self._timing_header()
                start_response('200 OK', headers)

                def _mp3_chunks():
                    yield first_chunk
                    for chunk in rest_iter:
                        yield chunk

                slot_released = True
                return _SlotReleasingStream(_mp3_chunks(), active_slot.release)

            try:
                # Keep compatibility with simple mock engines in tests accepting only convert(jpeg).
                if (speech_rate == DEFAULT_SPEECH_RATE and not guidance_audio
                        and read_mode == 'full' and not question and profile == 'yetiskin'):
                    audio = self.engine.convert(jpeg)
                else:
                    try:
                        audio = self.engine.convert(
                            jpeg, speech_rate=speech_rate, guidance_audio=guidance_audio,
                            read_mode=read_mode, question=question, profile=profile,
                        )
                    except TypeError:
                        try:
                            audio = self.engine.convert(
                                jpeg, speech_rate=speech_rate, guidance_audio=guidance_audio,
                                read_mode=read_mode,
                            )
                        except TypeError:
                            try:
                                audio = self.engine.convert(
                                    jpeg, speech_rate=speech_rate, guidance_audio=guidance_audio
                                )
                            except TypeError:
                                audio = self.engine.convert(jpeg)
            except NoTextError as exc:
                return error(
                    '422 Unprocessable Entity',
                    'no_text',
                    {'diagnosis': exc.diagnosis, 'hint': exc.hint, **exc.telemetry},
                    self._telemetry_headers(exc.telemetry),
                )
            except ValueError as exc:
                reason = str(exc)
                if reason not in ('image', 'no_text', 'text_too_long'):
                    reason = 'image'
                return error('422 Unprocessable Entity', reason)
            except EngineError:
                return error('503 Service Unavailable', 'engine')
            extra_headers = [
                ('X-Audio-Format', 'mp3_16000_mono'),
                ('X-Request-Id', request_id),
            ] + self._telemetry_headers() + self._timing_header()
            return respond('200 OK', audio, 'audio/mpeg', extra_headers)
        finally:
            if not slot_released:
                active_slot.release()


def create_app():
    return App(os.environ.get('REHBER_TOKEN', ''))
