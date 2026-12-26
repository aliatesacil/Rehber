"""Gemma'nın yarım gördüğünü ya da anlatmak için bağlam istediği şeyi Wikipedia'da araması (USB okuma köprüsü --web;
bileklik sunucusunda REHBER_WEB=1, TELEFONSUZ_AJAN.md §4.16). 18 Aralık 2026'dan beri services/ocr'da, iki taraf ortak
kullanır (köprü bridge_tools üzerinden bu klasörü sys.path'e koyar).

Kullanıcı isteği (10 Aralık 2026): "search stuff but not with identifying info or with images, just text, and it isn't
required to use the search feature". Kurallar:

- Arama isteğe bağlı: Gemma bakış cevabındaki search_query alanını boş bırakırsa hiçbir şey gönderilmez. Köprü --web
  olmadan başlarsa alan istenmez bile (insanlı deneylerde kapalı: VERI_YONETIMI_VE_KVKK.md).
- Dışarı yalnız sorgu metni gider: en çok 8 sözcük, 80 harf. Görüntü, karenin yazısı ve yüz adları gönderilmez.
- Sorgu gönderilmez (block_reason): 3 ve daha uzun rakam dizisi (telefon, abone, kimlik, IBAN), e-posta/bağlantı,
  hitap/adres/kimlik sözcükleri ("Sayın", "Mahallesi", "Bey", "kimlik"), ilaç sözcükleri, kayıtlı yüzlerin adları.
  Kare kişisel bir belgeye benziyorsa ("Sayın", "Adı Soyadı", IBAN, reçete…), ilaç kutusuysa (doz, "tablet") ya da
  öndeki cisim bir kişiyse o karede hiç arama yapılmaz.
- Cevap: Gemma yalnız arama sonuçlarından tek bir Türkçe cümle kurar (görüntüsüz çağrı); cümle "Vikipedi'ye göre:"
  diye söylenir. Doz, fiyat, tarih, telefon ya da ilaç geçen cümle söylenmez (doğrulanmamış sayı sese çıkmaz).
- Kaynak: Wikipedia, önce Türkçe sonra İngilizce. Hesap ve anahtar gerekmez, reklam ve arama motoru sayfası yok.
"""
import json
import re
import urllib.parse
import urllib.request

import local_vlm

# scene_look's fold and person rule (scripts/hardware/scene_look.py), here so the server needs no bridge module.
_TR_FOLD = str.maketrans('çğıöşüâîûÇĞİIÖŞÜÂÎÛ', 'cgiosuaiucgiiosuaiu')
_PERSON_RE = re.compile(r'\b(kisi\w*|insan\w*|adam\w*|kadin\w*|erkek\w*|cocuk\w*|bebek\w*|kiz\b|kizlar\w*|oglan\w*|'
                        r'yasli\w*|genc\w*|person|people|man|woman|child)')


def fold(text):
    """Türkçe harfleri ASCII'ye indirip küçült (scene_look.fold ile aynı)."""
    return (text or '').translate(_TR_FOLD).lower()


def _is_person(obj):
    return bool(_PERSON_RE.search(fold((obj or '').strip(' .'))))

MAX_WORDS, MAX_CHARS = 8, 80
PREFIX = "Vikipedi'ye göre: "

_DIGIT_RUN_RE = re.compile(r'\d{3,}')
_CONTACT_RE = re.compile(r'@|https?:|www\.|\.(?:com|net|org|edu|gov|tr)\b', re.IGNORECASE)
# Folded (ASCII, lower case) words that point at a person, an address or an identity document.
PERSONAL_WORDS = frozenset('''
    sayin bay bayan hanim hanimefendi bey beyefendi sn dr av prof doc mah mahalle mahallesi sok sokak sokagi cad cadde
    caddesi apt apartman apartmani daire kat tc kimlik iban hesap abone hasta recete dogum adres adresi telefon tel gsm
    eposta email ogrenci sicil plaka
'''.split())
MEDICINE_WORDS = frozenset('''
    ilac ilaci ilaclar ilacin tablet tableti tabletler kapsul kapsulu surup surubu mg ml mcg doz dozu dozaj eczane damla
    ampul enjeksiyon igne merhem etken prospektus drug drugs medicine medication pill pills dose dosage capsule syrup
'''.split())
_PERSONAL_DOC_RE = re.compile(
    r'\b(?:sayin|adi\s*soyadi|ad\s*soyad|kimlik\s*no|t\.?\s*c\.?\s*kimlik|iban|hasta\s*(?:adi|:)|recete|'
    r'dogum\s*tarihi|fatura|abone\s*no|hesap\s*no|musteri\s*no|ogrenci\s*no|sicil|e-?posta|tel\s*:|telefon\s*:|'
    r'adres\s*:)')
_MEDICINE_FRAME_RE = re.compile(r'\b\d+(?:[.,]\d+)?\s*(?:mg|ml|mcg|µg|iu)\b|\b(?:tablet|kapsul|surup|ilac|etken madde|'
                                r'prospektus|film tablet)')
_WORD_RE = re.compile(r'[0-9a-z]+')


def _fold_words(text):
    return _WORD_RE.findall(fold(text))


class WebLookup:
    """Sorgu denetimi + arama. search(query) -> [{'title', 'extract', 'lang'}]; blocked_names() -> kayıtlı yüz adları."""

    def __init__(self, search=None, blocked_names=None):
        self.search = search or WikipediaSearch()
        self.blocked_names = blocked_names or (lambda: [])

    def block_reason(self, query, text, look):
        """Sorgu gönderilebilirse None, gönderilemezse nedeni (sayfada ve kayıtta görünür)."""
        q = ' '.join((query or '').split())
        if not q:
            return 'empty'
        if len(q) > MAX_CHARS or len(q.split()) > MAX_WORDS:
            return 'too_long'
        if _DIGIT_RUN_RE.search(q) or sum(c.isdigit() for c in q) >= 5:   # "0532 123 45 67", "12 34 56 78"
            return 'number'
        if _CONTACT_RE.search(q):
            return 'contact'
        words = set(_fold_words(q))
        if words & PERSONAL_WORDS:
            return 'personal'
        if words & MEDICINE_WORDS:
            return 'medicine'
        for name in self.blocked_names():
            if words & {w for w in _fold_words(name) if len(w) >= 3}:
                return 'enrolled_name'
        frame = fold(text or '')
        if _PERSONAL_DOC_RE.search(frame):
            return 'personal_document'
        if _MEDICINE_FRAME_RE.search(frame):
            return 'medicine_frame'
        if look and _is_person(look.get('object', '')):
            return 'person'
        return None


class WikipediaSearch:
    """Wikipedia'nın açık arama API'si: önce Türkçe, sonuç yoksa İngilizce. Yalnız sorgu metni gider."""
    LANGS = ('tr', 'en')
    FIXED_PARAMS = {'action': 'query', 'format': 'json', 'formatversion': '2', 'generator': 'search', 'gsrlimit': '3',
                    'prop': 'extracts', 'exintro': '1', 'explaintext': '1', 'exsentences': '2', 'exlimit': '3',
                    'redirects': '1'}
    MAX_RESULTS, MAX_EXTRACT = 2, 400
    USER_AGENT = 'RehberBridge/0.1 (research prototype)'   # no contact details: nothing about the user leaves

    def __init__(self, fetch=None, timeout=4.0):
        self.fetch = fetch or self._fetch
        self.timeout = timeout

    def _fetch(self, url):
        req = urllib.request.Request(url, headers={'User-Agent': self.USER_AGENT})
        with urllib.request.urlopen(req, timeout=self.timeout) as r:
            return json.loads(r.read().decode('utf-8'))

    def __call__(self, query):
        for lang in self.LANGS:
            params = {**self.FIXED_PARAMS, 'gsrsearch': query}
            data = self.fetch(f'https://{lang}.wikipedia.org/w/api.php?' + urllib.parse.urlencode(params))
            pages = sorted((data.get('query') or {}).get('pages') or [], key=lambda p: p.get('index', 99))
            found = [{'title': p['title'], 'extract': ' '.join(p['extract'].split())[:self.MAX_EXTRACT], 'lang': lang}
                     for p in pages if isinstance(p.get('title'), str) and (p.get('extract') or '').strip()]
            if found:
                return found[:self.MAX_RESULTS]
        return []


SUMMARY_SCHEMA = {
    'type': 'object',
    'properties': {'relevant': {'type': 'boolean'}, 'sentence': {'type': 'string'}},
    'required': ['relevant', 'sentence'],
}


def summary_request(model, query, seen, results):
    """Görüntüsüz Gemma çağrısı: arama sonuçlarından tek Türkçe cümle."""
    listed = '\n'.join(f'- {r["title"]} ({r["lang"]}.wikipedia): {r["extract"]}' for r in results)
    prompt = (
        "A blind person's wrist camera saw this: " + json.dumps(seen, ensure_ascii=False) + ".\n"
        "You searched Wikipedia for " + json.dumps(query, ensure_ascii=False) + " and got:\n" + listed + "\n"
        "relevant: true only if a result is clearly about the thing the camera saw.\n"
        "sentence: if relevant, ONE short Turkish sentence (at most 25 words) from these results only, that tells the "
        "person what the thing is or gives the context they were missing. No doses, prices, dates, phone numbers, "
        "health or safety advice. If not relevant, leave it empty.")
    return {'model': model, 'prompt': prompt, 'stream': False, 'keep_alive': local_vlm.KEEP_ALIVE,
            'format': SUMMARY_SCHEMA,
            'options': {'temperature': 0, 'num_predict': 120, 'num_ctx': local_vlm.env_num_ctx()}}


def question_summary(question, results):
    """(system, user text) of the server's text-only Gemma call (REHBER_WEB): one sentence that answers the user's
    general question from the search results only; built into an /api/chat request by local_vlm.build_chat."""
    listed = '\n'.join(f'- {r["title"]} ({r["lang"]}.wikipedia): {r["extract"]}' for r in results)
    system = ('You help a blind person with a general-knowledge question. Use ONLY the Wikipedia results given. '
              'relevant: true only if a result clearly answers the question. sentence: if relevant, ONE short Turkish '
              'sentence (at most 25 words) that answers it from these results only; no doses, prices, phone numbers, '
              'health or safety advice; a number only as it is written in the results. If not relevant, leave it empty.')
    user = 'Question: ' + json.dumps(question, ensure_ascii=False) + '\nResults:\n' + listed
    return system, user


def parse_summary(raw):
    """Modelin JSON cevabından (metin ya da çözülmüş sözlük) cümle; ilgisiz ya da bozuksa ''."""
    if isinstance(raw, dict):
        data = raw
    else:
        try:
            data = json.loads(raw or '')
        except ValueError:
            return ''
    if not isinstance(data, dict) or data.get('relevant') is not True or not isinstance(data.get('sentence'), str):
        return ''
    return ' '.join(data['sentence'].split())


_UNSAFE_SENTENCE_RE = re.compile(
    r'\d+(?:[.,]\d+)?\s*(?:mg|ml|mcg|gram|gr|g)\b'        # a dose
    r'|₺|\$|€|\b(?:tl|lira|liras\w*|dolar\w*|euro\w*|fiyat\w*|ucret\w*)\b'   # a price
    r'|\b\d{1,2}[./-]\d{1,2}(?:[./-]\d{2,4})?\b'          # a date
    r'|\d{3,}[\s-]?\d{2,}'                               # a phone or account number
    r'|\bila[cç]|\b(?:tablet|kapsul|surup|doz\w*|recete|eczane|etken madde)\b')


def sentence_ok(sentence):
    """Söylenebilir mi: boş değil, kısa, doz/fiyat/tarih/telefon/ilaç yok."""
    s = (sentence or '').strip()
    return bool(s) and len(s) <= 250 and not _UNSAFE_SENTENCE_RE.search(fold(s))
