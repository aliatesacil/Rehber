"""Çevrimdışı bilgi tablosu: yerel Gemma'nın (E4B) emin biçimde yanıldığı, zamana bağlı olmayan ya da resmî bilgiler.

20 Aralık 2026. Gemma "Dünya Braille Günü 4 Eylül", "IBAN otuz iki karakter", "Türkçede yedi sessiz harf" gibi yanlışları
emin bir sesle söylüyor; kullanıcı görmediği için denetleyemez. `lookup(söz)` yalnız doğrudan o bilgiyi soran bir soruda
en çok iki `Fact` döndürür; agent.py bunları soruya özel, kendini açıklayan bir `<bilgi>` bloğu olarak verir (sistem
istemine dokunulmaz) ve cevabı `agrees` ile denetler: cevap bilginin anahtar sayısını ya da adını taşımıyorsa, ya da model
cevap vermezse, bilginin kendi cümlesi söylenir.

Tabloya ne girer (kapsam ölçüt vakalarından değil, konudan seçildi): erişilebilirlik günleri ve resmî günler, resmî telefon
numaraları, birim tanımları ve dönüşümleri, dil bilgisi sayıları, Türkiye'nin temel bilgileri, 81 il plakası, görme
engellilerin günlük hayatındaki standartlar (sarı kabartma yüzey, beyaz baston, Braille), temel ölçüler ve oyun sayıları.
Ne girmez: nüfus, fiyat, kur, kişi, rekor, kanun ayrıntısı, kuralı tartışılan oyun sayıları (badminton) gibi değişen ya da
tartışmalı bilgiler; ilaç ve doz (mg, ml,
damla, ölçek birimleri burada hiç yoktur: ilaç miktarı için hiçbir dönüşüm yapılmaz).

Saf fonksiyonlar, bağımlılık yok, ağ yok. Sözcükler scene.tr_fold ile katlanmış ASCII sözcüklerdir.
"""
import dataclasses
import re
from decimal import Decimal, InvalidOperation

from scene import _tr_words_to_number, tr_fold
from tr_speech import number_words


@dataclasses.dataclass(frozen=True)
class Fact:
    topic: str           # tests and the report: 'gun:braille', 'telefon:114', 'plaka:35' ...
    text: str            # one or two spoken Turkish sentences, true on their own
    keys: tuple = ()     # what a right answer has: each item is a number (int / Decimal) or a tuple of folded words
    sure: bool = True    # the question asks for this and nothing else; False: only offered to the model, never said for it


def fold(text):
    """Folded words; a decimal or thousands mark inside a number stays ("1,5 kilo" -> "1,5 kilo")."""
    return ' '.join(re.sub(r'(?<!\d)[.,]|[.,](?!\d)|[^a-z0-9.,]+', ' ', tr_fold(str(text or ''))).split())


# --- The shape of a question ------------------------------------------------------------------------------------
_WH = (r'(?:\bne(?:dir|ydi|ymis)?\b|\bne\s+(?:zaman|kadar|anlam\w*)\w*|\bkac\w*|\bhangi\w*|\bkim\w*|\bnere\w*|\bnasil\b|'
       r'\bneyi?n?\w*\b|\bm[iu](?:dir|ydi|ymis|yim|yiz|s[iu]n\w*)?\b|\bsoyle\w*|\bhatirla(?:t|mi)\w*|\bogren\w*)')
_QUESTION_RE = re.compile(_WH)
# The camera's questions ("bu kutunun üzerindeki numara kaç?") are never the table's.
_READING_RE = re.compile(r'\b(?:bu|su)\s+(?:kutu|etiket|paket|sise|tabela|kagit|fatura|fis|kart|ekran|yazi|arac|araba|ilac|'
                         r'plaka|numara|para|urun|kap|poset|zarf|mektup)\w*|\belimde\w*|\bonumde\w*|\buzerinde(?:ki)?\b|'
                         r'\bokudug\w*|\bson\s+oku\w*|\bkamera\w*')
_WHEN = (r'(?:\bne\s+zaman\w*|\bhangi\s+(?:gun|tarih|ay|hafta|mevsim)\w*|\bkac(?:i|inda|inci|incinda)\w*|\bkutlan\w*|'
         r'\btarihi\s+(?:ne|kac)\w*|\bm[iu](?:dir|ydi|ymis)?\b|\bgunu\s+ne\b|\bne\s+gunu\b)')
_MONTH_RE = r'(?:ocak|ocag|subat|mart|nisan|mayis|haziran|temmuz|agustos|eylul|ekim|kasim|aralik|aralig)\w*'
# What else a day question may say; any other word makes it a question about something else ("Yılbaşı tatilinden ne zaman
# dönüyorsun?", "Anneler Günü için çiçek aldın mı?").
_DAY_FILL_RE = re.compile(r'(?:her|yil\w*|bu|dunya|acaba|peki|rehber|kutlan\w*|kutlu\w*|olarak|tarih\w*|gun\w*|hangi|ne|zaman\w*|kac\w*|'
                          r'basl\w*|bit\w*|ol[aud]\w*|gel\w*|denk|m[iu]\w*|degil|dogru|neydi|soyle\w*|bil\w*|hatirl\w*|ama|bana|bir|hafta\w*|'
                          r'ay\w*|mevsim\w*|ve|[dt][ae]|n?[iu]n?|\d+|on|iki|uc|dort|bes|alti|yedi|sekiz|dokuz|yirmi|otuz|' + _MONTH_RE + r')')


def _rx(pattern):
    return re.compile(pattern)


# --- Does the question ask for this and nothing else? ----------------------------------------------------------------
# 20 Dec 2026, own probes: a pattern alone also took "Mecliste kaç milletvekili CHP'li?" (600), "Basketbol maçını kaç kişi
# izledi?" (5), "Yılda kaç gün iznim var?" (365), and the sentence of the table then stood in for the right answer. Every
# word of the question must be one of the fact's own words, a word that only shapes a question, or an ending; one word more
# and the fact is only offered (sure=False).
_SHAPE_RE = re.compile(
    r'(?:ne(?:dir|ydi|ymis|yi|yin)?|zaman\w*|kac(?:a|ar|i|in|inci\w*|inda|incinda|ta|tan|ti|tir|la)?|hangi\w*|kim\w*|nere(?:si|nin)\w*|nasil\w*|neden|niye|nicin|m[iu]\w{0,6}|'
    r'acaba|peki|ya|ama|hani|yani|ki|ve|ile|icin|diye|gibi|kadar|bir|biri|bu|o|onun|bunun|sey|tam|tane|toplam\w*|en|az|cok|daha|'
    r'her\w*|hep|butun|tum|normal\w*|genel\w*|aslinda|yaklasik|olarak|ayni|rehber|lutfen|bana|bize|bakalim|simdi|artik|eskiden|'
    r'var\w{0,5}|yok\w{0,4}|ol(?:ur|uyor|an|mak|mali|mustu|du|dugu|acak|masi|us)\w{0,6}|almak|oluyor\w*|bulun\w*|gerek\w*|lazim|eder|ediyor|'
    r'yapar|yapiyor|yapil\w*|yap[ia]s\w*|demek\w*|denir|deniyor|anlam\w*|gelir|geliyor|geliyordu|say\w{1,6}|sayil\w*|degil|dogru|yanlis|oyle|evet|hayir|'
    r'(?:soyle|bil|hatirla|hatirlat|ogren|ogret|merak|sordu|soruyor|unut|anlat)\w*|tarih\w*|yil\w{0,5}|gun\w{0,5}|ay\w{0,3}|'
    r'kisi\w{0,4}|insan\w{0,4}|dunya\w{0,3}|turk\w*|ulke\w*|bizim|rakam\w*|numara(?!m)\w*|'
    r'[a-z]|ni|nu|in|un|nin|nun|si|yi|yu|li|lu|[dt][ae]n?|y[ae]|n[ae]|l[ae]r\w{0,4}|ndaki|[dt]aki|[dt]eki|yla|yle|la|le|[dt][iu]r)')
_OWN_END_RE = re.compile(r'(?:l[ae]r)?[iu]?m(?:[iu]z)?(?:[iu]n?|[ae]|[dt][ae]n?)?')   # "ehliyet|im", "pil|imiz"; not "ülkemizde"
_OURS_RE = re.compile(r'(?:alfabe|ulke|dil|bolge|meclis|bayrak|mars)\w{0,2}m[iu]z\w*')


# Words that belong to a whole subject and stand in no pattern ("her takımda kaç oyuncu olur", "sesin yayılma hızı").
_SUBJECT_WORDS = {
    'oyun': ('takim', 'saha', 'oyun', 'oyna', 'mac', 'sure', 'kural', 'takin', 'spor'), 'olcu': ('yayil', 'ilerle', 'ceker', 'cekiyor', 'surer', 'yetiskin', 'gider', 'gidiyor',
                                              'olcer', 'olcul'),
    'din': ('kerim', 'ramazan', 'yemek', 'yemeg', 'okunu', 'kilin', 'musluman'), 'tr': ('alin', 'cografi', 'secmen', 'ulke', 'basla', 'yazmis', 'yazan'),
    'erisim': ('gorme', 'engelli', 'kaldirim', 'cizgi', 'nokta'), 'dil': ('alfabe', 'harf', 'turkce'),
}


def _words_of(pattern, sentence, family=''):
    """(stems, words): the literal words of a pattern (each takes any ending) and the words of the spoken sentence."""
    bare = re.sub(r'\\[a-zA-Z]', ' ', re.sub(r'\(\?!.*?\)(?=\(|$)', ' ', pattern))
    words = fold(sentence).split()
    asks = frozenset(re.findall(r'[a-z]{3,}', re.sub(r'\\[a-zA-Z]', ' ', _WH + _WHEN)))
    return ((frozenset(re.findall(r'[a-z]{3,}', bare)) - asks) | frozenset(_SUBJECT_WORDS.get(family, ())),
            frozenset(w for w in words if len(w) > 2 or w.isdigit()) | frozenset(re.findall(r'\b(?:oy|aa|ay)\b', bare)) | (frozenset(('an',)) if 'kur' in words else frozenset()))


def _leftover(folded, stems, words, numbers=False, names=frozenset()):
    """The words of a question that are none of the fact's own. `names`: what a claim may put in the fact's place."""
    out = []
    for w in folded.split():
        if _SHAPE_RE.fullmatch(w) or w in names or (numbers and re.fullmatch(NUMBER_PATTERN, w)):
            continue
        stem = max([x for x in stems if w.startswith(x) and (len(x) > 3 or len(w) - len(x) <= 5)] +
                   [x[:max(4, len(x) - 3)] for x in words if len(x) >= 4 and w.startswith(x[:max(4, len(x) - 3)])] +
                   [x for x in words if x == w], key=len, default='')
        if stem and (stem == w or _OURS_RE.fullmatch(w) or not _OWN_END_RE.fullmatch(w[len(stem):])):
            continue
        out.append(w)
    return out


# --- Days --------------------------------------------------------------------------------------------------------
MONTHS = ('Ocak', 'Şubat', 'Mart', 'Nisan', 'Mayıs', 'Haziran', 'Temmuz', 'Ağustos', 'Eylül', 'Ekim', 'Kasım', 'Aralık')
# (topic, folded name pattern, spoken name, day, month, extra sentence)
_DAYS = (
    ('braille', r'\bbra[iy]?l+e?\w*\s+gun\w*|\bbreyl\w*\s+gun\w*', 'Dünya Braille Günü', 4, 1, "Louis Braille'in doğum günüdür."),
    ('beyaz_baston', r'\bbeyaz\s+baston\w*\s+(?:\w+\s+){0,2}gun\w*', 'Dünya Beyaz Baston Günü', 15, 10, ''),
    ('engelliler', r'\bengelli\w*\s+gun\w*', 'Dünya Engelliler Günü', 3, 12, ''),
    ('isaret_dilleri', r'\bisaret\s+dil\w*\s+gun\w*', 'Uluslararası İşaret Dilleri Günü', 23, 9, ''),
    ('isitme', r'\b(?:dunya\s+)?(?:kulak\s+ve\s+)?isitme\s+gun\w*', 'Dünya İşitme Günü', 3, 3, ''),
    ('otizm', r'\botizm\w*\s+(?:\w+\s+)?gun\w*', 'Dünya Otizm Farkındalık Günü', 2, 4, ''),
    ('down', r'\bdown\s+sendrom\w*\s+(?:\w+\s+)?gun\w*', 'Dünya Down Sendromu Günü', 21, 3, ''),
    ('saglik', r'\bdunya\s+saglik\s+gun\w*', 'Dünya Sağlık Günü', 7, 4, ''),
    ('diyabet', r'\b(?:diyabet|seker\s+hastalig\w*)\s+gun\w*', 'Dünya Diyabet Günü', 14, 11, ''),
    ('alzheimer', r'\balzha?eimer\w*\s+gun\w*|\balzaymir\w*\s+gun\w*', 'Dünya Alzheimer Günü', 21, 9, ''),
    ('yilbasi', r'\byilbasi\w*', 'Yılbaşı', 1, 1, ''),
    ('kadinlar', r'\bkadinlar\s+gun\w*', 'Dünya Kadınlar Günü', 8, 3, ''),
    ('tip_bayrami', r'\btip\s+bayram\w*', 'Tıp Bayramı', 14, 3, ''),
    ('canakkale', r'\bcanakkale\s+zafer\w*|\bsehitleri\s+anma\s+gun\w*', 'Çanakkale Zaferi ve Şehitleri Anma Günü', 18, 3, ''),
    ('ulusal_egemenlik', r'\b(?:ulusal\s+egemenlik|egemenlik\s+ve\s+cocuk|cocuk\s+bayram)\w*',
     'Ulusal Egemenlik ve Çocuk Bayramı', 23, 4, ''),
    ('isci', r'\b(?:isci|iscinin|emek)\w*\s+(?:ve\s+dayanisma\s+)?(?:gun|bayram)\w*', 'Emek ve Dayanışma Günü', 1, 5, ''),
    ('genclik', r'\bgenclik\s+(?:ve\s+spor\s+)?bayram\w*', "Atatürk'ü Anma, Gençlik ve Spor Bayramı", 19, 5, ''),
    ('cevre', r'\bcevre\s+gun\w*', 'Dünya Çevre Günü', 5, 6, ''),
    ('demokrasi', r'\bdemokrasi\s+ve\s+milli\s+birlik\w*', 'Demokrasi ve Millî Birlik Günü', 15, 7, ''),
    ('zafer', r'(?<!canakkale )\bzafer\s+bayram\w*', 'Zafer Bayramı', 30, 8, ''),
    ('hayvanlar', r'\bhayvan\w*\s+(?:koruma\s+)?gun\w*', 'Hayvanları Koruma Günü', 4, 10, ''),
    ('cumhuriyet', r'\bcumhuriyet\s+bayram\w*', 'Cumhuriyet Bayramı', 29, 10, ''),
    ('ataturk_anma', r'\bataturk\w*\s+(?:anma\s+gun|olum\s+yil\s*donum|ne\s+zaman\s+(?:oldu|vefat))\w*',
     "Atatürk'ün ölüm yıl dönümü", 10, 11, "Atatürk 10 Kasım 1938'de öldü."),
    ('cocuk_haklari', r'\bcocuk\s+haklar\w*\s+gun\w*', 'Dünya Çocuk Hakları Günü', 20, 11, ''),
    ('ogretmenler', r'\bogretmenler\s+gun\w*', 'Öğretmenler Günü', 24, 11, ''),
)
# Weeks and "the second Sunday" days: no single date, so they are said as the rule.
_DAY_RULES = (
    ('engelliler_haftasi', r'\bengelli\w*\s+haftas\w*', 'Engelliler Haftası her yıl 10 Mayıs ile 16 Mayıs arasındadır.', (10, 16)),
    ('korler_haftasi', r'\b(?:korler|gorme\s+engelli\w*|beyaz\s+baston\w*)\s+(?:\w+\s+)?haftas\w*',
     'Beyaz Baston Görme Engelliler Haftası her yıl 7 Ocak ile 14 Ocak arasındadır.', (7, 14)),
    ('gorme_gunu', r'\bdunya\s+gorme\s+gun\w*', 'Dünya Görme Günü, ekim ayının ikinci perşembesidir.', (('ikinci', '2'), ('ekim',))),
    ('erisilebilirlik', r'\berisilebilirlik\w*\s+(?:\w+\s+)?gun\w*',
     'Dünya Erişilebilirlik Farkındalık Günü, mayıs ayının üçüncü perşembesidir.', (('ucuncu', '3'), ('mayis',))),
    ('rehber_kopek', r'\brehber\s+kope[kg]\w*\s+gun\w*', 'Uluslararası Rehber Köpek Günü, nisan ayının son çarşambasıdır.',
     (('son',), ('nisan',))),
    ('anneler', r'\banneler\s+gun\w*', 'Anneler Günü, mayıs ayının ikinci pazarıdır.', (('ikinci', '2'), ('mayis',))),
    ('babalar', r'\bbabalar\s+gun\w*', 'Babalar Günü, haziran ayının üçüncü pazarıdır.', (('ucuncu', '3'), ('haziran',))),
)


def named_day(text):
    """(day, month, name) of the fixed day a question names ("yılbaşına kaç gün var"), for agent.time_facts; or None."""
    folded = fold(text)
    for _topic, pattern, name, day, month, _extra in _DAYS:
        if re.search(pattern, folded):
            return day, month, name
    return None


def _day_facts(folded):
    if not re.search(_WHEN, folded) or re.search(r'\bkac\s+(?:gun|hafta|ay|saat)\w*\s+(?:\w+\s+)?(?:var|kal|sonra|gec)\w*|'
                                                 r'\bhangi\s+gune\b|\bgunlerden\b|\bne\s+kadar\s+(?:\w+\s+)?(?:var|kal)\w*', folded):
        return []   # "Yılbaşına kaç gün kaldı?": counted by agent.time_facts, the date alone is no answer
    def named(pattern):
        m = re.search(pattern, folded)
        rest = (folded[:m.start()] + ' ' + folded[m.end():]).split() if m else ['-']
        return all(_DAY_FILL_RE.fullmatch(word) for word in rest)

    for topic, pattern, text, keys in _DAY_RULES:   # "Engelliler Haftası" before "Engelliler Günü"
        if named(pattern):
            return [Fact('gun:' + topic, text, keys)]
    for topic, pattern, name, day, month, extra in _DAYS:
        if named(pattern):
            month_tr = MONTHS[month - 1]
            return [Fact('gun:' + topic, f'{name} her yıl {day} {month_tr}\'{_LOC[month_tr]}.' + (f' {extra}' if extra else ''),
                         (day, (tr_fold(month_tr)[:4],)))]
    return []


_LOC = {'Ocak': 'tır', 'Şubat': 'tır', 'Mart': 'tır', 'Nisan': 'dır', 'Mayıs': 'tır', 'Haziran': 'dır', 'Temmuz': 'dur',
        'Ağustos': 'tur', 'Eylül': 'dür', 'Ekim': 'dir', 'Kasım': 'dır', 'Aralık': 'tır'}

# --- Official phone numbers --------------------------------------------------------------------------------------
_PHONES = (
    ('114', r'\bzehir\w*', "Ulusal Zehir Danışma Merkezi'nin numarası 114'tür. Hayati tehlike varsa 112 aranır."),
    ('182', r'\b(?:mhrs|hastane\w*\s+randevu|muayene\s+randevu|doktor\s+randevu|randevu\s+(?:hat|sistem))\w*',
     "Devlet hastanesi randevusu için MHRS hattının numarası 182'dir."),
    ('184', r'\bsabim\w*|\bsaglik\s+bakanlig\w*', "Sağlık Bakanlığı iletişim merkezi SABİM'in numarası 184'tür."),
    ('183', r'\b(?:alo\s+)?sosyal\s+destek\s+hat\w*|\baile\s+ve\s+sosyal\s+hizmet\w*|\baile\s+ici\s+siddet\w*',
     "Alo Sosyal Destek Hattı'nın numarası 183'tür; aile içi şiddet, engelli ve yaşlı hizmetleri için aranır."),
    ('186', r'\belektri[kg]\w*\s+(?:ariza|kesinti)\w*', "Elektrik arıza hattının numarası 186'dır."),
    ('187', r'\bdogal\s*gaz\w*\s+(?:\w+\s+)?(?:ariza|acil|kaca|hat)\w*|\bgaz\s+kaca\w*\s+(?:\w+\s+)?(?:numara|hat)\w*',
     "Doğal gaz acil hattının numarası 187'dir. Gaz kokusu varsa önce dışarı çıkılır, telefon dışarıdan açılır."),
    ('185', r'\bsu\s+ariza\w*', "Su arıza hattının numarası 185'tir."),
    ('153', r'\b(?:belediye|zabita|beyaz\s+masa)\w*', "Belediye çözüm merkezi ve zabıta hattının numarası 153'tür."),
    ('150', r'\bcimer\w*|\bcumhurbaskanligi\s+iletisim\w*', "Cumhurbaşkanlığı İletişim Merkezi CİMER'in numarası 150'dir."),
    ('160', r'\be\s*devlet\w*\s+(?:\w+\s+)?(?:hat|numara|merkez|cagri|telefon)\w*', "e-Devlet çağrı merkezinin numarası 160'tır."),
    ('170', r'\bcalisma\s+(?:ve\s+sosyal\s+guvenlik|bakanlig)\w*|\bsgk\w*|\balo\s+170\b',
     "Çalışma ve Sosyal Güvenlik iletişim merkezinin numarası 170'tir."),
    ('171', r'\bsigara\w*\s+birak\w*', "Sigara bırakma danışma hattının numarası 171'dir."),
    ('191', r'\b(?:uyusturucu|madde\s+bagimli)\w*', "Uyuşturucuyla mücadele danışma hattının numarası 191'dir."),
    ('189', r'\bvergi\s+(?:iletisim|danisma|hat)\w*', "Vergi iletişim merkezinin numarası 189'dur."),
)
_EMERGENCY_RE = _rx(r'\b(?:ambulans|itfaiye|polis|jandarma|acil\s+(?:cagri|servis|durum|yardim)|sahil\s+guvenlik|afad|'
                    r'orman\s+yangin)\w*|\b112\w*|\byuz\s+on\s+iki\w*')
_EMERGENCY = Fact('telefon:112', "Ambulans, itfaiye, polis ve jandarma için tek acil çağrı numarası 112'dir.", (112,))
# The number itself is asked, not "Ambulans kaç dakikada gelir?"
_NUMBER_ASKED_RE = _rx(r'\bnumara(?!m)\w*|\bhatti?(?:nin|ni)?\b|\bkac(?:i|tir|tan|a)?\s+(?:ara|ari|cevir|tusla)\w*|\bnere\w*\s+ara\w*|'
                       r'\btelefon(?:u|unu|unun)?\b|\bkac(?:ti|tir)?$')
_PHONE_WORDS = frozenset(('numara', 'telefon', 'hat', 'ara', 'cevir', 'merkez', 'danisma', 'bildir', 'ihbar', 'sikayet', 'tuslan'))
_PHONE_ASK_RE = _rx(r'\bnumara\w*|\bhat(?:ti|tinin|tini)?\b|\bkac(?:i|ti|tir|tan)?\b|\bnere\w*\s+ara\w*|\btelefon\w*')


def _phone_facts(folded):
    if not (_PHONE_ASK_RE.search(folded) or re.search(r'\b112\b.*\bm[iu]\b', folded)) or re.search(r'\bkac\s+(?:lira|para|gun|saat|kisi|yil|tane|dakika)\b', folded):
        return []
    for number, pattern, text in _PHONES:
        if re.search(pattern, folded):
            stems = frozenset(re.findall(r'[a-z]{3,}', re.sub(r'\\[a-zA-Z]', ' ', pattern)))
            sure = bool(_NUMBER_ASKED_RE.search(folded)) and not re.search(r'\bnumaram\w*|\btelefonum\w*', folded) or \
                not _leftover(folded, stems | _PHONE_WORDS, frozenset())
            return [Fact('telefon:' + number, text, (int(number),), sure)]
    if _EMERGENCY_RE.search(folded) and re.search(r'\bnumara\w*|\bkac(?:i|ti|tir|tan)?\b|\bm[iu]\b', folded):
        sure = bool(_NUMBER_ASKED_RE.search(folded)) or re.search(r'\b112\b|\byuz\s+on\s+iki\b', folded) is not None
        return [dataclasses.replace(_EMERGENCY, sure=sure)]
    return []


def emergency_number(text):
    """The 112 fact when the words ask for the number itself ("Ambulansın numarası kaç?", "Ambulans için 112 aranır,
    değil mi?"), not for a call; else None."""
    folded = fold(text)
    if _EMERGENCY_RE.search(folded) and re.search(r'\bnumara\w*\s+(?:ne\w*|kac\w*)|\bkac(?:i|tir|tan|a)?\s+(?:ara|ari|cevir)\w*|\bkac(?:ti|tir)?$|'
                                                  r'\bdegil\s+mi\w*|\bdogru\s+mu\w*|\bhangi\s+numara\w*', folded):
        return _EMERGENCY
    return None


# --- Units ------------------------------------------------------------------------------------------------------
# family -> {unit: (spoken name, size in the family's smallest unit, folded pattern)}. No mg, ml, drops or spoons: a
# medicine amount is never converted or multiplied.
_UNITS = {
    'uzunluk': {
        'km': ('kilometre', Decimal(1000000), r'(?:km|kilometre)'), 'm': ('metre', Decimal(1000), r'(?:m|metre)'),
        'cm': ('santimetre', Decimal(10), r'(?:cm|santim(?:etre)?)'), 'mm': ('milimetre', Decimal(1), r'(?:mm|milim(?:etre)?)'),
        'inc': ('inç', Decimal('25.4'), r'(?:inc|inch)'), 'mil': ('mil', Decimal(1609344), r'(?:mil)'),
    },
    'agirlik': {
        'ton': ('ton', Decimal(1000000), r'(?:ton)'), 'kg': ('kilogram', Decimal(1000), r'(?:kg|kilo(?:gram)?)'),
        'g': ('gram', Decimal(1), r'(?:gr|gram)'),
    },
    'sure': {
        'hafta': ('hafta', Decimal(604800), r'(?:hafta)'), 'gun': ('gün', Decimal(86400), r'(?:gun)'),
        'saat': ('saat', Decimal(3600), r'(?:saat)'), 'dakika': ('dakika', Decimal(60), r'(?:dakika|dk)'),
        'saniye': ('saniye', Decimal(1), r'(?:saniye|sn)'),
    },
    'para': {'lira': ('lira', Decimal(100), r'(?:(?:turk\s+)?lira|tl)'), 'kurus': ('kuruş', Decimal(1), r'(?:kurus)')},
    'alan': {
        'hektar': ('hektar', Decimal(10000), r'(?:hektar)'), 'donum': ('dönüm', Decimal(1000), r'(?:donum|dekar)'),
        'm2': ('metrekare', Decimal(1), r'(?:m2|metrekare|metre\s+kare)'),
    },
    'hacim': {'m3': ('metreküp', Decimal(1000), r'(?:m3|metrekup|metre\s+kup)'), 'litre': ('litre', Decimal(1), r'(?:litre)')},
    'adet': {
        'grosa': ('grosa', Decimal(144), r'(?:gros(?:a)?)'), 'duzine': ('düzine', Decimal(12), r'(?:duzine)'),
        'deste': ('deste', Decimal(10), r'(?:deste)'), 'adet': ('adet', Decimal(1), r'(?:tane|adet)'),
    },
}
NUMBER_PATTERN = (r'(?:\d+(?:[.,]\d+)*|(?:(?:bir|iki|uc|dort|bes|alti|yedi|sekiz|dokuz|on|yirmi|otuz|kirk|elli|altmis|yetmis|seksen|'
        r'doksan|yuz|bin)\s+){0,4}(?:bir|iki|uc|dort|bes|alti|yedi|sekiz|dokuz|on|yirmi|otuz|kirk|elli|altmis|yetmis|seksen|'
        r'doksan|yuz|bin|bucuk|yarim|ceyrek))')
_NUM = NUMBER_PATTERN   # folded: digits or Turkish number words
_UNIT_END = r'(?:d[ae]|t[ae]|[iu]n|n[iu]n|y?[ae]|s[iu])?'


def _number(text):
    text = text.strip()
    if re.match(r'\d', text):
        try:
            return Decimal(text.replace('.', '') if re.fullmatch(r'\d{1,3}(?:\.\d{3})+', text) else text.replace(',', '.'))
        except InvalidOperation:
            return None
    if text == 'ceyrek':
        return Decimal('0.25')
    if text == 'yarim':
        return Decimal('0.5')
    return _tr_words_to_number(text)


def format_number(value):
    """1000 -> '1.000', 1.5 -> '1,5' (Turkish digits; tr_speech reads them out)."""
    value = value.normalize() if value != value.to_integral_value() else value.quantize(Decimal(1))
    whole, _, frac = f'{value:,f}'.partition('.')
    return whole.replace(',', '.') + (f',{frac}' if frac else '')


_AFTER_UNIT = frozenset('var eder yapar olur gelir demek ediyor yapiyor oluyor acaba peki rehber mi misin bana soyle soyler '
                        'ki yani tutar eden yapan kadar bir vardir bulunur ederdi yapardi ediyordu'.split())


_UNIT_WORDS = frozenset(('turk', 'icinde', 'iceri', 'esit', 'karsilik', 'cevir', 'donustur', 'hesapla', 'uzunlu', 'birim', 'baksana'))


def _unit_facts(folded):
    """"Üç kilometre kaç metre?", "bir lira kaç kuruş?", "bir saatte kaç dakika var?", "250 kuruş kaç lira eder?"."""
    for family, units in _UNITS.items():
        for name, (spoken, size, pattern) in units.items():
            asked = re.search(r'\bkac\s+' + pattern + r'(?:d[iu]r|t[iu]r|\s+(?:eder|yapar|var|olur|gelir|demek|ediyor|'
                              r'yapiyor|oluyor))?\b', folded)
            if not asked or (folded[asked.end():].split() or ['var'])[0] not in _AFTER_UNIT:
                continue   # "bir haftada kaç gün tatil var" counts something else
            for other, (spoken2, size2, pattern2) in units.items():
                if other == name:
                    continue
                given = re.search(r'\b(' + _NUM + r')\s+' + pattern2 + _UNIT_END + r'\b', folded)
                if given is None or (given.start() < asked.end() and asked.start() < given.end()):
                    continue
                amount = _number(given.group(1))
                if amount is None or not 0 < amount <= 1000000:
                    continue
                # nothing between the two but fillers: "iki saatte kaç kilometre" has no such pair, "bir saat kaç dakika" has
                between = folded[min(given.end(), asked.end()):max(given.start(), asked.start())]
                if re.search(r'\b(?!(?:peki|acaba|rehber|bana|eder|yapar|icinde|toplam|tam|olarak|demek|turk|yani|soyle|bir|su|'
                             r'misin|olur|ki)\b)\w+', between):
                    continue
                value = amount * size2 / size
                exact = value == value.quantize(Decimal('0.001')) or value == value.to_integral_value()
                shown = value if exact else value.quantize(Decimal('0.01'))
                about = '' if exact else 'yaklaşık '
                text = f'{_cap(_spoken_amount(amount))} {spoken2}, {about}{format_number(shown)} {spoken} eder.'
                a, b = sorted((given.span(), asked.span()))
                rest = ' '.join((folded[:a[0]], folded[a[1]:b[0]], folded[b[1]:]))
                return [Fact(f'birim:{other}-{name}', text, (shown,), not _leftover(rest, _UNIT_WORDS, frozenset(), numbers=True))]
    return []


def _spoken_amount(amount):
    if amount == Decimal('0.5'):
        return 'yarım'
    if amount == Decimal('0.25'):
        return 'çeyrek'
    return number_words(int(amount)) if amount == amount.to_integral_value() and amount < 1000 else format_number(amount)


def _cap(text):
    return {'i': 'İ', 'ı': 'I'}.get(text[:1], text[:1].upper()) + text[1:]


# --- Plate codes ------------------------------------------------------------------------------------------------
PROVINCES = (
    'Adana', 'Adıyaman', 'Afyonkarahisar', 'Ağrı', 'Amasya', 'Ankara', 'Antalya', 'Artvin', 'Aydın', 'Balıkesir', 'Bilecik',
    'Bingöl', 'Bitlis', 'Bolu', 'Burdur', 'Bursa', 'Çanakkale', 'Çankırı', 'Çorum', 'Denizli', 'Diyarbakır', 'Edirne',
    'Elazığ', 'Erzincan', 'Erzurum', 'Eskişehir', 'Gaziantep', 'Giresun', 'Gümüşhane', 'Hakkâri', 'Hatay', 'Isparta', 'Mersin',
    'İstanbul', 'İzmir', 'Kars', 'Kastamonu', 'Kayseri', 'Kırklareli', 'Kırşehir', 'Kocaeli', 'Konya', 'Kütahya', 'Malatya',
    'Manisa', 'Kahramanmaraş', 'Mardin', 'Muğla', 'Muş', 'Nevşehir', 'Niğde', 'Ordu', 'Rize', 'Sakarya', 'Samsun', 'Siirt',
    'Sinop', 'Sivas', 'Tekirdağ', 'Tokat', 'Trabzon', 'Tunceli', 'Şanlıurfa', 'Uşak', 'Van', 'Yozgat', 'Zonguldak', 'Aksaray',
    'Bayburt', 'Karaman', 'Kırıkkale', 'Batman', 'Şırnak', 'Bartın', 'Ardahan', 'Iğdır', 'Yalova', 'Karabük', 'Kilis', 'Osmaniye',
    'Düzce')
_PROVINCE_ALIASES = {'afyon': 3, 'icel': 33, 'maras': 46, 'urfa': 63, 'antep': 27, 'izmit': 41, 'adapazari': 54, 'antakya': 31}
_PROVINCE_CODES = {**{fold(name): code for code, name in enumerate(PROVINCES, 1)}, **_PROVINCE_ALIASES}
_PROVINCE_END = r'(?:\s*(?:[dt][ae]n?|n?[iu]n|y?[iu]|y?[ae]|l[iu]))?'


_PLATE_WORDS = frozenset(('plaka', 'kod', 'numara', 'ilin', 'ili', 'iller', 'sehir', 'sehr', 'ait', 'trafik', 'arac'))


def _plate_facts(folded):
    if 'plaka' not in folded:
        return []
    m = re.search(r'\b(' + _NUM + r')\s+(?:numarali\s+|nolu\s+|li\s+|kodlu\s+)?plaka\w*|\bplaka\w*\s+(?:kodu\s+|numarasi\s+)?(' + _NUM +
                  r')\s+(?:olan\b|hangi\b)', folded)
    if m and re.search(r'\b(?:hangi|nere|kim|il\b|sehir|sehr|ne\b|degil\s+mi)', folded):
        number = _number(m.group(1) or m.group(2))
        if number is not None and number == int(number) and 1 <= number <= 81:
            name = PROVINCES[int(number) - 1]
            rest = folded[:m.start(1) if m.group(1) else m.start(2)] + ' ' + folded[m.end(1) if m.group(1) else m.end(2):]
            return [Fact(f'plaka:{int(number)}', f"{int(number):02d} plaka {name} ilinindir.", ((fold(name),),),
                         not _leftover(rest, _PLATE_WORDS, frozenset((fold(name),)) | frozenset(_PROVINCE_CODES)))]
    if re.search(r'\bkac\w*|\bne\w*|\bhangi\w*|\bm[iu]\b|\bsoyle\w*', folded) and not re.search(r'\bcezasi\b', folded):
        for name in sorted(_PROVINCE_CODES, key=len, reverse=True):
            m = re.search(r'\b' + name + _PROVINCE_END + r'\s+(?:\w+\s+)?plaka\w*', folded)
            if m:
                code = _PROVINCE_CODES[name]
                return [Fact(f'plaka:{code}', f"{PROVINCES[code - 1]} ilinin plaka kodu {code:02d}.", (code,),
                             not _leftover(folded[:m.start()] + ' ' + folded[m.end():], _PLATE_WORDS, frozenset(), numbers=True))]
    return []


# --- Everything else: a question pattern, the sentence, what a right answer has ----------------------------------------
_N = r'(?:\bkac\w*|\bne\s+kadar\w*|\bm[iu](?:dir|ydi)?\b|\bsay\w*|\bhangi\w*|\bsoyle\w*)'   # asks a number, or confirms one
_TABLE = (
    # Language
    ('dil:unsuz_sayi', r'(?=.*\b(?:(?:sessiz|unsuz)\s+harf|unsuzler)\w*)(?=.*' + _N + r')(?!.*\bkac\s+harf)(?=.*\b(?:turkce|alfabe|var|tane)\w*)',
     'Türk alfabesinde 21 ünsüz, yani sessiz harf vardır.', (21,)),
    ('dil:unlu_sayi', r'(?=.*\b(?:sesli|unlu)\s+harf\w*)(?=.*' + _N + r')(?!.*\bkac\s+harf)(?=.*\b(?:turkce|alfabe|var|tane)\w*)',
     'Türk alfabesinde 8 ünlü, yani sesli harf vardır: a, e, ı, i, o, ö, u, ü.', (8,)),
    ('dil:unsuz_tanim', r'\b(?:sessiz|unsuz)\s+harf\w*\s+(?:\w+\s+)?(?:ne\s+demek|nedir|ne\s+anlama)\w*',
     'Sessiz harflere ünsüz de denir: b, c, d, k, l gibi, tek başına okunamayan, yanına bir sesli harf alarak okunan '
     'harflerdir.', (('unsuz', 'sesli', 'unlu'),)),
    ('dil:unlu_tanim', r'\b(?:sesli|unlu)\s+harf\w*\s+(?:\w+\s+)?(?:ne\s+demek|nedir|ne\s+anlama|hangi)\w*',
     'Sesli harflere ünlü de denir; tek başına okunabilen sekiz harftir: a, e, ı, i, o, ö, u, ü.', (('unlu', 'sekiz', '8'),)),
    ('dil:harf_sayi', r'(?=.*\b(?:turk\s+alfabe|turkce|alfabemiz)\w*)(?=.*\bkac\s+harf\w*|.*\bharf\w*\s+(?:\w+\s+)?(?:var\s+)?(?:kac|m[iu]))'
     r'(?!.*\b(?:sesli|sessiz|unlu|unsuz)\b)', 'Türk alfabesinde 29 harf vardır: 8 ünlü, 21 ünsüz.', (29,)),
    ('dil:ingiliz_alfabe', r'(?=.*\bingiliz(?:ce)?\w*\s+alfabe\w*)(?=.*' + _N + r')', 'İngiliz alfabesinde 26 harf vardır.', (26,)),
    ('dil:harf_devrimi', r'\bharf\s+(?:devrim|inkilab)\w*.*(?:' + _WHEN + r'|\bkac\w*)',
     "Latin harflerine 1 Kasım 1928'de, Harf Devrimi'yle geçildi.", (1928,)),
    # Accessibility
    ('erisim:kabartma', r'(?=.*\b(?:kabartma|hissedilebilir)\w*|.*\bsari\s+(?:cizgi|yol|serit|bant|tas)\w*.*\b(?:anlam|demek|yara|nedir|neden|niye)\w*)'
     r'(?=.*\b(?:kaldirim|yol|yuzey|zemin|metro|peron|istasyon|cizgi|serit|bant)\w*)(?=.*' + _WH + r')', 'Sarı kabartma yüzeyde düz çizgiler yürüme yönünü gösterir; noktalı, '
     'kabarcıklı bölüm uyarıdır: durup dikkat etmek, yön değişikliği, merdiven ya da peron kenarı demektir.', (('uyari', 'dikkat'),)),
    ('erisim:braille_nokta', r'(?=.*\b(?:bra[iy]?l+e?|breyl|kabartma\s+(?:yazi|alfabe))\w*)(?=.*\bkac\s+nokta\w*|.*\bnokta\w*\s+(?:\w+\s+){0,2}'
     r'(?:kac|m[iu]))', 'Braille hücresi 6 noktadan oluşur: iki sütunda üçer nokta.', (6,)),
    ('erisim:braille_kim', r'(?=.*\b(?:bra[iy]?l+e?|breyl|kabartma\s+(?:yazi|alfabe)|korler\s+alfabesi)\w*)(?=.*\bkim\s+(?:buldu|icat|gelistir|'
     r'yapti|tasarla)\w*|.*\bkim\s+tarafindan|.*\bmucidi\s+kim\w*)', "Braille yazısını, kendisi de görmeyen Fransız Louis Braille "
     "on dokuzuncu yüzyılda geliştirdi.", (('braille', 'breyl', 'brail'),)),
    ('erisim:paralimpik', r'(?=.*\bparalimpik\w*)(?=.*\b(?:ne\s+zaman|hangi\s+yil|ayni|kac\s+yilda|nerede|nedir|ne\s+demek|kimler)\w*)',
     'Paralimpik Oyunları engelli sporcuların olimpiyatıdır; dört yılda bir, Olimpiyatlarla aynı yıl ve aynı şehirde, onların '
     'hemen ardından yapılır.', (('ayni', 'dort yilda', '4 yilda', 'engelli'),)),
    ('erisim:kirmizi_beyaz_baston', r'(?=.*\bkirmizi\s+(?:ve\s+)?beyaz\s+baston\w*)(?=.*' + _WH + r')',
     'Kırmızı beyaz baston, kullananın hem görme hem işitme engelli olduğunu gösterir.', (('isitme', 'duyma'),)),
    ('erisim:acil_cikis', r'(?=.*\bacil\s+cikis\w*)(?=.*\b(?:ucak|ucus|yolcu|koltu[kg]|sira)\w*)(?=.*\b(?:engelli|gormeyen|kor)\w*)(?=.*' +
     _WH + r')', 'Uçakta acil çıkış sırasına engelli yolcu oturtulmaz; orada tahliyeye yardım edebilecek yolcular oturur.',
     (('hayir', 'oturtulmaz', 'oturamaz', 'oturtmaz'),)),
    # Türkiye
    ('tr:baskent', r'\bturkiye\w*\s+baskent\w*.*' + _WH, "Türkiye'nin başkenti Ankara'dır.", (('ankara',),)),
    ('tr:il_sayi', r'(?=.*\bturkiye\w*)(?=.*\bkac\s+(?:il|vilayet|sehir)\b)', "Türkiye'de 81 il vardır.", (81,)),
    ('tr:bolge_sayi', r'(?=.*\bturkiye\w*)(?=.*\b(?:kac\s+(?:cografi\s+)?bolge|bolge\w*\s+sayi)\w*)', "Türkiye'de 7 coğrafi bölge vardır.",
     (7,)),
    ('tr:komsu', r'(?=.*\bturkiye\w*)(?=.*\bkac\s+(?:sinir\s+)?komsu\w*|.*\bkomsu\w*\s+(?:\w+\s+)?(?:kac|hangi|kim|nere)\w*)',
     "Türkiye'nin kara komşusu 8 ülkedir: Yunanistan, Bulgaristan, Gürcistan, Ermenistan, Azerbaycan, İran, Irak ve Suriye.",
     ((8, 'yunanistan', 'suriye', 'iran'),)),
    ('tr:gol', r'(?=.*\b(?:turkiye|ulkemiz)\w*)(?=.*\ben\s+buyuk\s+(?:\w+\s+)?gol(?:u|unun|unu|udur)?\b)(?=.*' + _WH + r')',
     "Türkiye'nin en büyük gölü Van Gölü'dür.", (('van',),)),
    ('tr:nehir', r'(?=.*\b(?:turkiye|ulkemiz)\w*)(?=.*\ben\s+uzun\s+(?:\w+\s+)?(?:nehr|nehir|irma[gk]|akarsu)\w*)(?=.*' + _WH + r')',
     "Türkiye sınırları içinde doğup denize dökülen en uzun nehir Kızılırmak'tır.", (('kizilirmak',),)),
    ('tr:dag', r'(?=.*\b(?:turkiye|ulkemiz)\w*)(?=.*\ben\s+yuksek\s+(?:\w+\s+)?(?:dag|zirve)\w*)(?=.*' + _WH + r')',
     "Türkiye'nin en yüksek dağı, 5.137 metreyle Ağrı Dağı'dır.", (('agri',),)),
    ('tr:ada', r'(?=.*\b(?:turkiye|ulkemiz)\w*)(?=.*\ben\s+buyuk\s+ada\w*)(?=.*' + _WH + r')', "Türkiye'nin en büyük adası Gökçeada'dır.",
     (('gokceada',),)),
    ('tr:en_buyuk_il', r'(?=.*\b(?:turkiye|ulkemiz|yuzolcum)\w*)(?=.*\b(?:yuzolcum\w*\s+(?:\w+\s+)?en\s+buyuk|en\s+(?:buyuk|genis)\s+yuzolcum\w*)\b)'
     r'(?=.*\bil)(?=.*' + _WH + r')', "Yüz ölçümü en büyük il Konya'dır.", (('konya',),)),
    ('tr:en_kucuk_il', r'(?=.*\b(?:turkiye|ulkemiz|yuzolcum)\w*)(?=.*\b(?:en\s+kucuk\s+(?:il|sehir|yuzolcum)\w*|yuzolcum\w*\s+(?:\w+\s+)?en\s+kucuk)\b|'
     r'.*\bil(?:i|in|inin|ler\w*)?\b.*\ben\s+kucugu\b)'
     r'(?=.*' + _WH + r')', "Türkiye'nin yüz ölçümü en küçük ili Yalova'dır.", (('yalova',),)),
    ('tr:meclis', r'(?=.*\b(?:tbmm|millet\s+meclisi|meclis)\w*)(?=.*\bkac\s+(?:\w+\s+)?(?:milletvekil|vekil|uye|sandalye|koltuk)\w*|.*\b(?:milletvekil|'
     r'vekil|uye)\w*\s+sayi\w*)', "Türkiye Büyük Millet Meclisi 600 milletvekilinden oluşur.", (600,)),
    ('tr:secmen_yasi', r'(?=.*\boy\s+(?:kullan|ver)\w*|.*\bsecmen\w*)(?=.*\bkac\s+yas\w*|.*\byas\w*\s+(?:\w+\s+)?(?:kac|m[iu]))',
     "Türkiye'de oy kullanma yaşı 18'dir.", (18,)),
    ('tr:secim_gunu', r'(?=.*\bsecim\w*)(?=.*\b(?:pazar|cumartesi|hafta\s+ici|hangi\s+gun)\w*)(?!.*\bbu\s+pazar|.*\bne\s+zaman)(?=.*\b(?:m[iu]|hangi)\b)',
     "Türkiye'de seçimler pazar günü yapılır.", (('pazar',),)),
    ('tr:iban', r'(?=.*\biban\w*)(?=.*\bkac\s+(?:hane|karakter|rakam|basamak|harf)\w*|.*\b(?:karakter|hane)\w*\s+(?:\w+\s+)?(?:kac|m[iu]))',
     "Türkiye'de IBAN 26 karakterdir: TR harfleri ve 24 rakam.", (26,)),
    ('tr:kimlik', r'(?=.*\bkimlik\s+(?:numara|no)\w*)(?=.*\bkac\s+(?:hane|rakam|basamak|karakter)\w*)', 'T.C. kimlik numarası 11 hanelidir.',
     (11,)),
    ('tr:telefon_kodu', r'(?=.*\bturkiye\w*)(?=.*\b(?:ulke|telefon)\s+kod\w*)(?=.*' + _WH + r')', "Türkiye'nin telefon ülke kodu 90'dır.", (90,)),
    ('tr:saat_dilimi', r'\bsaatler\w*\s+(?:\w+\s+){0,3}(?:ileri|geri)\s+(?:\w+\s+)?al\w*|\b(?:yaz|kis)\s+saati\s+uygulama\w*',
     "Türkiye'de saatler artık ileri ya da geri alınmıyor; 2016'dan beri yıl boyunca yaz saati, yani UTC artı üç kullanılıyor.",
     (('alinmiyor', 'alinmaz', 'kullaniliyor', 'uygulanmiyor', 'kaldirildi', 'degismiyor'),)),
    ('tr:alti_sifir', r'(?=.*\b(?:alti|6)\s+sifir\w*)(?=.*\b(?:para|lira|atil|at(?:ti|mis))\w*)(?=.*' + _WH + r')',
     "1 Ocak 2005'te paradan altı sıfır atıldı: bir milyon eski lira, bir yeni lira oldu.", (('bir yeni', '1 yeni', 'bir lira', '1 lira',
     'bir turk', '1 turk', '2005'),)),
    ('tr:cumhuriyet_ilan', r'\bcumhuriyet\w*\s+(?:ne\s+zaman|hangi\s+(?:yil|tarih)\w*|kac\w*)\s+(?:\w+\s+)?(?:ilan|kurul)\w*|'
     r'\bcumhuriyet\w*\s+ilan\w*.*' + _WHEN, "Cumhuriyet 29 Ekim 1923'te ilan edildi.", (1923,)),
    ('tr:kurtulus_savasi', r'\b(?:kurtulus|milli\s+mucadele)\s*(?:savas\w*)?\s+(?:\w+\s+){0,2}(?:ne\s+zaman|hangi\s+yil\w*|kac\w*)\s+(?:bit|son|kazan)\w*',
     "Kurtuluş Savaşı 1922'de bitti: Büyük Taarruz 30 Ağustos'ta kazanıldı, Mudanya Ateşkesi ekimde imzalandı; barış antlaşması "
     "1923'te Lozan'da imzalandı.", (1922,)),
    ('tr:tbmm_acilis', r'\b(?:tbmm|meclis)\w*\s+(?:\w+\s+)?(?:ne\s+zaman|hangi\s+(?:yil|tarih)\w*)\s+(?:acil|kurul)\w*',
     "Türkiye Büyük Millet Meclisi 23 Nisan 1920'de açıldı.", (1920,)),
    ('tr:istanbul_fetih', r'\bistanbul\w*\s+(?:\w+\s+){0,3}(?:fet(?:h|ih))\w*.*(?:' + _WHEN + r'|\bhangi\s+yil\w*|\bkac\w*)|'
     r'\bistanbul\w*\s+(?:ne\s+zaman|hangi\s+yil\w*|kac\w*(?:\s+yil\w*)?)\s+fethedil\w*', "İstanbul 29 Mayıs 1453'te fethedildi.", (1453,)),
    ('tr:istiklal_marsi', r'(?=.*\bistiklal\s+mars\w*)(?=.*\bkim\w*|.*\bsair\w*|.*\byazar\w*)(?!.*\bbeste\w*)',
     "İstiklal Marşı'nı Mehmet Akif Ersoy yazdı.", (('akif',),)),
    ('tr:istiklal_kita', r'(?=.*\bistiklal\s+mars\w*)(?=.*\bkac\s+kita\w*)', "İstiklal Marşı 10 kıtadır.", (10,)),
    ('tr:priz', r'(?=.*\b(?:priz|ev|sebeke|turkiye)\w*)(?=.*\bkac\s+volt\w*)(?=.*\belektri[kg]\w*|.*\bpriz\w*|.*\bsebeke\w*)',
     "Türkiye'de evlerdeki prizlerde elektrik yaklaşık 230 volttur.", ((230, 220),)),
    ('tr:kan_bagisi', r'(?=.*\bkan\s+(?:bagis|ver)\w*)(?=.*\bkac\s+yas\w*|.*\byas\s+sinir\w*|.*\b(?:kac\s+kilo|kilo\s+sinir)\w*)',
     'Kan bağışı için en az 18 yaşında ve 50 kilonun üstünde olmak gerekir; son kararı kan merkezi verir.', (18,)),
    ('tr:ehliyet', r'(?=.*\b(?:ehliyet|surucu\s+belge)\w*)(?=.*\bkac\s+yas\w*)(?!.*\bmotor\w*)', 'Otomobil ehliyeti için 18 yaşını doldurmuş '
     'olmak gerekir.', (18,)),
    # Measures of the world
    ('olcu:pil', r'(?=.*\b(?:kalem|ince|aa|aaa)\s+pil\w*)(?=.*\bkac\s+volt\w*|.*\bvolt\w*\s+(?:\w+\s+)?(?:kac|m[iu]))',
     'Kalem pil de ince pil de 1,5 volttur; şarj edilebilenler 1,2 volttur.', ((Decimal('1.5'), 'bir bucuk', 'bir virgul bes'),)),
    ('olcu:ses_hizi', r'(?=.*\bses\w*)(?=.*\b(?:hiz\w*|saniyede\s+kac|kac\s+metre)\b)(?!.*\bisi[kg]\w*)(?!.*\b(?:konus|tanima|duzey|ac|kis|cevap)\w*)'
     r'(?=.*\bkac\w*|.*\bne\s+kadar\w*|.*\bm[iu]\b)', 'Ses, havada saniyede yaklaşık 340 metre yol alır.', ((340, 343),)),
    ('olcu:isik_ses', r'(?=.*\bisi[kg]\w*)(?=.*\bses\w*)(?=.*\bhizli\w*)(?=.*\bm[iu]\b|.*\bhangi\w*)', 'Işık sesten çok daha hızlıdır: ışık saniyede '
     'yaklaşık 300.000 kilometre, ses yaklaşık 340 metre yol alır.', (('isik sesten', 'isik sese', 'isik daha', 'isik cok', 'isik hizli',
     'isik saniye', 'isigin hizi'),)),
    ('olcu:isik_hizi', r'(?=.*\bisi[kg]\w*)(?=.*\bhiz(?:i|inin|iyla)?\b|.*\bsaniyede\s+kac)(?!.*\bses\w*)(?=.*\bkac\w*|.*\bne\s+kadar\w*|.*\bne\w{0,3}\b)',
     'Işık boşlukta saniyede yaklaşık 300.000 kilometre yol alır.', (300000,)),
    ('olcu:isik_yili', r'(?=.*\bisik\s+yil\w*)(?=.*' + _WH + r')', 'Işık yılı zaman değil, uzaklık birimidir: ışığın bir yılda aldığı '
     'yoldur, yaklaşık 9,5 trilyon kilometre.', (('uzaklik', 'mesafe', 'yol'),)),
    ('olcu:gezegen', r'(?=.*\bgunes\s+sistem\w*)(?=.*\bkac\s+(?:tane\s+)?gezegen\w*|.*\bgezegen\w*\s+(?:\w+\s+)?(?:kac|m[iu]))',
     "Güneş sisteminde 8 gezegen vardır.", (8,)),
    ('olcu:ay_uzaklik', r'(?=.*\bay\b|.*\bay\s+(?:ile|la)\b|.*\baya\b|.*\bay\s+a\b|.*\bayin\b)(?=.*\bdunya\w*)(?=.*\b(?:uzak|mesafe)\w*)(?=.*' + _WH + r')',
     "Ay, Dünya'ya ortalama 384.000 kilometre uzaktadır.", ((384000, 384400, 380000, 385000),)),
    ('olcu:kemik', r'(?=.*\b(?:insan|vucu[dt]|iskelet|yetiskin)\w*)(?=.*\bkac\s+(?:tane\s+)?kemi[kg]\w*)', 'Yetişkin bir insanın vücudunda 206 kemik '
     'vardır.', (206,)),
    ('olcu:dis', r'(?=.*\b(?:insan|yetiskin|agz)\w*)(?=.*\bkac\s+(?:tane\s+)?dis\w*)(?!.*\bsut\s+dis\w*)', 'Yetişkin bir insanda yirmi yaş dişleriyle '
     'birlikte 32 diş vardır.', (32,)),
    ('olcu:artik_yil', r'(?=.*\bartik\s+yil\w*|.*\bsubat\w*)(?=.*\bkac\s+(?:gun|yilda)\w*)', 'Şubat 28 gündür; dört yılda bir gelen artık yılda 29 gün '
     'olur.', ((28, 29),)),
    ('olcu:yil', r'\b(?:bir\s+)?yil(?:da|in)?\s+(?:\w+\s+)?kac\s+(?:gun|hafta)\b(?!\s+(?:tatil|izin|rapor|calis))', 'Bir yılda 365 gün, yani 52 hafta ve bir gün vardır; '
     'artık yılda 366 gün.', ((365, 52),)),
    ('olcu:asir', r'\b(?:yuzyil|asir)\s+(?:\w+\s+)?kac\s+yil\w*', 'Bir yüzyıl, yani bir asır 100 yıldır.', (100,)),
    # Religion: counts that do not change
    ('din:sure', r"(?=.*\bkur\s*an\w*)(?=.*\bkac\s+(?:tane\s+)?sure\w*|.*\bsure\w*\s+(?:\w+\s+)?(?:kac|m[iu]))", "Kur'an'da 114 sure vardır.", (114,)),
    ('din:cuz', r"(?=.*\bkur\s*an\w*)(?=.*\bkac\s+cuz\w*)", "Kur'an 30 cüzdür.", (30,)),
    ('din:vakit', r'(?=.*\b(?:namaz|ezan)\w*)(?=.*\bkac\s+(?:vakit|kez|kere|defa)\w*)(?=.*\bgun\w*)', 'Günde 5 vakit namaz vardır; ezan da günde 5 kez '
     'okunur.', (5,)),
    ('din:sahur', r'(?=.*\b(?:sahur|oruc)\w*)(?=.*\b(?:hangi\s+vakt|ne\s+zaman|kaca|ne\s+zamana)\w*)(?=.*\b(?:bitir|bit|son|basla|kadar)\w*)(?!.*\bramazan\s+ne\s+zaman)',
     'Sahur imsak vaktine kadar biter; oruç imsakla başlar, akşam ezanıyla açılır.', (('imsak',),)),
    # Games: numbers of the rules
    ('oyun:futbol', r'(?=.*\bfutbol\w*)(?=.*\bkac\s+(?:kisi|oyuncu|futbolcu)\w*)', 'Futbolda her takım sahaya 11 oyuncuyla çıkar.', (11,)),
    ('oyun:futbol_sure', r'(?=.*\bfutbol\w*)(?=.*\bkac\s+dakika\w*)', 'Futbol maçı iki devrede toplam 90 dakikadır.', (90,)),
    ('oyun:basketbol', r'(?=.*\bbasketbol\w*)(?=.*\bkac\s+(?:kisi|oyuncu)\w*)', 'Basketbolda her takım sahada 5 oyuncuyla oynar.', (5,)),
    ('oyun:voleybol', r'(?=.*\bvoleybol\w*)(?=.*\bkac\s+(?:kisi|oyuncu)\w*)', 'Voleybolda her takım sahada 6 oyuncuyla oynar.', (6,)),
    ('oyun:goalball', r'(?=.*\bgo+lbol\w*|.*\bgoalball\w*)(?=.*\bkac\s+(?:kisi|oyuncu)\w*)', 'Golbolda her takım sahada 3 oyuncuyla oynar.', (3,)),
    ('oyun:satranc', r'(?=.*\bsatranc\w*)(?=.*\bkac\s+(?:tane\s+)?tas\w*|.*\btas\w*\s+(?:\w+\s+)?(?:kac|var|m[iu]))', 'Satrançta her oyuncunun 16 taşı '
     'vardır; tahtada toplam 32 taş bulunur.', (16,)),
    ('oyun:tavla', r'(?=.*\btavla\w*)(?=.*\bkac\s+(?:tane\s+)?pul\w*|.*\bpul\w*\s+(?:\w+\s+)?(?:kac|m[iu]))', 'Tavlada her oyuncunun 15 pulu vardır; '
     'toplam 30 pul bulunur.', ((15, 30),)),
    ('oyun:okey', r'(?=.*\bokey\w*)(?=.*\bkac\s+(?:tane\s+)?tas\w*)', 'Okeyde toplam 106 taş vardır.', (106,)),
    ('oyun:iskambil', r'(?=.*\b(?:iskambil|deste|oyun\s+kagi)\w*)(?=.*\bkac\s+(?:tane\s+)?(?:kart|kagit|kagid)\w*)', 'Bir iskambil destesinde jokerler '
     'dışında 52 kâğıt vardır.', (52,)),
    ('oyun:set_voleybol', r'(?=.*\bvoleybol\w*)(?=.*\bset\w*)(?=.*\bkac\w*\s+(?:sayi|puan|bit)\w*)', 'Voleybolda set 25 sayıda biter, beşinci set 15 '
     'sayıdır; iki sayı fark gerekir.', (25,)),
    ('oyun:masa_tenisi', r'(?=.*\b(?:masa\s+tenis|pinpon|ping\s+pong)\w*)(?=.*\bkac\w*\s*(?:sayi|puan|bit|set|$)\w*)', 'Masa tenisinde bir set 11 sayıda '
     'biter, iki sayı fark gerekir.', (11,)),
)
# a pattern made of look-aheads speaks of the whole sentence: anchored, or its "not … ışık" would start after the word
_COMPILED = tuple((topic, re.compile(('^' if pattern.startswith('(?') else '') + pattern), text, keys) for topic, pattern, text, keys in _TABLE)
_VOCABULARY = {topic: _words_of(pattern, sentence, topic.split(':')[0]) for topic, pattern, sentence, _keys in _TABLE}
MAX_FACTS = 2


_CLAIM_TAG_RE = re.compile(r'(?:\s+(?:degil|oyle|dogru)\s+m[iu]\w*|\s+m[iu](?:dir|ydi)?)\s*$')
_NUMBER_IN_RE = re.compile(r'\b' + NUMBER_PATTERN + r'\b')


def _as_questions(folded):
    """The question itself and, for a claim with a number ("okeyde 106 taş vardır, değil mi"), the question it stands for
    ("okeyde kac tas vardir"), one per number, at most two."""
    if not _CLAIM_TAG_RE.search(folded):
        return [folded]
    bare = _CLAIM_TAG_RE.sub('', folded)
    return [folded] + [bare[:m.start()] + 'kac' + bare[m.end():] for m in list(_NUMBER_IN_RE.finditer(bare))[:2]]


def question_part(text):
    """The clause that asks, with the clause before it while it is only a tail ("…, değil mi?", "…, ışık mı?", "…; göndereyim
    mi?")."""
    pieces = [c for c in re.split(r'([.;:!?]+(?=\s|$)|,(?=\s))', str(text or '')) if c.strip()]
    clauses = []   # (text, mark after it)
    for piece in pieces:
        if re.fullmatch(r'[.,;:!?]+', piece) and clauses:
            clauses[-1] = (clauses[-1][0], piece)
        elif not re.fullmatch(r'[.,;:!?]+', piece):
            clauses.append((piece, ''))
    part = clauses.pop()[0] if clauses else ''
    while clauses and (len(part.split()) < 3 or _is_topic(*clauses[-1])):
        part = clauses.pop()[0] + ' ' + part
    return part


def _is_topic(clause, mark):
    """"Paralimpik Oyunları, Olimpiyatlarla aynı yıl yapılır, değil mi?": a few words before a comma with no verb are what
    the question is about, not another sentence ("Torunum sordu, …")."""
    words = fold(clause).split()
    return mark == ',' and 0 < len(words) <= 4 and not re.search(
        r'(?:[dt][iu](?:[mkn]|lar|ler)?|m[iu]s\w*|yor\w*|[aeiu]r|m[ae]z|[ae]c[ae][kg]\w*|y[iu]m|s[iu]n|var|yok|evet|hayir|peki|sana)$', words[-1])


def lookup(text):
    """At most MAX_FACTS facts a question asks for; [] for a command, a camera question or anything else. Looked up in the
    asking clause first; a fact that only the whole sentence speaks of ("Kabartmalı yolda çizgiler yönü gösteriyor; noktalı
    olanlar ne anlama geliyor?") comes back with sure=False."""
    folded = fold(text)
    if not folded or len(folded) > 300 or _READING_RE.search(folded):
        return []
    if not (_QUESTION_RE.search(folded) or '?' in str(text)):
        return []
    part = fold(question_part(text))
    # "… en büyük gölü Tuz Gölü, değil mi?": a claim names something else in the fact's place; that is what it asks
    names = frozenset(fold(w) for w in re.findall(r"(?<=\s)[A-ZÇĞİÖŞÜ]\w+", str(text))) if _CLAIM_TAG_RE.search(part) else frozenset()
    found = _lookup(part, names)
    if not found and part != folded:
        found = [dataclasses.replace(f, sure=False) for f in _lookup(folded) if f.topic.split(':')[0] in _WHOLE_SENTENCE]
    return found


# Whose look-up may use the sentences around the question too: descriptions and standards, never a day, a phone number, a
# conversion or a plate ("Yılbaşı çekilişinde araba kazandığımı söyleyen biri para istiyor; göndereyim mi?").
_WHOLE_SENTENCE = ('dil', 'erisim', 'olcu', 'tr', 'oyun')


def _lookup(folded, names=frozenset()):
    found = _plate_facts(folded) + _day_facts(folded) + _phone_facts(folded)
    forms = _as_questions(folded)
    if not found:
        found = next((got for got in map(_unit_facts, forms) if got), [])
    for topic, pattern, sentence, keys in _COMPILED:
        if len(found) >= MAX_FACTS:
            break
        form = next((form for form in forms if pattern.search(form)), None)
        if form is not None:
            found.append(Fact(topic, sentence, keys, not _leftover(form, *_VOCABULARY[topic], numbers=len(forms) > 1,
                                                                   names=names if any(isinstance(k, tuple) for k in keys) else frozenset())))
    return sorted(found, key=lambda f: not f.sure)[:MAX_FACTS]


def follow_up(text, before):
    """The facts of a short follow-up that leaves its subject out ("Peki pullar kaç tane?" after "Tavlada kaç zar atılır?",
    "Peki ya sesli harf?"): looked up with the question before it, without what that question asked for itself."""
    folded = fold(text)
    if not folded or not before or len(folded.split()) > 6 or _READING_RE.search(folded):
        return []
    if not (_QUESTION_RE.search(folded) or '?' in str(text)):
        return []
    asked = {f.topic for f in lookup(before)}
    found = [f for f in _lookup(f'{fold(before)} {folded}') if f.topic not in asked and not f.topic.startswith('birim:')][:1]
    # the subject stands in the question before: only the follow-up's own words decide whether it asks for this
    return [dataclasses.replace(f, sure=not _leftover(folded, *_VOCABULARY.get(f.topic, (_PHONE_WORDS | _PLATE_WORDS, frozenset())),
                                                      numbers=True)) for f in found]


def block(facts):
    """The text of the prompt's `<bilgi>` block; it says what it is itself (the system prompt stays as it was)."""
    if not facts:
        return ''
    if not facts[0].sure:
        return ('Sunucunun doğrulanmış bilgisi; kullanıcı tam bunu soruyorsa cevabı buradan al, başka bir şey soruyorsa bunu '
                'söyleme. ' + ' '.join(f.text for f in facts))
    return ('Sunucunun doğrulanmış bilgisi; kullanıcının sorusunu buna dayanarak cevapla, sayıyı ve adı buradan al, kendi '
            'bilginle değiştirme. Kullanıcının söylediği buna uymuyorsa düzelt. ' + ' '.join(f.text for f in facts))


_NUMBER_NAMES = frozenset('bir iki uc dort bes alti yedi sekiz dokuz on yirmi otuz kirk elli altmis yetmis seksen doksan yuz bin'.split())


def has_number(text, value):
    """Does a text say this number, in digits ("1.923", "26") or in words ("yirmi altı", "bin dokuz yüz yirmi üçte")? "yüz on
    dört" does not say 14."""
    value = Decimal(value)
    raw = tr_fold(str(text or ''))
    for token in re.findall(r'\d[\d.,]*\d|\d', raw):
        cleaned = token.replace('.', '') if re.fullmatch(r'\d{1,3}(?:\.\d{3})+', token) else token.replace(',', '.')
        try:
            if Decimal(cleaned) == value:
                return True
        except InvalidOperation:
            continue
    if value != value.to_integral_value() or value > 999999:
        return False
    spelled = fold(number_words(int(value)))
    folded = fold(text)
    for m in re.finditer(r'\b' + spelled + r'(\w{0,5})\b', folded):
        before = folded[:m.start()].split()
        after = folded[m.end():].split()
        if before and before[-1] in _NUMBER_NAMES:
            continue   # "yüz on dört" for 14
        if not m.group(1) and after and after[0] in _NUMBER_NAMES and not (value < 10):
            if not (after[0] in ('bin', 'yuz') and value >= 1000):
                continue   # "yirmi bir" for 20
        return True
    return False


def _has_key(text, key):
    if isinstance(key, tuple):
        folded = fold(text)
        return any(has_number(text, k) if isinstance(k, (int, Decimal)) else re.search(r'\b' + re.escape(k), folded) for k in key)
    return has_number(text, key)


def agrees(speech, facts):
    """Does an answer carry what its first fact says (every key)? An answer that does not is replaced by the fact's own
    sentence (Agent._from_llm)."""
    return bool(speech) and (not facts or all(_has_key(speech, key) for key in facts[0].keys))


def all_facts():
    """Every fixed fact and how many conversions exist, for the tests: [(topic, text, keys)]."""
    out = [(t, s, k) for t, _p, s, k in _TABLE]
    out += [('gun:' + t, s, k) for t, _p, s, k in _DAY_RULES]
    out += [('gun:' + t, n, (d, m)) for t, _p, n, d, m, _e in _DAYS]
    out += [('telefon:' + n, s, (int(n),)) for n, _p, s in _PHONES] + [(_EMERGENCY.topic, _EMERGENCY.text, _EMERGENCY.keys)]
    return out
