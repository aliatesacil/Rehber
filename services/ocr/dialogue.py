"""Short conversation memory for the wristband agent (docs/architecture/TELEFONSUZ_AJAN.md §4.7).

Before this module one push-to-talk was one isolated command. Here the agent keeps, per device
token and only in RAM, what its last answer did for two minutes, so the next press can build on it:

- "evet" / "hayır" answer the question the agent asked ("'Son kullanma tarihi ne' mi demek istedin?");
- "biraz daha" repeats the last volume or speech-rate step;
- "tekrar bak", "ya bu?" take a new photo in the last camera mode (the next item, the same question);
- "geri al" restores a comfort setting (quiet, volume, rate, profile) the last answer changed;
- "ne yapabilirsin" offers help topics and the next press picks one ("ayarlar").

It also finds the closest command to a misheard one (`suggest`) and splits two commands said in one
breath ("sesi aç ve oku", `split_clauses`). Pure functions over text plus one small store; agent.py
decides what to do with them. Nothing here is written to disk or logged.
"""
import dataclasses
import difflib
import re
import threading
import time
from collections import OrderedDict

from scene import tr_fold

DIALOGUE_TTL_S = 120.0    # a follow-up more than two minutes later starts a new conversation
LATE_SOS_S = 300.0        # an "evet" this long after "Acil yardım mı istiyorsun?" is asked again, never "Tamam."
PENDING_TTL_S = 45.0      # "evet" answers the agent's question only while the question is fresh
MAX_KEYS = 32
MAX_USER_CHARS = 160      # what the user said, kept only as context for the consented cloud tier
MAX_SPEECH_CHARS = 200


def fold_words(text):
    """Turkish-folded ASCII words: 'Işığı BUL!' -> 'isigi bul' (the same as agent.normalize_text)."""
    return ' '.join(re.sub(r'[^a-z0-9]+', ' ', tr_fold(str(text or ''))).split())


# --- The store --------------------------------------------------------------------------------
@dataclasses.dataclass
class Exchange:
    """What the last answer did. RAM only."""
    intent: str = ''
    source: str = ''
    user: str = ''           # the user's words, ≤ MAX_USER_CHARS (context for the cloud tier only)
    speech: str = ''         # the agent's answer, ≤ MAX_SPEECH_CHARS
    look: tuple = None       # (mode, question) of the last camera turn
    changed: tuple = ()      # ((action, old, new), ...): comfort settings the answer changed
    locked: tuple = ()       # safety / cloud settings it changed: "geri al" will not touch them
    step: tuple = None       # ('volume'|'rate', 'up'|'down'): what "biraz daha" repeats
    pending: dict = None     # {'kind': 'suggest', 'label', 'phrase'} or {'kind': 'help'}
    misses: int = 0          # answers in a row that understood nothing
    sos_at: float = None     # when the SOS countdown was last started in this conversation; None once it was stopped
    expired_sos: bool = False   # set by get(): "Acil yardım mı istiyorsun?" was asked, but longer ago than the TTL
    at: float = 0.0


class DialogueMemory:
    """Last exchange per key (one wristband per token), bounded, expiring; never persisted."""

    def __init__(self, ttl_s=DIALOGUE_TTL_S, pending_ttl_s=PENDING_TTL_S, max_keys=MAX_KEYS,
                 clock=time.monotonic):
        self.ttl_s = float(ttl_s)
        self.pending_ttl_s = float(pending_ttl_s)
        self.max_keys = int(max_keys)
        self._clock = clock
        self._items = OrderedDict()
        self._lock = threading.Lock()

    def get(self, key):
        """A copy of the last exchange while it is fresh, else None. A stale question is dropped."""
        with self._lock:
            item = self._items.get(key)
            if item is None:
                return None
            age = self._clock() - item.at
            if age > self.ttl_s:
                if age <= LATE_SOS_S and (item.expired_sos or (item.pending or {}).get('label') == 'Acil yardım'):
                    self._items[key] = Exchange(expired_sos=True, at=item.at)   # nothing of what was said is kept
                    return dataclasses.replace(self._items[key])
                del self._items[key]
                return None
            copy = dataclasses.replace(item)
            # a question that stayed open beside another command keeps its own start (`asked_at`)
            if copy.pending and self._clock() - copy.pending.get('asked_at', item.at) > self.pending_ttl_s:
                copy.expired_sos = copy.pending.get('label') == 'Acil yardım'
                copy.pending = None
            return copy

    def now(self):
        return self._clock()

    def put(self, key, exchange):
        exchange.user = ' '.join(str(exchange.user or '').split())[:MAX_USER_CHARS]
        exchange.speech = ' '.join(str(exchange.speech or '').split())[:MAX_SPEECH_CHARS]
        exchange.at = self._clock()
        with self._lock:
            self._items.pop(key, None)
            self._items[key] = exchange
            while len(self._items) > self.max_keys:
                self._items.popitem(last=False)

    def forget(self, key):
        with self._lock:
            self._items.pop(key, None)

    def __len__(self):
        with self._lock:
            return len(self._items)


# --- What the last answer changed --------------------------------------------------------------
# Only comfort settings can be undone with "geri al". Safety settings (obstacle, fall, alerts, the
# safety sounds) and the cloud consent change only on the user's own explicit words (§5), never by
# "geri al", which could otherwise switch off fall detection or send audio to the cloud.
UNDOABLE = {'quiet': 'quiet', 'volume': 'vol', 'rate': 'rate', 'profile': 'prof'}


def _state_value(value):
    if isinstance(value, bool):
        return '1' if value else '0'
    return str(value)


def changed_settings(actions, state):
    """((action, old, new), ...) for the undoable settings in `actions` whose old value the device
    reported in X-Device-State."""
    out = []
    for name, value in actions:
        key = UNDOABLE.get(name)
        if key is None or key not in (state or {}):
            continue
        old = _state_value(state[key])
        if old != value:
            out.append((name, old, value))
    return tuple(out)


def step_of(actions):
    """('volume'|'rate', direction) when the answer moved volume or speech rate one way."""
    for name, value in actions:
        if name == 'volume' and value in ('up', '2'):
            return ('volume', 'up')
        if name == 'volume' and value in ('down', '0'):
            return ('volume', 'down')
    return None


# --- Follow-up phrases (folded text) ------------------------------------------------------------
_YES = {'evet', 'evt', 'he', 'hi', 'tamam', 'olur', 'aynen', 'dogru', 'tabii', 'tabi', 'elbette',
        'kesinlikle', 'istiyorum', 'yap', 'yapalim', 'lutfen', 'onu', 'evettir', 'peki'}
_NO = {'hayir', 'yok', 'istemiyorum', 'istemedim', 'olmaz', 'yanlis', 'degil', 'vazgec', 'vazgectim'}
_ANSWER_FILLER = {'o', 'bu', 'onu', 'bunu', 'ben', 'demek', 'istedim', 'gerek', 'hic', 'ya', 'efendim',
                  'abi', 'abla', 'canim', 'de', 'da', 'zaten', 'ama'}


def classify_answer(norm):
    """'yes' / 'no' for a short answer to the agent's question, else None ("evet ama sesi kıs" is a
    new command, not an answer)."""
    words = norm.split()
    if not words or len(words) > 5:
        return None
    if any(w not in _YES and w not in _NO and w not in _ANSWER_FILLER for w in words):
        return None
    yes = any(w in _YES for w in words)
    no = any(w in _NO for w in words) or 'gerek' in words
    if yes == no:
        return None
    return 'yes' if yes else 'no'


_ACK = {'tamam', 'peki', 'anladim', 'anlasildi', 'oldu', 'guzel', 'super', 'harika', 'iyi', 'tamamdir',
        'okey', 'ok', 'oke', 'evet', 'hayir', 'olur', 'aynen'}


def is_ack(norm):
    """"tamam", "anladım", "güzel": nothing to do (said after an answer)."""
    words = norm.split()
    return bool(words) and len(words) <= 3 and all(w in _ACK or w in _ANSWER_FILLER for w in words) \
        and any(w in _ACK for w in words)


_MORE_WORDS = {'biraz', 'bir', 'tik', 'kac', 'azicik', 'az', 'daha', 'da', 'de', 'cok', 'lutfen', 'hala',
               'sesi', 'ses'}
# "yavaş" / "hızlı" are left to the fast path's speech-rate rule ("biraz daha yavaş" is the rate even
# right after a volume change); "aç" / "kıs" name the volume, "artır" / "azalt" whatever moved last.
_UP_WORDS = {'ac', 'artir', 'arttir', 'yukselt', 'yuksek', 'fazla'}
_DOWN_WORDS = {'kis', 'azalt', 'dusur', 'alcalt', 'hafiflet'}
VOLUME_WORDS = {'ac', 'kis', 'sesi', 'ses', 'yuksek', 'yukselt', 'alcalt'}


def more_direction(norm):
    """'same' / 'up' / 'down' for "biraz daha", "biraz daha kıs", "daha da"; None otherwise."""
    words = norm.split()
    if not words or len(words) > 5 or 'daha' not in words:
        return None
    direction = 'same'
    for w in words:
        if w in _UP_WORDS:
            direction = 'up' if direction in ('same', 'up') else None
        elif w in _DOWN_WORDS:
            direction = 'down' if direction in ('same', 'down') else None
        elif w not in _MORE_WORDS:
            return None
        if direction is None:
            return None
    return direction


def is_bare_more(norm):
    """"biraz daha", "daha", "bir tık daha": nothing named, so the last step decides."""
    words = norm.split()
    return bool(words) and 'daha' in words and all(w in _MORE_WORDS for w in words) and norm != 'bir daha'


# "tekrar bak", "bir daha dene", "yeniden çek": a new photo, even without a remembered camera turn.
_RELOOK_EXPLICIT_RE = re.compile(
    r'^(?:(?:peki|simdi|hadi|hayir|olmadi|yanildin|yanlis(?:\s+(?:okudun|gordun|soyledin))?)\s+)*'
    r'(?:tekrar|bir\s+daha|yeniden|simdi)\s+(?:bak\w*|dene\w*|cek\w*)(?:\s+(?:bakalim|lutfen))?$'
    r'|^(?:hayir\s+)?yanlis\s+(?:okudun|okudunuz|gordun|gordunuz)$')
# "ya bu?", "peki bunun?", "bu da", "şimdi?": only right after a camera answer (the next item).
_RELOOK_CONTEXT_RE = re.compile(
    r'^(?:peki\s+)?(?:ya\s+)?(?:bu|bunu|bunun|buna|su|sunu|sunun)\s+(?:da|de|ne\s+peki)(?:\s+(?:bak\w*|oku\w*))?$'
    r'|^(?:peki|ya)\s+(?:ya\s+)?(?:bu|bunu|bunun|su|sunu)(?:\s+peki)?$'
    r'|^(?:simdi|ya\s+simdi|peki\s+simdi)(?:\s+(?:bak\w*|ne\s+peki|peki))?$')


# "Geri alma", "geri almayın", "tekrar bakma", "geri al değil", "istemiyorum", "kalsın", "vazgeç": the follow-up is
# refused, never run (safety review of 17 Dec 2026: "Geri alma, kalsın" undid the last setting, "Tekrar bakma" took a
# photo). The negative imperative of the follow-up verbs, the polite and third-person negatives of any verb, and the
# refusing words.
_NEGATED_RE = re.compile(
    r'\b(?:al|getir|don|bak|dene|cek|yap)m[ae](?:y[iu]n(?:iz)?|s[iu]n(?:lar)?|y[iu]z|z|d[iu]\w*|y[iu]m)?\b|'
    r'\b\w{2,}m[ae]y[iu]n(?:iz)?\b|\b\w{2,}m[ae]s[iu]n\b|\bdegil\w*|\bistemiyorum\b|\bistemem\b|\bkalsin\b|'
    r'\bvazgec\w*|\bgerek\s+yok\b|\bolmasin\b|\bdokunma\w*')


def is_negated(norm):
    """True when folded words refuse rather than ask ("geri alma", "tekrar bakmayın", "kalsın", "vazgeçtim")."""
    return bool(_NEGATED_RE.search(norm or ''))


def refused_follow_up(norm):
    """'undo' / 'relook' when the words name that follow-up but refuse it ("geri alma, kalsın"), else None."""
    if not is_negated(norm):
        return None
    if _UNDO_RE.search(norm):
        return 'undo'
    if _RELOOK_EXPLICIT_RE.match(norm) or re.search(r'\b(?:tekrar|bir\s+daha|yeniden)\s+bak\w*', norm):
        return 'relook'
    return None


def relook_kind(norm):
    """'explicit' ("tekrar bak"), 'context' ("ya bu?") or None: a new photo in the last camera mode. Never for a
    refusal ("tekrar bakma")."""
    if not norm or is_negated(norm):
        return None
    if _RELOOK_EXPLICIT_RE.match(norm):
        return 'explicit'
    if _RELOOK_CONTEXT_RE.match(norm):
        return 'context'
    return None


_UNDO_RE = re.compile(r'\bgeri\s+al\w*|\bgeri\s+getir\w*|\bgeri\s+don(?:e?lim|sun|sene|ebilir\w*)?\b|\beski\s+(?:hal\w*|ayar\w*)|'
                      r'\bonceki\s+(?:hal\w*|ayar\w*)|\beskisi\s+gibi\b|\bdegisikligi\s+(?:geri\s+)?iptal\w*')


def is_undo(norm):
    """"Geri al", "eski haline getir"; never "geri alma" / "geri almayın" / "eski ayar kalsın" (refused_follow_up)."""
    return bool(_UNDO_RE.search(norm)) and not is_negated(norm)


# --- Help topics ----------------------------------------------------------------------------------
HELP_TOPICS = ('buttons', 'read', 'walk', 'alarms', 'reminders', 'shop', 'settings', 'sounds', 'emergency', 'conversation')
_TOPIC_RES = (
    # first: "okuma tuşu" is about the button, not about reading
    ('buttons', re.compile(r'\btus\w*|\bdugme\w*')),
    ('alarms', re.compile(r'^alarm(?:lar)?(?:\s+(?:nasil|hakkinda|icin)\b.*)?$|\balarm\w*\s+kur\w*|\bcalar\s+saat\w*')),
    ('reminders', re.compile(r'\bhatirlat\w*|\bzamanlayici\w*')),
    ('shop', re.compile(r'\bsiparis\w*|\balisveris\w*')),
    # narrow: "yolda kaldım yardım et" and "yürürken düştüm" are calls for help, not this heading
    ('walk', re.compile(r'\byolda\s+kullan\w*|^(?:yol|yolda|yuruyus)$|\bcanli\s+bakis\w*')),
    ('read', re.compile(r'\boku\w*|\byazi\w*|\bkamera\w*|\bsoru\w*|\betiket\w*|\bilac\w*')),
    ('settings', re.compile(r'\bayar\w*|\bhiz\w*|\bprofil\w*|\bsessiz\w*|\bses\s+duzey\w*')),
    ('sounds', re.compile(r'\bses\w*|\balarm\w*|\bdinle\w*|\bduy\w*')),
    ('emergency', re.compile(r'\bacil\w*|\bsos\b|\bguvenlik\w*|\bdusme\w*|\btehlike\w*')),
    ('conversation', re.compile(r'\bkonusma\w*|\bsohbet\w*|\btekrar\w*|\banlama\w*')),
)


def help_topic(norm):
    """The help topic a short answer names ("ayarlar", "okuma nasıl"), or None."""
    for topic, pattern in _TOPIC_RES:
        if pattern.search(norm):
            return topic
    return None


# --- Two commands in one breath -----------------------------------------------------------------------
_JOINERS = r'(?:ve|sonra|ardından|ardindan|bir\s+de|daha\s+sonra|ayrıca|ayrica)'
_SPLIT_RE = re.compile(r'\s*(?:[,;]\s*(?:' + _JOINERS + r'\s+)?|\s' + _JOINERS + r'\s)\s*', re.IGNORECASE)


def split_clauses(text):
    """"Sesi aç ve son kullanma tarihine bak" -> ['Sesi aç', 'son kullanma tarihine bak']."""
    flat = ' ' + ' '.join(str(text or '').split()) + ' '
    parts = [p.strip(' .!?') for p in _SPLIT_RE.split(flat)]
    return [p for p in parts if p]


# --- "Bunu mu demek istedin?" ------------------------------------------------------------------------
# (spoken label, phrasings). On "evet" the agent runs the label itself through the fast path, so
# every label must be a sentence the fast path understands (a unit test checks this). A phrasing one ordinary word away
# from another thing stays out (20 Dec 2026, 2.054 transcripts the fast path missed: "sessiz kipe geç" took "Sessiz gece.",
# "karekod" "Karekök.", "okur musun" "Kuru mu?"; agent.repair_spacing hears their joined spellings). Setup and
# switching a safety feature off are never suggested: those need the user's own clear words.
SUGGESTIONS = (
    ('Oku', ('oku', 'yaziyi oku', 'bunu oku', 'metni oku')),
    ('Saat kaç', ('saat kac', 'saat kac oldu')),
    ('Bugün günlerden ne', ('bugun gunlerden ne', 'bugun ne gunu', 'tarih ne', 'ayin kaci')),
    ('Pil ne durumda', ('pil ne durumda', 'sarj ne durumda', 'pil kac')),
    ('Sesi aç', ('sesi ac', 'sesi yukselt', 'sesi artir')),
    ('Sesi kıs', ('sesi kis', 'sesi azalt', 'sesi dusur')),
    ('Sessiz moda geç', ('sessiz moda gec', 'sessiz mod')),
    ('Daha yavaş konuş', ('daha yavas konus', 'yavas konus')),
    ('Daha hızlı konuş', ('daha hizli konus', 'hizli konus')),
    ('Tekrar et', ('tekrar et', 'tekrarla', 'bir daha soyle')),
    ('Özetle', ('ozetle', 'ozet gec')),
    ('Bu ne renk', ('bu ne renk', 'rengi ne')),
    ('Bu kaç lira', ('bu kac lira', 'kac liralik')),
    ('Fiyatı ne', ('fiyati ne', 'fiyat ne', 'ne kadar tutuyor')),
    ('Son kullanma tarihi ne', ('son kullanma tarihi ne', 'son kullanma tarihi', 'skt ne')),
    ('Dozu ne', ('dozu ne', 'doz ne', 'nasil kullanilir')),
    ('Gluten var mı', ('gluten var mi', 'icinde gluten var mi')),
    ('Önümde ne var', ('onumde ne var', 'etrafimda ne var', 'bu ne')),
    ('Karekodu oku', ('karekodu oku', 'kare kodu oku', 'qr kodu oku', 'qr oku', 'kuar kodu oku', 'kuar oku')),
    ('Işık açık mı', ('isik acik mi', 'isik var mi')),
    ('Işığı bul', ('isigi bul', 'isik nerede')),
    ('Alarm dinle', ('alarm dinle', 'alarmlari dinle')),
    ('Neredeyim', ('neredeyim', 'konumum ne')),
    ('Nabzımı ölç', ('nabzimi olc', 'nabzim kac', 'nabiz olc')),
    ('Ne yapabilirsin', ('ne yapabilirsin', 'yardim')),
    ('Acil yardım', ('acil yardim', 'imdat')),
    ('Durdur', ('durdur', 'konusmayi durdur')),
)
# Chosen on noisy synthetic speech (Piper dfki + ESC-50 noise at 5/0/-3 dB, Whisper small, tuning seed
# 24): of 135 transcripts the fast path missed, 33 got a guess, 31 of them right; 0 of 418 everyday
# sentences got one. Held-out result: services/ocr/README.md, "Konuşma belleği".
SUGGEST_MIN = 0.70
SUGGEST_MARGIN = 0.03       # the runner-up (another command) must be this far behind
SUGGEST_MAX_WORDS = 8       # a long sentence is not a misheard short command
# When the spelling decides nothing, the sound may (phonetic_similarity): 20 Dec 2026 on the same 2.054 transcripts 161 -> 164
# right guesses, the wrong ones (28), everyday sentences (3) and other speech (6) unchanged; at 0.76 two more were wrong.
SUGGEST_PHONETIC = 0.80
SUGGEST_PHONETIC_MARGIN = 0.05


def _ratio(a, b):
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()


def _token_score(words, target):
    """Length-weighted best match of each target word among the heard words (and heard word pairs:
    Whisper splits and joins Turkish words: 'kare kod' / 'karekod')."""
    heard = list(words) + [a + b for a, b in zip(words, words[1:])]
    total = sum(len(t) for t in target)
    got = sum(len(t) * max(_ratio(t, h) for h in heard) for t in target)
    recall = got / total
    # precision: heard words that match nothing in the target pull the score down
    tjoined = list(target) + [a + b for a, b in zip(target, target[1:])]
    htotal = sum(len(h) for h in words)
    hgot = sum(len(h) * max(_ratio(h, t) for t in tjoined) for h in words)
    precision = hgot / htotal
    return 2 * precision * recall / (precision + recall) if precision + recall else 0.0


def similarity(norm, phrase):
    words = norm.split()
    target = phrase.split()
    if not words or not target:
        return 0.0
    return max(_ratio(norm, phrase), _token_score(words, target))


def rank(text):
    """[(score, label), ...] best first, one entry per label."""
    norm = fold_words(text)
    out = []
    for label, phrasings in SUGGESTIONS:
        out.append((max(similarity(norm, p) for p in phrasings), label))
    out.sort(reverse=True)
    return out


def suggest(text, min_score=SUGGEST_MIN, margin=SUGGEST_MARGIN):
    """(label, score) of the one command the misheard `text` is close to, else None."""
    norm = fold_words(text)
    if not norm or len(norm.split()) > SUGGEST_MAX_WORDS:
        return None
    ranked = rank(norm)
    (best, label), (second, _) = ranked[0], ranked[1]
    if best >= min_score and best - second >= margin:
        return label, best
    if len(norm.split()) > RECOVER_MAX_WORDS:
        return None
    heard = sorted(((max(phonetic_similarity(norm, p) for p in phrasings), label)
                    for label, phrasings in SUGGESTIONS), reverse=True)
    if heard[0][0] < SUGGEST_PHONETIC or heard[0][0] - heard[1][0] < SUGGEST_PHONETIC_MARGIN:
        return None
    return heard[0][1], heard[0][0]


# --- Misheard-command recovery (before the model) -------------------------------------------------------
# Whisper's errors on short commands are mostly phonetic (17 Dec 2026 evidence: "Geri al." heard as "Gidin al.",
# "Sesi aç." as "Sesi a ç.", "Gerial."): voiced/unvoiced pairs (d/t, g/k, b/p), close vowels (e/i, o/u), r/l/d
# flaps, a dropped h or y, and words split or joined. `phonetic_similarity` is a weighted edit distance over the
# folded spelling without spaces and doubled letters, so those cost little and a different word costs a lot.
# `recover` runs before the model, so it must be precise: only short utterances, a clear winner, and the
# follow-ups ("geri al", "tekrar bak") only when the conversation makes them possible. Thresholds were chosen on
# scripts/tests/eval_agent_quality.py's dev split, the seed-30 transcripts of eval_voice_commands.py and short
# everyday sentences (tests/service/agent_quality_test.py): none of those got a wrong recovery.
_VOWELS = frozenset('aeiou')
_SUB_COST = {}


def _pair(a, b, cost):
    _SUB_COST[(a, b)] = _SUB_COST[(b, a)] = cost


for _a in _VOWELS:
    for _b in _VOWELS:
        if _a != _b:
            _pair(_a, _b, 0.5)
for _a, _b, _cost in (('e', 'i', 0.35), ('o', 'u', 0.35), ('a', 'e', 0.45), ('t', 'd', 0.25), ('k', 'g', 0.25),
                      ('p', 'b', 0.25), ('f', 'v', 0.3), ('s', 'z', 0.3), ('c', 'j', 0.3), ('s', 'c', 0.5),
                      ('r', 'l', 0.5), ('m', 'n', 0.5), ('t', 'r', 0.6), ('d', 'r', 0.6), ('k', 'h', 0.6),
                      ('y', 'i', 0.5), ('n', 'l', 0.6), ('d', 'n', 0.6)):
    _pair(_a, _b, _cost)
_INDEL_COST = {'h': 0.5, 'y': 0.5, 'r': 0.7, 'n': 0.8}


def _indel(ch):
    return 0.6 if ch in _VOWELS else _INDEL_COST.get(ch, 1.0)


def _squash(text):
    return re.sub(r'(.)\1+', r'\1', fold_words(text).replace(' ', ''))


def phonetic_similarity(a, b):
    """1 - weighted edit distance / longer length over the squashed spellings: 'Gerial' ~ 'geri al' = 1.0,
    'Gidin al' ~ 'geri al' ≈ 0.75, 'Sesin çok hoş' ~ 'sesi kıs' ≈ 0.69."""
    x, y = _squash(a), _squash(b)
    if not x or not y:
        return 0.0
    prev = [0.0]
    for ch in y:
        prev.append(prev[-1] + _indel(ch))
    for cx in x:
        cur = [prev[0] + _indel(cx)]
        for j, cy in enumerate(y, 1):
            sub = 0.0 if cx == cy else _SUB_COST.get((cx, cy), 1.0)
            cur.append(min(prev[j] + _indel(cx), cur[j - 1] + _indel(cy), prev[j - 1] + sub))
        prev = cur
    return max(0.0, 1.0 - prev[-1] / max(len(x), len(y)))


# Follow-ups whose meaning depends on the last answer; offered to `recover` only when it is possible.
FOLLOW_UPS = (
    ('Geri al', ('geri al', 'geri getir')),        # the last answer changed a setting
    ('Tekrar bak', ('tekrar bak', 'bir daha bak')),  # the last answer was a camera turn
)
RECOVER_ASK = 0.82          # ask "'…' mı demek istedin?" (the model would otherwise get the words)
RECOVER_MARGIN = 0.05       # the runner-up must be this far behind
RECOVER_FOLLOW_UP = 0.72    # a follow-up the conversation makes likely is asked back from here ...
RECOVER_FOLLOW_UP_RUN = 0.80   # ... and runs at once from here (undo / a new photo), never when refused
RECOVER_MAX_WORDS = 4


# A pointing object and the softeners a short command carries, in either order ("Oku şunu", "şunu oku", "bunu bir oku
# bakalım"): the command word is compared without them too (18 Dec 2026 v3 bench: "Oko şunu." was not recovered while
# "Oko bunu." was, only because "bunu oku" is a phrasing of the table).
_OBJECT_WORDS = frozenset(('bunu', 'sunu', 'onu', 'bunlari', 'sunlari', 'onlari', 'lutfen', 'hadi', 'bakalim', 'bi',
                           'bir', 'sen', 'simdi', 'rehber', 'biraz', 'azicik', 'birazcik', 'daha'))


def _without_objects(norm):
    words = norm.split()
    rest = [w for w in words if w not in _OBJECT_WORDS]
    return ' '.join(rest) if rest and len(rest) < len(words) and len(''.join(rest)) >= 3 else None


def recover_rank(text, follow_ups=()):
    """[(score, label), ...] best first over SUGGESTIONS and the allowed FOLLOW_UPS, phonetic or spelled; also for the
    words without a pointing object or a softener (_OBJECT_WORDS)."""
    norm = fold_words(text)
    forms = [norm] + [f for f in (_without_objects(norm),) if f]
    out = []
    for label, phrasings in SUGGESTIONS + tuple(f for f in FOLLOW_UPS if f[0] in follow_ups):
        out.append((max(max(similarity(n, p), phonetic_similarity(n, p)) for p in phrasings for n in forms), label))
    out.sort(reverse=True)
    return out


def recover(text, follow_ups=()):
    """(label, score, 'run' | 'ask') for a short utterance that is most likely a misheard command, else None.

    `follow_ups` names the FOLLOW_UPS labels the conversation allows ('Geri al' after a setting change, 'Tekrar
    bak' after a camera turn); only those run at once (they restore a comfort setting or take a new photo), from
    RECOVER_FOLLOW_UP_RUN, and are asked between RECOVER_FOLLOW_UP and it; a refusal ("geri alma") never matches. A
    command of the table is always asked ("'Saat kaç' mı demek istedin?"), as `suggest` asks: an "evet" runs it,
    and the SOS among them goes through that confirm path too."""
    norm = fold_words(text)
    if not norm or len(norm.split()) > RECOVER_MAX_WORDS or len(norm) > 40:
        return None
    ranked = recover_rank(norm, follow_ups)
    (best, label), second = ranked[0], ranked[1][0] if len(ranked) > 1 else 0.0
    if label in follow_ups:
        if is_negated(norm) or best < RECOVER_FOLLOW_UP or best - second < RECOVER_MARGIN:
            return None
        return label, best, 'run' if best >= RECOVER_FOLLOW_UP_RUN else 'ask'
    if best < RECOVER_ASK or best - second < RECOVER_MARGIN:
        return None
    return label, best, 'ask'


# The fast path takes any short "bu ne …" or "nerede…" as a scene description; when the words are much closer to
# another command ("Bu ne reng?" -> 'Bu ne renk', "Neredeyi." -> 'Neredeyim'), that command is asked back instead.
DESCRIBE_LABEL = 'Önümde ne var'
RECOVER_INSTEAD = 0.88
RECOVER_INSTEAD_MARGIN = 0.10   # ahead of the scene description's own phrasings


def misheard_describe(text):
    """The label a short utterance taken as a scene description most likely was, else None."""
    norm = fold_words(text)
    if not norm or len(norm.split()) > RECOVER_MAX_WORDS or len(norm) > 40:
        return None
    ranked = recover_rank(norm)
    best, label = ranked[0]
    describe = next(score for score, name in ranked if name == DESCRIBE_LABEL)
    if label == DESCRIBE_LABEL or best < RECOVER_INSTEAD or best - describe < RECOVER_INSTEAD_MARGIN:
        return None
    return label


# Model answers that only say they did not understand ("Ne demek istediğinizi anlayamadım, tekrar söyler misiniz?"):
# the agent then offers the closest command instead (Agent._from_llm).
_CONFUSED_RE = re.compile(r'\banla(?:ya)?m[ai](?:dim|di|yorum|yor)\w*|\btekrar\s+(?:soyle|eder)\w*|'
                          r'\bne\s+demek\s+iste\w*|'
                          r'\bdaha\s+(?:acik|net)\s+(?:soyle|bir)\w*|\bne\s+(?:yapmami|gitmemi|istedig)\w*\s+'
                          r'(?:\w+\s+){0,2}(?:anla|soyle|belirt)\w*')


def is_confused(speech):
    """True for a model answer that only asks the user to say it again."""
    return bool(_CONFUSED_RE.search(fold_words(speech)))


# --- "Biraz daha anlat", "detay ver", "bir tane daha": more about the last answer ---------------------------------
# After a model answer these go back to the model with the conversation (never to the camera: "anlat" alone is a
# scene description on the fast path); a detail request may be longer than the usual one or two sentences.
_DETAIL_RE = re.compile(
    r'\bdetay\w*|\bayrinti\w*|\bdaha\s+fazla\s+(?:bilgi|anlat|soyle|ac)\w*|^daha\s+fazla$|'
    r'\bbiraz\s+daha\s+(?:anlat|ac|acikla|bilgi)\w*|\bdaha\s+(?:cok|genis|uzun)\s+anlat\w*|\bacikla\w*|'
    r'^(?:bunu\s+|onu\s+)?(?:biraz\s+)?(?:daha\s+)?acar\s+m[iu]s\w*$|^devam\s+et\w*$|\bdevamini\s+(?:anlat|soyle)\w*|'
    r'^(?:anlatma|soyleme)ya\s+devam\s+et\w*$')
_ANOTHER_RE = re.compile(
    r'^(?:peki\s+)?(?:bir\s+tane\s+daha|baska\s+(?:bir\s+)?(?:tane|oneri|ornek|fikir|bir\s+sey)\w*|baska)'
    r'(?:\s+(?:anlat|soyle|ver|oner|var\s+m[iu])\w*)?(?:\s+lutfen)?$')


def detail_request(norm):
    """'detail' ("biraz daha anlat", "detay ver"), 'another' ("bir tane daha anlat") or None, on folded words."""
    if not norm or len(norm.split()) > 6:
        return None
    if _DETAIL_RE.search(norm):
        return 'detail'
    if _ANOTHER_RE.match(norm):
        return 'another'
    return None


# --- Turkish -------------------------------------------------------------------------------------
_BACK_VOWELS = {'a': 'mı', 'ı': 'mı', 'o': 'mu', 'u': 'mu', 'e': 'mi', 'i': 'mi', 'ö': 'mü', 'ü': 'mü'}


def question_particle(phrase):
    """'Saat kaç' -> 'mı', 'Oku' -> 'mu', 'Son kullanma tarihi ne' -> 'mi' (vowel harmony)."""
    for ch in reversed(str(phrase).replace('I', 'ı').replace('İ', 'i').lower()):
        if ch in _BACK_VOWELS:
            return _BACK_VOWELS[ch]
    return 'mi'
