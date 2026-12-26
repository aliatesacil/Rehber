"""Google Kişiler (People API) bağlayıcısı (`Contacts` protokolü): `people:searchContacts`.

Google'ın belgesine göre arama önbelleği ilk kullanımdan önce boş sorguyla "ısıtılmalıdır"; ısıtmadan hemen sonra
sonuç bir süre boş gelebilir. Bu yüzden ilk aramadan önce bir kez boş sorgu gönderilir; ilk arama boş dönerse kısa bir
beklemeden sonra bir kez yeniden denenir. Yine boşsa boş liste döner (hata değil). Sonraki aramalar doğrudandır.
"""
from __future__ import annotations

import threading
import time

from .base import ConnectorError, Contact, clamp, clean_text

API = 'https://people.googleapis.com/v1/people:searchContacts'
READ_MASK = 'names,emailAddresses,phoneNumbers'
MAX_RESULTS = 30
WARM_WAIT_S = 1.0


def _contact(person):
    names = [n for n in person.get('names') or [] if isinstance(n, dict)]
    name = ''
    for item in names:
        name = clean_text(item.get('displayName') or ' '.join(
            str(item.get(k) or '') for k in ('givenName', 'familyName')), 120)
        if name:
            break
    emails, phones = [], []
    for item in person.get('emailAddresses') or []:
        value = clean_text((item or {}).get('value'), 254)
        if value and value not in emails:
            emails.append(value)
    for item in person.get('phoneNumbers') or []:
        value = clean_text((item or {}).get('canonicalForm') or (item or {}).get('value'), 40)
        if value and value not in phones:
            phones.append(value)
    return Contact(name=name, emails=emails, phones=phones)


class GoogleContacts:
    def __init__(self, auth, sleep=time.sleep, warm_wait_s=WARM_WAIT_S):
        self._auth = auth
        self._sleep = sleep
        self._warm_wait_s = warm_wait_s
        self._warmed = False
        self._lock = threading.Lock()

    def __repr__(self):
        return 'GoogleContacts()'

    def _search(self, query, limit):
        return self._auth.json('GET', API, params={'query': query, 'readMask': READ_MASK, 'pageSize': limit},
                               what='Contacts')

    def find(self, name, limit=5):
        query = clean_text(name, 100)
        if not query:
            raise ConnectorError('bad_request', 'empty contact name')
        limit = clamp(limit, 1, MAX_RESULTS, 5)
        first = False
        with self._lock:
            if not self._warmed:
                self._search('', limit)  # ısıtma: Google belgesi ilk aramadan önce ister
                self._warmed = first = True
        data = self._search(query, limit)
        if not data.get('results') and first:
            self._sleep(self._warm_wait_s)
            data = self._search(query, limit)
        out = []
        for item in data.get('results') or []:
            person = (item or {}).get('person')
            if isinstance(person, dict):
                contact = _contact(person)
                if contact.name or contact.emails or contact.phones:
                    out.append(contact)
        return out[:limit]
