"""Spoken reminders and timers for the wristband (docs/architecture/TELEFONSUZ_AJAN.md §4.8).

"On dakika sonra hatırlat", "saat dokuzda ilacımı hatırlat", "beş dakikalık zamanlayıcı kur".
The server turns the sentence into whole minutes from now (1..1440) and sends the wristband the
`remind=<minutes>` action; the wristband keeps the timer itself (it works without Wi-Fi) and, when
it runs out, vibrates, says "Hatırlatma zamanı." from its own clips and asks the server for the
words with the fixed `X-Agent-Text` DUE_TEXT. The words stay here, in RAM, until then.

Pure functions plus one small store; agent.py wires them in. Nothing is written to disk or logged.
"""
import dataclasses
import datetime
import re
import threading
import time
from collections import OrderedDict

from scene import tr_fold

MAX_MINUTES = 1440          # 24 h: the wristband's timer is relative and does not survive a reboot
MAX_PER_KEY = 4             # = kReminderSlots in firmware/poc/PocRuntime.h
MAX_LABEL_CHARS = 80
DUE_GRACE_S = 120           # a due request matches reminders up to this early (clock drift, a busy wristband)
FIRED_TTL_S = 600           # "ertele" works for ten minutes after a reminder went off
DUE_TEXT = 'hatırlatma zamanı'   # X-Agent-Text the wristband sends when a timer runs out
WAKE_LABEL = 'uyandırma'          # "beni sabah yedide uyandır": said back as "Uyanma vakti."
SNOOZE_DEFAULT_MIN = 5


def fold_words(text):
    return ' '.join(re.sub(r'[^a-z0-9]+', ' ', tr_fold(str(text or ''))).split())


# --- Turkish numbers --------------------------------------------------------------------------
_ONES = {'bir': 1, 'iki': 2, 'uc': 3, 'dort': 4, 'bes': 5, 'alti': 6, 'yedi': 7, 'sekiz': 8, 'dokuz': 9}
_TENS = {'on': 10, 'yirmi': 20, 'otuz': 30, 'kirk': 40, 'elli': 50, 'altmis': 60, 'yetmis': 70,
         'seksen': 80, 'doksan': 90}
# A number word may carry a case ending: "dokuzda", "ona", "beşte", "yediye".
_CASE = r'(?:d[ae]|t[ae]|y[ae]|[ae]|ya|ye|ı|i|u|ü)?'


_DIGITS_CASE_RE = re.compile(r'(\d{1,4})(?:d[ae]|t[ae]|y[ae]|[ae])?')
_STEMS = {'dord': 4}   # "dörde", "dördüncü": t -> d before a vowel


def _word_value(word):
    """'dokuzda' -> 9, 'ona' -> 10, 'otuz' -> 30, '15' -> 15, '3te' -> 3; None if not a number."""
    digits = _DIGITS_CASE_RE.fullmatch(word)
    if digits:
        return int(digits.group(1))
    for stem, value in _STEMS.items():
        if word.startswith(stem) and re.fullmatch(_CASE, word[len(stem):]):
            return value
    for table in (_TENS, _ONES):
        for name, value in table.items():
            if word == name or (word.startswith(name) and re.fullmatch(_CASE, word[len(name):] or '')):
                return value
    return None


def number_at(words, i):
    """(value, next index) for a number written in digits or Turkish words ("kırk beş") at words[i]."""
    if i >= len(words):
        return None, i
    first = _word_value(words[i])
    if first is None:
        return None, i
    if words[i][0].isdigit():
        return first, i + 1
    if first in _TENS.values() and first < 100 and i + 1 < len(words):
        second = _word_value(words[i + 1])
        if second is not None and second < 10 and not words[i + 1].isdigit() and words[i] in _TENS:
            return first + second, i + 2
    return first, i + 1


# --- When ---------------------------------------------------------------------------------------
@dataclasses.dataclass
class When:
    minutes: int                 # whole minutes from now, 1..MAX_MINUTES (or more: the caller refuses)
    at: datetime.datetime = None  # wall clock time for an absolute time ("saat dokuzda")
    used: tuple = ()             # indexes of the folded words that made the time (for the label)
    timer: bool = False          # "beş dakikalık" / "zamanlayıcı": counted, not a time of day


_UNIT = {'saniye': 's', 'sn': 's', 'dakika': 'm', 'dk': 'm', 'saat': 'h'}
_UNIT_RE = re.compile(r'^(saniye|sn|dakika|dk|saat)\w*$')
_DAYPARTS = {'sabah': 'am', 'oglen': 'noon', 'ogle': 'noon', 'ogleden': 'pm', 'aksam': 'pm', 'gece': 'night'}


# The reminder's own verb: of two separate durations the one said for it wins ("otobüs on iki dakika sonra gelecek; on
# dakika sonra beni uyar" -> 10, 19 Dec 2026 v7, where both were added up to 22).
_REMIND_VERB_RE = re.compile(r'^(?:hatirlat|uyar|uyandir|haber|bildir|soyle|ottur|cal)')


def _relative(words):
    """"10 dakika sonra", "yarım saat", "bir buçuk saat", "2 saat 15 dakika", "çeyrek saat". Parts add up only when
    they follow each other (or with "ve" between); of separate durations, the last one before the reminder's verb, else
    the first after it, else the first."""
    groups, i = [], 0   # [total, used set, last index]
    while i < len(words):
        w = words[i]
        part = None
        if w in ('yarim', 'ceyrek') and i + 1 < len(words) and words[i + 1].startswith('saat'):
            part, end = (30 if w == 'yarim' else 15), i + 1
        else:
            value, j = number_at(words, i)
            if value is not None and j < len(words):
                half = 0.0
                k = j
                if words[k] == 'bucuk' and k + 1 < len(words):
                    half, k = 0.5, k + 1
                unit = _UNIT_RE.match(words[k]) if k < len(words) else None
                # "saat 9" is a time of day; a number *before* "saat" is a duration
                if unit:
                    part, end = (value + half) * {'s': 1 / 60, 'm': 1, 'h': 60}[_UNIT[unit.group(1)]], k
        if part is None:
            i += 1
            continue
        last = groups[-1] if groups else None
        if last is not None and (i == last[2] + 1 or (i == last[2] + 2 and words[i - 1] == 've')):
            last[0] += part
            last[1].update(range(i - (1 if words[i - 1] == 've' and i == last[2] + 2 else 0), end + 1))
            last[2] = end
        else:
            groups.append([part, set(range(i, end + 1)), end])
        i = end + 1
    if not groups:
        return None
    verb = next((n for n, w in enumerate(words) if _REMIND_VERB_RE.match(w)), None)
    chosen = groups[0]
    if verb is not None:
        before = [g for g in groups if g[2] < verb]
        chosen = before[-1] if before else groups[0]
    return chosen[0], tuple(sorted(chosen[1]))

def _hour_minute(words, i):
    """After "saat": (hour, minute, next index) from "9", "21 30", "dokuz buçukta", "yedi otuzda"."""
    hour, j = number_at(words, i)
    if hour is None or not 0 <= hour <= 24:
        return None
    minute = 0
    if j < len(words) and words[j].startswith(('bucuk', 'bucug')):
        minute, j = 30, j + 1
    else:
        m, k = number_at(words, j)
        if m is not None and 0 <= m <= 59 and (words[j][0].isdigit() or m >= 10):
            minute, j = m, k
    return hour % 24, minute, j


_DATIVE_END = ('a', 'e', 'ya', 'ye')
_ACCUSATIVE_END = ('i', 'u', 'yi', 'yu')
_HOUR_STEMS = {'dord': 4, **{name: value for table in (_ONES, _TENS) for name, value in table.items() if value <= 10}}


def _cased_hour(words, i, endings):
    """(hour, next index) for an hour with one of the case `endings`: "beşe", "on ikiye", "8'e" (folded "8 e"),
    "yediyi"; else None."""
    lead = 0
    if words[i] == 'on' and i + 1 < len(words):   # "on biri", "on ikiye"
        lead, i = 10, i + 1
    w = words[i]
    digits = re.fullmatch(r'(\d{1,2})(\w{0,2})', w)
    if digits and not lead:
        ending, end = digits.group(2), i + 1
        if not ending and end < len(words) and words[end] in endings:
            ending, end = words[end], end + 1
        hour = int(digits.group(1))
        return (hour, end) if ending in endings and 1 <= hour <= 24 else None
    for stem, value in _HOUR_STEMS.items():
        if w.startswith(stem) and w[len(stem):] in endings and (value <= 2 or not lead):
            return lead + value, i + 1
    return None


def to_past(words, start=0):
    """(hour, minute, first index, next index) for a clock time said by the minutes to or past the hour: "beşe çeyrek
    kala", "sekize on var", "yediyi yirmi geçe", "üçü beş dakika geçiyor"; None without one. 20 Dec 2026: "beşe on
    dakika kala hatırlat" set a reminder in ten minutes."""
    for i in range(start, len(words)):
        for endings, after, sign in ((_DATIVE_END, ('kala', 'var'), -1), (_ACCUSATIVE_END, ('gece', 'geciyor', 'gecerken'), 1)):
            got = _cased_hour(words, i, endings)
            if got is None:
                continue
            hour, j = got
            if j < len(words) and words[j] == 'ceyrek':
                minute, k = 15, j + 1
            else:
                minute, k = number_at(words, j)
            if minute is None or not 0 < minute < 60:
                continue
            if k < len(words) and words[k] in ('dakika', 'dk'):
                k += 1
            if k < len(words) and words[k] in after:
                total = (hour % 24) * 60 + sign * minute
                return total // 60 % 24, total % 60, i, k + 1
    return None


def _named_day(words, now, taken):
    import tr_dates   # noqa: PLC0415  (it imports this module)
    day = tr_dates.find_day(words, now.date(), taken)
    return day if day is not None and day.date > now.date() or day is not None and day.kind == 'weekday' else None


def parse_when(text, now):
    """When for the first time expression in `text`, else None. `now` is the local wall time.

    Durations ("on dakika sonra") count from now; a time of day ("saat dokuzda", "akşam 8'de")
    is the next such moment, in the morning or the evening, whichever comes first, unless a part of
    the day ("sabah", "akşam", "gece") or "yarın" says which."""
    words = fold_words(text).split()
    if not words:
        return None
    timer = any(w.startswith('zamanlayici') or w.endswith('lik') or w.endswith('luk') for w in words)
    near = to_past(words)
    rel = None if near is not None else _relative(words)
    if rel is not None and max(rel[1]) + 1 < len(words) and words[max(rel[1]) + 1] == 'kala':
        return None   # "maça on dakika kala": before something whose time is not known, never "in ten minutes"
    if rel is not None:
        minutes, used = rel
        whole = max(1, int(-(-minutes // 1)))   # round up: "30 saniye" -> 1 minute
        return When(minutes=whole, used=used, timer=timer)
    for i, w in enumerate(words):
        # a time of day follows "saat" ("saat dokuzda") or a part of the day ("akşam 8'de",
        # "öğleden sonra saat 3'te"); a part of the day before "saat" is picked up below
        if near is not None:
            start = i = near[2]
            if i and words[i - 1] == 'saat':
                i -= 1
        elif w == 'saat':
            start = i + 1
        elif w in _DAYPARTS:
            start = i + 1
            if w == 'ogleden' and start < len(words) and words[start] == 'sonra':
                start += 1
            if start < len(words) and words[start] == 'saat':
                start += 1
        else:
            continue
        got = (near[0], near[1], near[3]) if near is not None else _hour_minute(words, start)
        if got is None:
            continue
        hour, minute, end = got
        used = set(range(i, end))
        part = None
        tomorrow = False
        for k in range(max(0, i - 3), start):
            if words[k] in _DAYPARTS:
                part = _DAYPARTS[words[k]]
                used.add(k)
                if words[k] == 'ogleden' and k + 1 < len(words) and words[k + 1] == 'sonra':
                    used.add(k + 1)
            if words[k] == 'yarin':
                tomorrow = True
                used.add(k)
        if part in ('pm',) and hour < 12:
            hour += 12
        elif part == 'noon' and hour < 12:
            hour = 12 if hour in (0, 12) else hour + 12 if hour <= 5 else hour
        elif part == 'night' and 6 <= hour < 12:
            hour += 12
        elif part in ('am', 'night') and hour == 12:   # "gece on ikide": midnight, not noon (24 Dec 2026)
            hour = 0
        base = now.replace(second=0, microsecond=0)
        candidates = []
        hours = [hour] if part or hour >= 12 or hour == 0 else [hour, hour + 12]
        day = None if tomorrow else _named_day(words, now, used)
        if day is not None:   # "perşembe saat dokuzda": that day, never the nearest nine o'clock (24 Dec 2026)
            used |= set(day.used)
            h = hours[0] if len(hours) == 1 or 5 <= hour else hour + 12
            at = datetime.datetime.combine(day.date, datetime.time(h % 24, minute), tzinfo=now.tzinfo)
            if at <= now and day.kind == 'weekday':
                at += datetime.timedelta(days=7)
            if at > now:
                return When(minutes=max(1, int(round((at - now).total_seconds() / 60))), at=at, used=tuple(sorted(used)))
        for h in hours:
            at = base.replace(hour=h % 24, minute=minute)
            if tomorrow:
                at = at + datetime.timedelta(days=1)
            elif at <= now:
                at = at + datetime.timedelta(days=1)
            candidates.append(at)
        at = min(candidates)
        minutes = int(round((at - now).total_seconds() / 60))
        return When(minutes=max(1, minutes), at=at, used=tuple(sorted(used)))
    return None


# --- Words ---------------------------------------------------------------------------------------
_COMMAND_WORDS = re.compile(
    r'^(?:hatirlat\w*|uyar\w*|uyandir\w*|haber|ver|verir\w*|verin|kur|kurar\w*|kurun|baslat\w*|zamanlayici\w*|alarm\w*|'
    r'geri|sayim\w*|bana|beni|lutfen|sonra|icinde|once|bir|da|de|ta|te|mi|mu|misin|musun|misiniz|musunuz|'
    r'mısın|sen|siz|tamam|hadi)$')


def label_of(text, when):
    """The user's own words without the time and the command ("ilacımı"), or '' if nothing else was said."""
    original = str(text or '').split()
    folded = [fold_words(w) for w in original]
    used = set(when.used) if when else set()
    # map folded word indexes (fold_words may split "9'da" into two) back to the original tokens
    flat_index = 0
    keep = []
    for token, fw in zip(original, folded):
        parts = fw.split()
        indexes = set(range(flat_index, flat_index + len(parts)))
        flat_index += len(parts)
        if not parts or indexes & used:
            continue
        if all(_COMMAND_WORDS.match(p) for p in parts):
            continue
        keep.append(token.strip('.,;:!?"\''))
    while keep and fold_words(keep[-1]) in ('diye', 'icin', 've'):
        keep.pop()
    label = ' '.join(t for t in keep if t)
    return label[:MAX_LABEL_CHARS].rsplit(' ', 1)[0] if len(label) > MAX_LABEL_CHARS else label


def reminder_speech(label, polite=False):
    """"İlacımı hatırlatmamı istedin." for an object, "Annemi ara diye hatırlatmamı istedin." for a
    sentence; the user's own words, so no Turkish possessive has to be rewritten."""
    if not label:
        return ''
    verb = 'hatırlatmamı istediniz.' if polite else 'hatırlatmamı istedin.'
    first = {'i': 'İ', 'ı': 'I'}.get(label[0], label[0].upper())
    text = first + label[1:]
    last = fold_words(label).split()[-1] if fold_words(label) else ''
    accusative = bool(re.search(r'(?:[^aeiou][iu]|y[iu]|n[iu])$', last)) and len(last) > 2
    return f'{text} {verb}' if accusative else f'{text} diye {verb}'


_ONES_TR = ('sıfır', 'bir', 'iki', 'üç', 'dört', 'beş', 'altı', 'yedi', 'sekiz', 'dokuz')
_TENS_TR = {1: 'on', 2: 'yirmi', 3: 'otuz', 4: 'kırk', 5: 'elli'}
_LOCATIVE = {'sıfır': 'da', 'bir': 'de', 'iki': 'de', 'üç': 'te', 'dört': 'te', 'beş': 'te', 'altı': 'da',
             'yedi': 'de', 'sekiz': 'de', 'dokuz': 'da', 'on': 'da', 'yirmi': 'de', 'otuz': 'da', 'kırk': 'ta',
             'elli': 'de', 'buçuk': 'ta'}


def tr_number(n):
    n = int(n)
    if n < 10:
        return _ONES_TR[n]
    tens, ones = divmod(n, 10)
    word = _TENS_TR.get(tens, str(n))
    return word if ones == 0 else f'{word} {_ONES_TR[ones]}'


def _locative(words):
    last = words.split()[-1]
    return f'{words}{_LOCATIVE.get(last, "de")}'


def clock_speech(at):
    """09:00 -> 'sabah dokuzda', 21:30 -> 'akşam dokuz buçukta', 14:15 -> 'öğleden sonra iki on beşte'."""
    h, m = at.hour, at.minute
    part = ('gece' if h < 6 else 'sabah' if h < 12 else 'öğlen' if h == 12 else 'öğleden sonra' if h < 18
            else 'akşam' if h < 22 else 'gece')
    h12 = h % 12 or 12
    words = tr_number(h12)
    if m == 30:
        words += ' buçuk'
    elif m:
        words += ' ' + tr_number(m)
    return f'{part} {_locative(words)}'


def duration_speech(minutes):
    """25 -> 'yirmi beş dakika', 90 -> 'bir saat otuz dakika', 60 -> 'bir saat'."""
    hours, mins = divmod(int(minutes), 60)
    parts = []
    if hours:
        parts.append(f'{tr_number(hours)} saat')
    if mins or not hours:
        parts.append(f'{tr_number(mins)} dakika')
    return ' '.join(parts)


# --- The store ---------------------------------------------------------------------------------------
@dataclasses.dataclass
class Reminder:
    due: float               # monotonic seconds
    minutes: int
    label: str = ''
    timer: bool = False
    at: datetime.datetime = None


class ReminderStore:
    """Per-token reminders (RAM, ≤ MAX_PER_KEY each, ≤ 24 h); the last one that went off, for "ertele".

    With `state` (state_store.StateStore, REHBER_STATE_DB) every change is written through and the
    pending reminders are reloaded at start, so a server restart keeps the user's words.
    """

    def __init__(self, max_keys=32, clock=time.monotonic, state=None):
        self._clock = clock
        self.max_keys = int(max_keys)
        self._items = OrderedDict()   # key -> [Reminder]
        self._fired = {}              # key -> (Reminder, fired_at)
        self._lock = threading.Lock()
        self._state = state
        if state is not None:
            for key, rows in state.load_reminders().items():
                self._items[key] = [
                    Reminder(due=due, minutes=minutes, label=label, timer=timer,
                             at=datetime.datetime.fromisoformat(at) if at else None)
                    for due, minutes, label, timer, at in rows][:MAX_PER_KEY]
            while len(self._items) > self.max_keys:
                self._items.popitem(last=False)

    @property
    def state(self):
        return self._state

    def _save(self, key):
        """Write `key`'s reminders through to disk (caller holds the lock)."""
        if self._state is not None:
            self._state.save_reminders(key, [
                (r.due, r.minutes, r.label, r.timer, r.at.isoformat() if r.at else None)
                for r in self._items.get(key, [])])

    def _prune(self, key, now):
        items = [r for r in self._items.get(key, []) if r.due > now - DUE_GRACE_S - MAX_MINUTES * 60]
        items = [r for r in items if r.due > now - 3600]   # due an hour ago and never asked for: gone
        if items:
            self._items[key] = items
        else:
            self._items.pop(key, None)

    def add(self, key, minutes, label='', timer=False, at=None):
        """The new Reminder, or None when this wristband already has MAX_PER_KEY."""
        now = self._clock()
        with self._lock:
            self._prune(key, now)
            items = self._items.get(key, [])
            if len(items) >= MAX_PER_KEY:
                return None
            reminder = Reminder(due=now + minutes * 60, minutes=int(minutes), label=label, timer=timer, at=at)
            items.append(reminder)
            items.sort(key=lambda r: r.due)
            self._items.pop(key, None)
            self._items[key] = items
            while len(self._items) > self.max_keys:
                dropped, _ = self._items.popitem(last=False)
                self._save(dropped)
            self._save(key)
            return reminder

    def pending(self, key):
        now = self._clock()
        with self._lock:
            self._prune(key, now)
            return [dataclasses.replace(r) for r in self._items.get(key, [])]

    def take_due(self, key):
        """The earliest reminder due now (within DUE_GRACE_S), removed and remembered for "ertele"."""
        now = self._clock()
        with self._lock:
            self._prune(key, now)
            items = self._items.get(key, [])
            for index, reminder in enumerate(items):
                if reminder.due <= now + DUE_GRACE_S:
                    del items[index]
                    if not items:
                        self._items.pop(key, None)
                    self._fired[key] = (reminder, now)
                    self._save(key)
                    return reminder
            return None

    def last_fired(self, key):
        now = self._clock()
        with self._lock:
            got = self._fired.get(key)
            if got is None or now - got[1] > FIRED_TTL_S:
                self._fired.pop(key, None)
                return None
            return dataclasses.replace(got[0])

    def clear(self, key):
        with self._lock:
            had = len(self._items.pop(key, []))
            if had:
                self._save(key)
            return had

    def reconcile(self, key, device_count):
        """The wristband reported `rem=<n>`: if it holds none (a reboot), the words here are stale."""
        if device_count == 0:
            with self._lock:
                if self._items.pop(key, None):
                    self._save(key)

    def remaining_minutes(self, reminder):
        return max(0, int(round((reminder.due - self._clock()) / 60)))
