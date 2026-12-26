"""Low-latency JPEG -> Turkish visual Q&A / OCR -> MP3 service for REHBER.

Features:
- Fast (<10 ms) pre-flight image analyzer: dark, covered-lens, blurry, specular-glare,
  overexposed detection with actionable Turkish coaching before wasting OCR cycles.
- Automatic pure-Pillow tone curve for dim frames (adaptive gamma, no sharpening) and local
  contrast flattening for glare.
- Question-intent fast routing (/v1/ask, /v1/ask/stream, /v1/read): instant zero-OCR
  routing for light/color questions, plus targeted direct-answer extraction FIRST for
  SKT/expiry (with expired & expiring-soon warnings), dosage/mg, price/TL, allergens,
  transit/door numbers, phone numbers, and product summaries.
- All-ages response & speech-rate adaptation (`cocuk`, `yetiskin`, `yasli`, `uzman`).
- Live progressive stage streaming (/v1/ask/stream NDJSON/SSE) and sentence-progressive
  MP3 streaming (/v1/read/stream), backed by leak-proof WSGI slot release & LRU caches.
- No single reader for a dose, date or price: every reading path compares two Tesseract channels, and an optional
  third reader (line_reader.py, REHBER_LINE_MODEL) can still take the value back; what stays unconfirmed is not said.
- Full backwards compatibility for /v1/read, /v1/read/stream, /v1/light, /v1/color.
- Scene tier on local Gemma via Ollama (/v1/describe, free-form /v1/ask questions; local_vlm.py,
  the user's decision of 11 Dec 2026: no Claude): it runs in parallel with Tesseract;
  safety-critical numbers are spoken only when both readers agree, safety assertions are filtered,
  and every failure degrades to the OCR answer (see scene.py).
- Phone-free wristband (docs/architecture/TELEFONSUZ_AJAN.md): push-to-talk agent
  (/v1/agent: local Whisper STT, Turkish fast path, local Gemma; see agent.py, stt.py),
  its camera turn (/v1/agent/look) and emergency alerts without a phone (/v1/sos, sos.py).
- Broken-glass finder (/v1/glass, glass.py): 1-3 posed floor frames -> local Gemma marks
  shards -> deterministic floor projection, clustering and Turkish speech; never "safe".
- Live look and the panel guide (/v1/agent/live, TELEFONSUZ_AJAN.md §4.10): one SVGA frame per
  request while the agent's live session runs; the answer speed, standing instructions and "unut"
  (§4.11) and, with REHBER_DESK=1 on a Docker-less server, the computer commands (§4.12) live in agent.py.
- Phone management (/v1/manage/*, TELEFONSUZ_AJAN.md §4.15, manage.py): status, memory, standing instructions,
  account connectors and forgetting the conversation, with the wristband's token; Google's web callback
  (GET /v1/connectors/google/callback, no token, one-time state). REHBER_MANAGE=0 turns it off.
"""
import base64
import calendar
from collections import OrderedDict
import colorsys
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import wait as futures_wait
from contextlib import closing
import copy
import datetime
from difflib import SequenceMatcher
import hashlib
import hmac
import importlib
import io
import json
import logging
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

from agent import (
    Agent, AgentContext, AgentReply, InstructionStore, ReadTools, direction_actions, parse_actions,
    parse_device_state, render_actions,
)
import glass
import gs1
import label_values
from label_values import (
    NOTHING, WITHHELD, WITHHELD_LINE, WITHHELD_USAGE, Finding, find_dosage, find_price, is_medicine, is_telling, price_value, read_dose, split_dosage,
    strength_canon, strength_unread, telling_lines, unknown_line, usage_canon, with_neighbours,
)
import line_reader
import local_vlm
import manage
import memory
import product_db
import qr as qr_reader
import tr_speech
import tts
from scene import (
    VLM_MAX_EDGE,
    VLM_MAX_EDGE_FAST,
    SceneUnavailable,
    advice_for_quality,
    canon_date,
    compose_speech,
    fallback_note,
    is_open_scene_question,
    make_scene_describer,
    normalize_ocr_numbers,
    number_is_fragment,
    number_is_piece,
    prepare_vlm_jpeg,
    retake_hint,
    separator_lost,
    tr_fold,
    unverified_note,
    verify_critical_values as _verify_against_ocr,
    wants_detail,
)
from reminders import ReminderStore
from sos import SosGate, SosRequestError, SosService, parse_sos_request
from metrics import MetricsLog
from state_store import StateStore
from stt import AudioError, SttUnavailable, WhisperTranscriber, audio_kind, decode_audio, max_body_bytes

LOG = logging.getLogger('rehber.app')

MAX_JPEG = 2 * 1024 * 1024
MAX_AUDIO = 256000
STREAM_CUT_NOTICE, STREAM_CUT_ROOM = 'Metin uzun, gerisi okunmadı.', 20000   # 5 s at 32 kbit/s, also at the slowest rate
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
# --- A spoken value is a whole printed number, or it is not said (21 Dec 2026) -----------------
# "2x0.125 mg" was spoken as "125 mg", "TV 1 250 TL" as "250 TL", "ÜT / SKT: 01.2024 / 01.2027" as "01.20, geçmiş": the
# patterns started or stopped inside a number. Both OCR channels use them, so the second reading agreed with the mistake.
# Now a pattern takes the whole number and scene.number_is_piece looks at what stands next to it. A value that may be a
# piece of a longer one, and a date that may belong to another label, is listed in highlights['unsure'] and never said;
# the pieces are not joined either ("2 50 mg" is 250 or 2,50). Same rules on the phone (SmartTextAnalyzer.java); shared
# examples: smart_text_golden.tsv; generated ones: whole_number_test.py. The dose and the price: label_values.py.
_EXPIRY_LABEL = (
    # The word after "Son Kullanma" / "Tüketim" may be garbled ("Tatihi", "Tarhi") or cut ("Son Kul. Tar."); the
    # phone has the same rule (SmartTextAnalyzer.EXPIRY).
    r'(?<![^\W\d_])(?:S\.?\s*K\.?\s*T\.?|T\.?\s*E\.?\s*T\.?\s*T\.?|S\.?\s*T\.?\s*T\.?|EXP(?:IRY|IRES)?\.?(?:\s+DATE)?|'
    r'BEST\s+BEFORE(?:\s+END)?|BBE?|USE\s+BY|SON\s+KULLANIM(?:\s+T[^\W\d_]{4,6}|\s+TAR\.?)?|SON\s+T[ÜU]K(?:ET[İI]M|\.)?(?:\s*TAR\.?)?|'
    r'SON\s+KUL(?:L(?:ANMA)?)?\.?\s*(?:T[^\W\d_]{4,6}|TAR\.?)?|T[ÜUİIıi]{1,2}KET[İI]M\s+T[^\W\d_]{4,6})'
    r'(?:\s*/\s*EXP\.?)?\s{0,9}[:;,.\-]?\s{0,9}')
# A two-digit "year" followed by a four-digit one is a date whose second dot was lost ("SKT: 02.08 2027"), not
# the month/year 02.08 (February 2008): measured, it was spoken as the expiry offline (seed 1, --offline-check).
_DATE = (
    r'(?:\d{1,2}\s?[./\-]\s?\d{1,2}\s?[./\-]\s?(?:\d{4}|\d{2})(?!\d)|'
    r'\d{1,2}[./\-](?:\d{4}|\d{2}(?![ \t]\d{4}(?!\d)))(?!\d)|'
    r'\d{4}[./\-]\d{1,2}(?:[./\-]\d{1,2})?(?!\d)|'
    r'(?:\d{1,2}\s+)?' + _EXPIRY_MONTH_RE + r'\s+(?:\d{4}|\d{2})(?!\d))')
_EXPIRY_RE = re.compile(_EXPIRY_LABEL + '(' + _DATE + ')', re.IGNORECASE)
_PRODUCTION_LABEL = (
    r'(?<![^\W\d_])(?:[ÜUO]\.?\s?T\.?|(?:[ÜU]RET[İI]M|[İI]MAL(?:AT)?|PAKETLEME|AMBALAJ(?:LAMA)?|DOLUM|KES[İI]M|'
    r'YUMURTLAMA|HASAT)(?:\s+T(?:AR[İI]H[İI]|AR\.?|\.))?|MFG\.?|PROD\.?)\s{0,9}[:;,.\-]?\s{0,9}')
# Which date is the expiry date? "ÜT / SKT: a / b" and "ÜT:", "SKT:", a, b on four lines do not say.
_PRODUCTION_BEFORE_RE = re.compile(_PRODUCTION_LABEL + r'[/|&]?\s*(?:ve\s+)?\Z', re.IGNORECASE)
_PRODUCTION_AFTER_RE = re.compile(r'\s*' + _PRODUCTION_LABEL + r'(?=\n|\Z)(?!\s*' + _DATE + ')', re.IGNORECASE)
_EXPIRY_THEN_PRODUCTION_RE = re.compile(
    _EXPIRY_LABEL + r'[/|&]?\s*(?:ve\s+)?' + _PRODUCTION_LABEL + '(' + _DATE + ')', re.IGNORECASE)
_DATE_BEFORE_RE = re.compile(r'(?:\A|\n)[ \t]*(' + _DATE + r')[ \t]*[/|,\-]?[ \t]*\Z', re.IGNORECASE)
_NEXT_DATE_RE = re.compile(r'\s*(?:[/|&,\-–]|ve\b)?\s*(' + _DATE + r')(?!\s*(?:₺|(?:TL|mg|ml|gr?|kg)\b))', re.IGNORECASE)
_ANY_DATE_RE = re.compile(r'(?<![\d.,/])(' + _DATE + r')(?!\s*(?:₺|(?:TL|mg|ml|gr?|kg)\b))', re.IGNORECASE)
_DATE_GOES_ON_RE = re.compile(r'[ \t]?[./\-][ \t]?\d|,\d')
# A label and digits that are no date as it stands ("SKT: 08.202", "SKT: 1.250,00 TL", "SKT 08 2027"): seen, not sure.
_EXPIRY_NO_DATE_RE = re.compile(
    _EXPIRY_LABEL + r'(\d[\w.,/\-]*[./\-][\w.,/\-]*|\d{4,}|\d{1,2}[ \t]+\d{4}(?!\d)|\d{1,2}[ \t]*[./\-][ \t]*\d[\d./\-]*|'
    r'[Oo][ \t]?\d[\w.,/\-]*|\d[ \t]\d[\w.,/\-]*|\d{1,2}[ \t]+\d{2}(?!\d)|\d{0,2}\s?' + _EXPIRY_MONTH_RE + r'[ \t]?[./\-]?[ \t]?\d{2,4}(?!\d)|'
    + re.escape(WITHHELD) + ')', re.IGNORECASE)
# A date under a label that these rules do not know ("Da consumarsi entro 10/2027"): it may be the one that was asked for.
_ANY_DATE_FORM_RE = re.compile(_ANY_DATE_RE.pattern + r'|(?<![^\W_])\d{1,2}' + _EXPIRY_MONTH_RE + r'\d{2,4}(?!\d)', re.IGNORECASE)
_KNOWN_DATE_RE = re.compile(
    r'\b(?:tarih\w*|uretim\w*|imal\w*|dondur\w*|donma\w*|cozul\w*|acil\w*|acma|hazirla\w*|ruhsat\w*|fatura\w*|odeme\w*|kampanya\w*|gecerli\w*|dogum\w*|basim|'
    r'baski|kontrol\w*|bakim|muayene\w*|randevu\w*|saat|dolum|paket\w*|hasat|sefer|kalkis|varis|production|made|mfg|opened|frozen|u\.?\s?t)\b')
_EXPIRY_LABEL_RE = re.compile(_EXPIRY_LABEL + r'()(?!\s*\d)', re.IGNORECASE)
_PRODUCTION_WORD_RE = re.compile(_PRODUCTION_LABEL, re.IGNORECASE)
# "Lale Sk. T. 12/2025" is a street and a licence; the blanks inside "S. K. T." are allowed when no word stands before it.
_STREET_RE = re.compile(r'[^\W\d_]{2,}[ \t]+\Z')
# What tells whose date the next one on the line is; "12.10.2026 (buzdolabında) 12.03.2027" has two conditions, one label.
_OWN_DATE_LABEL_RE = re.compile(
    r':|\b(?:u\.?\s?t|uretim|imal|ith\w*|lot|parti|seri|sn|tar(?:ih\w*)?|yumurtlama|paket\w*|dolum|kesim|mfg|prod|fiyat|skt|tett|stt|'
    r'exp)\b')
_ENGLISH_LABEL_RE = re.compile(r'exp|best|bb|use')

_PHONE_RE = re.compile(
    r'(?<!\d)(?:\+?90[\s\-]?)?(?:0?\s?[2-58]\d{2}[\s\-]?\d{3}[\s\-]?\d{2}[\s\-]?\d{2}|444[\s\-]?\d[\s\-]?\d{3})(?!\d)'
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

# Case endings and "-lı" after an allergen ("sütlü", "fındığı", "susamlı"), on folded text. A closed list, not "any
# letters": "soyadı", "Balıkesir" and "Cevizlibağ" are no allergens and "-siz" ("glutensiz") must not match. The phone
# has the same table (SmartTextAnalyzer.ALLERGENS); şeker is only here (people with diabetes ask for it).
_ALLERGEN_SUFFIX = (
    r'(?:l[ae]r)?(?:[ysn]?[iu](?:n(?:d[ae]n?|[ae]|[iu]n)?)?|n[iu]n|l[iu]|[dt][ae]n?|y?[ae]|y?l[ae])?')
_ALLERGEN_PATTERNS = tuple(
    (label, re.compile(rf'(?<![a-z0-9])(?:{stems}){_ALLERGEN_SUFFIX}(?![a-z0-9])')) for label, stems in (
        ('gluten', r'gluten|bugday|arpa|cavdar|yulaf'),
        ('süt', r'sut(?:lac|\s*toz[iu]?)?|laktoz|peynir(?:\s*alti)?|kazein(?:at)?|yogur[td]|tereyagi?'),
        ('yer fıstığı', r'yer\s*fisti[kg]'),
        ('fıstık', r'(?<!yer)(?<!yer )fisti[kg]'),
        ('fındık', r'findi[kg]|badem|ceviz|kaju'),
        ('yumurta', r'yumurta'),
        ('soya', r'soya|lesitin'),
        ('susam', r'susam|tahin'),
        ('balık', r'bali[kg]|kabuklular|kabuklu\s+(?:deniz|su)|karides|midye|kalamar|yengec|istakoz'),
        ('hardal', r'hardal'),
        ('kereviz', r'kereviz'),
        ('sülfit', r'sulfit|kukurt\s*dioksit|e\s?22[0-8]'),
        ('acı bakla', r'aci\s*bakla|lupin'),
        ('şeker', r'seker|glikoz|fruktoz|sakkaroz'),
    )
)
# The first of these after the word decides: "Süt içerir gluten içermez" still has milk.
_CONTAINS_OR_NOT_RE = re.compile(
    r'(?P<free>icermez|icermemekte|icermiyor|icermeyen|yok(?:tur)?(?![a-z])|bulunmaz|bulunmamakta|bulunmayan|'
    r'ilavesiz|ilave\s+edilmemis|eklenmemis|katilmamis|free(?![a-z]))'
    r'|icerir|icermekte|icerebilir|iceren|var(?:dir)?(?![a-z])|bulunur|bulunabilir|bulunmakta|'
    r'ihtiva|eser|iz\s+miktar|ilaveli|eklenmis')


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


_DEVICE_ID_RE = re.compile(r'^[A-Za-z0-9_.-]{1,32}$')
_SHA256_RE = re.compile(r'^[0-9a-f]{64}$')


def load_device_tokens(path):
    """REHBER_DEVICE_TOKENS_FILE: one wristband per line, `<device-id> <sha256 hex of its token>`.

    Only hashes live on the server; a stolen file does not open the API. `#` starts a comment.
    Returns {sha256_hex: device_id}; ValueError on a bad line, a repeated id or a repeated hash.
    """
    tokens, ids = {}, set()
    text = Path(path).read_text(encoding='utf-8')
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.split('#', 1)[0].strip()
        if not line:
            continue
        parts = line.split()
        if len(parts) != 2 or not _DEVICE_ID_RE.match(parts[0]) or not _SHA256_RE.match(parts[1].lower()):
            raise ValueError(f'REHBER_DEVICE_TOKENS_FILE line {number}: expected "<device-id> <sha256-hex>"')
        device, digest = parts[0], parts[1].lower()
        if device in ids or digest in tokens:
            raise ValueError(f'REHBER_DEVICE_TOKENS_FILE line {number}: device id or token used twice')
        ids.add(device)
        tokens[digest] = device
    return tokens


class CloudQuota:
    """REHBER_CLOUD_DAILY_LIMIT: scene-model calls per wristband per UTC day (0 = no limit).

    Counted when a call is sent (a timeout costs too). Over the limit the request is answered by OCR
    with "Görsel asistanın bugünkü hakkı doldu". Counters live in RAM and restart at midnight UTC and on restart.
    """

    def __init__(self, limit=None, clock=time.time):
        if limit is None:
            try:
                limit = int(os.environ.get('REHBER_CLOUD_DAILY_LIMIT', '0') or 0)
            except ValueError:
                limit = 0
        self.limit = max(0, int(limit))
        self._clock = clock
        self._lock = threading.Lock()
        self._used = {}   # key -> (day, count)

    def _today(self):
        return int(self._clock() // 86400)

    def used(self, key):
        with self._lock:
            day, count = self._used.get(key, (self._today(), 0))
            return count if day == self._today() else 0

    def allows(self, key):
        return self.limit == 0 or self.used(key) < self.limit

    def spend(self, key):
        with self._lock:
            today = self._today()
            day, count = self._used.get(key, (today, 0))
            self._used[key] = (today, (count if day == today else 0) + 1)


def _busy_wait_s():
    """REHBER_BUSY_WAIT_S: how long one extra OCR request may wait for the slot (0 = answer busy at once)."""
    try:
        return max(0.0, min(10.0, float(os.environ.get('REHBER_BUSY_WAIT_S', '3'))))
    except ValueError:
        return 3.0


class QueuedSlot:
    """A slot with a short, bounded waiting line instead of an immediate "busy".

    `capacity` requests run; at most `max_waiters` more wait up to `wait_s` seconds each and the
    rest are refused at once. Waiters hold a server thread, so the line is short and the gunicorn
    thread count leaves room for /v1/sos, which never takes a slot (Dockerfile --threads).
    """

    def __init__(self, capacity=1, max_waiters=1, wait_s=None):
        self._sem = threading.BoundedSemaphore(capacity)
        self._line = threading.BoundedSemaphore(max_waiters) if max_waiters > 0 else None
        self.wait_s = _busy_wait_s() if wait_s is None else max(0.0, float(wait_s))

    def acquire(self, blocking=True, timeout=None):
        """`blocking=False` tries once (tests, fast paths); otherwise queue for `wait_s`."""
        if self._sem.acquire(blocking=False):
            return True
        if not blocking or self.wait_s <= 0 or self._line is None or not self._line.acquire(blocking=False):
            return False
        try:
            return self._sem.acquire(timeout=self.wait_s if timeout is None else timeout)
        finally:
            self._line.release()

    def release(self):
        self._sem.release()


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


def _clip(text, limit):
    """The beginning of a longer text: up to the end of a sentence, or else of a word before the numbers that the cut would
    tear apart ("günde 3 kez en çok 8" and "50" out of "500 mg" are other doses than the printed one)."""
    if len(text) <= limit:
        return text
    window = text[:limit]
    ends = [m.end() for m in re.finditer(r'[.!?](?=\s)', window) if m.end() >= limit // 2]
    if ends:
        return window[:ends[-1]]
    end = window.rfind(' ') + 1
    for number in reversed(list(re.finditer(r'\S*\d\S*', window[:end]))):
        if end - number.end() > 40:
            break
        end = number.start()
    return window[:end].rstrip(' ,;:')


def _extract_product_headline(raw_text):
    for raw_line in (raw_text or '').replace('\r\n', '\n').replace('\r', '\n').split('\n'):
        cleaned = ' '.join(raw_line.split(WITHHELD_USAGE.split()[0])[0].split()).strip(' .,:;-')
        if len(cleaned) < 2:
            continue
        low = _tr_norm(cleaned)
        if low.startswith(('skt', 'tett', 'stt', 'exp', 'son kullanma', 'toplam', 'genel toplam', 'tel', 'tarih')):
            continue
        if re.fullmatch(r'[\d\s.,:/\-₺]+', cleaned):
            continue
        return _clip(cleaned, 80)
    return ''


def _find_allergens(text):
    """Allergen groups named in the text, except those a "... içermez" claim is about."""
    folded, accented, found = _tr_norm(text), _tr_lower(text), []
    for label, pattern in _ALLERGEN_PATTERNS:
        for match in pattern.finditer(folded):
            # "Tablo sütun başlığı" is a column, "sütün" is the milk's.
            if match.group(0).startswith('sutun') and not accented.startswith('sütün', match.start()):
                continue
            tail = re.split(r'[.,;\n]', folded[match.end():match.end() + 36], maxsplit=1)[0]
            said = _CONTAINS_OR_NOT_RE.search(tail)
            if said and said.group('free'):
                continue
            found.append(label)
            break
    return found


def _short_year_may_be_cut(value):
    """"08.20" is most likely 08.2027 with its end cut off, and "12.01" on milk is 12 January: no year to trust."""
    parts = re.split(r'\s*[./\-]\s*|\s+', value)
    return not re.fullmatch(r'\d{4}', parts[0]) and len(parts[-1]) == 2 and (parts[-1] == '20' or len(parts) == 2 and parts[-1] <= '12')


def _date_order_unclear(label, value):
    """EXP 05/03/2027 is March or May, 27-08-15 is 2015 or 2027: the label does not say, so neither is said."""
    match = re.fullmatch(r'(\d{1,2})([./\-])(\d{1,2})\2(\d{2}|\d{4})', value)
    if not match:
        return False
    first, month, last = int(match.group(1)), int(match.group(3)), int(match.group(4))
    english = bool(_ENGLISH_LABEL_RE.match(_tr_norm(label).strip()))
    if last > 99:
        return english and match.group(2) != '.' and first <= 12 and month <= 12 and first != month
    if not (20 <= first <= 40 and 1 <= month <= 12 and 1 <= last <= 31) or first == last:
        return False     # it cannot be year-month-day, or it is the same day either way
    return english or match.group(2) == '-' or last < 20


def _second_date_on_line(text, end, date):
    """Another date further on in the line without a label of its own."""
    line_end = text.find('\n', end)
    rest = text[end:line_end if line_end != -1 else len(text)]
    for match in _ANY_DATE_RE.finditer(rest):
        if _OWN_DATE_LABEL_RE.search(_tr_norm(rest[:match.start()])):
            return False
        if parse_expiry_date(' '.join(match.group(1).split())) not in (None, date):
            return True
    return False


def _expiry_labels(pattern, text):
    """The matches of an expiry label pattern that are not a street ("Gül Sk. T: 12-2025")."""
    for match in pattern.finditer(text):
        label = match.group(0)
        if re.match(r's\.?\s*k\.?\s*t', label, re.IGNORECASE) and re.match(r'\w\.?\s*\w\.?\s', label) \
                and _STREET_RE.search(text[max(0, match.start() - 30):match.start()]):
            continue
        yield match


def _find_expiry(text):
    """The date next to an expiry label, as a label_values.Finding."""
    value = first = None
    sure, clear, spans = True, True, []
    for match in _expiry_labels(_EXPIRY_RE, text):
        found = re.sub(r'\s*([./\-])\s*', r'\1', ' '.join(match.group(1).split()))   # "10.01 .2027"
        date = parse_expiry_date(found)
        end = match.end(1)
        before = _DATE_BEFORE_RE.search(text[:match.start()])
        if before:
            spans.append(before.span(1))
        doubt = (date is None or _short_year_may_be_cut(found) or before or _DATE_GOES_ON_RE.match(text, end)
                 or _PRODUCTION_BEFORE_RE.search(text[max(0, match.start() - 60):match.start()])
                 or _PRODUCTION_AFTER_RE.match(text, end)
                 or first not in (None, date))   # two boxes in view, or a label read against the wrong date
        while True:
            after = _NEXT_DATE_RE.match(text, end)
            if not after:
                break
            other = ' '.join(after.group(1).split())
            if parse_expiry_date(other) == date or not (
                    re.search(r'\d{4}', other) or re.sub(r'\d', '9', other) == re.sub(r'\d', '9', found)):
                break
            doubt, end = True, after.end(1)
        if doubt:
            sure, end = False, with_neighbours(text, end, end)[1]
        elif _date_order_unclear(match.group(0), found) or _second_date_on_line(text, end, date):
            clear = False      # every number was read; which date it is stays open, so nothing is masked
        spans.append((match.start(1), end))
        if first is None:
            value, first = found, date
    for match in _expiry_labels(_EXPIRY_THEN_PRODUCTION_RE, text):
        after = _NEXT_DATE_RE.match(text, match.end(1))
        sure = False
        spans.append((match.start(1), after.end(1) if after else match.end(1)))
    if not spans:
        spans = [m.span(1) for m in _expiry_labels(_EXPIRY_NO_DATE_RE, text)]
        sure = False
    if not spans:
        # "TETT (-18°C): 01.06.2027", "TETT PARTİ" above "01.12.2027 L336": a date near the label, but not clearly its own.
        for match in _expiry_labels(_EXPIRY_LABEL_RE, text):
            date = _ANY_DATE_RE.search(text, match.end(), match.end() + 48)
            if date and not _PRODUCTION_WORD_RE.search(text, match.end(), date.start()):
                return Finding(None, (), (), ('expiry',))
        return NOTHING
    if sure and clear:
        return Finding(value, tuple(spans), (), ())
    return Finding(None, (), () if sure else tuple(spans), ('expiry',))


def _date_of_unknown_kind(text):
    """True when a date stands on the label whose own words do not say that it is another one (made, opened, paid, ...)."""
    for match in _ANY_DATE_FORM_RE.finditer(text or ''):
        start = text.rfind('\n', 0, match.start()) + 1
        if not re.search(r'[^\W\d_]{2}', text[start:match.start()]):      # the label is the line above
            start = text.rfind('\n', 0, max(0, start - 1)) + 1
        if not _KNOWN_DATE_RE.search(_tr_norm(text[start:match.start()])):
            return True
    return False


def _printed_against(text, date):
    """How the expiry date printed in a text stands to a code's date: 'same', 'other', 'two' (two labelled dates, not both
    of them the code's) or None (no date that could be read)."""
    def same(printed):
        found = parse_expiry_date(printed)
        has_day = len(re.findall(r'\d+', printed)) + bool(re.search(r'[^\W\d_]{3}', printed)) > 2
        return (found.year, found.month) == (date.year, date.month) and (not has_day or found.day == date.day)
    labelled = {re.sub(r'\s*([./\-])\s*', r'\1', ' '.join(m.group(1).split())) for m in _expiry_labels(_EXPIRY_RE, text)}
    labelled = {printed for printed in labelled if parse_expiry_date(printed)}
    if len({parse_expiry_date(printed) for printed in labelled}) > 1 and not all(map(same, labelled)):
        return 'two'
    value = _find_expiry(text).value
    return None if not value else 'same' if same(value) else 'other'


_FINDERS = {'expiry': _find_expiry, 'price': find_price, 'dosage': find_dosage}


def _mask(text, spans):
    """The text with WITHHELD in place of each span."""
    last = len(text) + 1
    for start, end in sorted(set(spans), reverse=True):
        if end <= last:
            text, last = text[:start] + WITHHELD + text[end:], start
    return text


# A page of 20.000 digits kept the server busy for more than a minute. No label is that long.
MAX_OCR_CHARS = 8000
CUT_MARK = '\n…'      # ends a reading that was cut
CUT_NOTE = {
    'cocuk': 'Yazı çok uzundu, yalnız başına baktım.',
    'yetiskin': 'Yazı çok uzun, yalnız baş kısmına baktım.',
    'yasli': 'Yazı çok uzun, yalnız baş kısmına baktım.',
    'uzman': 'Uzun metin: yalnız baş kısmı.',
}


def bounded_text(text):
    """The first MAX_OCR_CHARS of a reading, up to the end of a line, with CUT_MARK when something was left out. Sixty digits
    in a row are a pattern on the box that Tesseract took for numbers, and no number."""
    text = re.sub(r'\d{60,}', WITHHELD, text or '')
    if not text or len(text) <= MAX_OCR_CHARS or text.endswith(CUT_MARK):
        return text
    text = text[:MAX_OCR_CHARS]
    line = text.rfind('\n')
    return text[:max(line if line > MAX_OCR_CHARS // 2 else max(line, text.rfind(' ')), 0)] + CUT_MARK      # never inside a number


def withhold_unsure(raw_text):
    """The text with every number that may be a piece of another one replaced by WITHHELD, for reading aloud."""
    text = raw_text or ''
    for find in _FINDERS.values():
        for _ in range(20):    # once one is masked the next may surface
            masked = _mask(text, find(text).doubts)
            if masked == text:
                break
            text = masked
    return text


def extract_smart_highlights(raw_text, today=None):
    """Extract high-priority blind-user fields: SKT (+expiry check), price, dosage, allergens, numbers, phone.

    'unsure': the kinds ('expiry', 'price', 'dosage') whose value was seen but may be a piece of another one, or one of
    several; they are not in the result themselves and must not be said. 'usage': 'dosage' holds only the strength, and how
    to take it was seen but not understood. 'rest': the label says more about the medicine than 'dosage' holds."""
    text = raw_text or ''
    ref_day = today if isinstance(today, datetime.date) else datetime.date.today()
    highlights = {}

    found = {kind: find(text) for kind, find in _FINDERS.items()}
    unsure = [kind for finding in found.values() for kind in finding.unsure]
    exp_str = found['expiry'].value
    if exp_str:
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

    if found['price'].value:
        highlights['price'] = found['price'].value

    phone = _PHONE_RE.search(text)
    if phone:
        highlights['phone'] = ' '.join(phone.group(0).split())

    if found['dosage'].value:
        highlights['dosage'] = found['dosage'].value

    allergens = _find_allergens(text)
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

    product = _extract_product_headline(withhold_unsure(text).replace(WITHHELD, ' '))
    if product:
        highlights['product'] = product
    if unsure:
        highlights['unsure'] = unsure

    return highlights


def _without_kinds(highlights, kinds, text=''):
    """Highlights without the given kinds ('expiry' takes its date, status and flags along, 'usage' leaves the strength).

    ('line', phrase): one printed line of the dose that the second channel did not read the same, taken out of `text`'s dose."""
    if not kinds:
        return highlights
    lines = {kind[1] for kind in kinds if isinstance(kind, tuple)}
    if lines and highlights.get('dosage'):
        dosage = find_dosage(text, skip=lines).value
        highlights = {**highlights, 'dosage': dosage} if dosage else {k: v for k, v in highlights.items() if k != 'dosage'}
    if 'usage' in kinds and highlights.get('dosage'):
        strength = split_dosage(highlights['dosage'])[0]
        highlights = {**highlights, 'dosage': strength}
        if not strength:
            kinds = (*kinds, 'dosage')
    return {k: v for k, v in highlights.items()
            if k not in kinds and not ('expiry' in kinds and k.startswith(('expiry', 'expir')))}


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


def _dose_notes(hi, withheld, profile):
    """What the listener is told about the parts of the dose that are not said."""
    kinds = (*hi.get('unsure', ()), *withheld)
    kind = 'usage' if 'usage' in kinds else 'rest' if 'rest' in kinds else None
    return [unverified_note(kind, None, 'unverified', profile)] if kind else []


def _fit(parts, limit):
    """(the whole parts that fit in the limit, joined; whether any is left out). A first part that is too long is clipped."""
    size = 0
    for i, part in enumerate(parts):
        size += len(part) + (i > 0)
        if size > limit:
            kept = ' '.join(parts[:i])
            return (kept if len(kept) >= limit // 2 else ' '.join(filter(None, [kept, _clip(part, limit - len(kept) - 1)]))), True
    return ' '.join(parts), False


SEVERAL_NOTE = {
    'yetiskin': "Başka fiyat ya da tarih de var; tamamı için 'hepsini oku' de.",
    'yasli': "Başka fiyat ya da tarih de var; tamamı için 'hepsini oku' deyin.",
}


def format_speech_text(raw_text, max_chars=800, mode='full', profile='yetiskin', today=None, withheld=()):
    """Preserve natural pauses at line/paragraph breaks and optionally lead with smart highlights.

    withheld: kinds ('expiry', 'dosage', 'price') the offline check did not confirm: never in the lead."""
    prof = parse_profile(profile)
    prof_max = PROFILES[prof]['max_chars']
    effective_max = min(max_chars, prof_max) if max_chars == 800 else max_chars
    hi = _without_kinds(extract_smart_highlights(raw_text, today=today), withheld, raw_text)
    raw_text = withhold_unsure(raw_text)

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
        lead_parts = []
        if 'expiry' in hi:
            lead_parts.append(_format_expiry_phrase(hi, profile=prof))
        if 'price' in hi:
            lead_parts.append(f"Tutar {hi['price']}." if prof != 'uzman' else f"{hi['price']}.")
        if 'dosage' in hi and norm_mode == 'summary':
            if strength_unread(raw_text):
                lead_parts.append(STRENGTH_NOTE)
            lead_parts.append(f"Doz {hi['dosage']}." if prof != 'uzman' else f"{hi['dosage']}.")
            lead_parts += _dose_notes(hi, withheld, prof)
        if 'phone' in hi:
            lead_parts.append(f"Telefon {hi['phone']}." if prof != 'uzman' else f"Tel {hi['phone']}.")
        if norm_mode == 'summary':
            headline = _clip(lines[0], 80).rstrip(',;:')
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
                parts.append(_clip(lines[1], 100))
                if len(lines) > 2 and {'price', 'expiry'}.intersection(hi.get('unsure', ())):      # "Kartlı 129,90", and "Kartsız 164,90" left out
                    parts.append('Birden çok fiyat ya da tarih var.' if prof == 'uzman' else SEVERAL_NOTE.get(prof, SEVERAL_NOTE['yetiskin']))
            # The dose is said whole or not at all; the first sentence, which has it too, may go.
            size = len(' '.join(parts))
            effective_max = min(effective_max, size if 'dosage' in hi else 260)
            if size > effective_max and headline in parts:
                parts.remove(headline)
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
            parts = [prefix.strip(), *lines] if prefix else lines
    else:
        parts = lines

    text, more = _fit(parts, effective_max)
    if more:
        if text and text[-1] not in '.!?':
            text += '.'
        text += ' Devamı var.' if prof == 'uzman' else ' Metnin devamı var. Sayfanın alt kısmını okutun.'
    return text.strip()


_INTENT_RULES = (
    # Unambiguous expiry / dose / price words first (10 Dec 2026 audit): "Bu ilaç ışığa duyarlı mı, son kullanma
    # tarihi ne?" was 'light' and the bridge answered about the room light. Only words that cannot be about the light
    # or a colour are here; the broad rules below ("ne kadar", "bozuk mu", "para") still come after light and colour.
    ('expiry', re.compile(r'\b(?:skt|tett|stt|son\s+kullanma\w*|tuketim\s+tarih\w*|tarihi\s+gec\w*)\b')),
    ('dosage', re.compile(r'\b(?:doz\w*|miligram\w*|mg|kac\s+tablet|ac\s+karn\w*|tok\s+karn\w*)\b')),
    ('price', re.compile(r'\b(?:fiyat\w*|kac\s+lira\w*|kac\s+tl|ucret\w*)\b')),
    # "Bundan ne kadar içeyim?", "Çocuğa ne kadar verilir?" (22 Dec 2026: answered with the price)
    ('dosage', re.compile(
        r'\b(?:ne\s+kadar|kac\s+(?:tane|adet|damla|kasik|olcek|puf|fis|unite|kapsul|hap|ampul|ml|cc)\w*|kacar)\s+(?:\w+\s+){0,2}'
        r'(?:ic(?:eyim|elim|ilir|ilmeli|iyor|iliyor|ecegim|ecek|meli|ebilir|erim|er|sem|sin)|yut|kullan|damlat|uygula|cigne|enjekte|surey|surul|surme|sikay|sikil|'
        r'al(?:ayim|mali|inir|inmali|acagim)|veril|vermeli)\w*|'
        r'\b(?:cocu[kg]|bebe[kg]|anne|baba|dede|nine|hasta|ogl|kizim|kizin|torun)\w*\s+(?:\w+\s+){0,2}(?:ne\s+kadar|kac)\s+(?:\w+\s+)?ver\w*|'
        r'\A(?!.*\b(?:kasa|kasiyer|taksi|sofor|garson|para|odeme)).*\bne\s+kadar\s+vereyim')),
    ('light', re.compile(r'\b(?:isik\w*|isig\w*|lamba\w*|karanlik\w*|aydinlik\w*|flas\w*)\b')),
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
        r'fistik\w*|findik\w*|yumurta\w*|soya\w*|susam\w*|seker\w*|hardal\w*|kereviz\w*|sulfit\w*|'
        r'icindekiler|icinde\s+ne|uyari\w*)\b'
    )),
    ('price', re.compile(
        r'\b(?:fiyat\w*|kac\s+lira\w*|kac\s+tl|tutar\w*|toplam\w*|'
        r'ne\s+kadar(?:a|di|dir|mis)?|kac\s+para\w*|ucret\w*|banknot\w*|para|parasi|parayi|paralar\w*)\b'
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


# --- The price of the thing that was asked for (22 Dec 2026: "Peynir kaç lira?" heard the total of the receipt, 10 of 10).
_PRICE_WORDS_RE = re.compile(
    r'(?:bu|bun(?:un|u|a|lar\w*)|burada\w*|o|onun|ona|ne|nedir|ney\w{0,4}|kac\w{0,5}|kadar\w*|lira\w*|tl|kurus\w*|para(?:si|ya|yi|dir)?|fiyat\w*|ucret\w*|tutar\w*|'
    r'tut(?:tu|mus|uyor)\w*|toplam\w*|genel|hepsi\w*|hesa[pb]\w*|fatura\w*|fis(?:i|in|te|teki|ine)?|borc\w*|ode(?:me|ye|n|r|di|yi)\w*|alisveris\w*|market\w*|'
    r'magaza\w*|kasa(?:da|daki|ya)?|etiket\w*|kutu\w*|paket\w*|urun\w*|esya\w*|sey\w*|satil\w*|satis\w*|soyle\w*|oku\w*|bak(?:ar|sana|abilir\w*)?|yaz(?:iyor|an|ili|ar)\w*|goster\w*|'
    r'ogren\w*|bil\w{0,8}|gel(?:di|mis|iyor|ecek|en)|et(?:ti|mis)|ed(?:er|iyor|ecek)|ol(?:ur|du|mus|an|arak)|mi|mu|misin|acaba|lutfen|rehber|peki|bana|benim|var|yok|icin|tane\w*|adet\w*|'
    r'kilo\w*|boy|simdi|bir|ve|ile|da|de|son|ver\w{0,8}|ist\w{0,8}|elim\w*|banknot\w*|ust(?:u|un)\w*|uzeri\w*|al(?:sam|irsam|acagim|mak|dim)|gore|gercek\w*|tam\s+olarak)\Z')
_NAME_ENDING_RE = re.compile(
    r"(?:l[ae]r)?(?:[ysn]?[iu](?:n(?:[iu]n|[dt][ae]n?|[ae])?|m)?|n?[iu]n|y?[ae]|[dt][ae](?:n|ki)?|l[iu](?:si|su)?)?\Z")
_NO_ROW_RE = re.compile(r'\b(?:g\.?toplam|toplam|tutar|odenecek|top\s?kdv|kdv|matrah|indirim|iskonto|para\s*ustu|nakit|kredi|banka|visa|asgari|taksit)\w*|[x×*]\s*\d*\s*\Z')
_TOTAL_LINE_RE = re.compile(r'\b(?:g\.?toplam|toplam|tutar\w*|odenecek|borc\w*|hesap)')


def _asked_name(question):
    """The words of a price question that name a thing: "Peynirin fiyatı ne?" -> ('peynirin',)."""
    text = re.sub(r"['’]\w+|\bşu\w{0,4}\b", ' ', _tr_lower(question))      # "şu" is no water
    return tuple(word for word in map(tr_fold, re.findall(r'[^\W\d_]{2,}', text)) if not _PRICE_WORDS_RE.match(word))


def _same_name(asked, printed):
    """Is it the same word but for a case ending: "küçüğü" and "KÜÇÜK", "su" and "SUYU", not "su" and "SUCUK"."""
    stem, longer = sorted((asked, printed), key=len)
    if len(stem) < 2 or not longer.startswith(stem[:-1]):
        return False
    last, rest = longer[len(stem) - 1], longer[len(stem):]
    return (last == stem[-1] or bool(rest) and last == {'k': 'g', 'p': 'b', 't': 'd'}.get(stem[-1])) and _NAME_ENDING_RE.match(rest) is not None


def _price_rows(text):
    """[(the words of the name, the name as printed, its amount or None when that is not sure)] of a receipt or a menu."""
    rows = []
    for line in label_values.without_leaders(text).splitlines():
        folded = tr_fold(line)
        if len(folded) != len(line):
            continue
        amounts = [m.span() for m in label_values._AMOUNT_RE.finditer(folded)]
        amounts += [m.span() for m in label_values._PLAIN_AMOUNT_RE.finditer(folded) if not any(a < m.end() and m.start() < b for a, b in amounts)]
        end = 0
        for a, b in sorted(amounts):
            name, before, end = line[end:a], folded[end:a], b
            words = tuple(re.findall(r'[a-z]+', before))
            number = re.search(r'\d[\d.,]*\d|\d', folded[a:b])
            sure = number and re.fullmatch(r'\s*(?:₺|(?:tl|try|lira))?\s*', folded[a:b][:number.start()] + folded[a:b][number.end():]) and not (
                number_is_piece(line, a + number.start(), a + number.end()) or label_values._UNIT_AFTER_RE.match(folded, b))
            if words and not _NO_ROW_RE.search(before):
                rows.append((words, ' '.join(re.findall(r"[^\W\d_]+", name)), number.group(0) + ' TL' if sure else None))
    return rows


def _named_price(text, asked):
    """(name, amount) of the row that the question named, (name, None) when it is not clear which or how much, None without one."""
    rows = _price_rows(text)
    hits = [sum(any(_same_name(word, printed) for printed in words) for word in asked) for words, _, _ in rows]
    printed = re.findall(r'[a-z]+', tr_fold(text or ''))
    if not max(hits, default=0) or not all(any(_same_name(word, other) for other in printed) for word in asked):
        return None
    found = [row for row, count in zip(rows, hits) if count == max(hits)]
    found = [row for row in found if len(row[0]) == len(asked)] or found      # "SÜT 38,50" before "SÜT TOZU 90,00"
    amounts = {row[2] and price_value(row[2]) for row in found}
    return found[0][1], found[0][2] if len(amounts) == 1 else None


def _named_price_verdict(named, first_text, second_text):
    """offline_verdicts' answer for the amount of one row."""
    first_text, second_text = label_values.without_leaders(first_text), label_values.without_leaders(normalize_ocr_numbers(second_text or ''))
    other = (_named_price(second_text, named['asked']) or (None, None))[1]
    if not other:
        return 'missing'
    if price_value(other) != price_value(named['value']):
        return 'differ'
    lost = separator_lost(named['value']) and separator_lost(other)
    return 'missing' if lost or number_is_fragment('price', named['value'], first_text) or number_is_fragment('price', other, second_text) else 'agree'


def check_named_price(named, first_text, second_text):
    """The amount of a named row as verify_critical_values reports a value (the desk bridge)."""
    status = {'agree': 'verified', 'differ': 'conflict'}.get(_named_price_verdict(named, first_text, second_text), 'unconfirmed')
    return {'kind': 'price', 'value': named['value'], 'verified': status == 'verified', 'status': status,
            'ocr_value': named['value'] if status == 'verified' else None, 'safety_critical': True}


def _only_the_total(text):
    """True when the price of the text is what everything on it costs together."""
    spans = find_price(text).spans
    line = tr_fold(text[text.rfind('\n', 0, spans[0][0]) + 1:spans[0][0]]) if spans else ''
    above = tr_fold('\n'.join(text[:spans[0][0]].splitlines()[-2:])) if spans and not re.search(r'[a-z]', line) else line
    return _TOTAL_LINE_RE.search(above) is not None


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


def answer_question(raw_text, question='', read_mode='full', profile='yetiskin', today=None, withheld=()):
    """Extract the direct question-first answer adapted for age profile, plus full structured metadata.

    withheld: as in format_speech_text."""
    prof = parse_profile(profile)
    intent = classify_question_intent(question, read_mode=read_mode)
    hi = _without_kinds(extract_smart_highlights(raw_text, today=today), withheld, raw_text)
    full_speech = format_speech_text(
        raw_text,
        mode='smart' if read_mode == 'qa' else read_mode,
        profile=prof,
        today=today,
        withheld=withheld,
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

    asked_name = _asked_name(question) if intent == 'price' else ()
    named = _named_price(raw_text, asked_name) if asked_name else None
    if named and named[1]:
        answer = f'{named[1]}.' if prof == 'uzman' else f'{named[0]}: {named[1]}.'
    elif named or intent in hi.get('unsure', ()):
        answer = f"{unverified_note(intent, None, 'unverified', prof)} {retake_hint('hold_steady', prof) or ''}".strip()
    elif intent == 'expiry':
        if 'expiry' in hi:
            answer = _format_expiry_phrase(hi, profile=prof)
            if hi.get('expiry_status') == 'valid' and prof == 'yasli':
                answer += ' Kullanım süresi uygun görünüyor.'
            elif hi.get('expiry_status') == 'valid' and prof == 'cocuk':
                answer += ' Tarihi henüz geçmemiş.'
        elif _date_of_unknown_kind(raw_text):
            answer = 'Bir tarih gördüm ama etiketini tanıyamadım; son kullanma tarihi olup olmadığını bilmiyorum.'
        else:
            answer = _with_product_fallback('Son kullanma tarihi görünmedi.')
    elif intent == 'dosage':
        parts = []
        if expired:
            parts.append(_format_expiry_phrase(hi, profile=prof))
        if 'dosage' in hi:
            if strength_unread(raw_text):
                parts.append(STRENGTH_NOTE)
            if prof == 'uzman':
                parts.append(f"{hi['dosage']}.")
            elif prof == 'yasli':
                lead = f'{product} için ' if product else ''
                parts.append(f"{lead}doz ve kullanım bilgisi: {hi['dosage']}.")
            else:
                lead = f'{product}: ' if product else ''
                parts.append(f"{lead}{hi['dosage']}.")
        else:
            parts.append(_with_product_fallback('Doz veya kullanım bilgisi görünmedi.'))
            if unknown_line(raw_text, product) and not _dose_notes(hi, withheld, prof):
                parts.append(unverified_note('rest', None, 'unverified', prof))
        answer = ' '.join(parts + _dose_notes(hi, withheld, prof))
    elif intent == 'price':
        if 'price' in hi and asked_name and _only_the_total(raw_text):
            answer = f"Yalnız toplam: {hi['price']}." if prof == 'uzman' else f"Yalnız toplamı gördüm: {hi['price']}."
        elif 'price' in hi:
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
        answer = format_speech_text(raw_text, mode='summary', profile=prof, today=today, withheld=withheld)
    else:
        answer = full_speech

    if raw_text and raw_text.endswith(CUT_MARK) and intent not in ('full', 'summary'):
        answer = f'{answer} {CUT_NOTE[prof]}'
    chunk_max = PROFILES[prof]['chunk_max_chars']
    first_sentence, _ = split_first_sentence(answer, max_chars=chunk_max)
    return {
        **({'named_price': {'asked': asked_name, 'value': named[1]}} if named and named[1] else {}),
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
    """Make a dim frame brighter: gamma by its mean, then the full range of grays. Nothing else.

    Until 21 Dec 2026 a local (Retinex-style) contrast, a blur and an edge filter followed; they also sharpened the
    noise. Mean character error on 80 dim pages of 240 (development seeds 40 / 41 of the photo pages): 0.39 / 0.47
    with them, 0.14 / 0.11 without the edge filter, 0.08 / 0.08 with the tone curve alone, 0.10 / 0.09 with
    autocontrast alone."""
    target = 152.0
    luma_c = max(14.0, min(105.0, float(mean_luma)))
    gamma = max(0.38, min(0.84, math.log(target / 255.0) / math.log(luma_c / 255.0)))
    peak = 236.0 if glare_detected else 255.0
    lut = [min(255, max(0, int(round(((i / 255.0) ** gamma) * peak)))) for i in range(256)]
    return ImageOps.autocontrast(gray.point(lut), cutoff=1)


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
        # Güvenilir kelimelerin kapsayan kutusu, 0..1 (x sağa, y aşağı), kodu çözülmüş görüntünün yönünde.
        # Çok eksenli bileklik kamerayı bu noktaya çevirir (docs/architecture/COK_EKSENLI_KAMERA.md).
        'center': [round((x0 + x1) / 2.0 / width, 4), round((y0 + y1) / 2.0 / height, 4)],
        'extent': [round((x1 - x0) / float(width), 4), round((y1 - y0) / float(height), 4)],
        'hint': hint,
    }


# --- "Yaklaş" without word boxes -------------------------------------------------------------
# Tesseract returns no words at all for very small text, so the word-box rule above never said
# "closer" (benchmark_framing.py: 83/600 closer, the rest "none"). Small text still leaves a
# signature: in narrow vertical strips, rows with many dark/light transitions form thin bands of
# similar height at a regular line pitch. Plain paper, wood grain, stripes and barcodes do not.
SMALL_TEXT_STRIP_PX = 48           # vertical strip width (text may be tilted a little; a strip is short)
SMALL_TEXT_MIN_CONTRAST = 40       # paper vs darkest ink level; less than this is no print at all
SMALL_TEXT_MIN_TRANSITIONS = 4.0   # per 100 px in a row segment: a row that touches letters
SMALL_TEXT_LINE_TRANSITIONS = 10.0  # ... and on average over a band: letters, not one wood-grain line
SMALL_TEXT_MIN_LINE_PX = 4         # thinner "lines" are grain, scratches or JPEG noise
SMALL_TEXT_CLEAN_GAP = 0.01        # between two lines at least one row this white (checks, grids have none)
SMALL_TEXT_PITCH_TOLERANCE = 0.3   # line pitch may vary this much inside one run (leading is uniform)
SMALL_TEXT_MIN_LINES = 3           # regular thin bands needed in one strip
SMALL_TEXT_MIN_STRIPS = 2          # ... and in this many strips (a text block, not one mark)
SMALL_TEXT_MAX_BLOCK_HEIGHT = 0.85  # a label far away is a block; wood grain, grids fill the frame
# Pre-flight codes a frame of tiny print on a big page also gets (mostly white, little detail).
SMALL_TEXT_DIAG_CODES = ('no_text', 'ok', 'blurry', 'overexposed')


def _strip_bands(trans_col, ink_col):
    """Runs of text-like rows in one strip: [(start_row, height, mean transitions per 100 px)]."""
    density = [t / 255.0 * 100.0 for t in trans_col]  # BOX mean of a 0/255 image: transitions per 100 px
    rows = [d >= SMALL_TEXT_MIN_TRANSITIONS and 0.02 <= ink / 255.0 <= 0.6 for d, ink in zip(density, ink_col)]
    bands, start, gap = [], None, 0
    for y, on in enumerate(rows + [False, False]):
        if on:
            if start is None:
                start = y
            gap = 0
        elif start is not None:
            gap += 1
            if gap > 1:  # one quiet row inside a letter row is allowed
                bands.append((start, y - gap - start + 1))
                start, gap = None, 0
    # A big letter row breaks into pieces where only a few ascenders cross the strip; the white
    # gap between two lines is far wider (about half a line) than such a crack (under a quarter).
    merged = []
    for y0, bh in bands:
        if merged:
            py, ph = merged[-1]
            if y0 - (py + ph) <= 0.25 * max(ph, bh):
                merged[-1] = (py, y0 + bh - py)
                continue
        merged.append((y0, bh))
    return [(y0, bh, sum(density[y0:y0 + bh]) / bh) for y0, bh in merged]


def _regular_lines(bands, ink_col, max_h):
    """[(row, height)] of the longest run of text lines: thin, letter-dense bands with a white row between, at a
    steady pitch (1.3-3.5 line heights, within SMALL_TEXT_PITCH_TOLERANCE of the run's first pitch;
    twice that pitch is a short line that does not reach this strip)."""
    thin = [(y, h) for y, h, d in bands if SMALL_TEXT_MIN_LINE_PX <= h <= max_h and d >= SMALL_TEXT_LINE_TRANSITIONS]
    best, run, pitch0 = [], [], None
    for band in thin:
        if run:
            prev = run[-1]
            pitch = band[0] - prev[0]
            ref = max(prev[1], band[1])
            gap = ink_col[prev[0] + prev[1]:band[0]]
            clean = bool(gap) and min(gap) / 255.0 <= SMALL_TEXT_CLEAN_GAP
            if pitch0 is None:
                ok = clean and 1.3 * ref <= pitch <= 3.5 * ref
            else:
                ok = clean and any(abs(pitch - k * pitch0) <= SMALL_TEXT_PITCH_TOLERANCE * pitch0 for k in (1, 2))
            if ok:
                pitch0 = pitch if pitch0 is None else pitch0
            else:
                if len(run) > len(best):
                    best = run
                run, pitch0 = [], None
        run.append(band)
    if len(run) > len(best):
        best = run
    return best


def detect_small_text(gray):
    """Framing result {'aim': 'closer', ...} when the frame holds lines of text too small to read, else None.

    Only for frames where OCR found no usable word boxes; it never overrides the word-box result.
    """
    w, h = gray.size
    if w < 120 or h < 120:
        return None
    # Ink threshold halfway between the paper (median) and the darkest level that at least a few
    # hundred pixels reach: small print is far under 1 % of the frame, so mean - k*std would sit
    # at the paper and turn the soft edges of every letter into "ink".
    hist = gray.histogram()
    total, seen, paper = w * h, 0, None
    for level, count in enumerate(hist):
        seen += count
        if paper is None and seen >= total / 2:
            paper = level
    seen, darkest = 0, None
    for level, count in enumerate(hist):
        seen += count
        if seen >= max(200, total * 0.0005):
            darkest = level
            break
    if paper is None or darkest is None or paper - darkest < SMALL_TEXT_MIN_CONTRAST:
        return None
    cut = (paper + darkest) / 2.0
    ink = gray.point(lambda v: 255 if v < cut else 0)
    trans = ImageChops.difference(ink.crop((1, 0, w, h)), ink.crop((0, 0, w - 1, h)))
    strips = max(4, w // SMALL_TEXT_STRIP_PX)
    trans_cols = trans.resize((strips, h), Image.Resampling.BOX).load()
    ink_cols = ink.crop((0, 0, w - 1, h)).resize((strips, h), Image.Resampling.BOX).load()
    max_h = max(3, int(round(FRAMING_SMALL_TEXT_RATIO * 1.6 * h)))
    heights, hit_strips, tops, bottoms = [], [], [], []
    for x in range(strips):
        ink_col = [ink_cols[x, y] for y in range(h)]
        bands = _strip_bands([trans_cols[x, y] for y in range(h)], ink_col)
        lines = _regular_lines(bands, ink_col, max_h)
        if len(lines) >= SMALL_TEXT_MIN_LINES:
            heights += [bh for _y, bh in lines]
            hit_strips.append(x)
            tops.append(lines[0][0])
            bottoms.append(lines[-1][0] + lines[-1][1])
    if len(hit_strips) < SMALL_TEXT_MIN_STRIPS:
        return None
    heights.sort()
    ratio = heights[len(heights) // 2] / float(h)
    if ratio >= FRAMING_SMALL_TEXT_RATIO:
        return None  # readable-sized lines that OCR still missed: not a "closer" problem
    x0, x1 = min(hit_strips) / strips, (max(hit_strips) + 1) / strips
    y0, y1 = min(tops) / float(h), max(bottoms) / float(h)
    if y1 - y0 > SMALL_TEXT_MAX_BLOCK_HEIGHT:
        return None  # "lines" from edge to edge: a texture, not a label seen from afar
    return {
        'aim': 'closer', 'clipped': [], 'words': 0, 'text_height_ratio': round(ratio, 4),
        'coverage': round((x1 - x0) * (y1 - y0), 3),
        'center': [round((x0 + x1) / 2, 4), round((y0 + y1) / 2, 4)],
        'extent': [round(x1 - x0, 4), round(y1 - y0, 4)],
        'hint': _FRAMING_HINTS['yetiskin']['closer'], 'source': 'lines',
    }


def small_text_view(image, max_edge=MAX_OCR_EDGE):
    """The detector's own copy: bounded grayscale, min-max stretch without clipping.

    Not prepare_for_ocr's output: its 1 % clipped autocontrast throws away tiny print (well under
    1 % of the pixels) and stretches paper noise over the whole range.
    """
    gray = image.convert('L')
    longest = max(gray.width, gray.height)
    if longest > max_edge:
        scale = max_edge / float(longest)
        gray = gray.resize((max(1, int(round(gray.width * scale))), max(1, int(round(gray.height * scale)))),
                           Image.Resampling.BILINEAR)
    return ImageOps.autocontrast(gray, cutoff=0)


def no_text_hint(reason, profile='yetiskin', framing=None):
    """Spoken hint for a frame without readable text; tiny text lines get "closer" instead of the generic one.

    "blurry" and "overexposed" count too: a big white page with a few tiny lines has low sharpness
    and a high mean, and their hints ("biraz uzaklaştır", less light) would send the user the wrong
    way. The detector needs real ink contrast, so a blown-out frame does not get here. Dark, glare
    and covered frames keep their own hints.
    """
    if reason in SMALL_TEXT_DIAG_CODES and (framing or {}).get('aim') == 'closer':
        return analyze_framing_hint(framing, profile)
    return guidance_hint(reason, profile)


def _corner_box(box):
    """(left, top, right, bottom) -> (left, top, width, height), as in parse_tesseract_tsv."""
    left, top, right, bottom = box
    return left, top, right - left, bottom - top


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


# --- Offline agreement check (no VLM): a critical number needs two OCR channels to agree -------
# Without the cloud reader a single Tesseract read used to be spoken as is (JURI_SORU_CEVAP.md,
# "çevrimdışı yolda ikinci okuyucunun olmaması"). For expiry / dose / price questions a second,
# differently prepared copy of the same frame (1.5x Lanczos, plain autocontrast, no low-light
# filter) is read in parallel; the value is spoken only when both channels give the same one.
# Chosen on development seeds 1, 3, 4, 5 of benchmark_dual_reader.py (6 of 7 wrong first reads
# caught, about 1.3 % of right ones withheld); held-out numbers: --offline-check, SAYILAR.md.
OFFLINE_CHECK_INTENTS = ('expiry', 'dosage', 'price')
# A number that is none of these three was not read the same by both channels and is left out of the text.
NUMBERS_NOTE = {
    'cocuk': 'Bazı sayıları tam okuyamadım. Bir büyüğüne sor.',
    'yetiskin': 'Bazı sayıları doğrulayamadım, bu yüzden söylemiyorum.',
    'yasli': 'Bazı sayıları doğrulayamadım, bu yüzden söylemiyorum.',
    'uzman': 'Bazı sayılar doğrulanamadı.',
}
STRENGTH_NOTE = 'Gücünü okuyamadım.'      # before the usage that is said without it
LINES_NOTE = {
    'cocuk': 'En az bir satırı doğrulayamadım, söylemiyorum. Bir büyüğüne sor.',
    'yetiskin': 'En az bir satırı doğrulayamadım, söylemiyorum.',
    'yasli': 'En az bir satırı doğrulayamadım, söylemiyorum.',
    'uzman': 'En az bir satırı doğrulayamadım, söylemiyorum.',
}
# The second channel starts with the first one for every question the text answers; it is stopped when the text turns out
# to hold no number.
SECOND_READ_INTENTS = OFFLINE_CHECK_INTENTS + ('summary', 'full', 'allergen', 'phone', 'number')
OFFLINE_SECOND_SCALE = 1.5


def second_ocr_image(image, max_edge=MAX_OCR_EDGE):
    """The second OCR channel: bounded grayscale, autocontrast, 1.5x Lanczos upscale."""
    gray = image.convert('L')
    longest = max(gray.width, gray.height)
    if longest > max_edge:
        scale = max_edge / float(longest)
        gray = gray.resize((max(1, int(round(gray.width * scale))), max(1, int(round(gray.height * scale)))),
                           Image.Resampling.BILINEAR)
    gray = ImageOps.autocontrast(gray, cutoff=1)
    return gray.resize((max(1, int(round(gray.width * OFFLINE_SECOND_SCALE))),
                        max(1, int(round(gray.height * OFFLINE_SECOND_SCALE)))), Image.Resampling.LANCZOS)


def verify_critical_values(values, ocr_text, ocr_highlights=None, parse_date=None):
    """The dual reader (scene.verify_critical_values) on Tesseract's repaired reading of the same frame.

    The OCR text is repaired first (scene.normalize_ocr_numbers: "s«T: 12.2027", "02.08 2027", "75 mgfilm", ...).
    When the repair changed it, the caller's highlights, taken from the raw text, are extracted again from the
    repaired text, so the labelled-value rules (only the SKT-labelled date, only the FİYAT-labelled amount, never
    the unit price) see the same text. The rule itself is unchanged: a value is verified only when both readers
    give the same value, digit for digit (separator repairs such as a slash read as 1/7/4 right after the SKT
    label keep every digit of the month and year; see scene.py). /v1/describe, the agent's look turns and the desk
    bridge call this.
    """
    text = ocr_text or ''
    repaired = normalize_ocr_numbers(text)
    if repaired != text:
        ocr_highlights = extract_smart_highlights(repaired) if repaired.strip() else {}
    return _verify_against_ocr(values, repaired, ocr_highlights, parse_date=parse_date)


def critical_canon(kind, value, ocr=False):
    """Comparable form of a spoken critical value (None if it does not parse). ocr: the checking channel's value,
    where a leading-zero dose ("00 mg" from "5 00 mg") is not a dose (scene._dose_pairs). How it is taken belongs to the
    dose, every word and number of it in order: "Aç karnına" is not "Tok karnına" and "haftada" is not "günde"."""
    if kind == 'dosage':
        strength, usage = split_dosage(value)
        strengths = strength_canon(strength)
        if ocr and re.search(r'(?<![\d.,])0\d', strength) or any(None in part[:2] for part in strengths):
            return None
        return (strengths, usage_canon(usage)) if strengths or usage else None
    if kind == 'expiry':
        return canon_date(value, parse_expiry_date)
    return price_value(value)


def _other_lines(text, second_text):
    """(offline_verdicts for the lines beside the dose, whether the channels differ in any): those of one that the other does
    not have. A stray piece that only the second channel read ("Lok 226174" for the lot) is not worth a word."""
    mine, theirs = ({usage_canon(line): line for line in read_dose(t).rest} for t in (text, second_text))
    verdicts = {('line', line): 'differ' for canon, line in mine.items() if canon not in theirs}
    if any(is_telling(line) for canon, line in (mine | theirs).items() if canon not in mine or canon not in theirs):
        verdicts['rest'] = 'differ'
    return verdicts, mine.keys() != theirs.keys()


def offline_verdicts(kind, first_value, second_text, today=None, first_text=None):
    """{kind: 'agree' | 'differ' | 'missing'}: does the second OCR channel give the same critical value?

    A dose has parts: {'dosage': 'agree', 'usage': 'differ'} means that both channels read the same strength and not
    the same usage, or that only one of them saw one. The strength may then be said, the usage must not. The lines of the
    label that no usage rule knows are compared one by one: ('line', phrase) is a line that the second channel does not have
    and that is not said, 'rest' that the listener must be told of such lines.

    Only the checking channel is repaired (normalize_ocr_numbers); the first value is compared as it will be spoken.
    Both channels are Tesseract, so a shared misread agrees with itself (safety review, 17 Dec). Equal values are
    still not 'agree' when the number is a fragment of a split value in either text ("2 50 mg" -> "50 mg",
    "TOPLAM: 12 50 TL" -> "12", "12 50 TL" -> "50"; first_text is the first channel's text) or when both read a
    price without its decimal mark ("3345 TL" for 33,45; the dual reader's _separator_lost rule). Those return
    'missing': the user hears "doğrulayamadım" (not verified), not "iki okumada farklı" (the readings agreed).
    """
    second_text = normalize_ocr_numbers(second_text or '')
    hi2 = extract_smart_highlights(second_text, today=today) if second_text.strip() else {}
    second = hi2.get(kind)
    if kind == 'dosage':
        other = {}
        if first_text and first_value == find_dosage(first_text).value and second:
            other, differs = _other_lines(first_text, second_text)
            if differs:
                first_value, second = (find_dosage(text, skip=None).value or '' for text in (first_text, second_text))
                if not first_value and not second:
                    return {kind: 'missing'}
        (strength, usage), (strength2, usage2) = split_dosage(first_value), split_dosage(second)
        usage_verdict = ('missing' if 'usage' in hi2.get('unsure', ()) else
                         'agree' if usage and usage_canon(usage) == usage_canon(usage2) else 'differ')
        if not strength:
            return {**other, kind: 'missing' if not second else usage_verdict}
        first_c, second_c = critical_canon(kind, strength), critical_canon(kind, strength2, ocr=True)
        verdict = 'missing' if not strength2 else 'differ' if first_c is None or first_c != second_c else 'agree'
        if verdict == 'agree' and any(number_is_fragment(kind, v, t) for v, t in ((strength, first_text), (strength2, second_text))):
            verdict = 'missing'
        if verdict != 'agree' or usage_verdict == 'agree' or not (usage or usage2 or 'usage' in hi2.get('unsure', ())):
            return {**other, kind: verdict}
        return {kind: verdict, 'usage': usage_verdict}
    if not second:
        return {kind: 'missing'}
    first_c, second_c = critical_canon(kind, first_value), critical_canon(kind, second, ocr=True)
    if first_c is None or first_c != second_c:
        return {kind: 'differ'}
    if number_is_fragment(kind, first_value, first_text) or number_is_fragment(kind, second, second_text) \
            or (kind == 'price' and separator_lost(first_value) and separator_lost(second)):
        return {kind: 'missing'}
    return {kind: 'agree'}


def _find_said(kind, text, verdicts):
    """The value of a kind in the text, without the lines of the dose that the second channel did not confirm."""
    if kind == 'dosage':
        return find_dosage(text, skip={name[1] for name in verdicts if isinstance(name, tuple)}).value
    return _FINDERS[kind](text).value


def _medicine_label(raw_text, second_text, profile, today=None):
    """compose_speech's label: is it a medicine's, and what may be said of its printed dose when the model's own sentence about it
    is not (second_text: what the model copied from the same photo)."""
    hi = extract_smart_highlights(raw_text, today=today)
    value, seen = hi.get('dosage'), {'dosage', 'usage'}.intersection(hi.get('unsure', ()))
    if not value:
        return {'medicine': bool(seen), 'note': unverified_note('usage', None, 'unverified', profile)}
    verdicts = offline_verdicts('dosage', value, second_text or '', today, first_text=raw_text)
    kinds = tuple(name for name, verdict in verdicts.items() if verdict != 'agree') + tuple(hi.get('unsure', ()))
    said = _without_kinds(hi, kinds, raw_text).get('dosage')
    notes = [f'Etikette yazan: {said}.'] if said else [unverified_note('usage', None, 'unverified', profile)]
    return {'medicine': True, 'note': ' '.join(notes + (_dose_notes(hi, kinds, profile) if said else []))}


def offline_agreement(kind, first_value, second_text, today=None, first_text=None):
    """One verdict for the whole value (offline_verdicts): a strength alone needs no usage in the other channel."""
    verdicts = offline_verdicts(kind, first_value, second_text, today, first_text)
    if kind == 'dosage' and 'usage' in verdicts and split_dosage(first_value)[1]:
        return verdicts['usage']
    if verdicts[kind] == 'agree' and any(isinstance(name, tuple) for name in verdicts):
        return 'differ'
    return verdicts[kind]


def _value_patterns(value):
    """Where a value stands in a text: "500 mg" also as "500mg", a usage also over a line's end, whole numbers only."""
    for piece in re.sub(r'\s*TL$', '', value).split(', '):
        tokens = re.findall(r'\d+|[^\W\d_]+|[^\w\s]', piece)
        if tokens:
            yield re.compile(r'(?<![\d.,])' + r'[\s.:;]*'.join(map(re.escape, tokens)) + r'(?!\d|[.,]\d)', re.IGNORECASE)


def mentions_value(text, value):
    return any(pattern.search(text or '') for pattern in _value_patterns(value))


def withhold_value(raw_text, kind):
    """The text with this kind's highlighted value replaced by WITHHELD ('usage': only how the dose is taken). A second
    expiry date or a further dose that surfaces once the first is gone is replaced too; other amounts of money are not the
    total and stay."""
    text = raw_text
    if kind == 'usage':
        spans = sorted(read_dose(text).usage_spans)
        if not spans:
            return text
        text = _mask(text, spans)
        if not re.search(r'kullan\w*(?:\s+\w+)?\s*:\s*\Z', text[:spans[0][0]], re.IGNORECASE):
            text = text[:spans[0][0]] + WITHHELD_USAGE + text[spans[0][0] + len(WITHHELD):]
        return re.sub(re.escape(WITHHELD) + r'(?:\s*' + re.escape(WITHHELD) + ')+', WITHHELD, text)
    for _ in range(20):
        masked = _mask(text, _FINDERS[kind](text).spans)
        if masked == text:
            break
        text = masked
        if kind == 'price':
            break
    return text


def withhold_lines(text, second_text, verdicts, raw_text=None):
    """A medicine's label with WITHHELD_LINE for every line about its use that the second channel did not read the same, word for
    word, or that only the second channel has. Other texts stay as they are. verdicts: what the comparison of the dose has
    confirmed or taken out already (offline_verdicts); the breaks between lines may differ. raw_text: the reading before anything
    was taken out; without its strength the text may no longer look like a medicine's label."""
    second_text = normalize_ocr_numbers(second_text or '')
    medicine = is_medicine(raw_text or text) or is_medicine(second_text)
    if not medicine:
        return text

    def words(value):
        return f" {' '.join(usage_canon(value))} "
    mine, theirs = words(normalize_ocr_numbers(text)), words(second_text)
    dose, agreed = read_dose(text), []
    compared = verdicts.get('dosage') == 'agree' == verdicts.get('usage', 'agree')
    if compared:      # with another usage the lines beside it were not compared
        agreed += dose.usage_spans + [span for line, span in zip(dose.rest, dose.rest_spans) if ('line', line) not in verdicts]
    not_mine = [(words(second_text[a:b]), is_usage) for a, b, is_usage in telling_lines(second_text, medicine) if words(second_text[a:b]) not in mine]
    spans = []
    for start, end, _ in telling_lines(text, medicine):
        line = text[start:end]
        if any(a < end and start < b for a, b in agreed) or not re.search(r'[^\W\d_]', line.replace(WITHHELD_USAGE, '').replace(WITHHELD, '')):
            continue
        pieces = [words(normalize_ocr_numbers(piece)) for piece in line.split(WITHHELD) if re.search(r'\w', piece)]
        refused = any(name[1] in ' '.join(line.split()) for name in verdicts if isinstance(name, tuple))
        if refused or not all(piece in theirs for piece in pieces) or any(words(normalize_ocr_numbers(line)) in other for other, _ in not_mine):
            spans.append((start, end))
    for start, end in reversed(spans):
        text = text[:start] + WITHHELD_LINE + text[end:]
    if not spans and any(not is_usage or compared for _, is_usage in not_mine):
        text = f'{text.rstrip()}\n{WITHHELD_LINE}'
    return re.sub(re.escape(WITHHELD_LINE) + r'(?:\s*' + re.escape(WITHHELD_LINE) + ')+', WITHHELD_LINE, text)


# Every other number of a text read aloud (22 Dec 2026: "LANTUS 300 Ü/ml" was read out of "100 Ü/ml", because only values
# that the rules above recognise were compared). A number is said when the second channel has it in the same place among
# the numbers, or next to the same word; what it stands for does not matter. Measured on the spent seeds 43, 45, 46, 47:
# of about 46.000 rightly read numbers 1,4 % are masked (lot numbers 3,5 %, all others 0,9 %), so none is exempted.
_PRINTED_NUMBER_RE = re.compile(r'\d+(?:[.,:/\-–]\d+)*')
_NUMBER_UNIT_RE = re.compile(r'\s*(%|₺|[a-zµμ]+)')
_COMPARED_UNITS = frozenset(('mg', 'mcg', 'µg', 'μg', 'g', 'gr', 'kg', 'ml', 'l', 'lt', 'iu', 'tl', 'kurus', 'kr', 'saat', 'saatte', 'gun',
                             'gunde', 'hafta', 'haftada', 'ay', 'ayda', 'yil', 'kez', 'tablet', 'kapsul', 'olcek', 'damla', 'yas'))


def _printed_numbers(text):
    """[(comparable number, unit, word before, word after, start, end)] of a text."""
    folded, out = _tr_norm(text), []
    for match in _PRINTED_NUMBER_RE.finditer(text):
        groups = tuple(re.findall(r'\d+', match.group(0)))
        marks = ''.join('.' if ch in '.,' else ch for ch in re.sub(r'\d', '', match.group(0)))
        if len(groups) > 2 or (len(groups) == 2 and len(groups[1]) == 4):
            marks = 'date'      # "08/2027" and "08.2027" are the same date
        line = folded.rfind('\n', 0, match.start()) + 1
        end = folded.find('\n', match.end())
        before = re.findall(r'[a-z]{2,}', folded[line:match.start()])
        after = re.findall(r'[a-z]{2,}', folded[match.end():end if end != -1 else len(folded)])
        unit = _NUMBER_UNIT_RE.match(folded, match.end())
        out.append(((groups, marks), unit.group(1) if unit and unit.group(1) in _COMPARED_UNITS else '',
                    before[-1] if before else '', after[0] if after else '', *match.span()))
    return out


def withhold_unconfirmed(text, second_text, confirmed=()):
    """The text with every number that the second channel did not read the same replaced by WITHHELD.

    confirmed: spans already compared as a dose, a price or a date."""
    mine, theirs = _printed_numbers(text), _printed_numbers(normalize_ocr_numbers(second_text or ''))

    def one_unit(a, b):
        return not (a[1] and b[1] and a[1] != b[1])
    same = {i + k for i, j, size in SequenceMatcher(None, [n[0] for n in mine], [n[0] for n in theirs], autojunk=False)
            .get_matching_blocks() for k in range(size) if one_unit(mine[i + k], theirs[j + k])}
    beside = {}      # a block of the page read earlier or later: the same number next to the same word
    for number in theirs:
        beside.setdefault(number[0], []).append(number)
    spans = []
    for i, number in enumerate(mine):
        start, end = number[4:]
        if i in same or any(a <= start and end <= b for a, b in confirmed) or any(
                one_unit(number, other) and (number[2] and number[2] == other[2] or number[3] and number[3] == other[3])
                for other in beside.get(number[0], ())):
            continue
        start = re.search(r'[^\W_]*\Z', text[:start]).start()      # "24K311": the whole code, not a part of it
        tail = re.match(r'[^\W_]*\d[^\W_]*', text[end:])
        spans.append((start, end + (tail.end() if tail else 0)))
    text = _mask(text, spans)
    return re.sub(re.escape(WITHHELD) + r'(?:[ \t.,/\-–]*' + re.escape(WITHHELD) + ')+', WITHHELD, text)


def apply_offline_check(qa, kind, first_value, verdict, profile='yetiskin'):
    """Same rule as the cloud dual reader: an unconfirmed critical number is not spoken at all."""
    out = {**qa, 'offline_check': verdict}
    if verdict == 'agree':
        return out
    note = unverified_note(kind, first_value, 'conflict' if verdict == 'differ' else 'unverified', profile)
    hint = retake_hint('hold_steady', profile) or ''
    answer = f'{note} {hint}'.strip()
    first_sentence, _ = split_first_sentence(answer, max_chars=PROFILES[parse_profile(profile)]['chunk_max_chars'])
    out.update({'answer': answer, 'first_sentence': first_sentence, 'verified': False})
    return out


# --- Which way up, and is it text at all? ------------------------------------------------------
# Tesseract returns text for almost any page it cannot read: for 239 of 240 labels held upside down it gave some
# (benchmark_dual_reader.py labels, seed 46, 21 Dec 2026), so "no text" never started the rotation retry and the noise
# was read aloud, wrong dates included. Its own word confidence tells the two apart: letter-weighted mean 16-68 upside
# down or on the side it cannot turn, 79-96 upright on the same labels; 24-53 on textures without any text.
# 120 labels turned by 180: 0 of 180 critical values right and 9 wrong before, 177 right and 0 wrong with the gate.
ROTATION_CONF = 70.0   # below: try the other directions; a turned reading is taken only from here on
MIN_READ_CONF = 40.0   # below, in every direction: noise ("134 mg efervanan tanter vee"), the same as no text


def reading_confidence(words):
    """Mean Tesseract confidence of the words, weighted by their letters; None without a word to judge by."""
    total = letters = 0.0
    for word in words:
        n = sum(ch.isalnum() for ch in word[5])
        if n >= 2:
            letters += n
            total += n * word[4]
    return total / letters if letters else None


class _StoppableChild:
    """subprocess.run(check=True) whose process another thread may end: stop() kills it, or keeps it from starting."""

    def __init__(self):
        self._lock = threading.Lock()
        self._process = None
        self._stopped = False

    def run(self, cmd, timeout, **kwargs):
        with self._lock:
            if self._stopped:
                raise subprocess.SubprocessError('stopped')
            self._process = process = subprocess.Popen(cmd, **kwargs)
        try:
            code = process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
            raise
        if code:
            raise subprocess.CalledProcessError(code, cmd)

    def stop(self):
        with self._lock:
            self._stopped = True
            if self._process is not None:
                self._process.kill()   # does nothing when it has already ended


class _SecondRead:
    """The second OCR channel of one request.

    start() reads the frame upright while the first channel runs; text(angle) is the reading at the angle the first
    channel settled on (read again if that is another one). close() kills a Tesseract nobody waits for any more: it
    writes into the request's temporary directory and must not outlive the request.
    """

    def __init__(self, engine, image, root, img_digest=None):
        self._engine, self._image, self._root, self._digest = engine, image, root, img_digest
        self._angle = self._child = self._future = None

    def _cached(self, angle):
        engine = self._engine
        return engine._second_cache.get((self._digest, angle)) if engine.enable_cache and self._digest else None

    def start(self, angle=0):
        if self._cached(angle) is not None:
            return
        self._angle, self._child = angle, _StoppableChild()
        self._future = self._engine._second_pool.submit(self._read, angle, self._child)

    def _read(self, angle, child):
        gray = second_ocr_image(self._image)
        return self._engine._run_tesseract(gray.rotate(angle, expand=True) if angle else gray, self._root,
                                           'ocr_second', child=child)

    def text(self, angle=0):
        """The second reading, or None when it failed (then nothing is confirmed)."""
        cached = self._cached(angle)
        if cached is not None:
            return cached
        if self._future is None or self._angle != angle:
            self.close()
            self.start(angle)
        try:
            text = bounded_text(self._future.result(timeout=30))
        except Exception:  # noqa: BLE001 - a failed second read is "missing", never a 5xx
            return None
        if self._engine.enable_cache and self._digest:
            self._engine._second_cache.put((self._digest, angle), text)
        return text

    def close(self):
        future, self._future = self._future, None
        if future is not None and not future.done():
            self._child.stop()
            if not future.cancel():
                futures_wait([future], timeout=30)


class Engine:
    def __init__(self, auto_rotate=True, tts_engine=None, piper_model=None,
                 enable_cache=True, fast_dark_reject=True, scene_describer=None, offline_check=True,
                 critical_line_reader=None):
        self.auto_rotate = auto_rotate
        # Cloud VLM tier; disabled unless REHBER_SCENE_ENABLED=1 (and per-request consent).
        self.scene = scene_describer if scene_describer is not None else make_scene_describer()
        self.tts_engine = (tts_engine or os.environ.get('REHBER_TTS_ENGINE', 'espeak')).strip().lower()
        self.piper_model = piper_model or os.environ.get('REHBER_PIPER_MODEL', '')
        self.enable_cache = enable_cache
        self.fast_dark_reject = fast_dark_reject
        self.offline_check = offline_check
        # The third reader (line_reader.py, REHBER_LINE_MODEL): it can only take a value back.
        self.line_reader = critical_line_reader if critical_line_reader is not None else line_reader.from_env()
        # Set by App: callable(spend: bool) -> bool, the per-device daily cloud quota (None = no limit).
        self.cloud_gate = None
        # One worker: the OCR slot admits one heavy request, whose second channel runs here.
        self._second_pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix='rehber-ocr2')
        self._second_cache = _BoundedLru(32)  # second-channel text by (frame digest, angle), for follow-up questions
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

    def begin_request(self):
        """Forget what this thread read for the request before: its text may be another wristband's (22 Dec 2026)."""
        self._local.reading = None

    @property
    def last_read_text(self):
        """Raw Tesseract text of this request's latest read (for the agent's §4.4 RAM memory)."""
        reading = getattr(self._local, 'reading', None)
        return reading['text'] if reading else ''

    @last_read_text.setter
    def last_read_text(self, value):
        # a new reading: no verdict carries over
        self._local.reading = {'text': value or '', 'confirmed': None, 'checks': {'verified': {}, 'unverified': {}}}

    @property
    def last_read_confirmed(self):
        """That text with every number masked that a second reader did not read the same; None when none has read it."""
        reading = getattr(self._local, 'reading', None)
        return reading['confirmed'] if reading else None

    @last_read_confirmed.setter
    def last_read_confirmed(self, value):
        if getattr(self._local, 'reading', None):
            self._local.reading['confirmed'] = value

    @property
    def last_read_checks(self):
        """The critical values of this request's latest reading that the dual reader checked: {'verified': {kind:
        value spoken}, 'unverified': {kind: 'conflict' | 'unverified'}}. Kept with the text in the agent's read memory
        so a later "Son kullanma tarihi neydi?" speaks only what was verified in that reading (safety review,
        17 Dec 2026)."""
        reading = getattr(self._local, 'reading', None)
        return reading['checks'] if reading else {'verified': {}, 'unverified': {}}

    def _note_check(self, kind, value, verified, status='unverified'):
        if getattr(self._local, 'reading', None) is None:
            self.last_read_text = ''
        checks = self.last_read_checks
        if verified and value:
            checks['verified'][kind] = value
            checks['unverified'].pop(kind, None)
        elif kind not in checks['verified']:
            checks['unverified'][kind] = status

    def _piper_voice(self):
        """The in-process voice (tts.py), or None when this server speaks through subprocesses."""
        if self.tts_engine != 'piper' or not self.piper_model or not tts.in_process_enabled():
            return None
        if not Path(self.piper_model).is_file():
            return None
        voice = tts.piper_voice(self.piper_model)
        return voice if voice.usable else None

    def warm_up_speech(self, phrases=(), speech_rate=DEFAULT_SPEECH_RATE):
        """Load the voice before anyone waits for it and keep the MP3 of the phrases said most often (create_app's
        warm-up thread). Nothing happens without the in-process voice. Returns how many phrases are ready."""
        voice = self._piper_voice()
        if voice is None or not voice.warm_up():
            return 0
        ready = 0
        for phrase in phrases:
            try:
                self.speak(phrase, speech_rate=speech_rate)
                ready += 1
            except (EngineError, ValueError):
                continue
        return ready

    def speak(self, text, speech_rate=DEFAULT_SPEECH_RATE):
        """Plain TTS: Turkish text -> 16 kHz mono MP3 (agent answers, SOS results, QR)."""
        with tempfile.TemporaryDirectory(prefix='rehber-') as directory:
            try:
                return self._synthesize_mp3(text, Path(directory), speech_rate)
            except (subprocess.SubprocessError, OSError, UnicodeDecodeError) as error:
                raise EngineError() from error

    def hold_frame(self, jpeg):
        """The decoded photo, kept for this thread's next _decode_jpeg of the same bytes (barcode first, then text)."""
        image = self._decode_jpeg(jpeg)
        self._local.frame = (jpeg, image)
        return image

    def drop_frame(self):
        self._local.frame = None

    def _decode_jpeg(self, jpeg):
        held = getattr(self._local, 'frame', None)
        self._local.frame = None
        if held is not None and held[0] is jpeg:
            return held[1]
        try:
            with Image.open(io.BytesIO(jpeg)) as source:
                if source.format != 'JPEG' or source.width * source.height > 8_000_000:
                    raise ValueError('image')
                source.load()
                return ImageOps.exif_transpose(source).convert('RGB')
        except (UnidentifiedImageError, OSError, Image.DecompressionBombError,
                Image.DecompressionBombWarning) as error:
            raise ValueError('image') from error

    def _run_tesseract(self, prepped_gray, root, tag='ocr', with_words=False, child=None):
        # Uncompressed BMP writes in ~1 ms vs 80-250 ms for PNG zlib compression.
        img_path = root / f'{tag}.bmp'
        out_base = root / tag
        # dpi 0: no resolution in the header, so Tesseract estimates it from the text as it does for PNG. PIL's
        # default 96 dpi is trusted by Tesseract and made it answer "Empty page!!" for clean, readable frames
        # (8 Dec 2026; the 180-degree retry below then returned mirrored garbage).
        prepped_gray.save(img_path, format='BMP', dpi=(0, 0))
        cmd = ['tesseract', str(img_path), str(out_base), '-l', 'tur+eng', '--oem', '1', '--psm', '3']
        if with_words:
            # Same recognition pass, two renderers: plain text + word boxes for the framing coach.
            cmd += ['txt', 'tsv']
        quiet = {'stdout': subprocess.DEVNULL, 'stderr': subprocess.DEVNULL,
                 'env': {**os.environ, 'OMP_THREAD_LIMIT': '1'}}
        if child is None:
            subprocess.run(cmd, check=True, timeout=25, **quiet)
        else:
            child.run(cmd, timeout=25, **quiet)
        txt_path = root / f'{tag}.txt'
        text = txt_path.read_text(encoding='utf-8') if txt_path.exists() else ''
        if not with_words:
            return text
        tsv_path = root / f'{tag}.tsv'
        words = parse_tesseract_tsv(tsv_path.read_text(encoding='utf-8')) if tsv_path.exists() else []
        return text, words

    def _synthesize_mp3(self, text, root, speech_rate=DEFAULT_SPEECH_RATE):
        # Spoken Turkish, not written: "500 mg" -> "beş yüz miligram", "12.2027" -> "Aralık iki bin yirmi yedi"
        # (tr_speech.py; scripts/tests/eval_tts_turkish.py measured the Whisper word error 24.8 % -> 11.8 %).
        spoken = tr_speech.normalize(text) or text
        # By what is said, not by how it was written: "500 mg" and "500mg" are one entry.
        cache_key = (spoken, int(speech_rate), self.tts_engine, _audio_gain())
        if self.enable_cache:
            cached = self._audio_cache.get(cache_key)
            if cached is not None:
                return cached
        audio, late = None, False
        try:
            audio = self._speak_in_process(spoken, root, speech_rate)
        except tts.SpeechTimeout:
            late = True   # 15 s are gone already: the quick robotic voice, not a second Piper
            LOG.error('in-process voice timed out; falling back to espeak-ng')
        if audio is None:
            audio = self._encode_with_ffmpeg(self._speak_with_tools(spoken, root, speech_rate, piper=not late), root)
        if not 0 < len(audio) <= MAX_AUDIO:
            raise ValueError('text_too_long')
        if self.enable_cache and len(text) <= 240 and not late:   # next time the natural voice again
            self._audio_cache.put(cache_key, audio)
        return audio

    def _speak_in_process(self, spoken, root, speech_rate):
        """MP3 from the voice this process holds (tts.py), or None: the caller starts the command-line tools."""
        voice = self._piper_voice()
        if voice is None:
            return None
        length_scale = round(max(0.5, min(1.8, DEFAULT_SPEECH_RATE / float(speech_rate))), 2)
        try:
            samples, rate = voice.samples(spoken, length_scale)
        except tts.SpeechTimeout:
            raise
        except tts.SpeechUnavailable as error:
            if error.reason != 'not_loaded':   # that one is logged once, where it happens
                LOG.error('in-process voice: %s; starting the command-line voice', error.reason)
            return None
        audio = tts.encode_mp3(tts.wrist_pcm(samples, rate, float(_audio_gain())))
        if audio is None:   # no libmp3lame
            speech_wav = root / 'speech.wav'
            speech_wav.write_bytes(tts.wav_bytes(samples, rate))
            audio = self._encode_with_ffmpeg(speech_wav, root)
        return audio

    def _speak_with_tools(self, spoken, root, speech_rate, piper=True):
        """WAV file from the `piper` command, else espeak-ng: a process per sentence, the path before 20 Dec 2026."""
        speech_txt = root / 'speech.txt'
        speech_wav = root / 'speech.wav'
        speech_txt.write_text(spoken, encoding='utf-8')
        voiced = False
        if piper and self.tts_engine == 'piper' and self.piper_model and Path(self.piper_model).is_file():
            length_scale = max(0.5, min(1.8, DEFAULT_SPEECH_RATE / float(speech_rate)))
            try:
                with speech_txt.open('rb') as stdin_file:
                    subprocess.run(
                        ['piper', '--model', self.piper_model, '--length_scale', f'{length_scale:.2f}',
                         '--noise_scale', '0.45', '--noise_w', '0.6', '--sentence_silence', '0.15',
                         '--output_file', str(speech_wav)],
                        check=True, timeout=15, stdin=stdin_file,
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                voiced = True
            except (subprocess.SubprocessError, OSError):
                # A missing binary or a crashed voice must not silence the wristband: robotic beats nothing.
                LOG.error('piper failed; falling back to espeak-ng')
        if not voiced:
            subprocess.run(
                ['espeak-ng', '-v', 'tr', '-s', str(int(speech_rate)), '-f', str(speech_txt),
                 '-w', str(speech_wav)],
                check=True, timeout=10, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        with wave.open(str(speech_wav), 'rb') as wav:
            if wav.getnframes() / wav.getframerate() > 60:
                raise ValueError('text_too_long')
        return speech_wav

    def _encode_with_ffmpeg(self, speech_wav, root):
        speech_mp3 = root / 'speech.mp3'
        # One thread each: container caps PIDs at 64 and CPU at 2.
        subprocess.run(
            # -y: a streamed reading speaks several pieces in one folder, and without it ffmpeg keeps the old file
            # and still exits with 0 (the same sentence would be heard again).
            ['ffmpeg', '-nostdin', '-y', '-v', 'error', '-filter_threads', '1',
             '-i', str(speech_wav), '-threads', '1',
             '-ar', '16000', '-ac', '1', '-codec:a', 'libmp3lame', '-b:a', '32k',
             # 80 Hz high-pass (rumble the wrist speaker cannot play), a small 3 kHz presence lift for
             # intelligibility, then the configured gain. tts.wrist_pcm is the same chain in numpy.
             '-af', f'highpass=f=80,equalizer=f=3000:t=o:w=1:g=2.5,volume={_audio_gain()}',
             '-write_xing', '0', '-id3v2_version', '0',
             str(speech_mp3)],
            check=True, timeout=10, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return speech_mp3.read_bytes()

    def _extract_raw_text(self, image, diag, root, img_digest=None, stage_cb=None, second=None):
        """Run pre-flight gate, low-light/glare prep, OCR cache, and auto-rotate.

        meta: 'angle' is how far the frame was turned (PIL rotate) before Tesseract read it, 'layout' where the words
        stand in it (line_reader.value_line_image). `second`: the running second channel; it stops when the frame has
        to be read in other directions."""
        if self.fast_dark_reject and should_fast_reject(image, diag):
            # A few lines of tiny print on a big empty page also look like "empty blur" (low
            # sharpness, little contrast): say "closer" for them instead of "farther, hold steady".
            framing = (detect_small_text(small_text_view(image))
                       if diag['code'] in SMALL_TEXT_DIAG_CODES else None)
            return '', {'low_light_enhanced': False, 'glare_compensated': False, 'ocr_cache_hit': False,
                        'framing': framing}

        if self.enable_cache and img_digest is not None:
            cached = self._ocr_cache.get(img_digest)
            if cached is not None:
                raw_text, meta = cached
                self.last_read_text = raw_text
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
        # None: text without word boxes, nothing to judge it by (taken as it is).
        conf = reading_confidence(words) if raw_text.strip() else 0.0
        framing = analyze_framing(words, prepped.width, prepped.height, gray=prepped) if raw_text.strip() else None
        angle = 0
        if conf is not None and conf < ROTATION_CONF:
            if framing is None and diag['code'] in SMALL_TEXT_DIAG_CODES:
                framing = detect_small_text(small_text_view(image))  # no word boxes: tiny text lines -> "closer"
            small_text = (framing or {}).get('source') == 'lines'
            if self.auto_rotate and not small_text and diag['code'] not in ('dark', 'overexposed', 'covered'):
                if second is not None:
                    second.close()   # it reads the frame in the direction that has just failed
                turned = self._read_turned(prepped, root)
                if turned[0] >= ROTATION_CONF and turned[0] > conf:
                    conf, angle, raw_text, words = turned
                    back = [(*_corner_box(line_reader.unrotated_box(
                        (w[0], w[1], w[0] + w[2], w[1] + w[3]), prepped.size, angle)), w[4], w[5]) for w in words]
                    framing = analyze_framing(back, prepped.width, prepped.height, gray=prepped)
            if conf < MIN_READ_CONF:
                raw_text, words = '', []
                if not small_text:
                    framing = None   # the direction of a few noise "words" says nothing
        raw_text = bounded_text(raw_text)
        size = (prepped.height, prepped.width) if angle in (90, 270) else prepped.size
        words, size, turn = line_reader.upright_words(words, size)
        prep_meta = {**prep_meta, 'framing': framing, 'angle': angle,
                     'layout': {'words': words, 'size': size, 'angle': (angle + turn) % 360}}

        if self.enable_cache and img_digest is not None:
            self._ocr_cache.put(img_digest, (raw_text, prep_meta))
        self.last_read_text = raw_text
        return raw_text, {**prep_meta, 'ocr_cache_hit': False}

    def _read_turned(self, prepped, root):
        """(confidence, angle, text, words) of the best reading of the turned frame."""
        def read(angle):
            text, words = self._run_tesseract(prepped.rotate(angle, expand=True), root, f'ocr_{angle}',
                                              with_words=True)
            return (reading_confidence(words) or 0.0) if text.strip() else 0.0, angle, text, words

        # 180 deg (upside-down) is by far the most common rotation; it also covers the quarter turn Tesseract cannot
        # turn back by itself.
        best = read(180)
        if best[0] < ROTATION_CONF:
            # Check 90 and 270 deg in parallel across the container's 2 CPUs.
            with ThreadPoolExecutor(max_workers=2) as pool:
                best = max(best, *pool.map(read, (90, 270)), key=lambda reading: reading[0])
        return best

    def _scene_status(self, cloud_consent):
        """Why the scene model may or may not be asked: 'ok', 'no_consent', 'quota' or the describer's status."""
        if not cloud_consent:
            return 'no_consent'
        status = self.scene.status()
        if status == 'ok' and self.cloud_gate is not None and not self.cloud_gate(False):
            return 'quota'
        return status

    def _second_read(self, image, root, img_digest=None):
        return _SecondRead(self, image, root, img_digest)

    @staticmethod
    def _second_text(second, meta):
        """The second channel's text: a _SecondRead, or the text itself."""
        return second.text((meta or {}).get('angle', 0)) if isinstance(second, _SecondRead) else second

    def _line_contradicts(self, kind, value, image, meta):
        """The third reader (line_reader.py) on the printed line of a value the other two agree on. No model, no
        place or no confident reading: False, the value stands as before."""
        layout = (meta or {}).get('layout')
        if image is None or not layout or not self.line_reader.available():
            return False
        for part in value.split(', ') if kind == 'dosage' else (value,):
            if line_reader.can_contradict(kind, part):
                line = line_reader.value_line_image(image, layout, part)
                if line is not None and line_reader.contradicts(kind, part, *self.line_reader.read(line)):
                    return True
        return False

    def _critical_verdicts(self, kind, value, raw_text, second_text, image, meta, today):
        """offline_verdicts for one value of the first channel, with the third reader's; the read memory hears it too."""
        verdicts = offline_verdicts(kind, value, second_text, today, first_text=raw_text)
        if verdicts[kind] == 'agree' and self._line_contradicts(kind, value, image, meta):
            verdicts = {kind: 'differ'}
        said = split_dosage(value)[0] if 'usage' in verdicts else _find_said(kind, raw_text, verdicts) or value
        self._note_check(kind, said, verdicts[kind] == 'agree', 'conflict' if verdicts[kind] == 'differ' else 'unverified')
        return verdicts

    def _confirm(self, raw_text, second, today, image=None, meta=None):
        """(text, verdicts): the reading as the second channel confirms it, and what it says about each critical kind.

        In the text every dose, price and date that is not confirmed, and every other number the second channel did not
        read the same, is WITHHELD. Kinds that were seen and not understood are 'missing'. A text without any number,
        usage or medicine does not wait for the second channel. Lines of a medicine's label: withhold_lines."""
        hi = extract_smart_highlights(raw_text, today=today)
        verdicts = {kind: 'missing' for kind in hi.get('unsure', ())}
        text = withhold_unsure(raw_text)
        if not re.search(r'\d', raw_text) and not any(hi.get(kind) for kind in OFFLINE_CHECK_INTENTS) and not is_medicine(raw_text):
            self.last_read_confirmed = text
            return text, verdicts
        second_text = self._second_text(second, meta) or ''
        while True:
            kinds = [k for k in OFFLINE_CHECK_INTENTS if hi.get(k) and k not in verdicts]
            if not kinds:
                break
            for kind in kinds:
                found = self._critical_verdicts(kind, hi[kind], raw_text, second_text, image, meta, today)
                verdicts.update(found)
                for name in found:
                    if found[name] != 'agree' and name in (*OFFLINE_CHECK_INTENTS, 'usage'):
                        text = withhold_value(text, name)
            hi = extract_smart_highlights(text, today=today)      # a value may surface once another one is gone
            verdicts = {**{kind: 'missing' for kind in hi.get('unsure', ())}, **verdicts}
        text = withhold_lines(text, second_text, verdicts, raw_text)
        confirmed = [span for kind, verdict in verdicts.items() if verdict == 'agree' for span in _FINDERS[kind](text).spans]
        if verdicts.get('dosage') == 'agree':
            dose = read_dose(text)
            confirmed += [span for line, span in zip(dose.rest, dose.rest_spans) if ('line', line) not in verdicts]
        text = withhold_unconfirmed(text, second_text, confirmed)
        agreed = self.last_read_checks['verified']
        for kind in OFFLINE_CHECK_INTENTS:      # with a number gone another amount could now look like the price
            left = _find_said(kind, text, verdicts)
            if kind == 'dosage' and verdicts.get('usage', 'agree') != 'agree':
                left = split_dosage(left)[0]      # only the strength was confirmed
            if left and (verdicts.get(kind) != 'agree' or left != agreed.get(kind)):
                verdicts[kind], text = 'missing', withhold_value(text, kind)
                agreed.pop(kind, None)
                self._note_check(kind, None, False)
        self.last_read_confirmed = text
        return text, verdicts

    def _offline_checked(self, qa, raw_text, second, prof, today, image=None, meta=None, rebuild=None):
        """Apply the agreement rule to an answer: no number in it is spoken on one reading alone.

        second: the _SecondRead of this frame (or the second channel's text). When the value the question asked for is
        not confirmed, the answer says so and nothing else. Otherwise the answer and its fields (full_text, highlights)
        are built again from the confirmed text: rebuild(text, withheld_kinds) returns them as answer_question does."""
        kind, asked = qa.get('intent'), None
        text, verdicts = self._confirm(raw_text, second, today, image, meta)
        withheld = tuple(k for k, verdict in verdicts.items() if verdict != 'agree')
        if kind in OFFLINE_CHECK_INTENTS and kind in verdicts:
            asked = verdicts[kind]
        fields = rebuild(text, withheld) if rebuild is not None else {}
        named = qa.get('named_price')
        if named:
            asked = _named_price_verdict(named, raw_text, self._second_text(second, meta))
            if asked == 'agree' and (fields.get('named_price') or {}).get('value') != named['value']:
                asked = 'missing'
        checked = {**qa, **fields}
        if kind in ('phone', 'number'):
            number = extract_smart_highlights(raw_text, today=today).get(kind)
            asked = 'differ' if number and extract_smart_highlights(text, today=today).get(kind) != number else None
        if asked is not None and asked != 'agree':
            return apply_offline_check(checked, kind, None, asked, prof)
        answer, verdict = self._with_notes(checked.get('answer', ''), qa.get('answer', ''), raw_text, verdicts, prof, today,
                                           lost_line=kind in ('full', 'summary') and WITHHELD_LINE in text)
        if verdict is None:
            return {**checked, 'offline_check': asked} if asked else checked
        first_sentence, _ = split_first_sentence(answer, max_chars=PROFILES[prof]['chunk_max_chars'])
        return {**checked, 'answer': answer, 'first_sentence': first_sentence, 'offline_check': verdict,
                **({} if verdict == 'agree' else {'verified': False})}

    def _checked_speech(self, raw_text, speech, rebuild, second, prof, today, image=None, meta=None):
        """(speech, verdict): a longer text with every unconfirmed number WITHHELD and the kinds of them named at the end.
        verdict: None when the speech names no critical value and lost no number, 'agree', else the worst one."""
        text, verdicts = self._confirm(raw_text, second, today, image, meta)
        withheld = tuple(k for k, verdict in verdicts.items() if verdict != 'agree')
        return self._with_notes(rebuild(text, withheld), speech, raw_text, verdicts, prof, today, lost_line=WITHHELD_LINE in text)

    @staticmethod
    def _with_notes(speech, before, raw_text, verdicts, prof, today, lost_line=False):
        """(speech + what was left out of it, verdict); `before`: the speech as the first channel alone would have it.
        lost_line: it is a label read aloud, without a line that was not confirmed."""
        hi = extract_smart_highlights(raw_text, today=today)
        named = {}
        for kind, verdict in verdicts.items():
            if kind == 'rest' or isinstance(kind, tuple):
                continue      # _dose_notes has told of them, where the dose is said
            value = split_dosage(hi.get('dosage'))[1] if kind == 'usage' else hi.get(kind)
            pieces = not value and WITHHELD in speech and _FINDERS['dosage' if kind == 'usage' else kind](raw_text).doubts
            if pieces or value and mentions_value(before, value):
                named[kind] = verdict
        lost = WITHHELD in speech.replace(WITHHELD_LINE, '')
        lost_line = lost_line and unverified_note('rest', None, 'unverified', prof) not in speech
        if not named and not lost and not lost_line:
            return speech, None
        notes = [unverified_note(k, None, 'conflict' if verdict == 'differ' else 'unverified', prof)
                 for k, verdict in named.items() if verdict != 'agree']
        if 'usage' in named and any(unverified_note('usage', None, s, prof) in speech for s in ('conflict', 'unverified')):
            notes = [note for note in notes if note not in (unverified_note('usage', None, s, prof) for s in ('conflict', 'unverified'))]
            if not notes and not lost_line:
                return speech, named['usage']
        if lost and not notes:
            notes = [NUMBERS_NOTE[prof]]
        if lost_line:
            notes.append(LINES_NOTE[prof])
        if not notes:
            return speech, 'agree'
        notes = list(dict.fromkeys(notes)) + [retake_hint('hold_steady', prof) or '']
        return ' '.join(filter(None, [speech, *notes])), 'differ' if lost_line or lost and not named or 'differ' in named.values() else 'missing'

    def _extract_text(self, image, diag, root, read_mode='full', question='', profile='yetiskin',
                      img_digest=None, today=None):
        checked = self.offline_check and not (self.fast_dark_reject and should_fast_reject(image, diag))
        intent = classify_question_intent(question, read_mode=read_mode)
        with closing(self._second_read(image, root, img_digest)) as second:
            if checked and intent in SECOND_READ_INTENTS:
                second.start()
            raw_text, meta = self._extract_raw_text(image, diag, root, img_digest=img_digest, second=second)
            if not raw_text.strip():
                return '', meta, None
            if question:
                def answer(text, withheld=()):
                    return answer_question(text, question=question, read_mode=read_mode, profile=profile, today=today,
                                           withheld=withheld)
                qa = answer(raw_text)
                if checked:
                    qa = self._offline_checked(qa, raw_text, second, parse_profile(profile), today, image, meta, answer)
                return qa['answer'], {**meta, 'offline_check': qa.get('offline_check')}, qa

            def speech(text, withheld=()):
                return format_speech_text(text, mode=read_mode, profile=profile, today=today, withheld=withheld)
            formatted, verdict = speech(raw_text), None
            if checked:
                formatted, verdict = self._checked_speech(raw_text, formatted, speech, second, parse_profile(profile),
                                                          today, image, meta)
            meta = {**meta, 'offline_check': verdict}
        framing = meta.get('framing')
        if framing and framing.get('aim') != 'ok' and formatted:
            hint = analyze_framing_hint(framing, profile)
            if hint and hint not in formatted:
                formatted = f'{formatted} {hint}'
        return formatted, meta, None

    def read_beside_code(self, jpeg, today=None):
        """The texts that the two Tesseract channels read in a photo whose code has a date, () when there is none. It is
        kept for the read memory like every other reading."""
        self.last_read_text = ''
        try:
            image = self._decode_jpeg(jpeg)
            digest = hashlib.sha256(jpeg).digest()
            with (tempfile.TemporaryDirectory(prefix='rehber-') as directory,
                  closing(self._second_read(image, Path(directory), digest)) as second):
                if self.offline_check:
                    second.start()
                raw_text, meta = self._extract_raw_text(image, diagnose_image(image), Path(directory), img_digest=digest,
                                                        second=second)
                if not raw_text.strip():
                    return ()
                if not self.offline_check:
                    return (raw_text,)
                second_text = self._second_text(second, meta) or ''
                self._confirm(raw_text, second_text, today, image, meta)
                return raw_text, normalize_ocr_numbers(second_text)
        except (subprocess.SubprocessError, OSError, UnicodeDecodeError):
            return ()      # the code's date does not need the text

    def _build_telemetry(self, diag, low_light_enhanced=False, intent=None, profile='yetiskin', cache_hit=False,
                         framing=None, offline_check=None):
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
        if offline_check:   # /v1/read*: the answer is only sound, the verdict goes in a header
            data['offline_check'] = offline_check
        if framing:
            data['aim'] = framing.get('aim', 'ok')
            data['framing'] = {k: framing[k] for k in ('aim', 'clipped', 'words', 'text_height_ratio', 'coverage',
                                                       'center', 'extent')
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
                   cloud_consent=False, today=None, precomputed=None, instructions='', vlm_max_edge=None,
                   context=''):
        """Dual reader: the VLM call runs in a worker thread while Tesseract runs here.

        Never raises because of the cloud tier: any VLM failure returns the OCR answer with a
        short Turkish note (`source='ocr-fallback'`). Only an OCR subprocess failure with no
        VLM answer raises EngineError, exactly as the existing OCR endpoints do.

        The wristband's agent look turns (TELEFONSUZ_AJAN.md §4.11) may add the user's standing
        `instructions` (after the scene rules) and, in the fast answer speed, a smaller `vlm_max_edge`
        for Gemma only: Tesseract still reads the full frame, so numbers are verified as before. `context` (§4.13:
        the conversation and the closest memory items) helps Gemma with "bunun", "peki ya rengi"; a number it takes
        from there is not in this frame's OCR, so the second reader still keeps it unsaid.
        """
        prof = parse_profile(profile)
        detail = wants_detail(question)
        quality_reject = self.fast_dark_reject and should_fast_reject(image, diag)
        status = self._scene_status(cloud_consent)
        if status == 'ok' and quality_reject:
            status = 'skipped_quality'  # pitch-black / covered lens: nothing worth paying for

        future = None
        t_vlm0 = time.perf_counter()
        if status == 'ok':
            vlm_jpeg, _ = prepare_vlm_jpeg(image, max_edge=vlm_max_edge or VLM_MAX_EDGE)
            if self.cloud_gate is not None:
                self.cloud_gate(True)  # the call is sent now: it counts even if it times out
            future = self.scene.submit(vlm_jpeg, question=question, profile=prof, detail=detail,
                                       **({'instructions': instructions} if instructions else {}),
                                       **({'context': context} if context else {}))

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
            for c in checked:   # the third reader may take back what Gemma and Tesseract agree on
                if (c.get('verified') and c.get('kind') in OFFLINE_CHECK_INTENTS
                        and self._line_contradicts(c['kind'], c.get('ocr_value') or c['value'], image, meta)):
                    c.update(verified=False, status='conflict')
            for c in checked:   # what the read memory may repeat later: only the verified, spoken values
                if c.get('kind') in OFFLINE_CHECK_INTENTS:
                    self._note_check(c['kind'], c.get('value'), bool(c.get('verified')),
                                     'conflict' if c.get('status') == 'conflict' else 'unverified')
            composed = compose_speech(
                scene, checked, profile=prof, detail=detail, quality_code=diag['code'],
                format_expiry=lambda value: _verified_expiry_phrase(value, prof, today),
                parse_date=parse_expiry_date, label=_medicine_label(raw_text, scene['visible_text'], prof, today),
            )
            if has_text and self.offline_check:   # Gemma is the second reader here: what it did not read the same is left out
                text, sure = withhold_unsure(raw_text), {c['kind'] for c in checked if c['verified']}
                for kind in OFFLINE_CHECK_INTENTS:
                    if kind not in sure:
                        text = withhold_value(text, kind)
                if any(c.get('usage') not in (None, 'rest') for c in checked):
                    text = withhold_value(text, 'usage')
                text = withhold_unconfirmed(text, scene['visible_text'], [
                    span for kind in sure.intersection(OFFLINE_CHECK_INTENTS) for span in _FINDERS[kind](text).spans])
                self.last_read_confirmed = text
                base['highlights'] = extract_smart_highlights(text, today=today)
                base['full_text'] = format_speech_text(text, mode='smart', profile=prof, today=today)
            expired = bool(base['highlights'].get('expired')) or any(
                c['kind'] == 'expiry' and c['verified'] and _expiry_highlight(c['value'], today).get('expired')
                for c in checked
            )
            return {
                **base,
                'ok': True,
                'source': 'vlm+ocr' if _has_usable_text(raw_text) else 'vlm',
                'speech': composed['speech'],
                'hazards': composed['hazards'],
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

            def answer(text, withheld=()):
                return answer_question(text, question=question, read_mode=mode, profile=prof, today=today,
                                       withheld=withheld)
            qa = answer(raw_text)
            if self.offline_check:   # one reader is left: its numbers need the second channel, as in ask()
                with (tempfile.TemporaryDirectory(prefix='rehber-') as directory,
                      closing(self._second_read(image, Path(directory), img_digest)) as second):
                    qa = self._offline_checked(qa, raw_text, second, prof, today, image, meta, answer)
            fallback.update(highlights=qa['highlights'], full_text=qa['full_text'], expired=qa['expired'])
            if 'offline_check' in qa:
                fallback['offline_check'] = qa['offline_check']
            return {**fallback, 'ok': True, 'speech': f"{note} {qa['answer']}".strip(), 'retake_advice': 'none'}
        reason = diag['code'] if diag['code'] != 'ok' else 'no_text'
        hint = no_text_hint(reason, prof, meta.get('framing'))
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
        for key in ('error', 'diagnosis', 'hint', 'offline_check'):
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
                 want_audio=False, cloud_consent=False, today=None, instructions='', vlm_max_edge=None, context=''):
        """Open-ended scene description (/v1/describe) with OCR dual-reader verification."""
        t0 = time.perf_counter()
        self.last_read_text = ''
        prof = parse_profile(profile)
        rate = parse_speech_rate(speech_rate, profile=prof)
        img_digest = hashlib.sha256(jpeg).digest()
        image = self._decode_jpeg(jpeg)
        t_dec = time.perf_counter()
        diag = diagnose_image(image, profile=prof)
        out = self._run_scene(image, diag, img_digest, question=question, profile=prof,
                              cloud_consent=cloud_consent, today=today, instructions=instructions,
                              vlm_max_edge=vlm_max_edge, context=context)
        return self._finish_scene(out, 'scene', diag, prof, rate, want_audio, t0, t_dec)

    def ask(self, jpeg, question='', read_mode='smart', profile='yetiskin',
            speech_rate=None, want_audio=False, guidance_audio=False, today=None,
            cloud_consent=False, instructions='', vlm_max_edge=None, context=''):
        """Fast question-routed visual Q&A returning structured JSON (+ optional MP3)."""
        t0 = time.perf_counter()
        self.last_read_text = ''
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
        scene_status = self._scene_status(cloud_consent)

        # OCR path (with pre-flight reject & OCR text cache). Closing the second channel on every way out ends its
        # Tesseract instead of waiting for it (no text, a cloud answer, no critical value).
        with (tempfile.TemporaryDirectory(prefix='rehber-') as directory,
              closing(self._second_read(image, Path(directory), img_digest)) as second):
            root = Path(directory)
            checked = self.offline_check and not (self.fast_dark_reject and should_fast_reject(image, diag))
            try:
                if scene_status == 'ok' and is_open_scene_question(question, intent):
                    # Free-form visual question: VLM + OCR in parallel (dual reader).
                    out = self._run_scene(image, diag, img_digest, question=question, profile=prof,
                                          cloud_consent=True, today=today, instructions=instructions,
                                          vlm_max_edge=vlm_max_edge, context=context)
                    if out['ok']:
                        return self._finish_scene(out, intent, diag, prof, rate, want_audio, t0, t_dec)
                    raw_text, meta = out['raw_text'], out['meta']  # no answer: legacy no-text path
                else:
                    if checked and intent in SECOND_READ_INTENTS:
                        second.start()
                    raw_text, meta = self._extract_raw_text(image, diag, root, img_digest=img_digest, second=second)
                    if (scene_status == 'ok' and not _has_usable_text(raw_text)
                            and not (self.fast_dark_reject and should_fast_reject(image, diag))):
                        # OCR found no usable text on a well-exposed frame: ask the VLM.
                        ocr_ms = round((time.perf_counter() - t_dec) * 1000, 1)
                        out = self._run_scene(image, diag, img_digest, question=question, profile=prof,
                                              cloud_consent=True, today=today, precomputed=(raw_text, meta),
                                              instructions=instructions, vlm_max_edge=vlm_max_edge, context=context)
                        if out['source'] != 'ocr-fallback':
                            return self._finish_scene(out, intent, diag, prof, rate, want_audio,
                                                      t0, t_dec, ocr_ms=ocr_ms)
                t_ocr = time.perf_counter()
                if not raw_text.strip():
                    reason = diag['code'] if diag['code'] != 'ok' else 'no_text'
                    hint = no_text_hint(reason, prof, meta.get('framing'))
                    telemetry = self._build_telemetry(
                        diag, low_light_enhanced=meta['low_light_enhanced'],
                        intent=intent, profile=prof, cache_hit=meta['ocr_cache_hit'],
                        framing=meta.get('framing'),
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

                def answer(text, withheld=()):
                    return answer_question(text, question=question, read_mode=read_mode, profile=prof, today=today,
                                           withheld=withheld)
                qa = answer(raw_text)
                if checked:
                    qa = self._offline_checked(qa, raw_text, second, prof, today, image, meta, answer)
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
        self.last_read_text = ''  # set by the OCR stage; App records it when the stream ends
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

            with (tempfile.TemporaryDirectory(prefix='rehber-') as td,
                  closing(self._second_read(image, Path(td), img_digest)) as second):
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

                # Offline agreement check, as in ask(): the second OCR channel reads in parallel.
                if self.offline_check and intent in SECOND_READ_INTENTS:
                    second.start()
                try:
                    raw_text, meta = self._extract_raw_text(image, diag, root, img_digest=img_digest, second=second)
                except (subprocess.SubprocessError, OSError, UnicodeDecodeError):
                    yield _ev('done', ok=False, error='engine', cache_hit=False)
                    return

                t_ocr = time.perf_counter()
                if not raw_text.strip():
                    reason = diag['code'] if diag['code'] != 'ok' else 'no_text'
                    hint = no_text_hint(reason, prof, meta.get('framing'))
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

                def answer(text, withheld=()):
                    return answer_question(text, question=question, read_mode=read_mode, profile=prof, today=today,
                                           withheld=withheld)
                qa = answer(raw_text)
                if self.offline_check:
                    qa = self._offline_checked(qa, raw_text, second, prof, today, image, meta, answer)
                first_extra = {'offline_check': qa['offline_check']} if 'offline_check' in qa else {}
                yield _ev(
                    'first_answer',
                    intent=qa['intent'],
                    answer=qa['answer'],
                    first_sentence=qa['first_sentence'],
                    expired=qa['expired'],
                    expiring_soon=qa['expiring_soon'],
                    profile=prof,
                    cache_hit=bool(meta['ocr_cache_hit']),
                    **first_extra,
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

    def _cached_reading(self, cache_key, img_digest, t0):
        """The MP3 of the same reading asked again, with its text and verdicts for the read memory; None if new."""
        cached = self._read_cache.get(cache_key) if self.enable_cache else None
        if cached is None:
            return None
        audio, telemetry, reading = cached
        self.last_timing = {
            'total': round((time.perf_counter() - t0) * 1000, 1),
            'decode': 0.0, 'ocr': 0.0, 'tts': 0.0, 'cache': 1,
        }
        self.last_telemetry = {**telemetry, 'cache_hit': True}
        self._local.reading = copy.deepcopy(reading)
        return audio

    def _keep_reading(self, cache_key, audio, telemetry):
        if self.enable_cache:
            self._read_cache.put(cache_key, (audio, telemetry, copy.deepcopy(self._local.reading)))

    def convert(self, jpeg, speech_rate=None, guidance_audio=False, read_mode='full',
                question='', profile='yetiskin', today=None):
        t0 = time.perf_counter()
        self.last_read_text = ''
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
        cached = self._cached_reading(cache_key, img_digest, t0)
        if cached is not None:
            return cached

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
            self._keep_reading(cache_key, audio, telemetry)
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
                    framing=meta.get('framing'), offline_check=meta.get('offline_check'),
                )
                self.last_telemetry = telemetry
                if not text:
                    reason = diag['code'] if diag['code'] != 'ok' else 'no_text'
                    hint = no_text_hint(reason, prof, meta.get('framing'))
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
                        self._keep_reading(cache_key, audio, telemetry)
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
                self._keep_reading(cache_key, audio, telemetry)
                return audio
            except (subprocess.SubprocessError, OSError, UnicodeDecodeError) as error:
                raise EngineError() from error

    def convert_stream(self, jpeg, speech_rate=None, guidance_audio=False,
                       read_mode='full', question='', profile='yetiskin', today=None):
        """(first MP3, iterator of the other sentences' MP3s): the audio starts after sentence 1."""
        t0 = time.perf_counter()
        self.last_read_text = ''
        prof = parse_profile(profile)
        rate = parse_speech_rate(speech_rate, profile=prof)
        intent = classify_question_intent(question, read_mode=read_mode) if question else read_mode
        img_digest = hashlib.sha256(jpeg).digest()
        cache_key = (
            img_digest, int(rate), bool(guidance_audio),
            read_mode, question, prof, self.tts_engine, _audio_gain(),
        )
        cached = self._cached_reading(cache_key, img_digest, t0)
        if cached is not None:
            return cached, iter(())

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
            self._keep_reading(cache_key, first_audio, telemetry)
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
                    framing=meta.get('framing'), offline_check=meta.get('offline_check'),
                )
                self.last_telemetry = telemetry
                if not text:
                    reason = diag['code'] if diag['code'] != 'ok' else 'no_text'
                    hint = no_text_hint(reason, prof, meta.get('framing'))
                    if guidance_audio:
                        first_audio = self._synthesize_mp3(hint, root, rate)
                        self._keep_reading(cache_key, first_audio, telemetry)
                        return first_audio, iter(())
                    raise NoTextError(reason, hint, telemetry=telemetry)
                # Spoken form first, then pieces: cutting the written text could part "500" from "mg".
                spoken = tr_speech.normalize(text) or text
                pieces = tts.split_spoken(spoken, first_max=chunk_max) or [spoken]
                first_audio = self._synthesize_mp3(pieces[0], root, rate)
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

        if len(pieces) == 1:
            self._keep_reading(cache_key, first_audio, telemetry)
            return first_audio, iter(())

        def _rest_gen():
            """One MP3 per sentence, sent as soon as it is spoken. Until 20 Dec 2026 the rest was one piece: a long
            page kept the listener waiting after the first sentence, or was dropped whole over MAX_AUDIO."""
            sent = [first_audio]
            with tempfile.TemporaryDirectory(prefix='rehber-') as rest_dir:
                for number, piece in enumerate(pieces[1:], 2):
                    try:
                        piece_audio = self._synthesize_mp3(piece, Path(rest_dir), rate)
                        room = MAX_AUDIO - sum(map(len, sent)) - (STREAM_CUT_ROOM if number < len(pieces) else 0)
                        if len(piece_audio) > room:   # say so: silence would sound like the end of the page
                            yield self._synthesize_mp3(STREAM_CUT_NOTICE, Path(rest_dir), rate)
                            return
                    except (subprocess.SubprocessError, OSError, UnicodeDecodeError, ValueError) as error:
                        LOG.error('streamed reading stopped early (%s)', type(error).__name__)
                        return
                    sent.append(piece_audio)
                    yield piece_audio
            self._keep_reading(cache_key, b''.join(sent), telemetry)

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


MAX_AGENT_TEXT_CHARS = 300
LIVE_MAX_BYTES = 204800                            # §4.10: SVGA or smaller from the wristband
LIVE_MAX_EDGE = {'careful': 800, 'fast': 640}      # what Gemma gets of a live frame, by the answer speed (`spd`)
LIVE_MAX_PIXELS = 4_000_000
_STATUS_LINES = {
    400: '400 Bad Request',
    413: '413 Payload Too Large',
    415: '415 Unsupported Media Type',
}


def _decode_agent_text(raw):
    """X-Agent-Text: percent-encoded UTF-8, at most 300 characters (ValueError otherwise)."""
    val = str(raw or '')
    try:
        val = val.encode('latin-1').decode('utf-8')
    except (UnicodeEncodeError, UnicodeDecodeError):
        pass
    if '%' in val:
        val = unquote(val, errors='strict')  # invalid UTF-8 raises UnicodeDecodeError
    if len(val) > MAX_AGENT_TEXT_CHARS or any(ord(ch) < 32 or ord(ch) == 127 for ch in val):
        raise ValueError('agent_text')
    return ' '.join(val.split())


MAX_AGENT_CONTEXT_CHARS = 2000


def _decode_agent_context(raw):
    """X-Agent-Context (§4.1, 17 Dec 2026): a shared document excerpt, percent-encoded UTF-8, at most 2000 characters
    (ValueError otherwise). Decoded like X-Agent-Text, except that line breaks and tabs of the document are allowed
    (folded to spaces). Data for Gemma only: agent.Agent never routes on it."""
    val = str(raw or '')
    try:
        val = val.encode('latin-1').decode('utf-8')
    except (UnicodeEncodeError, UnicodeDecodeError):
        pass
    if '%' in val:
        val = unquote(val, errors='strict')  # invalid UTF-8 raises UnicodeDecodeError
    if len(val) > MAX_AGENT_CONTEXT_CHARS or any((ord(ch) < 32 and ch not in '\t\n\r') or ord(ch) == 127
                                                 for ch in val):
        raise ValueError('agent_context')
    return ' '.join(val.split())


def _default_read_tools():
    return ReadTools(answer_question, format_speech_text,
                     {name: cfg['speech_rate'] for name, cfg in PROFILES.items()})


def _live_jpeg(jpeg, speed):
    """A live frame for Gemma: decoded, downscaled by the answer speed and re-encoded from its pixels (no EXIF,
    no GPS). ValueError('image') when it is not a JPEG."""
    try:
        with Image.open(io.BytesIO(jpeg)) as source:
            if source.format != 'JPEG' or source.width * source.height > LIVE_MAX_PIXELS:
                raise ValueError('image')
            source.load()
            image = ImageOps.exif_transpose(source).convert('RGB')
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError,
            Image.DecompressionBombWarning) as error:
        raise ValueError('image') from error
    return prepare_vlm_jpeg(image, max_edge=LIVE_MAX_EDGE['fast' if speed == 'fast' else 'careful'])[0]


class App:
    _VALID_PATHS = (
        '/v1/read', '/v1/read/stream',
        '/v1/ask', '/v1/ask/stream',
        '/v1/preflight',
        '/v1/light', '/v1/color',
        '/v1/describe',
        '/v1/agent', '/v1/agent/look', '/v1/agent/live', '/v1/sos',
        '/v1/glass',
        '/v1/ping',
    )

    def __init__(self, token, engine=None, agent=None, transcriber=None, sos_service=None, qr_decoder=None,
                 glass_finder=None, device_tokens=None, manager=None):
        if len(token) < 32 or not token.isascii() or any(c.isspace() for c in token):
            raise ValueError('REHBER_TOKEN must be a random ASCII token of at least 32 characters')
        self.authorization = ('Bearer ' + token).encode('ascii')
        # Key for the per-token RAM stores (look turns, read memory, SOS gate); not the token.
        self.token_key = hashlib.sha256(token.encode('ascii')).hexdigest()[:16]
        # More wristbands on one server (a family, an association): {sha256(token): device id}.
        # Each device gets its own key, so turns, read memory, reminders and the SOS limit stay apart.
        self.device_tokens = dict(device_tokens or {})
        self._request = threading.local()
        self.engine = engine or Engine()
        self.agent = agent if agent is not None else Agent(read_tools=_default_read_tools())
        self.transcriber = transcriber if transcriber is not None else WhisperTranscriber()
        self.sos = sos_service if sos_service is not None else SosService()
        self.qr_decoder = qr_decoder or qr_reader.read_qr_codes
        # One OCR request runs, one more may wait briefly (REHBER_BUSY_WAIT_S), the rest hear "busy".
        self.slot = QueuedSlot(capacity=1, max_waiters=1)
        self._fast_slot = threading.BoundedSemaphore(2)
        # One push-to-talk turn at a time (CPU-bound Whisper); /v1/sos never waits for a slot.
        self._agent_slot = threading.BoundedSemaphore(1)
        # Broken-glass finder (REHBER_GLASS_VLM, default: REHBER_SCENE_ENABLED). Its own slot: one
        # cloud scan at a time (bounds cost) without making OCR reads "busy" for up to 20 s.
        self.glass = glass_finder if glass_finder is not None else glass.make_glass_finder()
        self._glass_slot = threading.BoundedSemaphore(1)
        # REHBER_METRICS_FILE: one privacy-preserving JSON line per request (metrics.py says what is kept).
        metrics_file = os.environ.get('REHBER_METRICS_FILE', '').strip()
        self.metrics = MetricsLog(metrics_file) if metrics_file else None
        # REHBER_CLOUD_DAILY_LIMIT: per-wristband daily cap on scene-model calls (0 = none).
        self.cloud_quota = CloudQuota()
        if self.cloud_quota.limit and hasattr(self.engine, 'cloud_gate'):
            self.engine.cloud_gate = self._cloud_gate
        # §4.15 phone management (manage.py); REHBER_MANAGE=0: None, its paths answer 404 like unknown ones.
        if manager is None and manage.enabled():
            manager = manage.Manager(self.agent, engine=self.engine, transcriber=self.transcriber,
                                     router_factory=make_router)
        self.manager = manager

    # --- Phone-free wristband (docs/architecture/TELEFONSUZ_AJAN.md) --------------------------
    def _remember_then(self, release):
        """Release callback for streamed answers: record the read first, then free the slot."""
        def done():
            try:
                self._remember_read()
            finally:
                release()
        return done

    @property
    def request_key(self):
        """Store key of the wristband this thread is serving (the primary token's key by default)."""
        return getattr(self._request, 'key', self.token_key)

    def _local(self, *tiers):
        """True when every given model tier runs locally (Gemma on Ollama): nothing leaves this server, so
        the wristband's per-request cloud consent is not needed for it (decision of 11 Dec 2026)."""
        return all(bool(getattr(tier, 'local', False)) for tier in tiers)

    def _cloud_gate(self, spend):
        """Engine hook: may this wristband ask the scene model now (and count it when `spend`)?"""
        if spend:
            self.cloud_quota.spend(self.request_key)
            return True
        return self.cloud_quota.allows(self.request_key)

    def _authorize(self, header):
        """Store key for a valid `Authorization: Bearer …`, else None (constant-time for the main token)."""
        if hmac.compare_digest(header, self.authorization):
            return self.token_key
        if self.device_tokens and header.startswith(b'Bearer '):
            digest = hashlib.sha256(header[7:]).hexdigest()
            device = self.device_tokens.get(digest)
            if device is not None:
                return 'dev-' + hashlib.sha256(device.encode('utf-8')).hexdigest()[:16]
        return None

    def _confirmed_read(self):
        """(text, verdicts) of this request's reading as it may be said again later, ('', None) without one.

        The agent reads this text again ("özetle", "yavaş tekrarla") without a second reading: a dose, date, price or
        other number that this one did not confirm, or did not look at, would then be spoken after all (22 Dec 2026)."""
        text = getattr(self.engine, 'last_read_text', '')
        if not isinstance(text, str) or not _has_usable_text(text):
            return '', None
        checks = getattr(self.engine, 'last_read_checks', None)
        checks = checks if isinstance(checks, dict) else None
        verified, unverified = ((checks or {}).get(name) or {} for name in ('verified', 'unverified'))
        checking = getattr(self.engine, 'offline_check', False)
        confirmed = getattr(self.engine, 'last_read_confirmed', None)
        if isinstance(confirmed, str):
            text = confirmed
        elif checking and isinstance(self.engine, Engine):      # no second reader has seen it
            text = withhold_unconfirmed(text, '', [span for kind in verified for span in _FINDERS[kind](text).spans])
        for kind in OFFLINE_CHECK_INTENTS:
            if kind in unverified or (checking and kind not in verified):
                text = withhold_value(text, kind)
        return withhold_unsure(text), checks

    def _remember_read(self):
        """§4.4: keep the latest OCR text of /v1/read(/stream), /v1/ask(/stream) and /v1/agent/look in RAM."""
        text, checks = self._confirmed_read()
        code = getattr(self._request, 'code_date', None)
        if code:      # what the code said belongs to this box too, and an earlier box must not answer for it
            line, verdict = code
            text = '\n'.join([line] + [x for x in withhold_value(text, 'expiry').splitlines() if WITHHELD not in x or not
                                       _EXPIRY_LABEL_RE.search(x)])
            checks = {name: {k: v for k, v in ((checks or {}).get(name) or {}).items() if k != 'expiry'}
                      for name in ('verified', 'unverified')}
            checks['unverified' if verdict == 'conflict' else 'verified']['expiry'] = verdict
        if text:
            # the text with the verdicts of the same reading: a later reading replaces both together
            self.agent.memory.record(self.request_key, text, checks=checks)

    def _code_expiry(self, jpeg, question, read_mode='smart'):
        """Expiry question + a GS1 / İTS code in the frame: (date, sentence) from the code, else None.

        The code's AI 17 is exact; the printed date is an OCR guess. A food code may carry only AI 15, the
        best-before date, which is said as such. (None, sentence) when two codes in the frame carry different dates or the
        date read on the box is another one: two boxes in view, or a code of something else. Without zxing-cpp (default
        image) the decoder says "not installed" and the usual OCR path answers, with the photo decoded here.
        """
        if classify_question_intent(question, read_mode=read_mode) != 'expiry':
            return None
        shared = isinstance(self.engine, Engine)
        try:
            codes = self.qr_decoder(self.engine.hold_frame(jpeg).convert('L') if shared
                                    else qr_reader.decode_jpeg_gray(jpeg))
        except (qr_reader.QrUnavailable, ValueError):
            return None
        found = gs1.code_date(codes)
        if found is None:
            return None
        kind, date = found
        printed = [_printed_against(text, date) for text in self.engine.read_beside_code(jpeg)] if shared and date else []
        if shared:
            self.engine.drop_frame()
        if date is None or 'two' in printed or ('other' in printed and 'same' not in printed):
            self._request.code_date = f'SKT: {WITHHELD}', 'conflict'
            return None, {'conflict': gs1.CODES_DIFFER, 'which': gs1.WHICH_BOX}.get(kind, gs1.PRINT_DIFFERS)
        label, sentence = (('SKT', gs1.expiry_sentence) if kind == 'expiry' else ('TETT', gs1.best_before_sentence))
        self._request.code_date = f'{label}: {date:%d.%m.%Y}', f'{date:%d.%m.%Y}'
        return date, 'Karekoda göre: ' + sentence(date)

    def _code_events(self, expiry, speech, profile, speech_rate, want_audio):
        """The stages of /v1/ask/stream for an answer that came from a code (_code_expiry)."""
        t0 = time.perf_counter()

        def event(stage, **payload):
            return {'stage': stage, 'elapsed_ms': round((time.perf_counter() - t0) * 1000, 1), **payload}
        status = gs1.expiry_status(expiry)[0] if expiry else None
        flags = {'expired': status == 'expired', 'expiring_soon': status in ('today', 'soon')}
        yield event('first_answer', intent='expiry', answer=speech, first_sentence=split_first_sentence(speech)[0], profile=parse_profile(profile),
                    cache_hit=False, source='gs1', **flags, **({} if expiry else {'verified': False}))
        yield event('full_text', text=speech, highlights={'expiry': f'{expiry:%d.%m.%Y}'} if expiry else {}, low_light_enhanced=False, **flags)
        if want_audio:
            try:
                audio = self._speak(speech, speech_rate)
            except (EngineError, ValueError):
                yield event('done', ok=False, error='engine', cache_hit=False)
                return
            yield event('audio_ready', audio_format='mp3_16000_mono', audio_bytes=len(audio), audio_b64=base64.b64encode(audio).decode('ascii'))
        yield event('done', ok=True, intent='expiry', profile=parse_profile(profile), cache_hit=False)

    def _speak(self, text, speech_rate):
        if not text:
            return b''
        speak = getattr(self.engine, 'speak', None)
        if speak is None:
            raise EngineError()
        audio = speak(text, speech_rate=speech_rate)
        if not isinstance(audio, (bytes, bytearray)) or not audio:
            raise EngineError()
        return bytes(audio)

    @staticmethod
    def _voice_params(env):
        profile = parse_profile(env.get('HTTP_X_PROFILE', '') or 'yetiskin')
        return profile, parse_speech_rate(env.get('HTTP_X_SPEECH_RATE', ''), profile=profile)

    def _agent_route(self, env, request_id, respond, error):
        """POST /v1/agent (§4.1): audio or X-Agent-Text (+ X-Agent-Context) -> speech MP3 + X-Agent-* headers."""
        raw_length = str(env.get('CONTENT_LENGTH', '') or '').strip()
        try:
            length = int(raw_length) if raw_length else 0
        except ValueError:
            return error('400 Bad Request', 'length')
        if length < 0:
            return error('400 Bad Request', 'length')
        try:   # optional shared document excerpt: data only, never routed on, never logged (§4.1)
            document = _decode_agent_context(env.get('HTTP_X_AGENT_CONTEXT', ''))
        except ValueError:
            return error('400 Bad Request', 'agent_context')
        pcm, transcript = None, None
        if length == 0:
            if env.get('HTTP_X_AGENT_TEXT') is None:
                return error('400 Bad Request', 'empty')
            try:
                transcript = _decode_agent_text(env['HTTP_X_AGENT_TEXT'])
            except ValueError:
                return error('400 Bad Request', 'agent_text')
        else:
            kind = audio_kind(env.get('CONTENT_TYPE', ''))
            if kind is None:
                return error('415 Unsupported Media Type', 'audio_required')
            if length > max_body_bytes(kind):
                return error('413 Payload Too Large', 'length')
            body = _read_body_exact(env['wsgi.input'], length)
            if len(body) != length:
                return error('400 Bad Request', 'incomplete')
            try:
                pcm = decode_audio(kind, body)
            except AudioError as exc:
                return error(_STATUS_LINES[exc.status], exc.reason)
            del body
            if self.transcriber.status() != 'ok':
                return error('503 Service Unavailable', 'stt_unavailable')

        profile, speech_rate = self._voice_params(env)
        ctx = AgentContext(
            key=self.request_key,
            profile=profile,
            speech_rate=speech_rate,
            cloud_consent=(_parse_bool(env.get('HTTP_X_CLOUD_CONSENT', ''))
                           or self._local(getattr(self.engine, 'scene', None), getattr(self.agent, 'llm', None),
                                          self.glass)),
            state=parse_device_state(env.get('HTTP_X_DEVICE_STATE', '')),
            voice=pcm is not None,   # spoken: only a spoken "evet" confirms a computer action (§4.12)
            document=document,
        )
        if not self._agent_slot.acquire(blocking=False):
            return error('503 Service Unavailable', 'busy')
        try:
            if pcm is not None:
                try:
                    detail = getattr(self.transcriber, 'transcribe_detail', None)
                    if detail is not None:
                        heard = detail(pcm)
                        transcript, ctx.heard_logprob = heard['text'], heard.get('logprob')
                    else:
                        transcript = self.transcriber.transcribe(pcm)
                except SttUnavailable:
                    return error('503 Service Unavailable', 'stt_unavailable')
                finally:
                    pcm = None  # audio is dropped as soon as it is transcribed
            try:
                reply = self.agent.respond(transcript, ctx)
            except Exception as exc:  # noqa: BLE001 - a spoken apology beats a 500 for a blind user
                LOG.error('agent error: %s', type(exc).__name__)  # never the transcript
                reply = AgentReply('Bir sorun oldu. Lütfen tekrar dene.', [], 'fallback', 'error',
                                   transcript=transcript or '')

            extra = [('X-Request-Id', request_id), ('X-Agent-Source', reply.source),
                     ('X-Agent-Intent', reply.intent)]
            actions = reply.actions_header()
            if actions:
                extra.append(('X-Agent-Actions', actions))
            if reply.turn:
                extra.append(('X-Agent-Turn', reply.turn))
            if 'application/json' in str(env.get('HTTP_ACCEPT', '')).lower():
                return respond('200 OK', json.dumps(reply.as_json(), ensure_ascii=False).encode('utf-8'),
                               'application/json; charset=utf-8', extra)
            try:
                audio = self._speak(reply.speech, reply.speech_rate or speech_rate)
            except (EngineError, ValueError):
                if not actions:
                    return error('503 Service Unavailable', 'engine')
                audio = b''  # the actions (e.g. sos) must still reach the wristband
            return respond('200 OK', audio, 'audio/mpeg', [('X-Audio-Format', 'mp3_16000_mono')] + extra)
        finally:
            self._agent_slot.release()

    def _look_audio(self, mode, question, jpeg, profile, speech_rate, cloud_consent, gemma=None):
        """Run one §4.2 look mode; returns (mp3, uses_engine_telemetry, spoken_text or '').

        `gemma`: extra keywords for the scene tier of describe / ask / money (§4.11: the standing
        instructions, a smaller frame in the fast answer speed; §4.13: the conversation context); only given when
        not empty."""
        gemma = gemma or {}
        if mode == 'read':
            return self.engine.convert(
                jpeg, speech_rate=speech_rate, guidance_audio=True, read_mode='full',
                question='', profile=profile), True, ''
        if mode == 'ask':
            coded = self._code_expiry(jpeg, question)
            if coded is not None:
                return self._speak(coded[1], speech_rate), False, coded[1]
        if mode in ('ask', 'money'):
            ask_kwargs = {'cloud_consent': True} if cloud_consent else {}
            result = self.engine.ask(
                jpeg, question=question or ('Bu kaç lira?' if mode == 'money' else ''),
                read_mode='smart', profile=profile, speech_rate=speech_rate,
                want_audio=True, guidance_audio=True, **ask_kwargs, **gemma)
        elif mode == 'describe':
            result = self.engine.describe(
                jpeg, question=question, profile=profile, speech_rate=speech_rate,
                want_audio=True, cloud_consent=cloud_consent, **gemma)
        elif mode == 'color':
            result = self.engine.detect_color(jpeg, speech_rate=speech_rate, want_audio=True, profile=profile)
        elif mode == 'light':
            result = self.engine.detect_light(jpeg, speech_rate=speech_rate, want_audio=True, profile=profile)
        else:  # qr
            image = qr_reader.decode_jpeg_gray(jpeg)
            try:
                speech = qr_reader.speech_for_codes(self.qr_decoder(image))
            except qr_reader.QrUnavailable:
                speech = qr_reader.NOT_INSTALLED
            return self._speak(speech, speech_rate), False, speech
        if not isinstance(result, dict) or not result.get('audio'):
            raise EngineError()
        spoken = result.get('speech') or result.get('answer') or ''
        return result['audio'], True, spoken if isinstance(spoken, str) else ''

    def _look_route(self, jpeg, env, request_id, profile, speech_rate, cloud_consent, respond, error):
        """POST /v1/agent/look (§4.2): consume the turn; unknown or expired turns are a plain read."""
        turn = self.agent.turns.take(self.request_key, str(env.get('HTTP_X_AGENT_TURN', '')).strip().lower())
        mode, question = (turn['mode'], turn['question']) if turn else ('read', '')
        gemma = {}
        instructions = self.agent.instructions.block(self.request_key)
        if instructions:
            gemma['instructions'] = instructions
        if parse_device_state(env.get('HTTP_X_DEVICE_STATE', '')).get('spd') == 'fast':
            gemma['vlm_max_edge'] = VLM_MAX_EDGE_FAST
        look_context = getattr(self.agent, 'look_context', None)
        context = look_context(self.request_key, question) if callable(look_context) else ''
        if context:
            gemma['context'] = context   # §4.13: "peki bunun fiyatı ne?" after "bu ne?"
        try:
            audio, engine_headers, spoken = self._look_audio(
                mode, question, jpeg, profile, speech_rate, cloud_consent, gemma)
        except NoTextError as exc:
            return error('422 Unprocessable Entity', 'no_text',
                         {'diagnosis': exc.diagnosis, 'hint': exc.hint, **exc.telemetry},
                         self._telemetry_headers(exc.telemetry))
        except ValueError as exc:
            reason = str(exc) if str(exc) in ('image', 'text_too_long') else 'image'
            return error('422 Unprocessable Entity', reason)
        except EngineError:
            return error('503 Service Unavailable', 'engine')
        if mode in ('read', 'ask', 'money', 'describe'):
            self._remember_read()
        observe = getattr(self.agent, 'observe_look', None)
        if callable(observe):   # the conversation context keeps what the user heard (RAM, 30 min)
            observe(self.request_key, mode, spoken, self._confirmed_read()[0] if mode == 'read' else '')
        extra = [('X-Audio-Format', 'mp3_16000_mono'), ('X-Request-Id', request_id)]
        if engine_headers:
            extra += self._telemetry_headers() + self._timing_header()
        if mode in ('describe', 'ask', 'money'):
            # CAM_PARCASI_VE_SESSIZ_YON.md §4.3: the first "saat N yönünde" of the spoken answer
            # also goes out as `dir=N`, so the wristband can vibrate it (quiet mode, noisy bus).
            actions = render_actions(direction_actions(spoken))
            if actions:
                extra.append(('X-Agent-Actions', actions))
        return respond('200 OK', audio, 'audio/mpeg', extra)

    def _live_route(self, env, request_id, respond, error):
        """POST /v1/agent/live (§4.10): one frame of the live session -> speech MP3 + X-Live-* headers.

        Busy is `quiet`, never 503; no session is `ended`. The frame goes only to local Gemma and is never
        stored or logged."""
        if env.get('CONTENT_TYPE', '').split(';', 1)[0].strip().lower() != 'image/jpeg':
            return error('415 Unsupported Media Type', 'jpeg_required')
        raw_length = str(env.get('CONTENT_LENGTH', '') or '').strip()
        try:
            length = int(raw_length)
        except ValueError:
            return error('400 Bad Request', 'length')
        if length <= 0:
            return error('400 Bad Request', 'empty')
        if length > LIVE_MAX_BYTES:
            return error('413 Payload Too Large', 'length')
        jpeg = _read_body_exact(env['wsgi.input'], length)
        if len(jpeg) != length:
            return error('400 Bad Request', 'incomplete')
        _profile, speech_rate = self._voice_params(env)
        speed = parse_device_state(env.get('HTTP_X_DEVICE_STATE', '')).get('spd', 'careful')
        key = self.request_key
        if self.agent.live.get(key) is None:
            # `ended` without decoding; a session that starts meanwhile gets `quiet` (no frame), never an empty JPEG
            result = self.agent.live_frame(key, b'', speed)
        else:
            try:
                frame = _live_jpeg(jpeg, speed)
            except ValueError:
                return error('422 Unprocessable Entity', 'image')
            finally:
                jpeg = None
            result = self.agent.live_frame(key, frame, speed)
            frame = None
        actions = render_actions([('dir', str(result['dir']))] if result.get('dir') else [])
        extra = [('X-Request-Id', request_id), ('X-Live-Status', result['status']),
                 ('X-Live-Urgent', '1' if result['urgent'] else '0'), ('X-Live-Next-Ms', str(result['next_ms']))]
        if actions:
            extra.append(('X-Agent-Actions', actions))
        if 'application/json' in str(env.get('HTTP_ACCEPT', '')).lower():
            payload = {'status': result['status'], 'speech': result['speech'], 'urgent': result['urgent'],
                       'next_ms': result['next_ms'], 'mode': result['mode'],
                       'actions': [{'name': n, 'value': v} for n, v in parse_actions(actions)]}
            return respond('200 OK', json.dumps(payload, ensure_ascii=False).encode('utf-8'),
                           'application/json; charset=utf-8', extra)
        try:
            audio = self._speak(result['speech'], speech_rate) if result['speech'] else b''
        except (EngineError, ValueError):
            audio = b''  # the status, warning and direction still reach the wristband
        return respond('200 OK', audio, 'audio/mpeg', [('X-Audio-Format', 'mp3_16000_mono')] + extra)

    def _sos_route(self, env, request_id, respond, error):
        """POST /v1/sos (§4.3): validate, deliver, speak the result; never refused as busy."""
        if env.get('CONTENT_TYPE', '').split(';', 1)[0].strip().lower() != 'application/json':
            return error('415 Unsupported Media Type', 'json_required')
        raw_length = str(env.get('CONTENT_LENGTH', '') or '').strip()
        try:
            length = int(raw_length)
        except ValueError:
            return error('400 Bad Request', 'length')
        if length <= 0:
            return error('400 Bad Request', 'empty')
        if length > 4096:
            return error('413 Payload Too Large', 'length')
        body = _read_body_exact(env['wsgi.input'], length)
        if len(body) != length:
            return error('400 Bad Request', 'incomplete')
        try:
            request = parse_sos_request(body)
        except SosRequestError as exc:
            return error(_STATUS_LINES.get(exc.status, '400 Bad Request'), exc.reason)
        result = self.sos.send(request, key=self.request_key)
        extra = [('X-Request-Id', request_id), ('X-Sos-Status', result.status),
                 ('X-Sos-Delivered', str(int(result.delivered)))]
        if 'application/json' in str(env.get('HTTP_ACCEPT', '')).lower():
            return respond('200 OK', json.dumps(result.as_dict(), ensure_ascii=False).encode('utf-8'),
                           'application/json; charset=utf-8', extra)
        _profile, speech_rate = self._voice_params(env)
        try:
            audio = self._speak(result.speech, speech_rate)
        except (EngineError, ValueError):
            audio = b''  # the alert was handled; the status headers still tell the wristband
        return respond('200 OK', audio, 'audio/mpeg', [('X-Audio-Format', 'mp3_16000_mono')] + extra)

    def _glass_route(self, env, request_id, respond, error):
        """POST /v1/glass (CAM_PARCASI_VE_SESSIZ_YON.md §4.2): posed floor frames -> shard targets.

        Header problems are 400/413/415 before the body is read; every cloud problem is a 200 with
        `X-Glass-Status: unavailable`. Frames are never stored or logged.
        """
        if env.get('CONTENT_TYPE', '').split(';', 1)[0].strip().lower() != 'image/jpeg':
            return error('415 Unsupported Media Type', 'jpeg_required')
        raw_length = str(env.get('CONTENT_LENGTH', '') or '').strip()
        try:
            length = int(raw_length)
        except ValueError:
            return error('400 Bad Request', 'length')
        if length <= 0:
            return error('400 Bad Request', 'empty')
        if length > glass.MAX_BODY_BYTES:
            return error('413 Payload Too Large', 'length')
        try:
            sizes = glass.parse_frames_header(env.get('HTTP_X_GLASS_FRAMES'), length)
            poses = glass.parse_pose_header(env.get('HTTP_X_GLASS_POSE'), len(sizes))
            camera = glass.parse_camera_header(env.get('HTTP_X_GLASS_CAMERA'))
        except glass.GlassRequestError as exc:
            return error(_STATUS_LINES.get(exc.status, '400 Bad Request'), exc.reason)
        body = _read_body_exact(env['wsgi.input'], length)
        if len(body) != length:
            return error('400 Bad Request', 'incomplete')
        try:
            frames = glass.split_frames(body, sizes)
        except glass.GlassRequestError as exc:
            return error(_STATUS_LINES.get(exc.status, '400 Bad Request'), exc.reason)
        del body
        profile, speech_rate = self._voice_params(env)
        cloud_consent = _parse_bool(env.get('HTTP_X_CLOUD_CONSENT', '')) or self._local(self.glass)
        if not self._glass_slot.acquire(blocking=False):
            return error('503 Service Unavailable', 'busy')
        try:
            try:
                result = glass.scan(self.glass, frames, poses, camera, profile=profile, cloud_consent=cloud_consent)
            except glass.GlassImageError:
                return error('422 Unprocessable Entity', 'image')
            except Exception as exc:  # noqa: BLE001 - a spoken "not possible now" beats a 500
                LOG.error('glass error: %s', type(exc).__name__)  # never the frames
                result = glass.GlassResult('unavailable', glass.compose_glass_speech('unavailable', profile=profile),
                                           vlm_status='client_error')
        finally:
            self._glass_slot.release()
        frames = None
        extra = [('X-Request-Id', request_id), ('X-Glass-Status', result.status)]
        targets = result.targets_header()
        if targets:
            extra.append(('X-Glass-Targets', targets))
        if 'application/json' in str(env.get('HTTP_ACCEPT', '')).lower():
            return respond('200 OK', json.dumps(result.as_json(), ensure_ascii=False).encode('utf-8'),
                           'application/json; charset=utf-8', extra)
        try:
            audio = self._speak(result.speech, speech_rate)
        except (EngineError, ValueError):
            audio = b''  # the targets still reach the wristband for its haptic pointer
        return respond('200 OK', audio, 'audio/mpeg', [('X-Audio-Format', 'mp3_16000_mono')] + extra)

    def _manage_route(self, env, path, respond):
        """§4.15: POST /v1/manage/* (JSON ≤ 8 KiB, the wristband's bearer token and X-Request-Id; memory and
        instructions use that token's key) and GET /v1/connectors/google/callback (Google's redirect: no token, the
        one-time state is the check; its query string is never logged). Off (REHBER_MANAGE=0): 404 like any
        unknown path."""
        def reply(status, payload, extra=()):
            return respond(status, json.dumps(payload, ensure_ascii=False).encode('utf-8'),
                           'application/json; charset=utf-8', list(extra))

        method = env.get('REQUEST_METHOD')
        if self.manager is None:
            return reply('404 Not Found', {'error': 'endpoint'})
        if path == manage.CALLBACK_PATH:
            if method != 'GET':
                return reply('404 Not Found', {'error': 'endpoint'})
            status, page = self.manager.callback(env.get('QUERY_STRING', ''))
            return respond(status, page, 'text/html; charset=utf-8', list(manage.PAGE_HEADERS))
        if method != 'POST':
            return reply('404 Not Found', {'error': 'endpoint'})
        key = self._authorize(env.get('HTTP_AUTHORIZATION', '').encode('utf-8'))
        if key is None:
            return reply('401 Unauthorized', {'ok': False, 'error': 'authorization'})
        self._request.key = key
        request_id = env.get('HTTP_X_REQUEST_ID', '')
        if not re.fullmatch('[a-f0-9]{32}', request_id):
            return reply('400 Bad Request', {'ok': False, 'error': 'request_id'})
        extra = [('X-Request-Id', request_id)]
        try:
            body = manage.read_json_body(env)
        except manage.BodyError as exc:
            return reply(exc.status, {'ok': False, 'error': exc.code}, extra)
        status, payload, headers = self.manager.handle(path, key, body)
        return reply(status, payload, extra + list(headers))

    def _timing_header(self):
        timing = getattr(self.engine, 'last_timing', None)
        if not isinstance(timing, dict) or not timing:
            return []
        parts = [f'{k}={timing[k]}' for k in ('total', 'decode', 'ocr', 'vlm', 'tts', 'cache') if k in timing]
        return [('X-Timing-Ms', ','.join(parts))] if parts else []

    @staticmethod
    def _scene_headers(result):
        if not isinstance(result, dict):
            return []
        headers = []
        if 'source' in result:
            headers += [('X-Answer-Source', str(result['source'])), ('X-Vlm-Status', str(result.get('vlm_status', '')))]
            if result.get('vlm_status') == 'quota':
                headers.append(('X-Cloud-Quota', 'exhausted'))
        values = result.get('critical_values')
        if isinstance(values, list) and values:
            counts = {}
            for item in values:
                status = item.get('status') if isinstance(item, dict) else None
                if status:
                    counts[status] = counts.get(status, 0) + 1
            if counts:
                headers.append(('X-Critical-Values', ','.join(f'{k}={v}' for k, v in sorted(counts.items()))))
        if result.get('offline_check'):
            headers.append(('X-Offline-Check', str(result['offline_check'])))
        return headers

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
        if 'offline_check' in t:
            headers.append(('X-Offline-Check', t['offline_check']))
        if t.get('aim') in FRAMING_AIMS:
            headers.append(('X-Aim', t['aim']))
        center = (t.get('framing') or {}).get('center')
        if (isinstance(center, (list, tuple)) and len(center) == 2
                and all(isinstance(v, (int, float)) and 0.0 <= v <= 1.0 for v in center)):
            headers.append(('X-Aim-Center', f'{center[0]:.3f},{center[1]:.3f}'))
        return headers

    def __call__(self, env, start_response):
        # Threads serve one request after another, of different wristbands: nothing of the last one may be left.
        self._request.__dict__.clear()
        begin = getattr(self.engine, 'begin_request', None)
        if begin is not None:
            begin()
        if self.metrics is None:
            return self._dispatch(env, start_response)
        t0 = time.perf_counter()
        seen = {}

        def capture(status, headers, exc_info=None):
            seen['status'], seen['headers'] = status, dict(headers)
            return start_response(status, headers) if exc_info is None else start_response(status, headers, exc_info)
        result = self._dispatch(env, capture)
        path = env.get('PATH_INFO')
        try:
            known = path in self._VALID_PATHS or path in manage.PATHS or path in ('/health', manage.CALLBACK_PATH)
            self.metrics.record(path if known else 'other',
                                seen.get('status'), seen.get('headers'), (time.perf_counter() - t0) * 1000)
        except OSError:
            LOG.error('metrics write failed')  # never fail a request because of the log
        return result

    def _dispatch(self, env, start_response):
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
        if path == '/health' and env.get('REQUEST_METHOD') == 'GET':
            # Liveness for Docker/Caddy: no token, no request id, nothing about the configuration.
            return respond('200 OK', b'{"ok":true}', 'application/json')
        if path in manage.PATHS or path == manage.CALLBACK_PATH:
            return self._manage_route(env, path, respond)
        if path not in self._VALID_PATHS or env.get('REQUEST_METHOD') != 'POST':
            return error('404 Not Found', 'endpoint')
        key = self._authorize(env.get('HTTP_AUTHORIZATION', '').encode('utf-8'))
        if key is None:
            return error('401 Unauthorized', 'authorization')
        self._request.key = key
        request_id = env.get('HTTP_X_REQUEST_ID', '')
        if not re.fullmatch('[a-f0-9]{32}', request_id):
            return error('400 Bad Request', 'request_id')
        if path == '/v1/ping':
            # Link check after a phone setup (TELEFONSUZ_AJAN.md §3.4): reaching this line means the wristband
            # resolved the name, passed TLS with its stored root CA and holds the right token. Nothing is read.
            return respond('200 OK', b'{"ok":true}', 'application/json', [('X-Request-Id', request_id)])
        if path == '/v1/agent':
            return self._agent_route(env, request_id, respond, error)
        if path == '/v1/agent/live':
            return self._live_route(env, request_id, respond, error)
        if path == '/v1/sos':
            return self._sos_route(env, request_id, respond, error)
        if path == '/v1/glass':
            return self._glass_route(env, request_id, respond, error)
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
        cloud_consent = (_parse_bool(_param('cloud', 'HTTP_X_CLOUD_CONSENT', ''))
                         or self._local(getattr(self.engine, 'scene', None)))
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
        if is_fast_vision:
            acquired = self._fast_slot.acquire(blocking=False)
            active_slot = self._fast_slot
        else:
            acquired = self.slot.acquire()  # short queue, then busy
            active_slot = self.slot
        if not acquired:
            return error('503 Service Unavailable', 'busy')

        slot_released = False
        try:
            if path == '/v1/agent/look':
                return self._look_route(jpeg, env, request_id, profile, speech_rate, cloud_consent,
                                        respond, error)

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
                coded = self._code_expiry(jpeg, question, read_mode)
                try:
                    diag, intent, event_iter = (None, 'expiry', self._code_events(*coded, profile, speech_rate, want_audio)) \
                        if coded is not None else self.engine.ask_stream(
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
                # The OCR stage runs inside the stream: record the read (agent memory, §4.4) when it
                # ends, on this thread (last_read_text is per thread), before the slot is free.
                return _SlotReleasingStream(_encoded_events(), self._remember_then(active_slot.release))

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
                coded = self._code_expiry(jpeg, question, read_mode)
                if coded is not None:
                    expiry, speech = coded
                    try:
                        audio = self._speak(speech, speech_rate) if (want_mp3_resp or want_audio) else b''
                    except (EngineError, ValueError):
                        return error('503 Service Unavailable', 'engine')
                    self._remember_read()
                    extra = [('X-Request-Id', request_id), ('X-Answer-Source', 'gs1')]
                    if want_mp3_resp:
                        return respond('200 OK', audio, 'audio/mpeg', [('X-Audio-Format', 'mp3_16000_mono')] + extra)
                    payload = {'ok': True, 'intent': 'expiry', 'source': 'gs1', 'answer': speech,
                               'first_sentence': split_first_sentence(speech)[0]}
                    if expiry is None:
                        payload['verified'] = False
                    else:
                        status, days = gs1.expiry_status(expiry)
                        payload.update(expiry=f'{expiry.day:02d}.{expiry.month:02d}.{expiry.year}',
                                       expired=status == 'expired', expiring_soon=status in ('today', 'soon'),
                                       expiry_days_remaining=days)
                    if audio:
                        payload.update(audio_format='mp3_16000_mono', audio_bytes=len(audio),
                                       audio_b64=base64.b64encode(audio).decode('ascii'))
                    return respond('200 OK', json.dumps(payload, ensure_ascii=False).encode('utf-8'),
                                   'application/json; charset=utf-8', extra)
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

                if isinstance(result, dict) and result.get('ok', True):
                    self._remember_read()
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

            coded = self._code_expiry(jpeg, question, read_mode)      # the same rule for a question to the reading route
            if coded is not None:
                try:
                    audio = self._speak(coded[1], speech_rate)
                except (EngineError, ValueError):
                    return error('503 Service Unavailable', 'engine')
                self._remember_read()
                return respond('200 OK', audio, 'audio/mpeg', [
                    ('X-Audio-Format', 'mp3_16000_mono'), ('X-Request-Id', request_id), ('X-Answer-Source', 'gs1')])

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
                return _SlotReleasingStream(_mp3_chunks(), self._remember_then(active_slot.release))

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
            self._remember_read()
            extra_headers = [
                ('X-Audio-Format', 'mp3_16000_mono'),
                ('X-Request-Id', request_id),
            ] + self._telemetry_headers() + self._timing_header()
            return respond('200 OK', audio, 'audio/mpeg', extra_headers)
        finally:
            if not slot_released:
                active_slot.release()


def make_desk(agent):
    """REHBER_DESK=1 (TELEFONSUZ_AJAN.md §4.12): the desk bridge's computer commands through the wristband, for a
    server on the user's own computer (not in Docker). Every action is asked back first; the screenshot goes
    only to local Gemma (the live tier's runner, off with REHBER_SCENE_ENABLED=0). Off by default.

    desk_control.py (with desk_task.py and the AT-SPI helper) is not in the Docker image: it is loaded by name, and
    where it is missing the computer commands stay off (None) with one log line."""
    try:
        desk_control = importlib.import_module('desk_control')
    except ImportError:
        LOG.error('REHBER_DESK=1 but desk_control is not installed here: computer commands stay off')
        return None
    return desk_control.DeskControl(describe=agent.vision.describe_screen, instructions=agent.current_instructions)


def _gemma_json():
    """Local Gemma as a plain `llm(prompt, schema=None, system='') -> dict` (local_vlm.json_caller) for the connector
    tool router and AutoMemory; None when REHBER_AGENT_LLM=0 (no model tier at all)."""
    if not local_vlm.env_flag('REHBER_AGENT_LLM', True):
        return None
    return local_vlm.json_caller()


def make_router():
    """REHBER_CONNECTORS=mail,calendar,contacts,weather (TELEFONSUZ_AJAN.md §4.14): the connector tool router, or None.

    services/ocr/assistant_tools.py and services/ocr/connectors/ are loaded by name: where they are missing, or none of
    the named connectors is set up (REHBER_CONNECTOR_DIR), the tools stay off with one log line (never the reason)."""
    names = tuple(n.strip().lower() for n in os.environ.get('REHBER_CONNECTORS', '').split(',') if n.strip())
    if not names:
        return None
    try:
        tools = importlib.import_module('assistant_tools')
        connectors = importlib.import_module('connectors')
    except ImportError:
        LOG.error('REHBER_CONNECTORS is set but the connector modules are not installed here: connectors stay off')
        return None
    try:
        loaded = connectors.load_connectors(config_dir=os.environ.get('REHBER_CONNECTOR_DIR') or None, enabled=names)
    except Exception as exc:  # noqa: BLE001 - a broken connector set-up must not stop the server
        LOG.error('connectors could not be loaded (%s): connectors stay off', type(exc).__name__)
        return None
    if not loaded:
        LOG.error('REHBER_CONNECTORS: none of the named connectors is set up: connectors stay off')
        return None
    return tools.ToolRouter(loaded, llm=_gemma_json(), tz='Europe/Istanbul')


# Said word for word on most days: their MP3 is made before the first request (create_app's warm-up).
WARM_PHRASES = (
    'Acil yardım isteniyor. İptal için durdur tuşuna bas.',
    'Acil yardım mı istiyorsun? Evet ya da hayır de.',
    'Seni duyamadım. Konuşmak için okuma tuşunu basılı tutup tekrar söyle.',
    'Bir sorun oldu. Lütfen tekrar dene.',
    'Bakıyorum.',
    'Tamam, yapmadım.',
    *GUIDANCE_HINTS.values(),
)


def warm_up(application):
    """Load the voice and the speech recogniser in the background, so the first person asking does not wait for them
    (voice ≈0,3 s, Whisper several seconds). REHBER_WARMUP=0 turns it off. Returns the thread, or None."""
    if not local_vlm.env_flag('REHBER_WARMUP', True):
        return None

    def run():
        for name, job in (('voice', lambda: application.engine.warm_up_speech(WARM_PHRASES)),
                          ('speech recognition', getattr(application.transcriber, 'warm_up', None)),
                          ('line reader', getattr(getattr(application.engine, 'line_reader', None),
                                                  'warm_up', None))):
            if job is None:
                continue
            try:
                job()
            except Exception as error:  # noqa: BLE001 - a failed warm-up only means a slower first answer
                LOG.error('warm-up of the %s failed (%s)', name, type(error).__name__)
    thread = threading.Thread(target=run, daemon=True, name='rehber-warm-up')
    thread.start()
    return thread


def create_app():
    # REHBER_PRODUCT_DB: offline barcode catalogue (TİTCK medicines, Open Food Facts products).
    gs1.CATALOG = product_db.Catalog.from_env(os.environ.get('REHBER_PRODUCT_DB', ''))
    tokens_file = os.environ.get('REHBER_DEVICE_TOKENS_FILE', '').strip()
    state_db = os.environ.get('REHBER_STATE_DB', '').strip()
    extra, agent_kwargs, state = {}, {}, None
    if state_db:
        # Reminder words, SOS limits, standing instructions and the memory items survive restarts (state_store.py
        # says what is, and is not, kept).
        state = StateStore(state_db)
        agent_kwargs = {'reminder_store': ReminderStore(state=state), 'instructions': InstructionStore(state=state)}
        extra['sos_service'] = SosService(gate=SosGate(state=state))
    # §4.13: the long-term memory (REHBER_STATE_DB or RAM) and the 30 min conversation context; with
    # REHBER_AUTO_MEMORY=1 a conversation that ends hands the user's own words to Gemma once for lasting facts.
    memories = memory.MemoryStore(state=state)
    auto = None
    if local_vlm.env_flag('REHBER_AUTO_MEMORY', False):
        auto = memory.AutoMemory(memories, _gemma_json(), enabled=True)
    agent = Agent(read_tools=_default_read_tools(), memories=memories,
                  conversation=memory.ConversationLog(on_expire=auto.on_expire if auto is not None else None),
                  router=make_router(), **agent_kwargs)
    if local_vlm.env_flag('REHBER_DESK', False):
        agent.desk = make_desk(agent)
    application = App(os.environ.get('REHBER_TOKEN', ''), agent=agent,
                      device_tokens=load_device_tokens(tokens_file) if tokens_file else None, **extra)
    if application.manager is not None:
        application.manager.sweep_staging()   # §4.15: a login attempt a crash interrupted may have left a password
    warm_up(application)
    return application
