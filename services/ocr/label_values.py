"""The dose and the price printed on a label, as they may be spoken: the whole printed meaning, or nothing.

An independent review (22 Dec 2026) found that both OCR channels had read "Haftada 1 kez 4 tablet", "2 günde bir 1 tablet"
and "Aç karnına alınmamalıdır" right and the user still heard "4 tablet", "günde bir, 1 tablet" and "aç karnına": the old
rules cut the usage into known pieces and dropped the words they did not know. The second reading goes through the same
rules, so it agreed with the mistake. Hence:

* the usage is never put together from pieces. The printed line is said as it stands, with the lines it runs on to;
* when a part of it is doubtful (a range, a split number, an amount that may be the pack size) only the strength is said,
  with "kullanım şeklini doğrulayamadım";
* a bare "3 tablet" is the pack size and an excipient ("Laktoz 70 mg") is no strength: neither is a dose;
* of several amounts of money only one that its label names as the final one is the price.

The expiry date is found in app.py. The same rules on the phone: SmartTextAnalyzer.java; shared examples:
smart_text_golden.tsv; the review's labels: tests/service/red_team_labels.tsv.
"""
from collections import namedtuple
import functools
import re

from scene import _canon_dose_number, _price_value as price_value, number_is_piece, tr_fold

WITHHELD = '(emin değilim)'   # stands for a value that was seen but not confirmed in a text read aloud (phone: the same)
NUMBER = r'(?<!\d)(?<!\d[.,])\d+(?:[.,]\d+)*'   # never from the middle
# "05 mg", "1.2.3 mg", "12345.678 TL": digits or marks are missing.
NUMBER_FORM_RE = re.compile(r'(?:0|[1-9]\d*)(?:[.,]\d+)?|[1-9]\d{0,2}([.,])\d{3}(?:\1\d{3})*(?:[.,]\d+)?')
AMOUNT_FORM_RE = re.compile(r'(?:0|[1-9]\d*)(?:[.,]\d{1,2})?|\d{1,3}(?:[.,]\d{3})+(?:[.,]\d{1,2})?')

# value: what may be said, or None. spans: where it stands in the text. doubts: what must be masked when the text is read
# aloud. unsure: the kinds that were seen and are not said ('usage': the strength is said, how to take it is not).
Finding = namedtuple('Finding', 'value spans doubts unsure')
NOTHING = Finding(None, (), (), ())

_PIECE_LEFT_RE = re.compile(r'(?<![^\W_])(?:\d|O?[.,])[\d.,/\-–x×* \t]*\Z')
_PIECE_GLUED_RE = re.compile(r'(?<![^\W_])\d[\d.,]*[^\W\d_]{1,2}[.,]?\Z')      # "12O,50"
_PIECE_RIGHT_RE = re.compile(r'(?:(?:[ \t./,\-–x×*]*|[^\W\d_]{1,2}[.,]?)\d[\d.,]*)*')


def with_neighbours(text, start, end):
    """The span with the digit groups next to it: what is masked when it is not clear which number it is."""
    left = _PIECE_LEFT_RE.search(text, max(0, start - 40), start)
    glued = _PIECE_GLUED_RE.search(text, max(0, start - 40), start)
    return min(m.start() if m else start for m in (left, glued)), _PIECE_RIGHT_RE.match(text, end).end()


def _lines(text):
    """[(start, end)] of the lines that carry something."""
    return [m.span() for m in re.finditer(r'[^\r\n]+', text) if m.group(0).strip()]


# --- Dose: strengths ---------------------------------------------------------------------------
# All patterns below run on scene.tr_fold(text): lower case, no Turkish letters, the same length as the text.
_UNIT = (r'(?:(?:mg|mcg|µg|μg)(?=film|tablet|kapsul|efervesan|ampul|surup|krem)|'      # "75 mgfilm tablet"
         r'(?:mg|mcg|µg|μg|mikrogram|miligram|gram|gr|g|ml|(?:anti-?\s?xa\s*)?(?:iu|i\.\s?u\.?|unite|u(?!\.?\s?t\b)))'
         r'(?![a-z\d]))')
_TAIL = (r'(?:\s*/\s*(?:' + NUMBER + r'\s*)?'
         r'(?:ml|mililitre|gr?|gram|tablet|kapsul|saat|sa|doz|damla|olcek|puf|fis|ampul|flakon|sase)(?![a-z\d]))')
_STRENGTH = NUMBER + r'\s*' + _UNIT + _TAIL + '?'
# "5 mg/5 mg" is one strength of two active ingredients and is said as printed.
STRENGTH_RE = re.compile(_STRENGTH + r'(?:\s*/\s*' + _STRENGTH + ')*')
_STRENGTH_PART_RE = re.compile('(' + NUMBER + r')\s*(' + _UNIT + ')(' + _TAIL + ')?')
_PERCENT_RE = re.compile(r'%\s?(' + NUMBER + r')(?![\d.,]*\s*%)|(' + NUMBER + r')\s?%')
_PERCENT_FORM_RE = re.compile(
    r'\b(?:krem\w*|jel\w*|emulgel|merhem|pomad|losyon|sprey|solusyon\w*|cozelti\w*|serum\w*|damla\w*|nacl|dekstroz|'
    r'sodyum\s+klorur|izotonik|supozituvar|fitil)\b')
_PERCENT_OTHER_RE = re.compile(r'\b(?:indirim\w*|kdv|iskonto|kampanya\w*|yag\w*|pamuk|dogal|saf|kakao|meyve\w*)\b')
# Beside the name of a substance a percentage is the strength ("POTASYUM KLORÜR %7,5"). A mineral or a vitamin alone is a line of
# a nutrition table ("Kalsiyum %15"), and 90 % and more is how pure something is.
_PERCENT_NAME_RE = re.compile(
    r'\b(?:sodyum|potasyum|kalsiyum|magnezyum|amonyum|cinko|gumus|lityum|aluminyum)\s+(?:bikarbonat|klorur|karbonat|sulfat|fosfat|laktat|glukonat|'
    r'sitrat|nitrat|asetat|oksit|hipoklorit|permanganat|tiyosulfat)\b|\b(?:dekstroz|glikoz|glukoz|mannitol|hidrojen\s+peroksit|povidon\w*|klorheksidin|'
    r'gliserin|adrenalin|epinefrin|noradrenalin|rivanol|albumin|insan\s+albumini|ketamin|(?!vitamin|kolesterol)\w{2,20}(?:kain|sil+in|misin|profen|fenak|konazol|nidazol|'
    r'oksasin|metazon|sonid|zolon|sulfon|terol|setron|prost|timolol|olol|klovir|siklovir))\b')
_PERCENT_LABEL_RE = re.compile(      # or another line says that it is a medicine
    r'\b(?:pomad|merhem|supozituvar|flakon|enjeksiyonluk|infuzyon\w*|oftalmik|haricen|\d+\s*ml\s+ampul)\b|\b(?:goz|burun|kulak)\s+(?:damla|sprey|merhem|pomad)')
_LOW_PERCENT_RE = re.compile(r'%\s?0[.,]\d+(?![\d.,]*\s*(?:yag|sut|kdv))')      # "DERMOVATE %0,05"
_GRAM_FORM_RE = re.compile(r'\s*(?:film\s+|efervesan\s+)*(?:tablet|kapsul|draje|flakon|ampul|supozituvar|sase)')
_NET_WORD_RE = re.compile(r'(?<![a-z])(?:net|agirlik|hacim|porsiyon)')
_EXCIPIENT_RE = re.compile(
    r'\b(?:laktoz|sukroz|sakkaroz|sakaroz|sorbitol|mannitol|maltitol|aspartam|fruktoz|fenilalanin|etanol|alkol|tartrazin|'
    r'propilen\s*glikol|benzil\s*alkol|paraben|hint\s*yagi|seker|benzoat|sulfit|nisasta|boyar\s+madde)')
_EXCIPIENT_LINE_RE = re.compile(r'\byardimci\s+madde')
_SALT_FIRST_RE = re.compile(r'\W*(?:sodyum|potasyum)(?:\s+icer\w*)?\W*\Z')
_NOT_MORE_THAN_RE = re.compile(r"\s*['’]?\s*(?:d[ae]n|t[ae]n)\s+az\b")
MAX_STRENGTHS = 6

# --- Dose: how it is taken ---------------------------------------------------------------------
_COUNT = (r'(?:\d+(?:[.,]\d+)?|bir|iki|uc|dort|bes|alti|yedi|sekiz|dokuz|on|yarim|tek|cift)(?:\s+(?:bucuk|yarim))?')
_FORM = (r'(?:(?:film|kapli|efervesan|cigneme|agizda|dagilan|bolunebilir|enterik|yumusak|sert)\s+)*'
         r'(?:tablet|kapsul|draje|hap|olcek|damla|kasik|tatli\s+kasigi|cay\s+kasigi|yemek\s+kasigi|kasigi|puf|fis|'
         r'sikim|puskurt|yama|ampul|flakon|supozituvar|fitil|sase|poset|unite|doz|tb|tbl|kaps|kalem|sprey|nefes|enjektor|igne|ovul)[a-z]*')
_PERIOD = r'(?:gun|hafta|ay|yil|saat|dakika)'
_TIMES = r'\d\s?[x×*]\s?\d(?:/\d)?(?![\d.,/])'
_NOT_A_PACK = r"(?!\s*(?:lt|l|ml|cl|kg|gr|g|mg|cm|mm|m|adet|paket)\b|\s*['’]|\s*[x×*])"
_SCHEDULE = r'(?<![\d.,+\-])\d(?:\s?\+\s?\d){1,3}(?![\d.,+])|(?<![\d.,+\-/])\d(?:-\d){2,3}(?![\d.,+\-/])'
_NO_MONEY = r'(?!\s*(?:₺|tl\b|lira|kurus|gb\b|mb\b|sms|taksit|[.,]\d))'
_LIMIT = (r'(?:asma\w*|asil\w*|asan\w*|gecme(?:y|m)\w*|gecil\w*|fazla\w*\s+(?:al|kul|ver|ic|tuk|uyg|yut|olm)\w*|'
          r'en\s+(?:fazla|cok)|maksimum|azami)')
_TAKE = (r'(?:al(?:iniz|in|inir|inma\w*|inabilir|mayin\w*|may\w*)|kullan\w*|yut\w*|icin(?:iz)?|icil\w*|cigne\w*|uygula\w*|'
         r'veril\w*|damlat\w*|surul\w*|surun\w*|degistir\w*|enjekte)')
_WHO = (r'(?:yetiskin\w*|eriskin\w*|cocuk\w*|bebek\w*|yenidogan\w*|yas|yasin\w*|yasli\w*|yasindan|hamile\w*|gebe\w*|emzir\w*|'
        r'kg|kilo\w*|agri\w*|ates\w*|gerek\w*|halinde|ilk|sonra\w*|idame|baslangic|hafif|siddetli|hasta\w*)')
_MEAL = (r'(?:ac|tok)\s+(?:karn\w*|karin\w*|mide\w*|olarak|iken)|(?:yemek|ogun|kahvalti)\w*\s+(?:once|sonra|ile|birlikte|arasi|'
         r'sirasinda|arasinda)\w*|yemekle\w*')
# The words and numbers a usage starts with. The line they stand on is said whole.
_USAGE_RES = tuple(re.compile(p) for p in (
    _COUNT + r'\s+' + _PERIOD + r'(?:[dt]e|da)\s+(?:bir|1|' + _COUNT + r')\b',       # 2 günde bir, 8 saatte bir
    r'\b(?:gunde|haftada|ayda|yilda|gunluk|haftalik|aylik)\s+(?:toplam\s+|sadece\s+|yalniz(?:ca)?\s+)?' + _COUNT + _NO_MONEY,
    r'\b(?:gunluk|haftalik|aylik)\s+(?:\w+\s+){0,2}(?:doz\w*|' + _FORM + r')\b',
    r'\b(?:gunde|gunluk|haftada|ayda)\s+(?:en\s+(?:fazla|cok|az)|maksimum|azami)\b',
    r'\bgun\s?asiri\b|\bhaftanin\s+' + _COUNT + r'\s+gunu\b|\bher\s+(?:gun|sabah|aksam|gece|hafta|ay|ogun|yemek)\b',
    r'(?<![\d.,])' + _TIMES + _NOT_A_PACK,                                              # 2x1
    r'(?<![\d.,/\-])\d\s?[-–/]\s?\d\s*' + _FORM + r'\b',                                # 1-2 tablet, 1/2 tablet: no pack
    r'(?<![\d.,])\d\s?[x×]\s?(?=' + NUMBER + r'\s*(?:mg|mcg|iu)\b)',                   # 2x0,5 mg
    _SCHEDULE,                                                                          # 1+0+1, 1-0-1
    _MEAL,
    r'\bsabah\s+(?:ve\s+)?aksam\s+' + _COUNT + r'\b|\baksam\s+(?:ve\s+)?sabah\s+' + _COUNT + r'\b',
    r'(?<![\d.,])' + _COUNT + r'\s*(?:kez|kere|defa)\b',
    r'(?<![\d.,a-z])' + _COUNT + r'\s*(?:olcek|damla|(?:\w+\s+)?kasi[kg]\w*|puf|fis|sikim)\w*\b',
    NUMBER + r'\s*' + _UNIT + r'\s*/\s*(?:kg|gun|m2|m²)(?:\s*/\s*(?:gun|doz|saat))?\b',      # 20 mg/kg/gün
))
_DAYTIME_RE = re.compile(r'\b(?:sabah|ogle\w*|ikindi|aksam|gece|yatarken|yatmadan\s+once)\W{1,3}(?:' + _COUNT + r')\b')
# Only on a label with a strength.
_MORE_USAGE_RES = tuple(re.compile(p) for p in (
    _COUNT + r'\s+' + _PERIOD + r'\s+ara(?:yla|\s+ile|liklarla)\b',                        # 8 saat arayla
    r'\b(?:tek|bir|her)\s+(?:sefer|defa)(?:de|da|inde|sinda)\b|\bogunde\b|\b(?:birer|ikiser|ucer)\s+' + _FORM + r'\b',
    r'\btek\s+doz\s+(?:olarak|halinde|seklinde|(?:[1-4]|bir|iki|uc|dort|yarim)\s*' + _FORM + r')\b',      # not "Tek doz 30 flakon"
    r'\bhaftanin\b.*\bgun',
    NUMBER + r'\s*(?:kg|kilo)\s*[:=]\s*' + NUMBER,                                        # 15 kg: 5 ml
    NUMBER + r'\s*' + _UNIT + r'\s+' + _TAKE + r'\b',                                      # 0,4 ml enjekte edilir
    r'\b(?:hamile|gebe|emzir|cocuk|bebek)\w*\s+(?:\w+\s+){0,2}(?:kullanilma|verilme|alinma|uygulanma)\w*',
    r'\b(?:burun|goz|kulak)\w*\s+(?:\w+\s+)?' + _COUNT + r'\s*' + _FORM + r'\b',             # her burun deliğine 2 püskürtme
))
# "Diğer ambalaj: 30 tablet", "7 yama içerir": what is in the pack ...
_PACK_LINE_RE = re.compile(r'\b(?:ambalaj|kutu|blister|formlar|formu|icer|adet|paket|acildiktan)\w*')
# ... and what may be: ten or more of them, without a word that says how often or at most.
_MANY_RE = re.compile(r'(?<![\d.,])\d{2,}\s*(?:(?:film|kapli|efervesan|cigneme|enterik)\s+)*(?:tablet|kapsul|draje|hap|ampul|flakon|supozituvar|fitil|'
                      r'sase|poset|yama|tb|tbl|kaps)')
# "Sabah kahvaltıdan 30 dakika önce 1 tablet", "Pzt-Çar-Cum 1 tablet diğer günler yarım tablet"
_WHEN_RE = re.compile(r'\b(?:sabah\w*|ogle\w*|ikindi\w*|aksam\w*|gece\w*|once|sonra|diger\s+gun\w*|gunler\w*|pzt|pazartesi|sali|car|'
                      r'carsamba|per|persembe|cum|cuma|cumartesi|cmt|pazar)\b')
_AGE_RE = re.compile(NUMBER + r'\s*(?:yas|ay|kg|kilo)\w*\s+(?:kucuk|alt|asagi|buyuk|uzeri|ustu)\w*')
_COUNT_FORM_RE = re.compile(r'(?<![\d.,a-z])' + _COUNT + r'\s*' + _FORM + r'\b')
_BARE_PACK_RE = re.compile(r'\W*(' + _COUNT + r')\s*(?:' + _FORM + r'|adet)\W*')
_BARE_COUNT_RE = re.compile(r'\W*\d\W*')      # "Akşam:" and "0" on the next line
_BARE_INSULIN_RE = re.compile(r'\W*' + NUMBER + r'\s*(?:iu|unite|u)(?![a-z\d])(?!\s*/)')      # "Sabah 20 IU akşam" + "14 IU"
# A usage that ends with one of these after its last amount waits for another amount: "ilk hafta yarım tablet, devamında".
_OPEN_END_RE = re.compile(r'\b(?:sabah\w*|ogle\w*|ikindi\w*|aksam\w*|gece\w*|once|sonra\w*|devam\w*|gun\w*|hafta\w*|saat\w*|yatmadan|yatarken|kez|kere|defa|'
                          r'pzt|pazartesi|sali|car|crs|carsamba|per|pers|persembe|cum|cuma|cumartesi|cmt|paz|pazar)\W*\Z')
# "Pzt Sal Çar Per" and then "1 ½ 1 ½": columns that were read as lines.
_COLUMNS_RE = re.compile(r'(?:\b(?:sabah|ogle|ikindi|aksam|gece|pzt|pts|sal|sali|crs|car|per|prs|cum|cmt|paz)\b\W+){2,}(?:\d|½|yarim)\s+(?:\d|½|yarim)(?![\d.,])(?!\s*' + _FORM + ')')
_LIMIT_RE, _TAKE_RE, _WHO_RE = (re.compile(r'\b' + p + r'\b') for p in (_LIMIT, _TAKE, _WHO))
_FREQUENCY_RE = re.compile(r'\b(?:gunde|haftada|ayda|saatte)\b')
_FORM_RE = re.compile(r'\b' + _FORM + r'\b')
_SPREAD_RE = re.compile(_TIMES + '|' + _SCHEDULE)
_MULTIPLIER_RE = re.compile(r'(?<![\d.,])\d\s?[x×]\s?(?=' + NUMBER + r'\s*(?:mg|mcg|iu)\b)')
_SPREAD_DAYS_RE = re.compile(_TIMES + r',?\s+\d{1,2}(?=\s*(?:gun|hafta|ay)\b)')      # "2x1 10 gün"
# "Günde l tablet": a digit read as a letter.
_LOST_COUNT_RE = re.compile(r"(?<![\w.,'’])[ilosz|!?](?![\w.,'’])\s*(?:kez|kere|defa|saatte|gunde|" + _FORM + r')\b')
# "12" and on the next line "saatte bir 1 kaşık": what is left says another interval, "once an hour". With the number alone on
# the line above, the other words that wait for one are held as well.
_LOST_INTERVAL_RE = re.compile(r'\W*(?:saatte\s+bir\b|saat\s+(?:ara|sonra|once)|(?:hafta|ay)\s+(?:boyunca|sure|ara)|gun\s+(?:sure|ara))')
_COUNT_ABOVE_RE = re.compile(r'\W*(?:\d{1,3}(?:\s?[-–]\s?\d{1,3})?|\d?[½¼¾])\W*')
_WANTS_COUNT_RE = re.compile(r'\W*(?:(?:gunde|haftada|ayda|yilda)\s+bir\b|(?:gun|hafta|ay|saat|kez|kere|defa|ogun|yas|kg|kilo)\b|' + _FORM + r'\b)')
_AGE_RANGE_RE = re.compile(r'(?<![\d.,])\d{1,3}\s?[-–]\s?\d{1,3}(?=\s*(?:yas|ay|kg|kilo)\w*\b)')
# What makes a line an unfinished one, or one that goes on from the line above. A line may also end with a number or
# "tok karnına" and be complete: it goes on only when the next one fits ("8 saatte bir" + "PAROL" does not).
_UNFINISHED_RE = re.compile(
    r'(?:[,+/&(\-–:]|\b(?:gunde|haftada|ayda|yilda|saatte|gunluk|haftalik|her|en|fazla|cok|maksimum|ve|veya|ya\s+da|ila|ile))\s*\Z')
_MAY_GO_ON_RE = re.compile(
    r'\b(?:ac|tok|sabah|ogle|aksam|gece|yarim|karnina|once|degil|\w+[dt][ae]n|' + _COUNT + r')\s*\Z')
_NEXT_WORD_RE = re.compile(r'\W*(?:' + _FORM + '|' + _TAKE + r')\b')
# ... and one whose rest is nowhere: "Günde 8 tabletten fazla" alone.
_CUT_OFF_RE = re.compile(r'\b(?:her|en|fazla|cok|maksimum|ve|veya|ya\s+da|ila|\w+[dt][ae]n)\W*\Z')
_LONG_NUMBER_RE = re.compile(r'\W*\d[\d ]{6,}\d\W*\Z')      # a barcode
_GOES_ON_RE = re.compile(
    r'\W*(?:fazla|alinma\w*|alma\w*|alin\w*|kullan\w*|kullanil\w*|degil|asma\w*|asil\w*|gecme\w*|gecil\w*|uygulan\w*|karnina|'
    r'kez|kere|defa|saatte|gunde|haftada|ayda|bir|bucuk|yarim|ve|veya|ila|ile|once\w*|sonra\w*|yemek\w*|ac|tok|icin\w*|icilme\w*|'
    r'verilme\w*|yutul\w*|cigne\w*|seklinde|olarak|gecme\w*)\b')
_NEGATION_RE = re.compile(r'\b(?:alinma\w*|alma[my]\w*|kullanma[my]\w*|kullanilma\w*|degil|asma\w*|asilma\w*|gecme[my]\w*|'
                          r'verilme\w*|uygulanma\w*|icilme\w*|yutma[my]\w*|fazla)\b')
_USAGE_LABEL_RE = re.compile(
    r'\W*(?:(?:onerilen\s+)?doz(?:u|aj|aji)?|kullanim(?:\s+(?:sekli|dozu|talimati))?|kullanilisi|pozoloji|s|d|kul)\s*[:=]\s*')
_HEADER_LABEL_RE = re.compile(r'\W*(?:(?:onerilen\s+)?doz\w*|kullanim\w*(?:\s+\w+)?|kullanilisi|pozoloji|s|d)\W*\Z')
_OTHER_VALUE_RE = re.compile(
    r'\b(?:s\.?k\.?t|tett|stt|exp|son\s+(?:kul|tuk)\w*|lot|parti|seri|barkod|ut|uretim|imal|fiyat\w*|tutar|toplam|tel|telefon)\b'
    r'\s*[:.]?|₺|\btl\b')
_DATE_LIKE_RE = re.compile(r'\d{1,4}\s?[./]\s?\d{1,2}\s?[./]\s?\d{2,4}|(?<![\d.,/])\d{1,2}[./]\d{4}(?!\d)')
_MONEY_LINE_RE = re.compile(r'₺|\btl\b|\btaksit|\bkampanya|\bindirim|\bkurus')
MAX_USAGE_CHARS, MAX_USAGE_LINES, MAX_LINE = 240, 10, 400

# --- Dose: every other line --------------------------------------------------------------------
# The third independent review (22 Dec 2026): a usage in words that the patterns above do not know was passed over in
# silence ("Her pazartesi 1 enjektör cilt altına" was heard as "10 mg"). More patterns would only move the gap. So a line is
# left out only when all of it is known to say nothing about how the medicine is taken: _HARMLESS_RES blanks what is known
# (names of substances and firms, forms, strengths, dates, codes, prices, storage), and what is left over is said as printed.
_WORDS_OF_FORM = (
    r'(?:film|kapli|efervesan|cigneme|agizda\s+dagilan|enterik|bolunebilir|yumusak|sert|uzatilmis|kontrollu|salim\w*|salinim\w*|modifiye|'
    r'pediatrik|steril|basincli|kuru|toz|granul|konsantre|kullanima\s+hazir|enjeksiyonluk|enjeksiyon\s+icin|infuzyon(?:luk)?|'
    r'inhalasyon(?:\s+icin)?|hazirlamak\s+icin|transdermal|oral(?=\s+(?:damla|suspansiyon|cozelti|solusyon|toz|jel|sprey|ampul))|im/oral)')
_FORM_WORDS = (
    r'(?:tablet|tableti|tabletler|tb|tbl|kapsul|kapsulu|kaps|draje|hap|surup|surubu|suspansiyon|solusyon|solusyonu|cozelti|cozeltisi|'
    r'emulsiyon|damla|damlasi|sprey|spreyi|krem|kremi|jel|jeli|emulgel|merhem|pomad|losyon|losyonu|fitil|supozituvar|ovul|flaster|bant|'
    r'yama|sase|poset|ampul|flakon|enjektor|kalem|kartus|sise|tup|kutu|blister|inhaler|diskus|turbuhaler|nebul|aerosol|doz|adet|'
    r'gargara|pastil|puskurtme|sampuan|sabun|tts|forte|plus|retard|fort)')
_BODY_FORM = r'(?:goz|burun|kulak)\s+(?:damlasi|spreyi|merhemi|pomadi)'
# International names end in fixed syllables; the salts and the vitamins are a closed list.
_SUBSTANCE = (
    r'(?:\w{2,}(?:sil+in|setamol|profen|pril|sartan|statin|prazol|dipin|olol|azepam|zolam|oksasin|misin|mis?in|siklin|formin|gliptin|'
    r'gliflozin|parin|tidin|triptan|setron|mab|konazol|zosin|terol|sonid|azon|olon|feron|barbital|fenak|oksikam|metazon|salisilat|'
    r'salisilik|feniramin|efedrin|efrin|amin|kain|kodein|tiroksin|tiazid|semid|lukast|parol|dronat|dronik|afil|oksetin|triptilin|'
    r'peridol|pidogrel|varin|ksaban|gatran|mustin|platin|taksel|trekat|treksat|trexat|zepin|pentin|pregabalin|barbamazepin|'
    r'klovir|siklovir|navir|buvir|nidazol|sefalosporin|sefuroksim|sefiksim|sefdinir|sefaleksin|glukonat|karbonat|kodon|sulin|sterol|'
    r'fibrat|stigmin|tropin|triol|ferol|prednizon)\b|'
    r'(?:mono|di|tri|hemi|seski)?(?:hidrat|hidroklorur|hidrobromur|klorur|maleat|fumarat|besilat|mesilat|tartrat|sitrat|suksinat|sulfat|'
    r'fosfat|asetat|nitrat|sodyum|potasyum|kalsiyum|magnezyum|cinko|demir|bakir|selenyum|iyot|hcl|trometamol|lizin)\b|'
    r'(?:\w+ik|folik)\s+asi[td]\w*|asi[td]\w*|(?:vitamin\w*\s+)?[abcdek]\d{0,2}\s+vitamin\w*|vitamin\w*(?:\s+[abcdek]\d{0,2}\b)?|'
    r'multivitamin\w*|domperidon|metoklopramid|levodopa|karbidopa|benserazid|metamizol|insulin(?:\s+\w{5,}(?:in|rt|ro|ek))?|omega\s?-?\s?3|probiyotik|parasetamol|kafein|ibuprofen|aspirin|melatonin|biotin)')
_FIRM = (
    r'(?:abdi\s+ibrahim|atabay|bayer|novartis|sanofi|pfizer|roche|deva|nobel|santa\s+farma|eczacibasi|zentiva|sandoz|bilim|mustafa\s+nevzat|'
    r'ali\s+raif|gsk|glaxo\w*|astrazeneca|astellas|merck|msd|abbott|abbvie|lilly|novo\s+nordisk|menarini|servier|boehringer|takeda|'
    r'berko|kocak(?:\s+farma)?|world\s+medicine|neutec|polifarma|gensenta|ilko|sanovel|recordati|drogsan|adeka|biofarma|farmasi|teva)')
_CODE = r'(?:\s*[a-z]{0,3}\d[\w./\-]*|\s+[a-z]\b)'
_HARMLESS_RES = tuple(re.compile(p) for p in (
    # advice that is on every box: ask, read the leaflet, keep it somewhere
    r'(?:lutfen\s+)?(?:doktor|hekim|eczaci)\w*(?:\s+(?:veya|ya\s+da|ve)\s+(?:doktor|hekim|eczaci)\w*)?\s+(?:danisin(?:iz)?|sorunuz)\b',
    r'(?:kullanmadan\s+once\s+)?(?:lutfen\s+)?(?:kullanma\s+talimat\w*|prospektus\w*)(?:\s+(?:dikkatlice\s+)?oku\w*)?|'
    r'\brecete\w*\s+(?:ile\s+)?satil\w*|\brecete(?:li|siz)\b',
    r"[^.;\n]*(?:°\s*c|sicaklik|sicakligi|buzdolab|serin|kuru\s+yer|isiktan|cocuklar\w*\s+\w*(?:eremey|goremey|erisemey|ulasamay)|"
    r"cocuklardan\s+uzak|ambalaj)[^.;\n]*\b(?:saklay\w*|saklan\w*|muhafaza|tutunuz|koruyunuz)\b[^.;\n]*",
    # who, where, what else is in it
    r'^\W*(?:sn|sayin|hasta(?:\s+adi\w*)?|adi?\s+soyadi?|dr|uzm|prof|doc|ecz|protokol|tarih|rp|dib)\s*[.:][^\n]*|^\W*(?:rp|dib)\W*$',
    r'\b(?:\w+\s+){0,3}eczane\w*(?:\s+\w+)?',
    r'(?:\w[\w.]*\s+){1,5}?(?:ilac(?:lari)?\s+)?(?:san(?:ayi)?\b\.?\s*(?:ve\s+)?(?:tic(?:aret)?\b\.?)?|ltd\b\.?|a\.\s?s\.?(?!\w)|pharma\w*|laboratuvar\w*|holding)[^\n]*',
    r'\b(?:ruhsat|uretici|uretim\s+yeri|made\s+in|imal\s+eden|www|tel|telefon|faks|mah|cad|sok|bulvar\w*|osb)\b[^\n]*|[^\n]*(?:\.com|\bno\s*:\s*\d)[^\n]*',
    r'\byardimci\s+madde[^\n]*',
    r'\b(?:(?:her\s+(?:bir\s+)?(?:film\s+|kapli\s+)*(?:tablet|kapsul|draje|sase|ampul|flakon|olcek)|etkin|etken)\s*(?:madde\w*)?\s*:?\s*)(?=[^\n]*(?:mg|mcg|iu|icer|:))',
    # codes, dates, prices
    r'\b(?:s\.?\s?k\.?\s?t\.?|tett|stt|exp\w*|son\s+(?:kul|tuk)\w*\.?(?:\s*tar\w*\.?)?|lot|parti|seri|barkod|p\.?\s?no|pno|batch|mfg|ut|ur\w*\.?\s?tar\w*\.?|'
    r'uretim|imal\w*|karekod|sn)(?![a-z])(?:\s*(?:no|tarih\w*|numarasi))?\s*[:;.,]?' + _CODE + '{0,2}',
    r'\b[ou][tr]\s*[:;.,]\s*\d[\d./]*',      # "ÜT" read as "OT" or "Ur"
    r'\d{1,4}\s?[./]\s?\d{1,2}\s?[./]\s?\d{2,4}|(?<![\d.,/])\d{1,2}[./]\d{4}(?!\d)',
    r'(?:\b(?:fiyat\w*|tutar\w*|toplam|kdv\s+dahil)\s*:?\s*)?(?:₺\s*' + NUMBER + '|' + NUMBER + r'\s*(?:₺|tl\b))',
    r'\bnet(?:\s+(?:miktar|agirlik))?\s*:?|\bagirlik\s*:?',
    # strengths, pack sizes, forms, substances, firms
    r'\b(?:her|bir)\s+kutu\w*|\btek\s+doz(?:luk)?(?=\s+(?:\d{2}|' + _FORM_WORDS + r'\b))',
    r"\b(?:sodyum|sofra\s+tuzu)\s*\(?\s*" + NUMBER + r"\s*mg\s*['’]?\s*dan\s+az",
    STRENGTH_RE.pattern, _PERCENT_RE.pattern,
    r'(?:' + NUMBER + r'\s*[x×]\s*)?(?<![\d.,\-/+])' + NUMBER + r"\s*(?:['’]?\s*l[iu]k?\s+)?(?:" + _WORDS_OF_FORM + r'\s+)*' + _FORM_WORDS
    + r'(?![a-z])(?:\s+(?:icerir|icermektedir))?',
    _BODY_FORM + r'(?![a-z])', r'\b' + _WORDS_OF_FORM + r'(?![a-z])', r'\b' + _FORM_WORDS + r'(?![a-z])', _EXCIPIENT_RE.pattern + r'(?:\s+monohidrat)?\b',
    r'\b' + _SUBSTANCE, r'\b' + _FIRM + r'\b(?:\s+ilac\w*)?',
    r'^\W*(?:adet|miktar|ilac(?:\s+adi)?|d)\s*:\s*(?:\d+\b)?|\b(?:icerir|icermektedir|icerigi|icindekiler)\b',
    r'\b(?:gida\s+takviyesi|takviye\s+edici\s+gida|agri\s+kesici|ates\s+dusurucu|antibiyotik|bitkisel|diger\s+(?:ambalaj|form)\w*)\b',
    r'^\W*(?:kullanim(?:\s+(?:sekli|dozu|talimati))?(?:\s+ve\s+doz\w*)?|kullanilisi|pozoloji|doz(?:u|aj|aji)?|uyari(?:lar)?|ilac\s+saatleri|s|d)\W*$',
    r'(?:\bbir\s+satir\s+)?' + re.escape(tr_fold(WITHHELD)),      # a masked barcode or lot number; beside a word of a usage the word stays
))
# Words of a usage or of a warning. They do not decide whether an unknown line is said (it is), only how: a line with one of
# them and a number belongs to the usage itself, and one word is enough to say it.
_SAYS_RE = re.compile(
    r'\b(?:sabah\w*|ogle\w*|ikindi\w*|aksam\w*|gece\w*|gunduz\w*|yatar\w*|yatma\w*|uyan\w*|gun\w*|hafta\w*|ay(?:da|lik|i|in|dan)?|yil(?:da|lik|dan)?|saat\w*|dakika\w*|'
    r'pazartesi\w*|sali|carsamba\w*|persembe\w*|cuma\w*|cumartesi\w*|pazar\w*|pzt|crs|per[sş]?|cum|cmt|paz|'
    r'yemek\w*|ogun\w*|kahvalti\w*|ac|tok|karn\w*|mide(?:ye|niz\w*|si\w*)?|su(?:yla|yu)?|sut(?:le|u|lu)?|alkol\w*|greyfurt\w*|yagli\w*|'
    r'agiz\w*|agzi\w*|dil(?:in|iniz|e|den)?(?:\s*alti\w*)?|dilalti\w*|goz(?:e|u|un|ler\w*|\w*ize?)?|kula[gk]\w*|bur[u]?n\w*|cil[dt](?:e|i|in|te|ten)?|deri\w*|yuz(?:e|u|une)?|makat\w*|rektal\w*|vajinal\w*|haricen|dahilen|topikal\w*|'
    r'kas\s+icine|altina|ustune|uzerine|icine|damar\w*|deltoid|uyluk\w*|karin\w*|'
    r'kez|kere|defa\w*|sefer\w*|yarim|yarisi\w*|ceyrek|bucuk|tek|cift|birer|ikiser|ucer|her|bir|iki|uc|dort|bes|alti|toplam|'
    r'en|fazla\w*|cok|az|azami|maksimum|minimum|sadece|yalniz\w*|haric\w*|disinda|kadar|asma\w*|asil\w*|asan\w*|doz\w*|'
    r'ilk|once\w*|sonra\w*|ara(?:yla|si\w*|lik\w*)?|boyunca|sure(?:yle|li|si)?|devam\w*|birlikte|beraber|ile|kesil\w*|birak\w*|basla(?:yin\w*|nir|ma\w*)|'
    r'durum\w*|halinde|gerek\w*|luzum\w*|ihtiyac\w*|olursa|olunca|varsa|yoksa|degil|yok|sakin\w*|sakinca\w*|dikkat\w*|uyari\w*|risk\w*|tehlike\w*|'
    r'zehir\w*|asiri|yasak\w*|hasta\w*|gebe\w*|hamile\w*|emzir\w*|cocuk\w*|bebek\w*|yenidogan\w*|yetiskin\w*|eriskin\w*|yas|yasin\w*|yasli\w*|'
    r'kan(?:da)?|kilo\w*|kg|kadin\w*|erkek\w*|doktor\w*|hekim\w*|eczaci\w*|agri\w*|ates\w*|seker\w*|tansiyon\w*|'
    r'\w+m[ae]y(?:in|iniz)|\w+m[ae]m[ae]li\w*|\w+m[ae]li\w*|\w{2,}[iu]n[iu]z|\w{2,}m[ae]z(?:lar|ler)?|\w{2,}(?:[iu]l[iu]r|[iu]n[iu]r|[ae]bilir)|'
    r'\w+(?:[iu]rsa|[iu]rse|arsa|erse|[iu]yorsa|[dt][iu]ysa|m[ae]zs[ae]|[dt][iu]k[cç]a|ysa|yse))\b|(?<=\d)(?:x|kez|gun|saat)|'
    r'(?<![\d.,:])(?:[01]?\d|2[0-4]):[0-5]\d(?![\d:])')
# Enough to be read as a usage on a label without a strength ("Aç veya tok alınabilir").
_INTAKE_RE = re.compile(r'\b(?:ac|tok)\s+(?:karn|veya|ya\s+da|ve|olarak|alin)|\b(?:makattan|rektal|vajinal|dil\s*alti|agizdan|haricen|dahilen|cilt\s+altina|'
                        r'kas\s+icine|(?:goze|goz\w*e|kulaga|buruna)\s+(?:\w*\s*damla|\d))|\bdamla\s+(?:sabah|aksam|gunde)\b')
_MEDICINE_FORM_RE = re.compile(r'\b(?:tablet|kapsul|draje|surup|surubu|supozituvar|fitil|ovul|ampul|flakon|sase|enjektor|damlasi|merhem|pomad|inhaler)\b')
_ONLY_WHEN_RE = re.compile(r'(?:\W*\b(?:sabah|ogle|ikindi|aksam|gece|pazartesi|sali|sal|carsamba|crs|car|persembe|prs|per|cuma|cum|cumartesi|cmt|pazar|paz|pzt|pts|s|o|a)\b)+\W*')
_ONLY_COUNTS_RE = re.compile(r'\W*(?:(?:\d{1,2}|yarim)?[½¼¾]?(?:[ \t|,/\-]+|\Z))+')
_GLUED_STRENGTH_RE = re.compile(r'(?<![\d.,])\d[\d.,]*\s?(?:mg|mcg|iu)\d')
_CLOCK_RE = re.compile(r'(?<![\d.,:])(?:[01]?\d|2[0-4])[:.][0-5]\d(?:\s+\d{1,2}(?=\s*(?:' + _FORM + r')\b)|(?![\d:]))')
# What the user is told instead of a line that is too long or that the two readings do not share: scene.unverified_note('rest').

Dose = namedtuple('Dose', 'strengths usage strength_spans usage_spans strength_doubts usage_doubts strength_unsure usage_unsure '
                          'named lines rest rest_spans rest_unsure')
# named: "BELOC 50 mg", "PANTPAS 40 mg" when there are several medicines. lines: [(phrase, True for one of rest)] in print order.
# rest: the lines that no usage rule knows, said as printed. rest_unsure: there is more of them than can be said.


def _unexplained(line):
    """The folded line with everything that is known to say nothing about how a medicine is taken blanked out."""
    for pattern in _HARMLESS_RES:
        line = pattern.sub(lambda m: ' ' * len(m.group(0)), line)
    return line


def _other_line(line, is_name, strong):
    """(None | 'usage' | 'rest', where it starts) for a line that no usage rule knows.

    is_name: the first line, whose unknown words are the product's name. strong: the label is a medicine's for certain."""
    left = _unexplained(line)
    strength = STRENGTH_RE.search(line)
    says = _SAYS_RE.search(left)
    head = left[:strength.start()] if strength else left if is_name else ''
    if re.search(r'[a-z]', head) and not _SAYS_RE.search(head):      # "BELOC ZOK 50 mg", "NOVOMİX 30"
        left = ' ' * len(head) + left[len(head):]
    word = re.search(r'[a-z]{3,}', left)
    amount = strength and _BARE_INSULIN_RE.fullmatch(line, strength.start())
    digit = re.search(r'\d', left) if amount or re.search(r'[a-z]', left) else None
    says = says or amount and digit      # "250-300: 6 ünite"
    if not (word or digit or says) or not strong and not says:
        return None, 0
    start = strength.end() if strength and head.strip() and not left[:strength.end()].strip() else 0
    counted = re.search(r'\d|½', line[start:]) or re.search(r'(?<![a-z\d])' + _COUNT + r'(?![a-z\d])', left) \
        or _OPEN_END_RE.search(line) or line.rstrip().endswith(':')
    packed = _MANY_RE.search(line) and not (_FREQUENCY_RE.search(line) or _LIMIT_RE.search(line))
    return ('usage' if says and counted and not packed else 'rest'), start


def is_telling(phrase):
    """Whether a printed line that only one channel has is worth a word: not a stray piece of the background."""
    folded = _unexplained(tr_fold(phrase))
    return bool(_SAYS_RE.search(folded)) or len(re.findall(r'(?=[a-z]*[aeiou])[a-z]{4,}', folded)) > 1


def _stray_mark(text, start, end):
    """Whether the number at text[start:end] has a mark glued to its front that may be a digit read wrong: "/5 mg" was "75 mg"
    (seed 49). Not a bullet or a plus, a bracket that is closed, a dash or a colon after a word, a slash after "ölçek", ")" or "250 mg".
    Letters and digits in front: number_is_piece."""
    head = text[text.rfind('\n', 0, start) + 1:start]
    if not head or head[-1].isspace() or head[-1].isalnum() or head[-1] in '.,+&*×•●▪·®™':
        return False
    if head[-1] in '([':
        return not re.match(r'[^()\[\]]{0,80}[)\]]', text[end:end + 81])
    if head[-1] in '-–—:=' and (head[-2:-1].isalnum() or head[-2:-1] in tuple(')]®™')):
        return False
    return not (head[-1] == '/' and re.search(r'(?:\)|\b' + _FORM + '|' + NUMBER + r'\s*' + _UNIT + r')/\Z', tr_fold(head)))


# A unit beside a number, or "mg" with something else in front, that STRENGTH_RE does not take for a strength: "200 ıng", "2OO mg".
_LIKE_A_UNIT_RE = re.compile(r'\d[\d.,]*\s?(?:m[gq]\w*|mcg\w*|(?:my|mag?|rng|rnq|ing|img|nig|iu|lu)(?![a-z\d])|g\s?/\s?ml\b)|(?<![a-z\d])(?:mg|mcg)(?![a-z\d])')


def strength_unread(text):
    """Whether a strength was seen and is neither said nor called doubtful: the listener must be told that it is missing."""
    dose = read_dose(text)
    if dose.strengths or dose.strength_unsure:
        return False
    folded = tr_fold(text or '')
    known = [m.span() for m in STRENGTH_RE.finditer(folded)] + list(dose.usage_spans)
    return any(not any(a < m.end() and m.start() < b for a, b in known) for m in _LIKE_A_UNIT_RE.finditer(folded))


def _is_strength(folded, match, line_start, line_end):
    """A strength of the medicine: not the pack's net weight or volume ("Net: 250 g", "30 g krem"), not an excipient."""
    before, after = folded[line_start:match.start()], folded[match.end():line_end]
    behind = re.split(r'[,;:()]|\.\s', after)[0]
    other = _EXCIPIENT_RE.search(behind)
    if other and re.search(_SAYS_RE.pattern + r'|\d', re.sub(r'\A\w*', '', behind[other.end():])):
        behind = ''      # "FLAGYL 500 mg Alkolle birlikte almayınız"
    if _EXCIPIENT_LINE_RE.search(before) or _EXCIPIENT_RE.search(re.split(r'[,;:()]|\.\s', before)[-1] + ' ' + behind) \
            or _NOT_MORE_THAN_RE.match(after):
        return False
    if _SALT_FIRST_RE.fullmatch(re.split(r'[,;:()]|\.\s', before)[-1]) and before.strip():
        return False     # "Sodyum 23 mg" is what else is in it; "Naproksen sodyum 550 mg" is the medicine
    parts = _STRENGTH_PART_RE.findall(match.group(0))
    if any(unit not in ('g', 'gr', 'gram', 'ml') or tail for _, unit, tail in parts):
        return True
    if _NET_WORD_RE.search(folded[line_start:line_end]):
        return False
    return parts[0][1] != 'ml' and bool(_GRAM_FORM_RE.match(after))


def _usage_starts(folded, start, end, has_strength):
    """Where the words of a usage start in this line; [] for any other line."""
    line = folded[start:end]
    if _MONEY_LINE_RE.search(line):
        return []
    found = [m.start() for pattern in _USAGE_RES for m in pattern.finditer(line)]
    times = _DAYTIME_RE.search(line)
    if times and (has_strength or _FORM_RE.search(line)):
        found.append(times.start())
    counted = _COUNT_FORM_RE.search(line)
    if _PACK_LINE_RE.search(line) and not (_LIMIT_RE.search(line) or _TAKE_RE.search(line)):
        counted = None
    if counted and (_LIMIT_RE.search(line) or _TAKE_RE.search(line) or _WHO_RE.search(line[:counted.start()])
                    or has_strength and _WHEN_RE.search(line)):
        found.append(counted.start())
    if _LIMIT_RE.search(line) and re.search(NUMBER + r'\s*(?:' + _UNIT + '|' + _FORM + r')', line):
        found.append(_LIMIT_RE.search(line).start())
    if has_strength:
        found += [m.start() for pattern in _MORE_USAGE_RES for m in pattern.finditer(line)]
    if has_strength and _AGE_RE.search(line) and _NEGATION_RE.search(line):
        found.append(_AGE_RE.search(line).start())      # "12 yaşından küçüklere verilmez"
    if _FREQUENCY_RE.search(line) and (_FORM_RE.search(line) or _FREQUENCY_RE.search(line).end() >= len(line.rstrip(' .:'))):
        found.append(_FREQUENCY_RE.search(line).start())      # "Günde l tablet", "Haftada" with the number on the next line
    return sorted(found)


def _usage_prefix(folded, start, first, end):
    """How much of the line stands before the usage and is said elsewhere: a label ("S:") or the name and the strength."""
    prefix = folded[start:first]
    label = _USAGE_LABEL_RE.match(folded, start)
    if label and label.end() <= first:
        return label.end()
    strength = None
    for strength in STRENGTH_RE.finditer(prefix):
        pass
    if strength is None or _WHO_RE.search(prefix) or _LIMIT_RE.search(prefix):
        return start
    if _BARE_INSULIN_RE.match(prefix):
        return start      # "20 IU akşam 14 IU"
    left = _unexplained(folded[start:end])[strength.end():first - start]
    return first if not re.search(r'[a-z]{2,}', left) else start + strength.end()


def _number_doubts(text, folded, start, end):
    """Spans of numbers in a usage that may be pieces or a range: "1-2 tablet", "2 5 damla", "Günde 2,5 ölçek"."""
    whole = [m.span() for pattern in (_SPREAD_RE, _SPREAD_DAYS_RE, _MULTIPLIER_RE, _AGE_RANGE_RE, _CLOCK_RE) for m in pattern.finditer(folded, start, end)]
    out = []
    for match in re.finditer(NUMBER, text[:end]):
        a, b = match.span()
        if a < start or any(s <= a and b <= e for s, e in whole):
            continue
        unit = re.match(r'\s*(?:' + _UNIT + ')', folded[b:end])
        tail = bool(unit and re.match(r'\s*/\s*\d', folded[b + unit.end():end])) or re.search(
            _UNIT + r'\s*/\s*\Z', folded[start:a]) is not None
        if number_is_piece(text, a, b, before=not tail) or unit and not tail and _stray_mark(text, a, b) or not NUMBER_FORM_RE.fullmatch(match.group(0)) \
                or not (unit or match.group(0).isdecimal()):
            out.append(with_neighbours(text, a, b))
    return out


def _tidy(text):
    return ' '.join(text.split()).strip(' \t|~_*•·;:,.-–')


WITHHELD_LINE = f'Bir satır {WITHHELD}'      # a line about the medicine that the two channels did not read the same
_WITHHELD_LINE_RE = re.compile(re.escape(tr_fold(WITHHELD_LINE)))
WITHHELD_USAGE = f'Kullanım: {WITHHELD}'      # a later reading of the masked text still knows that there was one
_WITHHELD_USAGE_RE = re.compile(r'kullan\w*(?:\s+\w+)?\s*:\s*' + re.escape(tr_fold(WITHHELD)))


@functools.lru_cache(maxsize=4)      # one answer asks for the same text several times; no more than the last reading stays
def read_dose(text):
    """The strengths and the printed usage of a medicine label (Dose), with what is doubtful about either."""
    text = text or ''
    folded = tr_fold(text)
    if len(folded) != len(text):      # a letter whose lower case is longer: positions would not match
        text = ''.join(ch if len(tr_fold(ch)) == 1 else ' ' for ch in text)
        folded = tr_fold(text)
    lines = _lines(text)
    any_strength = STRENGTH_RE.search(folded) is not None

    # 1. The lines that say how it is taken, with the lines they run on to. Of the others, those with something unknown.
    starts = {i: found for i, (a, b) in enumerate(lines) if (found := _usage_starts(folded, a, b, any_strength))}
    raw = [text[a:b].strip() for a, b in lines]
    flat = [folded[a:b].strip() for a, b in lines]
    unknown = _unknown_lines(folded, lines, starts)
    starts.update({i: [at] for i, (kind, at) in unknown.items() if kind == 'usage'})
    unknown = {i: at for i, (kind, at) in unknown.items() if kind == 'rest'}

    def other_value(i):      # never a part of a usage
        return bool(_OTHER_VALUE_RE.match(flat[i]) or _LONG_NUMBER_RE.match(flat[i]) or not re.search(r'[a-z\d]', flat[i]))

    def closed(i):      # nor are these, unless the line above stops in the middle: the pack, a strength of its own
        return other_value(i) or bool(_BARE_PACK_RE.fullmatch(flat[i]) or STRENGTH_RE.match(flat[i]))

    def apart(i):      # line i + 1 is a sentence of its own, not the other half of line i
        return raw[i][-1] in '.!?;' or raw[i + 1][0].isupper() and raw[i] + raw[i + 1] != (raw[i] + raw[i + 1]).upper() or raw[i + 1][0].isdigit()

    blocks, used = [], set()
    for i in sorted(starts):
        if i in used:
            continue
        first = last = i
        head = i - 1
        if head >= 0 and head not in used and head not in starts and not closed(head) and not STRENGTH_RE.search(flat[head]) \
                and not _HEADER_LABEL_RE.fullmatch(flat[head]) and not (head in unknown and apart(head)) and (
                    _WHO_RE.search(flat[head]) or _LIMIT_RE.search(flat[head]) or _NEGATION_RE.search(flat[head])
                    or (_UNFINISHED_RE.search(flat[head]) or _MAY_GO_ON_RE.search(flat[head])) and re.search(r'[a-z]', flat[head])
                    and _GOES_ON_RE.match(flat[head])):
            first = head
        elif head in unknown and head not in used and not apart(head):
            first = head      # "Yalnızca çarşamba" + "günleri 4 tablet"
        while last + 1 < len(lines):
            nxt = last + 1
            goes_on = (_UNFINISHED_RE.search(flat[last]) or raw[nxt][0].islower() and (nxt not in unknown or is_telling(raw[nxt])) or _GOES_ON_RE.match(flat[nxt])
                       or _MAY_GO_ON_RE.search(flat[last]) and _NEXT_WORD_RE.match(flat[nxt])
                       or _NEGATION_RE.search(flat[nxt]) and len(flat[nxt].split()) <= 4 and not (nxt in unknown and apart(last))
                       or nxt in unknown and not apart(last) and is_telling(raw[nxt]))
            if _BARE_INSULIN_RE.match(flat[nxt]) and _OPEN_END_RE.search(flat[last]):
                last = nxt
                continue
            own = nxt in starts and not (_UNFINISHED_RE.search(flat[last]) or raw[nxt][0].islower()
                                         or _NEGATION_RE.match(flat[nxt]))
            if not goes_on or own or other_value(nxt) or (closed(nxt) and not _UNFINISHED_RE.search(flat[last])) \
                    or _is_named_strength(flat[nxt]):
                break
            last = nxt
        blocks.append((first, last))
        used.update(range(first, last + 1))

    # 2. What each of them says, without a label or the product's name and strength in front.
    usage, usage_spans, usage_doubts, usage_unsure, printed = [], [], [], False, []
    for first, last in blocks:
        pieces = []
        for i in range(first, last + 1):
            a, b = lines[i]
            if i in starts and i == first:
                a = _usage_prefix(folded, a, a + starts[i][0], b)
            other = _OTHER_VALUE_RE.search(folded, a, b) or _DATE_LIKE_RE.search(folded, a, b)
            if other:
                usage_unsure = usage_unsure or i not in starts or other.start() <= a + max(0, starts[i][-1] - (a - lines[i][0]))
                b = a + len(folded[a:other.start()].rstrip())
            usage_doubts += _number_doubts(text, folded, a, b)
            usage_unsure = usage_unsure or bool(_LOST_COUNT_RE.search(folded, a, b)) or WITHHELD in text[a:b]
            if _tidy(text[a:b]):
                pieces.append(_tidy(text[a:b]) if last == first else ' '.join(text[a:b].split()))
                usage_spans.append((a, b))
        phrase = _tidy(' '.join(pieces))
        said = tr_fold(phrase)
        amount = _COUNT_FORM_RE.search(said) or _SPREAD_RE.search(said) or re.search(r'\b(?:haftalik|gunluk|aylik)\b.*' + _FORM, said) \
            or re.search(NUMBER + r'\s*' + _UNIT, said)
        waits = _OPEN_END_RE.search(said) is not None or raw[last].endswith(':')
        for i in (first - 1, last + 1):      # "Haftada 1 kez" and "4 tablet" on the next line: the amount, or the pack?
            pack = _BARE_PACK_RE.fullmatch(flat[i]) if 0 <= i < len(lines) and i not in used else None
            if pack and (not amount or waits and i > last) and not (pack.group(1).isdigit() and int(pack.group(1)) > 9):
                usage_unsure = True
        if waits and last + 1 < len(lines) and _BARE_COUNT_RE.fullmatch(flat[last + 1]) or _COLUMNS_RE.search(said):
            usage_unsure = True
        if _CUT_OFF_RE.search(said) or _MANY_RE.search(said) and not (_FREQUENCY_RE.search(said) or _LIMIT_RE.search(said)):
            usage_unsure = True
        if _LOST_INTERVAL_RE.match(said) or first and _COUNT_ABOVE_RE.fullmatch(flat[first - 1]) and _WANTS_COUNT_RE.match(said):
            usage_unsure = True
        if _FREQUENCY_RE.search(said) and not re.search(_SPREAD_RE.pattern + r'|(?<![a-z\d])' + _COUNT + r'(?![a-z\d])', said):
            usage_unsure = True
        if phrase and phrase not in usage:
            usage.append(phrase)
            printed.append((first, phrase, False))
    if usage_doubts or len(', '.join(usage)) > MAX_USAGE_CHARS or len(usage) > MAX_USAGE_LINES:
        usage_unsure = True
    when = [i for i, line in enumerate(flat) if _ONLY_WHEN_RE.fullmatch(line)]
    if when and any(_ONLY_COUNTS_RE.fullmatch(line) for line in flat):
        usage_unsure = True      # "Sabah Öğle Akşam" and "1 0 1" on lines of their own: a table that lost its columns

    # The other lines, as printed. With too many of them, or a number that may be a piece, the listener is told that there is more.
    rest, rest_spans, rest_unsure = [], [], False
    for i, at in sorted(unknown.items()):
        a, b = lines[i][0] + at, lines[i][1]
        phrase = _tidy(text[a:b])
        if i in used or not phrase or phrase in rest or phrase in usage:
            continue
        if _number_doubts(text, folded, a, b) or WITHHELD in phrase:
            rest_unsure = True
            continue
        rest.append(phrase)
        rest_spans.append((a, b))
        printed.append((i, phrase, True))
    if len(usage) + len(rest) > MAX_USAGE_LINES or len(', '.join(usage + rest)) > MAX_USAGE_CHARS:
        rest_unsure, rest, rest_spans = True, [], []
        printed = [x for x in printed if not x[2]]
    printed = [(phrase, other) for _, phrase, other in sorted(printed)]

    # 3. The strengths, outside those lines.
    strengths, spans, doubts, unsure, named = [], [], [], _GLUED_STRENGTH_RE.search(folded) is not None, []
    inside = [(min(s for s, _ in usage_spans[k:k + 1]), e) for k, (_, e) in enumerate(usage_spans)]
    for a, b in lines:
        found = list(STRENGTH_RE.finditer(folded, a, b))
        found += [m for m in _PERCENT_RE.finditer(folded, a, b) if _is_percent_strength(folded, m, a, b)
                  and not any(f.start() <= m.start() < f.end() for f in found)]
        for match in sorted(found, key=lambda m: m.start()):
            start, end = match.span()
            if any(s <= start < e for s, e in inside) or (match.re is STRENGTH_RE and not _is_strength(folded, match, a, b)):
                continue
            wrong = [m.span(1) for m in _STRENGTH_PART_RE.finditer(match.group(0))
                     if not NUMBER_FORM_RE.fullmatch(m.group(1))]
            goes_on = re.match(r'\s*/', folded[end:b]) or re.match(r'\s*/\s*\d', folded[end:])
            mark = text[start] != '%' and _stray_mark(text, start, end)
            if match.re is STRENGTH_RE and (wrong or goes_on or mark or number_is_piece(text, start, start + 1, after=False)):
                unsure = True
                doubts.append((min(with_neighbours(text, start, end)[0], start - mark), end))
                continue
            if match.re is _PERCENT_RE and (mark or not NUMBER_FORM_RE.fullmatch(match.group(1) or match.group(2))):
                unsure = True
                doubts.append((start - mark, end))
                continue
            part = ' '.join(text[start:end].split())
            spans.append((start, end))
            if part.lower() not in [p.lower() for p in strengths]:
                strengths.append(part)
            if match is found[0]:
                name = _unexplained(folded[a:b])[:start - a]
                named.append((' '.join(text[a:end].split()).strip(' -*•'), re.search(r'[a-z]{3,}', name) is not None))
            elif named:
                named.append((part, False))
        for match in re.finditer(re.escape(tr_fold(WITHHELD)) + r'\s*' + _UNIT, folded[a:b]) if WITHHELD in text[a:b] else ():
            unsure = True      # masked before: still seen, still not sure
    if len(strengths) > MAX_STRENGTHS:
        strengths, unsure = [], True
    usage_unsure = usage_unsure or _WITHHELD_USAGE_RE.search(folded) is not None
    rest_unsure = rest_unsure or _WITHHELD_LINE_RE.search(folded) is not None
    several = len({tr_fold(phrase) for phrase, has_name in named if has_name}) > 1
    named = list(dict.fromkeys(phrase for phrase, _ in named)) if several and strengths else []
    return Dose(strengths, usage, spans, usage_spans, doubts, usage_doubts, unsure, usage_unsure, named, printed, rest, rest_spans, rest_unsure)


def _is_percent_strength(folded, match, a, b):
    """Whether the percentage in the line from a to b is a strength, and not a discount, fat, cotton or a daily need."""
    line = folded[a:b]
    if _PERCENT_OTHER_RE.search(line):
        return False
    if _PERCENT_FORM_RE.search(line) or _LOW_PERCENT_RE.match(folded, match.start()):
        return True
    if int(re.match(r'\d+', match.group(1) or match.group(2)).group()) >= 90:
        return False
    alone = not re.search(r'[a-z]', re.sub(r'\d\s*ml\b|\bampul\b', ' ', line))      # the name may be on the line above
    above = folded[:a].rstrip('\r\n ').rpartition('\n')[2] if alone else ''
    return any(_PERCENT_NAME_RE.search(x) and not _PERCENT_OTHER_RE.search(x) for x in (line, above)) or _PERCENT_LABEL_RE.search(folded) is not None


# "PARASETAMOL" alone on a line above the others: a medicine without its strength or form.
_NAME_ALONE_RE = re.compile(r'\A\W*(?!(?:amazon|pantolon|vitamin\w*|kolesterol|demir|bakir|asit\w*|duvarin|ortamin|baglamin)\b)' + _SUBSTANCE + r'\W*(?:\n|\Z)')


def is_medicine(text):
    """Whether a strength, the form or the name of a medicine is printed: not a letter that says "her gün saat 9:00"."""
    if _NAME_ALONE_RE.search(tr_fold(text or '')):
        return True
    dose = read_dose(text)
    return bool(dose.strengths or dose.strength_unsure) or bool(dose.usage or dose.rest or dose.usage_unsure or dose.rest_unsure) and re.search(
        _MEDICINE_FORM_RE.pattern + r'(?!\s+(?:bilgisayar|pc|kilif))', tr_fold(text or '')) is not None


def telling_lines(text, certain=False):
    """[(start, end, is it a usage?)] of the lines that say how a medicine is taken, or that no rule knows and that are worth a word.
    certain: it is known to be a medicine's label, whatever is left of its strength in the text."""
    text = ''.join(ch if len(tr_fold(ch)) == 1 else ' ' for ch in text or '')
    folded, lines = tr_fold(text), _lines(text)
    any_strength = STRENGTH_RE.search(folded) is not None
    starts = {i: found for i, (a, b) in enumerate(lines) if (found := _usage_starts(folded, a, b, any_strength))}
    unknown = _unknown_lines(folded, lines, starts, certain or _NAME_ALONE_RE.search(folded) is not None)
    return [(a, b, i in starts or unknown[i][0] == 'usage') for i, (a, b) in enumerate(lines)
            if i in starts or i in unknown and (unknown[i][0] == 'usage' or is_telling(text[a:b][:MAX_LINE]))]


# A shelf label or a pack of food: its unknown lines are names ("Tam Buğday Ekmeği"), and only a word of a warning counts there.
_SHOP_RE = re.compile(r'\bfiyat|₺|\btl\b|\bnet\b\W*\d')
_PRICE_LINE_RE = re.compile(r'\bfiyat|₺|\btl\b|\bt[uli]{0,2}\W?i?kg\b|\bbirim\b')


def unknown_line(text, said=''):
    """Whether a line has words that are not known to be harmless and that `said` does not have, medicine or not: a dose must not
    be called "not seen" over it."""
    shop = _SHOP_RE.search(tr_fold(text or '')) is not None
    for a, b in _lines(text or ''):
        line = tr_fold((text or '')[a:b])
        left = _unexplained(line[:MAX_LINE]) + line[MAX_LINE:]
        if shop and (_PRICE_LINE_RE.search(line) or not _SAYS_RE.search(left)):
            continue
        if re.search(r'(?=[a-z]*[aeiou])[a-z]{4,}', left) and usage_canon(line) != usage_canon(said)[:len(usage_canon(line))]:
            return True
    return False


def _unknown_lines(folded, lines, starts, certain=False):
    """{line: ('usage' | 'rest', where it starts)} for the lines in which something is left that no rule knows."""
    def strong(i):
        a, b = lines[i]
        return any(_is_strength(folded, m, a, b) and not re.fullmatch(NUMBER + r'\s*(?:gr?|gram|ml)', m.group(0))
                   for m in STRENGTH_RE.finditer(folded, a, b))
    medicine = bool(starts) or any(map(strong, range(len(lines)))) or _LOW_PERCENT_RE.search(folded) is not None \
        or any(_is_percent_strength(folded, m, a, b) for a, b in lines for m in _PERCENT_RE.finditer(folded, a, b))
    medicine = medicine or certain
    form = medicine or _MEDICINE_FORM_RE.search(folded)
    name = next((i for i, (a, b) in enumerate(lines) if STRENGTH_RE.search(folded, a, b) or _PERCENT_NAME_RE.search(folded, a, b)
                 or re.search(r'\b' + _SUBSTANCE, folded[a:b]) or re.search(r'[a-z]{2,}', _unexplained(folded[a:b][:MAX_LINE]))), None)
    out = {}
    for i, (a, b) in enumerate(lines):
        line = folded[a:b]
        if i in starts or not form and not _INTAKE_RE.search(line):
            continue
        kind, at = ('rest', 0) if b - a > MAX_LINE else _other_line(line, i == name, medicine)
        if kind:
            out[i] = kind, at
    return out


def find_dosage(text, skip=()):
    """The strengths and then the printed usage and the lines beside it, joined with ", ". One doubtful strength spoils them
    all; with a doubtful usage the strengths alone are the value and 'usage' is unsure. 'rest' is unsure: there is more on the
    label. skip: lines of the rest that the second channel did not read the same; all of them with None."""
    dose = read_dose(text)
    strengths = dose.named or dose.strengths
    lines = [phrase for phrase, other in dose.lines if not other or skip is not None and phrase not in skip]
    more = ('rest',) if dose.rest_unsure else ()
    doubts = tuple(dose.strength_doubts) + tuple(dose.usage_doubts)
    if dose.strength_unsure or (dose.usage_unsure and not dose.strengths):
        return Finding(None, (), doubts, ('dosage',))
    if dose.usage_unsure:
        return Finding(', '.join(strengths), tuple(dose.strength_spans), doubts, ('usage',))
    if not strengths and not lines:
        return Finding(None, (), (), more)
    return Finding(', '.join(strengths + lines), tuple(dose.strength_spans) + tuple(dose.usage_spans), doubts, more)


def split_dosage(value):
    """(strengths, usage) of a find_dosage value: "2,5 mg, Haftada 1 kez 4 tablet" -> ("2,5 mg", "Haftada 1 kez 4 tablet")."""
    parts = (value or '').split(', ')
    count = 0
    while count < len(parts) and (STRENGTH_RE.fullmatch(tr_fold(parts[count])) or _PERCENT_RE.fullmatch(parts[count])
                                  or _is_named_strength(tr_fold(parts[count]))):
        count += 1
    return ', '.join(parts[:count]), ', '.join(parts[count:])


def _is_named_strength(part):
    """"BELOC 50 mg", not "Kilo başına 25 mg"."""
    match = next((m for m in STRENGTH_RE.finditer(part) if m.end() == len(part)), None)
    return bool(match and re.search(r'[a-z]{3,}', part[:match.start()]) and not _SAYS_RE.search(part[:match.start()]))


def strength_canon(value):
    """The strengths of a value, comparable: "2.5 mg" == "2,5 mg", "100 IU/ml" == "100 Ü/ml", "5 mg/5 ml" != "5 mg". Of
    several medicines ("BELOC 50 mg, PANTPAS 40 mg") the order counts too."""
    out, named = [], False
    for part in filter(None, (value or '').split(', ')):
        folded = tr_fold(part)
        named = named or _is_named_strength(folded)
        percent = _PERCENT_RE.fullmatch(folded)
        if percent:
            out.append(('%', _canon_dose_number(percent.group(1) or percent.group(2))))
            continue
        for number, unit, tail in _STRENGTH_PART_RE.findall(folded):
            per = re.search(NUMBER, tail)
            out.append((_canon_dose_number(number), _canon_unit(unit), _canon_dose_number(per.group(0)) if per else None,
                        re.sub(r'[^a-z]', '', tail)))
    return tuple((*part, i) if len(part) > 2 else part for i, part in enumerate(out)) if named else tuple(sorted(out, key=repr))


def _canon_unit(unit):
    unit = re.sub(r'[\s.\-]', '', unit)
    if re.fullmatch(r'(?:antixa)?(?:iu|unite|u)', unit):
        return 'iu'
    return {'µg': 'mcg', 'μg': 'mcg', 'mikrogram': 'mcg', 'miligram': 'mg', 'gram': 'g', 'gr': 'g'}.get(unit, unit)


_SAME_WORDS = {'bir': '1', 'iki': '2', 'uc': '3', 'dort': '4', 'bes': '5', 'alti': '6', 'yedi': '7', 'sekiz': '8', 'dokuz': '9',
               'on': '10', 'kere': 'kez', 'defa': 'kez'}


def usage_canon(value):
    """The words and the numbers of a usage in their order, without case, accents and marks: "Aç karnına" != "Tok karnına",
    "günde 3 kez 2 tablet" != "günde 3 kez 1 tablet". "iki defa" is "2 kez"."""
    folded = re.sub(r'(?<=\d)\s*[x×*]\s*(?=\d)', 'x', tr_fold(value or ''))
    return tuple(_SAME_WORDS.get(word, word) for word in re.findall(
        r'\d+(?:[.,]\d+)*|[a-z]+|[+/%\-](?=\s*\d)', folded.replace('µg', 'mcg').replace('μg', 'mcg')))


# --- Price -------------------------------------------------------------------------------------
_LIRA = r"(?:₺|tl(?![a-z])|try\b)"
_FOREIGN = r'(?:€|\$|£|eur(?:o|os)?\b|avro\b|usd\b|dolar\w*|gbp\b|sterlin\w*)'
_SUPER = '⁰¹²³⁴⁵⁶⁷⁸⁹'
_MASKED = re.escape(tr_fold(WITHHELD))
_AMOUNT_RE = re.compile(
    r'(?P<foreign>' + _FOREIGN + r'\s*' + NUMBER + '|' + NUMBER + r'\s*' + _FOREIGN + ')|'
    r'(?P<lira>' + NUMBER + '|' + _MASKED + r')[' + _SUPER + r']*\s*' + _LIRA + r'(?P<kurus_after>\s*\d{1,2}\s*(?:kr\b|krs\b|kuru\w*))?|'
    r'(?P<masked>' + _MASKED + r')\s*(?:kuru\w*|krs?\b)|'
    r'(?P<kurus>' + NUMBER + r')\s*(?:kurus\w*|krs?\b)|'
    + _LIRA + r'\s*(?P<after>' + NUMBER + '|' + _MASKED + ')')
_PLAIN_AMOUNT_RE = re.compile(r'(?<![\d.,/%])\d{1,3}(?:[.,]\d{3})*[.,]\d{2}(?![\d/]|[.,]\d|\s*(?:%|kg|gr?|lt?|ml|mg|mcg|cm|mm|m)(?![a-z]))'
                              r'|(?<![\d.,/%])\d+[.,]\d{2}(?![\d/]|[.,]\d|\s*(?:%|kg|gr?|lt?|ml|mg|mcg|cm|mm|m)(?![a-z]))')
_PRICE_LABEL_RE = re.compile(r'(?<![a-z])(?:genel\s+toplam|toplam|tutar\w*|odenecek|fiyat\w*)')
_LABEL_DOT_RE = re.compile(_PRICE_LABEL_RE.pattern + r'\.\Z')      # "FİYAT.221,69 TL": the colon read as a dot
# An amount without a currency that was masked before: "GENEL TOPLAM (emin değilim)", not "Fiyat değişim tarihi: (emin değilim)".
_MASKED_AFTER_LABEL_RE = re.compile(r'\w*(?:(?!tarih|degis|adet|kod)[^\d(])*(?P<number>' + _MASKED + r')(?![ \t]*[a-z])')
_AFTER_LABEL_RE = re.compile(r'\w*[ \t]*[:;,.\-]?\s*\*?\s*(?P<number>' + NUMBER + r')(?![.,]?\d)(?=[ \t]*[.,;:]?[ \t]*(?:\n|\Z)|[ \t]+\d)')
_PER = r'(?:kg|kilo\w*|gr?|gram|lt?|litre\w*|ml|adet|ad|paket|m|metre\w*|rulo|yikama|yaprak|tablet|kapsul|porsiyon|saat|km|gun|ay)'
_UNIT_AFTER_RE = re.compile(r'\s*(?:₺|tl)?\s*/\s*(?:1\s*)?' + _PER + r'(?![a-z])')
_UNIT_BEFORE_RE = re.compile(
    r'b[il1|]r[il1|]m|(?<![a-z])' + _PER + r'\s*(?:fiyat\w*|\W*=)|\A\W*(?:1|100)\s*(?:kg|kilo|gr?|gram|lt?|litre|ml|rulo|yikama|yaprak|tablet|kapsul)'
    r'\b\W*\Z|(?<![a-z\d.,])(?<!\d\s)(?:kg|kilo|litre|km)\W*\Z')
_OLD_RE = re.compile(r'(?<![a-z])(?:eski|onceki|en\s+dusuk)')
_LIST_RE = re.compile(r'(?<![a-z])(?:liste|normal|piyasa|etiket|tavsiye)')
_NOT_THE_PRICE_RE = re.compile(
    r'kdv(?!\s*(?:dahil|li))|(?<![a-z])(?:otv|haric|indirim(?!li)|iskonto|para\s*ustu|nakit|kredi|banka|kart(?!us|on|al)|visa|master|kazan|tasarruf|'
    r'bakiye|kalan|limit|depozito|kapora|kargo|teslimat|kurye|taksit|aylik|ayda|guvence|gecikme|faiz|puan|kupon|hediye|bahsis|'
    r'pesinat|acilis|ara\s*(?:toplam|tutar)|2\.?\s*urun|ikinci|en\s+az|minimum|alt\s+limit|uye|asgari|matrah|iade|yillik)|\d\s*[x×*]\s*\Z|'
    r'(?:\A|\s)[-–−]\Z')      # "KAHVE -95,00 TL": taken off or given back
_NOT_THE_PRICE_AFTER_RE = re.compile(
    r"\W*(?:indirim|kazan|tasarruf|iade|hediye|puan|(?:ve\s+)?(?:uzeri|ustu|alti)|[x×*]\s*\d|taksit|['’]?\s*[dt][ae]n\s+(?:basla|itibaren))")
_FINAL_LABELS = (      # the label right in front of the amount; the first that fits counts
    (6, re.compile(r'(?<![a-z])(?:odenecek|odenmesi\s+gereken|tahsil)')),
    (5, re.compile(r'(?<![a-z])(?:genel|net)\s+(?:toplam|tutar)|vergiler\s+dahil')),
    (4, re.compile(r'(?<![a-z])(?:toplam|tutar)')),
    (3, re.compile(r'(?<![a-z])(?:indirimli|yeni|satis|kasa|kampanya\w*|pesin|fiyatimiz)|kdv\s*(?:dahil|li)')),
    (2, re.compile(r'(?<![a-z])fiyat')),
)
# A price that not everyone pays, or not for this alone. Beside one of these only a total is the price (third review, 22 Dec 2026).
_CONDITION_RE = re.compile(
    r'(?<![a-z])(?:uye(?:ler\w*|lik|ye|nin|lere)?\b|kart(?:la|li|siz)\b|kart\w*\s+(?:fiyat|ozel)|card|money|club|mobil\w*|uygulamada|kasada|sepette|asgari|donem\s+borc|'
    r'yillik|ikinci\s+urun|ilk\s+(?:siparis|alisveris)|(?:siparis|musteri)\w*\s+ozel|(?:uzeri|ustu)\w*\s+(?:alisveris|siparis|sepet)|'
    r'tl\s+ve\s+(?:uzeri|ustu)(?!\w*\s+(?:kargo|teslimat|kurye|ucretsiz)))|(?<!\d)\d\.\s*urun')
_CREDIT_RE = re.compile(r'(?<![a-z\d])taksitli\s+(?:satis\s+)?(?:(?:fiyat|tutar|toplam)\w*\s*)?:?\s*(?:₺\s*)?(' + NUMBER + ')')
# "1 KG 149,90 TL" beside "500 G 79,90 TL": a price per kilo when the other one is its half, else a second pack.
_PER_PACK_RE = re.compile(r'(?:\A|\n)\W*(?P<number>1|100)\s*(?P<unit>kg|kilo|gr?|gram|lt?|litre|ml)\s+₺?\s*(?P<amount>' + NUMBER + r')\s*(?:tl|₺)?(?=\s|\Z)')
# "Öğrenci fiyatı 40,00", "Tam fiyat 60,00": a word that is not known to name the price for everyone says whose price it is.
_WHOSE_PRICE_RE = re.compile(r'([a-z]{3,})\s+fiyat')
_ANYONES_PRICE_RE = re.compile(r'(?:satis|indirimli|indirim|yeni|kasa|kampanya\w*|pesin|son|net|birim|eski|onceki|liste|normal|piyasa|etiket|tavsiye|perakende|urun|raf|dahil|'
                               r'toplam|guncel|en\s+dusuk|tek|adet|paket|kilo|litre)\Z')
_PACK_RE = re.compile(r'(?<![\d.,/])(?P<number>\d+(?:[.,]\d+)?)\s*(?P<unit>kg|kilo|gr?|gram|lt?|litre|ml|cl)\b(?!\s*(?:=|:|/|fiyat|[x×]))')
_COLUMN_LABEL_RE = re.compile(r'matrah|kdv(?!\s*(?:dahil|li))|toplam|tutar|iskonto|indirim(?!li)')
_LONE_AMOUNT_RE = re.compile(r'(?:\A|\n)[^\w\n]*\d{1,3}(?:\.?\d{3})*[.,]\d{2}[^\w\n]*(?=\n|\Z)|\b(?:was|now|price|kg)\W{1,3}\d+[.,]\d{2}(?!\d)|\d\s*lira\b')
_DISCOUNT_LINE_RE = re.compile(r'(?<![a-z])(?:indirim(?!li)|iskonto)')
_COUNT_ONLY_RE = re.compile(r'(?<![a-z])(?:genel\s+toplam|toplam|tutar\w*|odenecek)\W*\d+\s*[a-z]')
_BANKNOTE_RE = re.compile(r'(?<!\d)(5|10|20|50|100|200)\s*(?:turk\s+lirasi|lira)\b')
_LIRA_WORDS_RE = re.compile('(' + NUMBER + r')\s*turk\s+lirasi\b')

_Amount = namedtuple('_Amount', 'value rank start end doubt masked line bare')     # bare: a whole number without a currency


def _amounts(text, folded):
    """Every amount of money with the rank its line gives it: 0-6, -1 for a list price, None when it is no price."""
    lines, out = _lines(text), []
    for number, (a, b) in enumerate(lines):
        line = folded[a:b]
        hits = []
        for match in _AMOUNT_RE.finditer(line):
            name = next(n for n in ('foreign', 'lira', 'masked', 'kurus', 'after') if match.group(n))
            hits.append((match.start(), match.end(), name, match.span(name), match))
        taken = [h[:2] for h in hits]
        alone = re.fullmatch(r'\W*\d+[.,]\d{2}\W*', line) and number and not re.search(r'\d[.,]\d{2}\b', folded[slice(*lines[number - 1])])
        if _PRICE_LABEL_RE.search(line) or (alone and _PRICE_LABEL_RE.search(folded[slice(*lines[number - 1])])):
            for match in _PLAIN_AMOUNT_RE.finditer(line):
                if not any(s < match.end() and match.start() < e for s, e in taken):
                    hits.append((*match.span(), 'plain', match.span(), match))
                    taken.append(match.span())
        for label in _PRICE_LABEL_RE.finditer(line):      # "TOPLAM: 486": a whole number alone after its label
            match = _MASKED_AFTER_LABEL_RE.match(folded, a + label.end())
            if match and match.end() - a - label.end() <= 60:
                s, e = (n - a for n in match.span('number'))
                if not any(x < e and s < y for x, y in taken) and (e <= b - a or not re.search(r'[a-z\d]', folded[a + label.end():b])):
                    hits.append((s, e, 'masked', (s, e), match))
                    taken.append((s, e))
            match = _AFTER_LABEL_RE.match(folded, a + label.end())
            if match:
                s, e = (n - a for n in match.span('number'))
                if e - s <= 6 and not any(x < e and s < y for x, y in taken):
                    hits.append((s, e, 'plain', (s, e), match))
                    taken.append((s, e))
        hits.sort(key=lambda h: h[0])
        # "MATRAH KDV G.TOPLAM 100,00 20,00 120,00": the names first, then their amounts
        columns = len(hits) > 1 and len(_COLUMN_LABEL_RE.findall(line[:hits[0][0]])) > 1 and not _COLUMN_LABEL_RE.search(line, hits[0][1])
        for k, (start, end, name, (s, e), match) in enumerate(hits):
            before = line[hits[k - 1][1] if k else 0:start]
            after = line[end:hits[k + 1][0] if k + 1 < len(hits) else len(line)]
            context = before
            if not re.search(r'[a-z]', line[:start] + after) and number:      # the amount stands alone: its label is above
                above = folded[slice(*lines[number - 1])]
                if not _AMOUNT_RE.search(above) and not _PLAIN_AMOUNT_RE.search(above) and _PRICE_LABEL_RE.search(above):
                    context = above + ' ' + before
            label = next((rank for rank, pattern in _FINAL_LABELS if pattern.search(context)), 0)
            if _UNIT_AFTER_RE.match(folded, a + end) or _UNIT_BEFORE_RE.search(before) or _NOT_THE_PRICE_AFTER_RE.match(after) \
                    or _OLD_RE.search(context) or _NOT_THE_PRICE_RE.search(before) or columns:
                label = None
            elif _LIST_RE.search(context) and label in (0, 2):
                label = -1
            raw = text[a + s:a + e]
            whole = (a + s, a + e)
            kurus = match.groupdict().get('kurus_after')
            doubt = name in ('foreign', 'masked') or raw == WITHHELD or bool(kurus) or not AMOUNT_FORM_RE.fullmatch(raw)
            marked = doubt and name != 'foreign'
            if not doubt:
                left = bool(re.search(r'[ \t][.,]\Z|,\Z', text[max(0, a + s - 2):a + s])) if name in ('after', 'plain') else \
                    number_is_piece(text, *whole, after=False) and not _LABEL_DOT_RE.search(line[:s])
                piece = left or number_is_piece(text, *whole, before=False) or text[a + e:a + e + 1] in tuple(_SUPER)
                near = [folded[slice(*lines[n])].strip(' ₺,.') for n in (number - 1, number + 1) if 0 <= n < len(lines)]
                split = raw.isdecimal() and not re.search(r'[a-z]', re.sub(_LIRA, '', line)) and any(
                    re.fullmatch(r'\d{1,4}', n) for n in near)      # "45" and "90 TL" on two lines: 45,90?
                doubt = marked = piece or split
            if kurus:
                whole = (whole[0], a + match.end('kurus_after') - len(re.search(r'\s*[a-z]*\Z', kurus).group(0)))
            elif marked:
                whole = with_neighbours(text, *whole)
                whole = (whole[0], re.compile('[' + _SUPER + ']*').match(text, whole[1]).end())
            value = None if doubt else raw + (' kuruş' if name == 'kurus' else ' TL')
            out.append(_Amount(value, label, *whole, doubt, marked, number, name == 'plain' and raw.isdecimal()))
    return out, lines


def without_leaders(text):
    """"Lahmacun.........85 TL": the dots lead to the amount and are no part of it. The length stays the same."""
    return re.sub(r'[.·_]{3,}|…', lambda dots: ' ' + '~' * (len(dots.group(0)) - 2) + ' ' * (len(dots.group(0)) > 1), text or '')


def _in_grams(number, unit):
    """(is it a liquid?, how much) of a pack, in grams or millilitres."""
    return unit in ('l', 'lt', 'litre', 'ml', 'cl'), float(number.replace(',', '.')) * (
        1000 if unit in ('kg', 'kilo', 'l', 'lt', 'litre') else 10 if unit == 'cl' else 1)


def _another_pack(folded, value):
    """True when a line "1 KG 149,90 TL" is not the price per kilo of the pack that costs `value`."""
    per = _PER_PACK_RE.search(folded)
    if not per:
        return False
    one, packs = _in_grams(per.group('number'), per.group('unit')), set()
    for match in _PACK_RE.finditer(folded):
        times = re.search(r'(?<!\d)(\d{1,2})\s*[x×]\s*\Z', folded[:match.start()])      # "SU 6x1,5 L"
        liquid, size = _in_grams(match.group('number'), match.group('unit'))
        packs.add((liquid, size * int(times.group(1) if times else 1)))
    packs.discard(one)
    if len(packs) != 1:
        return bool(packs)
    (liquid, size), (per_liquid, per_size) = packs.pop(), one
    want = float(price_value(per.group('amount'))) * size / per_size
    return liquid != per_liquid or abs(want - float(price_value(value))) > max(0.02, 0.005 * want)


def _several_packs(folded):
    """True for "1 KG 89,90 TL" and "500 G" on one label: which of them is the amount for? "1 KG = 46,60 TL" is a unit price."""
    sizes = set()
    for match in _PACK_RE.finditer(folded):
        if re.search(r'/\s*\Z' + (r'|(?:\A|\n)\W*\Z' if match.group('number') in ('1', '100') else ''), folded[:match.start()]):
            continue
        sizes.add(_in_grams(match.group('number'), match.group('unit')))
    return len(sizes) > 1


def find_price(text):
    """The final amount to pay: the one its label names as such, or the only amount there is.

    Never a unit price ("Birim fiyat ... TL/kg"), an old price, a subtotal, VAT, a discount, an instalment or the change;
    several amounts without a deciding label, and any other currency, are "seen, not sure". Which of them it is may be
    unclear while every one was read right, so only numbers that may be pieces are masked (doubts)."""
    text = without_leaders(text)
    folded = tr_fold(text)
    if len(folded) != len(text):
        text = ''.join(ch if len(tr_fold(ch)) == 1 else ' ' for ch in text)
        folded = tr_fold(text)
    amounts, lines = _amounts(text, folded)
    doubts = tuple((x.start, x.end) for x in amounts if x.masked)
    if not amounts:
        note = _BANKNOTE_RE.search(folded)
        if note and not number_is_piece(text, *note.span(1), after=False):
            return Finding(note.group(1) + ' TL', (note.span(1),), (), ())
        words = _LIRA_WORDS_RE.search(folded)
        if words:
            return Finding(None, (), (with_neighbours(text, *words.span(1)),), ('price',))
        if _PRICE_LABEL_RE.search(folded) and any(re.fullmatch(r'\W*\d+[.,]\d{2}\W*', folded[a:b]) for a, b in lines):
            return Finding(None, (), (), ('price',))      # "FİYAT", "ADET", "45,90", "2": a table
        if _LONE_AMOUNT_RE.search(folded):
            return Finding(None, (), (), ('price',))      # "MUZ KG", "69,95"; "KİTAP 125 LİRA": seen, so not denied
        return NOTHING
    unsure = Finding(None, (), doubts, ('price',))
    usable = [x for x in amounts if x.rank is not None]
    if not usable:
        return unsure if any(x.value or x.doubt for x in amounts) else NOTHING
    if any(x.rank >= 4 and not x.bare for x in usable):
        usable = [x for x in usable if not x.bare]      # "TOPLAM 5" (items) and "TOPLAM TUTAR 120,50"
    best = max(x.rank for x in usable)
    chosen = [x for x in usable if x.rank == best]
    if any(x.doubt for x in chosen) or len({price_value(x.value) for x in chosen}) != 1:
        return unsure
    priced = {x.line for x in amounts}
    conditions = [n for n, (a, b) in enumerate(lines) if best < 4 and _CONDITION_RE.search(folded[a:b])]
    if any(best < 2 or n not in priced or n in (x.line for x in chosen) for n in conditions) \
            or best < 2 and (_several_packs(folded) or _another_pack(folded, chosen[0].value)):
        return unsure      # "FİYAT 100,00 TL", "KARTLA 79,90 TL": both are named, so the first one is the price
    credit = _CREDIT_RE.search(folded) if best < 4 else None
    if credit and price_value(credit.group(1)) != price_value(chosen[0].value):
        return unsure      # "Taksitli 24.000 TL", "Peşin 21.500 TL": two prices, and it depends on the buyer
    if best == 2 and len({price_value(x.value) for x in usable if x.value}) > 1:
        whose = _WHOSE_PRICE_RE.search(folded[slice(*lines[chosen[0].line])])
        if whose and not _ANYONES_PRICE_RE.match(whose.group(1)):
            return unsure
    if best <= 0 and any(_COUNT_ONLY_RE.search(folded[a:b]) for a, b in lines):
        return unsure      # "TOPLAM 5 ADET" and "Kablo 30 TL": the total was not read
    if best == 4 and any(_DISCOUNT_LINE_RE.search(folded[a:b]) and n > max(x.line for x in chosen) and any(x.line == n for x in amounts)
                         for n, (a, b) in enumerate(lines)):
        return unsure      # "TOPLAM 100,00", "İNDİRİM 20,00": what is left to pay is not on it
    return Finding(chosen[0].value, tuple((x.start, x.end) for x in chosen), doubts, ())
