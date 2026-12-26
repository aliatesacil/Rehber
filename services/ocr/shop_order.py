"""Sesle sipariş: "iki paket tuvalet kağıdı sipariş et" (TELEFONSUZ_AJAN.md §4.18).

Ürün mağazanın sitesinde aranır, seçilen sepete konur, teslimat formu kayıtlı adresten doldurulur ve son özet okunur:
ürün, adet, toplam, ödeme, adres. Sipariş düğmesine yalnız kullanıcının açık "evet"inden sonra ve toplam aynı kaldıysa
basılır. Tarayıcı bu bilgisayarda çalışır (browser_drive.py), yalnız REHBER'in kendi profiliyle.

Kurallar kodda durur, model kullanılmaz: sayfada yazan hiçbir söz bir adım seçtiremez.
- Kart numarası, parola, SMS kodu ve T.C. kimlik numarası yazılmaz. Ödeme kapıda ya da sitede kayıtlı kartladır.
- Üyelik girişi, robot denetimi ve banka onayı kullanıcıya bırakılır; hiçbiri aşılmaz.
- Yalnız kurulumda verilen mağazalar açılır; başka siteye yönlenirse durulur. Tek tıkla satın alma düğmelerine basılmaz.
- Seçilmesi gereken bir şeyin seçenekleri okunamıyorsa durulur; mağazanın kendi seçtiği (renk dışında) yeniden sorulur.
- Sipariş verilmezse yalnız bu aracın eklediği ürün sepetten çıkarılır; kullanıcının ürünlerine dokunulmaz.
- Sepette başka ürün varsa, toplam okunamıyorsa ya da kullanıcının koyduğu sınırı aşıyorsa sipariş verilmez.
- Sonuç belirsizse söylenir ve sipariş kendiliğinden yinelenmez.
Adres (`teslimat.json`), verilen siparişler (`siparisler.json`) ve sepette kalan ürün (`sepet.json`) yalnız bu bilgisayarda, 0600 dosyalardadır.
"""
import concurrent.futures
import datetime
import itertools
import json
import os
import pathlib
import re
import secrets
import tempfile
import threading
import time
import urllib.parse
from dataclasses import dataclass, field

import browser_drive
from browser_drive import BrowserError
from desk_control import mask_numbers
from reminders import number_at

PAGE_JS = (pathlib.Path(__file__).resolve().parent / 'shop_page.js').read_text(encoding='utf-8')
ADDRESS_FILE, ORDERS_FILE, CART_FILE, PROFILE_DIR = 'teslimat.json', 'siparisler.json', 'sepet.json', 'firefox'
MAX_TOTAL = 1000.0            # lira; the person can set another limit
MAX_COUNT = 20
SPOKEN_ITEMS = 3
SPOKEN_OPTIONS = 8
CHOICE_S, CONFIRM_S, READY_S = 90.0, 120.0, 600.0
IDLE_S = 600.0                # the browser is closed after this long without an order
RESULT_S = 15.0               # how long the shop may take to say that the order was received
MAX_PAGES = 12                # steps from the cart to the last button
_FOLD = str.maketrans('çğıöşüâîûÇĞİIÖŞÜÂÎÛ', 'cgiosuaiucgiiosuaiu')


def fold(text):
    return ' '.join(re.sub(r"[^\w\s]+", ' ', str(text or '').translate(_FOLD).lower().replace('\u0307', '')).split())


# --- the sentence ---------------------------------------------------------------------------------------------------
@dataclass
class Order:
    query: str
    count: int = 1
    site: str = ''


@dataclass
class Item:
    name: str
    price: float
    url: str


_ORDER_TAIL = re.compile(
    r"\s*\b(?:sipari[şs]i?\s+(?:et|ver|edelim|verelim|eder\s+misin(?:iz)?|verir\s+misin(?:iz)?|edin|verin|etsene|versene|"
    r"etmek\s+istiyorum|vermek\s+istiyorum)|sat[ıi]n\s+al(?:[ıi]r\s+m[ıi]s[ıi]n(?:[ıi]z)?|al[ıi]m|sana|[ıi]n|"
    r"mak\s+istiyorum)?)\s*$", re.IGNORECASE)
_ORDER_HEAD = re.compile(r'^\s*(?:sipari[şs]\s+(?:et|ver)|sat[ıi]n\s+al)\s*[:,]\s*(?P<rest>\S.*)$', re.IGNORECASE)
_WEB_TAIL = re.compile(r'\s+al(?:[ıi]r\s+m[ıi]s[ıi]n(?:[ıi]z)?|sana)?\s*$', re.IGNORECASE)
_WEB = re.compile(r'\b(?:internetten|internet\s+[üu]zerinden|siteden|online)\b\s*', re.IGNORECASE)
_LEAD = re.compile(r'^\s*(?:rehber\b[\s,]*)?(?:(?:l[üu]tfen|bana|bize|benim\s+i[çc]in|hadi|haydi)\s+)*', re.IGNORECASE)
_SHOPPING = re.compile(r'^(?:rehber )?(?:internetten )?(?:alisveris yap\w*|(?:bir )?siparis ver\w*)(?: istiyorum)?$')
_ANYTHING = re.compile(r'^(?:bir\s*[şs]ey(?:ler)?|bir\s+[üu]r[üu]n|[üu]r[üu]n)?$', re.IGNORECASE)
_NOT_ORDER = re.compile(r'\b(?:istemiyorum|nerede|nereden|ne zaman|geldi|iptal|aldim|ettim|verdim|etme|verme|alma|hangi|neden)\b|'
                        r'\bsiparis(?:im|ler)\w*|^bunu |^sunu |^onu |^ne\b')
_COUNTED = re.compile(r'^(?:adet|tane|paket|kutu|sise|koli|cift|rulo)$')
# What may not be sold over the internet in Türkiye. Words with their endings ("ilaçlarım", "rakıyı"), looked for in the
# sentence, in the name of what was found and in the cart. A list can never be complete: an unknown brand passes.
_ENDING = r'(?:l[ae]r)?(?:[iu]?m|imiz|umuz)?(?:[yns]?[iu]n?|[iu]n?[iu]|[iu]?n[iu]n|[yn]?[ae]|[dt][ae]n?)?'
_ALCOHOL = re.compile(rf"\b(?:(?:bira|votka|viski|sara[pb]|likor|konyak|kanyak|tekila|sampanya|vermut|absent|brendi){_ENDING}|raki(?!m\b){_ENDING}|"
                      r"vodka|whisk(?:e)?y|tequila|prosecco|cognac|gin(?:i|ler|leri)?|dry cin|sake|grappa|ouzo|cider|(?:alkollu )?icki(?:ler|si|leri)?|cin tonik|"
                      r"alkollu(?: \w+){0,2} (?:icecek|icki|kokteyl|malt)\w*|"
                      r"(?:beyaz|siyah|altin) rom|(?:cin|rom|malt|efes|rum|wine|beer|bourbon|scotch|corona|miller|martini|malibu|gordon s)(?= \d+ ?(?:cl|ml|l|lt|litre)\b)|"
                      r"efes (?:pilsen|malt|extra)|yeni raki|tuborg|bomonti|heineken|carlsberg|budweiser|smirnoff|absolut|johnnie walker|jack daniels?|chivas|jagermeister|"
                      r"baileys|bacardi|captain morgan|havana club|beefeater|tanqueray|bombay sapphire|hendrick s|aperol|campari|archers|ballantine ?s|jim beam|jameson|hennessy)\b")
_TOBACCO = re.compile(rf"\b(?:(?:sigara|puro|tutun|nargile){_ENDING}|sigarilla|sigarillo|cigar(?:s|ettes?|illos?)?|e sigara|e likit|vape|snus|enfiye{_ENDING}|maras otu|"
                      r"iqos|heets|terea|juul|marlboro|parliament|winston|muratti|(?:tekel|camel|kent|lark)(?= (?:sigara|\d+))|nikotin(?:li)?|nicorette|vozol|elf bar|puff bar)\b")
# (Drug names from memory, the common ones; what is not in it is caught by "... mg", "30 tablet" below, or not at all.)
_BRANDS = (r"aspirin|coraspin|ecopirin|parasetamol|paracetamol|panadol|tylol|tylolhot|minoset|vermidon|gripin|calpol|a ferin|theraflu|katarin|iburamin|nurofen|brufen|"
           r"pedifen|arveles|majezik|dolorex|apranax|voltaren|dikloron|novalgin|muscoril|muscoflex|buscopan|metpamid|imodium|duphalac|nexium|lansor|gaviscon|rennie|talcid|"
           r"augmentin|klacid|cipro|flagyl|monurol|ventolin|seretide|pulmicort|singulair|zyrtec|xyzal|aerius|otrivine|iliadin|kloroben|madecassol|fucidin|bactroban|"
           r"terramycin|travazol|lamisil|zovirax|euthyrox|levotiron|glifor|glucophage|coumadin|plavix|beloc|lipitor|crestor|xanax|prozac|cipralex|lustral|lyrica|ritalin|"
           r"concerta|viagra|cialis|tamiflu|roaccutane")
_MEDICINE = re.compile(rf"\b(?:(?:ilac|antibiyotik|antidepresan|agri kesici|ates dusurucu|kas gevsetici|antihistaminik|insulin|kortizon|merhem|fitil|supozituvar|{_BRANDS}){_ENDING}|"
                       r"antibiyotikli|receteli?|hap(?:lar|lari|i|im|larim|ini)?|(?:goz|kulak|burun) damla(?!li)\w*|(?:burun|nazal) sprey\w*|"
                       r"\w{3,}(?:mycin|cillin|sisilin|omisin|profen|prazol|statin|sartan|floksasin)|ibuprofen|naproksen|diklofenak|"
                       r"parol(?:um|umu|u|ler|lerim)|parol (?:plus|forte|cold)|parol(?= \d+ ?(?:mg|ml|film|tablet)))\b")
# A thing nobody knows the name of, sold like a medicine: "400 mg 20 film tablet", "30 tablet". Also said of soap for the dishwasher, coffee and vitamins.
_DOSE = re.compile(r"\b(?:\d+ ?(?:mg|mcg)\b.*\b(?:tablet|kapsul|draje|ampul|surup|surubu|sase|jel|krem|sprey|damla)|\d+ (?:film |efervesan |cigneme )?(?:tablet|kapsul|draje))\b")
_NOT_DOSE = re.compile(r"\b(?:bulasik|camasir|deterjan|finish|fairy|temizl\w*|kirec\w*|klor|havuz|sifon|tuvalet|kahve|nespresso|espresso|cikolata|seker\w*|"
                       r"vitamin\w*|mineral|magnezyum|cinko|kalsiyum|omega|balik yagi|kolajen|probiyotik|protein|takviye\w*|"
                       r"tab|pad|ipad|galaxy|samsung|lenovo|xiaomi|huawei|android|gb|inc)\b")
# ... and like a wine nobody knows the name of: "Öküzgözü kırmızı 75 cl". Also said of glasses, water and oil.
_BOTTLE = re.compile(r'\b\d+ ?cl\b')
_NOT_BOTTLE = re.compile(r'\b(?:su|suyu|soda\w*|maden\w*|barda[kg]\w*|kade[hk]\w*|fincan\w*|kupa\w*|surahi\w*|karaf\w*|termos\w*|matara\w*|kavanoz\w*|shaker|(?:bos|cam) sise\w*|'
                         r'suru[pb]\w*|(?:zeytin)?yag\w*|sirke\w*|kola\w*|cola|enerji|sut\w*|ayran|kefir|meyve\w*|nektar\w*|limonata\w*|gazoz\w*|salgam\w*|cay\w*|kahve\w*|'
                         r'sos\w*|kolonya\w*|sampuan\w*|sabun\w*|alkolsuz)\b')
_SYRUP = re.compile(r'\bsuru(?:p|bu|plar|plari|bunu)\b')
_SICK = re.compile(r'\b(?:oksuruk|ates|agri|cocuk|bebek|alerji|grip|nezle|soguk alginligi|bogaz|mide|balgam|demir|vitamin|antibiyotik)\b')
_SWEET = re.compile(r'\b(?:visne|cikolata|akcaagac|karamel|vanilya|cilek|nar|meyve|kahve|findik|hurma|agave|glikoz|misir|gul|limon|nane|seker|kizilcik|'
                    r'demirhindi|bogurtlen|ahududu|dut|karadut|kokteyl|pankek|pancake|waffle|dondurma|zencefil|hindistan cevizi|portakal|seftali|maple)\w*')
# A thing for it or about it may be sold: "viski kadehi", "ilaç kutusu", "sigara böreği". It stands after the word.
_THING = re.compile(r'\b(?:kade[hk]\w*|barda[kg]\w*|sise acacagi|acaca[kg]\w*|tirbuson\w*|maya(?:si)?|dola(?:p|bi)|saati?|kese(?:si)?|canta(?:si)?|kita(?:p|bi|plari)|'
                    r'bore[kg]\w*|kullu[kg]\w*|tabla(?:si)?|reng(?:i|inde)|renkli|tisort\w*|poster\w*|sehpa(?:si)?|stand(?:i)?|raf(?:i)?|sogutucu\w*|sirke(?:si)?|vinegar|tabak\w*|'
                    r'organizer\w*|saklama|kolonya\w*|parfum\w*|sabun\w*|mum(?:u)?|oyunca[kg]\w*|karaf\w*|matara\w*|kilif\w*|etiket\w*|defter\w*|cips\w*|'
                    r'cerez\w*|tasi|taslari|kovasi|onlu[kg]\w*|kirmizisi|kasi[kg]\w*|olce[kg]\w*|siringa\w*|bardak alti\w*|kesici\w*|kesme\w*|ezici|bolucu|hatirlatici\w*|'
                    r'gozlu[kg]\w*|sus(?:u|leri|leme\w*)?|dekor\w*|biblo\w*|maket\w*)\b')
_MATERIAL = re.compile(r'\b(?:ahsap|deri|metal|celik|plastik|akrilik|porselen|dekoratif|sus|bos|hediyelik|nem\w*)\b')      # of an empty box or bottle
_EMPTY_ONE = re.compile(r'^ (?:kutu(?:su|lari)|sise(?:si|leri))\b')
_FULL_ONE = re.compile(r'\b(?:\d+ ?(?:cl|ml|lt?|litre|li|lu|lik|luk|adet|dal|paket)|hediyeli)\b')                               # not of an empty one
_OTHER_FITIL = re.compile(r'\b(?:mum|lamba\w*|kandil|gaz|soba|fener|cakmak)\b')
_SEA_WATER = re.compile(r'\b(?:deniz|okyanus) suyu\b')
_AMOUNT_WORDS = re.compile(r"\b(?:\d+(?: \d+)? ?(?:mg|mcg|ml|cl|cc|l|lt|litre|gr?|gram|kg|iu)?(?: ?l[iu])?|paket(?:i)?|kutu|sise(?:si)?|adet|tane|karton(?:u)?|koli|kasa|duble|"
                           r'tablet(?:i)?|film|draje|kapsul|ampul|sase|bir|iki|uc|dort|bes|alti)\b')
_ALONE = re.compile(r'^(?:cin|rom|malt|parol)$')


def not_sold_online(query):
    """İlaç, tütün ve alkol: Türkiye'de internetten satılmaz. "votka 70 cl" evet, "viski kadehi" ve "vişne şurubu" hayır.

    Döner: bunu gösteren söz, yazıldığı gibi ("votka"); satılabilirse ''. Kuşkuda satılmaz sayılır."""
    q, words = fold(re.sub(r'[+&]', ' ve ', str(query or ''))), [(w, fold(w)) for w in re.findall(r'\w+', str(query or ''))]

    def as_written(found):                     # "fitili" -> "Fitili"
        want = found.split()
        at = next((n for n in range(len(words)) if [f for _w, f in words[n:n + len(want)]] == want), None)
        return found if at is None else ' '.join(w for w, _f in words[at:at + len(want)])

    bare = ' '.join(_AMOUNT_WORDS.sub(' ', q).split())
    if _ALONE.match(bare) and not re.search(r'\bçin\b', str(query or '').replace('Ç', 'ç')):
        return as_written(bare)
    for kin, pattern in (('alkol', _ALCOHOL), ('tutun', _TOBACCO), ('ilac', _MEDICINE)):
        for m in pattern.finditer(q):
            before, rest = q[:m.start()], q[m.end():]
            if kin == 'alkol' and (re.search(r'\balkolsuz(?: \w+){0,5} $', before) or re.search(r'^(?: \w+){0,5} alkolsuz\b', rest)):
                continue
            if m.group().startswith('fitil') and _OTHER_FITIL.search(before) or 'sprey' in m.group() and _SEA_WATER.search(q):
                continue
            if kin == 'ilac' and re.match(r'(?:ilac|hap)', m.group()) and re.search(r'^ kutu(?:su|lari)\b', rest):
                continue
            thing = _THING.search(rest)        # "viski kadehi 300 ml", not "viski 70 cl kadeh hediyeli" or "viski + kadeh"
            if thing and not _FULL_ONE.search(rest[:thing.start()]) and not re.search(r'\bhediyeli\b|^ ve\b', rest):
                continue
            if kin != 'ilac' and _MATERIAL.search(before) and _EMPTY_ONE.search(rest) and not _FULL_ONE.search(q):      # "ahşap puro kutusu"
                continue
            return as_written(m.group())
    for pattern, harmless in ((_DOSE, _NOT_DOSE), (_BOTTLE, _NOT_BOTTLE)):
        found = pattern.search(q)
        if found and not harmless.search(q):
            return as_written(found.group())
    syrup = _SYRUP.search(q)
    if syrup and not (_SWEET.search(q) and not _SICK.search(q)) and not _THING.search(q[syrup.end():]):
        return as_written(syrup.group())
    return ''


def parse_order(text, sites=()):
    """Sipariş cümlesi -> Order (query '' ise ne alınacağı sorulur); değilse None."""
    raw = ' '.join(str(text or '').replace('’', "'").split()).strip(' .!?')
    q = fold(raw)
    if not q:
        return None
    if _SHOPPING.match(q):
        return Order('')
    if _NOT_ORDER.search(q):
        return None
    head = _ORDER_HEAD.match(_LEAD.sub('', raw, count=1))
    if head:
        rest = head['rest']
    else:
        rest, hits = _ORDER_TAIL.subn('', raw)
        if not hits:
            if not _WEB.search(raw):
                return None
            rest, hits = _WEB_TAIL.subn('', raw)
            if not hits:
                return None
    rest = _WEB.sub('', _LEAD.sub('', rest, count=1)).strip(' ,')
    found = ''
    for name in sites:
        m = re.match(rf"{re.escape(fold(name))} ?(?:d[ae]n|t[ae]n)\b ?", fold(rest))
        if m:
            found = name
            words = len(m.group().split())
            pieces = re.split(r"(?:\s+|')", rest)
            rest = ' '.join(pieces[words:])
            break
    if _ANYTHING.match(rest):
        return Order('', 1, found)
    count = 1
    words = rest.split()
    if not head and words:
        folded = [fold(w) for w in words]
        n, used = _number(folded)
        if n and used < len(words) and 1 <= n <= MAX_COUNT:
            unit = _COUNTED.match(folded[used])
            if unit and used + 1 < len(words):
                count, words = n, words[used + 1:]
            elif not re.match(r"^\d+'?\w", words[0]) and not re.match(
                    r'^(?:kilo\w*|kg|gram\w*|gr|litre\w*|lt|ml|metre\w*|cm|numara|beden|katli|li|lu)$', folded[used]):
                count, words = n, words[used:]
    rest = ' '.join(words).strip(' ,')
    return Order('' if _ANYTHING.match(rest) else rest[:80], count, found)


def _number(words):
    if words and words[0].isdigit():
        return int(words[0]), 1
    got = number_at(words, 0)
    return (int(got[0]), got[1]) if got[0] is not None and got[0] == int(got[0]) else (None, 0)


_ORDINALS = ('birinci', 'ikinci', 'ucuncu', 'dorduncu', 'besinci')
_NUMBERS = ('bir', 'iki', 'uc', 'dort', 'bes')
_TAIL_WORDS = {'olan', 'olani', 'olsun', 'al', 'alalim', 'alir', 'misin', 'lutfen', 'istiyorum', 'sipariş', 'siparis', 'et', 'ver', 'tamam', 'rehber',
               'urun', 'urunu', 'o'}
_YES = re.compile(r'^(?:rehber )?(?:evet|tamam|olur|onu al|bunu al|onu|bunu)(?: (?:al|olsun|lutfen|onu al|bunu al|istiyorum))*$')


def choose(text, items):
    """Listeden seçim -> sıra numarası (0'dan); seçim değilse ya da iki ürüne uyuyorsa None."""
    q = fold(text)
    if len(items) == 1 and _YES.match(q):
        return 0
    words = [w for w in q.split() if w not in _TAIL_WORDS]
    if not words or len(words) > 5:
        return None
    first = words[0]
    pick = next((n for n, stem in enumerate(_ORDINALS) if first.startswith(stem)), None)
    if first in ('ilk', 'ilki', 'ilkini'):
        pick = 0
    elif first.startswith('sonuncu'):
        pick = len(items) - 1
    elif re.match(r'^(?:en )?ucuz\w*$', ' '.join(words)):
        pick = min(range(len(items)), key=lambda n: items[n].price)
    elif words[-1].startswith('numara') and first in _NUMBERS + ('1', '2', '3', '4', '5'):
        pick = _NUMBERS.index(first) if first in _NUMBERS else int(first) - 1
    if pick is not None:
        return pick if pick < len(items) else None
    hits = [n for n, item in enumerate(items) if all(any(p.startswith(w[:5]) for p in fold(item.name).split()) for w in words)]
    return hits[0] if len(hits) == 1 and any(len(w) > 2 for w in words) else None


_SIZE_SOUNDS = {'es': 's', 'em': 'm', 'el': 'l', 'iks es': 'xs', 'iks el': 'xl', 'eks el': 'xl', 'iks iks el': 'xxl', 'iki iks el': 'xxl',
                'uc iks el': 'xxxl'}
_SIZE_WORDS = {'cok kucuk': 'xs', 'kucuk': 's', 'orta': 'm', 'buyuk': 'l', 'cok buyuk': 'xl'}
_OPTION_NOISE = _TAIL_WORDS | {'beden', 'bedeni', 'numara', 'numarasi', 'renk', 'rengi', 'renkli', 'boy', 'boyu', 'yas', 'li', 'lu'}


def _size(name):
    return re.sub(r'^([2-5])(?=xl$)', lambda m: 'x' * (int(m[1]) - 1), name)


def _figures(words):
    """'dört beş' -> ['4', '5'], 'otuz iki' -> ['32'], 'üçlü' -> ['3']; other words stay."""
    split, got, at = [], [], 0
    for w in words:
        stem = re.match(r'^(\w{2,})l[iu]$', w)
        split.append(stem[1] if stem and _number([stem[1]])[0] is not None else w)
    while at < len(split):
        n, used = _number(split[at:])
        got.append(split[at] if n is None else str(n))
        at += used or 1
    return got


_POWER = re.compile(r'^([+\-−])\s?(\d{1,2})(?:[.,](\d{1,2}))?\s?(?:d|dpt|numara|derece)?$', re.IGNORECASE)


def _power(name):
    """'+1.50' -> 1.5, '-0.75' -> -0.75; None when the name is not a number with its sign."""
    m = _POWER.match(name.strip())
    return None if not m else (1 if m[1] == '+' else -1) * (int(m[2]) + int((m[3] or '0').ljust(2, '0')) / 100)


def _said_power(text):
    """'artı bir buçuk', 'eksi iki yirmi beş', '+1.50' -> (sign or 0, 1.5); None when it is no number."""
    words = fold(text).split()
    sign = 1 if words[:1] == ['arti'] or str(text).strip().startswith('+') else -1 if words[:1] == ['eksi'] or re.match(r'\s*[-−]', str(text)) else 0
    half = 'bucuk' in words
    figures = [w for w in _figures([w for w in words if w not in ('arti', 'eksi', 'bucuk', 'nokta', 'virgul', 'derece', 'numara', 'sifir') and w not in _TAIL_WORDS])]
    if 'sifir' in words[:2]:
        figures.insert(0, '0')
    if not 1 <= len(figures) <= 2 or not all(f.isdigit() for f in figures) or (half and len(figures) > 1):
        return None
    return sign, int(figures[0]) + (0.5 if half else int(figures[1].ljust(2, '0')[:2]) / 100 if len(figures) > 1 else 0)


def choose_option(text, names):
    """Beden, renk ya da numara seçimi -> sıra (0'dan); hiçbirine ya da birden çoğuna uyuyorsa None."""
    powers = [_power(name) for name in names]
    if any(p is not None for p in powers) and _said_power(text):
        sign, value = _said_power(text)                    # glasses: plus or minus is never guessed
        hits = [n for n, p in enumerate(powers) if p is not None and abs(p) == value and (p == 0 or sign == (1 if p > 0 else -1))]
        return hits[0] if len(hits) == 1 else None
    words = [w for w in fold(text).split() if w not in _OPTION_NOISE]
    if not words or len(words) > 4:
        return None
    if len(words) == 1:
        place = next((n for n, stem in enumerate(_ORDINALS) if words[0].startswith(stem)), None)
        place = 0 if words[0] in ('ilk', 'ilki', 'ilkini') else len(names) - 1 if words[0].startswith('sonuncu') else place
        if place is not None:
            return place if place < len(names) else None
    number, used = _number(words)
    said = str(number) if number and used == len(words) else ' '.join(words)
    folded = [_size(fold(name)) for name in names]
    for want in (_size(said), _SIZE_SOUNDS.get(said), _SIZE_WORDS.get(said)):
        hits = [n for n, name in enumerate(folded) if want and name == want]
        if len(hits) == 1:
            return hits[0]
    for want in (said.split(), _figures(words)):
        hits = [n for n, name in enumerate(folded) if all(w in name.split() for w in want)]
        if len(hits) == 1:
            return hits[0]
    return None


# --- what the page says ---------------------------------------------------------------------------------------------
def money(text):
    """'1.249,90 TL' -> 1249.9; sayı yoksa None."""
    m = re.search(r'\d[\d.,]*', str(text or ''))
    if not m:
        return None
    s = m.group().rstrip('.,')
    if ',' in s and '.' in s:
        s = s.replace('.', '').replace(',', '.') if s.rfind(',') > s.rfind('.') else s.replace(',', '')
    elif ',' in s:
        s = s.replace(',', '.') if re.search(r',\d{1,2}$', s) and s.count(',') == 1 else s.replace(',', '')
    elif re.fullmatch(r'\d{1,3}(?:\.\d{3})+', s):
        s = s.replace('.', '')
    try:
        return round(float(s), 2)
    except ValueError:
        return None


_AMOUNT = re.compile(r'(?:₺|TL|\$|€)?\s*\d[\d.,]*\s*(?:₺|TL|TRY|\$|€)?', re.IGNORECASE)
_TOTAL_WORDS = (r'\b(?:odenecek (?:toplam )?(?:tutar|miktar)|odenecek toplam|total to pay|amount due|order total)\b',
                r'\b(?:genel toplam|siparis toplami|grand total)\b', r'^(?:sepet toplami|toplam(?: tutar)?|total(?: price)?)\b')
_NOT_TOTAL = re.compile(r'\b(?:ara|sub|alt|indirim\w*|kazanc\w*|kdv|kargo|urun(?:ler)?|adet|puan|taksit\w*|tax|discount|shipping)\b')


def total_of(text):
    """Sayfada ödenecek toplam: "ödenecek" > "genel toplam" > "toplam"; sayı aynı satırda ya da hemen altta."""
    lines = [ln.strip() for ln in str(text or '').replace('\t', '\n').split('\n') if ln.strip()]
    for pattern in _TOTAL_WORDS:
        found = []
        for n, line in enumerate(lines):
            amount = [m for m in _AMOUNT.finditer(line) if money(m.group()) is not None]
            label = fold(line[:amount[-1].start()] if amount else line)
            if not re.search(pattern, label) or _NOT_TOTAL.search(fold(line)) or len(label) > 60:
                continue
            value = amount[-1].group() if amount else ''
            if not amount and n + 1 < len(lines) and _AMOUNT.fullmatch(lines[n + 1]):
                value = lines[n + 1]
            if money(value) is not None:
                found.append(money(value))
        if found:
            return found[-1]
    return None


def shipping_of(text):
    lines = [ln.strip() for ln in str(text or '').replace('\t', '\n').split('\n') if ln.strip()]
    for n, line in enumerate(lines):
        if re.match(r'^(?:kargo(?: ucreti| tutari)?|teslimat ucreti|shipping)\b', fold(line)):
            amount = [m.group() for m in _AMOUNT.finditer(line) if money(m.group()) is not None] or (
                [lines[n + 1]] if n + 1 < len(lines) and _AMOUNT.fullmatch(lines[n + 1]) else [])
            if amount:
                return money(amount[-1])
    return None


_PRICED = re.compile(r'(?:₺|TL|\$|€)\s*\d[\d.,]*|\d[\d.,]*\s*(?:₺|TL|TRY|\$|€)|\b\d[\d.,]*[.,]\d{2}\b', re.IGNORECASE)      # not "(1 ürün)"
_GOODS_SUM = r'^(?:ara toplam|alt toplam|sub ?total|urun(?:ler|un|lerin)? (?:toplami?|tutari?)|sepet (?:tutari?|toplami?)|items? (?:sub ?)?total)\b'
_FEE = r'\b(?:kargo|teslimat|shipping|delivery|hizmet|paketleme|poset|sigorta|kdv|vergi|tax|fee|bedeli)\b'
_LESS = r'\b(?:indirim\w*|kupon\w*|kazanc\w*|discount|coupon)\b'


def _sums(text, pattern):
    """The amounts of the lines whose own short label matches: on the line itself or right under it."""
    lines, found = [ln.strip() for ln in str(text or '').replace('\t', '\n').split('\n') if ln.strip()], []
    for n, line in enumerate(lines):
        amounts = list(_PRICED.finditer(line))
        label = fold(line[:amounts[-1].start()] if amounts else line)
        if len(label.split()) <= 6 and re.search(pattern, label):
            value = amounts[-1].group() if amounts else lines[n + 1] if n + 1 < len(lines) and _PRICED.fullmatch(lines[n + 1]) else ''
            found += [money(value)] if value else []
    return found


def only_ours(text, goods):
    """Whether the sum in the cart is that of `goods` (price × count) alone: True, False, or None when it cannot be told. A cart
    holds more than this order put there exactly when its sum says so; the rows themselves may be drawn without a word."""
    total, sums = total_of(text), _sums(text, _GOODS_SUM)
    if not goods or total is None and not sums:
        return None
    less, fees = _sums(text, _LESS), _sums(text, _FEE)[:6]
    fits = all(abs(s - goods) < 0.006 or any(abs(s - d - goods) < 0.006 for d in less) for s in sums)
    if total is None:
        return fits
    over = [sum(some) for n in range(len(fees) + 1) for some in itertools.combinations(fees, n)]       # what stands on the page as a fee
    return abs(total - goods) < 0.006 or fits and any(abs(total - goods - fee) < 0.006 for fee in over)


_BUTTONS = (
    (None, r'^(?:geri|back|sil|kaldir|vazgec|iptal)\b|alisverise (?:devam|don)|continue shopping|kupon|\bkod\w*\b|giris yap|log ?in|sign in|uye ol\b|'
           r'register|\b(?:google|facebook|apple|twitter) (?:ile|hesab)|(?:with|by) (?:google|facebook|apple)|siparislerim|my orders|'
           r'siparis (?:takip|sorgu)|abone'),
    ('never', r'hemen (?:satin )?al|tek tik|hizli (?:satin )?al|buy (?:it )?now|one click|express|paypal|apple pay|google pay|instant'),
    ('guest', r'uye olmadan|misafir|uyeliksiz|as (?:a )?guest|guest checkout|without (?:an )?account'),
    ('add', r'sepet(?:e|ime) (?:ekle|at)\b|^add to (?:cart|basket|bag)'),
    ('commit', r'^siparisi?(?:mi)? (?:onayla|tamamla|ver|gonder|olustur|bitir)|satin alma\w* (?:tamamla|onayla|bitir)|satin almayi|'
               r'^odeme(?:yi|mi)? (?:yap|tamamla|onayla|bitir)|^ode$|onayla ve (?:ode|bitir|tamamla)|^place (?:the )?order|^confirm(?: order)?$|'
               r'^(?:complete|submit|finish) (?:order|purchase|payment)|^pay(?: now)?$|kart ile ode$|^onayla ve satin al'),
    ('next', r'^(?:devam(?: et)?|ileri|continue|next|proceed\b.*|checkout|go to checkout|sonraki(?: adim)?)$|kaydet(?: ve)? devam|save and continue|'
             r'odeme(?:ye|ye guvenli| adimina| sayfasina) (?:gec|ilerle|git|devam)|teslimat\w* (?:gec|devam)|alisveris(?:i|imi) tamamla|'
             r'sepeti onayla|^satin al$|bu adresi kullan|kaydet ve ilerle|^(?:adresi )?kaydet$|devam et$|^onayla$'),
)


def button_kind(text):
    """'commit' (siparişi verir) | 'next' | 'guest' | 'add' | 'never' | None. 'commit'e "evet"ten önce basılmaz."""
    q = fold(text)
    for kind, pattern in _BUTTONS:
        if re.search(pattern, q):
            return kind
    return None


_FIELDS = (
    ('card', r'\bcc |\bkart (?:no|numara\w*|uzerin\w*|sahib\w*)|\bcard (?:number|holder)|\bcvv\w*|\bcvc\w*|\bcsc\b|guvenlik kodu|son kullanma'),
    ('code', r'\b(?:sms|dogrulama|onay|verification) ?(?:kodu|code)|one time code'),
    ('tc', r'\bt ?c\b.*(?:kimlik|no)|\btckn\b|kimlik no|kimlik numara\w*|\bvatandaslik'),
    ('tax', r'\bvergi\b|\btax\b|\bvat\b'),
    (None, r'kupon|coupon|gift|indirim|bulten|newsletter|\bnot(?:u|unuz)?\b|\bnote|aciklama|sirket|firma|company|\bfax\b|dogum|birth|\bara(?:ma)?$|'
           r'search|address 2|adres(?: satiri)? 2|address line2|opsiyonel|\bcinsiyet|captcha'),
    ('title', r'adres (?:basligi|adi|ismi)|address (?:title|name)|baslik'),
    ('email', r'\be ?posta|\be ?mail|\bmail\b'),
    ('phone', r'\btel\b|telefon|\bgsm\b|\bcep\b|\bphone|\bmobile|tel national'),
    ('zip', r'posta kodu|\bzip\b|postal|postcode'),
    ('country', r'\bulke|\bcountry'),
    ('district', r'\bilce|\bdistrict|address level2|\bcounty'),
    ('hood', r'\bmahalle|neighbo|\bsemt|address level3'),
    ('state', r'\bstate\b|\bprovince\b|\bregion\b'),
    ('city', r'\bil\b|\bsehir|\bcity\b|address level1|\biliniz'),
    ('full', r'ad(?:iniz|i)? (?:ve )?(?:soyad|soyisim)\w*|isim soyisim|full ?name|teslim alacak|alici adi|^name$|^cc-name$'),
    ('last', r'soyad\w*|soyisim|last ?name|family ?name|surname'),
    ('first', r'^(?:ad|adi|adiniz|isim|isminiz)$|first ?name|given ?name|^ad\b'),
    ('street', r'\badres\w*|address line1|\baddress(?: 1)?\b|\bstreet|\bsokak'),
)


def field_kind(f):
    """Bir form alanının ne istediği (adres anahtarı ya da 'card', 'code', 'tc', 'tax', 'password'); bilinmiyorsa None."""
    if f.get('type') == 'password':
        return 'password'
    split = re.sub(r'([a-z])([A-Z])', r'\1 \2', f"{f.get('name', '')} | {f.get('id', '')}")
    texts = [f.get('auto', '').replace('-', ' '), f.get('label', ''), f.get('hint', ''), split.replace('_', ' ')]
    for text in texts:
        for part in str(text).split('|'):
            q = fold(part)
            if not q or q in ('on', 'off'):
                continue
            for kind, pattern in _FIELDS:
                if re.search(pattern, q):
                    return kind
    return None


# --- the set-up -----------------------------------------------------------------------------------------------------
ADDRESS_KEYS = {'title': 'adres adı (Ev, İş)', 'first': 'ad', 'last': 'soyad', 'phone': 'cep telefonu', 'email': 'e-posta',
                'city': 'il', 'district': 'ilçe', 'hood': 'mahalle', 'street': 'cadde, sokak, kapı ve daire no', 'zip': 'posta kodu'}
_OPTIONAL = ('zip', 'hood')


def check_address(address):
    """Eksik ya da yanlış alanların adları (boş liste: tamam)."""
    a = {k: str(v or '').strip() for k, v in dict(address or {}).items()}
    bad = [k for k in ADDRESS_KEYS if k not in _OPTIONAL and not a.get(k)]
    if 'phone' not in bad and len(re.sub(r'\D', '', a['phone'])) not in (10, 11, 12):
        bad.append('phone')
    if 'email' not in bad and not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', a['email']):
        bad.append('email')
    return bad


def read_config(section):
    """connectors.json'daki "shop" bölümü -> (mağazalar, üst sınır); yanlışsa ValueError."""
    sites = []
    for s in (section or {}).get('sites') or ():
        name, url = str(s.get('name') or '').strip(), str(s.get('url') or '').strip()
        where = urllib.parse.urlsplit(url)
        local = where.hostname in ('127.0.0.1', 'localhost')
        if not name or not where.hostname or where.username or (where.scheme != 'https' and not (local and where.scheme == 'http')):
            raise ValueError(f'mağaza yanlış: {name or "adsız"} (https adresi gerekli)')
        search = str(s.get('search') or '')
        if search and ('{q}' not in search or urllib.parse.urlsplit(search).netloc != where.netloc):
            raise ValueError(f'{name}: arama adresi aynı sitede olmalı ve {{q}} içermeli')
        sites.append({'name': name[:40], 'url': url, 'search': search})
    if not sites:
        raise ValueError('mağaza yok')
    try:
        limit = float(section.get('max_total', MAX_TOTAL))
    except (TypeError, ValueError):
        raise ValueError('max_total sayı olmalı') from None
    if not 0 < limit <= 100000:
        raise ValueError('max_total 0 ile 100000 arasında olmalı')
    return sites, limit


def write_private(path, data):
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix='.yeni-')      # mkstemp: 0600
    with os.fdopen(fd, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


# --- one order in the browser ---------------------------------------------------------------------------------------
class Stop(Exception):
    """The order cannot go on; `kind` picks the sentence said (STOPS)."""

    def __init__(self, kind, detail=''):
        super().__init__(kind)
        self.kind, self.detail = kind, detail


@dataclass
class Summary:
    product: str
    count: int
    total: float
    shipping: float = None
    pay: str = ''
    consents: list = field(default_factory=list)
    button: int = -1
    picked: str = ''                 # 'Beden M, Renk Siyah'
    note: str = ''                   # what of it the shop chose, not the person


@dataclass
class Pick:
    """One thing the product page wants chosen: a drop-down list, round buttons, a row of buttons, links or pictures."""
    label: str
    how: str                         # 'set' (list) | 'check' (round button) | 'click' (button, link, picture) | 'info' (only said)
    options: list                    # what can be had now: (number of the element, value, text)
    chosen: str = ''
    unread: int = 0                  # options that are there but have no name to read out
    words: tuple = ()                # what stands in front of it ("Lütfen renk seçiniz" belongs to it)

    @property
    def family(self):
        return _family(self.label)


_WALL = re.compile(r'robot olmadiginiz|are you (?:a )?(?:human|robot)|verify you are human|access denied|erisim(?:iniz)? engellendi|'
                   r'olagan disi trafik|unusual traffic|checking your browser')
_DONE = re.compile(r'siparis\w* (?:basariyla )?(?:alindi|aldik|olusturuldu|tamamlandi|onaylandi)|siparisinizi aldik|order (?:has been|was|is) \w*'
                   r' ?(?:processed|placed|received|confirmed)|thank you for your (?:order|purchase)|siparisiniz icin tesekkur')
_BANK = re.compile(r'3 ?d secure|sms\b.*(?:kod|sifre)|dogrulama kodu|tek kullanimlik (?:sifre|kod)|verification code')
_ORDER_NO = re.compile(r'(?:sipari[şs]\s*(?:numaran[ıi]z|numaras[ıi]|no|kodu)|order\s*(?:number|no|id))\s*[:#]?\s*([A-Z0-9][A-Z0-9-]{3,24})', re.IGNORECASE)
_ADDED = re.compile(r'eklendi|added to|sepete git|sepetinizde|view cart')
_COD = re.compile(r'\bkapida\b|cash on delivery|\bcod\b')
_SAVED_CARD = re.compile(r'(?:\*{2,}|•{2,}|x{4,})\s*(\d{4})\b', re.IGNORECASE)
_PAY_WORD = re.compile(r'\bkart\b|\bkredi\b|havale|\beft\b|kapida|\bcard\b|cash|paypal|cuzdan|wallet|cheque|check money|purchase order|\bode')
_CONSENT = re.compile(r'sozlesme|on bilgilendirme|okudum|kosullari|sartlari|terms|agree')
_ADVERT = re.compile(r'kampanya|ticari elektronik|elektronik ileti|haberdar|bulten|newsletter|reklam|sms almak|iletisim izni|promotion|marketing')
# What names a row of options. The page script gets the same patterns (Flow.look): plain regular expressions on folded text.
# Only the bare heading counts ("Koku", "Koku seçin", "Yüzük ölçüsü"): "Hoş kokulu", "Büyük boy" and "Rengi solmaz" praise the product.
_BARE = (r'(?:beden(?:ler|leri|iniz)?|renk(?:ler|leri)?|numara(?:lar|niz)?|size|sizes|colou?rs?|secenek(?:ler|leri)?|model(?:ler|leri)?|boy(?:lar|ut|utlar)?|'
         r'ebat(?:lar)?|olcu(?:ler|nuz)?|hacim|koku(?:lar)?|aroma(?:lar)?|tat|lezzet|cesit(?:ler|leri)?|kapasite|hafiza|gramaj|desen(?:ler)?|varyant(?:lar)?|variants?|'
         r'flavou?rs?|scents?|capacity|storage|volume|pattern|uzunluk|genislik|kalinlik|length|width|yas|ages?|tip(?:ler)?|tur|types?|yon|taraf|side|derece|'
         r'diyoptri|power|malzeme|materyal|material|kumas|paket(?:ler)?|packs?|kalip|kesim|fit|style|stil)')
_OWN = (r'(?:bedeni|rengi|numarasi|secenegi|modeli|boyu|boyutu|ebadi|ebati|olcusu|hacmi|kokusu|aromasi|tadi|lezzeti|cesidi|kapasitesi|hafizasi|gramaji|deseni|'
        r'varyanti|uzunlugu|genisligi|kalinligi|yasi|tipi|turu|yonu|tarafi|derecesi|malzemesi|kumasi|kalibi|kesimi|size|colou?r|length|width|type|material|pack|power)')
_TITLE = (rf'^(?:(?:\d+|diger|farkli|mevcut|tum|other|available|select|choose|lutfen|bir|an?|your) ){{0,3}}(?:{_BARE}|(?:\w+ ){{0,2}}{_OWN})(?: {_BARE})?'
          r'(?: (?:araligi|grubu|options?|sec|secin|seciniz|secenekleri|secenegi|secenek|secimi|alternatifleri))*$')
_IS_TITLE = re.compile(_TITLE)
_VARIANT = re.compile(rf'\b(?:{_BARE}|{_OWN})\b')
# "Seçiniz ▾", "Kordon seçin", "Please select": something wants to be chosen, whatever draws it
_ASK = r'^(?:lutfen )?(?:\w+ ){0,3}(?:secin(?:iz)?|sec|belirleyin(?:iz)?|seciminizi yapin(?:iz)?|secim yapin(?:iz)?)$|^(?:please )?(?:select|choose)(?: (?:an?|your|the))?(?: \w+){0,2}$'
_IS_ASK = re.compile(_ASK)
_SMALL = r'^(?:en )?(?:kucuk|buyuk|orta|mini|midi|maxi|jumbo|ekonomik|standart|normal)\b'        # one of the choices, not the name of a measure
_NOT_HEAD = re.compile(rf'{_SMALL}|'
                       r'\b(?:urun|model|stok|siparis|telefon|barkod|seri|musteri|takip|parti|vergi|hat|parca|adres|kapi) (?:numara\w*|no|kod\w*)\b|'
                       r'\b(?:manken\w*|modelin|odeme|taksit|teslimat|kargo|iade|hediye|satici|garanti|puan|siralama|iletisim|filtre\w*|montaj|fatura|adres\w*|kurulum|video)\b|'
                       r'^(?:one|free|her|tek|standart) ')
_GUIDE = r'\b(?:tablo\w*|rehber\w*|kilavuz\w*|guide|chart|bulucu|hesapla\w*)\b|\bbedenimi\b'
_ONE_SIZE = r'(?:[2-5]?x{0,4}[sl]|m|2[0-9]|3[0-9]|4[0-9]|5[0-9]|6[0-4])(?: 5)?'
_UNIT_LIKE = r"^\d+(?: \d)? ?(?:ml|cl|l|lt|litre|g|gr|gram|kg|mm|cm|m|mt|metre|gb|tb|adet|parca|paket|l[iu])$"
_SIZE_LIKE = rf"^{_ONE_SIZE}(?: {_ONE_SIZE})?$|{_UNIT_LIKE}"
# The word before a measure ("Net ağırlık", "Uzunluk"), as a label of a value and never of a colour or a scent
_MEASURE = (r'^(?:(?:net|brut|toplam|urun|paket|kutu|ic|dis) )*(?:hac[im]\w*|gramaj\w*|agirli\w*|uzunlu\w*|genisli\w*|yuksekli\w*|derinli\w*|kalinli\w*|cap(?:i)?|en(?:i)?|'
            r'boy(?:u|ut\w*)?|ebat\w*|ebadi|olcu\w*|kapasite\w*|hafiza\w*|miktar\w*|adet|paket\w*|icerik|net|brut|length|width|height|depth|weight|volume|capacity|storage)$|'
            r'^(?:\w+ ){1,3}(?:hacmi|gramaji|agirligi|uzunlugu|genisligi|yuksekligi|derinligi|'
            r'kalinligi|capi|eni|boyu|boyutu|ebadi|olcusu|kapasitesi|hafizasi|miktari|length|width|height|depth|weight|volume|capacity)$')
_OTHER = r'\b(?:benzer|ilgili urun\w*|onerilen\w*|bunlari da|birlikte al\w*|son (?:gezdi\w*|incele\w*|bakt\w*)|cok satan\w*|similar|related|also (?:bought|like\w*|viewed)|recommended)\b'
_NOT_OPTION = re.compile(rf'{_GUIDE}|\b(?:paylas\w*|favori\w*|begen\w*|yorum\w*|soru\w*|degerlendir\w*|incele\w*|ozellik\w*|aciklama\w*|karsilastir\w*|yazdir|'
                         r'buyut|zoom|onceki|sonraki|ileri|geri|prev\w*|next|share|print|wishlist|compare|review\w*|kapat|temizle|magaza\w*|kampanya\w*|'
                         r'liste\w*|haber ver|sat[ıi]ci\w*|detay\w*)\b')
_MORE = re.compile(r'^(?:\+ ?(\d+)(?: \w+)?|(?:ve )?(\d+) (?:renk |beden |secenek )?daha|(?:tumunu?|hepsini?|daha fazla\w*|diger\w*)(?: \w+)?)$')
_NOT_CHOICE = re.compile(r'adet|miktar|\bqty|quantity|taksit|teslimat|kargo|kurye|sirala|\bsort|\bil\b|ilce|sehir|\bcity|mahalle|\bulke|country|\bdil\b|language|'
                         r'para birimi|currency|hediye|magaza|\bsube|\bsaat|tarih|puan|odeme|\bnot\b')
_SOLD = re.compile(r'tukendi|stokta (?:yok|kalmadi|bulunmuyor)|stoklarda yok|temin edilem|satista degil|satisa kapali|gelince haber|out of stock|sold out|'
                   r'currently unavailable')
_ASKS = re.compile(rf'(?:lutfen )?\b(?P<what>{_BARE}|{_OWN})(?: \w+)? (?:secin\w*|seciniz|secmelisin\w*|secmeniz|secimi yap\w*)|'
                   rf'(?:select|choose) (?:a |an |your )?(?P<which>{_BARE})\b')
_ANY_SIZE = re.compile(r'^(?:standart|std|tek (?:beden|ebat|numara|boy)|one size|universal|yok|)$')
_FAMILIES = (('Paket', r'\bpaket|\bpacks?\b'), ('Yaş', r'\byasi?\b|\bages?\b'), ('Beden', r'beden|\bsize|numara|ebat|ebad|olcu|\bboy(?:u|ut\w*|lar)?\b'),
             ('Renk', r'\brenk|\brengi|colou?r'), ('Koku', r'koku|scent'), ('Aroma', r'aroma|\btat\b|\btadi\b|lezzet|flavou?r'), ('Hacim', r'haci?m|volume'),
             ('Kapasite', r'kapasite|capacity|hafiza|storage'), ('Desen', r'desen|pattern'), ('Yön', r'\byonu?\b|\btarafi?\b|\bside\b'),
             ('Derece', r'\bderece|diyoptri|\bpower\b'), ('Malzeme', r'malzeme|materyal|material|\bkumasi?\b'), ('Kalıp', r'\bkali[pb]|\bkesimi?\b|\bfit\b'),
             ('Tip', r'\btip(?:i|ler)?\b|\bturu?\b|\btypes?\b'))
_KNOWN = tuple(name for name, _pattern in _FAMILIES)
# Without anything to click under it: a missing size stops the order, "Malzeme" and "Tip" are most often only a line of the description.
_NEEDED = ('Beden', 'Renk', 'Koku', 'Aroma', 'Hacim', 'Kapasite', 'Desen', 'Yaş', 'Yön', 'Derece')
_MEASURES = re.compile(r'^(?:urun )?(?:olculer\w*|boyutlar\w*|ebatlar\w*)$')          # "Ölçüler" and a drawing
_COLOURS = re.compile(r'^(?:(?:acik|koyu|buz|gece|petrol|bebek) )?(?:siyah|beyaz|gri|antrasit|lacivert|mavi|kirmizi|bordo|yesil|haki|sari|hardal|turuncu|pembe|pudra|mor|lila|'
                      r'kahve(?:rengi)?|kahverengi|bej|krem|ekru|vizon|altin|gumus|fume|mint|turkuaz|black|white|gr[ae]y|blue|navy|red|green|yellow|pink|brown|beige)$')
_CART_SAYS = re.compile(r'(?:^|[\n\t,;|/(])\s*([^\W\d_][^\n\t:,;|/()]{0,29}?)\s*:\s*([^\n\t,;|/()]{1,30})')
_ALL_OF_IT = (r'\b(?:tum\w*|butun|hepsi\w*|secili\w*|bosalt\w*|temizle\w*|all|every\w*|empty|clear|'
              r'urunler\w*|items|products|(?:[2-9]|\d\d+|iki|uc|dort|bes) (?:adet )?urun\w*)\b')
_REMOVE = (r'^(?:urunu )?(?:sil|kaldir|cikar|sepetten (?:cikar|sil|kaldir)|remove(?: item)?|delete)$|'       # and with the product's name, for screen readers
           rf'^(?!.*{_ALL_OF_IT}).{{1,80}} (?:urununu (?:sepet(?:im|iniz)?den )?|sepet(?:im|iniz)?den )(?:sil|kaldir|cikar)$|^(?!.*{_ALL_OF_IT})remove .{{1,80}} from (?:your |the )?(?:cart|basket|bag)$')
_SURE = r'^(?:evet(?: (?:sil|kaldir|cikar))?|sil|kaldir|cikar|onayla|tamam|yes(?: remove)?|remove|delete|ok)$'
# The browser's own question after "Kaldır" (window.confirm): yes only to taking that one thing out.
_ASKS_SURE = re.compile(r'\b(?:sil|kaldir|cikar)\w*|\bemin mi|\b(?:remove|delete|are you sure)\b')
_ASKS_MORE = re.compile(rf'{_ALL_OF_IT}|\b(?:favori|liste|hesab|hesap|adres|uyelik|kupon|wish|account)\w*')


def sure_of_one(text):
    """A question of the browser that may be answered yes while ours is being taken out: about one thing, never "ürünleri"."""
    return bool(_ASKS_SURE.search(fold(text))) and not _ASKS_MORE.search(fold(text))


_EMPTY_CART = re.compile(r'sepet\w* (?:\w+ ){0,3}bos\b|sepet\w* (?:\w+ ){0,2}urun (?:yok|bulunm\w+|bulunamadi)|cart is (?:currently )?empty|empty cart')
_ELSEWHERE = (r'youtube|youtu be|vimeo|dailymotion|doubleclick|googletagmanager|googlesyndication|google com maps|maps google|facebook|instagram|criteo|hotjar|'
              r'recaptcha|hcaptcha|turnstile')       # videos, maps and adverts: no size is chosen there
PAGE_WORDS = {'title': _TITLE, 'ask': _ASK, 'guide': _GUIDE, 'size': _SIZE_LIKE, 'other': _OTHER, 'add': dict((k, v) for k, v in _BUTTONS if k)['add'],
              'remove': _REMOVE, 'sure': _SURE, 'all': _ALL_OF_IT, 'elsewhere': _ELSEWHERE, 'unit': _UNIT_LIKE, 'measure': _MEASURE, 'small': _SMALL}


def _family(label):
    """'Numara' ve 'Beden' aynı şeyi sorar: 'Beden'; bilinmeyen bir ad olduğu gibi kalır."""
    q = fold(label)
    return next((name for name, pattern in _FAMILIES if re.search(pattern, q)), label or 'Seçenek')


def _is_head(text):
    q = fold(text)
    return bool(_IS_TITLE.search(q)) and not _NOT_HEAD.search(q)


def _pick_name(label):
    """'Renk: Siyah', 'Beden * Seçiniz' -> 'Renk', 'Beden'."""
    label = re.sub(r'^\s*(?:lütfen\s+)?(?:bir\s+)?', '', label, flags=re.IGNORECASE)
    return re.split(r'\s*(?::|\*|▾|▼|\b[Ss][Ee][Çç](?:[İi][Nn]\w*)?\b)', label.strip(), maxsplit=1)[0].strip()[:40] or 'Seçenek'


def _value(text, name=''):
    """The value beside the heading `name`; '' when it is only an invitation to choose, or another heading. "Beden: Yok" and
    "Renk: Yok" say that none is chosen; "Koku: Yok" says what the product is."""
    text = re.sub(r'^-(?!\d)|-$', '', ' '.join(str(text or '').split()).strip(' :*')).strip(' :*')
    q = fold(text)
    return '' if len(q.split()) > 4 or q in ('yok', 'hicbiri', 'mevcut degil') and _family(name) in ('Beden', 'Renk') or _PLACEHOLDER.match(q) or re.search(_GUIDE, q) or _NOT_OPTION.search(q) or _is_head(text) or _AMOUNT.fullmatch(text) and (
        'TL' in text or '₺' in text) else text


def _head(group):
    """(name of the row, the value standing beside that name); ('', '') if the words before it name nothing."""
    name = _pick_name(group['label'])
    if group['label'] and len(name) <= 30 and _is_head(name):
        return name, _value(group['label'].partition(':')[2], name)
    for n, text in enumerate(group['near'][:4]):
        name = _pick_name(text)
        if _is_head(name):
            return name, _value(text.partition(':')[2] or ' '.join(reversed(group['near'][:n])), name)
    return '', ''


def _key(name):
    """An option's name to compare: as fold(), but "+1.50" and "-1.50" stay two different lenses."""
    m = _POWER.match(str(name or '').strip())
    return ('arti ' if m and m[1] == '+' else 'eksi ' if m else '') + fold(name)


def _names(options, row=''):
    """The options' names without price, "tükendi", the word of their own row ("2-3 Yaş" under "Yaş") and the words they all
    share ("Pamuklu Çorap Siyah", "... Bej" -> Siyah, Bej)."""
    names = []
    for text in options:
        text = re.sub(r'(?:₺|\$|€)\s*\d[\d.,]*|\d[\d.,]*\s*(?:TL|TRY|₺|\$|€)', ' ', text)
        text = re.sub(r'\b(?:tükendi|stokta yok|sold out)\b', ' ', text, flags=re.IGNORECASE)
        names.append(text.split())
    own = fold(row).split()[:1]
    if own and all(len(w) > 1 and fold(w[-1]) == own[0] for w in names if w):
        names = [w[:-1] for w in names]
    long = [w for w in names if w]
    if len(long) > 1 and max(map(len, long)) > 1:
        for end in (0, -1):                    # a unit stays: "64 GB", "128 GB"
            while all(len(w) > 1 for w in long) and len({fold(w[end]) for w in long}) == 1 and (end == 0 or len(long[0][end]) > 3):
                for w in long:
                    del w[end]
    return [re.sub(r'^-(?!\d)|-$', '', ' '.join(w)[:40].strip(' :,')).strip() for w in names]      # "-1.50" keeps its sign


_PLACEHOLDER = re.compile(r'^(?:(?:\w+ )?sec(?:in\w*)?|lutfen sec\w*|please select|select\b.*|choose\b.*|'
                          r'(?:\w+ ){0,3}(?:sec|belirle|belirt|gir)me(?:di|mis)(?:n|niz|siniz)|(?:lutfen )?(?:\w+ ){0,2}(?:belirle|belirt|isaretle|gir)y?in(?:iz)?|'
                          r'(?:\w+ )?secim\w* (?:bekleniyor|bekliyor|gerekli|gerekiyor)|(?:\w+ ){0,2}secim yapma(?:di|mis)(?:n|niz|siniz)|secilen \w+ yok|'
                          r'(?:\w+ ){0,2}(?:secilmedi|secilmemis(?:tir)?|secili degil|sec(?:im|ilen) (?:yapilma(?:di|mis(?:tir)?)|yok)|belirtilme(?:di|mis(?:tir)?)|'
                          r'belirlenme(?:di|mis(?:tir)?)|girilme(?:di|mis(?:tir)?))|(?:\w+ )?(?:not (?:yet )?(?:selected|chosen|specified)|none selected|no selection|unselected)|)$')


class Flow:
    """The rules, step by step, on one shop. Raises Stop; never presses a 'commit' button before finish()."""

    def __init__(self, browser, site, address, stopped=lambda: False):
        self.browser, self.site, self.address, self.stopped = browser, site, address, stopped
        self.host = urllib.parse.urlsplit(site['url']).netloc
        self.filled, self.member = False, False
        self.basket = None           # how many things were in the shop's cart before this order (None: nobody can say)
        self.added = None            # {'name', 'count', 'price'} this order put there and has not bought: only this may be taken out again
        self.left = None             # the same of an earlier order that ended without a "hayır" (CART_FILE)
        self.keep = lambda own: None

    # reading and acting
    def look(self, cards=False, row=None):
        if self.stopped():
            raise Stop('stopped')
        page = self.browser.wait(PAGE_JS, {'cards': cards, 'row': row, 'words': PAGE_WORDS}, timeout=10)
        text = fold(page.get('text'))
        if urllib.parse.urlsplit(page['url']).netloc != self.host:
            raise Stop('away')
        if _WALL.search(text) or any(re.search(r'recaptcha|hcaptcha|turnstile|captcha', f) for f in page.get('frames', ())):
            raise Stop('wall')
        page['fold'] = text
        return page

    def settle(self, cards=False, limit=4.0, row=None):
        """The page once it has stopped changing (two equal looks, 120 ms apart)."""
        deadline, last = time.monotonic() + limit, None
        while True:
            page = self.look(cards, row)
            sign = (page['url'], page.get('text'), [(f['i'], f['checked'], len(f['options'])) for f in page.get('fields', ())],
                    [(b['i'], b['off']) for b in page.get('buttons', ())],
                    [(o['i'], o['on'], o['off']) for g in page.get('groups', ()) for o in g['options']])
            if (sign == last and page.get('ready') != 'loading') or time.monotonic() > deadline:
                return page
            last = sign
            time.sleep(0.12)

    def until(self, ready, limit=6.0):
        """The settled page as soon as `ready(page)`; the last look when it never is (a script still drawing it)."""
        deadline = time.monotonic() + limit
        while True:
            page = self.settle()
            if ready(page) or time.monotonic() > deadline:
                return page
            time.sleep(0.15)

    def act(self, act, i, value=None):
        return self.browser.call(PAGE_JS, {'act': act, 'i': i, 'value': value})

    def press(self, button, page):
        """Click and wait until the page is another one (address, text, fields or buttons)."""
        before = (page['url'], page.get('text'), [f['i'] for f in page.get('fields', ())], [b['i'] for b in page.get('buttons', ())])
        self.act('click', button['i'])
        deadline = time.monotonic() + 6
        while time.monotonic() < deadline:
            time.sleep(0.08)
            now = self.look()
            if before != (now['url'], now.get('text'), [f['i'] for f in now.get('fields', ())], [b['i'] for b in now.get('buttons', ())]):
                return self.settle()
        return None

    @staticmethod
    def buttons(page, kind):
        return [b for b in page.get('buttons', ()) if button_kind(b['text']) == kind]

    # 1. search
    def search(self, query):
        if self.site.get('search'):
            self.browser.goto(self.site['search'].replace('{q}', urllib.parse.quote_plus(query)))
        else:
            self._search_box(query)
        deadline = time.monotonic() + 8
        while True:
            page = self.settle(cards=True)
            items = self._items(page, query)
            if items or time.monotonic() > deadline or re.search(r'bulunamadi|sonuc yok|no (?:products|results)|did not match', page['fold']):
                return items
            time.sleep(0.2)

    def _search_box(self, query):
        self.browser.goto(self.site['url'])
        def find(page):
            return next((f for f in page.get('fields', ()) if f['type'] in ('search', 'text') and re.search(
                r'\bara\b|arama|aramis|search|kelime|\bq\b|urun', fold(' '.join((f['label'], f['hint'], f['name'], f['id']))))), None)
        page = self.until(find)
        box = find(page)
        if box is None:
            raise Stop('lost', 'arama kutusu')
        self.act('set', box['i'], query)
        self.browser.press_enter(box['i'])
        old = page['url']
        self.browser.wait('(old) => location.href !== old && document.readyState !== "loading"', old, timeout=6)
        now = urllib.parse.urlsplit(self.look()['url'])
        for name, value in urllib.parse.parse_qsl(now.query):
            if value == query:       # next time straight to the results
                self.site['search'] = (f'{now.scheme}://{now.netloc}{now.path}?{urllib.parse.quote(name)}=' + '{q}')

    @staticmethod
    def _items(page, query):
        stems = [w[:max(4, len(w) - 2)] for w in fold(query).split() if len(w) > 1]
        scored = []
        for n, card in enumerate(page.get('cards') or ()):
            prices = [p for p in map(money, card['prices']) if p]
            name = fold(card['name'])
            hits = sum(any(p.startswith(s) for p in name.split()) for s in stems)
            if prices and hits:
                scored.append((-hits, n, Item(_say_name(card['name']), min(prices), card['url'])))
        scored.sort(key=lambda s: s[:2])
        return [item for score, _n, item in scored if score == scored[0][0]][:5]

    # 2. the product and the cart
    def open(self, item):
        if self.browser.call('() => location.href') != item.url:
            self.browser.goto(item.url)

    def product(self, item):
        """The page of the product; {'page', 'name', 'price', 'picks': [Pick], 'add': button or None, 'asked': {label: text}}."""
        want = [w for w in fold(item.name).split() if len(w) > 2][:3]
        self.until(lambda p: self._add_button(p) and all(w in p['fold'] for w in want))
        return self._read({'name': item.name, 'price': item.price, 'asked': {}})

    def _add_button(self, page):
        return next((b for b in self.buttons(page, 'add') if not b.get('other')), None)

    def _read(self, product):
        """The product page as it is now. Stop: sold out, or something has to be chosen that cannot be read."""
        page = self.until(lambda p: not self._unseen(p, self._picks(p)), limit=2)     # the options may still be on their way
        picks, add, ld = self._picks(page), self._add_button(page), _ld_product(page.get('ld'))
        if 'outofstock' in str(ld.get('availability', '')).lower() or (add is None and _SOLD.search(page['fold'])):
            raise Stop('sold_out')
        name = _say_name(ld.get('name') or page.get('h1') or product['name'])
        banned = next(filter(None, map(not_sold_online, (name, page.get('h1'), product['name']))), '')
        if banned:
            raise Stop('banned', banned)
        unseen = self._unseen(page, picks)
        if unseen:
            raise Stop('unseen', unseen)
        if add is None and not any(p.options for p in picks):
            raise Stop('lost', 'Sepete ekle düğmesi')
        return {**product, 'page': page, 'name': name,
                'price': money(ld.get('price')) or money(page.get('price')) or product['price'], 'picks': picks, 'add': add}

    @staticmethod
    def _picks(page):
        """Sizes, colours ... in the page's own order. What is sold out is left out; what the shop chose itself is `chosen`."""
        found = []
        for f in page.get('fields', ()):
            if f['type'] != 'select' or f.get('other'):
                continue
            q = fold(' '.join((f['label'], f['name'], f['id'])))
            if _NOT_HEAD.search(q) or not (_VARIANT.search(q) or (f.get('zone') and not _NOT_CHOICE.search(q))):
                continue
            options = [(f['i'], v, t) for v, t in f['options'] if v and not _PLACEHOLDER.match(fold(t)) and not _SOLD.search(fold(t))]
            label = f['label'].split('\n')[0]
            for _i, _v, text in options:       # a label around the list holds the options too
                label = label.replace(text, ' ')
            if options or _VARIANT.search(q):
                found.append((f['at'], Pick(_pick_name(label), 'set', options, next((t for _i, v, t in options if v == f['value']), ''))))
        for g in page.get('groups', ()):
            pick = None if g['other'] else Flow._row(g)
            if pick is not None:
                last = found[-1][1] if found else None
                if last is not None and g['tile'] and last.how == 'click' and last.label == pick.label:     # one row on two lines
                    last.options += pick.options
                    last.chosen, last.unread = last.chosen or pick.chosen, last.unread + pick.unread
                else:
                    found.append((g['at'], pick))
        picks = [pick for _at, pick in sorted(found, key=lambda f: f[0])]
        for name, value in Flow._facts(page):  # "Renk: Siyah" and nothing to choose: said in the summary
            if _family(name) in _NEEDED and not any(p.family == _family(name) for p in picks):
                picks.append(Pick(name, 'info', [], value[:40]))
        return picks

    @staticmethod
    def _folded(sign, name):
        """"Beden: M ▾": what else there is, is folded away. A closed part called "Malzeme: Pamuk" only tells."""
        return sign.get('shut') == 'list' or bool(sign.get('shut')) and _family(name) in (*_NEEDED, 'Paket')

    @staticmethod
    def _facts(page):
        """What the page itself says about the product: [('Renk', 'Siyah'), ('Malzeme', 'Pamuk')]."""
        found = []
        for sign in page.get('signs', ()):
            name = _pick_name(sign['text'])
            value = _value(sign['text'].partition(':')[2] or sign['value'], name)
            if value and not sign.get('told') and not Flow._folded(sign, name) and _is_head(name):
                found.append((name, value))
        return found

    @staticmethod
    def _row(g):
        """One row of buttons, links or pictures as a Pick; None if it is not something to choose."""
        kept = [o for o in g['options'] if g['radio'] or not (button_kind(o['text']) or _NOT_OPTION.search(fold(o['text'])))]
        more = [_MORE.match(fold(o['text']) if '+' not in o['text'] else o['text'].strip()) for o in kept]
        if sum(m is not None for m in more) > 1:          # "+1" "+2": lenses, not "one more"
            more = [None if m is not None and m[1] else m for m in more]
        unread = g['more'] + sum(int(m[1] or m[2] or 1) for m in more if m)
        kept = [o for o, m in zip(kept, more) if not m and not (o['text'] and _PLACEHOLDER.match(fold(o['text'])))]
        name, value = _head(g)
        sizes = [o for o in kept if re.search(_SIZE_LIKE, fold(o['text']))]
        clear = [fold(o['text']) for o in kept]
        if not name and len(kept) > 1 and g.get('zone') and not g['tile']:     # buttons with nothing in front that names them
            lead = _pick_name(g.get('lead', ''))
            if all(re.fullmatch(_ONE_SIZE + f'(?: {_ONE_SIZE})?', t) for t in clear):
                name = 'Beden'
            elif all(_COLOURS.match(t) for t in clear):
                name = 'Renk'
            elif len(sizes) == len(kept):
                name = 'Seçenek'
            elif not all(re.fullmatch(r'\d*', t) for t in clear) and re.fullmatch(r"[^\W\d_][\w' ]{0,28}", lead) and lead != 'Seçenek' and \
                    len(lead.split()) <= 2 and not _NOT_OPTION.search(fold(lead)) and not _NOT_CHOICE.search(fold(lead)) and not _NOT_HEAD.search(fold(lead)):
                name = lead                                                    # "Sap" before [Ahşap] [Kauçuk]
            elif g['radio'] or sum(o['on'] for o in kept) == 1:
                name = '' if any(_NOT_CHOICE.search(t) or _PAY_WORD.search(t) for t in clear) else 'Seçenek'
        if not name and g['tile'] and kept:
            hint = {_family(t) for t in fold(re.sub(r'([a-z])([A-Z])', r'\1 \2', g['hint']).replace('_', ' ').replace('-', ' ')).split()
                    if re.match(r'(?:renk|colou?r|swatch|beden|size|varyant|variant)', t)}
            if len(sizes) == len(kept) > 1:
                name = 'Beden' if all(re.fullmatch(_ONE_SIZE + f'(?: {_ONE_SIZE})?', fold(o['text'])) for o in sizes) else 'Seçenek'
            elif len(kept) > 1 and hint:
                name = 'Renk' if hint & {'Renk', 'swatch'} else 'Beden' if 'Beden' in hint else 'Seçenek'
        if not name or not (kept or unread):
            return None
        named = [f"{o['lead']} {o['text']}" for o in kept] if kept and all(o.get('lead') for o in kept) else _names([o['text'] for o in kept], name)
        twice = {_key(n) for n in named if sum(_key(m) == _key(n) for m in named) > 1}
        on = [n for n, o in zip(named, kept) if o['on'] and n and _key(n) not in twice]
        good = [(o['i'], o['href'] or True, n) for n, o in zip(named, kept) if n and _key(n) not in twice and not o['off']]
        unread += sum(1 for n, o in zip(named, kept) if (not n or _key(n) in twice) and not o['off'])
        chosen = on[0] if len(on) == 1 else ''
        if not chosen and value:               # "Renk: Siyah" over pictures, or before links to the other colours
            chosen = next((n for n in named if _key(n) == _key(value)), value)
        if g['tile'] and value and len(good) + unread <= 1 and not on:
            return None                        # "Renk: Siyah" and one link after it: a word about the product
        if g['tile'] and chosen and not any(_key(t) == _key(chosen) for _i, _v, t in good) and not any(_key(n) == _key(chosen) for n in named):
            good.insert(0, (-1, True, chosen))
        return Pick(name, 'check' if g['radio'] else 'click', good, chosen, unread, words=(g['label'], g.get('lead', ''), *g['near'][:2]))

    @staticmethod
    def _unseen(page, picks):
        """What has to be chosen on this page but cannot be read out ('Beden', 'Renk' ...), or ''."""
        blind = next((p for p in picks if p.unread and not any(i >= 0 for i, _v, _t in p.options)), None)
        if blind is not None:
            return blind.label
        have, rows = {p.family for p in picks}, {p.family for p in picks if p.how != 'info'}
        before = ' | '.join(fold(w) for p in picks for w in p.words)
        one = bool(re.search(r'\b(?:tek|standart) (?:beden|ebat)|\bone size\b', page['fold']))
        for sign in page.get('signs', ()):
            q, name = fold(sign['text']), _pick_name(sign['text'])
            family = _family(name)
            if Flow._folded(sign, name) and family not in rows and _is_head(name):
                return family
            if family in have or _NOT_HEAD.search(q) or (family == 'Beden' and one):
                continue
            if _IS_ASK.search(q):                                              # "Seçiniz ▾", "Kordon seçin"
                if not _NOT_CHOICE.search(q) and not _NOT_OPTION.search(q) and q not in before:
                    return family
            elif re.search(_GUIDE, q):
                if family == 'Beden' and _VARIANT.search(q):
                    return family
            elif _is_head(name) and not sign.get('told') and not _value(sign['text'].partition(':')[2] or sign['value'], name):
                if family in _NEEDED and not _MEASURES.search(q) or family in _KNOWN and sign.get('beside'):
                    return family
        for part in page.get('hidden', ()):                                    # a frame or a component whose words can be read, not pressed
            for line in filter(str.strip, (part['text'] or '').split('\n')):
                name = _pick_name(line)
                if (_is_head(name) or _IS_ASK.search(fold(line))) and _family(name) not in have and not _NOT_CHOICE.search(fold(line)):
                    return _family(name)
        for label in _ld_varies(page.get('ld'), fold(page.get('h1'))):
            if label not in have and not (label == 'Seçenek' and picks):
                return label
        return ''

    def pick(self, product, pick, n):
        """Choose option n and read the page again: a colour may change the sizes. Not seen as chosen -> Stop."""
        i, value, text = pick.options[n]
        product = {**product, 'asked': {**product['asked'], pick.label: text}}
        if _key(text) == _key(pick.chosen):        # it is chosen already: another click could take it back
            return product
        old = product['page']['url']
        self.act(pick.how, i, value)
        time.sleep(0.25)                           # the shop's script redraws the other rows

        def taken(page):
            if any(p.label == pick.label and _key(p.chosen) == _key(text) for p in self._picks(page)):
                return True                        # a link to the page of that colour, which shows it only in its name
            return page['url'] != old and page['url'] == value and _power(text) is None and fold(text) in fold(page.get('h1')) and not any(
                p.label == pick.label and p.chosen for p in self._picks(page))
        page = self.until(lambda p: taken(p) and all(q.options or q.chosen for q in self._picks(p)), limit=6 if isinstance(value, str) and pick.how == 'click' else 3)
        if not taken(page):
            raise Stop('choice', pick.label)
        if page['url'] != old:                     # another page: its own name, price and button
            return self._read(product)
        fresh = self._read(product)
        return {**fresh, 'name': product['name'], 'price': money(fresh['page'].get('price')) or product['price']}

    def add(self, product, count):
        page = product['page']
        amount = next((f for f in page['fields'] if _is_count(f)), None)
        if amount is not None:
            self.act('set', amount['i'], str(count))
        add = self._add_button(page) or product['add']
        if add is None:
            raise Stop('lost', 'Sepete ekle düğmesi')
        self.added = {'name': product['name'], 'count': count, 'price': product['price']}
        self.keep(self.added)
        self.act('click', add['i'])
        # the shop's own word that it is in the cart; without it the cart itself is looked at (_cart)
        now = self.until(lambda p: p['url'] != page['url'] or _ADDED.search(p['fold']) and not _ADDED.search(page['fold']), limit=4)
        asks = _ASKS.search(now['fold'])
        if asks and not _ASKS.search(page['fold']) and not _ADDED.search(now['fold']):       # "Lütfen beden seçiniz"
            family = _family(asks['what'] or asks['which'])
            raise Stop('choice' if any(p.family == family for p in product['picks']) else 'unseen', family)
        self._cart(product, count, product['price'])

    def _cart_link(self):
        return next((b['href'] for b in self.look()['buttons'] if b['href'] and re.search(r'sepet|cart|basket', b['href'], re.I)
                     and urllib.parse.urlsplit(b['href']).netloc == self.host), '')

    def _in_cart(self, name='', limit=4.0):
        """The cart page and how many products it holds; `outs` on it is the way to take each one out. 0 only when the page itself
        says so, in words or with a sum of zero; None: it does not, and there is nothing to count. (None, None): no way there."""
        link = self._cart_link()
        if not link:
            return None, None
        self.browser.goto(link)
        row = [w for w in fold(name).split() if len(w) > 2][:4]
        began = time.monotonic()
        while True:
            page = self.settle(row=row)
            sums = [s for s in (total_of(page['text']), *_sums(page['text'], _GOODS_SUM)) if s is not None]
            empty = bool(_EMPTY_CART.search(page['fold'])) and not any(sums)
            held = 0 if empty else max(len(page['outs']), sum(1 for f in page['fields'] if _is_count(f)))
            if held or empty:
                return page, held
            if sums and not any(sums) and time.monotonic() - began > limit / 2:       # "Toplam: 0,00", also after its script has run
                return page, 0
            if time.monotonic() - began > limit or any(sums) and time.monotonic() - began > limit / 2:
                page['sums'] = sums
                return page, None
            time.sleep(0.12)

    def check_basket(self):
        """Look into the cart before anything is added. What an earlier order left there is taken out; of the person's own
        things nothing is touched, and nothing is added to them, nor to a cart that does not say it is empty: Stop."""
        page, held = self._in_cart((self.left or {}).get('name', ''))
        if page is None:
            return
        if held is None:
            raise Stop('extra' if any(page['sums']) else 'basket')
        if held and self.left and self._take_out(page, held, self.left) == 'out':
            held -= 1
        self.left, self.basket = None, held
        if held:
            raise Stop('extra')
        self.keep(None)

    def _take_out(self, page, held, own):
        """'out': the row of `own` is gone; 'none': it is not there; 'left': it is, or nobody can say which row or how many are ours."""
        mine = [o for o in page['outs'] if o['mine']]
        if held == 0:
            return 'none'
        if len(mine) != 1 or mine[0]['count'].strip() not in ('', str(own['count'])):
            return 'left'
        # Either nothing but ours is in the cart, or the button stands in a row of its own that names no other price: one "Sil"
        # over the whole list takes the person's own things out too.
        price = own.get('price') or 0
        said = [money(m) for m in _PRICED.findall(mine[0]['said'])]
        row = len(page['outs']) > 1 and said and all(min(abs(m - price), abs(m - price * own['count'])) < 0.006 for m in said)
        if not row and not only_ours(page['text'], price * own['count']):
            return 'left'
        self.browser.agree = sure_of_one
        try:
            return self._press_out(mine[0]['i'], held, own)
        finally:
            self.browser.agree = None

    def _press_out(self, i, held, own):
        self.act('click', i)
        row, asked, deadline = [w for w in fold(own['name']).split() if len(w) > 2][:4], False, time.monotonic() + 4
        while time.monotonic() < deadline:
            time.sleep(0.12)
            page = self.look(row=row)
            sure = [i for i in page['sure'] if i not in (o['i'] for o in page['outs'] if o['mine'])]
            if sure and not asked:                 # "Ürünü silmek istiyor musunuz?" [Evet]
                self.act('click', sure[0])
                asked = True
            elif not any(o['mine'] for o in page['outs']):
                break
        page, now = self._in_cart(own['name'])     # the shop's own word, not only what its script drew
        return 'out' if page is not None and now == held - 1 and not any(o['mine'] for o in page['outs']) else 'left'

    def undo(self):
        """Take out of the cart what this order put there: 'out' | 'none' | 'left' (as _take_out)."""
        own, self.added, self.stopped = self.added, None, lambda: False
        try:
            page, held = self._in_cart(own['name']) if own and self.basket is not None else (None, 0)
            got = 'left' if page is None else self._take_out(page, held, own)
        except (Stop, BrowserError):
            got = 'left'
        if got != 'left':
            self.keep(None)
        return got

    def _cart(self, product, count, price):
        link = self._cart_link()
        if not link:
            raise Stop('lost', 'sepet')
        self.browser.goto(link)
        want = [w for w in fold(product['name']).split() if len(w) > 2][:4]
        page = self.until(lambda p: all(w in p['fold'] for w in want))
        if not all(w in page['fold'] for w in want):
            raise Stop('lost', 'sepetteki ürün')
        banned = next(filter(None, (not_sold_online(ln) for ln in page['text'].split('\n') if all(w in fold(ln) for w in want))), '')
        if banned:
            raise Stop('banned', banned)
        counts = [f for f in page['fields'] if _is_count(f)]
        if len(counts) > 1:
            raise Stop('extra')
        if counts and counts[0]['value'].strip() != str(count):
            raise Stop('extra' if count == 1 else 'count')
        if not counts and count > 1 and f'{price * count:.2f}' not in [f'{money(m) or 0:.2f}' for m in _AMOUNT.findall(page['text'])]:
            raise Stop('count')
        goods = round(price * count, 2)
        if not only_ours(page['text'], goods):                   # the shop's script may still be adding it up
            page = self.until(lambda p: only_ours(p['text'], goods), limit=3)
            only = only_ours(page['text'], goods)
            if only is None:
                raise Stop('no_sum')
            if not only:
                got = next(iter(_sums(page['text'], _GOODS_SUM)), None) or total_of(page['text'])
                raise Stop('sum', f'{_lira(goods)} olmalıydı, {_lira(got)} yazıyor')
        self._same_choice(product, page['text'])

    @staticmethod
    def _same_choice(product, text):
        """What the cart says of size, colour, age ... must be what was chosen; one that was never asked is not bought (a colour is said)."""
        lines = text.split('\n')
        text = '\n'.join(lines[:next((n for n, ln in enumerate(lines) if re.search(_OTHER, fold(ln))), len(lines))])
        told = f" {fold(product['name'])} "
        facts = {(_family(name), fold(value)) for name, value in Flow._facts(product['page'])}
        for label, value in [*_CART_SAYS.findall(text), *Flow._unnamed(product, text)]:
            got, family = fold(value), _family(label)
            if not _is_head(label) or family not in (*_KNOWN, 'Seçenek') or _ANY_SIZE.match(got) or (
                    fold(label) == 'numara' and not re.search(_SIZE_LIKE, got)):
                continue
            mine = next((p for p in product['picks'] if p.family == family and p.chosen and p.how != 'cart'), None)
            if mine is None:
                if f' {got} ' in told or (family, got) in facts:       # the person has heard it, or the page says it of every one
                    continue
                if family != 'Renk':
                    raise Stop('unasked', f'{label.capitalize()} {value.strip()}')
                product['picks'].append(Pick(label.capitalize(), 'cart', [], value.strip()))
                continue
            want = fold(mine.chosen)
            other_sign = _power(mine.chosen) is not None and _power(value) is not None and _power(mine.chosen) != _power(value)
            if other_sign or _size(want) != _size(got) and not (set(got.split()) <= set(want.split()) or set(want.split()) <= set(got.split())):
                raise Stop('other', f'{label.capitalize()} {value.strip()}')

    @staticmethod
    def _unnamed(product, text):
        """A size in the cart without its word: "Siyah / M" or "XL" in one of the lines right under the product's name."""
        want, lines, found = [w for w in fold(product['name']).split() if len(w) > 2][:4], re.split(r'[\n\t]+', text), []
        for n, line in enumerate(lines):
            if want and all(w in fold(line) for w in want):
                for under in lines[n + 1:n + 4]:
                    parts = [p.strip() for p in re.split(r'[/,|•·]', under)]
                    if len(under) <= 40:
                        found += [('Beden', p) for p in parts if re.fullmatch(r'[2-5]?x{0,4}[sl]|m', fold(p)) or (
                            len(parts) > 1 and re.fullmatch(_ONE_SIZE, fold(p)) and any(_COLOURS.match(fold(o)) for o in parts))]
        return found

    # 3. from the cart to the last button
    def checkout(self, product, count):
        page = self.settle()
        for _ in range(MAX_PAGES):
            self.member = self.member or bool(re.search(r'\bcikis yap|\blog ?out\b|\bhesabimdan cik', page['fold']))
            password = any(f['type'] == 'password' for f in page['fields'])
            guest = self.buttons(page, 'guest')
            if guest:
                page = self._must(self.press(guest[0], page), 'misafir')
                continue
            if password:
                raise Stop('login')
            if not any(self.buttons(page, k) for k in ('next', 'commit')):      # still being drawn
                page = self.until(lambda p: any(self.buttons(p, k) for k in ('next', 'commit', 'guest')) or
                                  any(f['type'] == 'password' for f in p['fields']))
                if self.buttons(page, 'guest') or any(f['type'] == 'password' for f in page['fields']):
                    continue
            page = self._fill(page)
            page, pay = self._pay(page)
            commit = [b for b in self.buttons(page, 'commit')]
            if commit and (pay or self.filled or self.member):
                total = self._total(page)
                if total is not None and pay:
                    consents = [f['label'] for f in page['fields'] if self._is_consent(f)]
                    return Summary(product['name'], count, total, shipping_of(page['text']), pay, consents, commit[-1]['i'])
                if total is not None and not pay:
                    raise Stop('card')
                raise Stop('total')
            # "Siparişi tamamla" on a cart page is followed only when it is a plain link to the next page, never a button
            following = self.buttons(page, 'next') or [b for b in commit if b['href']]
            if not following:
                raise Stop('lost', 'sonraki adım')
            # the shop asks for its terms before it goes on (never adverts); the person hears about them in the question
            for f in [f for f in page['fields'] if self._is_consent(f) and not f['checked']]:
                self.act('check', f['i'], True)
                self.agreed = [*getattr(self, 'agreed', ()), f['label']]
            page = self._must(self.press(following[0], page), 'sonraki adım')
            if page.get('errors') and any(re.search(r'zorunlu|gerekli|gecersiz|required|invalid|hatali', fold(e)) for e in page['errors']):
                raise Stop('field', page['errors'][0])
        raise Stop('lost', 'çok uzun')

    @staticmethod
    def _must(page, what):
        if page is None:
            raise Stop('lost', what)
        return page

    @staticmethod
    def _is_consent(f):
        q = fold(f['label'])
        return f['type'] == 'checkbox' and bool(_CONSENT.search(q)) and not _ADVERT.search(q)

    def _total(self, page):
        deadline = time.monotonic() + 3
        while True:
            total = total_of(page['text'])
            if total is not None or time.monotonic() > deadline:
                return total
            time.sleep(0.15)
            page = self.settle()

    def _value(self, kind, f):
        a = self.address
        phone = re.sub(r'\D', '', a['phone'])[-10:]
        if kind == 'full':
            return f"{a['first']} {a['last']}"
        if kind == 'phone':
            return phone if f['max'] == 10 or re.match(r'^\D*5', f['hint']) else '0' + phone
        if kind == 'country':
            return 'Türkiye'
        if kind == 'state':
            return a['city']
        return a.get(kind, '')

    def _fill(self, page):
        """Every visible address field that is empty; lists one by one (il fills ilçe, ilçe fills mahalle)."""
        done = set()
        for _ in range(30):
            todo = None
            for f in page['fields']:
                if f['type'] in ('checkbox', 'radio') or f['i'] in done or f['readonly'] or _is_count(f):
                    continue
                kind = field_kind(f)
                if kind in ('tc', 'code') and f['required']:
                    raise Stop(kind)
                if kind in ('card', 'password', 'tax', 'tc', 'code'):
                    continue
                empty = not f['value'] or (f['type'] == 'select' and self._unchosen(f))
                value = self._value(kind, f) if kind else ''
                if not empty:
                    continue
                if not value:
                    if f['required'] and not kind:
                        raise Stop('field', f['label'] or f['hint'] or f['name'])
                    if f['required']:
                        raise Stop('field', ADDRESS_KEYS.get(kind, f['label']))
                    continue
                todo = (f, kind, value)
                break
            if todo is None:
                return page
            f, kind, value = todo
            done.add(f['i'])
            if f['type'] == 'select':
                option = self._option(f, kind, value) or self._late_option(f, kind, value)
                if option is None:
                    if f['required']:
                        raise Stop('field', f['label'] or kind)
                    continue
                self.act('set', f['i'], option)
                page = self.settle()
            else:
                self.act('set', f['i'], value)
                f['value'] = value
            self.filled = True
        return page

    @staticmethod
    def _unchosen(f):
        text = next((t for v, t in f['options'] if v == f['value']), '')
        return bool(_PLACEHOLDER.match(fold(text)))

    @staticmethod
    def _option(f, kind, value):
        names = {fold(value)} | ({'turkey', 'turkiye', 'tr'} if kind == 'country' else set())
        for v, text in f['options']:
            if v and fold(text) in names:
                return v
        q = fold(value)
        near = [v for v, text in f['options'] if v and q and (fold(text).startswith(q + ' ') or fold(text) == q + ' mahallesi')]
        if len(near) == 1:
            return near[0]
        return next((v for v, text in f['options'] if kind == 'state' and re.search(r'^(?:other|diger)', fold(text))), None)

    def _late_option(self, f, kind, value):
        """The list may still be on its way (il chosen, ilçe not loaded yet)."""
        deadline = time.monotonic() + 3
        while time.monotonic() < deadline:
            time.sleep(0.12)
            now = next((x for x in self.look()['fields'] if x['i'] == f['i']), None)
            if now is None:
                return None
            option = self._option(now, kind, value)
            if option is not None:
                return option
        return None

    def _pay(self, page):
        """(page, how it is paid): at the door, or with a card the shop already keeps. '' if this page has neither."""
        radios = [f for f in page['fields'] if f['type'] == 'radio' and _PAY_WORD.search(fold(f['label']))]
        door = next((f for f in radios if _COD.search(fold(f['label']))), None)
        if door is not None:
            if not door['checked']:
                self.act('check', door['i'], True)
                time.sleep(0.15)
                page = self.settle()
            self.pay = 'kapıda ' + ('kartla' if re.search(r'\bkart|\bcard', fold(door['label'])) else 'nakit')
            return page, self.pay
        saved = next((f for f in radios if f['checked'] and _SAVED_CARD.search(f['label'])), None)
        if saved is not None and not any(field_kind(f) == 'card' and f['required'] for f in page['fields']):
            self.pay = f'sitede kayıtlı, sonu {_SAVED_CARD.search(saved["label"]).group(1)} olan kartla'
            return page, self.pay
        if radios or any(field_kind(f) == 'card' for f in page['fields']):
            raise Stop('card')
        return page, getattr(self, 'pay', '')

    # 4. after the person's "evet"
    def finish(self, summary):
        """Press the button; ('done', order no) | ('changed', new total) | ('bank' | 'unknown' | 'more', '')."""
        page = self.settle()
        if self._total(page) != summary.total:
            return 'changed', self._total(page)
        for f in [f for f in page['fields'] if self._is_consent(f) and not f['checked']]:
            self.act('check', f['i'], True)
        page = self.settle()
        total = self._total(page)
        if total != summary.total:
            return 'changed', total
        button = next((b for b in self.buttons(page, 'commit') if b['i'] == summary.button and not b['off']), None)
        if button is None:
            raise Stop('lost', 'sipariş düğmesi')
        self.added = None                          # from here on it may be bought: never taken out of the cart
        self.keep(None)
        try:
            self.act('click', button['i'])
        except BrowserError:
            pass            # the page may already be gone: look at what came
        deadline = time.monotonic() + RESULT_S
        while time.monotonic() < deadline:
            time.sleep(0.12)
            try:
                raw = self.browser.wait(PAGE_JS, {}, timeout=3)
            except BrowserError:
                continue
            text = fold(raw.get('text'))
            if _DONE.search(text):
                no = _ORDER_NO.search(raw.get('text') or '')
                return 'done', no.group(1) if no else ''
            if _BANK.search(text) or urllib.parse.urlsplit(raw['url']).netloc != self.host:
                return 'bank', ''
        return 'unknown', ''


def _is_count(f):
    q = fold(' '.join((f['label'], f['name'].replace('_', ' '), f['id'])))
    return f['type'] in ('number', 'text', 'tel') and bool(re.search(r'\badet|\bmiktar|\bqty|quantity', q))


def _ld_product(blocks):
    """name, price and availability of the page's schema.org Product, if it has exactly that."""
    def walk(node):
        if isinstance(node, list):
            for n in node:
                yield from walk(n)
        elif isinstance(node, dict):
            if 'Product' in (node.get('@type') if isinstance(node.get('@type'), list) else [node.get('@type')]):
                yield node
            yield from walk(node.get('@graph') or [])
    for block in blocks or ():
        try:
            product = next(walk(json.loads(block)), None)
        except ValueError:
            continue
        if product:
            offer = product.get('offers') or {}
            offer = offer[0] if isinstance(offer, list) and offer else offer
            offer = offer if isinstance(offer, dict) else {}
            return {'name': str(product.get('name') or ''), 'price': offer.get('price') or offer.get('lowPrice'),
                    'availability': offer.get('availability')}
    return {}


def _ld_varies(blocks, name):
    """What the page's schema.org data says one can choose ({'Beden', 'Renk', ...}), apart from a value the product's name tells."""
    def walk(node):
        for n in node if isinstance(node, list) else [node]:
            if isinstance(n, dict):
                yield n
                yield from walk(n.get('@graph') or [])
    found = set()
    for block in blocks or ():
        try:
            nodes = list(walk(json.loads(block)))
        except ValueError:
            continue
        for node in nodes:
            variants = [v for v in node.get('hasVariant') or () if isinstance(v, dict)] if isinstance(node.get('hasVariant'), list) else []
            by = node.get('variesBy') or [k for k in ('size', 'color') if len({fold(v.get(k)) for v in variants if v.get(k)}) > 1]
            for what in by if isinstance(by, list) else [by]:
                key = fold(str(what).rstrip('/').rsplit('/', 1)[-1])
                if not any(fold(v.get(key)) and f' {fold(v.get(key))} ' in f' {name} ' for v in variants):
                    label = _family(key)
                    found.add(label if label in _KNOWN else 'Seçenek')
    return sorted(found)


def _say_name(name):
    """A product's name is the shop's text: short, one line, long numbers masked."""
    name = mask_numbers(' '.join(re.sub(r'[<>{}\[\]|]+', ' ', str(name or '')).split()))
    return name if len(name) <= 70 else name[:70].rsplit(' ', 1)[0]


def _lira(value):
    whole, part = f'{value:.2f}'.split('.')
    whole = f'{int(whole):,}'.replace(',', '.')
    return f'{whole} lira' if part == '00' else f'{whole},{part} lira'


# --- the conversation -----------------------------------------------------------------------------------------------
STOPS = {
    'login': ('{shop} üye girişi istiyor. Bilgisayarda mağazaya bir kez {sen:kendin|kendiniz} giriş {sen:yap|yapın}, sonra yeniden {sen:söyle|söyleyin}.'),
    'wall': '{shop} robot denetimi gösterdi. Bunu ben geçmem; siparişi bilgisayardan {sen:kendin ver|kendiniz verin}.',
    'card': '{shop} kart bilgisi istiyor ve kapıda ödeme sunmuyor. Kart bilgisini ben yazmam; sipariş verilmedi.',
    'extra': 'Sepette başka ürün de var. Yanlış bir şey almamak için durdum; önce sepeti bilgisayardan {sen:boşalt|boşaltın}.',
    'count': 'Sepetteki adet söylediğin gibi olmadı. Sipariş verilmedi.',
    'basket': 'Sepetin boş olduğunu göremedim. İçinde başka bir ürün olabilir; yanlış bir şey almamak için durdum. Sipariş verilmedi.',
    'sum': 'Sepetteki tutar bu ürünün fiyatıyla tutmuyor: {detail}. Sepette başka bir şey olabilir; yanlış bir şey almamak için durdum. Sipariş verilmedi.',
    'no_sum': 'Sepetteki tutarı okuyamadım; sepette başka bir şey olup olmadığını bilemiyorum. Yanlış bir şey almamak için durdum. Sipariş verilmedi.',
    'tc': '{shop} T.C. kimlik numarası istiyor. Bunu ben yazmam; sipariş verilmedi.',
    'code': '{shop} telefona gelen kodu istiyor. Bunu ben yazmam; sipariş verilmedi.',
    'away': '{shop} beni başka bir siteye yönlendirdi. Orada devam etmedim; sipariş verilmedi.',
    'sold_out': 'Bu ürün şu an satılmıyor. Başka bir ürün {sen:söyle|söyleyin}.',
    'total': 'Ödenecek toplamı okuyamadım. Bu yüzden sipariş vermedim.',
    'field': '{shop} bilmediğim bir bilgi istiyor: {detail}. Sipariş verilmedi.',
    'lost': '{shop} sayfasında yolumu bulamadım: {detail}. Sipariş verilmedi.',
    'choice': '{shop} sayfasında {detail} seçimini yapamadım. Sipariş verilmedi.',
    'unseen': '{shop} sayfasında {detail} seçimi var ama seçenekleri okuyamadım. Yanlışını almamak için durdum; sipariş verilmedi.',
    'other': 'Sepette {detail} yazıyor; seçilen bu değildi. Durdum; sipariş verilmedi.',
    'unasked': '{shop} sepete {detail} koydu, ama bunu sormamıştım. Yanlışını almamak için durdum; sipariş verilmedi.',
    'banned': 'Bunu sipariş edemem, çünkü adında “{detail}” geçiyor. İlaç, tütün ve alkol internetten satılmaz. İlaç için eczaneye {sen:sor|sorun}.',
    'stopped': 'Tamam, vazgeçtim. Sipariş vermedim.',
    'missing': 'Sipariş için bu bilgisayarda Firefox gerekiyor.',
    'network': '{shop} sayfası açılmadı. Biraz sonra yeniden {sen:dene|deneyin}. Sipariş verilmedi.',
}
_AFTER = {'out': ' Ürünü sepetten çıkardım.', 'none': '', 'left': ' Ürün sepette kaldı; onu bilgisayardan {sen:çıkar|çıkarın}.'}
_GIVE_UP = re.compile(r'^(?:vazgec\w*|iptal(?: et)?|istemiyorum|hayir|hicbiri|bosver|birak|siparisi (?:iptal et|birak))(?: \w+)?$')
_LAST = re.compile(r'\b(?:son|dun|bugun)\b.*\bsiparis\w*|\bne siparis (?:ettim|verdim)|\bsiparis numara\w*|\bsiparisim (?:ne|kac|var)\w*')
_READY = re.compile(r'^(?:siparis\w* )?(?:hazir mi|ne oldu|ne durumda|bitti mi|oldu mu)$')


class ShopTool:
    """assistant_tools.ToolRouter'ın sipariş kısmı: handle / execute / decline / forget. Aynı anda tek sipariş."""

    def __init__(self, sites, address, folder, browser=None, max_total=MAX_TOTAL, polite=False, clock=time.time, wait_s=6.5,
                 headless=None):
        self.sites, self.address, self.folder = [dict(s) for s in sites], dict(address), pathlib.Path(folder)
        self.max_total, self.polite, self.clock, self.wait_s = float(max_total), polite, clock, wait_s
        if headless is None:
            headless = not (os.environ.get('DISPLAY') or os.environ.get('WAYLAND_DISPLAY'))
        self.browser = browser or browser_drive.Browser(self.folder / PROFILE_DIR, headless=headless)
        self.lock = threading.RLock()
        self.pool = concurrent.futures.ThreadPoolExecutor(max_workers=1, thread_name_prefix='siparis')
        self.state = None            # {'key', 'step': 'what' | 'pick' | 'option' | 'confirm', 'at', ...}
        self.job = None              # (key, Future, what is said while it runs) of work that is still running
        self.flow = None             # the order in the browser
        self._stop = self._running = threading.Event()       # "vazgeç" for the newest work, and of the work in the browser now
        self._closing = False
        self.idle = None

    # --- public -----------------------------------------------------------------------------------------------------
    def handle(self, text, key=None):
        """None: bu bir sipariş sözü değil. Yoksa {'answer', 'confirm', 'tool', 'data'}."""
        q = fold(text)
        if not q:
            return None
        with self.lock:
            if self.job is not None and self.job[0] == key:
                if _GIVE_UP.match(q):
                    self._cancel()
                    return self._reply(self._text(STOPS['stopped']))
                if self.job[1].done() and (_READY.match(q) or not parse_order(text)):
                    return self._take() if _READY.match(q) or 'siparis' in q else None
                if _READY.match(q) or 'siparis' in q:
                    return self._collect()
            if _LAST.search(q):
                return self._last()
            state = self._state(key)
            order = parse_order(text, [s['name'] for s in self.sites])
            if order is None and state is not None:
                return self._continue(state, text, q, key)
            if order is None:
                return None
            if self.job is not None and not self.job[1].done():
                return self._reply('Şu an başka bir sipariş hazırlanıyor.')
            if self.job is not None:
                self.job = None
            if not order.query:
                self.state = {'key': key, 'step': 'what', 'at': self.clock(), 'order': order}
                return self._reply('Ne sipariş edeyim? Örneğin iki paket tuvalet kağıdı ' + self._form('de.', 'deyin.'))
            return self._begin(order, key)

    def execute(self, confirm, key=None):
        with self.lock:
            state = self._state(key)
            if state is None or state['step'] != 'confirm' or not isinstance(confirm, dict) or \
                    confirm.get('token') != state['token'] or self.clock() - state['at'] > CONFIRM_S:
                return {'answer': 'Bu sipariş artık geçerli değil; bir şey yapmadım.', 'confirm': None}
            self.state = None              # one "evet", one press
            return self._run(key, lambda: self._finish(state, key), wait=22)

    def decline(self, confirm, said='', key=None):
        with self.lock:
            state = self._state(key)
            ours = state is not None and isinstance(confirm, dict) and confirm.get('token') == state.get('token')
            if ours or (state is None and self.job is None and self.flow is not None and self.flow.added):      # or its time was over
                self.state = None
                return self._run(key, lambda: self._reply('Tamam. Sipariş vermedim.' + self._undo()),
                                 late='Tamam. Sipariş vermedim. Ürünü sepetten çıkarıyorum.')
        return {'answer': 'Tamam. Sipariş vermedim.', 'confirm': None}

    def forget(self, key=None):
        with self.lock:
            if self.state is not None and self.state['key'] == key:
                self.state = None

    def finish(self):
        """Wait for all work in the background, the page opened ahead included (one worker: the last in the queue ends last)."""
        self.pool.submit(lambda: None).result()

    def close(self):
        self._closing = True         # what is in the cart is in CART_FILE: the next order takes it out
        self._cancel()
        self.pool.shutdown(wait=True)
        self.browser.close()

    # --- saying ----------------------------------------------------------------------------------------------------
    def _form(self, sen, siz):
        return siz if self.polite else sen

    def _text(self, text, shop='', detail=''):
        text = re.sub(r'\{sen:([^|}]*)\|([^}]*)\}', lambda m: self._form(m[1], m[2]), text)
        return text.replace('{shop}', shop or 'Mağaza').replace('{detail}', _say_name(detail).rstrip(' *:.') or 'bilinmeyen alan')

    def _reply(self, answer, confirm=None, **data):
        return {'answer': ' '.join(answer.split()), 'confirm': confirm, 'tool': 'shop_order', 'data': data}

    def _state(self, key):
        s = self.state
        if s is None or s['key'] != key:
            return None
        if self.clock() - s['at'] > (CONFIRM_S if s['step'] == 'confirm' else CHOICE_S):
            self.state = None
            return None
        return s

    # --- the steps -------------------------------------------------------------------------------------------------
    def _begin(self, order, key):
        self.state = None
        banned = not_sold_online(order.query)
        if banned:
            return self._reply(self._text(STOPS['banned'], detail=banned))
        site = next((s for s in self.sites if s['name'] == order.site), self.sites[0])
        return self._run(key, lambda: self._search(order, site, key), shop=site['name'])

    def _continue(self, state, text, q, key):
        if _GIVE_UP.match(q) and state['step'] != 'confirm':
            self.state = None
            return self._reply(self._text(STOPS['stopped']))
        if state['step'] == 'what':
            if len(q.split()) > 8 or re.search(r'\b(?:ne|kac|nerede|nasil|kim|oku|ac|kapat)\b', q):
                return None
            order = parse_order(f'{text} sipariş et', [s['name'] for s in self.sites])
            return self._begin(order, key) if order is not None and order.query else None
        if state['step'] == 'pick':
            n = choose(text, state['items'])
            if n is None:
                return None
            self.state = None
            return self._run(key, lambda: self._prepare(state, state['items'][n], key), shop=state['site']['name'])
        if state['step'] == 'option':
            n = choose_option(text, [t for _i, _v, t in state['pick'].options])
            if n is None:
                return None
            self.state = None
            return self._run(key, lambda: self._options({**state, 'product': state['flow'].pick(state['product'], state['pick'], n)}, key),
                             shop=state['site']['name'])
        return None

    def _search(self, order, site, key):
        flow = self._flow(site)
        items = flow.search(order.query)
        if not items:
            return self._reply(f"{site['name']} sitesinde {order.query} bulamadım. Başka bir adla {self._form('söyle', 'söyleyin')}.")
        banned = [not_sold_online(i.name) for i in items]
        items = [i for i, word in zip(items, banned) if not word]
        if not items:
            raise Stop('banned', banned[0])
        spoken = items[:SPOKEN_ITEMS]
        state = {'key': key, 'step': 'pick', 'at': self.clock(), 'items': spoken, 'order': order, 'site': site, 'flow': flow}
        self.state = state
        self.pool.submit(self._ahead, flow, spoken[0], state)       # most people take the first: its page is ready then
        if len(spoken) == 1:
            return self._reply(f"Bir ürün buldum: {spoken[0].name}, {_lira(spoken[0].price)}. Bunu mu alayım?")
        names = ' '.join(f'{_ORDINAL_WORDS[n]}: {i.name}, {_lira(i.price)}.' for n, i in enumerate(spoken))
        return self._reply(f'{_COUNT_WORDS[len(spoken) - 1]} ürün buldum. {names} Hangisi?')

    def _ahead(self, flow, item, state):
        if self.state is state:
            for step in (flow.check_basket, lambda: flow.open(item)):
                try:
                    step()
                except (BrowserError, Stop):       # found again, and said, when the person has chosen
                    pass

    def _prepare(self, state, item, key):
        flow = self.flow = state['flow']
        self.browser.start()
        if flow.basket != 0:
            flow.check_basket()
        flow.open(item)
        if flow.basket is None:                    # the page of the results had no way to the cart
            flow.check_basket()
            flow.open(item)
            if flow.basket is None:
                raise Stop('basket')
        return self._options({**state, 'product': flow.product(item)}, key)

    def _options(self, state, key):
        """Ask for every size, colour ... that is still open, one at a time; the only one left is taken without asking."""
        flow, product, again = state['flow'], state['product'], set()
        for _ in range(MAX_PAGES):
            picks, asked = product['picks'], product['asked']
            for label, text in asked.items():      # a later choice can undo an earlier one: it is made once more, then asked
                pick = next((p for p in picks if p.label == label), None)
                if pick is None or _key(pick.chosen) == _key(text):
                    continue
                n = next((n for n, o in enumerate(pick.options) if _key(o[2]) == _key(text)), None)
                product = {**product, 'asked': {k: v for k, v in asked.items() if k != label}}
                if n is not None and label not in again:
                    again.add(label)
                    product = flow.pick(product, pick, n)
                else:
                    pick.chosen = ''
                break
            else:
                # nothing is left to the shop but a colour, which is said in the summary
                waiting = [p for p in picks if not p.chosen or (p.family != 'Renk' and p.how != 'info' and p.label not in asked and len(p.options) + p.unread > 1)]
                if not waiting:
                    return self._checkout(state, product)
                pick = next((p for p in waiting if p.options), None)
                if pick is None:
                    raise Stop('sold_out')
                if len(pick.options) > 1 or pick.unread:
                    names = [t for _i, _v, t in pick.options]
                    more = f' ve {len(names) - SPOKEN_OPTIONS} seçenek daha' if len(names) > SPOKEN_OPTIONS else ''
                    unread = f' {_COUNT_WORDS[pick.unread - 1] if pick.unread <= len(_COUNT_WORDS) else pick.unread} seçeneğin adını okuyamadım.' if pick.unread else ''
                    shop = f' Mağaza {pick.chosen} seçmiş.' if pick.chosen else ''
                    self.state = {**state, 'at': self.clock(), 'step': 'option', 'product': product, 'pick': pick}
                    return self._reply(f'{pick.label} seçilmeli: {", ".join(names[:SPOKEN_OPTIONS])}{more}.{unread}{shop} Hangisi?')
                product = {**flow.pick(product, pick, 0), 'only': [*product.get('only', ()), pick.label]}
        raise Stop('choice', product['picks'][0].label)

    def _checkout(self, state, product):
        flow, count = state['flow'], state['order'].count
        flow.add(product, count)
        summary = flow.checkout(product, count)
        said = [p for p in product['picks'] if p.chosen]
        summary.picked = ', '.join(f'{p.label} {p.chosen}' for p in said)
        if any(part['text'] is None for part in product['page'].get('hidden', ())):
            summary.note += ' Ürün sayfasında okuyamadığım bir bölüm var; orada bir seçim olabilir.'
        for p in said:
            if p.label in product.get('only', ()):
                summary.note += f' {p.label} için yalnız {p.chosen} kalmış.'
            elif p.how == 'cart' or p.how != 'info' and p.label not in product['asked'] and len(p.options) + p.unread > 1:
                summary.note += ' Rengi mağaza seçti.' if p.family == 'Renk' else f' {p.label} seçimini mağaza yaptı.'
        return self._question(state, summary, key=state['key'])

    def _question(self, state, summary, key, lead='Sipariş hazır:'):
        if summary.total > self.max_total:
            return self._reply(f'Toplam {_lira(summary.total)}. Bu, {_lira(self.max_total)} olan sınırın üstünde; sipariş vermedim.' + self._undo())
        token = secrets.token_hex(8)
        self.state = {**state, 'key': key, 'step': 'confirm', 'at': self.clock(), 'summary': summary, 'token': token}
        shipping = f', kargo {_lira(summary.shipping)} içinde' if summary.shipping else ''
        again = ' Bunu bugün zaten sipariş ' + self._form('ettin.', 'ettiniz.') if self._today(summary.product) else ''
        terms = (' ' + self._form('Evet dersen', 'Evet derseniz') + ' mağazanın satış sözleşmesini de '
                 + self._form('onaylamış olursun.', 'onaylamış olursunuz.')) if summary.consents or getattr(state['flow'], 'agreed', None) else ''
        count = _COUNT_WORDS[summary.count - 1] if summary.count <= len(_COUNT_WORDS) else str(summary.count)
        return self._reply(
            f"{lead} {count} adet {summary.product}{', ' + summary.picked if summary.picked else ''}, {state['site']['name']} sitesinden.{summary.note} Toplam {_lira(summary.total)}{shipping}. "
            f"Ödeme {summary.pay}. Adres: {self.address['title']}, {self.address['district']}.{again}{terms} Sipariş vereyim mi? "
            + self._form('Evet ya da hayır de.', 'Evet ya da hayır deyin.'),
            {'kind': 'connector', 'tool': 'shop_order', 'token': token}, total=summary.total)

    def _finish(self, state, key):
        summary = state['summary']
        kind, got = state['flow'].finish(summary)
        if kind == 'changed':
            if got is None:
                raise Stop('total')
            summary.total = got
            return self._question(state, summary, key, lead='Dikkat, toplam değişti.')
        if kind == 'bank':
            return self._reply('Banka telefona bir kod gönderdi ya da onay istiyor. Sipariş henüz tamamlanmadı; kodu bilgisayardaki '
                               'pencereye ' + self._form('kendin yaz.', 'kendiniz yazın.'))
        self._remember(state, summary, got, sure=kind == 'done')
        if kind == 'done':
            number = ' Sipariş numarası ' + ' '.join(got.replace('-', '')) + '.' if got else ''
            return self._reply(f'Sipariş verildi: {summary.product}, {_lira(summary.total)}, ödeme {summary.pay}.{number}')
        return self._reply('Düğmeye bastım ama siparişin alındığını göremedim. Yeniden sipariş vermeden önce e-postana ya da mağazaya '
                           + self._form('bak.', 'bakın.') if not self.polite else
                           'Düğmeye bastım ama siparişin alındığını göremedim. Yeniden sipariş vermeden önce e-postanıza ya da mağazaya bakın.')

    # --- running ---------------------------------------------------------------------------------------------------
    def _flow(self, site):
        self.browser.start()
        flow = self.flow = Flow(self.browser, site, self.address, stopped=lambda: self._running.is_set())
        flow.keep, flow.left = lambda own: self._keep_cart(site['name'], own), self._kept_cart().get(site['name'])
        return flow

    def _undo(self, kind=''):
        """After an order that will not be given: what it put into the cart is taken out, and the sentence that says so."""
        flow = self.flow
        if flow is None or flow.added is None:
            return ''
        if kind == 'wall' or self._closing:        # nothing more is pressed behind a robot check
            flow.added = None
            return self._text(_AFTER['left'])
        return self._text(_AFTER[flow.undo()])

    def _run(self, key, work, shop='', wait=None, late=''):
        """Do it in the background and answer within wait_s; a slower shop is asked about with "hazır mı"."""
        stop = self._stop = threading.Event()

        def safe():
            self._running = stop
            try:
                got = work()
                if stop.is_set():                  # "vazgeç" came while the last page was being read
                    self.state = None
                    raise Stop('stopped')
                return got
            except Stop as e:
                return self._reply(self._text(STOPS[e.kind], shop or 'Mağaza', e.detail) + self._undo(e.kind), error=e.kind)
            except BrowserError as e:
                return self._reply(self._text(STOPS['missing' if e.kind == 'missing' else 'network'], shop) + self._undo('wall'), error=e.kind)
        self.job = (key, self.pool.submit(safe), late)
        self._keep_open()
        return self._collect(self.wait_s if wait is None or self.wait_s < 1 else wait)

    def _collect(self, wait=None):
        try:
            self.job[1].result(timeout=self.wait_s if wait is None else wait)
        except concurrent.futures.TimeoutError:
            return self._reply(self.job[2] or "Siparişi hazırlıyorum. Birazdan 'hazır mı' diye " + self._form('sor.', 'sorun.'), waiting=True)
        return self._take()

    def _take(self):
        got, self.job = self.job[1].result(), None
        if self.state is not None:
            self.state['at'] = self.clock()        # the time to answer starts when the person hears it
        return got

    def _cancel(self):
        self._stop.set()
        self.state = self.job = None

    def _keep_open(self):
        if self.idle is not None:
            self.idle.cancel()
        self.idle = threading.Timer(IDLE_S, lambda: self.pool.submit(self.browser.close))
        self.idle.daemon = True
        self.idle.start()

    # --- what this tool left in a shop's cart ------------------------------------------------------------------------
    def _kept_cart(self):
        """{mağaza: {'name', 'count'}}: siparişi verilmeden sepette kalan, yalnız bu aracın koyduğu ürün."""
        try:
            rows = json.loads((self.folder / CART_FILE).read_text(encoding='utf-8'))
            return {k: v for k, v in rows.items() if isinstance(v, dict) and {'name', 'count'} <= set(v)}
        except (OSError, ValueError, AttributeError):
            return {}

    def _keep_cart(self, shop, own):
        rows = {k: v for k, v in self._kept_cart().items() if k != shop} | ({shop: own} if own else {})
        if rows or (self.folder / CART_FILE).exists():
            write_private(self.folder / CART_FILE, rows)

    # --- what was ordered ------------------------------------------------------------------------------------------
    def _orders(self):
        try:
            rows = json.loads((self.folder / ORDERS_FILE).read_text(encoding='utf-8'))
            return [r for r in rows if isinstance(r, dict) and {'at', 'product', 'total', 'shop'} <= set(r)]
        except (OSError, ValueError, TypeError):
            return []

    def _day(self, at):
        return datetime.datetime.fromtimestamp(at).astimezone().date()

    def _today(self, product):
        return any(r['product'] == product and self._day(r['at']) == self._day(self.clock()) for r in self._orders())

    def _remember(self, state, summary, number, sure):
        rows = self._orders()[-49:] + [{'at': self.clock(), 'shop': state['site']['name'], 'product': summary.product,
                                        'count': summary.count, 'total': summary.total, 'number': number, 'sure': sure}]
        write_private(self.folder / ORDERS_FILE, rows)

    def _last(self):
        rows = self._orders()
        if not rows:
            return self._reply('Benimle verilmiş bir sipariş yok.')
        r = rows[-1]
        days = (self._day(self.clock()) - self._day(r['at'])).days
        when = 'Bugün' if days == 0 else 'Dün' if days == 1 else f'{days} gün önce'
        number = f" Sipariş numarası {' '.join(str(r['number']).replace('-', ''))}." if r.get('number') else ''
        unsure = '' if r.get('sure') else ' Mağazanın onayını görememiştim.'
        return self._reply(f"{when} {r['shop']} sitesinden {r['product']}, {_lira(r['total'])}.{number}{unsure}")


_ORDINAL_WORDS = ('Birinci', 'İkinci', 'Üçüncü', 'Dördüncü', 'Beşinci')
_COUNT_WORDS = ('Bir', 'İki', 'Üç', 'Dört', 'Beş', 'Altı', 'Yedi', 'Sekiz', 'Dokuz', 'On')


def load(folder, section):
    """connectors.json "shop" bölümü + teslimat.json -> ShopTool; eksikse ValueError (loader.py)."""
    folder = pathlib.Path(folder)
    sites, limit = read_config(section)
    try:
        path = folder / ADDRESS_FILE
        if path.stat().st_mode & 0o077:
            raise ValueError(f'{ADDRESS_FILE} başkalarına açık (0600 olmalı)')
        address = json.loads(path.read_text(encoding='utf-8'))
    except OSError:
        raise ValueError(f'{ADDRESS_FILE} yok') from None
    bad = check_address(address)
    if bad:
        raise ValueError('teslimat adresinde eksik: ' + ', '.join(ADDRESS_KEYS[k] for k in bad))
    if browser_drive.find_firefox() is None:
        raise ValueError('Firefox kurulu değil')
    return ShopTool(sites, address, folder / 'alisveris', max_total=limit)
