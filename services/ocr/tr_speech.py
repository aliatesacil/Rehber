"""Türkçe yazıyı seslendirilecek biçime çevirir (TTS'ten hemen önce; ekranda yazılı biçim kalır).

Ses modeli (Piper / espeak-ng fonemleyicisi, MMS, ...) yazıyı harf harf okur: "SKT 12.2027", "500 mg",
"23:50", "12,50 TL", "%20", "2x1" gibi ilaç kutusu, fiş ve saat metinleri ya yanlış ya anlaşılmaz okunur.
Görme engelli kullanıcı için en tehlikeli hata budur: doz, tarih ve tutar. Bu modül bu yazıları Türkçe
söylenişine çevirir:

    >>> normalize('SKT: 12.2027. Doz: 500 mg, günde 2x1.')
    'son kullanma tarihi: Aralık iki bin yirmi yedi. Doz: beş yüz miligram, günde iki kere bir.'

Sayıda nokta ve virgül (20 Ara 2026; en tehlikeli yanlış büyüklüktür):
  - virgül ondalıktır: 12,50. Nokta, ardından tam üç rakam geliyorsa ve başta sıfır yoksa binliktir (1.250); bunun
    dışında ondalıktır: 0.5, 12.50, 0.125, 2.0000. İkisi birlikteyse sondaki ondalıktır (1.250,90 / 1,250.90).
  - "1.250 mg" iki türlü de okunabilir (bin iki yüz elli / bir virgül yirmi beş). Doz, ağırlık, hacim ve yüzdede
    binlik okunur, arkasından yazılışı da söylenir: "bin iki yüz elli miligram, yazılışı bir nokta iki yüz elli".
    Sonu 00 olan doz (1.500 mg) kesin binliktir; terazi 1.500 kg yazdığı için kilo ve litrede o da söylenir.
  - boşlukla ayrılmış rakamlar birleştirilmez ("5 00 mg" beş yüz değildir); ilk rakamı olmayan ".5 mg" de "nokta beş
    miligram" okunur (rakam kutuda ya da okumada eksik olabilir: 0.5 / 2.5).

Kurallar yalnız rakam, simge ve bilinen kısaltmalara dokunur; düz Türkçe sözcükler olduğu gibi kalır. Bağımlılık
yoktur (sunucu, masa köprüsü ve ses paketi üreticisi aynı modülü kullanır). Testler: tests/service/tr_speech_test.py.
Android'deki karşılığı (TrSpeechNormalizer.java) bu dosyanın kural kural çevirisidir; sıra önemlidir.
"""
import re

__all__ = ['normalize', 'number_words', 'digits_words', 'spell_letters']

_ONES = ('', 'bir', 'iki', 'üç', 'dört', 'beş', 'altı', 'yedi', 'sekiz', 'dokuz')
_TENS = ('', 'on', 'yirmi', 'otuz', 'kırk', 'elli', 'altmış', 'yetmiş', 'seksen', 'doksan')
_SCALES = ((10 ** 12, 'trilyon'), (10 ** 9, 'milyar'), (10 ** 6, 'milyon'), (1000, 'bin'))
_DIGIT = ('sıfır', 'bir', 'iki', 'üç', 'dört', 'beş', 'altı', 'yedi', 'sekiz', 'dokuz')
MONTHS = ('Ocak', 'Şubat', 'Mart', 'Nisan', 'Mayıs', 'Haziran', 'Temmuz', 'Ağustos', 'Eylül', 'Ekim', 'Kasım', 'Aralık')

# Turkish letter names, for acronyms (PTT -> pe te te). Q/W/X are not Turkish letters but appear in brands and QR.
_LETTERS = {
    'A': 'a', 'B': 'be', 'C': 'ce', 'Ç': 'çe', 'D': 'de', 'E': 'e', 'F': 'fe', 'G': 'ge', 'Ğ': 'yumuşak ge',
    'H': 'he', 'I': 'ı', 'İ': 'i', 'J': 'je', 'K': 'ke', 'L': 'le', 'M': 'me', 'N': 'ne', 'O': 'o', 'Ö': 'ö',
    'P': 'pe', 'Q': 'kü', 'R': 're', 'S': 'se', 'Ş': 'şe', 'T': 'te', 'U': 'u', 'Ü': 'ü', 'V': 've', 'W': 'dabılyu',
    'X': 'iks', 'Y': 'ye', 'Z': 'ze',
}
_VOWELS = set('aeıioöuüAEIİOÖUÜ')


def _below_thousand(n):
    hundreds, rest = divmod(n, 100)
    tens, ones = divmod(rest, 10)
    words = []
    if hundreds:
        words.append('yüz' if hundreds == 1 else f'{_ONES[hundreds]} yüz')
    if tens:
        words.append(_TENS[tens])
    if ones:
        words.append(_ONES[ones])
    return ' '.join(words)


def number_words(n):
    """Integer -> Turkish words: 1250 -> 'bin iki yüz elli', 1000000 -> 'bir milyon', -3 -> 'eksi üç'."""
    n = int(n)
    if n == 0:
        return 'sıfır'
    if n < 0:
        return 'eksi ' + number_words(-n)
    words = []
    for value, name in _SCALES:
        count, n = divmod(n, value)
        if count:
            # "bin", never "bir bin"; but "bir milyon", "bir milyar".
            words.append(name if (count == 1 and value == 1000) else f'{number_words(count)} {name}')
    if n:
        words.append(_below_thousand(n))
    return ' '.join(words)


def digits_words(digits):
    """Read a digit string one by one: '0532' -> 'sıfır beş üç iki'."""
    return ' '.join(_DIGIT[int(d)] for d in digits if d.isdigit())


def _int_with_zeros(digits):
    """'0532' -> 'sıfır beş yüz otuz iki' (leading zeros read, then the number)."""
    stripped = digits.lstrip('0')
    zeros = len(digits) - len(stripped)
    head = ' '.join(['sıfır'] * zeros)
    if not stripped:
        return head
    return (head + ' ' if head else '') + number_words(int(stripped))


def _fraction_words(digits):
    """Decimal part: '5' -> 'beş', '25' -> 'yirmi beş', '05' -> 'sıfır beş'."""
    return _int_with_zeros(digits)


def spell_letters(word):
    """'PTT' -> 'pe te te' (Turkish letter names)."""
    return ' '.join(_LETTERS.get(ch, ch) for ch in word.upper() if ch.isalpha())


def _soften(words, suffix):
    """Attach a written suffix to number words: 4'e -> 'dörde' (t -> d before a vowel), 5'i -> 'beşi'."""
    if suffix and suffix[0] in _VOWELS and words.endswith('dört'):
        words = words[:-1] + 'd'
    return words + suffix


# ---------------------------------------------------------------------------------------------------------- rules
_TR_LOWER = 'a-zçğıöşü'
_TR_UPPER = 'A-ZÇĞİÖŞÜ'
_NUMBER_WORDS = _ONES[1:] + _TENS[1:] + ('sıfır', 'yüz') + tuple(name for _, name in _SCALES)

# Expiry and production labels (and "No"): spoken first, because they tell the date rules what "03/27" is.
_LABELS = (
    (r"(?i)\bS\.?\s?K\.?\s?T\.?(?:'\w+)?(?=\W|\d|$)", 'son kullanma tarihi'),
    (r'\b[Ss]on\s?[Kk]ul\.?\s?[Tt]ar\.?(?=\W|\d|$)', 'son kullanma tarihi'),
    (r"\bS\.?T\.?T\.?(?:'\w+)?(?=\W|\d|$)", 'son tüketim tarihi'),
    (r"\bT\.?E\.?T\.?T\.?(?:'\w+)?(?=\W|\d|$)", 'tavsiye edilen tüketim tarihi'),
    (r"\bÜ\.?\s?T\.?(?=\s*[:\d])|\bÜRT\.?(?=\s*[:\d])", 'üretim tarihi'),
    (r'\b(?:EXP|Exp|exp)(?![^\W\d_])\.?(?:\s?(?:DATE|Date|date)(?![^\W\d_])\.?)?(?=[\s/.]*(?:[:\d]|[A-ZŞİĞ]{3}[\s./-]{0,2}20\d\d))',
     'son kullanma'),
    (r'\b(?:MFG|Mfg)\.?(?=\s*[:\d])', 'üretim'),
    (r'\b(?:[Nn]o|NO)\s?[.:](?=\s*\d)', 'numara '),          # before the slash rule: "No: 3/12" is no fraction
    (r'\b(?:[Nn]o|NO)\b(?=\s*\d)', 'numara'),
    (r'№', 'numara'),
)
# A label printed (or read) without a space after a number: "12345EXP 03/27", "12.2027LOT 45".
_GLUED_LABEL = re.compile(r'(?<=\d)(?=S\.?K\.?T|S\.?T\.?T|T\.?E\.?T\.?T|EXP|ÜRT|LOT)')
_LABELS = tuple((re.compile(p), r) for p, r in _LABELS) + (
    (re.compile(r'\b(son kullanma(?: tarihi)?|(?:son|tavsiye edilen) tüketim tarihi|üretim(?: tarihi)?)(?=\d)'), r'\1 '),)   # SKT12.2027

# Fixed abbreviations (case sensitive where the lower case is an ordinary word).
_ABBREV = (
    (r'\bT\.\s?C\.', 'Türkiye Cumhuriyeti'),
    (r'\bLtd\.\s?Şti\.?', 'limitet şirketi'),
    (r'\bA\.\s?Ş\.', 'a şe'),
    (r'\bvb\.', 've benzeri'),
    (r'\bvs\.', 'vesaire'),
    (r'\börn\.', 'örneğin'),
    (r'\bbkz\.', 'bakınız'),
    (r'\bDr\.', 'doktor'),
    (r'\bDoç\.', 'doçent'),
    (r'\bProf\.', 'profesör'),
    (r'\bAv\.', 'avukat'),
    (r'\bEcz\.', 'eczacı'),
    (r'(?<=nci )[Cc]ad\.|(?<=ncı )[Cc]ad\.|(?<=ncu )[Cc]ad\.|(?<=ncü )[Cc]ad\.', 'cadde'),
    (r'\bCad\.', 'caddesi'),
    (r'\b(?:Sok|Sk)\.', 'sokak'),
    (r'(?<=nci )[Mm]ah\.|(?<=ncı )[Mm]ah\.|(?<=ncu )[Mm]ah\.|(?<=ncü )[Mm]ah\.', 'mahalle'),
    (r'\bMah\.', 'mahallesi'),
    (r'\bApt\.', 'apartmanı'),
    (r'\bBlv\.', 'bulvarı'),
    (r'\bTel\s?[.:]', 'telefon:'),
    (r'\bTel\b', 'telefon'),
    (r'\bKDV\b', 'ka de ve'),
    (r'\bIBAN\b', 'iban'),
    (r'\bQR\b', 'kü ar'),
    (r'\bWi-?Fi\b', 'vay fay'),
    (r'\bpH\b', 'pe ha'),
    (r'\b(?:COVID|Covid|covid)\b', 'kovid'),
    (r'\bTL\b', 'lira'),
)
_ABBREV = tuple((re.compile(p), r) for p, r in _ABBREV)


def _long_form(spoken):
    """The words of an abbreviation, apart from what is printed right behind its dot: Dr.Ayşe -> doktor Ayşe."""
    return lambda m: spoken + (' ' if m.group(0)[-1] in '.:' and re.match(r'\.?\w', m.string[m.end():]) else '')


_UNITS = {
    'mg': 'miligram', 'mcg': 'mikrogram', 'µg': 'mikrogram', 'μg': 'mikrogram', 'ng': 'nanogram', 'g': 'gram',
    'gr': 'gram', 'kg': 'kilogram', 'ml': 'mililitre', 'mL': 'mililitre', 'cl': 'santilitre', 'dl': 'desilitre',
    'dL': 'desilitre', 'lt': 'litre', 'L': 'litre', 'cc': 'santimetreküp',
    'cm': 'santimetre', 'mm': 'milimetre', 'm': 'metre', 'km': 'kilometre',
    'm²': 'metrekare', 'm2': 'metrekare', 'm³': 'metreküp', 'm3': 'metreküp', 'cm²': 'santimetrekare',
    'cm2': 'santimetrekare', 'cm³': 'santimetreküp', 'cm3': 'santimetreküp',
    'IU': 'ünite', 'iu': 'ünite', 'IE': 'ünite', 'mmol': 'milimol', 'kcal': 'kilokalori', 'kJ': 'kilojul',
    'mAh': 'miliamper saat', 'V': 'volt', 'W': 'vat', 'kWh': 'kilovat saat', 'Hz': 'hertz', 'kHz': 'kilohertz',
    'GB': 'gigabayt', 'MB': 'megabayt', 'dB': 'desibel',
    'sn': 'saniye', 'dk': 'dakika', 'sa': 'saat', 'mmHg': 'milimetre cıva', 'bpm': 'atım', 'tb': 'tablet',
    # Labels are often printed in capitals.
    'MG': 'miligram', 'MCG': 'mikrogram', 'ML': 'mililitre', 'KG': 'kilogram', 'GR': 'gram', 'LT': 'litre',
    'CM': 'santimetre', 'MM': 'milimetre', 'KM': 'kilometre', 'CC': 'santimetreküp', 'KCAL': 'kilokalori',
    'G': 'gram', 'Kg': 'kilogram', 'Gr': 'gram', 'Ml': 'mililitre', 'Lt': 'litre', 'Km': 'kilometre', 'Cm': 'santimetre',
}
_UNIT_RE = '|'.join(sorted((re.escape(u) for u in _UNITS), key=len, reverse=True))
# After a slash also whole words: "10 mg/gün", "45,90 TL/kg".
_PER = {'gün': 'gün', 'saat': 'saat', 'h': 'saat', 'hafta': 'hafta', 'ay': 'ay', 'yıl': 'yıl', 'doz': 'doz',
        'tablet': 'tablet', 'adet': 'adet', 'kişi': 'kişi', 'dakika': 'dakika'}
_PER_RE = '|'.join(sorted(_PER, key=len, reverse=True))
_DOSE = frozenset(('miligram', 'mikrogram', 'nanogram', 'gram', 'mililitre', 'santimetreküp', 'milimol', 'desilitre'))
_SCALE = frozenset(('kilogram', 'litre', 'santilitre', 'yüzde'))      # printed with three decimals by scales and pumps
_MATTER = _DOSE | _SCALE | frozenset(('ünite', 'tablet'))             # never negative: "-500 mg" is a list dash
# The same units written out: "1.250 miligram" is as ambiguous as "1.250 mg". The printed word is kept.
_NAMED = {form: 'kilogram' if name == 'kilo' else name
          for name in ('miligram', 'mikrogram', 'nanogram', 'kilogram', 'gram', 'kilo', 'mililitre', 'santilitre', 'desilitre', 'litre',
                       'santimetreküp', 'milimol')
          for form in (name, name[0].upper() + name[1:], name.replace('i', 'İ').upper(), name.upper())}
_NAMED_RE = '|'.join(name + ('(?![mkjhvbwMKJHVBW])' if len(name) == 4 and name[0] in 'kK' else '')      # not "kilometre"
                     for name in sorted(_NAMED, key=len, reverse=True))
_KINDS = ({'miligram', 'mikrogram', 'nanogram', 'gram', 'kilogram', 'ünite'}, {'kilokalori', 'kilojul'})

_CURRENCY = {'TL': 'lira', '₺': 'lira', 'TRY': 'lira', 'lira': 'lira', 'Lira': 'lira', 'LİRA': 'lira',
             '€': 'avro', 'EUR': 'avro', 'euro': 'avro', 'Euro': 'avro', 'avro': 'avro',
             '$': 'dolar', 'USD': 'dolar', 'dolar': 'dolar', 'Dolar': 'dolar',
             '£': 'sterlin', 'GBP': 'sterlin', 'sterlin': 'sterlin'}
_CURRENCY_RE = '|'.join(sorted((re.escape(c) for c in _CURRENCY), key=len, reverse=True))
_SUB = {'lira': 'kuruş', 'avro': 'sent', 'dolar': 'sent', 'sterlin': 'peni'}

_NUM = r'\d+(?:[.,]\d+)*'                   # any printed number: 1250, 1.250, 12,50, 1.250,90; _parse says what it is
_FREE = r'(?<![\d])(?<!\d[.,])'             # ... from its first digit on, never the tail of a longer one
_AMOUNT_AHEAD = rf'(?=\s?(?:(?:{_UNIT_RE}|{_CURRENCY_RE}|%)(?!\w)|(?:{_NAMED_RE})))'


# ------------------------------------------------------------------------------------------------- printed numbers
def _parse(token):
    """(kind, whole, fraction): 'int' | 'dec' | 'group' (1.250: thousands, or a decimal written with a dot) | 'odd'."""
    seps = [ch for ch in token if ch in '.,']
    groups = re.split('[.,]', token)
    if not seps:
        return 'int', token, None
    head_ok = 1 <= len(groups[0]) <= 3 and groups[0][0] != '0'
    if len(seps) == 1:
        if seps[0] == '.' and head_ok and len(groups[1]) == 3:
            return 'group', groups[0] + groups[1], None
        return 'dec', groups[0], groups[1]
    thousands = head_ok and all(len(g) == 3 for g in groups[1:-1]) and len(set(seps[:-1])) == 1
    if thousands and seps[-1] != seps[-2]:                      # 1.250,90 / 1,250.90
        return 'dec', ''.join(groups[:-1]), groups[-1]
    if thousands and len(groups[-1]) == 3:                      # 1.000.000 / 1,000,000
        return 'int', ''.join(groups), None
    if thousands and len(groups[-1]) == 2:                      # 1.250.90
        return 'dec', ''.join(groups[:-1]), groups[-1]
    return 'odd', token, None


_MARK = {'.': 'nokta', ',': 'virgül'}


def _as_printed(token):
    """Separator by separator: '1.250' -> 'bir nokta iki yüz elli', '192.168.1.1' -> '... nokta ...'."""
    words = []
    for part in re.split('([.,])', token):
        words.append(_MARK.get(part) or _int_with_zeros(part))
    return ' '.join(words)


def _note(token, unit):
    """How an ambiguous group was printed: '1.250' of mg -> ', yazılışı bir nokta iki yüz elli'; else ''."""
    kind, whole, _ = _parse(token)
    if kind == 'group' and (unit in _SCALE or (unit in _DOSE and not whole.endswith('00'))):
        return f', yazılışı {_as_printed(token)}'
    return ''


def _unit_ahead(text):
    """The unit word that starts this text (' mg tablet' -> 'miligram'), or ''."""
    m = re.match(rf'\s?(?:({_UNIT_RE})(?!\w)|({_NAMED_RE}))', text)
    return '' if m is None else _UNITS.get(m.group(1)) or _NAMED[m.group(2)]


def _earlier(token, unit):
    """An amount whose unit is said later ("1.250-2 mg", "1.250/125 mg"): its note cannot wait for the unit."""
    note = _note(token, unit)
    return _number(token, measured=True) + (note + ',' if note else '')


def _number(token, unit='', measured=False):
    """A printed number and its unit word. measured: an amount (its decimal mark is said "virgül", even a dot)."""
    kind, whole, frac = _parse(token)
    tail = f' {unit}' if unit else ''
    if kind == 'odd':
        return _as_printed(token) + tail
    words = _int_with_zeros(whole)
    if kind == 'dec':
        mark = 'nokta' if '.' in token and ',' not in token and not measured else 'virgül'
        return f'{words} {mark} {_int_with_zeros(frac)}{tail}'
    return words + tail


def _pause(m, words):
    """A note ("..., yazılışı bir nokta iki yüz elli") ends with a comma when the sentence goes on."""
    return words + ',' if ', yazılışı ' in words and re.match(r'\s*[^\s.,;:!?)\]]', m.string[m.end():]) else words


def _money(token, cur):
    name = _CURRENCY[cur]
    kind, whole, frac = _parse(token)
    if kind == 'odd' or (frac and len(frac) > 2):               # 42,505 TL (fuel): not 42 lira 50 kuruş
        return _number(token, name, measured=True)
    words = f'{_int_with_zeros(whole)} {name}'
    if frac and int(frac):
        sub = f'{number_words(int((frac + "0")[:2]))} {_SUB[name]}'   # 12,5 TL -> 50 kuruş
        return sub if not int(whole) else f'{words} {sub}'
    return words


# ------------------------------------------------------------------------------------------------------------ dates
def _date_words(day, month, year):
    m = int(month)
    if not 1 <= m <= 12:
        return None
    y = int(year)
    if len(year) == 2:
        y += 2000
    parts = []
    if day is not None:
        d = int(day)
        if not 1 <= d <= 31:
            return None
        parts.append(number_words(d))
    parts.append(MONTHS[m - 1])
    parts.append(number_words(y))
    return ' '.join(parts)


_EXPIRY_CTX = re.compile(r'(?:son kullanma|tüketim|SKT|S\.K\.T|EXP|TETT|tarih\w*)\W{0,12}$', re.I)
_YEAR = r'20\d{2}|19\d{2}'
_MONTH = r'0?[1-9]|1[0-2]'
_MONTH2 = r'0[1-9]|1[0-2]'
# Month names of imported boxes ("EXP JUN 2027") and Turkish short forms, only right before a year.
_MONTH_NAMES = {name: i for i, names in enumerate((
    ('JAN', 'OCA'), ('FEB', 'ŞUB'), ('MAR',), ('APR', 'NİS'), ('MAY',), ('JUN', 'HAZ'), ('JUL', 'TEM'), ('AUG', 'AĞU'),
    ('SEP', 'EYL'), ('OCT', 'EKİ'), ('NOV', 'KAS'), ('DEC', 'ARA')), 1) for name in names}


def _apart(m, words):
    """Commas to the numbers beside it: "Aralık iki bin yirmi yedi, beş yüz miligram", never "yirmi yedi beş yüz"."""
    if not words:
        return words
    left = m.string[max(0, m.start() - 8):m.start()]
    before = ', ' if re.search(r'\d\s+$', left) else ' ' if left[-1:].isalpha() else ''      # TARİH12.2027
    return before + words + (',' if re.match(r'\s+[+(]?\d', m.string[m.end():m.end() + 8]) else '')


def _is_amount(m):
    """A unit follows a month and a year: "5/2000 mg" are two drugs. Not after an expiry label, and not when the "unit"
    is the L of a lot number ("SKT 2028/03 L 12")."""
    rest = m.string[m.end():]
    return (re.match(_AMOUNT_AHEAD, rest) is not None and not re.match(r'\s[LG]\s?\d', rest)
            and not _EXPIRY_CTX.search(m.string[max(0, m.start() - 30):m.start()]))


_A_DATE = rf'(?:\d{{1,2}}[./]\d{{1,2}}[./](?:{_YEAR})|(?:{_MONTH})[./](?:{_YEAR})|(?:{_YEAR})[./](?:{_MONTH2}))'


def _sub_dates(text):
    def full(m, d, mo, y):
        return _apart(m, _date_words(m.group(d), m.group(mo), m.group(y))) or m.group(0)

    def month(m, mo, y):
        return (not _is_amount(m) and _apart(m, _date_words(None, mo, y))) or m.group(0)

    # Two dates on one line: 03.2025/03.2028 (made / best before), 01.03.2027-15.03.2027.
    text = re.sub(rf'(?<![\d.,/-])({_A_DATE})\s?([/-])\s?(?={_A_DATE}(?![\d./-]))',
                  lambda m: m.group(1) + (', ' if m.group(2) == '/' else ' ile '), text)
    # 2027-03-15, 2027.03.15, 2027/03/15
    text = re.sub(rf'(?<![\d.,/-])({_YEAR})([./-])(\d{{1,2}})\2(\d{{1,2}})\b(?![./]\d)', lambda m: full(m, 4, 3, 1), text)
    # 15.03.2027, 15/03/2027, 15-03-2027, 15.03.27 (and both ends of 01.03.2027-15.03.2027)
    text = re.sub(r'(?<![\d.,/])(\d{1,2})([./])(\d{1,2})\2(\d{4}|\d{2})\b(?![./]\d)', lambda m: full(m, 1, 3, 4), text)
    text = re.sub(r'(?<![\d.,/-])(\d{1,2})(-)(\d{1,2})-(\d{4}|\d{2})\b(?![./-]\d)', lambda m: full(m, 1, 3, 4), text)
    # 15 / 03 / 2028, 15. 03. 2028: the reader puts spaces around the marks.
    text = re.sub(rf'(?<![\d.,/-])(\d{{1,2}})\s?([./-])\s?(\d{{1,2}})\s?\2\s?({_YEAR})\b(?![./-]\d)', lambda m: full(m, 1, 3, 4), text)
    # 12.2027, 03/2027, 03-2028 (month / four-digit year): the usual expiry format, unless a unit follows (_is_amount).
    # A dash also makes a range, so there the month has two digits.
    text = re.sub(rf'(?<![\d.,/%-])({_MONTH})[./]({_YEAR})\b(?![./]\d)',
                  lambda m: month(m, m.group(1), m.group(2)), text)
    text = re.sub(rf'(?<![\d.,/-])({_MONTH2})-({_YEAR})\b(?![./-]\d)',
                  lambda m: month(m, m.group(1), m.group(2)), text)
    # 2028/03, 2028-03, 2028.03 (not "2028.03 TL")
    text = re.sub(rf'(?<![\d.,/-])({_YEAR})[./-]({_MONTH2})\b(?![./-]?\d)',
                  lambda m: month(m, m.group(2), m.group(1)), text)
    # JUN 2027, MAR-2028, EKİ.2027, 15 MAR 2028, 15MAR2028
    text = re.sub(rf'(?<![\w.,])(?:(\d{{1,2}})[\s./-]{{0,2}})?({"|".join(_MONTH_NAMES)})[\s./-]{{0,2}}({_YEAR})\b',
                  lambda m: _apart(m, _date_words(m.group(1), _MONTH_NAMES[m.group(2)], m.group(3))) or m.group(0), text)

    # Only right after an expiry word: 15 03 2028, 03/27, 03-27 (month / two-digit year), 03 2028, 03 / 2028, 032028.
    text = re.sub(rf'(?<![\d.,/-])(\d{{1,2}})\s({_MONTH2})\s({_YEAR})\b(?![.,/-]\d)',
                  lambda m: full(m, 1, 2, 3) if _EXPIRY_CTX.search(text[max(0, m.start() - 30):m.start()]) else m.group(0), text)

    def after_label(m):
        # "Randevu tarihi: 10.12" is a day, not October 2012: a two-digit year of a label is near today's.
        if (len(m.group(2)) == 4 or '15' <= m.group(2) <= '49') and _EXPIRY_CTX.search(text[max(0, m.start() - 30):m.start()]):
            return month(m, m.group(1), m.group(2))
        return m.group(0)
    text = re.sub(rf'(?<![\d.,/-])({_MONTH2})\s?[./-]?\s?({_YEAR})\b(?![.,/-]\d)', after_label, text)
    return re.sub(rf'(?<![\d.,/-])({_MONTH})[./-](\d{{2}})\b(?![.,/-]\d)(?!\s?(?:gün|ay|hafta|yıl)\b)', after_label, text)


# ------------------------------------------------------------------------------------------------- times and phones
def _time_words(h, mm, ss=None):
    words = number_words(int(h))
    minute = int(mm)
    if minute:
        words += f' sıfır {number_words(minute)}' if minute < 10 else f' {number_words(minute)}'
    if ss is not None and int(ss):
        words += f' {number_words(int(ss))} saniye'
    return words


_CLOCK = r'(?:[01]?\d|2[0-4]):[0-5]\d'


def _sub_times(text):
    # A dilution, not a time: 1:1000, 1:10.000 (adrenaline).
    text = re.sub(r'(?<![\d:.,])1:(\d{1,3}(?:\.\d{3})+|\d{3,6})(?![\d:]|[.,]\d)',
                  lambda m: f'bir bölü {number_words(int(m.group(1).replace(".", "")))}', text)
    text = re.sub(rf'(?<![\d:])({_CLOCK})\s?-\s?({_CLOCK})(?![\d:])', r'\1 ile \2', text)     # 08:00-17:00

    def hours(m):      # 09.00-18.00: opening hours, when "saat" or whole quarters say so
        if not m.group(1) and not {m.group(3), m.group(5)} <= {'00', '15', '30', '45'}:
            return m.group(0)
        return f'{m.group(1) or ""}{_time_words(m.group(2), m.group(3))} ile {_time_words(m.group(4), m.group(5))}'
    text = re.sub(rf'(?<![\d.,:/%₺€$£-])(\b(?:[Ss]aat|SAAT):?\s+)?([01]?\d|2[0-4])\.([0-5]\d)\s?-\s?([01]?\d|2[0-4])\.([0-5]\d)\b'
                  rf'(?![.,/-]?\d)(?!{_AMOUNT_AHEAD}|\s?(?:°|derece))', hours, text)
    # 23:50, 09:05, 14:30:15; a dot only after "saat" ("saat 14.30", not "24 saat 12.50 TL").
    text = re.sub(r'(?<![\d:.,])([01]?\d|2[0-4]):([0-5]\d)(?::([0-5]\d))?(?![\d:])',
                  lambda m: _apart(m, _time_words(m.group(1), m.group(2), m.group(3))), text)
    return re.sub(rf'(\b(?:[Ss]aat|SAAT):?\s+)([01]?\d|2[0-3])\.([0-5]\d)\b(?![.,]\d)(?!{_AMOUNT_AHEAD})',
                  lambda m: m.group(1) + _time_words(m.group(2), m.group(3)), text)


def _groups(*groups):
    return ', '.join(_int_with_zeros(g) for g in groups)


def _phone(m):
    digits = re.findall(r'\d+', re.sub(r'(?<!\d)0\s?\(', '(0', m.group(0)))      # 0 (312) -> (0312)
    lead = 'artı ' if m.group(0).lstrip().startswith('+') else ''
    if len(digits[-1]) == 4:                                    # 0532 123 4567 -> ... 45 67
        digits[-1:] = [digits[-1][:2], digits[-1][2:]]
    return _apart(m, lead + _groups(*digits))


def _sub_phones(text):
    sep = r'[\s.-]'
    # 0532 123 45 67, +90 532 123 45 67, (0212) 555 12 34, 0532-123-4567, 0532.123.45.67
    text = re.sub(rf'(?<![\w.,])(?:\+\d{{1,3}}[\s-]?)?(?:0\s?(?=\())?\(?0?\d{{3}}\)?{sep}\d{{3}}{sep}\d{{2}}{sep}\d{{2}}\b', _phone, text)
    text = re.sub(rf'(?<![\w.,])(?:\+\d{{1,3}}[\s-]?\(?[2-58]|\(?0[2-58]|\([2-58]|5)\d{{2}}\)?{sep}\d{{3}}{sep}\d{{4}}\b',
                  _phone, text)
    # 05321234567, +905321234567: the same pauses as when it is printed in groups.
    text = re.sub(r'(?<![\w.,])(\+90\s?)?(0?[2-58]\d{2})(\d{3})(\d{2})(\d{2})\b',
                  lambda m: ('artı doksan, ' if m.group(1) else '') + _groups(*m.groups()[1:])
                  if m.group(1) or m.group(2)[0] == '0' else m.group(0), text)
    # Service numbers: 444 0 333, 444 08 33, 444 1234; 0850 222 0 100.
    text = re.sub(r'(?<![\w.,])(444)[\s-](\d)[\s-](\d{3})\b', lambda m: _groups(*m.groups()), text)
    text = re.sub(rf'(?<![\w.,])(444)[\s-](\d{{2}})[\s-]?(\d{{2}})\b(?!{_AMOUNT_AHEAD})',
                  lambda m: _groups(*m.groups()), text)
    return re.sub(r'(?<![\w.,])(0[58]\d{2})[\s-](\d{3})[\s-](\d)[\s-](\d{3})\b', lambda m: _groups(*m.groups()), text)


# ------------------------------------------------------------------------------------- ranges, signs and fractions
def _comma(m, token):
    """The decimal dot of an amount range's first number as a comma, so that both ends are said alike (0.5-1 mg)."""
    if not (re.search(r'[%‰₺€$£]\s?$', m.string[:m.start()]) or re.match(rf'{_AMOUNT_AHEAD}|\s?(?:°|derece)', m.string[m.end():])):
        return token
    return token.replace('.', ',') if _parse(token)[0] == 'dec' and token.count('.') == 1 and ',' not in token else token


def _range(m):
    first, unit, second = m.group(1), m.group(2), m.group(3)
    if any(re.match(r'0\d{2,}', t) for t in (first, second)):   # 0312-4441234: a code, not a range
        return f'{first}, {second}'
    ahead = _unit_ahead(m.string[m.end():])
    if not unit and _note(first, ahead):
        return f'{_earlier(first, ahead)} ile {second}'
    return f'{_comma(m, first)}{" " + unit if unit else ""} ile {second}'


def _sub_dashes(text):
    # A code with three or more parts: 123-456-789.
    text = re.sub(r'(?<![\w.,-])\d+(?:-\d+){2,}(?![\w-])', lambda m: m.group(0).replace('-', ', '), text)
    # 100-200 mg, 2-8°C, 2°C-8°C, %5-10, 3 - 5 gün: the dash is said "ile", the numbers keep their own rules.
    text = re.sub(rf'(?<![\w.,/-])(-?{_NUM})\s?(°)\s?[CF]?\s?-\s?([+-]?{_NUM})(?=\s?°)', _range, text)
    text = re.sub(rf'(?<![\w.,/-])({_NUM})\s?({_UNIT_RE}|{_CURRENCY_RE})\s?-\s?({_NUM})(?=\s?\2(?!\w))', _range, text)
    text = re.sub(rf'(?<![\w.,/-])(-?{_NUM})()\s?-\s?({_NUM})(?![\d-])', _range, text)
    text = re.sub(rf'{_FREE}({_NUM} ile {_NUM})\s?([%‰])', r'\2\1', text)         # 5-10% -> %5 ile 10
    # A minus sign touches its number (a degree may stand apart). "- 5 yumurta" and "-500 mg" are list dashes.
    text = re.sub(r'(?<![\w.,)])-\s?(?=\d+(?:[.,]\d+)?\s?(?:°|derece))', 'eksi ', text)

    def sign(m):
        unit = re.match(rf'{_NUM}\s?({_UNIT_RE})(?!\w)', m.string[m.end():])
        return ', ' if unit and _UNITS[unit.group(1)] in _MATTER else 'eksi '
    text = re.sub(r'(?<![\w.,)])-(?=%?\d)', sign, text)
    text = re.sub(r'(?<![\w.,)])-\s+(?=\d)', ', ', text)
    return re.sub(r'(?<=[^\W\d_])-(?=\d)', ' ', text)          # COVID-19, Omega-3, B-12


_HALF_OF = (r'(?:tablet|tb|hap|kapsül|ölçek|kaşık|çay kaşığı|tatlı kaşığı|yemek kaşığı|çorba kaşığı|su bardağı|bardak|fincan|'
            rf'doz|ampul|flakon|poşet|paket|kutu|porsiyon|ekmek|kilo|litre|saat|{_UNIT_RE})')
_NOT_A_FRACTION = re.compile(r'(?:\b(?:[Nn]o|NO|numara|[Kk]at|[Dd]aire|[Bb]lok|[Kk]apı|[Ss]ayfa|[Bb]ölüm|[Ss]ayı|[Kk]arar|[Ee]sas'
                             r'|[Aa]da|[Pp]arsel|[Mm]adde|[Tt]ansiyon)|№)\W{0,3}$')


_PARTS = {(1, 2), (1, 3), (2, 3), (1, 4), (3, 4)}


def _slash(m):
    """Two numbers and a slash: 3/4 -> dörtte üç, 1 1/2 -> bir buçuk, 120/80 -> yüz yirmi bölü seksen.

    A fraction is said as one only when it can be nothing else: halves, thirds, quarters, and "1/10" without a unit.
    "5/10 mg" and "2/1000 mg" are two drugs in one tablet; "onda beş miligram" would be a tenth of the dose."""
    whole, a, b = m.group(1), m.group(2), m.group(3)
    before, after = m.string[:m.start()], m.string[m.end():]
    lead = f'{whole.strip()}, ' if whole else ''
    if not (a + b).isdigit():
        return f'{lead}{_earlier(a, _unit_ahead(after))} bölü {b}'
    x, y = int(a), int(b)
    if not whole and (x, y) in ((7, 24), (24, 7)):
        return 'yedi yirmi dört'
    if len(a) == 4 and len(b) == 4:                             # 2026/2027
        return f'{lead}{number_words(x)} {number_words(y)}'
    tenth = not whole and x == 1 and (2 <= y <= 10 or y in (100, 1000)) and not re.match(rf'\s?(?:{_UNIT_RE})(?!\w)', after)
    if a[0] == '0' or b[0] == '0' or _NOT_A_FRACTION.search(before) or not ((x, y) in _PARTS or tenth):
        return f'{lead}{_int_with_zeros(a)} bölü {b}'           # b keeps its unit: 875/125 mg
    if whole:
        return f'{number_words(int(whole))} ' + ('buçuk' if (x, y) == (1, 2) else f'tam {_fraction(x, y)}')
    if (x, y) == (1, 2) and (before.endswith(' kere ') or re.match(rf'\s?{_HALF_OF}(?!\w)| kere |\s?-\s?\d', after)):
        return 'yarım'                                          # "ikide bir" also means "every now and then"
    return _fraction(x, y)


# ------------------------------------------------------------------------------------------------- units and money
def _per(text):
    """The written denominators after an amount: '/5 ml', '/kg/gün' -> ' bölü beş mililitre', ' bölü kilogram bölü gün'."""
    out = ''
    for number, unit in re.findall(rf'/\s?({_NUM})?\s?({_UNIT_RE}|{_PER_RE})(?!\w)', text):
        name = _UNITS.get(unit) or _PER[unit]
        out += ' bölü ' + (_number(number, name, measured=True) if number else name)
    return out


_SUFFIX = rf"(?:'([{_TR_LOWER}]+))?"             # taken along so that a note comes after it: 1.250 mg'lık
_PER_CHAIN = rf'((?:\s?/\s?(?:{_NUM})?\s?(?:{_UNIT_RE}|{_PER_RE})(?!\w))*)'


def _unit(m):
    unit = _UNITS[m.group(2)]
    words, note = _number(m.group(1), unit, measured=True), _note(m.group(1), unit)
    suffix = f"'{m.group(4)}" if m.group(4) else ''
    same = re.match(rf'\s?/\s?({_NUM})\s?({_UNIT_RE})(?!\w)', m.group(3))
    if same and any(unit in kind and _UNITS[same.group(2)] in kind for kind in _KINDS):
        # Two amounts side by side (875 mg/125 mg, 245 kcal / 1025 kJ), not one per the other.
        second = _UNITS[same.group(2)]
        return _pause(m, f'{words}{note}, {_number(same.group(1), second, measured=True)}'
                      + _per(m.group(3)[same.end():]) + suffix + _note(same.group(1), second))
    return _pause(m, words + _per(m.group(3)) + suffix + note)


def _named_unit(m):
    """The unit written out, with its suffix: 1.250 miligramlık -> bin iki yüz elli miligramlık, yazılışı ..."""
    return _pause(m, f'{_number(m.group(1), measured=True)} {m.group(2)}{m.group(3)}{_note(m.group(1), _NAMED[m.group(2)])}')


def _currency(m):
    if m.group(1):
        return _money(m.group(2), m.group(1)) + _per(m.group(3))
    return _money(m.group(4), m.group(5)) + _per(m.group(6))


def _percent(m):
    name = 'binde' if '‰' in m.group(0) else 'yüzde'
    token = m.group(1) or m.group(2)
    suffix = f"'{m.group(3)}" if m.group(3) else ''
    return _pause(m, f'{name} {_number(token, measured=True)}{suffix}{_note(token, name)}')


_FRONT, _BACK = set('eiöüEİÖÜ'), set('aıouAIOU')


def _attach(stem, suffix):
    """A suffix written for the short form, on the spoken word: TL'ye -> liraya, 500 mg'lık -> miligramlık, 4'e -> dörde."""
    if stem in _NUMBER_WORDS:
        return _soften(stem, suffix)
    last = [ch for ch in stem if ch in _VOWELS][-1]
    if stem[-1] not in _VOWELS and len(suffix) > 1 and suffix[0] in 'ysn' and suffix[1] in _VOWELS:
        suffix = suffix[1:]                                     # kuruş'ye -> kuruşa
    out = ''
    for i, ch in enumerate(suffix):
        if ch in _VOWELS and suffix[i - 1:] != 'ki':            # -ki never changes
            if ch in 'ae':
                ch = 'a' if last in _BACK else 'e'
            elif ch in 'ıiuü':
                ch = {'a': 'ı', 'ı': 'ı', 'e': 'i', 'i': 'i', 'o': 'u', 'u': 'u', 'ö': 'ü', 'ü': 'ü'}[last]
            last = ch
        out += ch
    return stem + out


_SPOKEN_STEMS = '|'.join(sorted(set(_NUMBER_WORDS) | set(_UNITS.values()) | set(_CURRENCY.values())
                                | set(_SUB.values()) | {'derece', 'buçuk'}, key=len, reverse=True))


# ------------------------------------------------------------------------------------------------ links and letters
_TLD, _TLD_END = 'com|net|org|gov|edu|io|tr', r'(?![^\W\d_]|-(?!\d))'


def _url(m):
    host = re.sub(r'^(?:https?://)?(?:www\.)?', '', m.group(0), flags=re.I).split('/')[0]
    parts = [p for p in host.split('.') if p]
    spoken = {'com': 'kom', 'tr': 'te re', 'net': 'net', 'org': 'org', 'gov': 'gov', 'edu': 'edu', 'io': 'ay o'}
    return ' nokta '.join(spoken.get(p.lower(), p) for p in parts)


def _email(m):
    user, host = m.group(1), m.group(2)
    return f'{user} et {_url(re.match(r".+", host))}'


# Acronyms that contain a vowel but are still spelled (consonant-only ones are spelled anyway). LED is a word ("led").
_SPELLED = {'USB', 'ATM', 'AVM', 'ABD', 'AB', 'OCR', 'UV', 'UVA', 'UVB', 'İETT', 'İTS', 'ÖTV', 'EFT', 'EKG', 'İBB', 'ÖSYM',
            'EPDK', 'SOS'}
_SAID = {'SMS': 'es em es', 'SOS': 'es o es'}
# Words whose I is a dotted i, as printed by labels without Turkish letters (the neighbouring vowels do not show it).
_DOTTED = {'VITAMIN', 'VITAMINI', 'ASPIRIN', 'ILAÇ', 'ILAC', 'ILACI', 'DIKKAT', 'TARIH', 'TARIHI', 'FIYAT', 'FIYATI', 'LIRA',
           'LIRASI', 'BILGI', 'PIL', 'PILI', 'KIMLIK', 'CIHAZ', 'NISAN', 'MILIGRAM', 'TICARET', 'KLINIK', 'INSAN', 'SICIL',
           'SIRKET', 'IZIN', 'TIP', 'MINI', 'PIRINÇ', 'INDIRIM', 'INDIRIMLI', 'TRAFIK', 'PLASTIK'}


def tr_lower(word):
    return word.replace('I', 'ı').replace('İ', 'i').lower()


def _label_lower(word, dotted):
    """Lower case of a word in capitals. dotted: the text has İ somewhere, so its I is a real ı. Without it ("DERI",
    "ADRESI") an I after a front vowel is an i; after a back vowel (KAPI, EKRANI) it stays ı."""
    if dotted or 'I' not in word:
        return tr_lower(word)
    if word in _DOTTED:
        return word.replace('I', 'i').lower()
    vowels = [ch for ch in word if ch in _VOWELS]
    previous = next((ch for ch in vowels if ch != 'I'), 'A') if vowels[0] == 'I' else None
    out = ''
    for ch in word:
        if ch == 'I':
            ch = 'i' if previous in _FRONT else 'ı'
        elif ch in _VOWELS:
            previous = ch
        out += ch
    return out.lower()


def _acronym(m):
    word = m.group(1)
    suffix = (m.group(2) or '').lstrip("'’")
    if word == 'SOS' and re.search(rf'[{_TR_UPPER}]{{3,}}\s+$', m.string[:m.start()]):
        return m.group(0)          # ACI SOS on a label is sauce
    if word in _SAID:
        return _SAID[word] + suffix
    if word in _SPELLED or not any(ch in _VOWELS for ch in word):
        # K is said "ka" in acronyms (and written so: SGK'ya), although the alphabet calls it "ke".
        return ' '.join('ka' if ch == 'K' else _LETTERS[ch] for ch in word) + suffix
    return m.group(0)              # ELLİ, KAPI: a word in capitals, not an acronym


_ORDINAL_OF = ('Cad', 'Cadde', 'Caddesi', 'Sok', 'Sk', 'Sokak', 'Sokağı', 'Mah', 'Mahalle', 'Kat', 'Blok', 'Kısım', 'Etap', 'Bölge',
               'Noter', 'Noterliği', 'Levent', 'Şube', 'Hafta', 'Gün', 'Ay', 'Sınıf', 'Ünite', 'Bölüm', 'Sayfa', 'Madde', 'Dünya',
               'Ulusal', 'Uluslararası', 'Yıl', 'Dönem', 'Adım', 'Peron', 'Hat')
_SYMBOLS = (('±', ' artı eksi '), ('≤', ' en çok '), ('≥', ' en az '), ('≈', ' yaklaşık '))


def normalize(text):
    """Written Turkish -> what a Turkish speaker would say. Idempotent on plain prose."""
    if not text:
        return ''
    t = str(text)
    t = re.sub('[\u00a0\u202f\u2009]', ' ', t)
    t = t.replace('’', "'").replace('‘', "'").replace('…', '.')
    t = re.sub('[–−‐‑]', '-', t)
    t = re.sub('[º˚]', '°', t)
    t = re.sub(r'(\d)\s?([½¼¾⅓⅔])', r'\1 \2', t)
    for sign, written in (('½', '1/2'), ('¼', '1/4'), ('¾', '3/4'), ('⅓', '1/3'), ('⅔', '2/3')):
        t = t.replace(sign, written)
    t = re.sub(r'(?<=\d)\s?\*\s?(?=\d)', 'x', t)                # 2*1
    t = re.sub(r'[•▪●◦■□*_#]+', ' ', t)
    for sign, spoken in _SYMBOLS:
        t = t.replace(sign, spoken)
    t = re.sub(r'<\s?(?=\d)', ' küçüktür ', t)
    t = re.sub(r'>\s?(?=\d)', ' büyüktür ', t)
    t = re.sub(r'~\s?(?=\d)', 'yaklaşık ', t)

    # Links and e-mail before anything splits on dots.
    t = re.sub(r'\b([\w.+-]+)@([\w-]+(?:\.[\w-]+)+)\b', _email, t)
    t = re.sub(rf'\b(?:https?://)?(?:www\.)?[\w-]+(?:\.[\w-]+)*\.(?:{_TLD})(?:\.tr)?{_TLD_END}(?:/\S*)?',
               _url, t, flags=re.I)

    t = _GLUED_LABEL.sub(' ', t)
    t = re.sub(r'(?<=[^\W\d_])(?=[%‰₺€$£]\s?\d)', ' ', t)      # KDV%20, Tutar₺12,50
    for pattern, spoken in _LABELS:
        t = pattern.sub(spoken, t)
    t = _sub_dates(t)
    t = _sub_phones(t)
    t = _sub_times(t)

    # Dosage 2x1, 3 x 500 mg, 2 x 12,50 TL: only the x is said here, so the numbers keep their unit. "2x" alone: iki kere.
    t = re.sub(r'(?<=\d)\s?[xX×]\s?(?=[.,]?\d)', ' kere ', t)
    t = re.sub(r'(\d\s?[^\W\d_]{1,8})\s+[xX×]\s+(?=\d)', r'\1 kere ', t)      # 2 adet x 12,50; not "Faktör X 500 IU"
    t = re.sub(r'(?<=\d)\s?[xX×](?!\w)', ' kere', t)
    t = re.sub(r'\b([2-6])G\b', r'\1 ge', t)                   # 5G, before "500 G"

    t = re.sub(r'(?<![\w%])%\s?-(?=\d)', '-%', t)                # %-5
    # ".5 mg" must not become "beş miligram": the mark is said, the missing digit is not invented.
    t = re.sub(r'%\s?([.,])(?=\d)', lambda m: f'yüzde {_MARK[m.group(1)]} ', t)
    t = re.sub(r'(?<![^\s(\[/+-])([.,])(?=\d)', lambda m: f'{_MARK[m.group(1)]} ', t)

    t = _sub_dashes(t)
    # Three strengths in one tablet: every one stays a number of its own, the last keeps the unit.
    t = re.sub(rf'{_FREE}((?:{_NUM}\s?/\s?){{2,}})(?=\d)',
               lambda m: ' bölü '.join(_earlier(n, _unit_ahead(re.sub(rf'^{_NUM}', '', m.string[m.end():])))
                                       for n in re.findall(_NUM, m.group(1))) + ' bölü ', t)
    t = re.sub(rf'{_FREE}(?:(\d+\s)(?=\d+\s?/\s?\d))?({_NUM})\s?/\s?({_NUM})', _slash, t)

    # Two numbers side by side stay two: "D3 1000 IU" is not "üç bin", "5 00 mg" is not "beş yüz".
    t = re.sub(r'(?<=\d)\s+(?=\d)', ', ', t)

    # Percent: %20, % 2,5, 20%, 0.05%; ‰5.
    t = re.sub(rf'(?:[%‰]\s?({_NUM})|{_FREE}({_NUM})\s?[%‰]){_SUFFIX}', _percent, t)
    t = re.sub(rf'\b([Yy]üzde )({_NUM})', lambda m: _pause(m, f"{m.group(1)}{_earlier(m.group(2), 'yüzde')}".rstrip(',')), t)
    # Money: ₺12,50 / 12,50 TL / 1.250,00 ₺ / $5 / 45,90 TL/kg. Left to right, so a sign belongs to one number only.
    t = re.sub(rf'([₺€$£])\s?({_NUM}){_PER_CHAIN}|{_FREE}({_NUM})\s?({_CURRENCY_RE})(?!\w){_PER_CHAIN}', _currency, t)
    t = re.sub(rf'\b(TL|TRY|EUR|USD|GBP)\s?({_NUM})', lambda m: _money(m.group(2), m.group(1)), t)

    # Number + unit: 37,5°C, 500 mg, 2,5 ml, 5 mg/ml, 250 mg/5 ml.
    t = re.sub(rf'{_FREE}({_NUM})\s?°(?:\s?([CF])\b)?',
               lambda m: _number(m.group(1), 'fahrenhayt derece' if m.group(2) == 'F' else 'derece', measured=True), t)
    t = re.sub(rf'{_FREE}({_NUM})(?=\s?derece\b)', lambda m: _number(m.group(1), measured=True), t)
    t = re.sub(rf'{_FREE}({_NUM})\s?({_UNIT_RE})(?!\w){_PER_CHAIN}{_SUFFIX}', _unit, t)
    t = re.sub(rf"{_FREE}({_NUM})\s?({_NAMED_RE})('?[{_TR_LOWER}]*)(?!\w)", _named_unit, t)

    t = re.sub(rf'{_FREE}({_NUM})\s?/\s?(dk|dakika|sn|sa|saat|gün|hafta|ay|yıl)(?!\w)',           # a pulse of 72/dk
               lambda m: _number(m.group(1)) + _per('/' + m.group(2)), t)

    # Ordinals: "3. kat", "1. sınıf" (a dotted number before a lower-case word), "2. Cad.", "5. Blok", "5.kat", "2.ci".
    t = re.sub(rf'{_FREE}(\d+)\.(?:[ıiuü]?n)?c[ıiuü](?!\w)', lambda m: _ordinal(int(m.group(1))), t)
    t = re.sub(rf'(?<!kere ){_FREE}(\d{{1,3}}(?:\.\d{{3}})+|\d+)\.(?=\s+[{_TR_LOWER}]|\s*(?i:{"|".join(_ORDINAL_OF)})\b)',
               lambda m: _ordinal(int(m.group(1).replace('.', ''))) + ('' if m.string[m.end()].isspace() else ' '), t)

    # Remaining abbreviations and acronyms (with an optional Turkish suffix: PTT'ye). Letters and digits part first,
    # so that "COVID19" and "5Cad." hold a whole word.
    t = re.sub(r'(?<=[^\W\d_])(?=\d)|(?<=\d)(?=[^\W\d_])', ' ', t)        # B12, E322, 12A
    for pattern, spoken in _ABBREV:
        t = pattern.sub(_long_form(spoken), t)
    dotted = 'İ' in t
    t = re.sub(rf"\b([{_TR_UPPER}]{{2,5}})(['][{_TR_LOWER}]+)?\b", _acronym, t)
    # Words in capitals (labels, banknotes: "ELLİ TÜRK LİRASI"): Turkish lower case, read as words.
    t = re.sub(rf"\b[{_TR_UPPER}]{{2,}}\b", lambda m: _label_lower(m.group(0), dotted), t)

    # Long digit strings (barcodes, IDs): digit by digit. Then every other number.
    t = re.sub(rf'{_FREE}\d{{7,}}(?![.,]?\d)', lambda m: digits_words(m.group(0)), t)
    t = re.sub(_NUM, lambda m: _number(m.group(0)), t)
    t = re.sub(rf"\b({_SPOKEN_STEMS})'([{_TR_LOWER}]+)", lambda m: _attach(m.group(1), m.group(2)), t)   # 2027'de, 50 TL'lik

    # Symbols. A percent sign that no number took is said wherever it stands ("% =", "%" at a line end): waiting for
    # a letter behind it made the answer depend on the rules below, and a second pass said something else.
    t = t.replace('%', ' yüzde ').replace('‰', ' binde ')
    t = t.replace('&', ' ve ').replace('=', ' eşittir ').replace('@', ' et ').replace('+', ' artı ')
    t = re.sub(r'[()\[\]{}]', ', ', t)
    t = re.sub(r'\s*/\s*', ' ', t)
    # A dash left between two spoken numbers, dates or times: "... yirmi yedi-on beş Mart ..."
    t = re.sub(rf'\b({"|".join(_NUMBER_WORDS)}|yarım|buçuk)\s*-\s*(?=(?:{"|".join(_NUMBER_WORDS)})\b)', r'\1 ile ', t)
    t = re.sub(r'\s+([,.;:!?])', r'\1', t)
    t = re.sub(r'([,;:])(?:\s*[,;:])+', r'\1', t)
    t = re.sub(r'\.{2,}', '.', t)
    # The rules above can leave a word right before ".tr" ("5‰.tr"): the links are done, it must not look like one.
    t = re.sub(rf'(?<=[\w-])\.(?=(?:{_TLD}){_TLD_END})', ' .', t, flags=re.I)
    t = re.sub(r'\s{2,}', ' ', t).strip()
    t = re.sub(r'^[,;:\s]+', '', t)
    return t


def _ordinal(n):
    words = number_words(n)
    last = words.split()[-1]
    special = {'bir': 'birinci', 'iki': 'ikinci', 'üç': 'üçüncü', 'dört': 'dördüncü', 'beş': 'beşinci',
               'altı': 'altıncı', 'yedi': 'yedinci', 'sekiz': 'sekizinci', 'dokuz': 'dokuzuncu', 'on': 'onuncu',
               'yirmi': 'yirminci', 'otuz': 'otuzuncu', 'kırk': 'kırkıncı', 'elli': 'ellinci',
               'altmış': 'altmışıncı', 'yetmiş': 'yetmişinci', 'seksen': 'sekseninci', 'doksan': 'doksanıncı',
               'yüz': 'yüzüncü', 'bin': 'bininci', 'milyon': 'milyonuncu', 'milyar': 'milyarıncı'}
    return words[: len(words) - len(last)] + special.get(last, last)


def _locative(words):
    """'iki' -> 'ikide', 'dört' -> 'dörtte', 'on' -> 'onda' (vowel harmony + hard consonant)."""
    last = words.split()[-1]
    vowel = [ch for ch in last if ch in 'aeıioöuü'][-1]
    return words + ('t' if last[-1] in 'fstkçşhp' else 'd') + ('a' if vowel in 'aıou' else 'e')


def _fraction(a, b):
    """Turkish fractions: 1/2 -> 'ikide bir', 3/4 -> 'dörtte üç'."""
    return f'{_locative(number_words(b))} {number_words(a)}'
