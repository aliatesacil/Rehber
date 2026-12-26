"""IMAP + SMTP e-posta bağlayıcısı (`Mail` protokolü): Gmail dışı hesaplar (Outlook, Yandex, kendi sunucusu …).

Bağlantı her işte yeniden açılır (IMAP4_SSL, 10 s zaman aşımı, sertifika doğrulanır), iş bitince kapanır: iş
parçacıkları arasında paylaşılan bağlantı yok. Uygulama şifresi yapılandırma klasöründeki `imap_password` dosyasından
(0600) okunur; IMAP ve SMTP aynı şifreyi kullanır.

- İleti kimliği gelen kutusundaki UID'dir (rakam).
- Arama: `UID SEARCH CHARSET UTF-8 …`. Türkçe arama sözü IMAP literal'i olarak gider; imaplib komut başına tek literal
  gönderebildiği için gönderen ve her arama kelimesi ayrı aranır, sonuçlar kesiştirilir.
- Okuma `BODY.PEEK` ile yapılır: okumak iletiyi "okundu" yapmaz (`mark_read` ayrıdır).
- Arşiv: `archive_folder` verilmişse oraya taşınır; ayar yoksa sunucunun özel klasörü (\\Archive, Gmail'de \\All),
  o da yoksa "Archive". `archive_folder: ""` ise taşınmaz, iletiye `$Archived` ve \\Seen bayrağı konur ve
  listede artık görünmez. Çöp: `trash_folder` ya da sunucunun \\Trash klasörü, o da yoksa "Trash".
- Taşıma MOVE ile. MOVE yoksa COPY + o UID'ye \\Deleted (ve \\Seen); UIDPLUS varsa yalnız o ileti `UID EXPUNGE`
  ile silinir. UIDPLUS da yoksa EXPUNGE hiç gönderilmez: düz EXPUNGE kutuda \\Deleted işaretli BÜTÜN iletileri kalıcı
  siler (kullanıcının başka istemcide işaretledikleri dahil). İleti kopyalanmış ve silinmek üzere işaretli kalır, liste
  onu göstermez (UNDELETED), kutuyu kullanıcının kendi e-posta programı temizler.
- Gönderme: SMTP_SSL (465) ya da STARTTLS (587). `sent_folder` verilmişse kopyası oraya eklenir.
"""
from __future__ import annotations

import base64
import contextlib
import datetime
import imaplib
import re
import smtplib
import ssl
import time
from pathlib import Path

from . import mailtext
from .base import (
    LOG,
    ConnectorError,
    MailMessage,
    MailQuery,
    clamp,
    clean_address,
    clean_text,
    now,
    read_password,
)

PASSWORD_FILE = 'imap_password'
TIMEOUT_S = 10
SNIPPET_BYTES = 16384
BODY_BYTES = 2 * 1024 * 1024
MAX_LIST = 10
MAX_SEARCH_WORDS = 4
ARCHIVED_KEYWORD = '$Archived'
DEFAULT_ARCHIVE = 'Archive'
DEFAULT_TRASH = 'Trash'
_UID_RE = re.compile(r'[1-9]\d{0,9}')
_MONTHS = {m: i for i, m in enumerate(
    ('jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'), start=1)}
_INTERNALDATE_RE = re.compile(
    rb'INTERNALDATE "\s*(\d{1,2})-([A-Za-z]{3})-(\d{4}) (\d{2}):(\d{2}):(\d{2}) ([+-])(\d{2})(\d{2})"')
_LIST_RE = re.compile(rb'^\((?P<flags>[^)]*)\)\s+(?:"(?:[^"\\]|\\.)*"|NIL)\s+(?P<name>.+)$', re.I)


def imap_utf7(name):
    """Klasör adı → IMAP'in değiştirilmiş UTF-7'si (RFC 3501 §5.1.3): "Çöp" → "&AMcA9g-p"."""
    out, pending = [], []

    def flush():
        if pending:
            encoded = base64.b64encode(''.join(pending).encode('utf-16-be')).rstrip(b'=').replace(b'/', b',')
            out.append('&' + encoded.decode('ascii') + '-')
            pending.clear()

    for char in str(name):
        if 0x20 <= ord(char) <= 0x7e:
            flush()
            out.append('&-' if char == '&' else char)
        else:
            pending.append(char)
    flush()
    return ''.join(out)


def _quote_raw(encoded):
    return '"' + str(encoded).replace('\\', '\\\\').replace('"', '\\"') + '"'


def quote_mailbox(name):
    return _quote_raw(imap_utf7(name))


def _uids(data):
    out = set()
    for item in data or []:
        if isinstance(item, bytes):
            out.update(int(word) for word in item.split() if word.isdigit())
    return out


def _list_entries(data):
    """LIST cevabı → [(küçük harfli bayraklar, kodlanmış klasör adı)]."""
    out = []
    for item in data or []:
        if isinstance(item, tuple) and len(item) >= 2:
            match = re.match(rb'^\((?P<flags>[^)]*)\)', item[0] or b'')
            if match:
                out.append((set(match.group('flags').decode('ascii', 'replace').lower().split()),
                            bytes(item[1]).decode('ascii', 'replace')))
            continue
        if not isinstance(item, bytes):
            continue
        match = _LIST_RE.match(item.strip())
        if not match:
            continue
        name = match.group('name').strip()
        if name.startswith(b'"') and name.endswith(b'"') and len(name) >= 2:
            name = re.sub(rb'\\(.)', rb'\1', name[1:-1])
        out.append((set(match.group('flags').decode('ascii', 'replace').lower().split()),
                    name.decode('ascii', 'replace')))
    return out


def _fetch_parts(data, uid):
    """UID FETCH cevabı → (literal baytlar ya da None, üst veri baytları: FLAGS, INTERNALDATE …)."""
    literal, meta, current = None, b'', False
    mine = re.compile(rb'\bUID\s+%d\b' % int(uid))
    for item in data or []:
        if isinstance(item, tuple) and len(item) >= 2:
            head = item[0] or b''
            current = bool(mine.search(head) or not re.search(rb'\bUID\s+\d+', head))
            if current and literal is None:
                literal = bytes(item[1])
                meta += b' ' + head
        elif isinstance(item, bytes) and (current or mine.search(item)):
            meta += b' ' + item
    return literal, meta


def _flags(meta):
    match = re.search(rb'FLAGS \(([^)]*)\)', meta or b'')
    return set(match.group(1).decode('ascii', 'replace').lower().split()) if match else set()


def _internaldate(meta, tz):
    match = _INTERNALDATE_RE.search(meta or b'')
    if not match:
        return None
    day, mon, year, hh, mm, ss, sign, oh, om = (part.decode('ascii') for part in match.groups())
    month = _MONTHS.get(mon.lower())
    if not month:
        return None
    offset = datetime.timedelta(hours=int(oh), minutes=int(om)) * (-1 if sign == '-' else 1)
    try:
        value = datetime.datetime(int(year), month, int(day), int(hh), int(mm), int(ss),
                                  tzinfo=datetime.timezone(offset))
    except ValueError:
        return None
    return value.astimezone(tz)


def search_word(word):
    """IMAP aramasında Türkçe İ sorunu: sunucunun büyük/küçük harf eşlemesi "İ"yi "i̇" yapar, "ilaç" "İlaç"ı bulmaz.
    Arama alt dize olduğu için baştaki i/ı/İ/I atılır ("laç"), geri kalanı en az 3 harfse."""
    word = str(word)
    if len(word) > 3 and word[0] in 'iıİI':
        return word[1:]
    return word


def _guess_smtp(host):
    return 'smtp.' + host[5:] if host.startswith('imap.') else host


class ImapMail:
    def __init__(self, config_dir, settings, tz, clock=None):
        settings = settings or {}
        self.host = clean_text(settings.get('host'), 253)
        self.user = clean_text(settings.get('user'), 254)
        if not self.host or not self.user:
            raise ConnectorError('not_configured', 'IMAP host or user missing')
        self.port = clamp(settings.get('port', 993), 1, 65535, 993)
        self.smtp_host = clean_text(settings.get('smtp_host'), 253) or _guess_smtp(self.host)
        self.smtp_port = clamp(settings.get('smtp_port', 465), 1, 65535, 465)
        self.smtp_security = 'starttls' if str(settings.get('smtp_security', '')).lower() == 'starttls' else 'ssl'
        self.smtp_user = clean_text(settings.get('smtp_user'), 254) or self.user
        self.inbox = clean_text(settings.get('inbox'), 200) or 'INBOX'
        archive = settings.get('archive_folder')
        self.archive_folder = None if archive is None else clean_text(archive, 200)  # None: kendiliğinden bul
        self.trash_folder = clean_text(settings.get('trash_folder'), 200)
        self.sent_folder = clean_text(settings.get('sent_folder'), 200)
        from_addr = clean_text(settings.get('from_addr'), 320) or (self.user if '@' in self.user else '')
        self.from_addr = clean_address(from_addr) if from_addr else ''
        self._password = read_password(Path(config_dir) / PASSWORD_FILE)
        self._tz = tz
        self._clock = clock

    def __repr__(self):
        return f'ImapMail(host={self.host!r})'

    # --- bağlantı ---
    @contextlib.contextmanager
    def _session(self, mailbox=None, readonly=True):
        context = ssl.create_default_context()
        try:
            imap = imaplib.IMAP4_SSL(self.host, self.port, ssl_context=context, timeout=TIMEOUT_S)
        except (OSError, imaplib.IMAP4.error):
            raise ConnectorError('network', 'IMAP server unreachable') from None
        try:
            try:
                imap.login(self.user, self._password.reveal())
            except imaplib.IMAP4.abort:
                raise ConnectorError('network', 'IMAP connection lost during login') from None
            except imaplib.IMAP4.error:
                raise ConnectorError('auth', 'IMAP login refused') from None
            except UnicodeEncodeError:
                raise ConnectorError('auth', 'IMAP password must be ASCII') from None
            caps = self._capabilities(imap)
            if mailbox is not None:
                typ, _data = imap.select(mailbox, readonly=readonly)
                if typ != 'OK':
                    raise ConnectorError('not_found', 'IMAP mailbox not found')
            yield imap, caps
        except ConnectorError:
            raise
        except imaplib.IMAP4.abort:
            raise ConnectorError('network', 'IMAP connection lost') from None
        except imaplib.IMAP4.error:
            raise ConnectorError('bad_request', 'IMAP command refused') from None
        except OSError:
            raise ConnectorError('network', 'IMAP connection lost') from None
        finally:
            with contextlib.suppress(Exception):
                imap.logout()

    @staticmethod
    def _capabilities(imap):
        words = {str(item).upper() for item in getattr(imap, 'capabilities', ()) or ()}
        try:
            typ, data = imap.capability()
        except imaplib.IMAP4.error:
            typ, data = 'NO', []
        if typ == 'OK':
            for item in data or []:
                if isinstance(item, bytes):
                    words.update(item.decode('ascii', 'replace').upper().split())
        return words

    @staticmethod
    def _ok(typ, what):
        if typ != 'OK':
            raise ConnectorError('bad_request', what)

    @staticmethod
    def _uid(msg_id):
        msg_id = str(msg_id or '')
        if not _UID_RE.fullmatch(msg_id):
            raise ConnectorError('bad_request', 'invalid message id')
        return msg_id

    def _fetch(self, imap, uid, spec):
        typ, data = imap.uid('FETCH', uid, spec)
        self._ok(typ, 'IMAP fetch refused')
        return _fetch_parts(data, uid)

    @staticmethod
    def _exists(imap, uid):
        typ, data = imap.uid('FETCH', uid, '(FLAGS)')
        return typ == 'OK' and any(isinstance(item, (bytes, tuple)) and item for item in data or [])

    # --- okuma ---
    def unread_count(self):
        """Gelen kutusundaki okunmamışlar, listeyle aynı ölçütle (silinmek üzere işaretliler ve bayrakla arşivlenenler
        hariç)."""
        with self._session(quote_mailbox(self.inbox)) as (imap, _caps):
            return len(self._search(imap, MailQuery(unread_only=True)))

    def _search(self, imap, query):
        base = ['UNDELETED'] + (['UNSEEN'] if query.unread_only else [])
        if self.archive_folder == '':
            base += ['UNKEYWORD', ARCHIVED_KEYWORD]
        terms = []
        sender = clean_text(query.from_text, 100)
        if sender:
            terms.append(('FROM', search_word(sender)))
        terms.extend(('TEXT', search_word(word)) for word in clean_text(query.text, 200).split()[:MAX_SEARCH_WORDS])
        if not terms:
            typ, data = imap.uid('SEARCH', *(base or ['ALL']))
            self._ok(typ, 'IMAP search refused')
            return _uids(data)
        found = None
        for key, value in terms:
            imap.literal = value.encode('utf-8')  # tek literal komutun sonunda gider: UTF-8 güvenli
            typ, data = imap.uid('SEARCH', 'CHARSET', 'UTF-8', *base, key)
            self._ok(typ, 'IMAP search refused')
            uids = _uids(data)
            found = uids if found is None else found & uids
            if not found:
                break
        return found or set()

    def list(self, query=None):
        query = query or MailQuery()
        limit = clamp(query.limit, 1, MAX_LIST, 5)
        out = []
        with self._session(quote_mailbox(self.inbox)) as (imap, _caps):
            for uid in sorted(self._search(imap, query), reverse=True)[:limit]:  # büyük UID = yeni
                literal, meta = self._fetch(imap, str(uid), f'(FLAGS INTERNALDATE BODY.PEEK[]<0.{SNIPPET_BYTES}>)')
                if literal is not None:
                    out.append(self._summary(str(uid), literal, meta))
        return out

    def _summary(self, uid, literal, meta):
        msg = mailtext.parse_bytes(literal)
        name, addr = mailtext.sender_of(msg.get('From', ''))
        fallback = _internaldate(meta, self._tz) or now(self._clock, self._tz)
        text = mailtext.trim_reply(mailtext.message_text(msg))
        return MailMessage(
            id=uid, sender_name=name, sender_addr=addr, subject=mailtext.decode_header_value(msg.get('Subject', '')),
            date=mailtext.header_date(msg.get('Date'), self._tz, fallback), snippet=mailtext.snippet(text),
            unread='\\seen' not in _flags(meta))

    def get_body(self, msg_id):
        uid = self._uid(msg_id)
        with self._session(quote_mailbox(self.inbox)) as (imap, _caps):
            literal, _meta = self._fetch(imap, uid, f'(BODY.PEEK[]<0.{BODY_BYTES}>)')
        if literal is None:
            raise ConnectorError('not_found', 'message not found')
        return mailtext.readable_body(mailtext.message_text(mailtext.parse_bytes(literal)))

    # --- gönderme ---
    def send(self, to_addr, subject, body, reply_to_id=None):
        to_addr = clean_address(to_addr)
        if not str(body or '').strip():
            raise ConnectorError('bad_request', 'empty message body')
        reply = None
        if reply_to_id:
            uid = self._uid(reply_to_id)
            with self._session(quote_mailbox(self.inbox)) as (imap, _caps):
                literal, _meta = self._fetch(imap, uid, '(BODY.PEEK[HEADER.FIELDS (MESSAGE-ID REFERENCES SUBJECT)])')
            if literal is None:
                raise ConnectorError('not_found', 'message not found')
            head = mailtext.parse_bytes(literal)
            reply = {'message_id': str(head.get('Message-ID', '')), 'references': str(head.get('References', '')),
                     'subject': str(head.get('Subject', ''))}
        msg = mailtext.compose_message(self.from_addr, to_addr, subject, body, now(self._clock, self._tz), reply)
        self._smtp_send(msg)
        if self.sent_folder:
            try:
                with self._session() as (imap, _caps):
                    imap.append(quote_mailbox(self.sent_folder), '(\\Seen)', imaplib.Time2Internaldate(time.time()),
                                mailtext.message_bytes(msg))
            except ConnectorError:
                LOG.info('gönderilen iletinin kopyası Gönderilenler klasörüne eklenemedi')
        return str(msg['Message-ID'])

    def _smtp_send(self, msg):
        context = ssl.create_default_context()
        try:
            if self.smtp_security == 'starttls':
                client = smtplib.SMTP(self.smtp_host, self.smtp_port, timeout=TIMEOUT_S)
            else:
                client = smtplib.SMTP_SSL(self.smtp_host, self.smtp_port, timeout=TIMEOUT_S, context=context)
        except (OSError, smtplib.SMTPException):
            raise ConnectorError('network', 'SMTP server unreachable') from None
        try:
            with client:
                if self.smtp_security == 'starttls':
                    client.ehlo()
                    client.starttls(context=context)
                    client.ehlo()
                client.login(self.smtp_user, self._password.reveal())
                refused = client.send_message(msg)
        except smtplib.SMTPAuthenticationError:
            raise ConnectorError('auth', 'SMTP login refused') from None
        except smtplib.SMTPNotSupportedError:
            raise ConnectorError('not_configured', 'SMTP server does not offer STARTTLS/AUTH') from None
        except smtplib.SMTPRecipientsRefused:
            raise ConnectorError('bad_request', 'recipient refused by the SMTP server') from None
        except (smtplib.SMTPSenderRefused, smtplib.SMTPDataError):
            raise ConnectorError('bad_request', 'message refused by the SMTP server') from None
        except (smtplib.SMTPException, OSError):
            raise ConnectorError('network', 'SMTP connection failed') from None
        if refused:
            raise ConnectorError('bad_request', 'recipient refused by the SMTP server')

    # --- değiştirme ---
    def _folder(self, imap, configured, specials, default):
        if configured:
            return quote_mailbox(configured)
        try:
            typ, data = imap.list('""', '*')
        except imaplib.IMAP4.error:
            typ, data = 'NO', []
        if typ == 'OK':
            entries = _list_entries(data)
            for special in specials:
                for flags, name in entries:
                    if special in flags:
                        return _quote_raw(name)
        return quote_mailbox(default)

    @staticmethod
    def _folder_error(data):
        blob = b' '.join(item for item in data or [] if isinstance(item, bytes))
        if b'TRYCREATE' in blob.upper():
            return ConnectorError('not_found', 'IMAP folder does not exist')
        return ConnectorError('bad_request', 'IMAP move refused')

    def _move(self, imap, caps, uid, target):
        if 'MOVE' in caps:
            typ, data = imap.uid('MOVE', uid, target)
            if typ != 'OK':
                raise self._folder_error(data)
            return
        typ, data = imap.uid('COPY', uid, target)
        if typ != 'OK':
            raise self._folder_error(data)
        typ, _data = imap.uid('STORE', uid, '+FLAGS', '(\\Seen \\Deleted)')  # yalnız bu UID
        self._ok(typ, 'IMAP flag refused')
        if 'UIDPLUS' in caps:
            imap.uid('EXPUNGE', uid)  # RFC 4315: yalnız bu UID kalıcı silinir
        # UIDPLUS yoksa düz EXPUNGE gönderilmez: başka \\Deleted iletileri de silerdi.

    def _modify(self, msg_id, action):
        uid = self._uid(msg_id)
        with self._session(quote_mailbox(self.inbox), readonly=False) as (imap, caps):
            if not self._exists(imap, uid):
                raise ConnectorError('not_found', 'message not found')
            action(imap, caps, uid)

    def archive(self, msg_id):
        def act(imap, caps, uid):
            if self.archive_folder == '':
                typ, _data = imap.uid('STORE', uid, '+FLAGS', f'(\\Seen {ARCHIVED_KEYWORD})')
                self._ok(typ, 'IMAP flag refused')
            else:
                self._move(imap, caps, uid, self._folder(imap, self.archive_folder, ('\\archive', '\\all'),
                                                         DEFAULT_ARCHIVE))
        self._modify(msg_id, act)

    def trash(self, msg_id):
        def act(imap, caps, uid):
            self._move(imap, caps, uid, self._folder(imap, self.trash_folder, ('\\trash',), DEFAULT_TRASH))
        self._modify(msg_id, act)

    def mark_read(self, msg_id):
        def act(imap, _caps, uid):
            typ, _data = imap.uid('STORE', uid, '+FLAGS', '(\\Seen)')
            self._ok(typ, 'IMAP flag refused')
        self._modify(msg_id, act)
