"""Çalar saat: "yarın sabah yedi buçuğa alarm kur", "hafta içi altıda uyandır", "alarmı iptal et" (TELEFONSUZ_AJAN.md §4.17).

Hatırlatıcıdan (reminders.py) farkı: alarm saate bağlıdır, tekrarlar, bileklik yeniden başlasa da kalır ve kapatılana
kadar çalar. Burada yalnız saf işler var: cümle -> Plan. Alarmı bilekte bileklik (`alarm=` / `alarmoff=` / `snooze=`
eylemleri, AlarmClock.h), masada bilgisayar (desk_alarm.py) çalar. Bir şey anlaşılmadıysa sorulur, saat uydurulmaz.

Alarm tek bir sayıdır: dakika + 1440·gün. gün 1..127: her hafta o günler (bit 0 pazartesi); 128..134: bir kez, o gün.
Bir kerelik alarm en çok bir hafta sonrası içindir: sayı yalnız günü tutar, tarihi tutmaz.
"""
import datetime
import re
import threading
from dataclasses import dataclass, field

import reminders
import tr_dates
from reminders import clock_speech, fold_words, number_at, tr_number

MAX_ALARMS = 6                       # = kAlarmSlots (firmware/poc/AlarmClock.h)
DAY = 1440
ONCE = 128
MAX_SPEC = DAY - 1 + DAY * (ONCE + 6)
SNOOZE_MIN, SNOOZE_MAX = 5, 60       # = kSnoozeMinutes / kSnoozeMaxMinutes
RUNG_TEXT = 'alarm kapandı'          # X-Agent-Text: "alarm kapandı 10440" (bileklik, alarm kapatılınca)
_WEEKDAYS = ('pazartesi', 'salı', 'çarşamba', 'perşembe', 'cuma', 'cumartesi', 'pazar')


# --- sayı <-> alarm ------------------------------------------------------------------------------------------------
def pack(minute, days, once=False):
    return minute + DAY * (ONCE + days if once else days)


def unpack(spec):
    """(dakika, gün maskesi ya da gün, bir kez mi)."""
    minute, days = spec % DAY, spec // DAY
    return (minute, days - ONCE, True) if days >= ONCE else (minute, days, False)


def valid(spec):
    return isinstance(spec, int) and 0 < spec <= MAX_SPEC and 1 <= spec // DAY <= ONCE + 6


def next_ring(spec, now):
    minute, days, once = unpack(spec)
    for ahead in range(8):
        at = (now + datetime.timedelta(days=ahead)).replace(hour=minute // 60, minute=minute % 60, second=0, microsecond=0)
        if at > now and (at.weekday() == days if once else days >> at.weekday() & 1):
            return at
    raise ValueError(spec)


def _once(at):
    return pack(at.hour * 60 + at.minute, at.weekday(), once=True)


# --- söyleyiş ------------------------------------------------------------------------------------------------------
def _join(items):
    items = list(items)
    return items[0] if len(items) == 1 else ', '.join(items[:-1]) + ' ve ' + items[-1]


def when_speech(spec, now):
    """"yarın sabah yedi buçukta", "hafta içi her gün sabah altıda", "her pazartesi ve çarşamba akşam sekizde"."""
    minute, days, once = unpack(spec)
    at = next_ring(spec, now)
    clock = clock_speech(at)
    if once:
        ahead = (at.date() - now.date()).days
        day = ('bugün' if ahead == 0 else 'yarın' if ahead == 1 else
               ('haftaya ' if ahead == 7 else '') + _WEEKDAYS[at.weekday()])
        if ahead == 1 and at.hour < 5 and now.hour >= 12:
            day = 'bu gece' if at.hour else ''        # "bu gece ikide", "gece on ikide": söyleyen için hâlâ bu gece
            clock = clock.replace('gece ', '') if day else 'bu ' + clock
        return f'{day} {clock}'.strip()
    if days == 127:
        return f'her gün {clock}'
    if days == 31:
        return f'hafta içi her gün {clock}'
    if days == 96:
        return f'hafta sonu her gün {clock}'
    return f'her {_join(n for i, n in enumerate(_WEEKDAYS) if days >> i & 1)} {clock}'


def _cap(text):
    return ({'i': 'İ', 'ı': 'I'}.get(text[0], text[0].upper()) + text[1:]) if text else text


def list_speech(table, now):
    if not table:
        return 'Kurulu alarm yok.'
    items = [when_speech(s, now) for s in sorted(table, key=lambda s: next_ring(s, now))]
    if len(items) == 1:
        return f'Bir alarm var: {items[0]}.'
    return f'{_cap(tr_number(len(items)))} alarm var: ' + '; '.join(items) + '.'


def after_ring(label):
    """(sen, siz): kapatılan alarmın ne için kurulduğu; söz yoksa boş."""
    return (f'Bu alarmı {label} kurmuştun.', f'Bu alarmı {label} kurmuştunuz.') if label else ('', '')


# --- plan ----------------------------------------------------------------------------------------------------------
@dataclass
class Plan:
    kind: str                     # set | ask | list | cancel | snooze | dismiss | refuse | none
    say: tuple = ('', '')         # (sen, siz)
    add: list = field(default_factory=list)
    remove: list = field(default_factory=list)
    label: str = ''
    snooze: int = 0
    pending: dict = None          # "ask": sonraki cümleyle answer()'a verilir


def _same(text):
    return (text, text)


class Labels:
    """Alarmların ne için kurulduğu ({anahtar: {alarm: söz}}). Alarmın kendisi bilekliktedir; söz bileklikte durmaz."""

    def __init__(self, state=None):
        self._state = state
        self._lock = threading.Lock()
        self._labels = state.load_alarm_labels() if state is not None else {}

    def _change(self, key, change):
        with self._lock:
            mine = self._labels.setdefault(key, {})
            before = dict(mine)
            change(mine)
            if self._state is not None and mine != before:
                self._state.save_alarm_labels(key, mine)
            if not mine:
                del self._labels[key]
            while len(self._labels) > 32:
                self._labels.pop(next(iter(self._labels)))

    def put(self, key, spec, label):
        self._change(key, lambda mine: mine.update({spec: label}) if label else mine.pop(spec, None))

    def drop(self, key, specs=None):
        self._change(key, lambda mine: [mine.pop(s, None) for s in (list(mine) if specs is None else specs)])

    def get(self, key, spec):
        with self._lock:
            return self._labels.get(key, {}).get(spec, '')


# --- sözcükler -----------------------------------------------------------------------------------------------------
_OTHER_ALARM_RE = re.compile(
    r'\b(?:duman|yangin|hirsiz|gaz|dogalgaz|deprem|araba\w*|arac\w*|oto|baskin\w*|kapi|ev|evin|guvenlik|karbonmonoksit|yanlis|'
    r'dukkan\w*|komsu\w*)\s+alarm|\b(?:alarm\w*|calar\s+saat\w*)\s+(?:dinle|duy|haber|ses|calisiyor|caliyor|caldi|calinca|calarsa|caldigi)\w*|\b(?:yalniz\w*|sadece)\s+alarm|'
    r'\balarm\w*\s+(?:nedir|ne\s+demek)\b|\bicat\b|\banlami\b')
_NOUN_RE = re.compile(r'\balarm\w*|\bcalar\s+saat\w*')
_WAKE_RE = re.compile(r'\buyandir(?:ir|sana|in|iver|abilir|irsin\w*|irmisin)?\b|\bbeni\b(?=.*\bkaldir(?:ir|sana|in|abilir)?\b)')
_CLOCK_SET_RE = re.compile(r'\bsaati\b.*\bkur(?:ar|un|sana)?\b')
_SET_RE = re.compile(r'\b(?:kur(?:ar|un|sana|al\w*|abil\w*|acak\w*|ulsun|sun|mak|mani|mam)?|ayarla\w*|koy(?:ar|un|sana)?|ekle\w*|'
                     r'olustur\w*|cal(?:sin|ar)?|olsun|istiyorum|lazim)\b')
_ASK_RE = re.compile(r'\bvar\s+m[iu]|\bneler\b|\bne\s+zaman|\bkacta\b|\bkac\s+(?:tane|alarm)|\bhangi\b|\blistele\w*|\bsoyle\b|\bsay\b|'
                     r'\bkurulu\b|\bkurdu\w*|\bkuruldu\w*|\bkaca\b|\bne\s+kadar|\bacik\s+m[iu]|\boku\b')
_CANCEL_RE = re.compile(r'\b(?:iptal(?!\s+etme\b)\w*|sil(?!me\b|meyin\b)\w*|kapat(?!ma\b|mayin\b|masana\b)\w*|kaldir(?!ma\b)\w*|'
                        r'durdur(?!ma\b)\w*|sustur\w*|vazgec\w*|istemiyorum|temizle\w*|bozar?|boz)\b')
_ALL_RE = re.compile(r'\b(?:butun|tum|tumunu|hepsi\w*|her\s+ikisi\w*)\b|\balarmlari\s+(?:sil|kapat|iptal|temizle)')
_EVERY_RE = re.compile(r'\b(?:saatte|dakikada|gunde|haftada|ayda)\s+bir\b|\bher\s+(?:\w+\s+)?(?:saat|dakika|ay|yil)(?:\s+basi\w*)?\b|'
                       r'\bsaat\s+bas(?:i|lari)\w*|\bgun\s*asiri\b')
_MOVE_RE = re.compile(r'\b(?:al|alir|alsana|alin|(?:cek|degistir|kaydir|yap|tasi|geciktir)\w*)\b')
_LATER_RE = re.compile(r'\b(?:ileri\w*|sonra\w*|gec|gece|geciktir\w*|otele\w*)\b')
_EARLIER_RE = re.compile(r'\b(?:geri\w*|erken\w*|once\w*)\b')
_DISMISS_RE = re.compile(r'^(?:(?:tamam|peki|rehber|artik|lutfen|sunu|kapat\w*|dur|durdur|sus|sustur|yeter|kes|uyandim|kalktim|uyaniyorum|'
                         r'kalkiyorum|alarmi?|alarmini|calar|saati?)\s*)+$')
_SNOOZE_RE = re.compile(r'\bertele\w*|\bdaha\b|\btekrar\s+(?:cal|uyandir)\w*|\byeniden\s+(?:cal|uyandir)\w*|\bsonra\s+(?:cal|uyandir)\w*')
_NO_RE = re.compile(r'^(?:hayir|yok|vazgec\w*|istemiyorum|iptal\w*|bosver|gerek\s+yok)(?:\s+\w+)?$')
_LEAVE_RE = re.compile(r'\b(?:kurma|kurmayin|kurmani|kurmanizi|silme|silmeyin|kapatma|kapatmayin|kaldirma|durdurma|susturma|uyandirma)\b|'
                       r'\biptal\s+etme(?:yin)?\b')
_WHEN_WAKE_RE = re.compile(r'\b(?:kacta|ne\s+zaman)\b.*\buyandiracak')
_COMMAND_RE = re.compile(
    r'^(?:rehber|erken\w*|lutfen|bana|beni|benim|bir|yeni|tane|alarm\w*|calar|saat|saati|saate|kur\w*|ayarla\w*|koy\w*|ekle\w*|olustur\w*|cal\w*|'
    r'olsun|al|alir|cek|yap|degistir\w*|m[iu]s[iu]n\w*|m[iu]|uyandir\w*|uyan\w*|kaldir\w*|kalk\w*|lazim|gerek\w*|istiyorum|tamam|hadi|'
    r'her|gun\w*|hafta\w*|ic[ie]\w*|sonu|sonra\w*|sabah\w*|aksam\w*|gece\w*|oglen\w*|ogleden|haric|disinda|ve|ile|da|de|ta|te|'
    r'ye|ya|e|a|yarin\w*|bugun\w*|bu|obur|icin|diye|kala|gece|var|yarisi\w*|ayin|tekrar|yeniden|karsi|sabaha|gibi)$')


def _canonical(words):
    """Saatin söyleniş biçimlerini tek biçime getir: [(sözcük, geldiği sıralar)]."""
    out = [(w, {i}) for i, w in enumerate(words)]

    def replace(a, b, new):
        origin = set().union(*(o for _w, o in out[a:b]))
        out[a:b] = [(w, origin) for w in new]
    for _ in range(4):                                   # "yediye çeyrek kala", "sekizi on geçe"
        got = reminders.to_past([w for w, _o in out])
        if got is None:
            break
        hour, minute, a, b = got
        replace(a, b, ['saat', str(hour), f'{minute:02d}', 'de'])
        if a and out[a - 1][0] == 'saat':
            replace(a - 1, a + 1, ['saat'])
    i = 0
    while i < len(out):
        w = out[i][0]
        part = re.fullmatch(r'(sabah|aksam|gece)(?:in|i|si|leri|lari)', w)      # "sabahın beşine", "çarşamba akşamı"
        if part:
            w = part.group(1)
            out[i] = (w, out[i][1])
        elif re.fullmatch(r'(?:\d+|\w*(?:bir|iki|uc|dort|bes|alti|yedi|sekiz|dokuz|on|yirmi|otuz|kirk|elli|bucuk))[dt][ae]ki\w*', w):
            w = re.match(r'\w*[dt][ae](?=ki)', w).group(0)             # "sekizdeki alarm", "yedi buçuktakini"
            out[i] = (w, out[i][1])
        elif w == 'oglene':
            w = 'oglen'
            out[i] = (w, out[i][1])
        ending = re.fullmatch(r'(bir|iki|uc|dord|dort|bes|alti|yedi|sekiz|dokuz|on)(?:s?[iu]n)([ae]|d[ae])', w)
        if ending and i and out[i - 1][0] in ('sabah', 'aksam', 'gece'):
            out[i] = ({'dord': 'dort'}.get(ending.group(1), ending.group(1)) + 'te', out[i][1])
        nxt = out[i + 1][0] if i + 1 < len(out) else ''
        if w.startswith('ayarla'):                       # "beşe ayarla": "ay" değil
            out[i] = ('kur', out[i][1])
        elif w == 'gece' and nxt.startswith('yarisi'):
            replace(i, i + 2, ['gece', '12', 'de'])
        elif w == 'sabaha' and nxt == 'karsi':
            replace(i, i + 2, ['sabah'])
        elif w == 'ayin' and nxt:                        # "ayın onunda", "ayın on birinde"
            for k in (i + 1, i + 2):
                if k < len(out):
                    m = re.fullmatch(r'(on|yirmi|otuz|bir|iki|uc|dord|dort|bes|alti|yedi|sekiz|dokuz)(?:s?[iu]n?)?(?:d[ae]|[ae])?', out[k][0])
                    if m and m.group(0) != m.group(1):
                        out[k] = (m.group(1).replace('dord', 'dort'), out[k][1])
                        break
        i += 1
    return out


def _times(tokens, taken, loose):
    """Cümledeki saatler: [(saat, dakika, günün bölümü, kesin mi, kullanılan sıralar)]. `loose`: eksiz "yedi buçuk" da saattir."""
    words = ['·' if i in taken else w for i, (w, _o) in enumerate(tokens)]   # "yedide hafta sonu": 7 hafta değil
    taken, found, n, i, carried, noon = set(taken), [], len(words), 0, None, None
    while i < n:
        w = words[i]
        if i in taken:
            i += 1
            continue
        got, start, part = None, i, None
        if w == 'saat':
            got = tr_dates._hour_minute(words, i + 1, taken)                         # noqa: SLF001
        elif w in tr_dates._DAYPARTS:                                                # noqa: SLF001
            part, k = tr_dates._part_at(words, i)                                    # noqa: SLF001
            if part is None:
                i += 1
                continue
            while k < n and words[k] == 'saat':
                k += 1
            got = tr_dates._hour_minute(words, k, taken)                             # noqa: SLF001
            if got is None:
                carried = (part, {i})
                if part == 'noon' and not (k < n and re.match(r'yemeg|namaz', words[k])):
                    noon = {i}                                                        # "yarın öğlen uyandır": 12.00
        else:
            got = tr_dates._bare_hour(words, i, taken)                               # noqa: SLF001
            if got is None:
                got = _plain_hour(words, i, taken, loose)
        if got is None:
            i += 1
            continue
        hour, minute, end = got
        used = set(range(start, end))
        if part is None:                                                             # "sekizde akşam"
            for k in range(end, min(n, end + 2)):
                p, stop = tr_dates._part_at(words, k)                                # noqa: SLF001
                if p is not None and tr_dates._hour_minute(words, stop, taken) is None:   # noqa: SLF001
                    part = p
                    used |= set(range(k, stop))
                    break
        if part is None and carried is not None:                                     # "sabah alarm kur yedi buçuk"
            part = carried[0]
            used |= carried[1]
        digits = next((words[k] for k in sorted(used) if words[k][:1].isdigit()), '')
        found.append((hour, minute, 'pm' if part == 'evening' else part, digits.startswith('0') or hour > 12 or hour == 0, used))
        taken |= used
        i = max(end, i + 1)
    return found or ([(12, 0, 'noon', True, noon)] if noon else [])


def _plain_hour(words, i, taken, loose):
    """Eksiz saat, yalnız alarm sözünün içinde: "yedi için", "sekiz alarmını", "on yedi otuza", "yedi buçuk"."""
    value, j = number_at(words, i)
    if value is None or not 0 < value <= 24 or any(k in taken for k in range(i, j)):
        return None
    nxt = words[j] if j < len(words) else ''
    if tr_dates._NOT_HOUR_AFTER.match(nxt) or (nxt and tr_dates._month(nxt) is not None):    # noqa: SLF001
        return None
    minute, k = number_at(words, j)
    if minute is not None and 10 <= minute <= 59 and re.search(r'[aeiu]$|[dt][ae]$', words[k - 1]) and not words[k - 1].isdigit():
        return value, minute, k
    if nxt.startswith('bucu'):
        return value, 30, j + 1
    if nxt == 'icin' or re.fullmatch(r'alarm(?:i|ini|im|imi)', nxt):
        return value, 0, j
    if loose and words[i] != 'bir' and not nxt.startswith('alarm'):
        return value, 0, j
    return None


def _days(tokens):
    """(her hafta tekrarlayan gün maskesi, kullanılan sıralar) ya da (0, boş)."""
    words = [w for w, _o in tokens]
    mask, minus, used, every, named = 0, 0, set(), False, []
    for i, w in enumerate(words):
        prev, nxt = (words[i - 1] if i else ''), (words[i + 1] if i + 1 < len(words) else '')
        if w == 'hergun' or w == 'gunluk' or (w == 'her' and (nxt.startswith('gun') or nxt in tr_dates._DAYPARTS)):   # noqa: SLF001
            every = True
            used |= {i} | ({i + 1} if nxt.startswith('gun') else set())
        elif (w == 'hafta' and nxt.startswith(('ici', 'icler'))) or w.startswith('haftaici'):
            mask |= 31
            used |= {i} | ({i + 1} if w == 'hafta' else set())
        elif (w == 'hafta' and nxt.startswith('son') and nxt != 'sonra') or w.startswith('haftasonu'):
            if prev != 'bu':
                mask |= 96
                used |= {i} | ({i + 1} if w == 'hafta' else set())
        else:
            plural = re.fullmatch(r'(\w+?)(?:leri|lari)', w)
            day = tr_dates._weekday(plural.group(1) if plural else w)                   # noqa: SLF001
            if day is None:
                continue
            until = tr_dates._weekday(nxt) if re.search(r'd[ae]n$', w) and re.search(r'[ae]$', nxt) else None   # noqa: SLF001
            if until is not None:                        # "pazartesiden cumaya (kadar)"
                mask |= sum(1 << (day + k) % 7 for k in range((until - day) % 7 + 1))
                used |= {i, i + 1} | ({i + 2} if words[i + 2:i + 3] == ['kadar'] else set())
                continue
            if i in used:
                continue
            here = {i} | ({i + 1} if nxt.startswith('gun') else set())
            after = words[max(here) + 1] if max(here) + 1 < len(words) else ''
            if after in ('haric', 'disinda'):
                minus |= 1 << day
                used |= here | {max(here) + 1}
                continue
            named.append((day, here, bool(plural) or nxt.startswith('gunleri')))
    chain = [w for w in words if w == 'her']
    if minus and not mask:
        every = True
    if named and (len(named) > 1 or any(p for _d, _h, p in named) or (chain and not every) or every):
        for day, here, _p in named:
            mask |= 1 << day
            used |= here
        used |= {i for i, w in enumerate(words) if w == 'her'}
    elif every and not mask:                             # "hafta içi her gün": yalnız hafta içi
        mask = 127
    return mask & ~minus, used


def _next(hour, minute, now):
    at = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    return at if at > now else at + datetime.timedelta(days=1)


def _hour24(hour, minute, part, sure, wake, fixed_day, now, today=False):
    """12 saatlik sözden 24 saate. Günün bölümü söylenmediyse: günü belli ya da tekrarlayan alarmda 5–11 sabahtır; bir
    kerelikte ilk gelen; uyandırmada 5–11 her zaman sabah. Sonuç hep yüksek sesle söylenir."""
    if part == 'am':
        return 0 if hour == 12 else hour
    if part:
        return tr_dates.apply_part(hour, part)
    if sure:
        return hour
    if today:                                            # "bugün beşe": bugün gelecek olanı
        later = [h for h in (hour % 12, hour % 12 + 12) if now.replace(hour=h, minute=minute, second=0, microsecond=0) > now]
        return later[0] if later else hour
    if hour == 12:
        return 12 if fixed_day else _next(12, minute, now).hour if _next(12, minute, now) < _next(0, minute, now) else 0
    if 5 <= hour and (wake or fixed_day):
        return hour
    if fixed_day:
        return hour if wake else hour + 12
    return min((_next(h, minute, now) for h in (hour, hour + 12))).hour


def _label(original, tokens, used):
    """Kullanıcının kendi sözleri: "ilaç için", "annemi ara diye"; yoksa boş."""
    origins = set().union(set(), *(tokens[i][1] for i in used if i < len(tokens)))
    keep, flat, alarm_next, last = [], 0, False, None
    pieces = original.split()
    for n, token in enumerate(pieces):
        parts = fold_words(token).split()
        indexes = set(range(flat, flat + len(parts)))
        flat += len(parts)
        if not parts or indexes & origins or all(_COMMAND_RE.match(p) or number_at([p], 0)[0] is not None for p in parts):
            continue
        keep.append(token.strip('.,;:!?"\''))
        last = n
    if not keep:
        return ''
    after = fold_words(pieces[last + 1]) if last + 1 < len(pieces) else ''
    alarm_next = after.startswith('alarm')
    text = ' '.join(keep)[:reminders.MAX_LABEL_CHARS]
    if after == 'diye':
        return f'{text} diye'
    return f'{text} için' if after == 'icin' or alarm_next else ''


# --- cümle -> plan -------------------------------------------------------------------------------------------------
def understand(text, now, table=(), ringing=False):
    """Alarmla ilgili bir istekse Plan, değilse None. `table`: kurulu alarmlar; `ringing`: şu an çalıyor (ya da ertelendi)."""
    norm = fold_words(text)
    if not norm:
        return None
    if ringing:
        if _SNOOZE_RE.search(norm) and (reminders._relative(norm.split()) or re.search(r'\bertele|\bbiraz\s+daha|\btekrar|\byeniden', norm)):  # noqa: SLF001
            rel = reminders._relative(norm.split())                                                                  # noqa: SLF001
            minutes = min(SNOOZE_MAX, max(1, round(rel[0]))) if rel else SNOOZE_MIN
            return Plan('snooze', _same(f'{_cap(reminders.duration_speech(minutes))} ertelendi.'), snooze=minutes)
        if _DISMISS_RE.match(norm):
            return Plan('dismiss', _same('Alarm kapandı.'))
    if _OTHER_ALARM_RE.search(norm):
        return None
    noun = bool(_NOUN_RE.search(norm))
    wake = bool(_WAKE_RE.search(norm))
    if not (noun or wake or _WHEN_WAKE_RE.search(norm) or _CLOCK_SET_RE.search(norm)):
        return None
    table = [s for s in table if valid(s)]
    if noun and _LEAVE_RE.search(norm):
        return Plan('none', _same('Tamam, alarmlara dokunmadım.'))
    if _WHEN_WAKE_RE.search(norm):
        return Plan('list', _same(list_speech(table, now)))
    if noun and not wake and _CANCEL_RE.search(norm):
        return _cancel(norm, now, table)
    if noun and _ASK_RE.search(norm):
        return Plan('list', _same(list_speech(table, now)))
    if noun and re.fullmatch(r'alarmlar\w*', norm):
        return Plan('list', _same(list_speech(table, now)))
    if noun and re.search(r'\balarm(?:i|imi|lari|larimi|in)\b', norm) and _MOVE_RE.search(norm):
        moved = _move(text, norm, now, table)
        if moved is not None:
            return moved
    plan = _set(text, now, table, wake=wake or bool(re.search(r'\bkalk\w*|\buyan\w*', norm)), days=0, label=None, loose=noun)
    if plan is not None:
        return plan
    if wake and not re.search(r'\buyandir', norm):
        return None                                      # "beni ... kaldır" saat olmadan başka bir iştir
    if noun and not (_SET_RE.search(norm) or norm == 'alarm'):
        return None
    mask, used = _days(_canonical(norm.split()))
    label = _label(text, _canonical(norm.split()), used)
    return Plan('ask', ("Kaça kurayım? Örneğin 'yarın sabah yedide' de.", "Kaça kurayım? Örneğin 'yarın sabah yedide' deyin."),
                label=label, pending={'kind': 'alarm', 'step': 'time', 'days': mask, 'label': label, 'wake': wake})


def _set(text, now, table, wake, days, label, loose, replace=()):
    """Saati olan bir cümleden 'set' (ya da neden kurulamadığı); saat yoksa None."""
    norm = fold_words(text)
    if _EVERY_RE.search(norm):
        return Plan('refuse', ("Saat aralığıyla alarm kuramıyorum. Saatleri tek tek söyle; örneğin 'her gün sekizde ve on ikide'.",
                               "Saat aralığıyla alarm kuramıyorum. Saatleri tek tek söyleyin; örneğin 'her gün sekizde ve on ikide'."))
    tokens = _canonical(norm.split())
    words = [w for w, _o in tokens]
    mask, used = _days(tokens)
    if mask and any(w == 'kadar' and i not in used for i, w in enumerate(words)):
        return Plan('refuse', ("Bitiş günü olan alarm kuramıyorum. Günleri söyle; örneğin 'pazartesiden cumaya yedide'.",
                               "Bitiş günü olan alarm kuramıyorum. Günleri söyleyin; örneğin 'pazartesiden cumaya yedide'."))
    mask = mask or days
    day = None if mask else tr_dates.find_day(words, now.date(), used)
    if day is not None:
        used = used | set(day.used)
    weekend = not mask and re.search(r'\bbu\s+hafta\s+son(?!ra)', norm)
    rel = None if any(w == 'saat' and i + 1 < len(words) and words[i + 1][:1].isdigit() for i, w in enumerate(words)) else \
        reminders._relative(words)                                                    # noqa: SLF001
    if rel is not None and day is None and not mask:
        end = max(rel[1]) + 1
        if end < len(words) and words[end] in ('once', 'kala', 'onceye', 'oncesine'):
            return None                                  # "toplantıdan on dakika önce": neyin ne zaman olduğu bilinmiyor
        at = now + datetime.timedelta(minutes=max(1, rel[0]))
        if at.second or at.microsecond:
            at = at.replace(second=0, microsecond=0) + datetime.timedelta(minutes=1)
        if at - now >= datetime.timedelta(days=6, hours=23):
            return _too_far()
        used = used | set(rel[1]) | ({end} if end < len(words) and words[end].startswith('sonra') else set())
        return _planned([_once(at)], label if label is not None else _label(text, tokens, used), now, table, replace)
    times = _times(tokens, used, loose)
    if not times:
        return None
    if mask:                                             # "hafta içi yedide hafta sonu dokuzda": iki ayrı alarm
        first = min(times[0][4])
        cut = min((i for i in used if i > first and any(min(t[4]) > i for t in times)), default=None)
        if cut is not None:
            at, spoken = min(tokens[cut][1]), norm.split()
            parts = [_set(' '.join(p), now, (), wake, 0, '', loose) for p in (spoken[:at], spoken[at:])]
            if all(p is not None and p.kind == 'set' for p in parts):
                return _planned([s for p in parts for s in p.add], label if label is not None else _label(text, tokens, used), now,
                                table, replace)
            return None
    specs = []
    for hour, minute, part, sure, here in times:
        used = used | here
        h = _hour24(hour, minute, part, sure, wake, bool(mask or day or weekend), now, day is not None and day.date == now.date())
        if mask:
            specs.append(pack(h * 60 + minute, mask))
            continue
        if weekend:
            saturday = now.date() + datetime.timedelta(days=(5 - now.weekday()) % 7)
            dates = [saturday, saturday + datetime.timedelta(days=1)]
        else:
            dates = [day.date if day is not None else None]
        for date in dates:
            if date is None:
                at = _next(h, minute, now)
            else:
                at = datetime.datetime.combine(date, datetime.time(h, minute), tzinfo=now.tzinfo)
                if part == 'night' and h < 5:
                    at += datetime.timedelta(days=1)      # "cuma gece ikide": cumayı izleyen gece
                if at <= now and day is not None and day.kind == 'weekday':
                    at += datetime.timedelta(days=7)
                if at <= now:
                    return Plan('refuse', _same('O saat geçti. Başka bir saat söyle.'))
            if next_ring(_once(at), now) != at:
                return _too_far()
            specs.append(_once(at))
    return _planned(specs, label if label is not None else _label(text, tokens, used), now, table, replace)


def _too_far():
    return Plan('refuse', ('Bir kerelik alarmı en çok bir hafta sonrasına kurabilirim.',) * 2)


def _planned(specs, label, now, table, replace=()):
    table = [s for s in table if s not in replace]
    new = [s for n, s in enumerate(specs) if s not in table and s not in specs[:n]]
    if not new:
        return Plan('none', _same(f'O alarm zaten kurulu: {when_speech(specs[0], now)}.'))
    if len(table) + len(new) > MAX_ALARMS:
        return Plan('refuse', ("Altı alarm zaten kurulu. Birini silmek için 'alarmlarım neler' de, sonra sileceğini söyle.",
                               "Altı alarm zaten kurulu. Birini silmek için 'alarmlarım neler' deyin, sonra sileceğinizi söyleyin."))
    said = _join(when_speech(s, now) for s in new)
    return Plan('set', _same(f'Tamam. Alarm {said} çalacak.'), add=new, remove=list(replace), label=label)


def _matching(norm, now, table):
    """Cümlede söylenen saat / güne uyan alarmlar; hiçbiri söylenmediyse None."""
    tokens = _canonical(norm.split())
    mask, used = _days(tokens)
    day = None if mask else tr_dates.find_day([w for w, _o in tokens], now.date(), used)
    times = _times(tokens, used | (set(day.used) if day else set()), loose=True)
    if not times and day is None and not mask:
        return None, None
    hits = []
    for s in table:
        minute, days, once = unpack(s)
        if times and not any(minute == h * 60 + m or (not p and not sure and minute == (h * 60 + m + 720) % DAY)
                             or (p and minute == tr_dates.apply_part(h, p) * 60 + m) for h, m, p, sure, _u in times):
            continue
        if day is not None and (next_ring(s, now).date() != day.date if once else not days >> day.date.weekday() & 1):
            continue
        if mask and (once or days != mask):
            continue
        hits.append(s)
    return hits, (day if not times else None)


def _cancel(norm, now, table):
    if not table:
        return Plan('none', _same('Kurulu alarm yok.'))
    if _ALL_RE.search(norm):
        return Plan('cancel', _same('Alarm silindi.' if len(table) == 1 else 'Bütün alarmlar silindi.'), remove=list(table))
    hits, only_day = _matching(norm, now, table)
    if hits is None:
        hits = list(table)
    if not hits:
        return Plan('none', _same('Öyle bir alarm yok. ' + list_speech(table, now)))
    if len(hits) > 1:
        ordered = sorted(hits, key=lambda s: next_ring(s, now))
        said = '; '.join(when_speech(s, now) for s in ordered)
        return Plan('ask', _same(f'Hangisini sileyim? {_cap(said)}. Hepsi de olabilir.'),
                    pending={'kind': 'alarm', 'step': 'which', 'choices': ordered})
    if only_day is not None and not unpack(hits[0])[2]:
        return Plan('none', (f"O alarm {when_speech(hits[0], now)} çalıyor; tek günü silemem. Tamamen silmek için 'bütün alarmları sil' de.",
                             f"O alarm {when_speech(hits[0], now)} çalıyor; tek günü silemem. Tamamen silmek için 'bütün alarmları sil' deyin."))
    return Plan('cancel', _same(f'{_cap(when_speech(hits[0], now))} çalacak alarm silindi.'), remove=hits)


def _move(text, norm, now, table):
    """"alarmı sekize al", "yarım saat ileri al"; yer değiştirme değilse None."""
    tokens = _canonical(norm.split())
    words = [w for w, _o in tokens]
    rel = reminders._relative(words)                                                  # noqa: SLF001
    later, earlier = _LATER_RE.search(norm), _EARLIER_RE.search(norm)
    times = _times(tokens, (), loose=False)
    if rel is None and not times:
        return None
    if not table:
        return None                                      # taşınacak alarm yok: cümle bir kurma isteği gibi okunur
    if len(table) > 1:
        return Plan('ask', _same('Birden çok alarm var. ' + list_speech(table, now) + ' Önce birini sil, sonra yenisini kur.'))
    old = table[0]
    minute, days, once = unpack(old)
    if rel is not None and (later or earlier):
        shift = round(rel[0]) * (1 if later and not earlier else -1)
        if once:
            at = next_ring(old, now) + datetime.timedelta(minutes=shift)
            if at <= now or next_ring(_once(at), now) != at:
                return Plan('refuse', _same('Alarmı o saate alamam.'))
            return _planned([_once(at)], '', now, table, replace=[old])
        moved = minute + shift
        if not 0 <= moved < DAY:
            return Plan('refuse', _same('Alarmı o saate alamam.'))
        return _planned([pack(moved, days)], '', now, table, replace=[old])
    if not times:
        return None
    hour, new_minute, part, sure, _used = times[0]
    if part or sure:
        h = _hour24(hour, new_minute, part, sure, False, True, now)
    else:                                                # eski alarma en yakın olanı: sabahki alarm sabah kalır
        h = min((hour % 12, hour % 12 + 12), key=lambda x: abs(x * 60 + new_minute - minute))
    if not once:
        return _planned([pack(h * 60 + new_minute, days)], '', now, table, replace=[old])
    day = tr_dates.find_day(words, now.date())
    date = day.date if day is not None else next_ring(old, now).date()
    at = datetime.datetime.combine(date, datetime.time(h, new_minute), tzinfo=now.tzinfo)
    if at <= now:
        at = _next(h, new_minute, now)
    if next_ring(_once(at), now) != at:
        return _too_far()
    return _planned([_once(at)], '', now, table, replace=[old])


def answer(text, now, table, pending):
    """Plan.pending sorusunun cevabı -> Plan; cevap değilse None (cümle her zamanki yola gider)."""
    norm = fold_words(text)
    if _NO_RE.match(norm):
        return Plan('none', _same('Tamam, alarmlara dokunmadım.'))
    if pending.get('step') == 'which':
        choices = [s for s in pending.get('choices', ()) if s in table]
        if re.match(r'^(?:hepsi|ikisi|tumu|butun)', norm):
            return Plan('cancel', _same('Alarmlar silindi.'), remove=choices)
        order = {'birinci': 0, 'ilk': 0, 'ikinci': 1, 'ucuncu': 2, 'dorduncu': 3, 'besinci': 4, 'altinci': 5, 'sonuncu': len(choices) - 1}
        pick = next((n for stem, n in order.items() if norm.startswith(stem)), None)
        if pick is not None:
            return _cancel_one(choices[pick:pick + 1], now) if pick < len(choices) else None
        hits, _day = _matching(norm, now, choices)
        return _cancel_one(hits, now) if hits and len(hits) == 1 else None
    if len(norm.split()) > 8:
        return None
    return _set(text, now, table, wake=pending.get('wake', False), days=pending.get('days', 0), label=pending.get('label', ''), loose=True)


def _cancel_one(hits, now):
    if not hits:
        return None
    return Plan('cancel', _same(f'{_cap(when_speech(hits[0], now))} çalacak alarm silindi.'), remove=list(hits))
