"""Türkçe gün ve saat ifadeleri, bağlayıcılar için (docs/architecture/TELEFONSUZ_AJAN.md §4.14).

"cuma saat üçte", "yarın öğleden sonra üçte", "17 Aralık saat 10", "haftaya salı", "bu hafta", "bu akşam",
"cumaya al", "saat dörde". reminders.parse_when süreyi (dakika) bulur; bu modül takvim için gün, saat ve aralık
bulur ve geri söyler ("cuma öğleden sonra üçte"). Saf fonksiyonlar, bağımlılık yok; sözcükler reminders.fold_words
ile katlanmış ASCII sözcüklerdir ("Ali'ye" -> "ali ye", "10:30'da" -> "10 30 da").

Kurallar:
- Gün adı ("cuma") bugünden başlayarak gelen ilk o gündür; "haftaya salı" / "gelecek hafta salı" gelecek haftanın
  (pazartesiyle başlayan) salısıdır; "gelecek cuma" bugünü saymaz.
- "17 Aralık" geçtiyse gelecek yılınkidir. Yıl söylenebilir ("17 Aralık 2027").
- Saat: "sabah", "öğlen", "öğleden sonra", "akşam", "gece" kesinleştirir. Söylenmezse 1-6 öğleden sonradır
  (randevu saati: "saat üçte" 15:00), 7-11 sabah. Gün söylenmezse saat geçtiyse yarındır.
"""
import dataclasses
import datetime
import re

from reminders import clock_speech, number_at
from tr_speech import number_words

WEEKDAYS = ('pazartesi', 'sali', 'carsamba', 'persembe', 'cuma', 'cumartesi', 'pazar')
WEEKDAYS_TR = ('pazartesi', 'salı', 'çarşamba', 'perşembe', 'cuma', 'cumartesi', 'pazar')
MONTHS_TR = ('Ocak', 'Şubat', 'Mart', 'Nisan', 'Mayıs', 'Haziran', 'Temmuz', 'Ağustos', 'Eylül', 'Ekim', 'Kasım',
             'Aralık')
_MONTH_STEMS = (('ocak', 'ocag'), ('subat',), ('mart',), ('nisan',), ('mayis',), ('haziran',), ('temmuz',),
                ('agustos',), ('eylul',), ('ekim',), ('kasim',), ('aralik', 'aralig'))
# Case and possessive endings after a day name, folded: "cumaya", "salıdan", "pazartesiki", "perşembenin"
_DAY_SUFFIX = re.compile(r'(?:y?[aeiu]|[dt][ae]n?|[dt][ae]ki|ki|n?[iu]n|s[iu]|l[ae]r\w*)?')
# What a number carries when it is a time of day: "üçte", "10'da" ("10 da"), "dörde", "ikiye"
_TIME_CASE = ('te', 'ta', 'de', 'da', 'e', 'a', 'ye', 'ya')
_TIME_CASE_RE = re.compile(r'(?:y?[ae]|[dt][ae])')
# After a number, these make it something else than an hour ("üç gün", "beş kişi", "on dakika")
_NOT_HOUR_AFTER = re.compile(r'^(?:dakika|dk|saniye|saat|gun|hafta|ay|yil|kisi|tane|lira|kilo|metre|kez|kere|'
                             r'sene|adet|numara)\w*$')
# Pronouns that fold like numbers: "ona" (= on + a), "onu", "onun"; an hour only after "saat"
_PRONOUNS = frozenset(('ona', 'onu', 'onun', 'onlar', 'onlara', 'onlari'))
_DAYPARTS = {'sabah': 'am', 'sabahleyin': 'am', 'oglen': 'noon', 'ogle': 'noon', 'oglende': 'noon',
             'ogleyin': 'noon', 'ogleden': 'pm', 'ikindi': 'pm', 'aksamustu': 'pm', 'aksam': 'pm',
             'aksamleyin': 'pm', 'gece': 'night', 'geceleyin': 'night'}
# Hours of a part of the day, for "yarın sabah ne var" (end may pass midnight: 30 = 06:00 the next day)
PART_HOURS = {'am': (6, 12), 'noon': (11, 14), 'pm': (12, 18), 'evening': (17, 24), 'night': (21, 30)}


def _weekday(word):
    for idx in sorted(range(7), key=lambda i: -len(WEEKDAYS[i])):   # "cumartesi" before "cuma"
        name = WEEKDAYS[idx]
        if word.startswith(name) and _DAY_SUFFIX.fullmatch(word[len(name):]):
            return idx
    return None


def _month(word):
    for number, stems in enumerate(_MONTH_STEMS, 1):
        for stem in stems:
            if word.startswith(stem) and len(word) - len(stem) <= 4:
                return number
    return None


def _is(word, stem):
    """"yarin", "yarina", "yarinki": the stem with a short ending."""
    return word.startswith(stem) and _DAY_SUFFIX.fullmatch(word[len(stem):]) is not None


_GLUED_RE = re.compile(r'(\d{1,4})(si|sinde|sine|i|inde|ine|u|unda|una|su|sunda|sune|sine)')


def _number(words, i):
    """reminders.number_at, plus a day number with its ending glued on: "20si", "17sinde"."""
    value, j = number_at(words, i)
    if value is None and i < len(words):
        m = _GLUED_RE.fullmatch(words[i])
        if m:
            return int(m.group(1)), i + 1
    return value, j


def _monday(day):
    return day - datetime.timedelta(days=day.weekday())


# --- Days -------------------------------------------------------------------------------------------------
@dataclasses.dataclass
class Day:
    date: datetime.date
    used: frozenset
    kind: str            # 'relative' | 'weekday' | 'date'


def find_day(words, today, taken=()):
    """The first day expression in folded `words`, else None: "bugün", "yarın", "yarından sonra", "öbür gün",
    "3 gün sonra", "haftaya", "cuma", "haftaya salı", "gelecek cuma", "17 Aralık (2027)", "ayın 20'si"."""
    taken = set(taken)
    n = len(words)
    for i, w in enumerate(words):
        if i in taken:
            continue
        nxt = words[i + 1] if i + 1 < n else ''
        if _is(w, 'bugun'):
            return Day(today, frozenset({i}), 'relative')
        if w == 'yarindan' and nxt == 'sonra':
            return Day(today + datetime.timedelta(days=2), frozenset({i, i + 1}), 'relative')
        if _is(w, 'yarin'):
            return Day(today + datetime.timedelta(days=1), frozenset({i}), 'relative')
        if w in ('obur', 'obursu') and nxt.startswith('gun'):
            return Day(today + datetime.timedelta(days=2), frozenset({i, i + 1}), 'relative')
        if w == 'ertesi' and nxt.startswith('gun'):   # "the next day": with no day spoken of, tomorrow
            return Day(today + datetime.timedelta(days=1), frozenset({i, i + 1}), 'relative')
        if _is(w, 'dun') and w not in ('dunya',):
            return Day(today - datetime.timedelta(days=1), frozenset({i}), 'relative')
        wd = _weekday(w)
        if wd is not None:
            used = {i}
            prev = words[i - 1] if i >= 1 else ''
            prev2 = words[i - 2] if i >= 2 else ''
            if nxt.startswith('gun'):
                used.add(i + 1)
            this_monday = _monday(today)
            if prev == 'haftaya' or (prev.startswith('hafta') and prev2 in ('gelecek', 'onumuzdeki', 'sonraki')):
                used.update({i - 1} | ({i - 2} if prev != 'haftaya' else set()))
                return Day(this_monday + datetime.timedelta(days=7 + wd), frozenset(used), 'weekday')
            if prev in ('gelecek', 'onumuzdeki'):
                used.add(i - 1)
                ahead = (wd - today.weekday()) % 7 or 7
                return Day(today + datetime.timedelta(days=ahead), frozenset(used), 'weekday')
            if prev == 'hafta' and prev2 == 'bu':
                used.update({i - 1, i - 2})
                return Day(this_monday + datetime.timedelta(days=wd), frozenset(used), 'weekday')
            if prev == 'bu':
                used.add(i - 1)
            ahead = (wd - today.weekday()) % 7
            return Day(today + datetime.timedelta(days=ahead), frozenset(used), 'weekday')
        if w == 'ayin':
            value, j = _number(words, i + 1)
            if value is not None and 1 <= value <= 31:
                end = j + (1 if j < n and words[j] in ('si', 'i', 'u', 'su', 'sinde', 'inde', 'unda', 'sunda',
                                                       'sine', 'ine', 'una') else 0)
                for months in range(0, 3):
                    y, m = today.year + (today.month - 1 + months) // 12, (today.month - 1 + months) % 12 + 1
                    try:
                        day = datetime.date(y, m, value)
                    except ValueError:
                        continue
                    if day >= today:
                        return Day(day, frozenset(range(i, end)), 'date')
            continue
        if w == 'haftaya' and not (nxt and _weekday(nxt) is not None):
            used = {i} | ({i + 1} if _is(nxt, 'bugun') else set())
            return Day(today + datetime.timedelta(days=7), frozenset(used), 'relative')
        value, j = _number(words, i)
        if value is None:
            continue
        if j < n and words[j] in ('gun', 'hafta') and j + 1 < n and words[j + 1] == 'sonra' and 0 < value <= 60:
            scale = 7 if words[j] == 'hafta' else 1
            return Day(today + datetime.timedelta(days=value * scale), frozenset(range(i, j + 2)), 'relative')
        if j < n and words[j] in ('si', 'sinde', 'sine', 'i', 'inde', 'ine', 'u', 'unda', 'una', 'su', 'sunda'):
            j += 1   # "17'sinde Aralık"
        month = _month(words[j]) if j < n else None
        if month is not None and 1 <= value <= 31 and not any(k in taken for k in range(i, j + 1)):
            end = j + 1
            year = None
            if end < n and words[end].isdigit() and len(words[end]) == 4 and 2000 <= int(words[end]) <= 2100:
                year, end = int(words[end]), end + 1
            try:
                day = datetime.date(year or today.year, month, value)
            except ValueError:
                return None
            if year is None and day < today:
                try:
                    day = datetime.date(today.year + 1, month, value)
                except ValueError:
                    return None
            return Day(day, frozenset(range(i, end)), 'date')
    return None


# --- Times of day -----------------------------------------------------------------------------------------
@dataclasses.dataclass
class Time:
    hour: int | None      # 0..23 after the part of the day is applied; None: only a part of the day was said
    minute: int
    part: str | None      # 'am' | 'noon' | 'pm' | 'night' | None
    used: frozenset


def _part_at(words, i):
    """(part, next index) for a part of the day starting at words[i]: "öğleden sonra", "akşam", "bu akşam"."""
    w = words[i]
    if w == 'ogleden' and i + 1 < len(words) and words[i + 1] == 'sonra':
        return 'pm', i + 2
    if w in _DAYPARTS and w != 'ogleden':
        return ('evening' if w.startswith('aksam') else _DAYPARTS[w]), i + 1
    return None, i


def _hour_minute(words, i, taken):
    """After "saat" or a part of the day: (hour, minute, next index) from "9", "10 da", "21 30", "dokuz buçukta",
    "yedi otuzda"; None if no hour."""
    if i >= len(words) or i in taken or words[i] in _PRONOUNS and (i == 0 or words[i - 1] != 'saat'):
        return None
    hour, j = number_at(words, i)
    if hour is None or not 0 <= hour <= 24:
        return None
    if j < len(words) and _NOT_HOUR_AFTER.match(words[j]):
        return None
    if j < len(words) and _month(words[j]) is not None:
        return None   # "17 Aralık": a day
    if j < len(words) and words[j] in _TIME_CASE:
        j += 1
    if j < len(words) and words[j] in ('gibi', 'civari', 'civarinda', 'sularinda', 'suralarinda'):
        j += 1
    minute = 0
    if j < len(words) and words[j].startswith(('bucuk', 'bucug')):
        minute, j = 30, j + 1
    elif j < len(words) and j not in taken:
        m, k = number_at(words, j)
        if (m is not None and 0 <= m <= 59 and (words[j][0].isdigit() or m >= 10)
                and not (k < len(words) and (_month(words[k]) is not None or _NOT_HOUR_AFTER.match(words[k])))):
            minute, j = m, k
            if j < len(words) and words[j] in _TIME_CASE:
                j += 1
    return hour % 24, minute, j


_NUMBER_STEMS = ('yirmi', 'sekiz', 'dokuz', 'dord', 'dort', 'alti', 'yedi', 'bir', 'iki', 'bes', 'uc', 'on')


def _time_ending(word):
    """True for a number word with a time-of-day ending: "üçte", "dörde", "ikiye", "onda", "bire"."""
    for stem in _NUMBER_STEMS:
        if word.startswith(stem) and _TIME_CASE_RE.fullmatch(word[len(stem):]):
            return True
    return False


def _bare_hour(words, i, taken):
    """A number that is a time by its case ending alone: "cuma üçte", "10'da", "on bire", "üç buçukta", "15:30"."""
    if i in taken or words[i] in _PRONOUNS:
        return None
    value, j = number_at(words, i)
    if value is None or not 0 < value <= 24 or any(k in taken for k in range(i, j)):
        return None
    last = words[j - 1]
    nxt = words[j] if j < len(words) else ''
    if _NOT_HOUR_AFTER.match(nxt) or (nxt and _month(nxt) is not None):
        return None
    if re.fullmatch(r'\d{1,2}(?:[dt][ae]|y?[ae])', last):   # "10da", "3te", "10a"
        return _hour_minute(words, i, taken)
    if nxt in ('gibi', 'civari', 'civarinda', 'sularinda', 'suralarinda'):   # "üç gibi": about three
        return _hour_minute(words, i, taken)
    if last.isdigit():
        if nxt in _TIME_CASE or nxt.startswith(('bucuk', 'bucug')):
            return _hour_minute(words, i, taken)
        if re.fullmatch(r'\d\d(?:[dt][ae]|y?[ae])?', nxt) and int(nxt[:2]) <= 59 and j not in taken:   # "15:30"
            return _hour_minute(words, i, taken)
        return None
    if _time_ending(last) or (nxt.startswith(('bucuk', 'bucug')) and _TIME_CASE_RE.fullmatch(nxt[5:])):
        return _hour_minute(words, i, taken)
    return None


def apply_part(hour, part):
    """12-hour to 24-hour by the part of the day; without one, 1-6 is the afternoon (an appointment)."""
    if part == 'pm' or part == 'evening':
        return hour + 12 if hour < 12 else hour
    if part == 'noon':
        return 12 if hour in (0, 12) else hour + 12 if hour <= 5 else hour
    if part == 'night':
        return hour + 12 if 6 <= hour < 12 else 0 if hour == 12 else hour
    if part == 'am':
        return hour
    return hour + 12 if 1 <= hour <= 6 else hour


def find_time(words, taken=()):
    """The first time of day in folded `words` (indexes in `taken` belong to a day), else None. A part of the day
    alone ("yarın sabah") comes back with hour None."""
    taken = set(taken)
    part_only = None
    n = len(words)
    for i, w in enumerate(words):
        if i in taken:
            continue
        got, used, part = None, set(), None
        if w == 'saat' and not (i + 1 < n and words[i + 1].startswith('kac')):
            got = _hour_minute(words, i + 1, taken)
            if got:
                used = set(range(i, got[2]))
        elif w in _DAYPARTS:
            part, start = _part_at(words, i)
            if part is None:
                continue
            if start < n and words[start] == 'saat':
                start += 1
            got = _hour_minute(words, start, taken)
            if got:
                used = set(range(i, got[2]))
            elif w == 'oglen' and not (start < n and words[start].startswith('yemeg')):
                got, used = (12, 0, start), set(range(i, start))   # "yarın öğlen": 12:00
                part = 'noon'
            else:
                if part_only is None:
                    part_only = Time(None, 0, part, frozenset(range(i, start)))
                continue
        else:
            got = _bare_hour(words, i, taken)
            if got:
                used = set(range(i, got[2]))
        if not got:
            continue
        hour, minute, end = got
        if part is None:   # a part of the day just before ("akşam saat 8") or after ("saat 3'te öğleden sonra")
            for k in list(range(max(0, i - 3), i)) + list(range(end, min(n, end + 2))):
                if k in taken:
                    continue
                p, stop = _part_at(words, k)
                if p is not None:
                    part = p
                    used.update(range(k, stop))
                    break
        if part == 'evening':
            part = 'pm'
        if part_only is not None and part is None:
            part = 'pm' if part_only.part == 'evening' else part_only.part
            used |= set(part_only.used)
        return Time(apply_part(hour, part), minute, part, frozenset(used))
    return part_only


# --- Durations ---------------------------------------------------------------------------------------------
def find_duration(words):
    """Minutes of "bir saatlik", "yarım saatlik", "45 dakikalık", "bir buçuk saatlik"; (minutes, used) or None."""
    for i, w in enumerate(words):
        if not (w.startswith('saatlik') or w.startswith('dakikalik')):
            continue
        scale = 60 if w.startswith('saat') else 1
        if i >= 1 and words[i - 1] == 'yarim' and scale == 60:
            return 30, frozenset({i - 1, i})
        half, k = 0.0, i - 1
        if k >= 0 and words[k] == 'bucuk':
            half, k = 0.5, k - 1
        for start in (k - 1, k):
            if start < 0:
                continue
            value, j = number_at(words, start)
            if value is not None and j == k + 1:
                minutes = int((value + half) * scale)
                if 0 < minutes <= 24 * 60:
                    return minutes, frozenset(range(start, i + 1))
    return None


# --- A moment: day + time ----------------------------------------------------------------------------------
@dataclasses.dataclass
class Moment:
    day: datetime.date | None
    hour: int | None
    minute: int = 0
    part: str | None = None
    used: frozenset = frozenset()
    duration: int | None = None      # minutes, when said ("bir saatlik")

    def at(self, now):
        """The aware datetime (now's zone), or None without an hour. Without a day: today, or tomorrow if passed."""
        if self.hour is None:
            return None
        day = self.day or now.date()
        if self.day is not None and self.part == 'night' and self.hour < 6:
            day += datetime.timedelta(days=1)   # "cuma gece 12" / "cuma gece ikide": the night after Friday
        when = datetime.datetime.combine(day, datetime.time(self.hour, self.minute), tzinfo=now.tzinfo)
        if self.day is None and when <= now:
            when += datetime.timedelta(days=1)
        return when


def parse_moment(words, now):
    """Moment for folded `words` ("cuma saat üçte", "yarın öğleden sonra üçte", "17 aralik saat 10"), or None when
    neither a day nor a time is said."""
    today = now.date()
    day = find_day(words, today)
    taken = set(day.used) if day else set()
    dur = find_duration(words)
    if dur:
        taken |= set(dur[1])
    time_ = find_time(words, taken)
    if day is None and time_ is None:
        return None
    used = set(taken)
    if time_ is not None:
        used |= set(time_.used)
    return Moment(day=day.date if day else None, hour=time_.hour if time_ else None,
                  minute=time_.minute if time_ else 0, part=time_.part if time_ else None,
                  used=frozenset(used), duration=dur[0] if dur else None)


# --- Ranges for "ne var" -------------------------------------------------------------------------------------
@dataclasses.dataclass
class Range:
    start: datetime.datetime
    end: datetime.datetime
    label: str           # spoken: "bugün", "yarın sabah", "bu hafta", "cuma"
    days: int            # how many calendar days it spans (1: the events need no day name)
    used: frozenset


def _day_start(day, tz):
    return datetime.datetime.combine(day, datetime.time(0, 0), tzinfo=tz)


def find_range(words, now):
    """The period a "ne var" question asks about, else None: "bugün", "yarın", "bu hafta", "haftaya" /
    "gelecek hafta", "hafta sonu", "cuma", "17 Aralık", "yarın sabah", "bu akşam"."""
    today, tz = now.date(), now.tzinfo
    n = len(words)
    for i, w in enumerate(words):
        if w == 'hafta' and i + 1 < n and words[i + 1].startswith('sonu'):
            sat = today if today.weekday() == 6 else _monday(today) + datetime.timedelta(days=5)
            start = max(now, _day_start(sat, tz))
            return Range(start, _day_start(_monday(today) + datetime.timedelta(days=7), tz), 'hafta sonu',
                         2, frozenset({i, i + 1} | ({i - 1} if i and words[i - 1] == 'bu' else set())))
    for i, w in enumerate(words):
        nxt = words[i + 1] if i + 1 < n else ''
        after = words[i + 2] if i + 2 < n else ''
        if w in ('bu', 'butun') and nxt.startswith('hafta') and _weekday(after) is None:
            return Range(now, _day_start(_monday(today) + datetime.timedelta(days=7), tz), 'bu hafta', 7,
                         frozenset({i, i + 1}))
        nextweek = (w == 'haftaya' and _weekday(nxt) is None and not _is(nxt, 'bugun')) or \
            (w in ('gelecek', 'onumuzdeki', 'sonraki') and nxt.startswith('hafta') and _weekday(after) is None)
        if nextweek:
            monday = _monday(today) + datetime.timedelta(days=7)
            used = {i} if w == 'haftaya' else {i, i + 1}
            return Range(_day_start(monday, tz), _day_start(monday + datetime.timedelta(days=7), tz),
                         'gelecek hafta', 7, frozenset(used))
    day = find_day(words, today)
    part = None
    part_used = set()
    for i, w in enumerate(words):
        if day and i in day.used:
            continue
        p, stop = _part_at(words, i)
        if p is not None:
            part, part_used = p, set(range(i, stop)) | ({i - 1} if i and words[i - 1] == 'bu' else set())
            break
    if day is None and part is None:
        return None
    d = day.date if day else today
    label = day_speech(d, today)
    used = set(day.used) if day else set()
    if part is None:
        start = _day_start(d, tz)
        end = start + datetime.timedelta(days=1)
    else:
        lo, hi = PART_HOURS[part]
        start = _day_start(d, tz) + datetime.timedelta(hours=lo)
        end = _day_start(d, tz) + datetime.timedelta(hours=hi)
        label = ('bu ' if d == today and day is None else label + ' ') + _PART_WORD[part]
        used |= part_used
    if d == today:
        start = max(start, now) if part is None else start
    return Range(start, end, label, 1, frozenset(used))


_PART_WORD = {'am': 'sabah', 'noon': 'öğlen', 'pm': 'öğleden sonra', 'evening': 'akşam', 'night': 'gece'}


# --- Speech ---------------------------------------------------------------------------------------------------
def day_speech(day, today):
    """'bugün', 'yarın', 'dün', 'cuma' (2-6 gün sonra), else 'on yedi Aralık perşembe'."""
    delta = (day - today).days
    if delta == 0:
        return 'bugün'
    if delta == 1:
        return 'yarın'
    if delta == -1:
        return 'dün'
    if 2 <= delta <= 6:
        return WEEKDAYS_TR[day.weekday()]
    text = f'{number_words(day.day)} {MONTHS_TR[day.month - 1]} {WEEKDAYS_TR[day.weekday()]}'
    if day.year != today.year:
        text = f'{number_words(day.day)} {MONTHS_TR[day.month - 1]} {number_words(day.year)} ' \
               f'{WEEKDAYS_TR[day.weekday()]}'
    return text


def moment_speech(when, today, all_day=False):
    """'cuma öğleden sonra üçte', 'yarın sabah onda', 'bugün bütün gün'."""
    day = day_speech(when.date(), today)
    if all_day:
        return f'{day} bütün gün'
    return f'{day} {clock_speech(when)}'


def moment_attr(when, today, all_day=False):
    """The same as an adjective, before a name: 'cuma öğleden sonra üçteki', 'yarınki' (all day)."""
    day = day_speech(when.date(), today)
    if all_day:
        return {'bugün': 'bugünkü', 'yarın': 'yarınki', 'dün': 'dünkü'}.get(day, f'{day} günkü')
    return f'{day} {clock_speech(when)}ki'
