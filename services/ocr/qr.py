"""Server-side QR reading for the agent's `look` turn in `qr` mode (REHBER).

`zxingcpp` is imported lazily: without it the wristband hears "Karekod okuyucu sunucuda kurulu
değil." The decoded payload is turned into one short Turkish sentence in the spirit of the
phone's `QrContent`: nothing is ever opened, links are spoken as their domain only, a Wi-Fi
code as its network name (never the password) and two-factor seeds are never read.

Besides QR it asks zxing-cpp for GS1 DataMatrix (the İTS code on every medicine box), EAN-13 /
EAN-8 / UPC-A and Code 128; `gs1.py` turns those, and TR Karekod payment QR codes, into speech.
"""
import io
from urllib.parse import unquote, urlsplit

from PIL import Image, ImageOps, UnidentifiedImageError

import gs1

MAX_TEXT_CHARS = 300
NOT_INSTALLED = 'Karekod okuyucu sunucuda kurulu değil.'
NOT_FOUND = 'Karekod bulamadım. Karekodu kameranın ortasına getirip biraz uzaklaştır.'


class QrUnavailable(Exception):
    """zxing-cpp is not installed on the server."""


def _load_sdk():
    try:
        import zxingcpp  # noqa: PLC0415 - optional dependency, imported lazily on purpose
    except ImportError:
        return None
    return zxingcpp


def status():
    return 'ok' if _load_sdk() is not None else 'sdk_missing'


def decode_jpeg_gray(jpeg):
    """Orientation-corrected grayscale image; ValueError('image') for anything but a JPEG."""
    try:
        with Image.open(io.BytesIO(jpeg)) as source:
            if source.format != 'JPEG' or source.width * source.height > 8_000_000:
                raise ValueError('image')
            source.load()
            return ImageOps.exif_transpose(source).convert('L')
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError,
            Image.DecompressionBombWarning) as error:
        raise ValueError('image') from error


FORMAT_NAMES = ('QRCode', 'DataMatrix', 'EAN13', 'EAN8', 'UPCA', 'Code128')


def _formats(sdk):
    """QR + DataMatrix + EAN/UPC + Code 128 for `read_barcodes` (QR alone if the SDK cannot combine them).

    zxing-cpp >= 3 takes a sequence (`a | b` is deprecated there); 2.x takes a flag union.
    """
    found = [getattr(sdk.BarcodeFormat, name) for name in FORMAT_NAMES if hasattr(sdk.BarcodeFormat, name)]
    if not found:
        return sdk.BarcodeFormat.QRCode
    if hasattr(sdk, 'barcode_formats_list'):  # 3.x API
        return tuple(found)
    combined = found[0]
    for fmt in found[1:]:
        try:
            combined = combined | fmt
        except TypeError:
            return sdk.BarcodeFormat.QRCode
    return combined


def _with_symbology(result, text):
    """Keep the GS1 / EAN symbology identifier with the text, so `gs1.describe` knows what it is."""
    sid = getattr(result, 'symbology_identifier', '')
    if (isinstance(sid, str) and sid in gs1.GS1_SYMBOLOGY + gs1.LINEAR_SYMBOLOGY
            and not text.startswith((']', '('))):
        return sid + text
    return text


def read_qr_codes(image):
    """Decoded payloads (possibly empty); raises QrUnavailable without zxing-cpp."""
    sdk = _load_sdk()
    if sdk is None:
        raise QrUnavailable()
    formats = _formats(sdk)  # outside the try: a wrong call must fail loudly, not read as "no code"
    try:
        results = sdk.read_barcodes(image, formats=formats)
    except Exception:  # noqa: BLE001 - a decoder error is "nothing found", never a 5xx
        return []
    texts = []
    for result in results or ():
        if getattr(result, 'valid', True) is False:
            continue
        text = getattr(result, 'text', '')
        if isinstance(text, str) and text.strip():
            texts.append(_with_symbology(result, text))
    return texts


def _field(payload, key):
    """Value of `KEY:value;` in WIFI:/MECARD: payloads, honouring backslash escapes."""
    body = payload[payload.find(':') + 1:]
    i = 0
    while i < len(body):
        name, current = None, []
        while i < len(body):
            ch = body[i]
            if ch == '\\' and i + 1 < len(body):
                current.append(body[i + 1])
                i += 2
                continue
            if ch == ':' and name is None:
                name, current = ''.join(current), []
            elif ch == ';':
                break
            else:
                current.append(ch)
            i += 1
        value = ''.join(current)
        i += 1
        if name is not None and name.strip().lower() == key.lower():
            return value
    return None


def _spaced_digits(number):
    digits = ''.join(ch for ch in number if ch.isdigit() or ch == '+')
    return ' '.join(digits[i:i + 3] for i in range(0, len(digits), 3)) if digits else number.strip()


def describe(payload):
    """One short Turkish sentence describing a decoded QR payload."""
    text = (payload or '').strip()
    if not text:
        return 'Karekod boş.'
    coded = gs1.describe(payload)
    if coded:
        return coded
    low = text.lower()
    if low.startswith('wifi:'):
        ssid = _field(text, 'S') or 'belirtilmemiş'
        auth = (_field(text, 'T') or '').lower()
        password = _field(text, 'P') or ''
        secured = bool(password) or auth not in ('', 'nopass')
        tail = 'Şifreli ağ; şifre güvenlik için okunmaz.' if secured else 'Şifresiz ağ.'
        return f'Wi-Fi karekodu. Ağ adı: {ssid}. {tail}'
    if low.startswith(('otpauth://', 'otpauth-migration://')):
        return 'İki adımlı doğrulama karekodu. Gizli anahtar okunmaz.'
    if low.startswith(('http://', 'https://', 'www.')):
        parts = urlsplit(text if '://' in text else 'http://' + text)
        host = (parts.hostname or '').lower()
        if host.startswith('www.'):
            host = host[4:]
        if not host:
            return 'Karekod metni: ' + text[:MAX_TEXT_CHARS]
        speech = f'Bağlantı: {host}.'
        if host.replace('.', '').isdigit() or ':' in host:
            speech += ' Dikkat: alan adı yerine IP adresi var.'
        if '@' in parts.netloc:
            speech += ' Dikkat: bağlantı yanıltıcı olabilir.'
        if low.startswith('http://'):
            speech += ' Güvenli olmayan bağlantı.'
        return speech + ' Bağlantı açılmadı.'
    if low.startswith('tel:'):
        return f'Telefon numarası karekodu: {_spaced_digits(unquote(text[4:]))}. Arama yapılmadı.'
    if low.startswith(('smsto:', 'sms:')):
        rest = text.split(':', 1)[1]
        number = rest.split(':', 1)[0].split('?', 1)[0]
        return f'SMS karekodu, numara: {_spaced_digits(number)}. Mesaj gönderilmedi.'
    if low.startswith('mailto:'):
        return f'E-posta adresi karekodu: {text[7:].split("?", 1)[0]}.'
    if low.startswith('geo:'):
        return 'Konum karekodu.'
    if low.startswith('begin:vcard'):
        for line in text.splitlines():
            if line.upper().startswith('FN') and ':' in line:
                return f'Kartvizit karekodu: {line.split(":", 1)[1].strip()}.'
        return 'Kartvizit karekodu.'
    if low.startswith('mecard:'):
        name = (_field(text, 'N') or '').replace(',', ' ').strip()
        return f'Kartvizit karekodu: {name}.' if name else 'Kartvizit karekodu.'
    shown = text if len(text) <= MAX_TEXT_CHARS else text[:MAX_TEXT_CHARS] + '…'
    return 'Karekod metni: ' + ' '.join(shown.split())


def _priority(payload):
    """Medicine / payment codes first: on a box the İTS DataMatrix matters more than a web link."""
    return 0 if gs1.looks_like_emv(payload) or gs1.parse_gs1(payload) is not None else 1


def speech_for_codes(codes):
    if not codes:
        return NOT_FOUND
    ordered = sorted(codes, key=_priority)
    first = describe(ordered[0])
    if len(ordered) > 1:
        return f'{len(ordered)} kod var. İlki: {first}'
    return first
