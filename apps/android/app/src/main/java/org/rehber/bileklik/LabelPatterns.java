package org.rehber.bileklik;

import java.util.regex.Pattern;

/**
 * The patterns of services/ocr/label_values.py and of the expiry date in app.py, for
 * {@link LabelValues}.
 *
 * <p>GENERATED, do not edit: {@code tests/service/android_text_parity_test.py --write}. The
 * comments and the reasons are in the Python file.
 */
final class LabelPatterns {
  /** Python's "\\b": the engines differ on letters that are not ASCII. */
  private static final String EDGE =
      "(?:(?<=[\\p{L}\\p{N}_])(?![\\p{L}\\p{N}_])"
          + "|(?<![\\p{L}\\p{N}_])(?=[\\p{L}\\p{N}_]))";

  static final String NUMBER_TEXT =
      "(?<!\\d)(?<!\\d[.,])\\d+(?:[.,]\\d+)*";

  static final String UNIT_TEXT =
      "(?:(?:mg|mcg|µg|μg)(?=film|tablet|kapsul|efervesan|ampul|surup|krem)|(?:mg|mcg|µg|μg|"
          + "mikrogram|miligram|gram|gr|g|ml|(?:anti-?\\s?xa\\s*)?(?:iu|i\\.\\s?u\\.?|unite|u(?!\\"
          + ".?\\s?t"
          + EDGE
          + ")))(?![a-z\\d]))";

  static final String FORM_TEXT =
      "(?:(?:film|kapli|efervesan|cigneme|agizda|dagilan|bolunebilir|enterik|yumusak|sert)\\"
          + "s+)*(?:tablet|kapsul|draje|hap|olcek|damla|kasik|tatli\\s+kasigi|cay\\s+kasigi|yemek"
          + "\\s+kasigi|kasigi|puf|fis|sikim|puskurt|yama|ampul|flakon|supozituvar|fitil|sase|pose"
          + "t|unite|doz|tb|tbl|kaps|kalem|sprey|nefes|enjektor|igne|ovul)[a-z]*";

  static final String COUNT_TEXT =
      "(?:\\d+(?:[.,]\\d+)?|bir|iki|uc|dort|bes|alti|yedi|sekiz|dokuz|on|yarim|tek|cift)(?:"
          + "\\s+(?:bucuk|yarim))?";

  static final String SUBSTANCE_TEXT =
      "(?:[\\p{L}\\p{N}_]{2,}(?:sil+in|setamol|profen|pril|sartan|statin|prazol|dipin|olol|a"
          + "zepam|zolam|oksasin|misin|mis?in|siklin|formin|gliptin|gliflozin|parin|tidin|triptan|"
          + "setron|mab|konazol|zosin|terol|sonid|azon|olon|feron|barbital|fenak|oksikam|metazon|s"
          + "alisilat|salisilik|feniramin|efedrin|efrin|amin|kain|kodein|tiroksin|tiazid|semid|luk"
          + "ast|parol|dronat|dronik|afil|oksetin|triptilin|peridol|pidogrel|varin|ksaban|gatran|m"
          + "ustin|platin|taksel|trekat|treksat|trexat|zepin|pentin|pregabalin|barbamazepin|klovir"
          + "|siklovir|navir|buvir|nidazol|sefalosporin|sefuroksim|sefiksim|sefdinir|sefaleksin|gl"
          + "ukonat|karbonat|kodon|sulin|sterol|fibrat|stigmin|tropin|triol|ferol|prednizon)"
          + EDGE
          + "|(?:mono|di|tri|hemi|seski)?(?:hidrat|hidroklorur|hidrobromur|klorur|maleat|fumarat|b"
          + "esilat|mesilat|tartrat|sitrat|suksinat|sulfat|fosfat|asetat|nitrat|sodyum|potasyum|ka"
          + "lsiyum|magnezyum|cinko|demir|bakir|selenyum|iyot|hcl|trometamol|lizin)"
          + EDGE
          + "|(?:[\\p{L}\\p{N}_]+ik|folik)\\s+asi[td][\\p{L}\\p{N}_]*|asi[td][\\p{L}\\p{N}_]*|(?:v"
          + "itamin[\\p{L}\\p{N}_]*\\s+)?[abcdek]\\d{0,2}\\s+vitamin[\\p{L}\\p{N}_]*|vitamin[\\p{L"
          + "}\\p{N}_]*(?:\\s+[abcdek]\\d{0,2}"
          + EDGE
          + ")?|multivitamin[\\p{L}\\p{N}_]*|domperidon|metoklopramid|levodopa|karbidopa|benserazi"
          + "d|metamizol|insulin(?:\\s+[\\p{L}\\p{N}_]{5,}(?:in|rt|ro|ek))?|omega\\s?-?\\s?3|probi"
          + "yotik|parasetamol|kafein|ibuprofen|aspirin|melatonin|biotin)";

  static final String LIRA_TEXT =
      "(?:₺|tl(?![a-z])|try"
          + EDGE
          + ")";

  static final String SUPER_TEXT =
      "⁰¹²³⁴⁵⁶⁷⁸⁹";

  static final int MAX_STRENGTHS = 6;

  static final int MAX_USAGE_CHARS = 240;

  static final int MAX_USAGE_LINES = 10;

  static final int MAX_LINE = 400;

  static final Pattern NUMBER_FORM =
      Pattern.compile(
          "(?:0|[1-9]\\d*)(?:[.,]\\d+)?|[1-9]\\d{0,2}([.,])\\d{3}(?:\\1\\d{3})*(?:[.,]\\d+)?");

  static final Pattern AMOUNT_FORM =
      Pattern.compile(
          "(?:0|[1-9]\\d*)(?:[.,]\\d{1,2})?|\\d{1,3}(?:[.,]\\d{3})+(?:[.,]\\d{1,2})?");

  static final Pattern PIECE_LEFT =
      Pattern.compile(
          "(?<![\\p{L}\\p{N}])(?:\\d|O?[.,])[\\d.,/\\-–x×* \\t]*\\z");

  static final Pattern PIECE_GLUED =
      Pattern.compile(
          "(?<![\\p{L}\\p{N}])\\d[\\d.,]*[\\p{L}\\p{No}]{1,2}[.,]?\\z");

  static final Pattern PIECE_RIGHT =
      Pattern.compile(
          "(?:(?:[ \\t./,\\-–x×*]*|[\\p{L}\\p{No}]{1,2}[.,]?)\\d[\\d.,]*)*");

  static final Pattern STRENGTH =
      Pattern.compile(
          "(?<!\\d)(?<!\\d[.,])\\d+(?:[.,]\\d+)*\\s*(?:(?:mg|mcg|µg|μg)(?=film|tablet|kapsul|efe"
          + "rvesan|ampul|surup|krem)|(?:mg|mcg|µg|μg|mikrogram|miligram|gram|gr|g|ml|(?:anti-?\\s"
          + "?xa\\s*)?(?:iu|i\\.\\s?u\\.?|unite|u(?!\\.?\\s?t"
          + EDGE
          + ")))(?![a-z\\d]))(?:\\s*/\\s*(?:(?<!\\d)(?<!\\d[.,])\\d+(?:[.,]\\d+)*\\s*)?(?:ml|milil"
          + "itre|gr?|gram|tablet|kapsul|saat|sa|doz|damla|olcek|puf|fis|ampul|flakon|sase)(?![a-z"
          + "\\d]))?(?:\\s*/\\s*(?<!\\d)(?<!\\d[.,])\\d+(?:[.,]\\d+)*\\s*(?:(?:mg|mcg|µg|μg)(?=fil"
          + "m|tablet|kapsul|efervesan|ampul|surup|krem)|(?:mg|mcg|µg|μg|mikrogram|miligram|gram|g"
          + "r|g|ml|(?:anti-?\\s?xa\\s*)?(?:iu|i\\.\\s?u\\.?|unite|u(?!\\.?\\s?t"
          + EDGE
          + ")))(?![a-z\\d]))(?:\\s*/\\s*(?:(?<!\\d)(?<!\\d[.,])\\d+(?:[.,]\\d+)*\\s*)?(?:ml|milil"
          + "itre|gr?|gram|tablet|kapsul|saat|sa|doz|damla|olcek|puf|fis|ampul|flakon|sase)(?![a-z"
          + "\\d]))?)*");

  static final Pattern STRENGTH_PART =
      Pattern.compile(
          "((?<!\\d)(?<!\\d[.,])\\d+(?:[.,]\\d+)*)\\s*((?:(?:mg|mcg|µg|μg)(?=film|tablet|kapsul|"
          + "efervesan|ampul|surup|krem)|(?:mg|mcg|µg|μg|mikrogram|miligram|gram|gr|g|ml|(?:anti-?"
          + "\\s?xa\\s*)?(?:iu|i\\.\\s?u\\.?|unite|u(?!\\.?\\s?t"
          + EDGE
          + ")))(?![a-z\\d])))((?:\\s*/\\s*(?:(?<!\\d)(?<!\\d[.,])\\d+(?:[.,]\\d+)*\\s*)?(?:ml|mil"
          + "ilitre|gr?|gram|tablet|kapsul|saat|sa|doz|damla|olcek|puf|fis|ampul|flakon|sase)(?![a"
          + "-z\\d])))?");

  static final Pattern PERCENT =
      Pattern.compile(
          "%\\s?((?<!\\d)(?<!\\d[.,])\\d+(?:[.,]\\d+)*)(?![\\d.,]*\\s*%)|((?<!\\d)(?<!\\d[.,])\\"
          + "d+(?:[.,]\\d+)*)\\s?%");

  static final Pattern PERCENT_FORM =
      Pattern.compile(
          EDGE
          + "(?:krem[\\p{L}\\p{N}_]*|jel[\\p{L}\\p{N}_]*|emulgel|merhem|pomad|losyon|sprey|solusyo"
          + "n[\\p{L}\\p{N}_]*|cozelti[\\p{L}\\p{N}_]*|serum[\\p{L}\\p{N}_]*|damla[\\p{L}\\p{N}_]*"
          + "|nacl|dekstroz|sodyum\\s+klorur|izotonik|supozituvar|fitil)"
          + EDGE);

  static final Pattern PERCENT_OTHER =
      Pattern.compile(
          EDGE
          + "(?:indirim[\\p{L}\\p{N}_]*|kdv|iskonto|kampanya[\\p{L}\\p{N}_]*|yag[\\p{L}\\p{N}_]*|p"
          + "amuk|dogal|saf|kakao|meyve[\\p{L}\\p{N}_]*)"
          + EDGE);

  static final Pattern PERCENT_NAME =
      Pattern.compile(
          EDGE
          + "(?:sodyum|potasyum|kalsiyum|magnezyum|amonyum|cinko|gumus|lityum|aluminyum)\\s+(?:bik"
          + "arbonat|klorur|karbonat|sulfat|fosfat|laktat|glukonat|sitrat|nitrat|asetat|oksit|hipo"
          + "klorit|permanganat|tiyosulfat)"
          + EDGE
          + "|"
          + EDGE
          + "(?:dekstroz|glikoz|glukoz|mannitol|hidrojen\\s+peroksit|povidon[\\p{L}\\p{N}_]*|klorh"
          + "eksidin|gliserin|adrenalin|epinefrin|noradrenalin|rivanol|albumin|insan\\s+albumini|k"
          + "etamin|(?!vitamin|kolesterol)[\\p{L}\\p{N}_]{2,20}(?:kain|sil+in|misin|profen|fenak|k"
          + "onazol|nidazol|oksasin|metazon|sonid|zolon|sulfon|terol|setron|prost|timolol|olol|klo"
          + "vir|siklovir))"
          + EDGE);

  static final Pattern PERCENT_LABEL =
      Pattern.compile(
          EDGE
          + "(?:pomad|merhem|supozituvar|flakon|enjeksiyonluk|infuzyon[\\p{L}\\p{N}_]*|oftalmik|ha"
          + "ricen|\\d+\\s*ml\\s+ampul)"
          + EDGE
          + "|"
          + EDGE
          + "(?:goz|burun|kulak)\\s+(?:damla|sprey|merhem|pomad)");

  static final Pattern LOW_PERCENT =
      Pattern.compile(
          "%\\s?0[.,]\\d+(?![\\d.,]*\\s*(?:yag|sut|kdv))");

  static final Pattern GRAM_FORM =
      Pattern.compile(
          "\\s*(?:film\\s+|efervesan\\s+)*(?:tablet|kapsul|draje|flakon|ampul|supozituvar|sase)");

  static final Pattern NET_WORD =
      Pattern.compile(
          "(?<![a-z])(?:net|agirlik|hacim|porsiyon)");

  static final Pattern EXCIPIENT =
      Pattern.compile(
          EDGE
          + "(?:laktoz|sukroz|sakkaroz|sakaroz|sorbitol|mannitol|maltitol|aspartam|fruktoz|fenilal"
          + "anin|etanol|alkol|tartrazin|propilen\\s*glikol|benzil\\s*alkol|paraben|hint\\s*yagi|s"
          + "eker|benzoat|sulfit|nisasta|boyar\\s+madde)");

  static final Pattern EXCIPIENT_LINE =
      Pattern.compile(
          EDGE
          + "yardimci\\s+madde");

  static final Pattern SALT_FIRST =
      Pattern.compile(
          "[^\\p{L}\\p{N}_]*(?:sodyum|potasyum)(?:\\s+icer[\\p{L}\\p{N}_]*)?[^\\p{L}\\p{N}_]*\\z");

  static final Pattern NOT_MORE_THAN =
      Pattern.compile(
          "\\s*['’]?\\s*(?:d[ae]n|t[ae]n)\\s+az"
          + EDGE);

  static final Pattern[] USAGE = {
      Pattern.compile(
          "(?:\\d+(?:[.,]\\d+)?|bir|iki|uc|dort|bes|alti|yedi|sekiz|dokuz|on|yarim|tek|cift)(?:"
          + "\\s+(?:bucuk|yarim))?\\s+(?:gun|hafta|ay|yil|saat|dakika)(?:[dt]e|da)\\s+(?:bir|1|(?:"
          + "\\d+(?:[.,]\\d+)?|bir|iki|uc|dort|bes|alti|yedi|sekiz|dokuz|on|yarim|tek|cift)(?:\\s+"
          + "(?:bucuk|yarim))?)"
          + EDGE),
      Pattern.compile(
          EDGE
          + "(?:gunde|haftada|ayda|yilda|gunluk|haftalik|aylik)\\s+(?:toplam\\s+|sadece\\s+|yalniz"
          + "(?:ca)?\\s+)?(?:\\d+(?:[.,]\\d+)?|bir|iki|uc|dort|bes|alti|yedi|sekiz|dokuz|on|yarim|"
          + "tek|cift)(?:\\s+(?:bucuk|yarim))?(?!\\s*(?:₺|tl"
          + EDGE
          + "|lira|kurus|gb"
          + EDGE
          + "|mb"
          + EDGE
          + "|sms|taksit|[.,]\\d))"),
      Pattern.compile(
          EDGE
          + "(?:gunluk|haftalik|aylik)\\s+(?:[\\p{L}\\p{N}_]+\\s+){0,2}(?:doz[\\p{L}\\p{N}_]*|(?:("
          + "?:film|kapli|efervesan|cigneme|agizda|dagilan|bolunebilir|enterik|yumusak|sert)\\s+)*"
          + "(?:tablet|kapsul|draje|hap|olcek|damla|kasik|tatli\\s+kasigi|cay\\s+kasigi|yemek\\s+k"
          + "asigi|kasigi|puf|fis|sikim|puskurt|yama|ampul|flakon|supozituvar|fitil|sase|poset|uni"
          + "te|doz|tb|tbl|kaps|kalem|sprey|nefes|enjektor|igne|ovul)[a-z]*)"
          + EDGE),
      Pattern.compile(
          EDGE
          + "(?:gunde|gunluk|haftada|ayda)\\s+(?:en\\s+(?:fazla|cok|az)|maksimum|azami)"
          + EDGE),
      Pattern.compile(
          EDGE
          + "gun\\s?asiri"
          + EDGE
          + "|"
          + EDGE
          + "haftanin\\s+(?:\\d+(?:[.,]\\d+)?|bir|iki|uc|dort|bes|alti|yedi|sekiz|dokuz|on|yarim|t"
          + "ek|cift)(?:\\s+(?:bucuk|yarim))?\\s+gunu"
          + EDGE
          + "|"
          + EDGE
          + "her\\s+(?:gun|sabah|aksam|gece|hafta|ay|ogun|yemek)"
          + EDGE),
      Pattern.compile(
          "(?<![\\d.,])\\d\\s?[x×*]\\s?\\d(?:/\\d)?(?![\\d.,/])(?!\\s*(?:lt|l|ml|cl|kg|gr|g|mg|c"
          + "m|mm|m|adet|paket)"
          + EDGE
          + "|\\s*['’]|\\s*[x×*])"),
      Pattern.compile(
          "(?<![\\d.,/\\-])\\d\\s?[-–/]\\s?\\d\\s*(?:(?:film|kapli|efervesan|cigneme|agizda|dagi"
          + "lan|bolunebilir|enterik|yumusak|sert)\\s+)*(?:tablet|kapsul|draje|hap|olcek|damla|kas"
          + "ik|tatli\\s+kasigi|cay\\s+kasigi|yemek\\s+kasigi|kasigi|puf|fis|sikim|puskurt|yama|am"
          + "pul|flakon|supozituvar|fitil|sase|poset|unite|doz|tb|tbl|kaps|kalem|sprey|nefes|enjek"
          + "tor|igne|ovul)[a-z]*"
          + EDGE),
      Pattern.compile(
          "(?<![\\d.,])\\d\\s?[x×]\\s?(?=(?<!\\d)(?<!\\d[.,])\\d+(?:[.,]\\d+)*\\s*(?:mg|mcg|iu)"
          + EDGE
          + ")"),
      Pattern.compile(
          "(?<![\\d.,+\\-])\\d(?:\\s?\\+\\s?\\d){1,3}(?![\\d.,+])|(?<![\\d.,+\\-/])\\d(?:-\\d){2"
          + ",3}(?![\\d.,+\\-/])"),
      Pattern.compile(
          "(?:ac|tok)\\s+(?:karn[\\p{L}\\p{N}_]*|karin[\\p{L}\\p{N}_]*|mide[\\p{L}\\p{N}_]*|olar"
          + "ak|iken)|(?:yemek|ogun|kahvalti)[\\p{L}\\p{N}_]*\\s+(?:once|sonra|ile|birlikte|arasi|"
          + "sirasinda|arasinda)[\\p{L}\\p{N}_]*|yemekle[\\p{L}\\p{N}_]*"),
      Pattern.compile(
          EDGE
          + "sabah\\s+(?:ve\\s+)?aksam\\s+(?:\\d+(?:[.,]\\d+)?|bir|iki|uc|dort|bes|alti|yedi|sekiz"
          + "|dokuz|on|yarim|tek|cift)(?:\\s+(?:bucuk|yarim))?"
          + EDGE
          + "|"
          + EDGE
          + "aksam\\s+(?:ve\\s+)?sabah\\s+(?:\\d+(?:[.,]\\d+)?|bir|iki|uc|dort|bes|alti|yedi|sekiz"
          + "|dokuz|on|yarim|tek|cift)(?:\\s+(?:bucuk|yarim))?"
          + EDGE),
      Pattern.compile(
          "(?<![\\d.,])(?:\\d+(?:[.,]\\d+)?|bir|iki|uc|dort|bes|alti|yedi|sekiz|dokuz|on|yarim|t"
          + "ek|cift)(?:\\s+(?:bucuk|yarim))?\\s*(?:kez|kere|defa)"
          + EDGE),
      Pattern.compile(
          "(?<![\\d.,a-z])(?:\\d+(?:[.,]\\d+)?|bir|iki|uc|dort|bes|alti|yedi|sekiz|dokuz|on|yari"
          + "m|tek|cift)(?:\\s+(?:bucuk|yarim))?\\s*(?:olcek|damla|(?:[\\p{L}\\p{N}_]+\\s+)?kasi[k"
          + "g][\\p{L}\\p{N}_]*|puf|fis|sikim)[\\p{L}\\p{N}_]*"
          + EDGE),
      Pattern.compile(
          "(?<!\\d)(?<!\\d[.,])\\d+(?:[.,]\\d+)*\\s*(?:(?:mg|mcg|µg|μg)(?=film|tablet|kapsul|efe"
          + "rvesan|ampul|surup|krem)|(?:mg|mcg|µg|μg|mikrogram|miligram|gram|gr|g|ml|(?:anti-?\\s"
          + "?xa\\s*)?(?:iu|i\\.\\s?u\\.?|unite|u(?!\\.?\\s?t"
          + EDGE
          + ")))(?![a-z\\d]))\\s*/\\s*(?:kg|gun|m2|m²)(?:\\s*/\\s*(?:gun|doz|saat))?"
          + EDGE)
  };

  static final Pattern DAYTIME =
      Pattern.compile(
          EDGE
          + "(?:sabah|ogle[\\p{L}\\p{N}_]*|ikindi|aksam|gece|yatarken|yatmadan\\s+once)[^\\p{L}\\p"
          + "{N}_]{1,3}(?:(?:\\d+(?:[.,]\\d+)?|bir|iki|uc|dort|bes|alti|yedi|sekiz|dokuz|on|yarim|"
          + "tek|cift)(?:\\s+(?:bucuk|yarim))?)"
          + EDGE);

  static final Pattern[] MORE_USAGE = {
      Pattern.compile(
          "(?:\\d+(?:[.,]\\d+)?|bir|iki|uc|dort|bes|alti|yedi|sekiz|dokuz|on|yarim|tek|cift)(?:"
          + "\\s+(?:bucuk|yarim))?\\s+(?:gun|hafta|ay|yil|saat|dakika)\\s+ara(?:yla|\\s+ile|liklar"
          + "la)"
          + EDGE),
      Pattern.compile(
          EDGE
          + "(?:tek|bir|her)\\s+(?:sefer|defa)(?:de|da|inde|sinda)"
          + EDGE
          + "|"
          + EDGE
          + "ogunde"
          + EDGE
          + "|"
          + EDGE
          + "(?:birer|ikiser|ucer)\\s+(?:(?:film|kapli|efervesan|cigneme|agizda|dagilan|bolunebili"
          + "r|enterik|yumusak|sert)\\s+)*(?:tablet|kapsul|draje|hap|olcek|damla|kasik|tatli\\s+ka"
          + "sigi|cay\\s+kasigi|yemek\\s+kasigi|kasigi|puf|fis|sikim|puskurt|yama|ampul|flakon|sup"
          + "ozituvar|fitil|sase|poset|unite|doz|tb|tbl|kaps|kalem|sprey|nefes|enjektor|igne|ovul)"
          + "[a-z]*"
          + EDGE),
      Pattern.compile(
          EDGE
          + "tek\\s+doz\\s+(?:olarak|halinde|seklinde|(?:[1-4]|bir|iki|uc|dort|yarim)\\s*(?:(?:fil"
          + "m|kapli|efervesan|cigneme|agizda|dagilan|bolunebilir|enterik|yumusak|sert)\\s+)*(?:ta"
          + "blet|kapsul|draje|hap|olcek|damla|kasik|tatli\\s+kasigi|cay\\s+kasigi|yemek\\s+kasigi"
          + "|kasigi|puf|fis|sikim|puskurt|yama|ampul|flakon|supozituvar|fitil|sase|poset|unite|do"
          + "z|tb|tbl|kaps|kalem|sprey|nefes|enjektor|igne|ovul)[a-z]*)"
          + EDGE),
      Pattern.compile(
          EDGE
          + "haftanin"
          + EDGE
          + ".*"
          + EDGE
          + "gun"),
      Pattern.compile(
          "(?<!\\d)(?<!\\d[.,])\\d+(?:[.,]\\d+)*\\s*(?:kg|kilo)\\s*[:=]\\s*(?<!\\d)(?<!\\d[.,])"
          + "\\d+(?:[.,]\\d+)*"),
      Pattern.compile(
          "(?<!\\d)(?<!\\d[.,])\\d+(?:[.,]\\d+)*\\s*(?:(?:mg|mcg|µg|μg)(?=film|tablet|kapsul|efe"
          + "rvesan|ampul|surup|krem)|(?:mg|mcg|µg|μg|mikrogram|miligram|gram|gr|g|ml|(?:anti-?\\s"
          + "?xa\\s*)?(?:iu|i\\.\\s?u\\.?|unite|u(?!\\.?\\s?t"
          + EDGE
          + ")))(?![a-z\\d]))\\s+(?:al(?:iniz|in|inir|inma[\\p{L}\\p{N}_]*|inabilir|mayin[\\p{L}\\"
          + "p{N}_]*|may[\\p{L}\\p{N}_]*)|kullan[\\p{L}\\p{N}_]*|yut[\\p{L}\\p{N}_]*|icin(?:iz)?|i"
          + "cil[\\p{L}\\p{N}_]*|cigne[\\p{L}\\p{N}_]*|uygula[\\p{L}\\p{N}_]*|veril[\\p{L}\\p{N}_]"
          + "*|damlat[\\p{L}\\p{N}_]*|surul[\\p{L}\\p{N}_]*|surun[\\p{L}\\p{N}_]*|degistir[\\p{L}"
          + "\\p{N}_]*|enjekte)"
          + EDGE),
      Pattern.compile(
          EDGE
          + "(?:hamile|gebe|emzir|cocuk|bebek)[\\p{L}\\p{N}_]*\\s+(?:[\\p{L}\\p{N}_]+\\s+){0,2}(?:"
          + "kullanilma|verilme|alinma|uygulanma)[\\p{L}\\p{N}_]*"),
      Pattern.compile(
          EDGE
          + "(?:burun|goz|kulak)[\\p{L}\\p{N}_]*\\s+(?:[\\p{L}\\p{N}_]+\\s+)?(?:\\d+(?:[.,]\\d+)?|"
          + "bir|iki|uc|dort|bes|alti|yedi|sekiz|dokuz|on|yarim|tek|cift)(?:\\s+(?:bucuk|yarim))?"
          + "\\s*(?:(?:film|kapli|efervesan|cigneme|agizda|dagilan|bolunebilir|enterik|yumusak|ser"
          + "t)\\s+)*(?:tablet|kapsul|draje|hap|olcek|damla|kasik|tatli\\s+kasigi|cay\\s+kasigi|ye"
          + "mek\\s+kasigi|kasigi|puf|fis|sikim|puskurt|yama|ampul|flakon|supozituvar|fitil|sase|p"
          + "oset|unite|doz|tb|tbl|kaps|kalem|sprey|nefes|enjektor|igne|ovul)[a-z]*"
          + EDGE)
  };

  static final Pattern PACK_LINE =
      Pattern.compile(
          EDGE
          + "(?:ambalaj|kutu|blister|formlar|formu|icer|adet|paket|acildiktan)[\\p{L}\\p{N}_]*");

  static final Pattern MANY =
      Pattern.compile(
          "(?<![\\d.,])\\d{2,}\\s*(?:(?:film|kapli|efervesan|cigneme|enterik)\\s+)*(?:tablet|kap"
          + "sul|draje|hap|ampul|flakon|supozituvar|fitil|sase|poset|yama|tb|tbl|kaps)");

  static final Pattern WHEN =
      Pattern.compile(
          EDGE
          + "(?:sabah[\\p{L}\\p{N}_]*|ogle[\\p{L}\\p{N}_]*|ikindi[\\p{L}\\p{N}_]*|aksam[\\p{L}\\p{"
          + "N}_]*|gece[\\p{L}\\p{N}_]*|once|sonra|diger\\s+gun[\\p{L}\\p{N}_]*|gunler[\\p{L}\\p{N"
          + "}_]*|pzt|pazartesi|sali|car|carsamba|per|persembe|cum|cuma|cumartesi|cmt|pazar)"
          + EDGE);

  static final Pattern AGE =
      Pattern.compile(
          "(?<!\\d)(?<!\\d[.,])\\d+(?:[.,]\\d+)*\\s*(?:yas|ay|kg|kilo)[\\p{L}\\p{N}_]*\\s+(?:kuc"
          + "uk|alt|asagi|buyuk|uzeri|ustu)[\\p{L}\\p{N}_]*");

  static final Pattern COUNT_FORM =
      Pattern.compile(
          "(?<![\\d.,a-z])(?:\\d+(?:[.,]\\d+)?|bir|iki|uc|dort|bes|alti|yedi|sekiz|dokuz|on|yari"
          + "m|tek|cift)(?:\\s+(?:bucuk|yarim))?\\s*(?:(?:film|kapli|efervesan|cigneme|agizda|dagi"
          + "lan|bolunebilir|enterik|yumusak|sert)\\s+)*(?:tablet|kapsul|draje|hap|olcek|damla|kas"
          + "ik|tatli\\s+kasigi|cay\\s+kasigi|yemek\\s+kasigi|kasigi|puf|fis|sikim|puskurt|yama|am"
          + "pul|flakon|supozituvar|fitil|sase|poset|unite|doz|tb|tbl|kaps|kalem|sprey|nefes|enjek"
          + "tor|igne|ovul)[a-z]*"
          + EDGE);

  static final Pattern BARE_PACK =
      Pattern.compile(
          "[^\\p{L}\\p{N}_]*((?:\\d+(?:[.,]\\d+)?|bir|iki|uc|dort|bes|alti|yedi|sekiz|dokuz|on|y"
          + "arim|tek|cift)(?:\\s+(?:bucuk|yarim))?)\\s*(?:(?:(?:film|kapli|efervesan|cigneme|agiz"
          + "da|dagilan|bolunebilir|enterik|yumusak|sert)\\s+)*(?:tablet|kapsul|draje|hap|olcek|da"
          + "mla|kasik|tatli\\s+kasigi|cay\\s+kasigi|yemek\\s+kasigi|kasigi|puf|fis|sikim|puskurt|"
          + "yama|ampul|flakon|supozituvar|fitil|sase|poset|unite|doz|tb|tbl|kaps|kalem|sprey|nefe"
          + "s|enjektor|igne|ovul)[a-z]*|adet)[^\\p{L}\\p{N}_]*");

  static final Pattern BARE_COUNT =
      Pattern.compile(
          "[^\\p{L}\\p{N}_]*\\d[^\\p{L}\\p{N}_]*");

  static final Pattern BARE_INSULIN =
      Pattern.compile(
          "[^\\p{L}\\p{N}_]*(?<!\\d)(?<!\\d[.,])\\d+(?:[.,]\\d+)*\\s*(?:iu|unite|u)(?![a-z\\d])("
          + "?!\\s*/)");

  static final Pattern OPEN_END =
      Pattern.compile(
          EDGE
          + "(?:sabah[\\p{L}\\p{N}_]*|ogle[\\p{L}\\p{N}_]*|ikindi[\\p{L}\\p{N}_]*|aksam[\\p{L}\\p{"
          + "N}_]*|gece[\\p{L}\\p{N}_]*|once|sonra[\\p{L}\\p{N}_]*|devam[\\p{L}\\p{N}_]*|gun[\\p{L"
          + "}\\p{N}_]*|hafta[\\p{L}\\p{N}_]*|saat[\\p{L}\\p{N}_]*|yatmadan|yatarken|kez|kere|defa"
          + "|pzt|pazartesi|sali|car|crs|carsamba|per|pers|persembe|cum|cuma|cumartesi|cmt|paz|paz"
          + "ar)[^\\p{L}\\p{N}_]*\\z");

  static final Pattern COLUMNS =
      Pattern.compile(
          "(?:"
          + EDGE
          + "(?:sabah|ogle|ikindi|aksam|gece|pzt|pts|sal|sali|crs|car|per|prs|cum|cmt|paz)"
          + EDGE
          + "[^\\p{L}\\p{N}_]+){2,}(?:\\d|½|yarim)\\s+(?:\\d|½|yarim)(?![\\d.,])(?!\\s*(?:(?:film|"
          + "kapli|efervesan|cigneme|agizda|dagilan|bolunebilir|enterik|yumusak|sert)\\s+)*(?:tabl"
          + "et|kapsul|draje|hap|olcek|damla|kasik|tatli\\s+kasigi|cay\\s+kasigi|yemek\\s+kasigi|k"
          + "asigi|puf|fis|sikim|puskurt|yama|ampul|flakon|supozituvar|fitil|sase|poset|unite|doz|"
          + "tb|tbl|kaps|kalem|sprey|nefes|enjektor|igne|ovul)[a-z]*)");

  static final Pattern LIMIT =
      Pattern.compile(
          EDGE
          + "(?:asma[\\p{L}\\p{N}_]*|asil[\\p{L}\\p{N}_]*|asan[\\p{L}\\p{N}_]*|gecme(?:y|m)[\\p{L}"
          + "\\p{N}_]*|gecil[\\p{L}\\p{N}_]*|fazla[\\p{L}\\p{N}_]*\\s+(?:al|kul|ver|ic|tuk|uyg|yut"
          + "|olm)[\\p{L}\\p{N}_]*|en\\s+(?:fazla|cok)|maksimum|azami)"
          + EDGE);

  static final Pattern TAKE =
      Pattern.compile(
          EDGE
          + "(?:al(?:iniz|in|inir|inma[\\p{L}\\p{N}_]*|inabilir|mayin[\\p{L}\\p{N}_]*|may[\\p{L}\\"
          + "p{N}_]*)|kullan[\\p{L}\\p{N}_]*|yut[\\p{L}\\p{N}_]*|icin(?:iz)?|icil[\\p{L}\\p{N}_]*|"
          + "cigne[\\p{L}\\p{N}_]*|uygula[\\p{L}\\p{N}_]*|veril[\\p{L}\\p{N}_]*|damlat[\\p{L}\\p{N"
          + "}_]*|surul[\\p{L}\\p{N}_]*|surun[\\p{L}\\p{N}_]*|degistir[\\p{L}\\p{N}_]*|enjekte)"
          + EDGE);

  static final Pattern WHO =
      Pattern.compile(
          EDGE
          + "(?:yetiskin[\\p{L}\\p{N}_]*|eriskin[\\p{L}\\p{N}_]*|cocuk[\\p{L}\\p{N}_]*|bebek[\\p{L"
          + "}\\p{N}_]*|yenidogan[\\p{L}\\p{N}_]*|yas|yasin[\\p{L}\\p{N}_]*|yasli[\\p{L}\\p{N}_]*|"
          + "yasindan|hamile[\\p{L}\\p{N}_]*|gebe[\\p{L}\\p{N}_]*|emzir[\\p{L}\\p{N}_]*|kg|kilo[\\"
          + "p{L}\\p{N}_]*|agri[\\p{L}\\p{N}_]*|ates[\\p{L}\\p{N}_]*|gerek[\\p{L}\\p{N}_]*|halinde"
          + "|ilk|sonra[\\p{L}\\p{N}_]*|idame|baslangic|hafif|siddetli|hasta[\\p{L}\\p{N}_]*)"
          + EDGE);

  static final Pattern FREQUENCY =
      Pattern.compile(
          EDGE
          + "(?:gunde|haftada|ayda|saatte)"
          + EDGE);

  static final Pattern FORM =
      Pattern.compile(
          EDGE
          + "(?:(?:film|kapli|efervesan|cigneme|agizda|dagilan|bolunebilir|enterik|yumusak|sert)\\"
          + "s+)*(?:tablet|kapsul|draje|hap|olcek|damla|kasik|tatli\\s+kasigi|cay\\s+kasigi|yemek"
          + "\\s+kasigi|kasigi|puf|fis|sikim|puskurt|yama|ampul|flakon|supozituvar|fitil|sase|pose"
          + "t|unite|doz|tb|tbl|kaps|kalem|sprey|nefes|enjektor|igne|ovul)[a-z]*"
          + EDGE);

  static final Pattern SPREAD =
      Pattern.compile(
          "\\d\\s?[x×*]\\s?\\d(?:/\\d)?(?![\\d.,/])|(?<![\\d.,+\\-])\\d(?:\\s?\\+\\s?\\d){1,3}(?"
          + "![\\d.,+])|(?<![\\d.,+\\-/])\\d(?:-\\d){2,3}(?![\\d.,+\\-/])");

  static final Pattern MULTIPLIER =
      Pattern.compile(
          "(?<![\\d.,])\\d\\s?[x×]\\s?(?=(?<!\\d)(?<!\\d[.,])\\d+(?:[.,]\\d+)*\\s*(?:mg|mcg|iu)"
          + EDGE
          + ")");

  static final Pattern SPREAD_DAYS =
      Pattern.compile(
          "\\d\\s?[x×*]\\s?\\d(?:/\\d)?(?![\\d.,/]),?\\s+\\d{1,2}(?=\\s*(?:gun|hafta|ay)"
          + EDGE
          + ")");

  static final Pattern LOST_COUNT =
      Pattern.compile(
          "(?<![\\p{L}\\p{N}_.,'’])[ilosz|!?](?![\\p{L}\\p{N}_.,'’])\\s*(?:kez|kere|defa|saatte|"
          + "gunde|(?:(?:film|kapli|efervesan|cigneme|agizda|dagilan|bolunebilir|enterik|yumusak|s"
          + "ert)\\s+)*(?:tablet|kapsul|draje|hap|olcek|damla|kasik|tatli\\s+kasigi|cay\\s+kasigi|"
          + "yemek\\s+kasigi|kasigi|puf|fis|sikim|puskurt|yama|ampul|flakon|supozituvar|fitil|sase"
          + "|poset|unite|doz|tb|tbl|kaps|kalem|sprey|nefes|enjektor|igne|ovul)[a-z]*)"
          + EDGE);

  static final Pattern LOST_INTERVAL =
      Pattern.compile(
          "[^\\p{L}\\p{N}_]*(?:saatte\\s+bir"
          + EDGE
          + "|saat\\s+(?:ara|sonra|once)|(?:hafta|ay)\\s+(?:boyunca|sure|ara)|gun\\s+(?:sure|ara))");

  static final Pattern COUNT_ABOVE =
      Pattern.compile(
          "[^\\p{L}\\p{N}_]*(?:\\d{1,3}(?:\\s?[-–]\\s?\\d{1,3})?|\\d?[½¼¾])[^\\p{L}\\p{N}_]*");

  static final Pattern WANTS_COUNT =
      Pattern.compile(
          "[^\\p{L}\\p{N}_]*(?:(?:gunde|haftada|ayda|yilda)\\s+bir"
          + EDGE
          + "|(?:gun|hafta|ay|saat|kez|kere|defa|ogun|yas|kg|kilo)"
          + EDGE
          + "|(?:(?:film|kapli|efervesan|cigneme|agizda|dagilan|bolunebilir|enterik|yumusak|sert)"
          + "\\s+)*(?:tablet|kapsul|draje|hap|olcek|damla|kasik|tatli\\s+kasigi|cay\\s+kasigi|yeme"
          + "k\\s+kasigi|kasigi|puf|fis|sikim|puskurt|yama|ampul|flakon|supozituvar|fitil|sase|pos"
          + "et|unite|doz|tb|tbl|kaps|kalem|sprey|nefes|enjektor|igne|ovul)[a-z]*"
          + EDGE
          + ")");

  static final Pattern AGE_RANGE =
      Pattern.compile(
          "(?<![\\d.,])\\d{1,3}\\s?[-–]\\s?\\d{1,3}(?=\\s*(?:yas|ay|kg|kilo)[\\p{L}\\p{N}_]*"
          + EDGE
          + ")");

  static final Pattern UNFINISHED =
      Pattern.compile(
          "(?:[,+/&(\\-–:]|"
          + EDGE
          + "(?:gunde|haftada|ayda|yilda|saatte|gunluk|haftalik|her|en|fazla|cok|maksimum|ve|veya|"
          + "ya\\s+da|ila|ile))\\s*\\z");

  static final Pattern MAY_GO_ON =
      Pattern.compile(
          EDGE
          + "(?:ac|tok|sabah|ogle|aksam|gece|yarim|karnina|once|degil|[\\p{L}\\p{N}_]+[dt][ae]n|(?"
          + ":\\d+(?:[.,]\\d+)?|bir|iki|uc|dort|bes|alti|yedi|sekiz|dokuz|on|yarim|tek|cift)(?:\\s"
          + "+(?:bucuk|yarim))?)\\s*\\z");

  static final Pattern NEXT_WORD =
      Pattern.compile(
          "[^\\p{L}\\p{N}_]*(?:(?:(?:film|kapli|efervesan|cigneme|agizda|dagilan|bolunebilir|ent"
          + "erik|yumusak|sert)\\s+)*(?:tablet|kapsul|draje|hap|olcek|damla|kasik|tatli\\s+kasigi|"
          + "cay\\s+kasigi|yemek\\s+kasigi|kasigi|puf|fis|sikim|puskurt|yama|ampul|flakon|supozitu"
          + "var|fitil|sase|poset|unite|doz|tb|tbl|kaps|kalem|sprey|nefes|enjektor|igne|ovul)[a-z]"
          + "*|(?:al(?:iniz|in|inir|inma[\\p{L}\\p{N}_]*|inabilir|mayin[\\p{L}\\p{N}_]*|may[\\p{L}"
          + "\\p{N}_]*)|kullan[\\p{L}\\p{N}_]*|yut[\\p{L}\\p{N}_]*|icin(?:iz)?|icil[\\p{L}\\p{N}_]"
          + "*|cigne[\\p{L}\\p{N}_]*|uygula[\\p{L}\\p{N}_]*|veril[\\p{L}\\p{N}_]*|damlat[\\p{L}\\p"
          + "{N}_]*|surul[\\p{L}\\p{N}_]*|surun[\\p{L}\\p{N}_]*|degistir[\\p{L}\\p{N}_]*|enjekte))"
          + EDGE);

  static final Pattern CUT_OFF =
      Pattern.compile(
          EDGE
          + "(?:her|en|fazla|cok|maksimum|ve|veya|ya\\s+da|ila|[\\p{L}\\p{N}_]+[dt][ae]n)[^\\p{L}"
          + "\\p{N}_]*\\z");

  static final Pattern LONG_NUMBER =
      Pattern.compile(
          "[^\\p{L}\\p{N}_]*\\d[\\d ]{6,}\\d[^\\p{L}\\p{N}_]*\\z");

  static final Pattern GOES_ON =
      Pattern.compile(
          "[^\\p{L}\\p{N}_]*(?:fazla|alinma[\\p{L}\\p{N}_]*|alma[\\p{L}\\p{N}_]*|alin[\\p{L}\\p{"
          + "N}_]*|kullan[\\p{L}\\p{N}_]*|kullanil[\\p{L}\\p{N}_]*|degil|asma[\\p{L}\\p{N}_]*|asil"
          + "[\\p{L}\\p{N}_]*|gecme[\\p{L}\\p{N}_]*|gecil[\\p{L}\\p{N}_]*|uygulan[\\p{L}\\p{N}_]*|"
          + "karnina|kez|kere|defa|saatte|gunde|haftada|ayda|bir|bucuk|yarim|ve|veya|ila|ile|once["
          + "\\p{L}\\p{N}_]*|sonra[\\p{L}\\p{N}_]*|yemek[\\p{L}\\p{N}_]*|ac|tok|icin[\\p{L}\\p{N}_"
          + "]*|icilme[\\p{L}\\p{N}_]*|verilme[\\p{L}\\p{N}_]*|yutul[\\p{L}\\p{N}_]*|cigne[\\p{L}"
          + "\\p{N}_]*|seklinde|olarak|gecme[\\p{L}\\p{N}_]*)"
          + EDGE);

  static final Pattern NEGATION =
      Pattern.compile(
          EDGE
          + "(?:alinma[\\p{L}\\p{N}_]*|alma[my][\\p{L}\\p{N}_]*|kullanma[my][\\p{L}\\p{N}_]*|kulla"
          + "nilma[\\p{L}\\p{N}_]*|degil|asma[\\p{L}\\p{N}_]*|asilma[\\p{L}\\p{N}_]*|gecme[my][\\p"
          + "{L}\\p{N}_]*|verilme[\\p{L}\\p{N}_]*|uygulanma[\\p{L}\\p{N}_]*|icilme[\\p{L}\\p{N}_]*"
          + "|yutma[my][\\p{L}\\p{N}_]*|fazla)"
          + EDGE);

  static final Pattern USAGE_LABEL =
      Pattern.compile(
          "[^\\p{L}\\p{N}_]*(?:(?:onerilen\\s+)?doz(?:u|aj|aji)?|kullanim(?:\\s+(?:sekli|dozu|ta"
          + "limati))?|kullanilisi|pozoloji|s|d|kul)\\s*[:=]\\s*");

  static final Pattern HEADER_LABEL =
      Pattern.compile(
          "[^\\p{L}\\p{N}_]*(?:(?:onerilen\\s+)?doz[\\p{L}\\p{N}_]*|kullanim[\\p{L}\\p{N}_]*(?:"
          + "\\s+[\\p{L}\\p{N}_]+)?|kullanilisi|pozoloji|s|d)[^\\p{L}\\p{N}_]*\\z");

  static final Pattern OTHER_VALUE =
      Pattern.compile(
          EDGE
          + "(?:s\\.?k\\.?t|tett|stt|exp|son\\s+(?:kul|tuk)[\\p{L}\\p{N}_]*|lot|parti|seri|barkod|"
          + "ut|uretim|imal|fiyat[\\p{L}\\p{N}_]*|tutar|toplam|tel|telefon)"
          + EDGE
          + "\\s*[:.]?|₺|"
          + EDGE
          + "tl"
          + EDGE);

  static final Pattern DATE_LIKE =
      Pattern.compile(
          "\\d{1,4}\\s?[./]\\s?\\d{1,2}\\s?[./]\\s?\\d{2,4}|(?<![\\d.,/])\\d{1,2}[./]\\d{4}(?!\\"
          + "d)");

  static final Pattern MONEY_LINE =
      Pattern.compile(
          "₺|"
          + EDGE
          + "tl"
          + EDGE
          + "|"
          + EDGE
          + "taksit|"
          + EDGE
          + "kampanya|"
          + EDGE
          + "indirim|"
          + EDGE
          + "kurus");

  static final Pattern[] HARMLESS = {
      Pattern.compile(
          "(?:lutfen\\s+)?(?:doktor|hekim|eczaci)[\\p{L}\\p{N}_]*(?:\\s+(?:veya|ya\\s+da|ve)\\s+"
          + "(?:doktor|hekim|eczaci)[\\p{L}\\p{N}_]*)?\\s+(?:danisin(?:iz)?|sorunuz)"
          + EDGE),
      Pattern.compile(
          "(?:kullanmadan\\s+once\\s+)?(?:lutfen\\s+)?(?:kullanma\\s+talimat[\\p{L}\\p{N}_]*|pro"
          + "spektus[\\p{L}\\p{N}_]*)(?:\\s+(?:dikkatlice\\s+)?oku[\\p{L}\\p{N}_]*)?|"
          + EDGE
          + "recete[\\p{L}\\p{N}_]*\\s+(?:ile\\s+)?satil[\\p{L}\\p{N}_]*|"
          + EDGE
          + "recete(?:li|siz)"
          + EDGE),
      Pattern.compile(
          "[^.;\\n]*(?:°\\s*c|sicaklik|sicakligi|buzdolab|serin|kuru\\s+yer|isiktan|cocuklar[\\p"
          + "{L}\\p{N}_]*\\s+[\\p{L}\\p{N}_]*(?:eremey|goremey|erisemey|ulasamay)|cocuklardan\\s+u"
          + "zak|ambalaj)[^.;\\n]*"
          + EDGE
          + "(?:saklay[\\p{L}\\p{N}_]*|saklan[\\p{L}\\p{N}_]*|muhafaza|tutunuz|koruyunuz)"
          + EDGE
          + "[^.;\\n]*"),
      Pattern.compile(
          "^[^\\p{L}\\p{N}_]*(?:sn|sayin|hasta(?:\\s+adi[\\p{L}\\p{N}_]*)?|adi?\\s+soyadi?|dr|uz"
          + "m|prof|doc|ecz|protokol|tarih|rp|dib)\\s*[.:][^\\n]*|^[^\\p{L}\\p{N}_]*(?:rp|dib)[^\\"
          + "p{L}\\p{N}_]*$"),
      Pattern.compile(
          EDGE
          + "(?:[\\p{L}\\p{N}_]+\\s+){0,3}eczane[\\p{L}\\p{N}_]*(?:\\s+[\\p{L}\\p{N}_]+)?"),
      Pattern.compile(
          "(?:[\\p{L}\\p{N}_][\\p{L}\\p{N}_.]*\\s+){1,5}?(?:ilac(?:lari)?\\s+)?(?:san(?:ayi)?"
          + EDGE
          + "\\.?\\s*(?:ve\\s+)?(?:tic(?:aret)?"
          + EDGE
          + "\\.?)?|ltd"
          + EDGE
          + "\\.?|a\\.\\s?s\\.?(?![\\p{L}\\p{N}_])|pharma[\\p{L}\\p{N}_]*|laboratuvar[\\p{L}\\p{N}"
          + "_]*|holding)[^\\n]*"),
      Pattern.compile(
          EDGE
          + "(?:ruhsat|uretici|uretim\\s+yeri|made\\s+in|imal\\s+eden|www|tel|telefon|faks|mah|cad"
          + "|sok|bulvar[\\p{L}\\p{N}_]*|osb)"
          + EDGE
          + "[^\\n]*|[^\\n]*(?:\\.com|"
          + EDGE
          + "no\\s*:\\s*\\d)[^\\n]*"),
      Pattern.compile(
          EDGE
          + "yardimci\\s+madde[^\\n]*"),
      Pattern.compile(
          EDGE
          + "(?:(?:her\\s+(?:bir\\s+)?(?:film\\s+|kapli\\s+)*(?:tablet|kapsul|draje|sase|ampul|fla"
          + "kon|olcek)|etkin|etken)\\s*(?:madde[\\p{L}\\p{N}_]*)?\\s*:?\\s*)(?=[^\\n]*(?:mg|mcg|i"
          + "u|icer|:))"),
      Pattern.compile(
          EDGE
          + "(?:s\\.?\\s?k\\.?\\s?t\\.?|tett|stt|exp[\\p{L}\\p{N}_]*|son\\s+(?:kul|tuk)[\\p{L}\\p{"
          + "N}_]*\\.?(?:\\s*tar[\\p{L}\\p{N}_]*\\.?)?|lot|parti|seri|barkod|p\\.?\\s?no|pno|batch"
          + "|mfg|ut|ur[\\p{L}\\p{N}_]*\\.?\\s?tar[\\p{L}\\p{N}_]*\\.?|uretim|imal[\\p{L}\\p{N}_]*"
          + "|karekod|sn)(?![a-z])(?:\\s*(?:no|tarih[\\p{L}\\p{N}_]*|numarasi))?\\s*[:;.,]?(?:\\s*"
          + "[a-z]{0,3}\\d[\\p{L}\\p{N}_./\\-]*|\\s+[a-z]"
          + EDGE
          + "){0,2}"),
      Pattern.compile(
          EDGE
          + "[ou][tr]\\s*[:;.,]\\s*\\d[\\d./]*"),
      Pattern.compile(
          "\\d{1,4}\\s?[./]\\s?\\d{1,2}\\s?[./]\\s?\\d{2,4}|(?<![\\d.,/])\\d{1,2}[./]\\d{4}(?!\\"
          + "d)"),
      Pattern.compile(
          "(?:"
          + EDGE
          + "(?:fiyat[\\p{L}\\p{N}_]*|tutar[\\p{L}\\p{N}_]*|toplam|kdv\\s+dahil)\\s*:?\\s*)?(?:₺\\"
          + "s*(?<!\\d)(?<!\\d[.,])\\d+(?:[.,]\\d+)*|(?<!\\d)(?<!\\d[.,])\\d+(?:[.,]\\d+)*\\s*(?:₺"
          + "|tl"
          + EDGE
          + "))"),
      Pattern.compile(
          EDGE
          + "net(?:\\s+(?:miktar|agirlik))?\\s*:?|"
          + EDGE
          + "agirlik\\s*:?"),
      Pattern.compile(
          EDGE
          + "(?:her|bir)\\s+kutu[\\p{L}\\p{N}_]*|"
          + EDGE
          + "tek\\s+doz(?:luk)?(?=\\s+(?:\\d{2}|(?:tablet|tableti|tabletler|tb|tbl|kapsul|kapsulu|"
          + "kaps|draje|hap|surup|surubu|suspansiyon|solusyon|solusyonu|cozelti|cozeltisi|emulsiyo"
          + "n|damla|damlasi|sprey|spreyi|krem|kremi|jel|jeli|emulgel|merhem|pomad|losyon|losyonu|"
          + "fitil|supozituvar|ovul|flaster|bant|yama|sase|poset|ampul|flakon|enjektor|kalem|kartu"
          + "s|sise|tup|kutu|blister|inhaler|diskus|turbuhaler|nebul|aerosol|doz|adet|gargara|past"
          + "il|puskurtme|sampuan|sabun|tts|forte|plus|retard|fort)"
          + EDGE
          + "))"),
      Pattern.compile(
          EDGE
          + "(?:sodyum|sofra\\s+tuzu)\\s*\\(?\\s*(?<!\\d)(?<!\\d[.,])\\d+(?:[.,]\\d+)*\\s*mg\\s*['"
          + "’]?\\s*dan\\s+az"),
      Pattern.compile(
          "(?<!\\d)(?<!\\d[.,])\\d+(?:[.,]\\d+)*\\s*(?:(?:mg|mcg|µg|μg)(?=film|tablet|kapsul|efe"
          + "rvesan|ampul|surup|krem)|(?:mg|mcg|µg|μg|mikrogram|miligram|gram|gr|g|ml|(?:anti-?\\s"
          + "?xa\\s*)?(?:iu|i\\.\\s?u\\.?|unite|u(?!\\.?\\s?t"
          + EDGE
          + ")))(?![a-z\\d]))(?:\\s*/\\s*(?:(?<!\\d)(?<!\\d[.,])\\d+(?:[.,]\\d+)*\\s*)?(?:ml|milil"
          + "itre|gr?|gram|tablet|kapsul|saat|sa|doz|damla|olcek|puf|fis|ampul|flakon|sase)(?![a-z"
          + "\\d]))?(?:\\s*/\\s*(?<!\\d)(?<!\\d[.,])\\d+(?:[.,]\\d+)*\\s*(?:(?:mg|mcg|µg|μg)(?=fil"
          + "m|tablet|kapsul|efervesan|ampul|surup|krem)|(?:mg|mcg|µg|μg|mikrogram|miligram|gram|g"
          + "r|g|ml|(?:anti-?\\s?xa\\s*)?(?:iu|i\\.\\s?u\\.?|unite|u(?!\\.?\\s?t"
          + EDGE
          + ")))(?![a-z\\d]))(?:\\s*/\\s*(?:(?<!\\d)(?<!\\d[.,])\\d+(?:[.,]\\d+)*\\s*)?(?:ml|milil"
          + "itre|gr?|gram|tablet|kapsul|saat|sa|doz|damla|olcek|puf|fis|ampul|flakon|sase)(?![a-z"
          + "\\d]))?)*"),
      Pattern.compile(
          "%\\s?((?<!\\d)(?<!\\d[.,])\\d+(?:[.,]\\d+)*)(?![\\d.,]*\\s*%)|((?<!\\d)(?<!\\d[.,])\\"
          + "d+(?:[.,]\\d+)*)\\s?%"),
      Pattern.compile(
          "(?:(?<!\\d)(?<!\\d[.,])\\d+(?:[.,]\\d+)*\\s*[x×]\\s*)?(?<![\\d.,\\-/+])(?<!\\d)(?<!\\"
          + "d[.,])\\d+(?:[.,]\\d+)*\\s*(?:['’]?\\s*l[iu]k?\\s+)?(?:(?:film|kapli|efervesan|cignem"
          + "e|agizda\\s+dagilan|enterik|bolunebilir|yumusak|sert|uzatilmis|kontrollu|salim[\\p{L}"
          + "\\p{N}_]*|salinim[\\p{L}\\p{N}_]*|modifiye|pediatrik|steril|basincli|kuru|toz|granul|"
          + "konsantre|kullanima\\s+hazir|enjeksiyonluk|enjeksiyon\\s+icin|infuzyon(?:luk)?|inhala"
          + "syon(?:\\s+icin)?|hazirlamak\\s+icin|transdermal|oral(?=\\s+(?:damla|suspansiyon|coze"
          + "lti|solusyon|toz|jel|sprey|ampul))|im/oral)\\s+)*(?:tablet|tableti|tabletler|tb|tbl|k"
          + "apsul|kapsulu|kaps|draje|hap|surup|surubu|suspansiyon|solusyon|solusyonu|cozelti|coze"
          + "ltisi|emulsiyon|damla|damlasi|sprey|spreyi|krem|kremi|jel|jeli|emulgel|merhem|pomad|l"
          + "osyon|losyonu|fitil|supozituvar|ovul|flaster|bant|yama|sase|poset|ampul|flakon|enjekt"
          + "or|kalem|kartus|sise|tup|kutu|blister|inhaler|diskus|turbuhaler|nebul|aerosol|doz|ade"
          + "t|gargara|pastil|puskurtme|sampuan|sabun|tts|forte|plus|retard|fort)(?![a-z])(?:\\s+("
          + "?:icerir|icermektedir))?"),
      Pattern.compile(
          "(?:goz|burun|kulak)\\s+(?:damlasi|spreyi|merhemi|pomadi)(?![a-z])"),
      Pattern.compile(
          EDGE
          + "(?:film|kapli|efervesan|cigneme|agizda\\s+dagilan|enterik|bolunebilir|yumusak|sert|uz"
          + "atilmis|kontrollu|salim[\\p{L}\\p{N}_]*|salinim[\\p{L}\\p{N}_]*|modifiye|pediatrik|st"
          + "eril|basincli|kuru|toz|granul|konsantre|kullanima\\s+hazir|enjeksiyonluk|enjeksiyon\\"
          + "s+icin|infuzyon(?:luk)?|inhalasyon(?:\\s+icin)?|hazirlamak\\s+icin|transdermal|oral(?"
          + "=\\s+(?:damla|suspansiyon|cozelti|solusyon|toz|jel|sprey|ampul))|im/oral)(?![a-z])"),
      Pattern.compile(
          EDGE
          + "(?:tablet|tableti|tabletler|tb|tbl|kapsul|kapsulu|kaps|draje|hap|surup|surubu|suspans"
          + "iyon|solusyon|solusyonu|cozelti|cozeltisi|emulsiyon|damla|damlasi|sprey|spreyi|krem|k"
          + "remi|jel|jeli|emulgel|merhem|pomad|losyon|losyonu|fitil|supozituvar|ovul|flaster|bant"
          + "|yama|sase|poset|ampul|flakon|enjektor|kalem|kartus|sise|tup|kutu|blister|inhaler|dis"
          + "kus|turbuhaler|nebul|aerosol|doz|adet|gargara|pastil|puskurtme|sampuan|sabun|tts|fort"
          + "e|plus|retard|fort)(?![a-z])"),
      Pattern.compile(
          EDGE
          + "(?:laktoz|sukroz|sakkaroz|sakaroz|sorbitol|mannitol|maltitol|aspartam|fruktoz|fenilal"
          + "anin|etanol|alkol|tartrazin|propilen\\s*glikol|benzil\\s*alkol|paraben|hint\\s*yagi|s"
          + "eker|benzoat|sulfit|nisasta|boyar\\s+madde)(?:\\s+monohidrat)?"
          + EDGE),
      Pattern.compile(
          EDGE
          + "(?:[\\p{L}\\p{N}_]{2,}(?:sil+in|setamol|profen|pril|sartan|statin|prazol|dipin|olol|a"
          + "zepam|zolam|oksasin|misin|mis?in|siklin|formin|gliptin|gliflozin|parin|tidin|triptan|"
          + "setron|mab|konazol|zosin|terol|sonid|azon|olon|feron|barbital|fenak|oksikam|metazon|s"
          + "alisilat|salisilik|feniramin|efedrin|efrin|amin|kain|kodein|tiroksin|tiazid|semid|luk"
          + "ast|parol|dronat|dronik|afil|oksetin|triptilin|peridol|pidogrel|varin|ksaban|gatran|m"
          + "ustin|platin|taksel|trekat|treksat|trexat|zepin|pentin|pregabalin|barbamazepin|klovir"
          + "|siklovir|navir|buvir|nidazol|sefalosporin|sefuroksim|sefiksim|sefdinir|sefaleksin|gl"
          + "ukonat|karbonat|kodon|sulin|sterol|fibrat|stigmin|tropin|triol|ferol|prednizon)"
          + EDGE
          + "|(?:mono|di|tri|hemi|seski)?(?:hidrat|hidroklorur|hidrobromur|klorur|maleat|fumarat|b"
          + "esilat|mesilat|tartrat|sitrat|suksinat|sulfat|fosfat|asetat|nitrat|sodyum|potasyum|ka"
          + "lsiyum|magnezyum|cinko|demir|bakir|selenyum|iyot|hcl|trometamol|lizin)"
          + EDGE
          + "|(?:[\\p{L}\\p{N}_]+ik|folik)\\s+asi[td][\\p{L}\\p{N}_]*|asi[td][\\p{L}\\p{N}_]*|(?:v"
          + "itamin[\\p{L}\\p{N}_]*\\s+)?[abcdek]\\d{0,2}\\s+vitamin[\\p{L}\\p{N}_]*|vitamin[\\p{L"
          + "}\\p{N}_]*(?:\\s+[abcdek]\\d{0,2}"
          + EDGE
          + ")?|multivitamin[\\p{L}\\p{N}_]*|domperidon|metoklopramid|levodopa|karbidopa|benserazi"
          + "d|metamizol|insulin(?:\\s+[\\p{L}\\p{N}_]{5,}(?:in|rt|ro|ek))?|omega\\s?-?\\s?3|probi"
          + "yotik|parasetamol|kafein|ibuprofen|aspirin|melatonin|biotin)"),
      Pattern.compile(
          EDGE
          + "(?:abdi\\s+ibrahim|atabay|bayer|novartis|sanofi|pfizer|roche|deva|nobel|santa\\s+farm"
          + "a|eczacibasi|zentiva|sandoz|bilim|mustafa\\s+nevzat|ali\\s+raif|gsk|glaxo[\\p{L}\\p{N"
          + "}_]*|astrazeneca|astellas|merck|msd|abbott|abbvie|lilly|novo\\s+nordisk|menarini|serv"
          + "ier|boehringer|takeda|berko|kocak(?:\\s+farma)?|world\\s+medicine|neutec|polifarma|ge"
          + "nsenta|ilko|sanovel|recordati|drogsan|adeka|biofarma|farmasi|teva)"
          + EDGE
          + "(?:\\s+ilac[\\p{L}\\p{N}_]*)?"),
      Pattern.compile(
          "^[^\\p{L}\\p{N}_]*(?:adet|miktar|ilac(?:\\s+adi)?|d)\\s*:\\s*(?:\\d+"
          + EDGE
          + ")?|"
          + EDGE
          + "(?:icerir|icermektedir|icerigi|icindekiler)"
          + EDGE),
      Pattern.compile(
          EDGE
          + "(?:gida\\s+takviyesi|takviye\\s+edici\\s+gida|agri\\s+kesici|ates\\s+dusurucu|antibiy"
          + "otik|bitkisel|diger\\s+(?:ambalaj|form)[\\p{L}\\p{N}_]*)"
          + EDGE),
      Pattern.compile(
          "^[^\\p{L}\\p{N}_]*(?:kullanim(?:\\s+(?:sekli|dozu|talimati))?(?:\\s+ve\\s+doz[\\p{L}"
          + "\\p{N}_]*)?|kullanilisi|pozoloji|doz(?:u|aj|aji)?|uyari(?:lar)?|ilac\\s+saatleri|s|d)"
          + "[^\\p{L}\\p{N}_]*$"),
      Pattern.compile(
          "(?:"
          + EDGE
          + "bir\\s+satir\\s+)?\\(emin\\ degilim\\)")
  };

  static final Pattern SAYS =
      Pattern.compile(
          EDGE
          + "(?:sabah[\\p{L}\\p{N}_]*|ogle[\\p{L}\\p{N}_]*|ikindi[\\p{L}\\p{N}_]*|aksam[\\p{L}\\p{"
          + "N}_]*|gece[\\p{L}\\p{N}_]*|gunduz[\\p{L}\\p{N}_]*|yatar[\\p{L}\\p{N}_]*|yatma[\\p{L}"
          + "\\p{N}_]*|uyan[\\p{L}\\p{N}_]*|gun[\\p{L}\\p{N}_]*|hafta[\\p{L}\\p{N}_]*|ay(?:da|lik|"
          + "i|in|dan)?|yil(?:da|lik|dan)?|saat[\\p{L}\\p{N}_]*|dakika[\\p{L}\\p{N}_]*|pazartesi["
          + "\\p{L}\\p{N}_]*|sali|carsamba[\\p{L}\\p{N}_]*|persembe[\\p{L}\\p{N}_]*|cuma[\\p{L}\\p"
          + "{N}_]*|cumartesi[\\p{L}\\p{N}_]*|pazar[\\p{L}\\p{N}_]*|pzt|crs|per[sş]?|cum|cmt|paz|y"
          + "emek[\\p{L}\\p{N}_]*|ogun[\\p{L}\\p{N}_]*|kahvalti[\\p{L}\\p{N}_]*|ac|tok|karn[\\p{L}"
          + "\\p{N}_]*|mide(?:ye|niz[\\p{L}\\p{N}_]*|si[\\p{L}\\p{N}_]*)?|su(?:yla|yu)?|sut(?:le|u"
          + "|lu)?|alkol[\\p{L}\\p{N}_]*|greyfurt[\\p{L}\\p{N}_]*|yagli[\\p{L}\\p{N}_]*|agiz[\\p{L"
          + "}\\p{N}_]*|agzi[\\p{L}\\p{N}_]*|dil(?:in|iniz|e|den)?(?:\\s*alti[\\p{L}\\p{N}_]*)?|di"
          + "lalti[\\p{L}\\p{N}_]*|goz(?:e|u|un|ler[\\p{L}\\p{N}_]*|[\\p{L}\\p{N}_]*ize?)?|kula[gk"
          + "][\\p{L}\\p{N}_]*|bur[u]?n[\\p{L}\\p{N}_]*|cil[dt](?:e|i|in|te|ten)?|deri[\\p{L}\\p{N"
          + "}_]*|yuz(?:e|u|une)?|makat[\\p{L}\\p{N}_]*|rektal[\\p{L}\\p{N}_]*|vajinal[\\p{L}\\p{N"
          + "}_]*|haricen|dahilen|topikal[\\p{L}\\p{N}_]*|kas\\s+icine|altina|ustune|uzerine|icine"
          + "|damar[\\p{L}\\p{N}_]*|deltoid|uyluk[\\p{L}\\p{N}_]*|karin[\\p{L}\\p{N}_]*|kez|kere|d"
          + "efa[\\p{L}\\p{N}_]*|sefer[\\p{L}\\p{N}_]*|yarim|yarisi[\\p{L}\\p{N}_]*|ceyrek|bucuk|t"
          + "ek|cift|birer|ikiser|ucer|her|bir|iki|uc|dort|bes|alti|toplam|en|fazla[\\p{L}\\p{N}_]"
          + "*|cok|az|azami|maksimum|minimum|sadece|yalniz[\\p{L}\\p{N}_]*|haric[\\p{L}\\p{N}_]*|d"
          + "isinda|kadar|asma[\\p{L}\\p{N}_]*|asil[\\p{L}\\p{N}_]*|asan[\\p{L}\\p{N}_]*|doz[\\p{L"
          + "}\\p{N}_]*|ilk|once[\\p{L}\\p{N}_]*|sonra[\\p{L}\\p{N}_]*|ara(?:yla|si[\\p{L}\\p{N}_]"
          + "*|lik[\\p{L}\\p{N}_]*)?|boyunca|sure(?:yle|li|si)?|devam[\\p{L}\\p{N}_]*|birlikte|ber"
          + "aber|ile|kesil[\\p{L}\\p{N}_]*|birak[\\p{L}\\p{N}_]*|basla(?:yin[\\p{L}\\p{N}_]*|nir|"
          + "ma[\\p{L}\\p{N}_]*)|durum[\\p{L}\\p{N}_]*|halinde|gerek[\\p{L}\\p{N}_]*|luzum[\\p{L}"
          + "\\p{N}_]*|ihtiyac[\\p{L}\\p{N}_]*|olursa|olunca|varsa|yoksa|degil|yok|sakin[\\p{L}\\p"
          + "{N}_]*|sakinca[\\p{L}\\p{N}_]*|dikkat[\\p{L}\\p{N}_]*|uyari[\\p{L}\\p{N}_]*|risk[\\p{"
          + "L}\\p{N}_]*|tehlike[\\p{L}\\p{N}_]*|zehir[\\p{L}\\p{N}_]*|asiri|yasak[\\p{L}\\p{N}_]*"
          + "|hasta[\\p{L}\\p{N}_]*|gebe[\\p{L}\\p{N}_]*|hamile[\\p{L}\\p{N}_]*|emzir[\\p{L}\\p{N}"
          + "_]*|cocuk[\\p{L}\\p{N}_]*|bebek[\\p{L}\\p{N}_]*|yenidogan[\\p{L}\\p{N}_]*|yetiskin[\\"
          + "p{L}\\p{N}_]*|eriskin[\\p{L}\\p{N}_]*|yas|yasin[\\p{L}\\p{N}_]*|yasli[\\p{L}\\p{N}_]*"
          + "|kan(?:da)?|kilo[\\p{L}\\p{N}_]*|kg|kadin[\\p{L}\\p{N}_]*|erkek[\\p{L}\\p{N}_]*|dokto"
          + "r[\\p{L}\\p{N}_]*|hekim[\\p{L}\\p{N}_]*|eczaci[\\p{L}\\p{N}_]*|agri[\\p{L}\\p{N}_]*|a"
          + "tes[\\p{L}\\p{N}_]*|seker[\\p{L}\\p{N}_]*|tansiyon[\\p{L}\\p{N}_]*|[\\p{L}\\p{N}_]+m["
          + "ae]y(?:in|iniz)|[\\p{L}\\p{N}_]+m[ae]m[ae]li[\\p{L}\\p{N}_]*|[\\p{L}\\p{N}_]+m[ae]li["
          + "\\p{L}\\p{N}_]*|[\\p{L}\\p{N}_]{2,}[iu]n[iu]z|[\\p{L}\\p{N}_]{2,}m[ae]z(?:lar|ler)?|["
          + "\\p{L}\\p{N}_]{2,}(?:[iu]l[iu]r|[iu]n[iu]r|[ae]bilir)|[\\p{L}\\p{N}_]+(?:[iu]rsa|[iu]"
          + "rse|arsa|erse|[iu]yorsa|[dt][iu]ysa|m[ae]zs[ae]|[dt][iu]k[cç]a|ysa|yse))"
          + EDGE
          + "|(?<=\\d)(?:x|kez|gun|saat)|(?<![\\d.,:])(?:[01]?\\d|2[0-4]):[0-5]\\d(?![\\d:])");

  static final Pattern INTAKE =
      Pattern.compile(
          EDGE
          + "(?:ac|tok)\\s+(?:karn|veya|ya\\s+da|ve|olarak|alin)|"
          + EDGE
          + "(?:makattan|rektal|vajinal|dil\\s*alti|agizdan|haricen|dahilen|cilt\\s+altina|kas\\s+"
          + "icine|(?:goze|goz[\\p{L}\\p{N}_]*e|kulaga|buruna)\\s+(?:[\\p{L}\\p{N}_]*\\s*damla|\\d"
          + "))|"
          + EDGE
          + "damla\\s+(?:sabah|aksam|gunde)"
          + EDGE);

  static final Pattern MEDICINE_FORM =
      Pattern.compile(
          EDGE
          + "(?:tablet|kapsul|draje|surup|surubu|supozituvar|fitil|ovul|ampul|flakon|sase|enjektor"
          + "|damlasi|merhem|pomad|inhaler)"
          + EDGE);

  static final Pattern ONLY_WHEN =
      Pattern.compile(
          "(?:[^\\p{L}\\p{N}_]*"
          + EDGE
          + "(?:sabah|ogle|ikindi|aksam|gece|pazartesi|sali|sal|carsamba|crs|car|persembe|prs|per|"
          + "cuma|cum|cumartesi|cmt|pazar|paz|pzt|pts|s|o|a)"
          + EDGE
          + ")+[^\\p{L}\\p{N}_]*");

  static final Pattern ONLY_COUNTS =
      Pattern.compile(
          "[^\\p{L}\\p{N}_]*(?:(?:\\d{1,2}|yarim)?[½¼¾]?(?:[ \\t|,/\\-]+|\\z))+");

  static final Pattern GLUED_STRENGTH =
      Pattern.compile(
          "(?<![\\d.,])\\d[\\d.,]*\\s?(?:mg|mcg|iu)\\d");

  static final Pattern CLOCK =
      Pattern.compile(
          "(?<![\\d.,:])(?:[01]?\\d|2[0-4])[:.][0-5]\\d(?:\\s+\\d{1,2}(?=\\s*(?:(?:(?:film|kapli"
          + "|efervesan|cigneme|agizda|dagilan|bolunebilir|enterik|yumusak|sert)\\s+)*(?:tablet|ka"
          + "psul|draje|hap|olcek|damla|kasik|tatli\\s+kasigi|cay\\s+kasigi|yemek\\s+kasigi|kasigi"
          + "|puf|fis|sikim|puskurt|yama|ampul|flakon|supozituvar|fitil|sase|poset|unite|doz|tb|tb"
          + "l|kaps|kalem|sprey|nefes|enjektor|igne|ovul)[a-z]*)"
          + EDGE
          + ")|(?![\\d:]))");

  static final Pattern LIKE_A_UNIT =
      Pattern.compile(
          "\\d[\\d.,]*\\s?(?:m[gq][\\p{L}\\p{N}_]*|mcg[\\p{L}\\p{N}_]*|(?:my|mag?|rng|rnq|ing|im"
          + "g|nig|iu|lu)(?![a-z\\d])|g\\s?/\\s?ml"
          + EDGE
          + ")|(?<![a-z\\d])(?:mg|mcg)(?![a-z\\d])");

  static final Pattern WITHHELD_LINE =
      Pattern.compile(
          "bir\\ satir\\ \\(emin\\ degilim\\)");

  static final Pattern WITHHELD_USAGE =
      Pattern.compile(
          "kullan[\\p{L}\\p{N}_]*(?:\\s+[\\p{L}\\p{N}_]+)?\\s*:\\s*\\(emin\\ degilim\\)");

  static final Pattern NAME_ALONE =
      Pattern.compile(
          "\\A[^\\p{L}\\p{N}_]*(?!(?:amazon|pantolon|vitamin[\\p{L}\\p{N}_]*|kolesterol|demir|ba"
          + "kir|asit[\\p{L}\\p{N}_]*|duvarin|ortamin|baglamin)"
          + EDGE
          + ")(?:[\\p{L}\\p{N}_]{2,}(?:sil+in|setamol|profen|pril|sartan|statin|prazol|dipin|olol|"
          + "azepam|zolam|oksasin|misin|mis?in|siklin|formin|gliptin|gliflozin|parin|tidin|triptan"
          + "|setron|mab|konazol|zosin|terol|sonid|azon|olon|feron|barbital|fenak|oksikam|metazon|"
          + "salisilat|salisilik|feniramin|efedrin|efrin|amin|kain|kodein|tiroksin|tiazid|semid|lu"
          + "kast|parol|dronat|dronik|afil|oksetin|triptilin|peridol|pidogrel|varin|ksaban|gatran|"
          + "mustin|platin|taksel|trekat|treksat|trexat|zepin|pentin|pregabalin|barbamazepin|klovi"
          + "r|siklovir|navir|buvir|nidazol|sefalosporin|sefuroksim|sefiksim|sefdinir|sefaleksin|g"
          + "lukonat|karbonat|kodon|sulin|sterol|fibrat|stigmin|tropin|triol|ferol|prednizon)"
          + EDGE
          + "|(?:mono|di|tri|hemi|seski)?(?:hidrat|hidroklorur|hidrobromur|klorur|maleat|fumarat|b"
          + "esilat|mesilat|tartrat|sitrat|suksinat|sulfat|fosfat|asetat|nitrat|sodyum|potasyum|ka"
          + "lsiyum|magnezyum|cinko|demir|bakir|selenyum|iyot|hcl|trometamol|lizin)"
          + EDGE
          + "|(?:[\\p{L}\\p{N}_]+ik|folik)\\s+asi[td][\\p{L}\\p{N}_]*|asi[td][\\p{L}\\p{N}_]*|(?:v"
          + "itamin[\\p{L}\\p{N}_]*\\s+)?[abcdek]\\d{0,2}\\s+vitamin[\\p{L}\\p{N}_]*|vitamin[\\p{L"
          + "}\\p{N}_]*(?:\\s+[abcdek]\\d{0,2}"
          + EDGE
          + ")?|multivitamin[\\p{L}\\p{N}_]*|domperidon|metoklopramid|levodopa|karbidopa|benserazi"
          + "d|metamizol|insulin(?:\\s+[\\p{L}\\p{N}_]{5,}(?:in|rt|ro|ek))?|omega\\s?-?\\s?3|probi"
          + "yotik|parasetamol|kafein|ibuprofen|aspirin|melatonin|biotin)[^\\p{L}\\p{N}_]*(?:\\n|"
          + "\\z)");

  static final Pattern SHOP =
      Pattern.compile(
          EDGE
          + "fiyat|₺|"
          + EDGE
          + "tl"
          + EDGE
          + "|"
          + EDGE
          + "net"
          + EDGE
          + "[^\\p{L}\\p{N}_]*\\d");

  static final Pattern PRICE_LINE =
      Pattern.compile(
          EDGE
          + "fiyat|₺|"
          + EDGE
          + "tl"
          + EDGE
          + "|"
          + EDGE
          + "t[uli]{0,2}[^\\p{L}\\p{N}_]?i?kg"
          + EDGE
          + "|"
          + EDGE
          + "birim"
          + EDGE);

  static final Pattern AMOUNT =
      Pattern.compile(
          "(?<foreign>(?:€|\\$|£|eur(?:o|os)?"
          + EDGE
          + "|avro"
          + EDGE
          + "|usd"
          + EDGE
          + "|dolar[\\p{L}\\p{N}_]*|gbp"
          + EDGE
          + "|sterlin[\\p{L}\\p{N}_]*)\\s*(?<!\\d)(?<!\\d[.,])\\d+(?:[.,]\\d+)*|(?<!\\d)(?<!\\d[.,"
          + "])\\d+(?:[.,]\\d+)*\\s*(?:€|\\$|£|eur(?:o|os)?"
          + EDGE
          + "|avro"
          + EDGE
          + "|usd"
          + EDGE
          + "|dolar[\\p{L}\\p{N}_]*|gbp"
          + EDGE
          + "|sterlin[\\p{L}\\p{N}_]*))|(?<lira>(?<!\\d)(?<!\\d[.,])\\d+(?:[.,]\\d+)*|\\(emin\\ de"
          + "gilim\\))[⁰¹²³⁴⁵⁶⁷⁸⁹]*\\s*(?:₺|tl(?![a-z])|try"
          + EDGE
          + ")(?<kurusafter>\\s*\\d{1,2}\\s*(?:kr"
          + EDGE
          + "|krs"
          + EDGE
          + "|kuru[\\p{L}\\p{N}_]*))?|(?<masked>\\(emin\\ degilim\\))\\s*(?:kuru[\\p{L}\\p{N}_]*|k"
          + "rs?"
          + EDGE
          + ")|(?<kurus>(?<!\\d)(?<!\\d[.,])\\d+(?:[.,]\\d+)*)\\s*(?:kurus[\\p{L}\\p{N}_]*|krs?"
          + EDGE
          + ")|(?:₺|tl(?![a-z])|try"
          + EDGE
          + ")\\s*(?<after>(?<!\\d)(?<!\\d[.,])\\d+(?:[.,]\\d+)*|\\(emin\\ degilim\\))");

  static final Pattern PLAIN_AMOUNT =
      Pattern.compile(
          "(?<![\\d.,/%])\\d{1,3}(?:[.,]\\d{3})*[.,]\\d{2}(?![\\d/]|[.,]\\d|\\s*(?:%|kg|gr?|lt?|"
          + "ml|mg|mcg|cm|mm|m)(?![a-z]))|(?<![\\d.,/%])\\d+[.,]\\d{2}(?![\\d/]|[.,]\\d|\\s*(?:%|k"
          + "g|gr?|lt?|ml|mg|mcg|cm|mm|m)(?![a-z]))");

  static final Pattern PRICE_LABEL =
      Pattern.compile(
          "(?<![a-z])(?:genel\\s+toplam|toplam|tutar[\\p{L}\\p{N}_]*|odenecek|fiyat[\\p{L}\\p{N}"
          + "_]*)");

  static final Pattern LABEL_DOT =
      Pattern.compile(
          "(?<![a-z])(?:genel\\s+toplam|toplam|tutar[\\p{L}\\p{N}_]*|odenecek|fiyat[\\p{L}\\p{N}"
          + "_]*)\\.\\z");

  static final Pattern MASKED_AFTER_LABEL =
      Pattern.compile(
          "[\\p{L}\\p{N}_]*(?:(?!tarih|degis|adet|kod)[^\\d(])*(?<number>\\(emin\\ degilim\\))(?"
          + "![ \\t]*[a-z])");

  static final Pattern AFTER_LABEL =
      Pattern.compile(
          "[\\p{L}\\p{N}_]*[ \\t]*[:;,.\\-]?\\s*\\*?\\s*(?<number>(?<!\\d)(?<!\\d[.,])\\d+(?:[.,"
          + "]\\d+)*)(?![.,]?\\d)(?=[ \\t]*[.,;:]?[ \\t]*(?:\\n|\\z)|[ \\t]+\\d)");

  static final Pattern UNIT_AFTER =
      Pattern.compile(
          "\\s*(?:₺|tl)?\\s*/\\s*(?:1\\s*)?(?:kg|kilo[\\p{L}\\p{N}_]*|gr?|gram|lt?|litre[\\p{L}"
          + "\\p{N}_]*|ml|adet|ad|paket|m|metre[\\p{L}\\p{N}_]*|rulo|yikama|yaprak|tablet|kapsul|p"
          + "orsiyon|saat|km|gun|ay)(?![a-z])");

  static final Pattern UNIT_BEFORE =
      Pattern.compile(
          "b[il1|]r[il1|]m|(?<![a-z])(?:kg|kilo[\\p{L}\\p{N}_]*|gr?|gram|lt?|litre[\\p{L}\\p{N}_"
          + "]*|ml|adet|ad|paket|m|metre[\\p{L}\\p{N}_]*|rulo|yikama|yaprak|tablet|kapsul|porsiyon"
          + "|saat|km|gun|ay)\\s*(?:fiyat[\\p{L}\\p{N}_]*|[^\\p{L}\\p{N}_]*=)|\\A[^\\p{L}\\p{N}_]*"
          + "(?:1|100)\\s*(?:kg|kilo|gr?|gram|lt?|litre|ml|rulo|yikama|yaprak|tablet|kapsul)"
          + EDGE
          + "[^\\p{L}\\p{N}_]*\\z|(?<![a-z\\d.,])(?<!\\d\\s)(?:kg|kilo|litre|km)[^\\p{L}\\p{N}_]*"
          + "\\z");

  static final Pattern OLD =
      Pattern.compile(
          "(?<![a-z])(?:eski|onceki|en\\s+dusuk)");

  static final Pattern LIST =
      Pattern.compile(
          "(?<![a-z])(?:liste|normal|piyasa|etiket|tavsiye)");

  static final Pattern NOT_THE_PRICE =
      Pattern.compile(
          "kdv(?!\\s*(?:dahil|li))|(?<![a-z])(?:otv|haric|indirim(?!li)|iskonto|para\\s*ustu|nak"
          + "it|kredi|banka|kart(?!us|on|al)|visa|master|kazan|tasarruf|bakiye|kalan|limit|depozit"
          + "o|kapora|kargo|teslimat|kurye|taksit|aylik|ayda|guvence|gecikme|faiz|puan|kupon|hediy"
          + "e|bahsis|pesinat|acilis|ara\\s*(?:toplam|tutar)|2\\.?\\s*urun|ikinci|en\\s+az|minimum"
          + "|alt\\s+limit|uye|asgari|matrah|iade|yillik)|\\d\\s*[x×*]\\s*\\z|(?:\\A|\\s)[-–−]\\z");

  static final Pattern NOT_THE_PRICE_AFTER =
      Pattern.compile(
          "[^\\p{L}\\p{N}_]*(?:indirim|kazan|tasarruf|iade|hediye|puan|(?:ve\\s+)?(?:uzeri|ustu|"
          + "alti)|[x×*]\\s*\\d|taksit|['’]?\\s*[dt][ae]n\\s+(?:basla|itibaren))");

  static final Pattern CONDITION =
      Pattern.compile(
          "(?<![a-z])(?:uye(?:ler[\\p{L}\\p{N}_]*|lik|ye|nin|lere)?"
          + EDGE
          + "|kart(?:la|li|siz)"
          + EDGE
          + "|kart[\\p{L}\\p{N}_]*\\s+(?:fiyat|ozel)|card|money|club|mobil[\\p{L}\\p{N}_]*|uygulam"
          + "ada|kasada|sepette|asgari|donem\\s+borc|yillik|ikinci\\s+urun|ilk\\s+(?:siparis|alisv"
          + "eris)|(?:siparis|musteri)[\\p{L}\\p{N}_]*\\s+ozel|(?:uzeri|ustu)[\\p{L}\\p{N}_]*\\s+("
          + "?:alisveris|siparis|sepet)|tl\\s+ve\\s+(?:uzeri|ustu)(?![\\p{L}\\p{N}_]*\\s+(?:kargo|"
          + "teslimat|kurye|ucretsiz)))|(?<!\\d)\\d\\.\\s*urun");

  static final Pattern CREDIT =
      Pattern.compile(
          "(?<![a-z\\d])taksitli\\s+(?:satis\\s+)?(?:(?:fiyat|tutar|toplam)[\\p{L}\\p{N}_]*\\s*)"
          + "?:?\\s*(?:₺\\s*)?((?<!\\d)(?<!\\d[.,])\\d+(?:[.,]\\d+)*)");

  static final Pattern PER_PACK =
      Pattern.compile(
          "(?:\\A|\\n)[^\\p{L}\\p{N}_]*(?<number>1|100)\\s*(?<unit>kg|kilo|gr?|gram|lt?|litre|ml"
          + ")\\s+₺?\\s*(?<amount>(?<!\\d)(?<!\\d[.,])\\d+(?:[.,]\\d+)*)\\s*(?:tl|₺)?(?=\\s|\\z)");

  static final Pattern WHOSE_PRICE =
      Pattern.compile(
          "([a-z]{3,})\\s+fiyat");

  static final Pattern ANYONES_PRICE =
      Pattern.compile(
          "(?:satis|indirimli|indirim|yeni|kasa|kampanya[\\p{L}\\p{N}_]*|pesin|son|net|birim|esk"
          + "i|onceki|liste|normal|piyasa|etiket|tavsiye|perakende|urun|raf|dahil|toplam|guncel|en"
          + "\\s+dusuk|tek|adet|paket|kilo|litre)\\z");

  static final Pattern PACK =
      Pattern.compile(
          "(?<![\\d.,/])(?<number>\\d+(?:[.,]\\d+)?)\\s*(?<unit>kg|kilo|gr?|gram|lt?|litre|ml|cl"
          + ")"
          + EDGE
          + "(?!\\s*(?:=|:|/|fiyat|[x×]))");

  static final Pattern COLUMN_LABEL =
      Pattern.compile(
          "matrah|kdv(?!\\s*(?:dahil|li))|toplam|tutar|iskonto|indirim(?!li)");

  static final Pattern LONE_AMOUNT =
      Pattern.compile(
          "(?:\\A|\\n)[^\\p{L}\\p{N}_\\n]*\\d{1,3}(?:\\.?\\d{3})*[.,]\\d{2}[^\\p{L}\\p{N}_\\n]*("
          + "?=\\n|\\z)|"
          + EDGE
          + "(?:was|now|price|kg)[^\\p{L}\\p{N}_]{1,3}\\d+[.,]\\d{2}(?!\\d)|\\d\\s*lira"
          + EDGE);

  static final Pattern DISCOUNT_LINE =
      Pattern.compile(
          "(?<![a-z])(?:indirim(?!li)|iskonto)");

  static final Pattern COUNT_ONLY =
      Pattern.compile(
          "(?<![a-z])(?:genel\\s+toplam|toplam|tutar[\\p{L}\\p{N}_]*|odenecek)[^\\p{L}\\p{N}_]*"
          + "\\d+\\s*[a-z]");

  static final Pattern BANKNOTE =
      Pattern.compile(
          "(?<!\\d)(5|10|20|50|100|200)\\s*(?:turk\\s+lirasi|lira)"
          + EDGE);

  static final Pattern LIRA_WORDS =
      Pattern.compile(
          "((?<!\\d)(?<!\\d[.,])\\d+(?:[.,]\\d+)*)\\s*turk\\s+lirasi"
          + EDGE);

  static final Pattern[] FINAL_LABELS = {
      Pattern.compile(
          "(?<![a-z])(?:odenecek|odenmesi\\s+gereken|tahsil)"),
      Pattern.compile(
          "(?<![a-z])(?:genel|net)\\s+(?:toplam|tutar)|vergiler\\s+dahil"),
      Pattern.compile(
          "(?<![a-z])(?:toplam|tutar)"),
      Pattern.compile(
          "(?<![a-z])(?:indirimli|yeni|satis|kasa|kampanya[\\p{L}\\p{N}_]*|pesin|fiyatimiz)|kdv"
          + "\\s*(?:dahil|li)"),
      Pattern.compile(
          "(?<![a-z])fiyat")
  };

  /** The rank of each FINAL_LABELS pattern. */
  static final int[] FINAL_RANKS = {6, 5, 4, 3, 2};

  static final Pattern EXPIRY =
      OcrNumberRepair.turkish(
          "(?<![\\p{L}\\p{No}])(?:S\\.?\\s*K\\.?\\s*T\\.?|T\\.?\\s*E\\.?\\s*T\\.?\\s*T\\.?|S\\.?"
          + "\\s*T\\.?\\s*T\\.?|EXP(?:IRY|IRES)?\\.?(?:\\s+DATE)?|BEST\\s+BEFORE(?:\\s+END)?|BBE?|"
          + "USE\\s+BY|SON\\s+KULLANIM(?:\\s+T[\\p{L}\\p{No}]{4,6}|\\s+TAR\\.?)?|SON\\s+T[ÜU]K(?:E"
          + "T[İI]M|\\.)?(?:\\s*TAR\\.?)?|SON\\s+KUL(?:L(?:ANMA)?)?\\.?\\s*(?:T[\\p{L}\\p{No}]{4,6"
          + "}|TAR\\.?)?|T[ÜUİIıi]{1,2}KET[İI]M\\s+T[\\p{L}\\p{No}]{4,6})(?:\\s*/\\s*EXP\\.?)?\\s{"
          + "0,9}[:;,.\\-]?\\s{0,9}((?:\\d{1,2}\\s?[./\\-]\\s?\\d{1,2}\\s?[./\\-]\\s?(?:\\d{4}|\\d"
          + "{2})(?!\\d)|\\d{1,2}[./\\-](?:\\d{4}|\\d{2}(?![ \\t]\\d{4}(?!\\d)))(?!\\d)|\\d{4}[./"
          + "\\-]\\d{1,2}(?:[./\\-]\\d{1,2})?(?!\\d)|(?:\\d{1,2}\\s+)?(?:ocak|oca|şubat|subat|şub|"
          + "sub|mart|mar|nisan|nis|mayıs|mayis|may|haziran|haz|temmuz|tem|ağustos|agustos|ağu|agu"
          + "|eylül|eylul|eyl|ekim|eki|kasım|kasim|kas|aralık|aralik|ara|jan(?:uary)?|feb(?:ruary)"
          + "?|mar(?:ch)?|apr(?:il)?|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:obe"
          + "r)?|nov(?:ember)?|dec(?:ember)?)\\s+(?:\\d{4}|\\d{2})(?!\\d)))");

  static final Pattern PRODUCTION_BEFORE =
      OcrNumberRepair.turkish(
          "(?<![\\p{L}\\p{No}])(?:[ÜUO]\\.?\\s?T\\.?|(?:[ÜU]RET[İI]M|[İI]MAL(?:AT)?|PAKETLEME|AM"
          + "BALAJ(?:LAMA)?|DOLUM|KES[İI]M|YUMURTLAMA|HASAT)(?:\\s+T(?:AR[İI]H[İI]|AR\\.?|\\.))?|M"
          + "FG\\.?|PROD\\.?)\\s{0,9}[:;,.\\-]?\\s{0,9}[/|&]?\\s*(?:ve\\s+)?\\z");

  static final Pattern PRODUCTION_AFTER =
      OcrNumberRepair.turkish(
          "\\s*(?<![\\p{L}\\p{No}])(?:[ÜUO]\\.?\\s?T\\.?|(?:[ÜU]RET[İI]M|[İI]MAL(?:AT)?|PAKETLEM"
          + "E|AMBALAJ(?:LAMA)?|DOLUM|KES[İI]M|YUMURTLAMA|HASAT)(?:\\s+T(?:AR[İI]H[İI]|AR\\.?|\\.)"
          + ")?|MFG\\.?|PROD\\.?)\\s{0,9}[:;,.\\-]?\\s{0,9}(?=\\n|\\z)(?!\\s*(?:\\d{1,2}\\s?[./\\-"
          + "]\\s?\\d{1,2}\\s?[./\\-]\\s?(?:\\d{4}|\\d{2})(?!\\d)|\\d{1,2}[./\\-](?:\\d{4}|\\d{2}("
          + "?![ \\t]\\d{4}(?!\\d)))(?!\\d)|\\d{4}[./\\-]\\d{1,2}(?:[./\\-]\\d{1,2})?(?!\\d)|(?:\\"
          + "d{1,2}\\s+)?(?:ocak|oca|şubat|subat|şub|sub|mart|mar|nisan|nis|mayıs|mayis|may|hazira"
          + "n|haz|temmuz|tem|ağustos|agustos|ağu|agu|eylül|eylul|eyl|ekim|eki|kasım|kasim|kas|ara"
          + "lık|aralik|ara|jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|jun(?:e)?|jul(?:y)?|a"
          + "ug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\\s+(?:\\d{4}"
          + "|\\d{2})(?!\\d)))");

  static final Pattern EXPIRY_THEN_PRODUCTION =
      OcrNumberRepair.turkish(
          "(?<![\\p{L}\\p{No}])(?:S\\.?\\s*K\\.?\\s*T\\.?|T\\.?\\s*E\\.?\\s*T\\.?\\s*T\\.?|S\\.?"
          + "\\s*T\\.?\\s*T\\.?|EXP(?:IRY|IRES)?\\.?(?:\\s+DATE)?|BEST\\s+BEFORE(?:\\s+END)?|BBE?|"
          + "USE\\s+BY|SON\\s+KULLANIM(?:\\s+T[\\p{L}\\p{No}]{4,6}|\\s+TAR\\.?)?|SON\\s+T[ÜU]K(?:E"
          + "T[İI]M|\\.)?(?:\\s*TAR\\.?)?|SON\\s+KUL(?:L(?:ANMA)?)?\\.?\\s*(?:T[\\p{L}\\p{No}]{4,6"
          + "}|TAR\\.?)?|T[ÜUİIıi]{1,2}KET[İI]M\\s+T[\\p{L}\\p{No}]{4,6})(?:\\s*/\\s*EXP\\.?)?\\s{"
          + "0,9}[:;,.\\-]?\\s{0,9}[/|&]?\\s*(?:ve\\s+)?(?<![\\p{L}\\p{No}])(?:[ÜUO]\\.?\\s?T\\.?|"
          + "(?:[ÜU]RET[İI]M|[İI]MAL(?:AT)?|PAKETLEME|AMBALAJ(?:LAMA)?|DOLUM|KES[İI]M|YUMURTLAMA|H"
          + "ASAT)(?:\\s+T(?:AR[İI]H[İI]|AR\\.?|\\.))?|MFG\\.?|PROD\\.?)\\s{0,9}[:;,.\\-]?\\s{0,9}"
          + "((?:\\d{1,2}\\s?[./\\-]\\s?\\d{1,2}\\s?[./\\-]\\s?(?:\\d{4}|\\d{2})(?!\\d)|\\d{1,2}[."
          + "/\\-](?:\\d{4}|\\d{2}(?![ \\t]\\d{4}(?!\\d)))(?!\\d)|\\d{4}[./\\-]\\d{1,2}(?:[./\\-]"
          + "\\d{1,2})?(?!\\d)|(?:\\d{1,2}\\s+)?(?:ocak|oca|şubat|subat|şub|sub|mart|mar|nisan|nis"
          + "|mayıs|mayis|may|haziran|haz|temmuz|tem|ağustos|agustos|ağu|agu|eylül|eylul|eyl|ekim|"
          + "eki|kasım|kasim|kas|aralık|aralik|ara|jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)"
          + "?|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec("
          + "?:ember)?)\\s+(?:\\d{4}|\\d{2})(?!\\d)))");

  static final Pattern DATE_BEFORE =
      OcrNumberRepair.turkish(
          "(?:\\A|\\n)[ \\t]*((?:\\d{1,2}\\s?[./\\-]\\s?\\d{1,2}\\s?[./\\-]\\s?(?:\\d{4}|\\d{2})"
          + "(?!\\d)|\\d{1,2}[./\\-](?:\\d{4}|\\d{2}(?![ \\t]\\d{4}(?!\\d)))(?!\\d)|\\d{4}[./\\-]"
          + "\\d{1,2}(?:[./\\-]\\d{1,2})?(?!\\d)|(?:\\d{1,2}\\s+)?(?:ocak|oca|şubat|subat|şub|sub|"
          + "mart|mar|nisan|nis|mayıs|mayis|may|haziran|haz|temmuz|tem|ağustos|agustos|ağu|agu|eyl"
          + "ül|eylul|eyl|ekim|eki|kasım|kasim|kas|aralık|aralik|ara|jan(?:uary)?|feb(?:ruary)?|ma"
          + "r(?:ch)?|apr(?:il)?|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|"
          + "nov(?:ember)?|dec(?:ember)?)\\s+(?:\\d{4}|\\d{2})(?!\\d)))[ \\t]*[/|,\\-]?[ \\t]*\\z");

  static final Pattern NEXT_DATE =
      OcrNumberRepair.turkish(
          "\\s*(?:[/|&,\\-–]|ve"
          + EDGE
          + ")?\\s*((?:\\d{1,2}\\s?[./\\-]\\s?\\d{1,2}\\s?[./\\-]\\s?(?:\\d{4}|\\d{2})(?!\\d)|\\d{"
          + "1,2}[./\\-](?:\\d{4}|\\d{2}(?![ \\t]\\d{4}(?!\\d)))(?!\\d)|\\d{4}[./\\-]\\d{1,2}(?:[."
          + "/\\-]\\d{1,2})?(?!\\d)|(?:\\d{1,2}\\s+)?(?:ocak|oca|şubat|subat|şub|sub|mart|mar|nisa"
          + "n|nis|mayıs|mayis|may|haziran|haz|temmuz|tem|ağustos|agustos|ağu|agu|eylül|eylul|eyl|"
          + "ekim|eki|kasım|kasim|kas|aralık|aralik|ara|jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr("
          + "?:il)?|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?"
          + "|dec(?:ember)?)\\s+(?:\\d{4}|\\d{2})(?!\\d)))(?!\\s*(?:₺|(?:TL|mg|ml|gr?|kg)"
          + EDGE
          + "))");

  static final Pattern ANY_DATE =
      OcrNumberRepair.turkish(
          "(?<![\\d.,/])((?:\\d{1,2}\\s?[./\\-]\\s?\\d{1,2}\\s?[./\\-]\\s?(?:\\d{4}|\\d{2})(?!\\"
          + "d)|\\d{1,2}[./\\-](?:\\d{4}|\\d{2}(?![ \\t]\\d{4}(?!\\d)))(?!\\d)|\\d{4}[./\\-]\\d{1,"
          + "2}(?:[./\\-]\\d{1,2})?(?!\\d)|(?:\\d{1,2}\\s+)?(?:ocak|oca|şubat|subat|şub|sub|mart|m"
          + "ar|nisan|nis|mayıs|mayis|may|haziran|haz|temmuz|tem|ağustos|agustos|ağu|agu|eylül|eyl"
          + "ul|eyl|ekim|eki|kasım|kasim|kas|aralık|aralik|ara|jan(?:uary)?|feb(?:ruary)?|mar(?:ch"
          + ")?|apr(?:il)?|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:"
          + "ember)?|dec(?:ember)?)\\s+(?:\\d{4}|\\d{2})(?!\\d)))(?!\\s*(?:₺|(?:TL|mg|ml|gr?|kg)"
          + EDGE
          + "))");

  static final Pattern DATE_GOES_ON =
      Pattern.compile(
          "[ \\t]?[./\\-][ \\t]?\\d|,\\d");

  static final Pattern EXPIRY_NO_DATE =
      OcrNumberRepair.turkish(
          "(?<![\\p{L}\\p{No}])(?:S\\.?\\s*K\\.?\\s*T\\.?|T\\.?\\s*E\\.?\\s*T\\.?\\s*T\\.?|S\\.?"
          + "\\s*T\\.?\\s*T\\.?|EXP(?:IRY|IRES)?\\.?(?:\\s+DATE)?|BEST\\s+BEFORE(?:\\s+END)?|BBE?|"
          + "USE\\s+BY|SON\\s+KULLANIM(?:\\s+T[\\p{L}\\p{No}]{4,6}|\\s+TAR\\.?)?|SON\\s+T[ÜU]K(?:E"
          + "T[İI]M|\\.)?(?:\\s*TAR\\.?)?|SON\\s+KUL(?:L(?:ANMA)?)?\\.?\\s*(?:T[\\p{L}\\p{No}]{4,6"
          + "}|TAR\\.?)?|T[ÜUİIıi]{1,2}KET[İI]M\\s+T[\\p{L}\\p{No}]{4,6})(?:\\s*/\\s*EXP\\.?)?\\s{"
          + "0,9}[:;,.\\-]?\\s{0,9}(\\d[\\p{L}\\p{N}_.,/\\-]*[./\\-][\\p{L}\\p{N}_.,/\\-]*|\\d{4,}"
          + "|\\d{1,2}[ \\t]+\\d{4}(?!\\d)|\\d{1,2}[ \\t]*[./\\-][ \\t]*\\d[\\d./\\-]*|[Oo][ \\t]?"
          + "\\d[\\p{L}\\p{N}_.,/\\-]*|\\d[ \\t]\\d[\\p{L}\\p{N}_.,/\\-]*|\\d{1,2}[ \\t]+\\d{2}(?!"
          + "\\d)|\\d{0,2}\\s?(?:ocak|oca|şubat|subat|şub|sub|mart|mar|nisan|nis|mayıs|mayis|may|h"
          + "aziran|haz|temmuz|tem|ağustos|agustos|ağu|agu|eylül|eylul|eyl|ekim|eki|kasım|kasim|ka"
          + "s|aralık|aralik|ara|jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|jun(?:e)?|jul(?:"
          + "y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)[ \\t]?["
          + "./\\-]?[ \\t]?\\d{2,4}(?!\\d)|\\(emin\\ değilim\\))");

  static final Pattern EXPIRY_LABEL =
      OcrNumberRepair.turkish(
          "(?<![\\p{L}\\p{No}])(?:S\\.?\\s*K\\.?\\s*T\\.?|T\\.?\\s*E\\.?\\s*T\\.?\\s*T\\.?|S\\.?"
          + "\\s*T\\.?\\s*T\\.?|EXP(?:IRY|IRES)?\\.?(?:\\s+DATE)?|BEST\\s+BEFORE(?:\\s+END)?|BBE?|"
          + "USE\\s+BY|SON\\s+KULLANIM(?:\\s+T[\\p{L}\\p{No}]{4,6}|\\s+TAR\\.?)?|SON\\s+T[ÜU]K(?:E"
          + "T[İI]M|\\.)?(?:\\s*TAR\\.?)?|SON\\s+KUL(?:L(?:ANMA)?)?\\.?\\s*(?:T[\\p{L}\\p{No}]{4,6"
          + "}|TAR\\.?)?|T[ÜUİIıi]{1,2}KET[İI]M\\s+T[\\p{L}\\p{No}]{4,6})(?:\\s*/\\s*EXP\\.?)?\\s{"
          + "0,9}[:;,.\\-]?\\s{0,9}()(?!\\s*\\d)");

  static final Pattern PRODUCTION_WORD =
      OcrNumberRepair.turkish(
          "(?<![\\p{L}\\p{No}])(?:[ÜUO]\\.?\\s?T\\.?|(?:[ÜU]RET[İI]M|[İI]MAL(?:AT)?|PAKETLEME|AM"
          + "BALAJ(?:LAMA)?|DOLUM|KES[İI]M|YUMURTLAMA|HASAT)(?:\\s+T(?:AR[İI]H[İI]|AR\\.?|\\.))?|M"
          + "FG\\.?|PROD\\.?)\\s{0,9}[:;,.\\-]?\\s{0,9}");

  static final Pattern STREET =
      Pattern.compile(
          "[\\p{L}\\p{No}]{2,}[ \\t]+\\z");

  static final Pattern OWN_DATE_LABEL =
      Pattern.compile(
          ":|"
          + EDGE
          + "(?:u\\.?\\s?t|uretim|imal|ith[\\p{L}\\p{N}_]*|lot|parti|seri|sn|tar(?:ih[\\p{L}\\p{N}"
          + "_]*)?|yumurtlama|paket[\\p{L}\\p{N}_]*|dolum|kesim|mfg|prod|fiyat|skt|tett|stt|exp)"
          + EDGE);

  static final Pattern ENGLISH_LABEL =
      Pattern.compile(
          "exp|best|bb|use");

  static final Pattern ANY_DATE_FORM =
      OcrNumberRepair.turkish(
          "(?<![\\d.,/])((?:\\d{1,2}\\s?[./\\-]\\s?\\d{1,2}\\s?[./\\-]\\s?(?:\\d{4}|\\d{2})(?!\\"
          + "d)|\\d{1,2}[./\\-](?:\\d{4}|\\d{2}(?![ \\t]\\d{4}(?!\\d)))(?!\\d)|\\d{4}[./\\-]\\d{1,"
          + "2}(?:[./\\-]\\d{1,2})?(?!\\d)|(?:\\d{1,2}\\s+)?(?:ocak|oca|şubat|subat|şub|sub|mart|m"
          + "ar|nisan|nis|mayıs|mayis|may|haziran|haz|temmuz|tem|ağustos|agustos|ağu|agu|eylül|eyl"
          + "ul|eyl|ekim|eki|kasım|kasim|kas|aralık|aralik|ara|jan(?:uary)?|feb(?:ruary)?|mar(?:ch"
          + ")?|apr(?:il)?|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:"
          + "ember)?|dec(?:ember)?)\\s+(?:\\d{4}|\\d{2})(?!\\d)))(?!\\s*(?:₺|(?:TL|mg|ml|gr?|kg)"
          + EDGE
          + "))|(?<![\\p{L}\\p{N}])\\d{1,2}(?:ocak|oca|şubat|subat|şub|sub|mart|mar|nisan|nis|mayı"
          + "s|mayis|may|haziran|haz|temmuz|tem|ağustos|agustos|ağu|agu|eylül|eylul|eyl|ekim|eki|k"
          + "asım|kasim|kas|aralık|aralik|ara|jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|jun"
          + "(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:emb"
          + "er)?)\\d{2,4}(?!\\d)");

  static final Pattern KNOWN_DATE =
      Pattern.compile(
          EDGE
          + "(?:tarih[\\p{L}\\p{N}_]*|uretim[\\p{L}\\p{N}_]*|imal[\\p{L}\\p{N}_]*|dondur[\\p{L}\\p"
          + "{N}_]*|donma[\\p{L}\\p{N}_]*|cozul[\\p{L}\\p{N}_]*|acil[\\p{L}\\p{N}_]*|acma|hazirla["
          + "\\p{L}\\p{N}_]*|ruhsat[\\p{L}\\p{N}_]*|fatura[\\p{L}\\p{N}_]*|odeme[\\p{L}\\p{N}_]*|k"
          + "ampanya[\\p{L}\\p{N}_]*|gecerli[\\p{L}\\p{N}_]*|dogum[\\p{L}\\p{N}_]*|basim|baski|kon"
          + "trol[\\p{L}\\p{N}_]*|bakim|muayene[\\p{L}\\p{N}_]*|randevu[\\p{L}\\p{N}_]*|saat|dolum"
          + "|paket[\\p{L}\\p{N}_]*|hasat|sefer|kalkis|varis|production|made|mfg|opened|frozen|u\\"
          + ".?\\s?t)"
          + EDGE);

  static final Pattern DOSE_QUESTION =
      Pattern.compile(
          EDGE
          + "(?:ne\\s+kadar|kac\\s+(?:tane|adet|damla|kasik|olcek|puf|fis|unite|kapsul|hap|ampul|m"
          + "l|cc)[\\p{L}\\p{N}_]*|kacar)\\s+(?:[\\p{L}\\p{N}_]+\\s+){0,2}(?:ic(?:eyim|elim|ilir|i"
          + "lmeli|iyor|iliyor|ecegim|ecek|meli|ebilir|erim|er|sem|sin)|yut|kullan|damlat|uygula|c"
          + "igne|enjekte|surey|surul|surme|sikay|sikil|al(?:ayim|mali|inir|inmali|acagim)|veril|v"
          + "ermeli)[\\p{L}\\p{N}_]*|"
          + EDGE
          + "(?:cocu[kg]|bebe[kg]|anne|baba|dede|nine|hasta|ogl|kizim|kizin|torun)[\\p{L}\\p{N}_]*"
          + "\\s+(?:[\\p{L}\\p{N}_]+\\s+){0,2}(?:ne\\s+kadar|kac)\\s+(?:[\\p{L}\\p{N}_]+\\s+)?ver["
          + "\\p{L}\\p{N}_]*|\\A(?!.*"
          + EDGE
          + "(?:kasa|kasiyer|taksi|sofor|garson|para|odeme)).*"
          + EDGE
          + "ne\\s+kadar\\s+vereyim");

  private LabelPatterns() {}
}
