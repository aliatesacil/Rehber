"""E-posta metni: MIME başlık çözme, gövdeden düz metin, HTML'den metin, alıntı ve imza kırpma, kısa özet.

Gmail (`gmail.py`) ve IMAP (`imap_mail.py`) aynı kuralları kullanır. Amaç kulağa gidecek metin: alıntılanan eski
yazışma ("... tarihinde ... şunu yazdı:", "On ... wrote:", "-----Original Message-----", ">" satırları), "-- " imzası
ve "iPhone'umdan gönderildi" gibi satırlar kolayca ayıklanabiliyorsa atılır. İletilen (forward) bir iletide ise
asıl içerik iletilen kısım olduğu için kırpma yapılmaz. Kırpma her şeyi silerse metin olduğu gibi kalır.
"""
from __future__ import annotations

import codecs
import email
import email.errors
import email.header
import email.message
import email.policy
import email.utils
import html
import quopri
import re
from html.parser import HTMLParser

from .base import clean_text

MAX_BODY_CHARS = 20000
SNIPPET_CHARS = 200
MAX_SEND_CHARS = 20000
MAX_REFERENCES = 10

_REPLY_ONE = (
    re.compile(r'^\s*On\b.{0,300}\bwrote:\s*$', re.I | re.S),
    re.compile(r'^.{0,300}\btarihinde\b.{0,300}\byazdı:\s*$', re.I | re.S),
)
_ORIGINAL = re.compile(
    r'^\s*-{2,}\s*(original message|orijinal ileti|özgün ileti|orijinal mesaj|özgün mesaj)\s*-{2,}\s*$', re.I)
_FORWARDED = re.compile(r'^\s*-{2,}\s*(forwarded message|iletilen ileti|iletilmiş ileti|yönlendirilen ileti)', re.I)
_OUTLOOK_SEP = re.compile(r'^\s*_{10,}\s*$')
_HEADER_FROM = re.compile(r'^\s*\*?(from|kimden|gönderen)\s*:\*?\s', re.I)
_HEADER_NEXT = re.compile(r'^\s*\*?(sent|date|gönderildi|tarih|gönderilme tarihi|to|kime|subject|konu)\s*:', re.I)
_SIGNATURE = re.compile(r'^--\s?$')
_MOBILE = re.compile(
    r"^\s*(sent from my .{1,40}|get outlook for .{1,40}|iphone'umdan gönderildi|iphone'dan gönderildi|"
    r".{1,30} için outlook'u edinin|samsung .{0,30}gönderildi|android için .{0,30}gönderildi)\s*$", re.I)
_INVISIBLE_RE = re.compile('[\u00ad\u034f\u200b-\u200f\u2060-\u2064\ufeff]')  # sıfır genişlikli dolgu (bülten)
_QP_HINT = re.compile(rb'=\r?\n|=[C-Fc-f][0-9A-Fa-f]=[89ABab][0-9A-Fa-f]')


def decode_header_value(value):
    """RFC 2047 kodlu ("=?UTF-8?B?...?=") ya da kodlanmadan 8 bit gelmiş başlık → düz metin."""
    if value is None:
        return ''
    if isinstance(value, email.header.Header):  # compat32: 8 bitlik başlık "unknown-8bit" parçası olur
        pieces = []
        for chunk, charset in email.header.decode_header(value):
            if isinstance(chunk, bytes):
                chunk = charset_decode(chunk, None if charset in (None, 'unknown-8bit') else charset)
            pieces.append(chunk)
        text = ''.join(pieces)
    else:
        text = str(value)
    try:
        text = str(email.policy.default.header_factory('x-decode', text))
    except Exception:  # noqa: BLE001 - çözülemeyen başlık olduğu gibi kalır
        pass
    return re.sub(r'\s+', ' ', text).strip()


def sender_of(from_value):
    """From başlığı → (ad, adres)."""
    text = decode_header_value(from_value)
    name, addr = email.utils.parseaddr(text)
    if not addr and '@' not in text:
        name = name or text
    return name.strip().strip('"').strip(), addr.strip()


def header_date(value, tz, fallback=None):
    """Date başlığı → saat dilimli datetime (yapılandırmadaki dilime çevrilmiş)."""
    if value:
        try:
            parsed = email.utils.parsedate_to_datetime(str(value))
        except (TypeError, ValueError, IndexError):
            parsed = None
        if parsed is not None:
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=tz)
            return parsed.astimezone(tz)
    return fallback


def charset_decode(data, charset=None):
    """Baytları bildirilen karakter kümesiyle çözer; yanlış bildirilmişse UTF-8, sonra Windows-1254 (Türkçe)."""
    name = str(charset or 'utf-8').strip().strip('"\'').lower() or 'utf-8'
    try:
        codecs.lookup(name)
    except LookupError:
        name = 'utf-8'
    for candidate in (name, 'utf-8', 'cp1254'):
        try:
            return data.decode(candidate)
        except (UnicodeDecodeError, LookupError):
            continue
    return data.decode('utf-8', 'replace')


def maybe_unquote_qp(data, transfer_encoding):
    """Gmail `format=full` gövdeyi aktarım kodlamasından çözülmüş verir. Yine de yalnız ASCII olup açıkça
    quoted-printable izi taşıyan (yumuşak satır sonu ya da UTF-8 kaçış çifti) veri bir kez daha çözülür."""
    if str(transfer_encoding or '').strip().lower() != 'quoted-printable':
        return data
    if not data.isascii() or not _QP_HINT.search(data):
        return data
    return quopri.decodestring(data)


class _HtmlText(HTMLParser):
    BLOCK = {'p', 'div', 'br', 'li', 'tr', 'table', 'ul', 'ol', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'hr',
             'section', 'article', 'header', 'footer', 'pre'}
    SKIP = {'script', 'style', 'head', 'title', 'template', 'noscript'}
    QUOTE_CLASSES = ('gmail_quote', 'gmail_signature', 'moz-cite-prefix', 'moz-signature', 'yahoo_quoted',
                     'outlook_quote', 'divrplyfwdmsg')

    def __init__(self, skip_quotes=True):
        super().__init__(convert_charrefs=True)
        self.skip_quotes = skip_quotes
        self.out = []
        self.skip_tag = None
        self.skip_depth = 0

    def _skips(self, tag, attrs):
        if tag in self.SKIP:
            return True
        if not self.skip_quotes:
            return False
        if tag == 'blockquote':
            return True
        values = ' '.join(str(v or '') for k, v in attrs if k in ('class', 'id')).lower()
        return any(name in values for name in self.QUOTE_CLASSES)

    def handle_starttag(self, tag, attrs):
        if self.skip_tag:
            if tag == self.skip_tag:
                self.skip_depth += 1
            elif self.skip_tag == 'head' and tag == 'body':
                self.skip_tag, self.skip_depth = None, 0
            return
        if self._skips(tag, attrs):
            self.skip_tag, self.skip_depth = tag, 1
            return
        if tag in self.BLOCK:
            self.out.append('\n')

    def handle_startendtag(self, tag, attrs):
        if not self.skip_tag and tag in self.BLOCK:
            self.out.append('\n')

    def handle_endtag(self, tag):
        if self.skip_tag:
            if tag == self.skip_tag:
                self.skip_depth -= 1
                if self.skip_depth <= 0:
                    self.skip_tag, self.skip_depth = None, 0
            return
        if tag in self.BLOCK:
            self.out.append('\n')

    def handle_data(self, data):
        if not self.skip_tag:
            self.out.append(re.sub(r'\s+', ' ', data))


def html_to_text(markup):
    """HTML → düz metin: betik/stil atılır, blok öğeleri satır olur, alıntılar (blockquote, gmail_quote) atılır."""
    for skip_quotes in (True, False):
        parser = _HtmlText(skip_quotes=skip_quotes)
        try:
            parser.feed(str(markup or ''))
            parser.close()
        except (AssertionError, ValueError):  # bozuk HTML: elde ne varsa
            pass
        text = tidy(''.join(parser.out))
        if text:
            return text
    return ''


def tidy(text):
    text = _INVISIBLE_RE.sub('', str(text or '')).replace('\r\n', '\n').replace('\r', '\n')
    lines = [line.strip() for line in text.split('\n')]
    out, blank = [], 0
    for line in lines:
        if not line:
            blank += 1
            if blank > 1:
                continue
        else:
            blank = 0
        out.append(line)
    return '\n'.join(out).strip()


def trim_reply(text):
    """Alıntılanan eski yazışmayı, imzayı ve mobil imza satırlarını atar; hepsi gidiyorsa metni korur."""
    lines = str(text or '').replace('\r\n', '\n').replace('\r', '\n').split('\n')
    cut = len(lines)
    for i, line in enumerate(lines):
        if _FORWARDED.match(line):
            break  # iletilen ileti: asıl içerik aşağıda
        following = lines[i + 1:i + 5]
        if _ORIGINAL.match(line) or _SIGNATURE.match(line):
            cut = i
            break
        if _OUTLOOK_SEP.match(line) and following and _HEADER_FROM.match(following[0]):
            cut = i
            break
        if _HEADER_FROM.match(line) and any(_HEADER_NEXT.match(item) for item in following[:3]):
            cut = i
            break
        if line.strip() and re.search(r'\d', line):
            pair = line + ' ' + (lines[i + 1] if i + 1 < len(lines) else '')
            if any(rule.match(line) for rule in _REPLY_ONE) or any(rule.match(pair) for rule in _REPLY_ONE):
                cut = i
                break
    kept = [line for line in lines[:cut] if not line.lstrip().startswith('>') and not _MOBILE.match(line)]
    result = tidy('\n'.join(kept))
    return result if result else tidy(text)


def limit_chars(text, limit=MAX_BODY_CHARS):
    text = str(text or '')
    if len(text) <= limit:
        return text
    cut = text[:limit - 1]
    space = cut.rfind(' ')
    if space > limit * 0.8:
        cut = cut[:space]
    return cut.rstrip() + '…'


def snippet(text, limit=SNIPPET_CHARS):
    flat = re.sub(r'\s+', ' ', _INVISIBLE_RE.sub('', str(text or ''))).strip()
    return limit_chars(flat, limit)


def message_text(msg):
    """email.message.Message → okunacak metin: ek olmayan text/plain parçaları; yoksa HTML'den metin."""
    plains, htmls = [], []
    for part in msg.walk():
        if part.is_multipart():
            continue
        if part.get_content_disposition() == 'attachment' or part.get_filename():
            continue
        ctype = part.get_content_type()
        if ctype not in ('text/plain', 'text/html'):
            continue
        try:
            payload = part.get_payload(decode=True) or b''
        except (ValueError, TypeError, LookupError):
            payload = b''
        text = charset_decode(payload, part.get_content_charset())
        (plains if ctype == 'text/plain' else htmls).append(text)
    if any(item.strip() for item in plains):
        return '\n\n'.join(item for item in plains if item.strip())
    return '\n\n'.join(html_to_text(item) for item in htmls)


def readable_body(text):
    """Gövde metni → kırpılmış ve 20.000 harfle sınırlı metin."""
    return limit_chars(trim_reply(text))


def parse_bytes(raw):
    return email.message_from_bytes(raw or b'')


def html_unescape(text):
    return html.unescape(str(text or ''))


# --- Gönderilecek ileti --------------------------------------------------------------------------------
_MSGID_RE = re.compile(r'<[^<>\s]{1,250}>')


def message_ids(value):
    """Message-ID / References başlığındaki <...> kimlikleri (sırayla)."""
    return _MSGID_RE.findall(str(value or ''))


def reply_subject(original):
    original = clean_text(decode_header_value(original), 200)
    if re.match(r'^\s*(re|ynt|yanıt|cvp|aw)\s*:', original, re.I):
        return original
    return f'Re: {original}' if original else 'Re:'


def compose_message(from_addr, to_addr, subject, body, when, reply=None):
    """RFC 2822 ileti (EmailMessage). `reply`: {'message_id', 'references', 'subject'} (cevapta zincir başlıkları).

    Konu ve gövde Türkçe karakterleri korur (başlık RFC 2047, gövde UTF-8 quoted-printable: her sunucuya 7 bit)."""
    msg = email.message.EmailMessage()
    if from_addr:
        msg['From'] = from_addr
    msg['To'] = to_addr
    subject = clean_text(subject, 200)
    if reply and not subject:
        subject = reply_subject(reply.get('subject', ''))
    msg['Subject'] = subject
    msg['Date'] = email.utils.format_datetime(when)
    domain = email.utils.parseaddr(from_addr or '')[1].rpartition('@')[2] or 'rehber.invalid'
    msg['Message-ID'] = email.utils.make_msgid(domain=re.sub(r'[^A-Za-z0-9.-]', '', domain) or 'rehber.invalid')
    if reply:
        parent = message_ids(reply.get('message_id'))
        if parent:
            chain = message_ids(reply.get('references')) + parent[:1]
            msg['In-Reply-To'] = parent[0]
            msg['References'] = ' '.join(chain[-MAX_REFERENCES:])
    text = str(body or '').replace('\x00', '')[:MAX_SEND_CHARS]
    msg.set_content(text, charset='utf-8', cte='quoted-printable')
    return msg


def message_bytes(msg):
    return msg.as_bytes(policy=email.policy.SMTP)
