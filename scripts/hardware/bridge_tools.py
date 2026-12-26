"""Masa köprüsü (usb_read_bridge.py) için hızlı yerel cevaplar, günlük yaşam araçları ve yaş profilleri.

İnternet kullanmaz; kamera/VLM gerektirmeyen soruları milisaniyeler içinde yanıtlar, OpenCV ile çevrimdışı
karekod (QR) okur, TCMB E9 emisyonuna göre çift ipuçlu Türk lirası banknot tanır ve dört yaş profilini
(Çocuk / Standart / Kıdemli / Uzman) yönetir.
"""
import colorsys
import datetime
import io
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
_SERVICES_OCR = str(ROOT / 'services/ocr')
if _SERVICES_OCR not in sys.path:
    sys.path.insert(0, _SERVICES_OCR)

import qr as qr_mod  # noqa: E402  (services/ocr/qr.py: safe Turkish QR narration)
import product_db  # noqa: E402
import agent as agent_mod  # noqa: E402  (services/ocr/agent.py: which words are an emergency)

# Offline barcode names (TİTCK medicines, Open Food Facts), only when REHBER_PRODUCT_DB names the tables.
qr_mod.gs1.CATALOG = product_db.Catalog.from_env(os.environ.get('REHBER_PRODUCT_DB', ''))

# ---------------------------------------------------------------- all-ages profiles
# Aligned with firmware/system/UserProfile.h and apps/android/.../UserProfile.java.
PROFILES = {
    'cocuk': {
        'id': 'cocuk',
        'label': 'Çocuk',
        'speech_rate': 150,
        'max_volume': 0.75,      # hearing-safety cap
        'wait_quiet_ms': 700,
        'wait_tick_ms': 1400,
        'wait_filler_ms': 1600,
        'wait_still_ms': 4500,
        'wait_slow_ms': 8500,
        'spoken_filler': True,
        'earcon_min_hz': 440,
        'earcon_max_hz': 2200,
        'font_scale': 1.08,
        'high_contrast': False,
        'quick_asks': ['Bu ne?', 'Bu ne renk?', 'Karekodu oku', 'Işık açık mı?'],
    },
    'yetiskin': {
        'id': 'yetiskin',
        'label': 'Standart',
        'speech_rate': 165,
        'max_volume': 1.0,
        'wait_quiet_ms': 1000,
        'wait_tick_ms': 1500,
        'wait_filler_ms': 2500,
        'wait_still_ms': 6000,
        'wait_slow_ms': 10000,
        'spoken_filler': True,
        'earcon_min_hz': 350,
        'earcon_max_hz': 2400,
        'font_scale': 1.0,
        'high_contrast': False,
        'quick_asks': ['Bu ne renk?', 'Son kullanma tarihi ne?', 'Bu kaç lira?', 'Işık açık mı?'],
    },
    'yasli': {
        'id': 'yasli',
        'label': 'Kıdemli',
        'speech_rate': 140,
        'max_volume': 1.0,
        'wait_quiet_ms': 800,
        'wait_tick_ms': 1600,
        'wait_filler_ms': 1800,
        'wait_still_ms': 5000,
        'wait_slow_ms': 9500,
        'spoken_filler': True,
        'earcon_min_hz': 500,    # presbycusis-safe floor
        'earcon_max_hz': 2000,   # presbycusis-safe ceiling
        'font_scale': 1.22,
        'high_contrast': True,
        'quick_asks': ['Son kullanma tarihi ne?', 'Dozu ne?', 'Bu kaç lira?', 'Işık açık mı?'],
    },
    'uzman': {
        'id': 'uzman',
        'label': 'Uzman',
        'speech_rate': 220,
        'max_volume': 1.0,
        'wait_quiet_ms': 1000,
        'wait_tick_ms': 1500,
        'wait_filler_ms': 2500,
        'wait_still_ms': 7000,
        'wait_slow_ms': 12000,
        'spoken_filler': False,  # ticks only, no spoken wait fillers
        'earcon_min_hz': 350,
        'earcon_max_hz': 2400,
        'font_scale': 0.96,
        'high_contrast': False,
        'quick_asks': ['Özetle', 'Son kullanma tarihi ne?', 'Bu ne renk?', 'Bu kaç lira?'],
    },
}

_PROFILE_ALIASES = {
    'cocuk': 'cocuk', 'child': 'cocuk', 'çocuk': 'cocuk',
    'yetiskin': 'yetiskin', 'yetişkin': 'yetiskin', 'standart': 'yetiskin', 'standard': 'yetiskin',
    'yasli': 'yasli', 'yaşlı': 'yasli', 'kidemli': 'yasli', 'kıdemli': 'yasli', 'senior': 'yasli',
    'uzman': 'uzman', 'expert': 'uzman',
}


def normalize_profile(raw):
    key = (raw or '').strip().lower()
    return _PROFILE_ALIASES.get(key, 'yetiskin')


def profile_info(profile):
    return dict(PROFILES[normalize_profile(profile)])


def piper_length_scale(rate_wpm, slow=False):
    """Piper --length_scale (1.0 = ~165 wpm; higher = slower, lower = faster)."""
    base = 165.0
    r = float(rate_wpm or base)
    if slow:
        r = min(r * 0.78, 125.0)
    return round(max(0.65, min(1.55, base / max(90.0, r))), 2)


# Pre-synthesised local WaitCoach & LightSeeker cues (served via GET /cue?name=...).
WAIT_CUES = {
    'steady': 'Sabit tutun.',
    'capturing': 'Fotoğraf çekiliyor.',
    'filler_read': 'Okuyorum.',
    'filler_ask': 'Bakıyorum.',
    'filler_who': 'Kim olduğuna bakıyorum.',
    'still': 'Hâlâ çalışıyorum, az kaldı.',
    'slow': 'Bu biraz uzun sürdü. İptal etmek için Durdur düğmesine ya da Escape tuşuna basın.',
    'cancelled': 'Durduruldu.',
    'nocam': 'Kamera görüntüsü yok.',
    'noflash': 'Bu kartta flaş yok.',
    'light_dark': 'Karanlık. Işık kapalı görünüyor.',
    'light_dim': 'Loş ışık.',
    'light_bright': 'Aydınlık. Oda ışığı açık.',
    'light_very_bright': 'Çok parlak. Işık kaynağı bu yönde.',
    'listening': 'Dinliyorum.',
    'unclear': 'Anlayamadım. Yeniden söyler misiniz?',
    'nomic': 'Mikrofon açılamadı.',
    'noisymic': 'Mikrofon çok gürültülü. Ses ayarlarından mikrofon düzeyini düşürün.',
}


# ---------------------------------------------------------------- ambient light & flash policy
def classify_luma(luma):
    """Same thresholds as LowLightAssist.h / services/ocr/app.py."""
    if luma is None:
        return 'unknown'
    if luma < 35.0:
        return 'dark'
    if luma < 95.0:
        return 'dim'
    if luma < 225.0:
        return 'bright'
    return 'very_bright'


def room_light_speech(luma, profile='yetiskin'):
    lvl = classify_luma(luma)
    prof = normalize_profile(profile)
    if lvl == 'unknown':
        return 'Işık ölçülemedi. Kamera görüntüsü bekleniyor.'
    if lvl == 'dark':
        return ('Ortam çok karanlık. Işık kapalı olabilir.' if prof == 'cocuk'
                else 'Karanlık. Işık kapalı görünüyor.')
    if lvl == 'dim':
        return ('Ortam biraz karanlık, okuma için ışık açılabilir.' if prof in ('cocuk', 'yasli')
                else 'Ortam loş. Okuma için ek ışık yararlı olabilir.')
    if lvl == 'bright':
        return 'Ortam aydınlık. Oda ışığı açık.'
    return 'Çok parlak. Işık kaynağı bu yönde.'


def plan_bench_flash(luma, flash_mode='auto', glare_seen=False):
    """Choose GPIO4 PWM duty (0..255) for a READ capture; 0 = no capture flash."""
    mode = (flash_mode or 'auto').strip().lower()
    if mode == 'off':
        return 0
    if mode == 'on':
        return 95 if glare_seen else 140
    # auto: glare-safe fill only when dim or dark
    if luma is None or luma >= 58.0:
        return 0
    if luma < 30.0:
        return 100 if glare_seen else 160
    return 70 if glare_seen else 100


# ---------------------------------------------------------------- instant local Q&A (< 1 ms)
_TR_FOLD = str.maketrans('çğıöşüâîûÇĞİIÖŞÜÂÎÛ', 'cgiosuaiucgiiosuaiu')
_MONTHS = ('Ocak', 'Şubat', 'Mart', 'Nisan', 'Mayıs', 'Haziran',
           'Temmuz', 'Ağustos', 'Eylül', 'Ekim', 'Kasım', 'Aralık')
_DAYS = ('Pazartesi', 'Salı', 'Çarşamba', 'Perşembe', 'Cuma', 'Cumartesi', 'Pazar')


def _fold(text):
    return ' '.join((text or '').translate(_TR_FOLD).lower().split())


_PRODUCT_DATE_GUARD = re.compile(r'\b(skt|stt|tett|son kullanma|uretim|ila[cç]|kutu|paket|etiket|urun|sut|yogurt)\b')
# A question that also asks for an expiry date, a dose or a price goes to the camera, even if it mentions the light
# ("Işık açık mı, son kullanma tarihi ne?"): the same words as services/ocr's critical intents.
_CRITICAL_GUARD = re.compile(r'\b(?:skt|stt|tett|son kullanma\w*|tuketim tarih\w*|doz\w*|miligram\w*|mg|'
                             r'kac tablet|fiyat\w*|kac lira\w*|kac tl|ucret\w*)\b')
_TIME_RE = re.compile(r'^(?:su an |simdi |bana )?(?:saat kac(?: oldu| simdi| acaba)*|saati soyle|kac saat|saat)\??$')
# "günlerden mi": how Whisper often writes the spoken question (11 Dec 2026, eval_stt_turkish.py)
_DATE_RE = re.compile(r'^(?:bugun )?(?:gunlerden (?:ne|mi)|ayin kaci|tarih ne|bugunun tarihi|hangi gundeyiz|bugun hangi gun)\??$')
_TIME_DATE_RE = re.compile(r'^(?:saat (?:ve|ile) tarih|tarih (?:ve|ile) saat|saat kac(?: ve|,)? (?:bugun )?'
                           r'(?:tarih ne|gunlerden ne|bugun hangi gun))(?: ne| nedir)?\??$')
_LIGHT_RE = re.compile(r'\b(?:(?:isik(?:lar)?|isig[ia]|lamba(?:lar)?)\s+(?:acik|kapali|yaniyor)\s+mi|'
                       r'ortam karanlik mi|oda karanlik mi|karanlik mi|isik nasil|oda aydinlik mi|aydinlik mi)\b')
_QR_QUESTION_RE = re.compile(r'\b(?:karekod\w*|qr(?:\s*kod\w*)?|barkod\w*)\b')


def is_qr_question(question):
    return bool(_QR_QUESTION_RE.search(_fold(question)))


_REPEAT_SLOW_RE = re.compile(r'^(?:yavas tekrar(?:la| et)?|daha yavas(?: oku| soyle)?|yavas oku|yavas dinle)\.?$')
_REPEAT_RE = re.compile(r'^(?:tekrar(?:la| et)?|son cevabi oku|ne dedin|bir daha oku)\.?$')
_HELP_RE = re.compile(r'^(?:yardim|ne yapabilirsin|ne sorabilirim|komutlar|nasil kullanilir)\??$')
# The board's GPIO4 LED is a capture flash (READ <id> F<duty>): "aç" = every read, "oto" = only when the live picture
# is dark, "kapat" = never. It is never a torch (the LED has a thermal guard and a torch does not help reading).
_FLASH_ON_RE = re.compile(r'^(?:flas(?:i)? (?:ac|acik)|flas(?:i)? hep (?:yaksin|acik)|fener(?:i)? ac|isigi yak)\.?$')
_FLASH_OFF_RE = re.compile(r'^(?:flas(?:i)? (?:kapat|kapali)|fener(?:i)? kapat|isigi sondur)\.?$')
_FLASH_AUTO_RE = re.compile(r'^(?:otomatik flas|flas(?:i)? (?:oto|otomatik)(?: yap| ac|ya al|ye al|a al)?|'
                            r'flas(?:i)? otomatige al)\.?$')
_PROFILE_RE = re.compile(r'\b(cocuk|yetiskin|standart|yasli|kidemli|uzman)\s+profil')
FLASH_ANSWERS = {
    'on': 'Flaş açık: her okumada çekim anında yanar.',
    'off': 'Flaş kapalı: okurken yanmaz.',
    'auto': 'Flaş otomatik: yalnız ortam loşken okurken yanar.',
}
FLASH_MISSING = 'Bu kartta flaş yok.'


EMERGENCY = "Hemen 112'yi ara ya da yakınındakilere seslen. Bu masa düzeneği kimseye acil çağrı gönderemez."
EMERGENCY_SELF_HARM = ("Bunu bana söylediğin iyi oldu; yalnız değilsin. 112'yi her saat arayabilirsin. Bu masa düzeneği kimseye "
                       "haber gönderemez; şimdi yakınında birine söyle.")


def is_emergency(question):
    return agent_mod.emergency(question) in ('sos', 'ask', 'self_harm')


def try_instant_answer(question, *, now=None, luma=None, last_answer='', profile='yetiskin'):
    """Camera/VLM gerekmeden anında cevaplanabilecek sorular. Eşleşmezse None.

    Döner: {'answer': str, 'intent': str, 'slow': bool, 'action': tuple|None}
    """
    q = _fold(question).strip(' .,!?')
    if not q:
        return None
    now = now or datetime.datetime.now()
    prof = normalize_profile(profile)

    # Before anything else. The bench cannot call for help, and says so instead of taking a photo.
    if is_emergency(question):
        return {'answer': EMERGENCY_SELF_HARM if agent_mod.emergency(question) == 'self_harm' else EMERGENCY,
                'intent': 'emergency', 'slow': False, 'action': None}

    time_said = f'Saat {now.hour}:{now.minute:02d}.'
    date_said = f'Bugün {now.day} {_MONTHS[now.month - 1]} {now.year}, {_DAYS[now.weekday()]}.'
    if _TIME_DATE_RE.search(q):
        return {'answer': f'{time_said} {date_said}', 'intent': 'datetime', 'slow': False, 'action': None}

    if _TIME_RE.search(q):
        return {'answer': time_said, 'intent': 'time', 'slow': False, 'action': None}

    if _DATE_RE.search(q) and not _PRODUCT_DATE_GUARD.search(q):
        return {'answer': date_said, 'intent': 'date', 'slow': False, 'action': None}

    if _LIGHT_RE.search(q) and luma is not None and not _CRITICAL_GUARD.search(q):
        return {'answer': room_light_speech(luma, prof), 'intent': 'light', 'slow': False, 'action': None}

    if _REPEAT_SLOW_RE.search(q):
        ans = last_answer or 'Henüz tekrarlanacak bir cevap yok.'
        return {'answer': ans, 'intent': 'repeat_slow', 'slow': bool(last_answer), 'action': None}

    if _REPEAT_RE.search(q):
        ans = last_answer or 'Henüz tekrarlanacak bir cevap yok.'
        return {'answer': ans, 'intent': 'repeat', 'slow': False, 'action': None}

    for mode, rule in (('auto', _FLASH_AUTO_RE), ('on', _FLASH_ON_RE), ('off', _FLASH_OFF_RE)):
        if rule.search(q):   # the bridge says FLASH_MISSING instead when the board has no flash (#CAP)
            return {'answer': FLASH_ANSWERS[mode], 'intent': 'flash', 'slow': False, 'action': ('flash', mode)}

    pm = _PROFILE_RE.search(q)
    if pm:
        target = normalize_profile(pm.group(1))
        label = PROFILES[target]['label']
        return {'answer': f'{label} profiline geçildi.', 'intent': 'profile', 'slow': False,
                'action': ('profile', target)}

    if _HELP_RE.search(q):
        if prof == 'cocuk':
            ans = ('Bana şunları sorabilirsin: Saat kaç, Bugün günlerden ne, Işık açık mı, '
                   'Bu ne renk, Bu kaç lira, Karekodu oku ya da Boşluk ile yazıyı oku. '
                   'S tuşuna basıp bana söyleyebilirsin de.')
        elif prof == 'uzman':
            ans = ('Kısayollar: Boşluk oku, / sor, S konuş, Q karekod, P para, R renk, I ışığı bul, '
                   'T saat ve tarih, Y yavaş dinle, L canlı bak, G panel rehberi, E evet, H hayır, Escape durdur.')
        else:
            ans = ('Şunları yapabilirim: Boşluk ile yazı, tabela ve giysi okuma; Karekod, Para, Renk, '
                   'İlaç son kullanma tarihi, Işığı bul; ayrıca Saat kaç, Tarih ne ve Işık açık mı '
                   'sorularına anında cevap veririm. Konuş düğmesine ya da S tuşuna basıp sesle de sorabilirsiniz. '
                   'Canlı bak derseniz önünüzde değişeni söylerim; asansörde 3\'e basmama yardım et derseniz '
                   'parmağınızı düğmeye götürürüm. Susturmak için Escape tuşuna basın.')
        return {'answer': ans, 'intent': 'help', 'slow': False, 'action': None}

    return None


# ---------------------------------------------------------------- spoken requests (stt_turkish.py)
# The page hears a request (Konuş / S, or hands-free after the word "Rehber"), the bridge turns it into text with a
# local Whisper and voice_route() says what to do with it. In hands-free mode a sentence without the wake word is
# someone else talking: ignored, neither answered nor kept.
WAKE_WORD = 'rehber'
_WAKE_LEAD = frozenset(('hey', 'ey', 'ya', 'sey', 'evet', 'merhaba', 'alo', 'bak'))
# A whole sentence that only says stop, however impatient ("Dur artık", "Dur dur!", "Tamam yeter"); read loosely it would
# take a photo instead of going quiet.
_STOP_WORD = (r'(?:dur|durdur|durun|dursana|sus|sussana|susar misin|kes|kes sesini|sesini kes|konusmayi (?:kes|birak|durdur)|'
              r'iptal(?: et)?|vazgec|vazgectim|yeter|sessiz(?: ol)?|kapat)')
_STOP_RE = re.compile(rf'^(?:tamam )?{_STOP_WORD}(?: (?:{_STOP_WORD}|artik|hemen|simdi|lutfen|tamam|sunu|bunu))*$')
_WHO_RE = re.compile(r'\b(?:kim(?:ler)? var|kim bu|bu kim|karsimda kim\w*|kimse var mi|kim geldi|tanidik var mi|'
                     r'bu kisi kim)\b')
_MONEY_RE = re.compile(r'\b(?:banknot\w*|liralik\w*|kagit para\w*|bozuk para\w*|madeni para\w*|'
                       r'(?:bu|hangi|su) para\w*|para(?:yi|nin|lari|larin|lar))\b')
_COLOR_RE = re.compile(r'\b(?:renk\w*|rengi\w*)\b')
# "Bu kaç liralık?" is a banknote; only an expiry, a dose or a price-label word makes it a reading.
_MONEY_GUARD = re.compile(r'\b(?:skt|stt|tett|son kullanma\w*|doz\w*|miligram\w*|mg|fiyat\w*|etiket\w*)\b')
_READ_RE = re.compile(r'^(?:(?:bunu|sunu|bana|yaziyi|metni|etiketi|sayfayi|kagidi|tabelayi|hepsini|bu ne) ){0,2}'
                      r'(?:oku|okur musun|okuyabilir misin|okuyun|okusana|oku bakalim|sesli oku)$|'
                      r'^(?:(?:burada|bunda|burda|sunda|orada|bu) )?ne yaziyor$')
_SCENE_RE = re.compile(r'\b(?:onum\w*|etraf\w*|cevre\w*|nerede\w*|burasi ne\w*|yol\w*|kaldirim\w*|merdiven\w*|'
                       r'engel\w*|kalabalik\w*|insan\w*|kisi\w*|araba\w*|arac\w*|trafik\w*|kapi acik\w*|'
                       r'pencere\w*|sahne\w*|manzara\w*|odada\w*|disari\w*|sokak\w*|cadde\w*|karsi\w*)\b')
_TEXT_INTENTS = frozenset(('expiry', 'dosage', 'price', 'allergen', 'phone'))


# How Whisper wrote a spoken "Rehber" two letters off (11 Dec 2026, eval_stt_turkish.py, 4 synthetic voices x 4 rooms):
# ferdar, fehbar, vehtar, fertar, rehbaj. None of the 176 other sentences (berber, seher, serdar, rehine, barbar,
# darbar, belgar ...) nor common words and names (ferhat, ferdi, pertev, perde, verdi, vergi ...) has this shape.
_WAKE_SHAPE = re.compile(r'^[rfvp][ea][hr][bpdtv][ae][rjslz]$')
# 20 Dec 2026, the same recordings plus the page's own cuts of them (1594 wake transcripts, 15149 without): another first
# letter but the h/y + b middle and the hissed Turkish final r (gehpash, jehpas, beybar, teybar), and "Hey Rehber" broken
# into syllables ("Hey be, ber", "Hebe, beri", "Heyde var"). Missed wakes 471 -> 437, false wakes unchanged; none of
# 160.000 Turkish word forms has either shape. Only a narrow gain: most misses are real words (tekrar, geçmiş, beyler).
_WAKE_SHAPE_B = re.compile(r'^[bdgjtv][ea][hy][bp][ae](?:r|j|sh?)$')
_HEY_SHAPE = re.compile(r'^(?:hey ?rehber|hey ?(?:be|ve|re|de|bey|ben)h? ?(?:ber|beri|bar|var|dar|rehber)|hebe beri?)$')
# The same word in somebody else's sentence: "rehberlik dersi", "rehberi aç" (a phone's contacts), "rehberimiz", and the
# two compounds a blind user's household says most. None of 1042 recognised calls carried such an ending.
_WAKE_NOUN = re.compile(r"^rehber'?(?:l|[ie]$|in|d[ea]|iy|im[ideal]|siz)")
_WAKE_COMPOUND = re.compile(r"^\W*(?:[\w']+\W+)?rehber\s+(?:ö[ğg]retmen|k[öo]pe[kğg])", re.I)


def _near_wake(word):
    """'rehber', 'rehberim', Whisper'ın bir harf kaydırdığı hâli ('pehber', 'rehper', 'rehbir') ya da _WAKE_SHAPE(_B);
    ekli ad ('rehberlik', 'rehberi') değil."""
    w = word.strip("'")
    if w.startswith(WAKE_WORD):
        return not _WAKE_NOUN.match(w)
    if _WAKE_SHAPE.match(w) or _WAKE_SHAPE_B.match(w):
        return True
    if not 5 <= len(w) <= 7:
        return False
    a, b = w, WAKE_WORD   # Levenshtein distance <= 1
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) <= 1
    short, long_ = (a, b) if len(a) < len(b) else (b, a)
    return any(long_[:i] + long_[i + 1:] == short for i in range(len(long_)))


def voice_route(text, need_wake=False, faces=False):
    """Konuşmadan isteğe. Döner: {'action', 'tool', 'question', 'wake'}.

    action: 'ignore' (eller serbest kipte uyandırma sözcüğü yok ya da ses yok) | 'unclear' (bas-konuş ama anlaşılmadı)
    | 'wake' (yalnız "Rehber": sayfa dinlemeyi sürdürür) | 'stop' | 'read' | 'who' | 'tool' (tool: qr/money/color)
    | 'ask' (question: uyandırma sözcüğü atılmış soru; anında cevaplar da buradan, Bridge.ask)."""
    raw = ' '.join((text or '').split())
    words = _fold(re.sub(r"[^\w\s']+", ' ', raw)).split()
    wake_at = None
    if words and _near_wake(words[0]):
        wake_at = 0
    elif len(words) > 1 and words[0] in _WAKE_LEAD and _near_wake(words[1]):
        wake_at = 1
    else:   # "Hey Rehber" in up to three pieces
        wake_at = next((k for k in (2, 1, 0) if k < len(words) and _HEY_SHAPE.match(' '.join(words[:k + 1]))), None)
    if need_wake and wake_at is not None and _WAKE_COMPOUND.match(raw):   # no pause after it: a guide dog, a counsellor
        wake_at = None
    out = {'action': 'ignore', 'tool': None, 'question': '', 'wake': wake_at is not None}
    if not words:
        out['action'] = 'ignore' if need_wake else 'unclear'
        return out
    if need_wake and wake_at is None:
        return out
    question = raw
    if wake_at is not None:   # drop "Rehber," / "Hey Rehber" from the original (cased) text
        question = re.sub(r"^\W*(?:[\w']+\W+){%d}[\w']+[\s,.!?;:]*" % wake_at, '', raw, count=1)
    question = question.strip()
    q = _fold(re.sub(r"[^\w\s']+", ' ', question))
    q = re.sub(r'^lutfen |\s?lutfen$', '', q).strip()
    if not q:
        out['action'] = 'wake' if wake_at is not None else 'unclear'
        return out
    out['question'] = question
    if _STOP_RE.search(q):
        out['action'] = 'stop'
    elif faces and _WHO_RE.search(q):
        out['action'] = 'who'
    elif _QR_QUESTION_RE.search(q):
        out.update(action='tool', tool='qr')
    elif _MONEY_RE.search(q) and not _MONEY_GUARD.search(q):
        out.update(action='tool', tool='money')
    elif _COLOR_RE.search(q) and not _CRITICAL_GUARD.search(q):
        out.update(action='tool', tool='color')
    elif _READ_RE.search(q):
        out['action'] = 'read'
    else:
        out['action'] = 'ask'
    return out


# Each request gets the photo it needs (sayfa "Neden böyle söyledi?" -> Fotoğraf). flash: 'auto' = the user's flash
# mode (Oto: only when dim), 'dark' = only when dark (a scene far away: the LED reaches ~1 m and dazzles people),
# 'off' = never (faces). The user's own "Flaş: Kapalı" always wins; "Açık" lights every shot except a person.
# steady_s: the still-moment shutter's wait, at most the bridge's --steady-wait (None = all of it).
SHOT_PLANS = {
    'text': {'photo': True, 'flash': 'auto', 'glare': False, 'steady_s': None,
             'label': 'Yakın çekim yazı: sabit an beklendi, ortam loşsa flaş.'},
    'scene': {'photo': True, 'flash': 'dark', 'glare': False, 'steady_s': 0.3,
              'label': 'Uzak sahne: flaş yalnız karanlıkta, kısa bekleme.'},
    'person': {'photo': True, 'flash': 'off', 'glare': False, 'steady_s': None,
               'label': 'Kişi: flaşsız, göz kamaştırmaz.'},
    'money': {'photo': True, 'flash': 'auto', 'glare': False, 'steady_s': None,
              'label': 'Banknot: yakın çekim, ortam loşsa flaş.'},
    'qr': {'photo': True, 'flash': 'auto', 'glare': True, 'steady_s': None,
           'label': 'Karekod: önce canlı kare; gerekirse parlamayan kısık flaş.'},
    'color': {'photo': True, 'flash': 'auto', 'glare': True, 'steady_s': 0.3,
              'label': 'Renk: önce canlı kare; gerekirse kısık flaş.'},
    'light': {'photo': False, 'flash': 'off', 'glare': False, 'steady_s': 0.0,
              'label': 'Işık: canlı görüntüden ölçüldü, fotoğraf gerekmedi.'},
    'none': {'photo': False, 'flash': 'off', 'glare': False, 'steady_s': 0.0, 'label': 'Fotoğraf gerekmedi.'},
}


def shot_plan(action, tool=None, intent=None, question=''):
    """İsteğe göre çekim planı (SHOT_PLANS'tan bir kopya, 'name' ile)."""
    if action == 'read':
        name = 'text'
    elif action == 'who':
        name = 'person'
    elif action == 'tool':
        name = {'qr': 'qr', 'money': 'money', 'color': 'color', 'light': 'light'}.get(tool, 'text')
    elif action == 'ask':
        q = _fold(question)
        if intent == 'light':
            name = 'light'
        elif intent == 'color':
            name = 'color'
        elif _QR_QUESTION_RE.search(q):
            name = 'qr'
        elif intent not in _TEXT_INTENTS and _WHO_RE.search(q):
            name = 'person'
        elif intent not in _TEXT_INTENTS and _SCENE_RE.search(q):
            name = 'scene'
        else:
            name = 'text'
    else:
        name = 'none'
    return {'name': name, **SHOT_PLANS[name]}


def plan_shot_flash(luma, flash_mode, shot=None):
    """Çekim planına göre GPIO4 doluluğu (0..255). shot=None: eski davranış (plan_bench_flash)."""
    mode = (flash_mode or 'auto').strip().lower()
    if shot is None:
        return plan_bench_flash(luma, mode)
    want, glare = shot.get('flash', 'auto'), bool(shot.get('glare'))
    if mode == 'off' or want == 'off' or not shot.get('photo', True):
        return 0
    if mode == 'on':
        return plan_bench_flash(luma, 'on', glare)
    if want == 'dark' and (luma is None or luma >= 30.0):
        return 0
    return plan_bench_flash(luma, 'auto', glare)


# ---------------------------------------------------------------- medicine: expiry and dose in one question
_MED_EXPIRY_Q, _MED_DOSE_Q = 'Son kullanma tarihi ne?', 'Dozu ne?'


def medicine_parts(app, question):
    """'Son kullanma tarihi ve dozu ne?' -> ['Son kullanma tarihi ne?', 'Dozu ne?'], else None.

    services/ocr answer_question answers one intent per question (the first rule that matches), so a question that
    asks for both is answered in two parts. Each part of the question is classified by the service's own rules."""
    parts = [p for p in re.split(r'[,;]|\b(?:ve|ile|hem)\b', question or '', flags=re.IGNORECASE) if p.strip()]
    intents = {app.classify_question_intent(p) for p in parts}
    return [_MED_EXPIRY_Q, _MED_DOSE_Q] if {'expiry', 'dosage'} <= intents else None


def join_part_answers(answers):
    """One spoken answer of the answers to a question's parts: the expiry date, then the dose."""
    if len(answers) == 2 and answers[1].get('expired'):   # on an expired box the dose answer already starts with the warning
        return answers[1].get('answer', '')
    sentences = [s for a in answers for s in re.split(r'(?<=[.!?])\s+(?=[A-ZÇĞİÖŞÜ])', a.get('answer', '')) if s]
    last = {s: i for i, s in enumerate(sentences)}        # "Bileğini bir saniye sabit tut ..." once, at the end
    return ' '.join(s for i, s in enumerate(sentences) if last[s] == i)


def answer_question_parts(app, text, question, **kw):
    """app.answer_question, but a question asking for both the expiry date and the dose gets both."""
    parts = medicine_parts(app, question)
    if not parts:
        return app.answer_question(text, question=question, **kw)
    exp, dose = (app.answer_question(text, question=part, **kw) for part in parts)
    return {**exp, 'answer': join_part_answers([exp, dose]), 'intents': ['expiry', 'dosage']}


# ---------------------------------------------------------------- offline QR code reader (OpenCV)
# OpenCV's 1-D barcode reader names -> the ISO 15424 symbology prefix services/ocr/gs1.py expects.
_CV_BARCODE_PREFIX = {'EAN_13': ']E0', 'UPC_A': ']E0', 'EAN_8': ']E4'}


def _read_linear_barcodes(cv2, mats):
    """EAN-13 / EAN-8 / UPC-A with OpenCV's BarcodeDetector (no zxing); [] when unavailable."""
    factory = getattr(getattr(cv2, 'barcode', None), 'BarcodeDetector', None)
    if factory is None:
        return []
    detector = factory()
    for mat in mats:
        try:
            ok, infos, kinds, _ = detector.detectAndDecodeWithType(mat)
        except cv2.error:
            continue
        found = []
        for info, kind in zip(infos or (), kinds or ()):
            prefix = _CV_BARCODE_PREFIX.get(str(kind))
            if prefix and isinstance(info, str) and info.strip().isdigit():
                code = prefix + info.strip()
                if code not in found:
                    found.append(code)
        if found:
            return found
    return []


def _read_with_zxing(jpeg):
    """zxing-cpp kuruluysa QR + İTS DataMatrix + EAN/UPC + Code 128 (sunucuyla aynı okuyucu); yoksa None."""
    try:
        image = qr_mod.decode_jpeg_gray(jpeg)
        return qr_mod.read_qr_codes(image)
    except (qr_mod.QrUnavailable, ValueError):
        return None


def read_qr_jpeg(jpeg):
    """Çevrimdışı karekod + barkod okuma ve güvenli Türkçe anlatım (services/ocr/qr.py).

    Önce zxing-cpp (kuruluysa; İTS DataMatrix dahil), bulamazsa OpenCV QR + EAN/UPC."""
    codes = _read_with_zxing(jpeg) if jpeg else None
    if codes:
        return {'ok': True, 'answer': qr_mod.speech_for_codes(codes), 'codes': codes, 'kind': 'qr', 'diagnosis': ''}
    try:
        import cv2
        import numpy as np
    except ImportError:
        return {'ok': False, 'answer': qr_mod.NOT_INSTALLED, 'codes': [], 'kind': 'qr'}
    if not jpeg:
        return {'ok': False, 'answer': qr_mod.NOT_FOUND, 'codes': [], 'kind': 'qr'}
    try:
        img = cv2.imdecode(np.frombuffer(jpeg, np.uint8), cv2.IMREAD_COLOR)
    except cv2.error:
        img = None
    if img is None:
        return {'ok': False, 'answer': 'Görüntü çözülemedi.', 'codes': [], 'kind': 'qr'}
    det = cv2.QRCodeDetector()
    codes = []

    def _try(mat):
        try:
            ok, decoded, _, _ = det.detectAndDecodeMulti(mat)
            if ok and decoded:
                for s in decoded:
                    if isinstance(s, str) and s.strip() and s.strip() not in codes:
                        codes.append(s.strip())
        except cv2.error:
            pass
        if not codes:
            try:
                single, _, _ = det.detectAndDecode(mat)
                if isinstance(single, str) and single.strip():
                    codes.append(single.strip())
            except cv2.error:
                pass

    _try(img)
    if not codes:
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        _try(gray)
    if not codes:
        clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8)).apply(gray)
        _try(clahe)
    if not codes:
        codes = _read_linear_barcodes(cv2, (img, gray))
    speech = qr_mod.speech_for_codes(codes)
    return {'ok': bool(codes), 'answer': speech, 'codes': codes, 'kind': 'qr', 'diagnosis': '' if codes else 'no_qr'}


# ---------------------------------------------------------------- dual-cue Turkish Lira banknote recognizer
# TCMB E9 emission group: 5 (brown), 10 (red), 20 (green), 50 (orange), 100 (blue), 200 (violet).
# Zero-guessing (10 Dec 2026 audit): a denomination is spoken only when BOTH the E9 colour band AND a written cue
# (words or numeral, from either reader) show the same amount; never on a price label, in the dark or on a conflict.
TL_DENOMS = {
    5:   {'color': 'kahverengi', 'words': ('bes turk lirasi', 'bes lira')},
    10:  {'color': 'kırmızı',    'words': ('on turk lirasi', 'on lira')},
    20:  {'color': 'yeşil',      'words': ('yirmi turk lirasi', 'yirmi lira')},
    50:  {'color': 'turuncu',    'words': ('elli turk lirasi', 'elli lira')},
    100: {'color': 'mavi',       'words': ('yuz turk lirasi', 'yuz lira')},
    200: {'color': 'mor',        'words': ('iki yuz turk lirasi', 'iki yuz lira')},
}

_STANDALONE_NUM_RE = re.compile(r'(?<![\d.,:/-])(200|100|50|20|10|5)(?![\d.,:/-])')
_UNIT_AFTER_RE = re.compile(r'^\s*(?:mg|ml|mcg|g|gr|kg|cm|mm|km|saat|dakika|dk|adet|tablet|kapsul|%)\b')
_DECIMAL_PRICE_RE = re.compile(r'(?:₺|\btl\b)\s*\d|\d\s*,\s*\d{2}')
# A shelf or price label, in either order: "₺50", "50 TL", "TL 50", "50,00", "50.00", "İNDİRİM", "FİYAT", "KDV",
# "kuruş". An E9 note says "ELLİ TÜRK LİRASI" and "50", never "TL" or "₺" next to the number (10 Dec 2026 audit:
# "İNDİRİM 50 TL" on an orange label was spoken as a 50 TL note).
_PRICE_LABEL_RE = re.compile(r'(?:₺|\btl\b|\btry\b)\s*\d|\d\s*(?:₺|tl\b|try\b|krs\b)|\d\s*[,.]\s*\d{2}(?!\d)|'
                             r'\b(?:indirim\w*|fiyat\w*|kdv|kurus\w*|etiket\w*|kampanya\w*|birim|toplam\w*|'
                             r'tutar\w*|odenecek|satis)\b')


_NUMBER_BEFORE_RE = re.compile(r'\b(?:bir|iki|uc|dort|bes|alti|yedi|sekiz|dokuz|on|yirmi|otuz|kirk|elli|altmis|yetmis|'
                               r'seksen|doksan|yuz|bin|milyon|milyar)\s+$')


def looks_like_price_label(text):
    return bool(_PRICE_LABEL_RE.search(_fold(text)))


def _banknote_word_cues(text):
    f = _fold(text)
    if not f:
        return set()
    found = set()
    for val, d in TL_DENOMS.items():
        for m in re.finditer('|'.join(rf'\b{w}' for w in d['words']), f):
            # whole amounts only: "yuz elli lira" is not 50, "iki yuz lira" is not 100, "milyon lira" is not 10
            if not _NUMBER_BEFORE_RE.search(f[:m.start()]):
                found.add(val)
    return found


def _banknote_numeral_cues(text):
    if not text:
        return set()
    # Repair common OCR O->0 slips on banknotes ("2OO" -> "200", "1OO" -> "100", "5O" -> "50")
    repaired = re.sub(r'\b([125])([Oo]{1,2})\b', lambda m: m.group(1) + '0' * len(m.group(2)), text)
    if _DECIMAL_PRICE_RE.search(_fold(repaired)):
        return set()   # price tag like "₺50" or "20,00" is not a banknote
    found = set()
    for m in _STANDALONE_NUM_RE.finditer(repaired):
        tail = _fold(repaired[m.end():m.end() + 18])
        if _UNIT_AFTER_RE.match(tail):
            continue
        found.add(int(m.group(1)))
    return found


def _banknote_color_cues(jpeg):
    """Estimate E9 banknote color candidates from center 50% crop (returns (set[int], mean_luma))."""
    from PIL import Image
    try:
        with Image.open(io.BytesIO(jpeg)) as im:
            im = im.convert('RGB')
            w, h = im.size
            crop = im.crop((int(w * 0.2), int(h * 0.2), max(int(w * 0.8), 1), max(int(h * 0.8), 1)))
            small = crop.resize((48, 36), Image.Resampling.BILINEAR)
            raw = small.tobytes()
    except Exception:  # noqa: BLE001
        return set(), None
    total = len(raw) // 3
    if total == 0:
        return set(), None
    bins = [0] * 36
    vals, warm_vals, warm_sats = [], [], []
    chromatic = 0
    luma_sum = 0.0
    for i in range(0, len(raw), 3):
        r, g, b = raw[i], raw[i + 1], raw[i + 2]
        luma_sum += (77 * r + 150 * g + 29 * b) / 256.0
        hh, ss, vv = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
        vals.append(vv)
        if ss < 0.18 or vv < 0.16:
            continue
        chromatic += 1
        deg = hh * 360.0
        bins[min(35, int(deg // 10))] += 1
        if 12.0 <= deg <= 50.0:
            warm_vals.append(vv)
            warm_sats.append(ss)
    mean_luma = luma_sum / total
    if chromatic / total < 0.12 or mean_luma < 28.0:
        return set(), mean_luma
    frac = [c / chromatic for c in bins]
    # Score each E9 color family
    red_score = frac[34] + frac[35] + frac[0] + frac[1]
    warm_score = frac[1] + frac[2] + frac[3] + frac[4]
    green_score = sum(frac[8:17])
    blue_score = sum(frac[18:25])
    violet_score = sum(frac[25:34])
    scores = {
        'red': red_score, 'warm': warm_score, 'green': green_score,
        'blue': blue_score, 'violet': violet_score,
    }
    best_family, best_val = max(scores.items(), key=lambda kv: kv[1])
    if best_val < 0.34:
        return set(), mean_luma
    if best_family == 'red':
        return {10}, mean_luma
    if best_family == 'green':
        return {20}, mean_luma
    if best_family == 'blue':
        return {100}, mean_luma
    if best_family == 'violet':
        return {200}, mean_luma
    # Warm (brown 5 TL vs orange 50 TL): combine absolute value/saturation with relative value vs p90 highlight
    vals.sort()
    p90 = max(0.25, vals[int(0.9 * (len(vals) - 1))])
    mean_wv = (sum(warm_vals) / len(warm_vals)) if warm_vals else 0.55
    mean_ws = (sum(warm_sats) / len(warm_sats)) if warm_sats else 0.40
    rel = mean_wv / p90
    if mean_wv < 0.56 or (p90 > 0.72 and rel < 0.65):
        return {5}, mean_luma
    if mean_wv > 0.68 and mean_ws > 0.45 and (p90 <= 0.72 or rel > 0.76):
        return {50}, mean_luma
    return {5, 50}, mean_luma   # ambiguous warm lighting -> supports both, singles out neither


BANKNOTE_DARK_LUMA = 35.0   # LowLightAssist.h "dark": the colour band cannot be told apart below this


def recognize_banknote(jpeg, text='', ocr_text='', profile='yetiskin'):
    """Çift ipuçlu çevrimdışı Türk lirası tanıma. Emin değilse asla tahmin etmez.

    Söylemek için iki bağımsız ipucu aynı tutarı göstermeli: TCMB E9 renk bandı VE yazı/rakam. Karanlıkta, fiyat
    etiketinde ("50 TL", "İNDİRİM", "₺50"), çelişen tutarlarda ya da renk ile yazı uyuşmadığında söylemez."""
    prof = normalize_profile(profile)
    color_set, luma = _banknote_color_cues(jpeg)

    def refuse(diagnosis, answer):
        return {'ok': False, 'denomination': None, 'cues': [], 'kind': 'money', 'diagnosis': diagnosis,
                'answer': answer}

    if luma is None:
        return refuse('bad_image', 'Görüntü çözülemedi.')
    if luma < BANKNOTE_DARK_LUMA:
        return refuse('dark', 'Ortam karanlık, parayı okuyamadım. Işığı açıp parayı düz tutun.')
    if looks_like_price_label(text) or looks_like_price_label(ocr_text):
        return refuse('price_label', 'Bu bir fiyat etiketi gibi görünüyor, banknot değil. '
                                     'Parayı tek başına, düz tutup tekrar deneyin.')
    word_set = _banknote_word_cues(text) | _banknote_word_cues(ocr_text)
    vlm_nums = _banknote_numeral_cues(text)
    ocr_nums = _banknote_numeral_cues(ocr_text)

    amounts = word_set | vlm_nums | ocr_nums   # every amount the two readers saw written
    if len(amounts) > 1:
        return refuse('conflict', 'Paradan emin olamadım, birden fazla tutar görünüyor. '
                                  'Tek banknotu düz tutup tekrar deneyin.')
    if not amounts:
        if color_set:   # the colour band alone is one cue: never enough
            return refuse('unsure', 'Banknot tutarından emin olamadım. Parayı düz, katlamadan ve iyi ışıkta '
                                    'tekrar gösterin.')
        return refuse('no_note', 'Türk lirası banknot göremedim. Parayı kameranın ortasına düz tutun.')
    (amount,) = amounts
    if not color_set:   # written amount alone (e.g. "ELLİ TÜRK LİRASI" on a grey card): one cue
        return refuse('unsure', 'Banknot tutarından emin olamadım, paranın rengi seçilemedi. Parayı düz, '
                                'katlamadan ve iyi ışıkta tekrar gösterin.')
    if amount not in color_set:
        return refuse('conflict', 'Paranın rengi ile üzerindeki tutar uyuşmadı, emin olamadım. Tek banknotu düz '
                                  'tutup tekrar deneyin.')
    cues = []
    if amount in word_set:
        cues.append('yazı')
    if amount in vlm_nums:
        cues.append('rakam')
    if amount in ocr_nums:
        cues.append('ikinci okuyucu' if 'rakam' in cues else 'rakam (OCR)')
    cues.append('renk')
    reason = f"{cues[0]} ve renk"
    ans = f'{amount} Türk lirası.' if prof == 'uzman' else f'{amount} Türk lirası ({reason} uyuştu).'
    return {'ok': True, 'denomination': amount, 'cues': cues, 'kind': 'money', 'diagnosis': '', 'answer': ans}
