"""Canlı bakış: kamera açık kalır, yerel Gemma önündeki değişeni kısa cümlelerle söyler; kullanıcı her an yön verir.

ChatGPT Skydive'ın "canlı görüntü + istediğin an araya gir" fikrinin bileklik karşılığı (16 Dec 2026). Skydive
ekranın canlı görüntüsüne bakar; burada bilek kamerasının önizlemesi (VGA, kablodan saniyede ~16 kare) kullanılır.
Hiçbir kare diske yazılmaz, hiçbir şey ağa gitmez: model Ollama'daki gemma4 (bkz. rehber-yalniz-gemma kararı).

LiveLoop iki kipi aynı döngüyle çalıştırır: LookMode (bu dosya) ve panel_guide.PanelMode. Döngü:
  önizleme karesi -> (okuma sürüyorsa bekle) -> kip istiyorsa Gemma'ya tek çağrı (JSON şeması) -> kip ne
  söyleneceğine karar verir -> emit(olay) -> sayfa sesi çalar.

Kurallar (kod düzeyinde, istem ne derse desin):
- Kişi yalnız "bir kişi"dir; "geçebilirsin / güvenli" gibi cümleler süzgeçten (filter_unsafe) geçer.
- Sağ ya da sol Gemma'nın sözünden değil, verdiği kutunun koordinatından söylenir (tabela oklarında Gemma'nın
  sağ/sol sözü 18'in 10'unda yanlıştı; kutular 16 Ara denemesinde düğmenin birkaç yüzde yakınındaydı).
- Neyin yeni olduğuna kod karar verir (17 Ara): Gemma her karede en önemli şeyi söyler, söylenenler ona gösterilmez;
  cümlenin konusu (kapı, merdiven, geçit, ışık, tabela, direk, kişi, kutu...: topics_of) son 20 saniyede söylenmediyse
  ya da başka bir yerdeyse söylenir, göründüğü sürece yeniden söylenmez. Konusuz cümlede Gemma'nın `new` işareti ve
  benzerlik karar verir. Geçit ve ışık kulak uyarısıyla söylenir. Ölçüm: scripts/tests/eval_live_look.py.
- Yaya/trafik ışığı (23 Ara): kırmızı acil uyarıdır ve kırmızı kaldıkça yinelenir. Yeşil sorulmadan söylenmez: araç ışığı
  da yeşil olabilir ve yanlış bir "yeşil" insanı yola çıkarır. Susmak "geç" demek değildir. Ölçüm: eval_red_light.py.
"""
import base64
import difflib
import io
import json
import re
import threading
import time

import local_vlm

MODEL_TIMEOUT_S = 10.0
SAY_MAX_WORDS = 18
REPEAT_WINDOW_S = 20.0       # a sentence this similar to one said this recently is not said again
SIMILAR = 0.75
SCENE_STILL = 6.0            # mean abs difference (80x60 grey) under which the scene did not change ...
# ... unless one cell of it did. The mean alone hid new things: a pole entering a still street changes it by 1.9-3.0, a
# school sign by 2.3-3.6, a person by 3.6 (the drawings of eval_live_look.py, 20 Dec 2026: 9 of 40 new things were
# under 6.0). In 80x80-pixel cells the same 40 changed by 19 or more and the unchanged frames by at most 1.
CELL_STILL = 8
MIN_SHARP = 5.0              # a preview this blurred (camera swinging) is not looked at
LOOK_ANYWAY_S = 9.0          # ... but never longer than this without a look: a still obstacle is warned about again
BLUR_ANYWAY_S = 6.0          # after 8 s, and a dim scene may read as "blurred" for minutes
STEER_MAX_AGE_S = 90.0       # "Kapıyı arıyorum" is kept this long, then live look goes back to describing
ELSEWHERE = 0.1              # boxes of one topic overlapping less than this are two things (see LookMode.react)

_TR_FOLD = str.maketrans('çğıöşüâîûÇĞİIÖŞÜÂÎÛ', 'cgiosuaiucgiiosuaiu')


def fold(text):
    return ' '.join((text or '').translate(_TR_FOLD).lower().split())


# Gemma's own left/right words are not trusted (the side comes from the box); these forms are taken out.
# Every case form of sol/sağ (sola, solda, soldaki, solu, solunda, solundaki, sağına, sağındaki ...), not words that
# only start with them (sağlam, sağlık, soluk, solucan).
_SIDE_SUFFIX = r"(?:a|da|dan|daki|[uı]|[uı]n|[uı]na|[uı]nda|[uı]ndaki|[uı]ndan|[uı]n[uı]z|[uı]n[uı]za|[uı]n[uı]zda|" \
               r"[uı]n[uı]zdaki|[uı]n[uı]zdan)?"
SIDE_WORDS_RE = re.compile(r"\b(?:sol|sağ)" + _SIDE_SUFFIX + r"\b(?:\s+(?:tarafta|taraftaki|tarafında|tarafındaki|"
                            r"tarafınızda|tarafınızdaki|tarafınıza|tarafa|kısımda|kısmında|yanda|yanınızda))?",
                            re.IGNORECASE)
# Any word that names a person, also by age, sex, family role or job ("Sakallı bir amca bekliyor.": safety review
# 17 Dec): the sentence becomes "Önünde bir kişi var.". Words that only start like these stay (beyaz, kızıl, abide,
# babalık, dedektör).
_PERSON_RE = re.compile(r'\b(?:kisi\w*|insan\w*|adam\w*|kadin\w*|erkek\w*|cocuk\w*|bebek\w*|genc\w*|yasli\w*|'
                        r'biri|birisi|birileri|yaya|yayalar\w*|amca\w*|teyze\w*|abla\w*|abi|abiler\w*|abisi\w*|'
                        r'agabey\w*|hanim\w*|bey|beyler\w*|beyefendi\w*|kiz|kizlar\w*|kizi|kizin|oglan\w*|'
                        r'anne|anneler\w*|annesi\w*|baba|babalar\w*|babasi\w*|dede|dedeler\w*|dedesi\w*|nine|'
                        r'nineler\w*|ninesi\w*|polis|polisler\w*|polisi\w*|gorevli\w*|garson\w*|satici\w*|'
                        r'kasiyer\w*|sofor\w*|memur\w*|bekci\w*|'
                        r'(?:mont|ceket|gomlek|elbise|sapka|etek|pantolon|kazak|tisort|palto|gozluk|maske|kask|sakal|'
                        r'biyik|sac)l[iu]\w*)\b')
# Signs, lights and cars that name people without being about one (smoke test 16 Dec: "Okul geçidi tabelası var,
# çocuklar çıkabilir." became "Önünde bir kişi var."): taken out before the person check.
_NOT_A_PERSON_RE = re.compile(r'\b(?:yaya gecid\w*|yaya gecit\w*|okul gecid\w*|yaya isig\w*|yaya yol\w*|'
                              r'cocuklar cikabilir|dikkat cocuk\w*|cocuk parki\w*|polis arac\w*|polis araba\w*|'
                              r'polis oto\w*|polis nokta\w*|polis merkez\w*|polis karakol\w*)\b')
# A number Gemma spells out ("Parasetamol yüz miligram tabletler var." for a 500 mg label, smoke test 16 Dec): a number
# word together with a dose, money or date word is not said either.
_CRITICAL_WORD_RE = re.compile(r'\b(?:miligram\w*|mikrogram\w*|mg|mcg|gram\w*|gr|ml|mililitre\w*|litre\w*|lira\w*|tl|'
                               r'kurus\w*|euro|dolar\w*|yuzde|doz\w*|tablet\w*|kapsul\w*|damla\w*|son kullanma|skt|'
                               r'tett|tarih\w*|ocak|subat|mart|nisan|mayis|haziran|temmuz|agustos|eylul|ekim|kasim|'
                               r'aralik)\b')
# A traffic light's colour is not permission, nor is a crossing: either is said with the ear check (as scene_look
# does for crossings; until 17 Dec only lights got it here, "Önünde bir yaya geçidi var." went out without it).
_LIGHT_RE = re.compile(r'\b(?:yaya isig\w*|yaya isik\w*|trafik isig\w*|trafik isik\w*|yesil isik\w*|kirmizi isik\w*|'
                       r'sari isik\w*|isik\w* (?:yesil|kirmizi|sari)\w*|yaya gecid\w*|yaya gecit\w*|okul gecid\w*|'
                       r'gecit\w*|gecid\w*|zebra\w*|karsiya gec\w*|karsidan karsiya\w*)')
# With Gemma's person flag set (a person in the photo), these words mean the sentence describes the person even
# without a person word ("Kırmızı ceket giyiyor.", "Kapının önünde bekliyor.").
_BODY_RE = re.compile(r'\b(?:giy\w*|ceket\w*|mont\w*|gomlek\w*|elbise\w*|sapka\w*|etek\w*|pantolon\w*|kazak\w*|'
                      r'tisort\w*|palto\w*|sac\w*|sakal\w*|biyik\w*|gozluk\w*|yuz\w*|boy\w*|kilo\w*|yuruy\w*|'
                      r'kosuy\w*|oturuy\w*|bekliy\w*|bakiy\w*|guluy\w*|konusuy\w*|tutuy\w*|tasiy\w*|el sall\w*)\b')
# ... and these only when the sentence names nothing else: "Önünüzde gri bir direk duruyor." and "Bir araba geliyor."
# keep their pole and car with "Bir kişi de var." (17 Dec: the flag now means a person anywhere in the photo).
_STANDS_RE = re.compile(r'\b(?:duruy\w*|gidiy\w*|geliy\w*)\b')
EAR_CHECK = 'Geçmeden önce trafiği kulağınla da kontrol et.'
RED_SENTENCE = 'Kırmızı ışık yanıyor. Kaldırımdaysan bekle.'   # not "dur": they may be in the middle of the road
LIGHT_SENTENCE = 'Önünde bir trafik ışığı var.'
RED_AGAIN_S = 8.0            # a light that stays red is told again: silence must not sound like "it changed"
_STREET_LIGHT_RE = re.compile(r'\b(?:trafik|yaya) isi[kg]\w*')
_ANY_LIGHT_RE = re.compile(r'\bisi[kg](?!l[iı])\w*')
_COLOUR_END = r'(?:\s+(?:yan\w*|gorun\w*|renk\w*|(?:trafik |yaya )?isi[kg](?!l[iı])\w*)|\s*[.!,]|\s*$)'
_RED_RE = re.compile(r'\bkirmizi' + _COLOUR_END)
_NOT_RED_RE = re.compile(r'\b(?:yesil|sari)' + _COLOUR_END)
_CROSS_Q_RE = re.compile(r'\b(?:gec\w*|karsiya\w*|karsidan\w*)\b')
CANNOT_TELL = 'Bunu canlı görüntüden söyleyemem.'
PERSON_SENTENCE = 'Önünde bir kişi var.'
# Live look does not say numbers: on the live view nothing verifies them (the read path has Tesseract check every
# date, dose and price). A sentence with a digit becomes this one.
NUMBER_SENTENCE = 'Önünde sayılı bir yazı var; okumak için Oku de.'
# Number words are matched on the Turkish lower case, not folded ("on" is ten, "ön" is front). Safety review 17 Dec:
# "Hız sınırı elli", "Yüz on iki numaralı otobüs", "Dört numaralı kapı", "ikinci kat" had gone out.
_CARDINAL_RE = re.compile(r'\b(?:sıfır|iki|üç|dört|beş|altı|yedi|sekiz|dokuz|on|yirmi|otuz|kırk|elli|altmış|yetmiş|'
                          r'seksen|doksan|yüz|bin|milyon|milyar|buçuk|yarım)\b')
_ORDINAL_RE = re.compile(r'\b(?:birinci|ikinci|üçüncü|dördüncü|beşinci|altıncı|yedinci|sekizinci|dokuzuncu|onuncu|'
                         r'yirminci|otuzuncu|kırkıncı|ellinci|altmışıncı|yetmişinci|sekseninci|doksanıncı|yüzüncü|'
                         r'bininci|milyonuncu|milyarıncı)\w*')
# "bir" as a number, not the article ("bir kapı"): "bir numaralı", "bir buçuk", "peron bir."
_BIR_NUMBER_RE = re.compile(r'\bbir\s+(?:numara\w*|nolu|no\b|buçuk|milyon\w*|milyar\w*)|'
                            r'\b(?:numara|no|kat|peron|hat|kapı|daire|blok|sınırı|sınır|otobüs)\s+bir\s*(?:[.,;!?]|$)')
# With these a number names or labels something (a floor, a bus, a speed, a dose, a time, a sign's text): the
# sentence becomes NUMBER_SENTENCE. Without them it only counts things ("Üç basamak var."): the number is left out.
_NUMBER_CONTEXT_RE = re.compile(r'\b(?:numara\w*|nolu|no|kat|kati\w*|katta\w*|kata|peron\w*|hat|hatti\w*|sinir\w*|'
                                r'hiz\w*|km|kilometre\w*|metre\w*|saat\w*|dakika\w*|yazi\w*|yazan\w*|tabela\w*|'
                                r'levha\w*|isaret\w*|otobus\w*|plaka\w*|daire\w*|blok\w*)\b')


def _tr_lower(text):
    return (text or '').replace('İ', 'i').replace('I', 'ı').lower()


def _cardinals(low):
    """The number words of a lower-cased sentence, but not "altı" meaning underneath ("masanın altı")."""
    out = []
    for m in _CARDINAL_RE.finditer(low):
        if m.group() == 'altı' and re.search(r'\w(?:ın|in|un|ün)\s+$', low[:m.start()]):
            continue
        out.append(m)
    return out


def number_kind(text):
    """None, 'count' (number words that only count: "Üç basamak var.") or 'numbered' (a digit, an ordinal, "bir" as
    a number, or a number word with a floor, bus, speed, dose, time or sign word)."""
    low = _tr_lower(text)
    if re.search(r'\d', text or '') or _ORDINAL_RE.search(low) or _BIR_NUMBER_RE.search(low):
        return 'numbered'
    if not _cardinals(low):
        return None
    folded = fold(text)
    if _NUMBER_CONTEXT_RE.search(folded) or _CRITICAL_WORD_RE.search(folded):
        return 'numbered'
    return 'count'


def drop_counts(text):
    """The sentence without its counting number words ("Önünde üç basamak var." -> "Önünde basamak var.")."""
    low = _tr_lower(text)
    if len(low) != len(text):
        return ''
    out = text
    for m in reversed(_cardinals(low)):
        out = out[:m.start()] + out[m.end():]
    out = re.sub(r'\s+([,.!?;])', r'\1', ' '.join(out.split()))
    return cap_tr(out.strip(' ,')) if len(out.rstrip('.').split()) >= 2 else ''

# What a sentence is about, so that the code decides what is new (17 Dec, scripts/tests/eval_live_look.py): asked to
# judge "new" itself, Gemma answered new=false with an empty sentence for 20 of 30 things entering the view once
# something had been said (an open door, stairs, a crossing, a light, a speed sign), though its box was on them; and a
# number sentence made it repeat the medicine box it no longer saw in the list. Now Gemma always names the most
# important thing and an important topic not mentioned within REPEAT_WINDOW_S is said. A topic stays "mentioned" while
# Gemma keeps seeing it, so a door in view is not announced again every 20 seconds.
# (name, folded pattern, important: said when it enters even if Gemma calls it not new)
_TOPICS = (
    ('open_door', r'\b(?:acik (?:bir |duran )?kapi\w*|kapi\w* (?:acik|aralik)\w*|kapi kanad\w*|'
                  r'aralik (?:bir )?kapi\w*)', True),
    ('door', r'\bkapi\w*', True),
    ('stairs', r'\b(?:merdiven\w*|basamak\w*)', True),
    ('step', r'\b(?:esik\w*|kot fark\w*|rampa\w*|kaldirim kenar\w*|yukselti\w*)', True),
    ('crossing', r'\b(?:yaya gecid\w*|yaya gecit\w*|zebra\w*)|(?<!okul )\bgeci[dt]\w*', True),   # not the school sign
    ('light', r'\b(?:trafik isig\w*|trafik isik\w*|yaya isig\w*|yaya isik\w*|(?:yesil|kirmizi|sari) isik\w*|'
              r'isik\w* (?:yesil|kirmizi|sari)\w*)', True),
    ('school_sign', r'\bokul\w*', True),
    ('speed_sign', r'\bhiz\b|\bhiz (?:sinir\w*|tabela\w*|levha\w*|isaret\w*)', True),
    ('sign', r'\b(?:tabela\w*|levha\w*|isaret\w*|pano\w*)', True),
    ('pole', r'\b(?:direk\w*|direg\w*|kazik\w*|dikme\w*|bariyer\w*|babalik\w*|sutun\w*|kolon\w*)', True),
    ('hole', r'\b(?:cukur\w*|delik\w*|rogar\w*)', True),
    ('vehicle', r'\b(?:araba\w*|arac\b|araclar\w*|otomobil\w*|otobus\w*|kamyon\w*|bisiklet\w*|motosiklet\w*|'
                r'scooter\w*|taksi\w*)', True),
    # a box and the medicine in it are one thing ("Masanın üzerinde beyaz bir kutu." then "Kutunun üzerinde İbuprofen
    # yazısı ve tablet bilgisi.": dev seeds 1 and 3, the same frame)
    ('box', r'\b(?:kutu\w*|ilac\w*|tablet\w*|kapsul\w*|hap\b|haplar\w*|surup\w*)', True),
    ('text', r'\b(?:yazi\w*|yazan\w*)', False),   # mostly said with the thing it is on ("... yazan bir kutu")
    ('object', r'\b(?:sandalye\w*|masa\w*|sehpa\w*|koltuk\w*|cop kutu\w*|kova\w*|sise\w*|bardak\w*|canta\w*)', False),
    ('place', r'\b(?:koridor\w*|oda\w*|duvar\w*|zemin\w*|sokak\w*|cadde\w*|kaldirim\w*|bina\w*|yol\b|yolu\w*|'
              r'alan\b|alani\w*)', False),
)
_TOPIC_RES = tuple((name, re.compile(rx), important) for name, rx, important in _TOPICS)
_NEGATIVE_RE = re.compile(r'\b(?:yok|yoktur|gormuyorum|goremiyorum|gorunmuyor|gozukmuyor|bulunmuyor|degil|degildir)\b')
# Negation is judged per clause: "Merdiven var, korkuluk yok." is about stairs (safety review 17 Dec)
_CLAUSE_RE = re.compile(r'[,;:]|\b(?:ama|fakat|ancak|ve)\b')


def _clauses(folded):
    """(positive clauses joined, every clause negative?) of a folded sentence."""
    parts = [c.strip(' .!?') for c in _CLAUSE_RE.split(folded)]
    parts = [c for c in parts if c]
    positive = [c for c in parts if not _NEGATIVE_RE.search(c)]
    return ' '.join(positive), bool(parts) and not positive
IMPORTANT_TOPICS = frozenset(name for name, _, important in _TOPICS if important) | {'person', 'numbered'}
# Things to walk into or trip over: only these come back as a repeated warning (Gemma also flagged a crossing it had
# already named as `warn`, dev seed 1: "... dikkatli ilerleyin." again 9 s later)
OBSTACLE_TOPICS = frozenset(('open_door', 'stairs', 'step', 'pole', 'hole', 'object'))


def topics_of(text, person=False):
    """The topics a sentence is about (a set of _TOPICS names; 'person' when `person`). "Açık bir kapı" is
    open_door, not also door; a crossing named in "yaya geçidi" is not a person."""
    folded = fold(text)
    found = set()
    for name, rx, _ in _TOPIC_RES:
        if rx.search(folded):
            found.add(name)
    if 'open_door' in found:
        found.discard('door')
    if 'speed_sign' in found or 'school_sign' in found:
        found.discard('sign')
    if person:
        found.add('person')
    return found


def valid_box(box):
    """[ymin, xmin, ymax, xmax] in 0..1000 with a real area, else None (tuple of ints)."""
    if not isinstance(box, (list, tuple)) or len(box) != 4:
        return None
    try:
        y0, x0, y1, x1 = (int(round(float(v))) for v in box)
    except (TypeError, ValueError):
        return None
    if not (0 <= y0 < y1 <= 1000 and 0 <= x0 < x1 <= 1000):
        return None
    if (y1 - y0) < 8 or (x1 - x0) < 8:
        return None
    return y0, x0, y1, x1


def same_place(a, b, least):
    """Do two [ymin, xmin, ymax, xmax] boxes overlap at least `least` (intersection over union)?"""
    iy = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    ix = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = iy * ix
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return union > 0 and inter / union >= least


def side_of(box):
    """Where in the picture the box's centre is: 'solda' | 'önünde' | 'sağda'. From numbers, never from words."""
    y0, x0, y1, x1 = box
    cx = (x0 + x1) / 2
    if cx < 340:
        return 'solda'
    if cx > 660:
        return 'sağda'
    return 'önünde'


def clip_words(text, n):
    words = (text or '').split()
    return ' '.join(words[:n]).rstrip(',;:') + ('.' if len(words) > n and not words[n - 1].endswith('.') else '')


def strip_side_words(text):
    out = SIDE_WORDS_RE.sub('', text or '')
    out = re.sub(r'\s+([,.!?])', r'\1', ' '.join(out.split()))
    return out.strip(' ,')


def cap_tr(text):
    """Turkish sentence case: 'i' -> 'İ', 'ı' -> 'I'."""
    if not text:
        return text
    first = {'i': 'İ', 'ı': 'I'}.get(text[0], text[0].upper())
    return first + text[1:]


def low_tr(text):
    if not text:
        return text
    first = {'İ': 'i', 'I': 'ı'}.get(text[0], text[0].lower())
    return first + text[1:]


def similar(a, b):
    return difflib.SequenceMatcher(None, fold(a), fold(b)).ratio() >= SIMILAR


# ------------------------------------------------------------------------------------- is this frame worth a look?
def frame_metrics(jpeg):
    """(sharpness, 80x60 grey copy) of a frame, as usb_read_bridge.frame_metrics measures them: the variance of the
    Laplacian of the 640x480 grey frame. OSError / ValueError for a torn JPEG."""
    from PIL import Image, ImageFilter, ImageStat   # imported here: the modes alone need no Pillow
    with Image.open(io.BytesIO(jpeg)) as src:
        grey = src.convert('L')
    if grey.size != (640, 480):
        grey = grey.resize((640, 480))
    lap = grey.filter(ImageFilter.Kernel((3, 3), (0, 1, 0, 1, -4, 1, 0, 1, 0), scale=1, offset=128))
    return ImageStat.Stat(lap).var[0], grey.resize((80, 60))


def mean_change(a, b):
    from PIL import ImageChops, ImageStat
    return ImageStat.Stat(ImageChops.difference(a, b)).mean[0]


def cell_change(a, b, cells=(8, 6)):
    """The largest mean difference of one cell of the two small frames (0-255)."""
    from PIL import Image, ImageChops
    return ImageChops.difference(a, b).resize(cells, Image.BOX).getextrema()[1]


class FrameGate:
    """Which frames go to the model: not the swinging ones, not the same picture again, but never too long without a
    look. One per live session; LiveLoop (desk bridge) and agent.LiveSession (wristband server) share it, and each
    mode brings its own (new_gate): the panel guide must notice a fingertip that moved 10 pixels."""

    def __init__(self, cells=(8, 6), cell_still=CELL_STILL, anyway_s=LOOK_ANYWAY_S):
        self.cells, self.cell_still, self.anyway_s = cells, cell_still, anyway_s
        self.small = None          # the frame the model last answered about (a slow drift adds up against it)
        self.looked_at = None
        self.skipped = 0

    def judge(self, sharp, small, now, diff=mean_change):
        """'look' | 'still' | 'blurred'."""
        if self.looked_at is None:
            return 'look'
        waited = now - self.looked_at
        if sharp < MIN_SHARP:
            return 'look' if waited >= BLUR_ANYWAY_S else 'blurred'
        if waited >= self.anyway_s or self.small is None or diff(small, self.small) >= SCENE_STILL \
                or (hasattr(small, 'getextrema') and cell_change(small, self.small, self.cells) >= self.cell_still):
            return 'look'
        return 'still'

    def looked(self, small, now):
        self.small, self.looked_at = small, now


# ------------------------------------------------------------------------------------------------ the shared loop
class LiveLoop:
    """Önizleme karelerini sırayla kipe verir; ayrı iş parçacığında run().

    next_frame(timeout) -> JPEG ya da None; busy() -> bir okuma sürüyor mu (o zaman model çağrılmaz);
    generate(body) -> Ollama cevabı (OSError: model yok / kesildi); emit(olay sözlüğü); every_s() -> iki çağrı
    arasındaki en kısa süre (cevap hızı ayarı); metrics(jpeg) -> (netlik, 80x60 gri, parlaklık); diff(a, b).
    """

    def __init__(self, mode, *, next_frame, busy, generate, emit, model, every_s=lambda: 3.0, metrics=None,
                 diff=None, log=print, now=time.monotonic, max_errors=3):
        self.mode, self.next_frame, self.busy, self.generate, self.emit = mode, next_frame, busy, generate, emit
        self.model, self.every_s, self.metrics, self.diff, self.log, self.now = model, every_s, metrics, diff, log, now
        self.max_errors = max_errors
        self.stopped = threading.Event()
        self.kick = threading.Event()    # a steer: look at the next frame at once
        self.calls = 0
        self.errors = 0
        self.last_call = None
        self.gate = mode.new_gate() if hasattr(mode, 'new_gate') else FrameGate()
        self.started = None
        self.finished = False
        self.error = None

    def stop(self):
        self.stopped.set()
        self.kick.set()

    def steer(self, text):
        self.mode.steer(text, self.now())
        self.kick.set()

    def _body(self, jpeg, prompt, schema, tokens):
        return {'model': self.model, 'prompt': prompt, 'images': [base64.b64encode(jpeg).decode('ascii')],
                'stream': False, 'keep_alive': local_vlm.KEEP_ALIVE, 'format': schema,
                'options': {'temperature': 0, 'num_predict': tokens, 'num_ctx': local_vlm.env_num_ctx()}}

    def step(self, jpeg):
        """One preview frame. Returns the events it emitted (tests call this directly)."""
        now = self.now()
        if self.started is None:
            self.started = now
        kicked = self.kick.is_set()
        if not kicked and self.last_call is not None and now - self.last_call < self.every_s():
            return []
        small = None
        if self.metrics is not None:
            try:
                sharp, small, _luma = self.metrics(jpeg)
            except (OSError, ValueError):
                return []   # torn preview frame
            # the next preview frame is 60 ms away: also the first look waits for a sharp one
            last = self.started if self.last_call is None else self.last_call
            if sharp < MIN_SHARP and not kicked and now - last < BLUR_ANYWAY_S:
                return []
        changed = True
        if small is not None and self.diff is not None:
            changed = self.gate.judge(sharp, small, now, self.diff) == 'look'
        if not self.mode.wants(changed, kicked, now):
            return []
        self.kick.clear()
        prompt, schema, tokens = self.mode.request()
        self.last_call = now
        self.calls += 1
        try:
            r = self.generate(self._body(jpeg, prompt, schema, tokens))
        except (OSError, ValueError) as e:
            if self.stopped.is_set() or self.busy():   # cut on purpose (Durdur, or a read took the GPU)
                return []
            self.errors += 1
            self.log(f'canlı bakış: model cevap vermedi ({type(e).__name__}: {e})')
            if self.errors >= self.max_errors:
                self.error = f'{type(e).__name__}: {e}'
                self.finished = True
                ev = {'text': 'Canlı bakış durdu: yerel model cevap vermiyor.', 'urgent': False, 'done': True,
                      'error': self.error}
                self.emit(ev)
                return [ev]
            return []
        if self.stopped.is_set():   # the answer came in just as live look was stopped: it is not said
            return []
        self.errors = 0
        if small is not None:
            self.gate.looked(small, now)
        raw = (r or {}).get('response') or ''
        if getattr(self.mode, 'checks_boxes', False):   # the panel guide checks its box on a cut-out of this frame
            def ask(part, check_prompt, check_schema, check_tokens):
                if self.stopped.is_set():
                    raise OSError('canlı bakış durdu')
                return (self.generate(self._body(part, check_prompt, check_schema, check_tokens)) or {}).get(
                    'response') or ''
            events = self.mode.react(raw, self.now(), frame=jpeg, ask=ask)
            if self.stopped.is_set():   # Durdur came during the check: nothing is said
                return []
        else:
            events = self.mode.react(raw, self.now())
        for ev in events:
            self.emit(ev)
            if ev.get('done'):
                self.finished = True
        return events

    def run(self):
        try:
            while not self.stopped.is_set() and not self.finished:
                jpeg = self.next_frame(1.0)
                if self.stopped.is_set():
                    break
                if jpeg is None or self.busy():
                    continue
                self.step(jpeg)
        except Exception as e:   # noqa: BLE001  (a torn frame, a bug: the user hears that it stopped)
            self.error = f'{type(e).__name__}: {e}'
            self.finished = True
            self.log(f'canlı bakış hata verdi: {self.error}')
            if not self.stopped.is_set():
                self.emit({'text': 'Canlı bakış durdu: bir hata oldu.', 'urgent': False, 'done': True,
                           'error': self.error})


# ------------------------------------------------------------------------------------------------ live look
class LookMode:
    """Önündeki değişeni söyle; kullanıcının sorusu ("Kapıyı arıyorum") sonraki cevabın önceliği olur."""
    name = 'look'

    def __init__(self, instructions='', filter_unsafe=None):
        self.instructions = instructions        # bridge_settings.Settings.prompt_block()
        self.filter_unsafe = filter_unsafe or (lambda s: (s, []))
        self.said = []                          # [(time, sentence)] most recent last
        self.focus, self.focus_at, self.focus_new = '', None, False
        self.last_warn_at = None
        self.red_at = None                      # when the red light was last told; None once it is seen not red
        self.topics = {}                        # topic -> (when it was last said or seen again, its box or None)

    def _known(self, topic, box):
        """Was `topic` said (or seen since) within the window, and (for an important one) not somewhere else?
        Each kind of sign is its own topic: treating "bir trafik işareti" then "bir hız sınırı işareti" at the same
        place as one sign (dev seed 2: said twice) hid a speed sign standing where a school sign had been (held-out
        seed 7), so it was taken out again."""
        if topic not in self.topics:
            return False
        seen = self.topics[topic][1]
        return not (topic in IMPORTANT_TOPICS and box is not None and seen is not None
                    and not same_place(box, seen, ELSEWHERE))

    def steer(self, text, now):
        self.focus = ' '.join((text or '').split())[:160]
        self.focus_at, self.focus_new = now, bool(self.focus)

    def new_gate(self):
        return FrameGate()

    def wants(self, changed, kicked, now):
        if self.focus and self.focus_at is not None and now - self.focus_at > STEER_MAX_AGE_S:
            self.focus, self.focus_new = '', False
        return kicked or self.focus_new or changed or not self.said

    def request(self):
        # What was already said is not shown: the code decides what is new (topics_of). Shown it, Gemma kept saying
        # "the corridor goes on" and missed the door, the person and the speed sign (dev seeds, 17 Dec: 28 -> 30 of 30
        # spoken without it, the quiet frames 32 -> 33 of 33).
        prompt = (
            "This photo comes from the wrist camera of a blind person who turned on live look: as they move, you "
            "tell them what is in front of them, like a friend walking beside them, one short sentence at a time.\n")
        if self.focus:
            prompt += ("They asked you, in Turkish: " + json.dumps(self.focus, ensure_ascii=False) + ". "
                       + ("Answer that now in say, even if the answer is that you cannot see it. " if self.focus_new
                          else "Say so as soon as it comes into view. ") + "\n")
        prompt += (
            f"say: the most important thing you can clearly see in front of them now, as a short Turkish sentence of "
            f"at most {SAY_MAX_WORDS} words. Most important first: something they could walk into or trip over, a "
            "person or a vehicle in their way, stairs or a step, an open door, a door, a pedestrian crossing, a "
            "traffic light, a sign or text, an object; otherwise what kind of place it is. Always fill it: the app "
            "decides what to repeat. Never name something you cannot clearly see.\n"
            "box: [ymin, xmin, ymax, xmax] scaled 0-1000 of the thing you talk about, or all zeros.\n"
            "warn: true only for something they could walk into or trip over within a few steps (stairs, a step, an "
            "open door, a pole, a hole, a low branch).\n"
            "about_person: true if a person is anywhere in the photo, even if say is about something else.\n"
            "new: true if say names something worth telling, not only the floor, the walls, the sky or empty space.\n"
            "Rules: never describe a person: not who they are, age, gender, face, body or clothes; call them only 'bir "
            "kişi' (but do say that one is there). Never say that it is safe to cross, walk or go. Never say left or "
            "right (the side is added from your box). Do not say numbers: for text with numbers say only that there is "
            "such text. Do not guess words you cannot read clearly.\n"
            "light: what a traffic light or pedestrian light in the photo shows now: 'red', 'green', 'unclear' if you "
            "see the light but not its colour, 'none' if there is no such light. A red sign, a shop or a car's rear "
            "lamp is not a traffic light.")
        prompt += self.instructions or ''
        # `say` first: asked for `new` first, Gemma decided "nothing new" before looking and left `say` empty
        schema = {'type': 'object', 'properties': {
            'say': {'type': 'string'}, 'box': {'type': 'array', 'items': {'type': 'integer'}},
            'warn': {'type': 'boolean'}, 'about_person': {'type': 'boolean'}, 'new': {'type': 'boolean'},
            'light': {'type': 'string', 'enum': ['none', 'red', 'green', 'unclear']}},
            'required': ['say', 'box', 'warn', 'about_person', 'new', 'light']}
        return prompt, schema, 130

    def react(self, raw, now):
        answering = self.focus_new
        self.focus_new = False
        try:
            data = json.loads(raw or '')
        except ValueError:
            return [{'text': 'Bunu göremedim, bir daha bakıyorum.', 'urgent': False}] if answering else []
        if not isinstance(data, dict):
            return []
        folded = fold(str(data.get('say') or ''))
        about_light = bool(_STREET_LIGHT_RE.search(folded)
                           or (_ANY_LIGHT_RE.search(folded) and data.get('light') != 'none'))
        red = data.get('light') == 'red' or (about_light and bool(_RED_RE.search(folded)))
        if not red:
            if data.get('light') in ('green', 'none') or (about_light and _NOT_RED_RE.search(folded)):
                self.red_at = None
            if about_light and not answering and _NOT_RED_RE.search(folded):
                data = {**data, 'say': LIGHT_SENTENCE}
            return self._look(data, now, answering)
        if answering and about_light:      # their question was about the light: the red sentence is the answer
            crossing = bool(_CROSS_Q_RE.search(fold(self.focus)))
            rest = [{'text': EAR_CHECK, 'urgent': False, 'answer_to': self.focus}] if crossing else []
            due = True
        else:
            due = self.red_at is None or now - self.red_at >= RED_AGAIN_S
            # Something else the red light hides is not recorded as told: the next look tells it. An obstacle or an
            # answer cannot wait.
            rest = self._look(data, now, answering) if not about_light and (
                not due or answering or data.get('warn') is True) else []
        if not due:
            return rest
        self.red_at = now
        return [{'text': ' '.join([RED_SENTENCE] + [ev['text'] for ev in rest]), 'urgent': True,
                 'answer_to': self.focus if answering else None}]

    def _look(self, data, now, answering):
        """The events of one answer of the model, the red light aside."""
        say = ' '.join(str(data.get('say') or '').split())
        warn = data.get('warn') is True
        if not say and answering:   # they asked; silence after "Bakıyorum." is worse than a plain no
            say = CANNOT_TELL
        if not say:
            return []
        folded = fold(say)
        flagged = data.get('about_person') is True
        # "Kapı görmüyorum." names the door it does not see: a negative clause has no topic (else the door, when it
        # comes, would be "known"); "Merdiven var, korkuluk yok." keeps its stairs.
        positive, negative = _clauses(folded)
        named = topics_of(positive)
        person_words = bool(_PERSON_RE.search(_NOT_A_PERSON_RE.sub(' ', folded))) or (flagged and (
            bool(_BODY_RE.search(folded)) or (not named and bool(_STANDS_RE.search(folded)))))
        topics = named | ({'person'} if person_words or flagged else set())
        numbers = None if person_words else number_kind(say)
        if numbers == 'count' and not drop_counts(say):
            numbers = 'numbered'   # nothing left once the number is out ("Üç.")
        # What the user will hear decides what counts as new and what is recorded as mentioned: "Önünde bir kişi
        # var." is about the person only, "Önünde sayılı bir yazı var" about numbered text only (a numbered door or
        # step was not heard of: safety review 17 Dec).
        heard = {'person'} if person_words else ({'numbered'} if numbers == 'numbered' else topics)
        box = valid_box(data.get('box'))
        if box is not None and (box[2] - box[0]) * (box[3] - box[1]) >= 900_000:
            box = None   # the whole picture: no place to tell
        self.topics = {tp: v for tp, v in self.topics.items() if now - v[0] <= REPEAT_WINDOW_S}
        # An important topic whose box lies elsewhere is another one of it (a door on the wall, then an open door
        # standing in the corridor: dev seeds 2 and 3, Gemma called both "bir kapı").
        known = {tp for tp in heard if self._known(tp, box)}
        entering = any(tp in IMPORTANT_TOPICS and tp not in known for tp in heard)
        repeat_warn = warn and (self.last_warn_at is None or now - self.last_warn_at > 8.0) \
            and (not topics or bool(topics & OBSTACLE_TOPICS))
        if not answering:
            # "Merdiven yok.": an absence is not news while walking (an answer to a question is); a sentence that
            # carries a warning is never dropped for its "yok"
            if negative and not warn:
                return []
            if heard & IMPORTANT_TOPICS:   # a detail of a known thing ("... İbuprofen yazısı" on the box) is not new
                fresh = entering
            elif heard:
                fresh = data.get('new') is True and len(known) < len(heard)
            else:
                fresh = data.get('new') is True
            if not fresh and not repeat_warn:
                for tp in known:   # still in view: it stays "mentioned"
                    self.topics[tp] = (now, box or self.topics[tp][1])
                return []
        # Gemma's flag alone (a person somewhere in the frame) does not drop a sentence about something else: it is
        # said, with "Bir kişi de var." (real Gemma, 16 Dec: "Önünüzde bir yaya geçidi var." came flagged)
        also_person = flagged and not person_words
        if person_words:
            say = PERSON_SENTENCE
        elif numbers == 'numbered':
            say = NUMBER_SENTENCE
        else:
            if numbers == 'count':   # a count is left out, the thing is said: "Üç basamak var." -> "Basamak var."
                say = drop_counts(say)
            stripped = strip_side_words(say)
            if stripped != say and 0 < len(stripped.rstrip('.').split()) <= 2:   # "Kapı sağ tarafınızda." -> "Kapı var."
                stripped = stripped.rstrip('.') + ' var.'
            say = cap_tr(clip_words(stripped, SAY_MAX_WORDS))
            if box is not None and say:
                side = side_of(box)
                if side != 'önünde':
                    say = f'{cap_tr(side)}: {low_tr(say)}'
            say = self.filter_unsafe(say)[0] if say else ''
        if not say:
            return []
        if not say.endswith(('.', '!', '?')):
            say += '.'
        if also_person and say != NUMBER_SENTENCE:
            say = f'{say} Bir kişi de var.'
        crossing_question = answering and bool(_CROSS_Q_RE.search(fold(self.focus)))
        if (_LIGHT_RE.search(fold(say)) or crossing_question) and EAR_CHECK not in say:
            say = f'{say} {EAR_CHECK}'
        recent = [s for t, s in self.said if now - t <= REPEAT_WINDOW_S]
        # A sentence about a known topic was judged above; one without a topic ("Önünde bir şey var.") is not said
        # again while a similar one is recent. (Similarity alone cannot judge topics: "Önünde bir kapı var." and
        # "Önünde bir direk var." are 0.8 alike.)
        if not answering and not heard and any(similar(say, s) for s in recent) and not repeat_warn:
            return []
        self.said.append((now, say))
        self.said = self.said[-8:]
        for tp in (heard if say not in (NUMBER_SENTENCE, PERSON_SENTENCE) else
                   ({'person'} if say == PERSON_SENTENCE else {'numbered'})):   # only what the user heard about
            self.topics[tp] = (now, box)
        if warn:
            self.last_warn_at = now
        return [{'text': say, 'urgent': warn, 'answer_to': self.focus if answering else None}]
