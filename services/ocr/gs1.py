"""GS1 barcodes, Turkish drug-tracking (İTS) DataMatrix and TR Karekod payment codes (REHBER).

Every medicine box sold in Türkiye carries an İTS GS1 DataMatrix: GTIN (AI 01), serial (21),
expiry (17, YYMMDD) and lot (10). Read from the code, the expiry date is exact; read from the
printed text it is an OCR guess. This module turns a decoded payload into fields and one short
Turkish sentence, without guessing:

- A variable-length field (lot, serial) without a GS separator in front of more data cannot be
  split safely; everything after it is dropped and `ambiguous` is set, so the caller falls back
  to OCR instead of speaking a date the code may not contain.
- GTIN, EAN-13, EAN-8 and UPC-A check digits are verified; a wrong check digit is "unreadable".
- A TR Karekod (EMVCo merchant-presented QR, `000201...`) is checked with its CRC-16; a code
  whose CRC does not match is reported as possibly tampered and nothing in it is spoken as fact.

Nothing here opens a link, pays or looks anything up.
"""
import calendar
import datetime as dt
import re

GS = '\x1d'

# Symbology identifiers a decoder may put in front of the data (ISO/IEC 15424).
_SYMBOLOGY_PREFIXES = (']d2', ']C1', ']Q3', ']e0', ']J1', ']d1', ']Q1', ']E0', ']E4', ']E3')
GS1_SYMBOLOGY = (']d2', ']C1', ']Q3', ']e0', ']J1')
LINEAR_SYMBOLOGY = (']E0', ']E3', ']E4')  # EAN-13 / UPC-A, EAN-13 + add-on, EAN-8

# AIs with a predefined length (GS1 General Specifications, figure 7.8.5-2): the first two
# digits decide the length of the whole element string (AI + data).
_PREDEFINED_TOTAL = {
    '00': 20, '01': 16, '02': 16, '03': 16, '04': 18, '11': 8, '12': 8, '13': 8, '14': 8,
    '15': 8, '16': 8, '17': 8, '18': 8, '19': 8, '20': 4, '31': 10, '32': 10, '33': 10,
    '34': 10, '35': 10, '36': 10, '41': 16,
}

# Variable-length AIs this reader understands: AI -> maximum data length.
_VARIABLE = {
    '10': 20, '21': 20, '22': 20, '30': 8, '37': 8, '240': 30, '241': 30, '250': 30,
    '251': 30, '400': 30, '401': 30, '403': 30, '710': 20, '711': 20, '712': 20, '713': 20,
    '714': 20, '715': 20, '91': 90, '92': 90, '93': 90, '94': 90, '95': 90, '96': 90, '97': 90,
    '98': 90, '99': 90,
}

_FIELD_NAMES = {
    '00': 'sscc', '01': 'gtin', '02': 'content_gtin', '10': 'lot', '11': 'production_date',
    '15': 'best_before', '17': 'expiry', '21': 'serial', '30': 'count', '37': 'count',
    '710': 'national_code', '711': 'national_code', '712': 'national_code',
    '713': 'national_code', '714': 'national_code', '715': 'national_code',
}

_HRI_RE = re.compile(r'\((\d{2,4})\)')
_EMBEDDED_DATE_RE = re.compile(r'1[157]\d{2}(?:0[1-9]|1[0-2])(?:[0-2]\d|3[01])')
_DIGITS_RE = re.compile(r'^\d+$')
_BLANKS = ' \t\r\n'  # not str.strip(): Python counts the GS separator (0x1D) as whitespace
EXPIRING_SOON_DAYS = 30
# Offline barcode catalogue (product_db.Catalog) set by the server / bridge from REHBER_PRODUCT_DB;
# None = names are not known and only what the code itself carries is spoken.
CATALOG = None


# ---------------------------------------------------------------------------- check digits
def gs1_check_digit_ok(digits):
    """Mod-10 check used by GTIN-8/12/13/14, SSCC and GLN (rightmost digit is the check)."""
    if not digits or not _DIGITS_RE.match(digits) or len(digits) < 2:
        return False
    body, check = digits[:-1], int(digits[-1])
    total = 0
    for i, ch in enumerate(reversed(body)):
        total += int(ch) * (3 if i % 2 == 0 else 1)
    return (10 - total % 10) % 10 == check


# ---------------------------------------------------------------------------- dates
def gs1_date(yymmdd, today=None):
    """YYMMDD -> date with the GS1 century rule (§7.12); DD=00 is the month's last day."""
    if not yymmdd or len(yymmdd) != 6 or not _DIGITS_RE.match(yymmdd):
        return None
    yy, mm, dd = int(yymmdd[:2]), int(yymmdd[2:4]), int(yymmdd[4:])
    if not 1 <= mm <= 12:
        return None
    today = today or dt.date.today()
    century = today.year // 100 * 100
    diff = yy - today.year % 100
    if 51 <= diff <= 99:
        century -= 100
    elif -99 <= diff <= -50:
        century += 100
    year = century + yy
    last = calendar.monthrange(year, mm)[1]
    if dd == 0:
        dd = last
    if not 1 <= dd <= last:
        return None
    return dt.date(year, mm, dd)


def expiry_status(expiry, today=None):
    """('expired' | 'today' | 'soon' | 'ok', days_left)."""
    today = today or dt.date.today()
    days = (expiry - today).days
    if days < 0:
        return 'expired', days
    if days == 0:
        return 'today', 0
    if days <= EXPIRING_SOON_DAYS:
        return 'soon', days
    return 'ok', days


# ---------------------------------------------------------------------------- GS1 element strings
def _strip_symbology(payload):
    for prefix in _SYMBOLOGY_PREFIXES:
        if payload.startswith(prefix):
            return payload[len(prefix):], prefix
    return payload, ''


def looks_like_gs1(payload):
    """True for HRI '(01)...', a GS1 symbology identifier, a leading FNC1 or a valid '01'+GTIN."""
    text = (payload or '').strip(_BLANKS).replace('<GS>', GS)
    if not text:
        return False
    body, prefix = _strip_symbology(text)
    if prefix in GS1_SYMBOLOGY or body.startswith(GS):
        return True
    if _HRI_RE.match(body):
        return True
    return (len(body) >= 16 and body[:2] in ('01', '02') and body[2:16].isdigit()
            and gs1_check_digit_ok(body[2:16]) and (len(body) == 16 or GS in body or body[16:18] in (
                '10', '11', '15', '17', '21', '30')))


def _ai_at(body, i):
    """(ai, total_or_None, maxlen_or_None) for the AI starting at body[i]."""
    two = body[i:i + 2]
    if two in _PREDEFINED_TOTAL:
        if two in ('31', '32', '33', '34', '35', '36'):
            return body[i:i + 4], _PREDEFINED_TOTAL[two], None
        return two, _PREDEFINED_TOTAL[two], None
    for size in (2, 3, 4):
        ai = body[i:i + size]
        if ai in _VARIABLE:
            return ai, None, _VARIABLE[ai]
    return None, None, None


def _parse_hri(body):
    """'(01)…(17)…(10)…' -> [(ai, value)]; the parentheses are the separators."""
    out = []
    marks = list(_HRI_RE.finditer(body))
    for n, mark in enumerate(marks):
        end = marks[n + 1].start() if n + 1 < len(marks) else len(body)
        out.append((mark.group(1), body[mark.end():end].strip()))
    return out


def parse_gs1(payload, today=None):
    """Parse a GS1 element string; returns a dict, or None when it is not GS1 data.

    Keys: `elements` [(ai, value)], `gtin`, `gtin_ok`, `expiry` (date), `expiry_raw`, `lot`,
    `serial`, `best_before`, `production_date`, `ambiguous` (bool), `its` (bool).
    """
    text = (payload or '').strip(_BLANKS).replace('<GS>', GS)
    if not looks_like_gs1(text):
        return None
    body, _prefix = _strip_symbology(text)
    ambiguous = open_tail = False
    if _HRI_RE.match(body):
        elements = _parse_hri(body)
    else:
        body = body.lstrip(GS)
        no_separators = GS not in body
        elements, i = [], 0
        while i < len(body):
            if body[i] == GS:
                i += 1
                continue
            ai, total, maxlen = _ai_at(body, i)
            if ai is None:
                ambiguous = True  # unknown AI: we cannot know where it ends
                break
            if total is not None:
                value = body[i + len(ai):i + total]
                if len(value) != total - len(ai):
                    ambiguous = True
                    break
                elements.append((ai, value))
                i += total
                continue
            end = body.find(GS, i)
            value = body[i + len(ai):] if end < 0 else body[i + len(ai):end]
            if end < 0 and len(value) > maxlen:
                # No separator and longer than the AI allows: more AIs were glued on without
                # FNC1. Keep nothing of it rather than guess where the lot/serial stops.
                ambiguous = True
                break
            if end < 0 and no_separators:
                # The last field ran to the end of a code that has no FNC1 at all. That is
                # normal for a lone lot, but a decoder that drops FNC1 glues "21 serial 17 date"
                # together; if a date-like AI hides inside, we cannot split it safely.
                open_tail = True
                if _EMBEDDED_DATE_RE.search(value):
                    ambiguous = True
                    break
            elements.append((ai, value))
            i = len(body) if end < 0 else end + 1
    if not elements:
        return None
    fields = {'elements': elements, 'ambiguous': ambiguous, 'open_tail': open_tail}
    for ai, value in elements:
        name = _FIELD_NAMES.get(ai)
        if name and name not in fields:
            fields[name] = value
    if 'gtin' in fields:
        fields['gtin_ok'] = len(fields['gtin']) == 14 and gs1_check_digit_ok(fields['gtin'])
    for key in ('expiry', 'best_before', 'production_date'):
        if key in fields:
            fields[key + '_raw'] = fields[key]
            fields[key] = gs1_date(fields[key], today)
    ais = {ai for ai, _ in elements}
    fields['its'] = {'01', '17', '10', '21'} <= ais
    return fields


# ---------------------------------------------------------------------------- linear barcodes
def classify_linear(digits):
    """'ean13' | 'ean8' | 'upca' | 'isbn' | None for a plain digit string with a valid check digit."""
    if not digits or not _DIGITS_RE.match(digits):
        return None
    if len(digits) == 13 and gs1_check_digit_ok(digits):
        return 'isbn' if digits.startswith(('978', '979')) else 'ean13'
    if len(digits) == 12 and gs1_check_digit_ok(digits):
        return 'upca'
    if len(digits) == 8 and gs1_check_digit_ok(digits):
        return 'ean8'
    return None


def _grouped(digits, size=4):
    return ' '.join(digits[i:i + size] for i in range(0, len(digits), size))


# ---------------------------------------------------------------------------- TR Karekod (EMVCo MPM)
def crc16_ccitt(data):
    """CRC-16/CCITT-FALSE (poly 0x1021, init 0xFFFF) as used by EMVCo QR."""
    crc = 0xFFFF
    for byte in data.encode('utf-8'):
        crc ^= byte << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) if crc & 0x8000 else (crc << 1)
            crc &= 0xFFFF
    return crc


def _tlv(text):
    """Top-level EMVCo TLV list [(tag, value)] or None if malformed."""
    out, i = [], 0
    while i < len(text):
        if i + 4 > len(text) or not text[i:i + 4].isdigit():
            return None
        tag, length = text[i:i + 2], int(text[i + 2:i + 4])
        value = text[i + 4:i + 4 + length]
        if len(value) != length:
            return None
        out.append((tag, value))
        i += 4 + length
    return out


def looks_like_emv(payload):
    return (payload or '').strip(_BLANKS).startswith('000201')


def parse_emv(payload):
    """TR Karekod / EMVCo merchant-presented QR -> dict, or None if it is not one."""
    text = (payload or '').strip(_BLANKS)
    if not looks_like_emv(text):
        return None
    elements = _tlv(text)
    if elements is None:
        return {'valid': False, 'crc_ok': False}
    tags = dict(elements)
    crc_ok = False
    if '63' in tags and text.endswith(tags['63']) and len(tags['63']) == 4:
        try:
            crc_ok = crc16_ccitt(text[:-4]) == int(tags['63'], 16)
        except ValueError:
            crc_ok = False
    return {
        'valid': True, 'crc_ok': crc_ok, 'merchant': tags.get('59', '').strip(),
        'city': tags.get('60', '').strip(), 'amount': tags.get('54', '').strip(),
        'currency': tags.get('53', '').strip(), 'country': tags.get('58', '').strip(),
        'dynamic': tags.get('01') == '12',
    }


_CURRENCY = {'949': 'TL', '978': 'avro', '840': 'dolar', '826': 'sterlin'}


def _amount_text(amount, currency):
    if not re.match(r'^\d+(\.\d{1,2})?$', amount or ''):
        return ''
    whole, _, frac = amount.partition('.')
    shown = f'{int(whole)},{frac.ljust(2, "0")}' if frac else str(int(whole))
    unit = _CURRENCY.get(currency)
    return f'{shown} {unit}' if unit else shown


# ---------------------------------------------------------------------------- speech
def _date_text(day):
    return f'{day.day:02d}.{day.month:02d}.{day.year}'


def expiry_sentence(expiry, today=None, source='karekoda'):
    """One sentence about an expiry date; the warning comes first when it matters."""
    status, days = expiry_status(expiry, today)
    shown = _date_text(expiry)
    if status == 'expired':
        return f'Dikkat! Son kullanma tarihi geçmiş: {shown}. Kullanmayın.'
    if status == 'today':
        return f'Dikkat! Son kullanma tarihi bugün: {shown}.'
    if status == 'soon':
        return f'Dikkat! Son kullanma tarihi yaklaşıyor: {shown}, {days} gün kaldı.'
    return f'Son kullanma tarihi {shown}.'


def best_before_sentence(best, today=None):
    """AI 15 in its own words: the maker's quality date, not the "use by" date of AI 17."""
    if expiry_status(best, today)[0] == 'expired':
        return f'Dikkat! Tavsiye edilen tüketim tarihi geçmiş: {_date_text(best)}.'
    return f'Tavsiye edilen tüketim tarihi {_date_text(best)}.'


def _spaced(value):
    return ' '.join(ch for ch in value if ch.isalnum())


def describe_gs1(fields, today=None):
    if fields.get('gtin') and not fields.get('gtin_ok'):
        return 'Karekod okundu ama ürün kodu hatalı görünüyor. Yazıdan okutmayı dene.'
    head = 'İlaç takip karekodu.' if fields.get('its') else 'Ürün karekodu.'
    parts = [head]
    known = CATALOG.sentence(fields['gtin']) if CATALOG is not None and fields.get('gtin') else None
    if known:
        parts.append(known)
    expiry = fields.get('expiry')
    if expiry:
        parts.append(expiry_sentence(expiry, today))
    elif 'expiry_raw' in fields:
        parts.append('Son kullanma tarihi karekodda bozuk.')
    elif fields.get('ambiguous') or fields.get('open_tail'):
        parts.append('Son kullanma tarihini karekoddan güvenle ayıramadım; yazıdan okut.')
    else:
        best = fields.get('best_before')
        if best:
            parts.append(best_before_sentence(best, today))
        else:
            parts.append('Karekodda son kullanma tarihi yok.')
    lot = fields.get('lot')
    if lot and not fields.get('ambiguous'):
        parts.append(f'Parti numarası: {_spaced(lot)}.')
    return ' '.join(parts)


def describe_linear(digits, kind):
    if kind == 'isbn':
        return f'Kitap barkodu, ISBN {_grouped(digits)}.'
    known = CATALOG.sentence(digits) if CATALOG is not None else None
    if known:
        return 'Ürün barkodu. ' + known
    return f'Ürün barkodu: {_grouped(digits)}. Ürün adı barkodda yazmaz.'


def describe_emv(fields):
    if not fields.get('valid') or not fields.get('crc_ok'):
        return 'Dikkat! Ödeme karekodu bozuk ya da değiştirilmiş olabilir. Bu karekodla ödeme yapma.'
    parts = ['Ödeme karekodu.']
    if fields.get('merchant'):
        city = f', {fields["city"]}' if fields.get('city') else ''
        parts.append(f'Alıcı: {fields["merchant"]}{city}.')
    else:
        parts.append('Alıcı adı karekodda yok.')
    amount = _amount_text(fields.get('amount'), fields.get('currency'))
    parts.append(f'Tutar: {amount}.' if amount else 'Tutar karekodda yok.')
    parts.append('Ödeme yapılmadı.')
    return ' '.join(parts)


def describe(payload, today=None):
    """Turkish sentence for a GS1 / linear / TR Karekod payload, or None if it is none of them."""
    text = (payload or '').strip(_BLANKS)
    if not text:
        return None
    if looks_like_emv(text):
        return describe_emv(parse_emv(text))
    body, prefix = _strip_symbology(text)
    if prefix in LINEAR_SYMBOLOGY:
        kind = classify_linear(body)
        return describe_linear(body, kind) if kind else 'Barkod okundu ama numarası hatalı. Biraz uzaklaştırıp tekrar dene.'
    fields = parse_gs1(text, today)
    if fields is not None:
        return describe_gs1(fields, today)
    return None


CODES_DIFFER = ('Görüntüde son kullanma tarihleri farklı iki karekod var, bu yüzden tarih söylemiyorum. '
                'Kameraya tek kutu gösterip tekrar dene.')
WHICH_BOX = ('Görüntüde iki ayrı ürünün kodu var, son kullanma tarihi yalnız birinde yazıyor. Hangisine ait olduğunu bilemediğim için '
             'söylemiyorum. Kameraya tek kutu gösterip tekrar dene.')
PRINT_DIFFERS = ('Karekoddaki tarih ile kutuda okuduğum tarih farklı çıktı, bu yüzden son kullanma tarihini söylemiyorum. '
                 'Kameraya tek kutu gösterip tekrar dene.')


def _product(payload, fields):
    """The product number of a code as 14 digits, None without one: a box has the same one in its square code and its barcode."""
    digits = (fields or {}).get('gtin') or _strip_symbology((payload or '').strip(_BLANKS))[0]
    return digits.zfill(14) if len(digits) == 14 and digits.isdecimal() or classify_linear(digits) else None


def code_date(payloads, today=None):
    """The date the codes of one photo carry: ('expiry', date) for AI 17, ('best_before', date) for AI 15 (food) without
    one, ('conflict', None) when they carry different dates (two boxes in view), ('which', None) when only one of two products
    has a date, None without a clear date."""
    dates, clear, products, dated = [], [], set(), set()
    for payload in payloads or ():
        fields = parse_gs1(payload, today)
        product = _product(payload, fields)
        products.add(product)
        if not fields:
            continue
        kind = 'expiry' if 'expiry_raw' in fields or fields.get('expiry') else 'best_before'
        if fields.get(kind):
            dates.append(fields[kind])
            dated.add(product)
            if not fields.get('ambiguous') and fields.get('gtin_ok', True):
                clear.append((kind, fields[kind]))
    if not clear:
        return None
    if len(set(dates)) > 1:
        return 'conflict', None
    return ('which', None) if None not in dated and products - dated - {None} else max(clear)      # 'expiry' before 'best_before'


def code_expiry(payloads, today=None):
    """The GS1 expiry date (AI 17) of the decoded payloads; None without one or when two of them differ."""
    kind, date = code_date(payloads, today) or (None, None)
    return date if kind == 'expiry' else None


def code_best_before(payloads, today=None):
    """The best-before date (AI 15, food) of codes that carry no expiry (AI 17), else None."""
    kind, date = code_date(payloads, today) or (None, None)
    return date if kind == 'best_before' else None
