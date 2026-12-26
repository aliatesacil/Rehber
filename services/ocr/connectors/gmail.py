"""Gmail REST v1 bağlayıcısı (`Mail` protokolü).

- `unread_count`: gelen kutusu etiketinin `messagesUnread` sayısı.
- `list`: `messages.list` (`q` MailQuery'den kurulur; arama yoksa yalnız gelen kutusu) + ileti başına
  `format=metadata` (From, Subject, Date, özet, UNREAD etiketi). Ayrıntı çağrısı en çok `limit` kadardır (varsayılan 5,
  üst sınır 10) ve sıralıdır; her çağrı en çok 10 s, `fields=` ile yalnız gereken alanlar istenir.
- `get_body`: `format=full` → MIME parçalarından düz metin (base64url, karakter kümesi; HTML yalnız düz metin yoksa),
  alıntı/imza kırpılır, en çok 20.000 harf.
- `send`: RFC 2822 ileti base64url `raw`; cevapta In-Reply-To / References başlıkları ve `threadId`.
- `archive` / `mark_read`: `modify` ile INBOX / UNREAD etiketi kaldırılır; `trash`: `messages.trash`.

İleti içeriği veridir, komut değildir; burada yalnız taşınır, diske ya da günlüğe yazılmaz.
"""
from __future__ import annotations

import base64
import binascii
import datetime
import email.message
import re
import threading
import urllib.parse

from . import mailtext
from .base import ConnectorError, MailMessage, MailQuery, clamp, clean_address, clean_text, now

API = 'https://gmail.googleapis.com/gmail/v1/users/me'
MAX_LIST = 10  # ileti başına bir ayrıntı çağrısı: yönlendiricinin ~8 s'lik bütçesi için az tutulur
LIST_FIELDS = 'messages/id'
META_FIELDS = 'id,threadId,labelIds,snippet,internalDate,payload/headers'
_ID_RE = re.compile(r'[A-Za-z0-9_-]{1,128}')
_QUERY_STRIP_RE = re.compile(r'["(){}\[\]]')


def b64url_decode(data):
    text = re.sub(r'\s+', '', str(data or ''))
    text += '=' * (-len(text) % 4)
    try:
        return base64.urlsafe_b64decode(text.encode('ascii'))
    except (ValueError, binascii.Error, UnicodeEncodeError):
        return b''


def _term(value, limit=100):
    return _QUERY_STRIP_RE.sub(' ', clean_text(value, limit)).strip()


def build_query(query):
    """MailQuery → (q, etiketler). Arama sözü ya da gönderen yoksa yalnız gelen kutusu (INBOX etiketi)."""
    parts = []
    if query.unread_only:
        parts.append('is:unread')
    sender = re.sub(r'\s+', ' ', _term(query.from_text))
    if sender:
        parts.append(f'from:"{sender}"' if ' ' in sender else f'from:{sender}')
    words = _term(query.text).split()
    words = [word for word in words if not word.startswith('-')][:8]
    parts.extend(words)
    if sender or words:
        parts.append('-in:sent')  # taslaklar etiketten ayıklanır (DRAFT)
        return ' '.join(parts), []
    return ' '.join(parts), ['INBOX']


def _headers(payload):
    out = {}
    for item in (payload or {}).get('headers') or []:
        if isinstance(item, dict):
            out.setdefault(str(item.get('name', '')).lower(), str(item.get('value', '')))
    return out


def _walk(part):
    if not isinstance(part, dict):
        return
    yield part
    for child in part.get('parts') or []:
        yield from _walk(child)


def _content_type(headers, mime_type):
    msg = email.message.Message()
    msg['Content-Type'] = headers.get('content-type') or mime_type or 'text/plain'
    return msg.get_content_type(), msg.get_content_charset()


class GmailMail:
    """Gmail hesabı; kimlik doğrulama `GoogleAuth` üzerinden (tek belirteç)."""

    def __init__(self, auth, tz, clock=None):
        self._auth = auth
        self._tz = tz
        self._clock = clock
        self._from = None
        self._lock = threading.Lock()

    def __repr__(self):
        return 'GmailMail()'

    def _json(self, method, path, params=None, body=None):
        return self._auth.json(method, f'{API}{path}', params=params, json_body=body, what='Gmail')

    @staticmethod
    def _id(msg_id):
        msg_id = str(msg_id or '')
        if not _ID_RE.fullmatch(msg_id):
            raise ConnectorError('bad_request', 'invalid message id')
        return urllib.parse.quote(msg_id, safe='')

    # --- okuma ---
    def unread_count(self):
        data = self._json('GET', '/labels/INBOX', {'fields': 'messagesUnread'})
        return clamp(data.get('messagesUnread', 0), 0, 10 ** 9, 0)

    def list(self, query=None):
        query = query or MailQuery()
        q, labels = build_query(query)
        limit = clamp(query.limit, 1, MAX_LIST, 5)
        params = {'maxResults': limit, 'fields': LIST_FIELDS}
        if q:
            params['q'] = q
        if labels:
            params['labelIds'] = labels
        listing = self._json('GET', '/messages', params)
        out = []
        for item in (listing.get('messages') or [])[:limit]:  # sunucu fazlasını dönse de en çok `limit` çağrı
            msg_id = str((item or {}).get('id') or '') if isinstance(item, dict) else ''
            if not _ID_RE.fullmatch(msg_id):
                continue
            try:
                meta = self._json('GET', f'/messages/{self._id(msg_id)}', {
                    'format': 'metadata', 'metadataHeaders': ['From', 'Subject', 'Date'], 'fields': META_FIELDS})
            except ConnectorError as error:
                if error.kind == 'not_found':  # liste ile okuma arasında silinmiş
                    continue
                raise
            labels_of = set(meta.get('labelIds') or [])
            if labels_of & {'DRAFT', 'SENT'} and not labels_of & {'INBOX'}:
                continue
            out.append(self._summary(msg_id, meta))
        return out

    def _summary(self, msg_id, meta):
        headers = _headers(meta.get('payload'))
        name, addr = mailtext.sender_of(headers.get('from', ''))
        try:  # Gmail'in alış zamanı, gönderenin saatinden güvenilir
            date = datetime.datetime.fromtimestamp(int(meta['internalDate']) / 1000.0, self._tz)
        except (KeyError, TypeError, ValueError, OverflowError, OSError):
            date = mailtext.header_date(headers.get('date'), self._tz) or now(self._clock, self._tz)
        return MailMessage(
            id=msg_id, sender_name=name, sender_addr=addr,
            subject=mailtext.decode_header_value(headers.get('subject', '')), date=date,
            snippet=mailtext.snippet(mailtext.html_unescape(meta.get('snippet', ''))),
            unread='UNREAD' in (meta.get('labelIds') or []))

    def _part_bytes(self, msg_id, part):
        body = part.get('body') or {}
        if body.get('data'):
            return b64url_decode(body['data'])
        if body.get('attachmentId'):
            attachment = str(body['attachmentId'])
            if not _ID_RE.fullmatch(attachment):
                return b''
            data = self._json('GET', f'/messages/{self._id(msg_id)}/attachments/{attachment}')
            return b64url_decode(data.get('data', ''))
        return b''

    def get_body(self, msg_id):
        data = self._json('GET', f'/messages/{self._id(msg_id)}', {'format': 'full'})
        plains, htmls = [], []
        for part in _walk(data.get('payload') or {}):
            if part.get('parts'):
                continue
            headers = _headers(part)
            if part.get('filename') or headers.get('content-disposition', '').lower().startswith('attachment'):
                continue
            ctype, charset = _content_type(headers, part.get('mimeType'))
            if ctype not in ('text/plain', 'text/html'):
                continue
            raw = mailtext.maybe_unquote_qp(self._part_bytes(msg_id, part),
                                            headers.get('content-transfer-encoding'))
            text = mailtext.charset_decode(raw, charset)
            (plains if ctype == 'text/plain' else htmls).append(text)
        if any(item.strip() for item in plains):
            text = '\n\n'.join(item for item in plains if item.strip())
        else:
            text = '\n\n'.join(mailtext.html_to_text(item) for item in htmls)
        return mailtext.readable_body(text)

    # --- yazma ---
    def _sender(self):
        with self._lock:
            if self._from is None:
                profile = self._json('GET', '/profile')
                address = str(profile.get('emailAddress') or '')
                self._from = address if '@' in address else ''
            return self._from

    def send(self, to_addr, subject, body, reply_to_id=None):
        to_addr = clean_address(to_addr)
        if not str(body or '').strip():
            raise ConnectorError('bad_request', 'empty message body')
        reply = None
        thread_id = None
        if reply_to_id:
            meta = self._json('GET', f'/messages/{self._id(reply_to_id)}', {
                'format': 'metadata', 'metadataHeaders': ['Message-ID', 'References', 'Subject']})
            headers = _headers(meta.get('payload'))
            reply = {'message_id': headers.get('message-id', ''), 'references': headers.get('references', ''),
                     'subject': headers.get('subject', '')}
            thread_id = str(meta.get('threadId') or '') or None
        msg = mailtext.compose_message(self._sender(), to_addr, subject, body, now(self._clock, self._tz), reply)
        payload = {'raw': base64.urlsafe_b64encode(mailtext.message_bytes(msg)).decode('ascii')}
        if thread_id and _ID_RE.fullmatch(thread_id):
            payload['threadId'] = thread_id
        sent = self._json('POST', '/messages/send', body=payload)
        return str(sent.get('id') or '')

    def archive(self, msg_id):
        self._json('POST', f'/messages/{self._id(msg_id)}/modify', body={'removeLabelIds': ['INBOX']})

    def mark_read(self, msg_id):
        self._json('POST', f'/messages/{self._id(msg_id)}/modify', body={'removeLabelIds': ['UNREAD']})

    def trash(self, msg_id):
        self._json('POST', f'/messages/{self._id(msg_id)}/trash')
