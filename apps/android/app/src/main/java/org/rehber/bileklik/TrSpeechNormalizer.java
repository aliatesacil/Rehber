package org.rehber.bileklik;

import java.math.BigInteger;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collection;
import java.util.Collections;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Written Turkish -> what a Turkish speaker would say, right before Android TextToSpeech (the screen
 * keeps the written form). Rule-by-rule port of {@code services/ocr/tr_speech.py} {@code normalize},
 * in the same order: "SKT 12.2027" -> "son kullanma tarihi Aralık iki bin yirmi yedi", "500 mg" ->
 * "beş yüz miligram", "12,50 TL" -> "on iki lira elli kuruş", "2x1" -> "iki kere bir". Doses, dates
 * and amounts are the errors that hurt a blind user most, so a dose that can be read two ways also
 * says how it is printed: "1.250 mg" -> "bin iki yüz elli miligram, yazılışı bir nokta iki yüz elli".
 *
 * <p>Python's {@code re} is Unicode-aware ({@code \w}, {@code \b}, {@code \s}); Java's and Android's
 * (ICU) defaults differ from it and from each other, so every pattern below is written in Python
 * syntax and translated by {@link #py} into explicit Unicode classes that behave the same on the JVM
 * (unit tests) and on the phone. Digits are ASCII {@code 0-9} only; every other case matches the
 * server's output exactly (TrSpeechNormalizerTest and its golden file, which
 * {@code tests/service/android_text_parity_test.py --write} generates from the Python module).
 */
public final class TrSpeechNormalizer {
  private static final String[] ONES = {
    "", "bir", "iki", "üç", "dört", "beş", "altı", "yedi", "sekiz", "dokuz"
  };
  private static final String[] TENS = {
    "", "on", "yirmi", "otuz", "kırk", "elli", "altmış", "yetmiş", "seksen", "doksan"
  };
  private static final BigInteger THOUSAND = BigInteger.valueOf(1000);
  private static final BigInteger[] SCALE_VALUES = {
    THOUSAND.pow(4), THOUSAND.pow(3), THOUSAND.pow(2), THOUSAND
  };
  private static final String[] SCALE_NAMES = {"trilyon", "milyar", "milyon", "bin"};
  private static final String[] DIGIT = {
    "sıfır", "bir", "iki", "üç", "dört", "beş", "altı", "yedi", "sekiz", "dokuz"
  };
  static final String[] MONTHS = {
    "Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim",
    "Kasım", "Aralık"
  };

  private static final Map<Character, String> LETTERS = new HashMap<>();

  static {
    String[][] l = {
      {"A", "a"}, {"B", "be"}, {"C", "ce"}, {"Ç", "çe"}, {"D", "de"}, {"E", "e"}, {"F", "fe"},
      {"G", "ge"}, {"Ğ", "yumuşak ge"}, {"H", "he"}, {"I", "ı"}, {"İ", "i"}, {"J", "je"},
      {"K", "ke"}, {"L", "le"}, {"M", "me"}, {"N", "ne"}, {"O", "o"}, {"Ö", "ö"}, {"P", "pe"},
      {"Q", "kü"}, {"R", "re"}, {"S", "se"}, {"Ş", "şe"}, {"T", "te"}, {"U", "u"}, {"Ü", "ü"},
      {"V", "ve"}, {"W", "dabılyu"}, {"X", "iks"}, {"Y", "ye"}, {"Z", "ze"},
    };
    for (String[] e : l) LETTERS.put(e[0].charAt(0), e[1]);
  }

  private static final String VOWELS = "aeıioöuüAEIİOÖUÜ";

  private static boolean isVowel(char c) {
    return VOWELS.indexOf(c) >= 0;
  }

  // ---------------------------------------------------------------------------- regex dialect

  private static final String WORD_BODY = "\\p{L}\\p{N}_";
  private static final String SPACE_BODY =
      "\\t\\n\\x0B\\f\\r \\u001C-\\u001F\\u0085\\u00A0\\u1680\\u2000-\\u200A\\u2028\\u2029"
          + "\\u202F\\u205F\\u3000";
  private static final String BOUNDARY =
      "(?:(?<=[" + WORD_BODY + "])(?![" + WORD_BODY + "])|(?<![" + WORD_BODY + "])(?=["
          + WORD_BODY + "]))";
  /** Python's way to write "a letter": a word character that is no digit and no underscore. */
  private static final String LETTER = "[^\\W\\d_]";

  /**
   * Translates a Python {@code re} pattern into one that means the same in java.util.regex on
   * both the JVM and Android: {@code \w \W \d \s \S \b [^\W\d_]} become explicit Unicode classes,
   * and {@code $} stands at the end or before one last line feed only.
   */
  static String py(String pattern) {
    StringBuilder out = new StringBuilder(pattern.length() * 2);
    boolean inClass = false;
    for (int i = 0; i < pattern.length(); i++) {
      char c = pattern.charAt(i);
      if (!inClass && pattern.startsWith(LETTER, i)) {
        out.append("[\\p{L}\\p{Nl}\\p{No}]");
        i += LETTER.length() - 1;
        continue;
      }
      if (c == '\\' && i + 1 < pattern.length()) {
        char n = pattern.charAt(++i);
        switch (n) {
          case 'w':
            out.append(inClass ? WORD_BODY : "[" + WORD_BODY + "]");
            break;
          case 'W':
            if (inClass) throw new IllegalArgumentException("\\W inside a class: " + pattern);
            out.append("[^" + WORD_BODY + "]");
            break;
          case 'd':
            out.append(inClass ? "0-9" : "[0-9]");
            break;
          case 's':
            out.append(inClass ? SPACE_BODY : "[" + SPACE_BODY + "]");
            break;
          case 'S':
            if (inClass) throw new IllegalArgumentException("\\S inside a class: " + pattern);
            out.append("[^" + SPACE_BODY + "]");
            break;
          case 'b':
            if (inClass) throw new IllegalArgumentException("\\b inside a class: " + pattern);
            out.append(BOUNDARY);
            break;
          default:
            out.append(c).append(n);
        }
        continue;
      }
      if (c == '[' && !inClass) {
        inClass = true;
        out.append(c);
        // A ']' right after '[' (or '[^') is a literal in Python; escape it for Java.
        if (i + 1 < pattern.length() && pattern.charAt(i + 1) == '^') {
          out.append('^');
          i++;
        }
        if (i + 1 < pattern.length() && pattern.charAt(i + 1) == ']') {
          out.append("\\]");
          i++;
        }
        continue;
      }
      if (inClass && "[{}$&".indexOf(c) >= 0) {
        out.append('\\').append(c); // plain characters in a Python class
        continue;
      }
      if (c == '$') {
        out.append("(?=\\n?\\z)");
        continue;
      }
      if (c == ']' && inClass) inClass = false;
      out.append(c);
    }
    return out.toString();
  }

  /**
   * Python's {@code re.IGNORECASE} spelled out letter by letter, because the engines disagree on
   * exactly the letters of Turkish: for Python and the JVM "i" also matches ı and İ, for ICU not.
   * Letters inside a class or behind a backslash are left alone.
   */
  static String anyCase(String pattern) {
    StringBuilder out = new StringBuilder(pattern.length() * 3);
    boolean inClass = false;
    for (int i = 0; i < pattern.length(); i++) {
      char c = pattern.charAt(i);
      if (c == '\\') {
        out.append(c).append(pattern.charAt(++i));
        continue;
      }
      if (c == '[') inClass = true;
      else if (c == ']') inClass = false;
      if (inClass || !Character.isLetter(c)) out.append(c);
      else if ("iıIİ".indexOf(c) >= 0) out.append("[iıIİ]");
      else if (c == 's' || c == 'S') out.append("[sSſ]");
      else if (c == 'k' || c == 'K') out.append("[kK\u212A]");
      else out.append('[').append(Character.toLowerCase(c)).append(Character.toUpperCase(c)).append(']');
    }
    return out.toString();
  }

  private static Pattern re(String pythonPattern) {
    return Pattern.compile(py(pythonPattern));
  }

  /** What to say for one match; {@code s} is the whole text it was found in. */
  private interface Rule {
    String say(Matcher m, String s);
  }

  /** Python {@code re.sub(pattern, function, text)}. */
  private static String sub(Pattern p, String s, Rule f) {
    Matcher m = p.matcher(s);
    if (!m.find()) return s;
    StringBuilder sb = new StringBuilder(s.length() + 32);
    int last = 0;
    do {
      sb.append(s, last, m.start()).append(f.say(m, s));
      last = m.end();
    } while (m.find());
    sb.append(s, last, s.length());
    return sb.toString();
  }

  private static String sub(Pattern p, String s, String literal) {
    return sub(p, s, (m, all) -> literal);
  }

  /** The text behind a match, where {@link #starts} then looks (Python: m.string[m.end():]). */
  private static String after(Matcher m, String s) {
    return s.substring(m.end());
  }

  /** At most n characters in front of a match. */
  private static String before(Matcher m, String s, int n) {
    return s.substring(Math.max(0, m.start() - n), m.start());
  }

  /** Python {@code re.match(pattern, text) is not None}. */
  private static boolean starts(Pattern p, String s) {
    return p.matcher(s).lookingAt();
  }

  private static boolean has(Pattern p, String s) {
    return p.matcher(s).find();
  }

  private static String orElse(String value, String otherwise) {
    return value != null ? value : otherwise;
  }

  private static boolean isPySpace(char c) {
    return Character.isWhitespace(c)
        || c == '\u00A0'
        || c == '\u2007'
        || c == '\u202F'
        || c == '\u0085'
        || (c >= '\u001C' && c <= '\u001F');
  }

  /** Python {@code str.strip()}. */
  private static String strip(String s) {
    int a = 0, b = s.length();
    while (a < b && isPySpace(s.charAt(a))) a++;
    while (b > a && isPySpace(s.charAt(b - 1))) b--;
    return s.substring(a, b);
  }

  /** Regex alternatives, longest first; a stable sort keeps the table order, like Python's sorted(). */
  private static String longestFirst(Collection<String> words) {
    List<String> sorted = new ArrayList<>(words);
    Collections.sort(sorted, (x, y) -> Integer.compare(y.length(), x.length()));
    return String.join("|", sorted).replace("$", "\\$");
  }

  // ---------------------------------------------------------------------------- numbers

  private static String belowThousand(int n) {
    int hundreds = n / 100, rest = n % 100, tens = rest / 10, ones = rest % 10;
    List<String> words = new ArrayList<>(3);
    if (hundreds != 0) words.add(hundreds == 1 ? "yüz" : ONES[hundreds] + " yüz");
    if (tens != 0) words.add(TENS[tens]);
    if (ones != 0) words.add(ONES[ones]);
    return String.join(" ", words);
  }

  /** Integer -> Turkish words: 1250 -> "bin iki yüz elli", 1000000 -> "bir milyon", -3 -> "eksi üç". */
  public static String numberWords(long n) {
    return numberWords(BigInteger.valueOf(n));
  }

  private static String numberWords(BigInteger n) {
    if (n.signum() == 0) return "sıfır";
    if (n.signum() < 0) return "eksi " + numberWords(n.negate());
    List<String> words = new ArrayList<>();
    for (int i = 0; i < SCALE_VALUES.length; i++) {
      BigInteger[] parts = n.divideAndRemainder(SCALE_VALUES[i]);
      n = parts[1];
      if (parts[0].signum() != 0) {
        // "bin", never "bir bin"; but "bir milyon", "bir milyar".
        words.add(
            parts[0].equals(BigInteger.ONE) && SCALE_VALUES[i].equals(THOUSAND)
                ? SCALE_NAMES[i]
                : numberWords(parts[0]) + " " + SCALE_NAMES[i]);
      }
    }
    if (n.signum() != 0) words.add(belowThousand(n.intValue()));
    return String.join(" ", words);
  }

  private static String numberWords(String digits) {
    return numberWords(new BigInteger(digits));
  }

  /** Read a digit string one by one: "0532" -> "sıfır beş üç iki". */
  public static String digitsWords(String digits) {
    List<String> out = new ArrayList<>();
    for (int i = 0; i < digits.length(); i++) {
      char c = digits.charAt(i);
      if (c >= '0' && c <= '9') out.add(DIGIT[c - '0']);
    }
    return String.join(" ", out);
  }

  /** "0532" -> "sıfır beş yüz otuz iki" (leading zeros read, then the number). */
  private static String intWithZeros(String digits) {
    int zeros = 0;
    while (zeros < digits.length() && digits.charAt(zeros) == '0') zeros++;
    String stripped = digits.substring(zeros);
    String head = String.join(" ", Collections.nCopies(zeros, "sıfır"));
    if (stripped.isEmpty()) return head;
    return (head.isEmpty() ? "" : head + " ") + numberWords(stripped);
  }

  /** "PTT" -> "pe te te" (Turkish letter names). */
  public static String spellLetters(String word) {
    String upper = word.toUpperCase(Locale.ROOT);
    List<String> out = new ArrayList<>();
    for (int i = 0; i < upper.length(); i++) {
      char ch = upper.charAt(i);
      if (Character.isLetter(ch)) out.add(orElse(LETTERS.get(ch), String.valueOf(ch)));
    }
    return String.join(" ", out);
  }

  /** Attach a written suffix to number words: 4'e -> "dörde" (t -> d before a vowel). */
  private static String soften(String words, String suffix) {
    if (!suffix.isEmpty() && isVowel(suffix.charAt(0)) && words.endsWith("dört"))
      words = words.substring(0, words.length() - 1) + "d";
    return words + suffix;
  }

  static String trLower(String word) {
    return word.replace('I', 'ı').replace('İ', 'i').toLowerCase(Locale.ROOT);
  }

  // ---------------------------------------------------------------------------- word tables

  private static final String TR_LOWER = "a-zçğıöşü";
  private static final String TR_UPPER = "A-ZÇĞİÖŞÜ";
  private static final List<String> NUMBER_WORDS = new ArrayList<>();

  static {
    NUMBER_WORDS.addAll(Arrays.asList(ONES).subList(1, ONES.length));
    NUMBER_WORDS.addAll(Arrays.asList(TENS).subList(1, TENS.length));
    NUMBER_WORDS.addAll(Arrays.asList("sıfır", "yüz"));
    NUMBER_WORDS.addAll(Arrays.asList(SCALE_NAMES));
  }

  /** One written form and what is said for it. */
  private static final class Spoken {
    final Pattern written;
    final String words;

    Spoken(String written, String words) {
      this.written = re(written);
      this.words = words;
    }
  }

  private static Spoken[] table(String... pairs) {
    Spoken[] out = new Spoken[pairs.length / 2];
    for (int i = 0; i < out.length; i++) out[i] = new Spoken(pairs[2 * i], pairs[2 * i + 1]);
    return out;
  }

  /**
   * Expiry and production labels (and "No"): spoken first, because they tell the date rules what
   * "03/27" is.
   */
  private static final Spoken[] LABELS =
      table(
          "\\b" + anyCase("S\\.?\\s?K\\.?\\s?T") + "\\.?(?:'\\w+)?(?=\\W|\\d|$)", "son kullanma tarihi",
          "\\b[Ss]on\\s?[Kk]ul\\.?\\s?[Tt]ar\\.?(?=\\W|\\d|$)", "son kullanma tarihi",
          "\\bS\\.?T\\.?T\\.?(?:'\\w+)?(?=\\W|\\d|$)", "son tüketim tarihi",
          "\\bT\\.?E\\.?T\\.?T\\.?(?:'\\w+)?(?=\\W|\\d|$)", "tavsiye edilen tüketim tarihi",
          "\\bÜ\\.?\\s?T\\.?(?=\\s*[:\\d])|\\bÜRT\\.?(?=\\s*[:\\d])", "üretim tarihi",
          "\\b(?:EXP|Exp|exp)(?![^\\W\\d_])\\.?(?:\\s?(?:DATE|Date|date)(?![^\\W\\d_])\\.?)?"
              + "(?=[\\s/.]*(?:[:\\d]|[A-ZŞİĞ]{3}[\\s./-]{0,2}20\\d\\d))", "son kullanma",
          "\\b(?:MFG|Mfg)\\.?(?=\\s*[:\\d])", "üretim",
          // Before the slash rule: "No: 3/12" is no fraction.
          "\\b(?:[Nn]o|NO)\\s?[.:](?=\\s*\\d)", "numara ",
          "\\b(?:[Nn]o|NO)\\b(?=\\s*\\d)", "numara",
          "№", "numara");

  /** A label printed (or read) without a space after a number: "12345EXP 03/27", "12.2027LOT 45". */
  private static final Pattern GLUED_LABEL =
      re("(?<=\\d)(?=S\\.?K\\.?T|S\\.?T\\.?T|T\\.?E\\.?T\\.?T|EXP|ÜRT|LOT)");
  /** ... and a number right behind one: SKT12.2027. */
  private static final Pattern LABEL_THEN_DIGIT =
      re("\\b(son kullanma(?: tarihi)?|(?:son|tavsiye edilen) tüketim tarihi|üretim(?: tarihi)?)(?=\\d)");

  /** Fixed abbreviations (case sensitive where the lower case is an ordinary word). */
  private static final Spoken[] ABBREVIATIONS =
      table(
          "\\bT\\.\\s?C\\.", "Türkiye Cumhuriyeti",
          "\\bLtd\\.\\s?Şti\\.?", "limitet şirketi",
          "\\bA\\.\\s?Ş\\.", "a şe",
          "\\bvb\\.", "ve benzeri",
          "\\bvs\\.", "vesaire",
          "\\börn\\.", "örneğin",
          "\\bbkz\\.", "bakınız",
          "\\bDr\\.", "doktor",
          "\\bDoç\\.", "doçent",
          "\\bProf\\.", "profesör",
          "\\bAv\\.", "avukat",
          "\\bEcz\\.", "eczacı",
          "(?<=nci )[Cc]ad\\.|(?<=ncı )[Cc]ad\\.|(?<=ncu )[Cc]ad\\.|(?<=ncü )[Cc]ad\\.", "cadde",
          "\\bCad\\.", "caddesi",
          "\\b(?:Sok|Sk)\\.", "sokak",
          "(?<=nci )[Mm]ah\\.|(?<=ncı )[Mm]ah\\.|(?<=ncu )[Mm]ah\\.|(?<=ncü )[Mm]ah\\.", "mahalle",
          "\\bMah\\.", "mahallesi",
          "\\bApt\\.", "apartmanı",
          "\\bBlv\\.", "bulvarı",
          "\\bTel\\s?[.:]", "telefon:",
          "\\bTel\\b", "telefon",
          "\\bKDV\\b", "ka de ve",
          "\\bIBAN\\b", "iban",
          "\\bQR\\b", "kü ar",
          "\\bWi-?Fi\\b", "vay fay",
          "\\bpH\\b", "pe ha",
          "\\b(?:COVID|Covid|covid)\\b", "kovid",
          "\\bTL\\b", "lira");

  private static final Pattern WORD_AHEAD = re("\\.?\\w");

  /** The words of an abbreviation, apart from what is printed right behind its dot: Dr.Ayşe. */
  private static String longForm(Matcher m, String s, String spoken) {
    boolean glued = ".:".indexOf(s.charAt(m.end() - 1)) >= 0 && starts(WORD_AHEAD, after(m, s));
    return glued ? spoken + " " : spoken;
  }

  private static final Map<String, String> UNITS = new LinkedHashMap<>();

  static {
    String[] u = {
      "mg", "miligram", "mcg", "mikrogram", "µg", "mikrogram", "μg", "mikrogram", "ng", "nanogram",
      "g", "gram", "gr", "gram", "kg", "kilogram", "ml", "mililitre", "mL", "mililitre", "cl",
      "santilitre", "dl", "desilitre", "dL", "desilitre", "lt", "litre", "L", "litre", "cc",
      "santimetreküp", "cm", "santimetre", "mm", "milimetre", "m", "metre", "km", "kilometre",
      "m²", "metrekare", "m2", "metrekare", "m³", "metreküp", "m3", "metreküp", "cm²",
      "santimetrekare", "cm2", "santimetrekare", "cm³", "santimetreküp", "cm3", "santimetreküp",
      "IU", "ünite", "iu", "ünite", "IE", "ünite", "mmol", "milimol", "kcal", "kilokalori", "kJ",
      "kilojul", "mAh", "miliamper saat", "V", "volt", "W", "vat", "kWh", "kilovat saat", "Hz",
      "hertz", "kHz", "kilohertz", "GB", "gigabayt", "MB", "megabayt", "dB", "desibel", "sn",
      "saniye", "dk", "dakika", "sa", "saat", "mmHg", "milimetre cıva", "bpm", "atım", "tb",
      "tablet",
      // Labels are often printed in capitals.
      "MG", "miligram", "MCG", "mikrogram", "ML", "mililitre", "KG", "kilogram", "GR", "gram",
      "LT", "litre", "CM", "santimetre", "MM", "milimetre", "KM", "kilometre", "CC",
      "santimetreküp", "KCAL", "kilokalori", "G", "gram", "Kg", "kilogram", "Gr", "gram", "Ml",
      "mililitre", "Lt", "litre", "Km", "kilometre", "Cm", "santimetre",
    };
    for (int i = 0; i < u.length; i += 2) UNITS.put(u[i], u[i + 1]);
  }

  private static final String UNIT_RE = longestFirst(UNITS.keySet());

  /** After a slash also whole words: "10 mg/gün", "45,90 TL/kg". */
  private static final Map<String, String> PER = new LinkedHashMap<>();

  static {
    for (String w :
        new String[] {
          "gün", "saat", "h", "hafta", "ay", "yıl", "doz", "tablet", "adet", "kişi", "dakika"
        }) PER.put(w, w.equals("h") ? "saat" : w);
  }

  private static final String PER_RE = longestFirst(PER.keySet());

  private static Set<String> setOf(String... words) {
    return new HashSet<>(Arrays.asList(words));
  }

  private static final Set<String> DOSE =
      setOf(
          "miligram", "mikrogram", "nanogram", "gram", "mililitre", "santimetreküp", "milimol",
          "desilitre");
  /** Printed with three decimals by scales and pumps. */
  private static final Set<String> SCALE = setOf("kilogram", "litre", "santilitre", "yüzde");
  /** Never negative: "-500 mg" is a list dash. */
  private static final Set<String> MATTER = setOf("ünite", "tablet");

  static {
    MATTER.addAll(DOSE);
    MATTER.addAll(SCALE);
  }

  /** The same units written out: "1.250 miligram" is as ambiguous as "1.250 mg". */
  private static final Map<String, String> NAMED = new LinkedHashMap<>();

  private static final String NAMED_RE;

  static {
    for (String name :
        new String[] {
          "miligram", "mikrogram", "nanogram", "kilogram", "gram", "kilo", "mililitre",
          "santilitre", "desilitre", "litre", "santimetreküp", "milimol"
        }) {
      String unit = name.equals("kilo") ? "kilogram" : name;
      NAMED.put(name, unit);
      NAMED.put(name.substring(0, 1).toUpperCase(Locale.ROOT) + name.substring(1), unit);
      NAMED.put(name.replace('i', 'İ').toUpperCase(Locale.ROOT), unit);
      NAMED.put(name.toUpperCase(Locale.ROOT), unit);
    }
    List<String> forms = new ArrayList<>(NAMED.keySet());
    Collections.sort(forms, (x, y) -> Integer.compare(y.length(), x.length()));
    for (int i = 0; i < forms.size(); i++) {
      String form = forms.get(i);
      boolean kilo = form.length() == 4 && "kK".indexOf(form.charAt(0)) >= 0;
      if (kilo) forms.set(i, form + "(?![mkjhvbwMKJHVBW])"); // not "kilometre"
    }
    NAMED_RE = String.join("|", forms);
  }

  private static final List<Set<String>> KINDS =
      Arrays.asList(
          setOf("miligram", "mikrogram", "nanogram", "gram", "kilogram", "ünite"),
          setOf("kilokalori", "kilojul"));

  private static final Map<String, String> CURRENCY = new LinkedHashMap<>();
  private static final Map<String, String> SUBUNIT = new HashMap<>();

  static {
    String[] c = {
      "TL", "lira", "₺", "lira", "TRY", "lira", "lira", "lira", "Lira", "lira", "LİRA", "lira",
      "€", "avro", "EUR", "avro", "euro", "avro", "Euro", "avro", "avro", "avro", "$", "dolar",
      "USD", "dolar", "dolar", "dolar", "Dolar", "dolar", "£", "sterlin", "GBP", "sterlin",
      "sterlin", "sterlin"
    };
    for (int i = 0; i < c.length; i += 2) CURRENCY.put(c[i], c[i + 1]);
    SUBUNIT.put("lira", "kuruş");
    SUBUNIT.put("avro", "sent");
    SUBUNIT.put("dolar", "sent");
    SUBUNIT.put("sterlin", "peni");
  }

  private static final String CURRENCY_RE = longestFirst(CURRENCY.keySet());

  /** Any printed number: 1250, 1.250, 12,50, 1.250,90; {@link Printed} says what it is. */
  private static final String NUM = "\\d+(?:[.,]\\d+)*";
  /** ... from its first digit on, never the tail of a longer one. */
  private static final String FREE = "(?<![\\d])(?<!\\d[.,])";

  private static final String AMOUNT_AHEAD =
      "(?=\\s?(?:(?:" + UNIT_RE + "|" + CURRENCY_RE + "|%)(?!\\w)|(?:" + NAMED_RE + ")))";
  private static final Pattern AMOUNT_NEXT = re(AMOUNT_AHEAD);

  // ---------------------------------------------------------------------------- printed numbers

  /** What a printed number is. */
  private static final class Printed {
    /**
     * "int", "dec", "group" (1.250: thousands, or a decimal written with a dot) or "odd" (1.2.3).
     */
    final String kind;

    final String whole;
    final String fraction;

    private Printed(String kind, String whole, String fraction) {
      this.kind = kind;
      this.whole = whole;
      this.fraction = fraction;
    }

    boolean is(String wanted) {
      return kind.equals(wanted);
    }

    static Printed parse(String token) {
      StringBuilder marks = new StringBuilder();
      for (int i = 0; i < token.length(); i++)
        if (".,".indexOf(token.charAt(i)) >= 0) marks.append(token.charAt(i));
      if (marks.length() == 0) return new Printed("int", token, null);
      String[] groups = token.split("[.,]", -1);
      String first = groups[0], tail = groups[groups.length - 1];
      boolean headOk = first.length() >= 1 && first.length() <= 3 && first.charAt(0) != '0';
      int last = marks.length() - 1;
      if (last == 0) {
        if (marks.charAt(0) == '.' && headOk && tail.length() == 3)
          return new Printed("group", first + tail, null);
        return new Printed("dec", first, tail);
      }
      boolean thousands = headOk;
      for (int i = 1; i < groups.length - 1; i++) thousands &= groups[i].length() == 3;
      for (int i = 1; i < last; i++) thousands &= marks.charAt(i) == marks.charAt(0);
      String head = String.join("", Arrays.asList(groups).subList(0, groups.length - 1));
      if (thousands && marks.charAt(last) != marks.charAt(last - 1)) // 1.250,90 / 1,250.90
        return new Printed("dec", head, tail);
      if (thousands && tail.length() == 3) // 1.000.000 / 1,000,000
        return new Printed("int", head + tail, null);
      if (thousands && tail.length() == 2) // 1.250.90
        return new Printed("dec", head, tail);
      return new Printed("odd", token, null);
    }
  }

  /** Separator by separator: "1.250" -> "bir nokta iki yüz elli". */
  private static String asPrinted(String token) {
    StringBuilder out = new StringBuilder();
    int start = 0;
    for (int i = 0; i <= token.length(); i++) {
      if (i < token.length() && ".,".indexOf(token.charAt(i)) < 0) continue;
      out.append(intWithZeros(token.substring(start, i)));
      if (i < token.length()) out.append(' ').append(mark(token.charAt(i))).append(' ');
      start = i + 1;
    }
    return out.toString();
  }

  private static String mark(char c) {
    return c == '.' ? "nokta" : "virgül";
  }

  /** How an ambiguous group was printed: "1.250" of mg -> ", yazılışı bir nokta iki yüz elli". */
  private static String note(String token, String unit) {
    Printed n = Printed.parse(token);
    if (n.is("group") && (SCALE.contains(unit) || (DOSE.contains(unit) && !n.whole.endsWith("00"))))
      return ", yazılışı " + asPrinted(token);
    return "";
  }

  private static final Pattern UNIT_NEXT = re("\\s?(?:(" + UNIT_RE + ")(?!\\w)|(" + NAMED_RE + "))");

  /** The unit word that starts this text (" mg tablet" -> "miligram"), or "". */
  private static String unitAhead(String text) {
    Matcher m = UNIT_NEXT.matcher(text);
    if (!m.lookingAt()) return "";
    return m.group(1) != null ? UNITS.get(m.group(1)) : NAMED.get(m.group(2));
  }

  /**
   * An amount whose unit is said later ("1.250-2 mg", "1.250/125 mg"): its note cannot wait for the
   * unit.
   */
  private static String earlier(String token, String unit) {
    String note = note(token, unit);
    return measured(token, "") + (note.isEmpty() ? "" : note + ",");
  }

  /** A number without a unit: its decimal mark is said as printed. */
  private static String number(String token) {
    return number(token, "", false);
  }

  /** An amount and its unit word ("" = none): its decimal mark is said "virgül", even a dot. */
  private static String measured(String token, String unit) {
    return number(token, unit, true);
  }

  private static String number(String token, String unit, boolean measured) {
    Printed n = Printed.parse(token);
    String tail = unit.isEmpty() ? "" : " " + unit;
    if (n.is("odd")) return asPrinted(token) + tail;
    String words = intWithZeros(n.whole);
    if (!n.is("dec")) return words + tail;
    boolean dot = token.indexOf('.') >= 0 && token.indexOf(',') < 0 && !measured;
    return words + " " + (dot ? "nokta" : "virgül") + " " + intWithZeros(n.fraction) + tail;
  }

  private static final Pattern GOES_ON = re("\\s*[^\\s.,;:!?)\\]]");

  /** A note ("..., yazılışı bir nokta iki yüz elli") ends with a comma when the sentence goes on. */
  private static String pause(Matcher m, String s, String words) {
    return words.contains(", yazılışı ") && starts(GOES_ON, after(m, s)) ? words + "," : words;
  }

  private static String money(String token, String currency) {
    String name = CURRENCY.get(currency);
    Printed n = Printed.parse(token);
    String frac = n.fraction;
    if (n.is("odd") || (frac != null && frac.length() > 2)) // 42,505 TL (fuel): not 42 lira 50 kuruş
      return measured(token, name);
    String words = intWithZeros(n.whole) + " " + name;
    if (frac != null && Integer.parseInt(frac) != 0) {
      int hundredths = Integer.parseInt((frac + "0").substring(0, 2)); // 12,5 TL -> 50 kuruş
      String sub = numberWords(hundredths) + " " + SUBUNIT.get(name);
      return new BigInteger(n.whole).signum() == 0 ? sub : words + " " + sub;
    }
    return words;
  }

  // ---------------------------------------------------------------------------- dates

  /** Null when the parts are not a real date. */
  private static String dateWords(String day, int month, String year) {
    if (month < 1 || month > 12) return null;
    int y = Integer.parseInt(year);
    if (year.length() == 2) y += 2000;
    List<String> parts = new ArrayList<>(3);
    if (day != null) {
      int d = Integer.parseInt(day);
      if (d < 1 || d > 31) return null;
      parts.add(numberWords(d));
    }
    parts.add(MONTHS[month - 1]);
    parts.add(numberWords(y));
    return String.join(" ", parts);
  }

  private static final Pattern EXPIRY_CTX =
      re(
          "(?:" + anyCase("son kullanma|tüketim|SKT|S\\.K\\.T|EXP|TETT|tarih\\w*") + ")\\W{0,12}$");
  private static final String YEAR = "20\\d{2}|19\\d{2}";
  private static final String MONTH = "0?[1-9]|1[0-2]";
  private static final String MONTH2 = "0[1-9]|1[0-2]";
  /** Month names of imported boxes ("EXP JUN 2027") and Turkish short forms, only before a year. */
  private static final Map<String, Integer> MONTH_NAMES = new LinkedHashMap<>();

  static {
    String[] names = {
      "JAN OCA", "FEB ŞUB", "MAR", "APR NİS", "MAY", "JUN HAZ", "JUL TEM", "AUG AĞU", "SEP EYL",
      "OCT EKİ", "NOV KAS", "DEC ARA"
    };
    for (int i = 0; i < names.length; i++)
      for (String name : names[i].split(" ")) MONTH_NAMES.put(name, i + 1);
  }

  private static final Pattern DIGIT_THEN_SPACE = re("\\d\\s+$");
  private static final Pattern NUMBER_NEXT = re("\\s+[+(]?\\d");

  /** Commas to the numbers beside it: "... yirmi yedi, beş yüz miligram", never "yirmi yedi beş yüz". */
  private static String apart(Matcher m, String s, String words) {
    if (words == null) return null;
    String left = before(m, s, 8);
    boolean letter = !left.isEmpty() && Character.isLetter(left.charAt(left.length() - 1));
    String lead = has(DIGIT_THEN_SPACE, left) ? ", " : letter ? " " : ""; // TARİH12.2027
    return lead + words + (starts(NUMBER_NEXT, after(m, s)) ? "," : "");
  }

  private static boolean expiryBefore(Matcher m, String s) {
    return has(EXPIRY_CTX, before(m, s, 30));
  }

  private static final Pattern LOT_NEXT = re("\\s[LG]\\s?\\d");

  /**
   * A unit follows a month and a year: "5/2000 mg" are two drugs. Not after an expiry label, and not
   * when the "unit" is the L of a lot number ("SKT 2028/03 L 12").
   */
  private static boolean isAmount(Matcher m, String s) {
    String rest = after(m, s);
    return starts(AMOUNT_NEXT, rest) && !starts(LOT_NEXT, rest) && !expiryBefore(m, s);
  }

  private static String fullDate(Matcher m, String s, int day, int month, int year) {
    String words = dateWords(m.group(day), Integer.parseInt(m.group(month)), m.group(year));
    return orElse(apart(m, s, words), m.group());
  }

  private static String monthYear(Matcher m, String s, int month, int year) {
    if (isAmount(m, s)) return m.group();
    String words = dateWords(null, Integer.parseInt(m.group(month)), m.group(year));
    return orElse(apart(m, s, words), m.group());
  }

  /** "Randevu tarihi: 10.12" is a day, not October 2012: a two-digit year of a label is near today's. */
  private static String afterLabel(Matcher m, String s) {
    String year = m.group(2);
    boolean near = year.length() == 4 || (year.compareTo("15") >= 0 && year.compareTo("49") <= 0);
    return near && expiryBefore(m, s) ? monthYear(m, s, 1, 2) : m.group();
  }

  private static final String A_DATE =
      "(?:\\d{1,2}[./]\\d{1,2}[./](?:" + YEAR + ")|(?:" + MONTH + ")[./](?:" + YEAR + ")|(?:" + YEAR
          + ")[./](?:" + MONTH2 + "))";
  private static final Pattern TWO_DATES =
      re("(?<![\\d.,/-])(" + A_DATE + ")\\s?([/-])\\s?(?=" + A_DATE + "(?![\\d./-]))");
  private static final Pattern YMD =
      re("(?<![\\d.,/-])(" + YEAR + ")([./-])(\\d{1,2})\\2(\\d{1,2})\\b(?![./]\\d)");
  private static final Pattern DMY =
      re("(?<![\\d.,/])(\\d{1,2})([./])(\\d{1,2})\\2(\\d{4}|\\d{2})\\b(?![./]\\d)");
  private static final Pattern DMY_DASH =
      re("(?<![\\d.,/-])(\\d{1,2})(-)(\\d{1,2})-(\\d{4}|\\d{2})\\b(?![./-]\\d)");
  private static final Pattern DMY_SPACED =
      re("(?<![\\d.,/-])(\\d{1,2})\\s?([./-])\\s?(\\d{1,2})\\s?\\2\\s?(" + YEAR + ")\\b(?![./-]\\d)");
  private static final Pattern MONTH_YEAR =
      re("(?<![\\d.,/%-])(" + MONTH + ")[./](" + YEAR + ")\\b(?![./]\\d)");
  private static final Pattern MONTH_DASH_YEAR =
      re("(?<![\\d.,/-])(" + MONTH2 + ")-(" + YEAR + ")\\b(?![./-]\\d)");
  private static final Pattern YEAR_MONTH =
      re("(?<![\\d.,/-])(" + YEAR + ")[./-](" + MONTH2 + ")\\b(?![./-]?\\d)");
  private static final Pattern NAMED_MONTH =
      re(
          "(?<![\\w.,])(?:(\\d{1,2})[\\s./-]{0,2})?(" + String.join("|", MONTH_NAMES.keySet())
              + ")[\\s./-]{0,2}(" + YEAR + ")\\b");
  private static final Pattern DMY_SPACES =
      re("(?<![\\d.,/-])(\\d{1,2})\\s(" + MONTH2 + ")\\s(" + YEAR + ")\\b(?![.,/-]\\d)");
  private static final Pattern LABEL_MONTH_YEAR =
      re("(?<![\\d.,/-])(" + MONTH2 + ")\\s?[./-]?\\s?(" + YEAR + ")\\b(?![.,/-]\\d)");
  private static final Pattern LABEL_SHORT_YEAR =
      re(
          "(?<![\\d.,/-])(" + MONTH + ")[./-](\\d{2})\\b(?![.,/-]\\d)"
              + "(?!\\s?(?:gün|ay|hafta|yıl)\\b)");

  private static String subDates(String t) {
    // Two dates on one line: 03.2025/03.2028 (made / best before), 01.03.2027-15.03.2027.
    t = sub(TWO_DATES, t, (m, s) -> m.group(1) + (m.group(2).equals("/") ? ", " : " ile "));
    // 2027-03-15, 2027.03.15, 2027/03/15
    t = sub(YMD, t, (m, s) -> fullDate(m, s, 4, 3, 1));
    // 15.03.2027, 15/03/2027, 15-03-2027, 15.03.27 (and both ends of 01.03.2027-15.03.2027)
    t = sub(DMY, t, (m, s) -> fullDate(m, s, 1, 3, 4));
    t = sub(DMY_DASH, t, (m, s) -> fullDate(m, s, 1, 3, 4));
    // 15 / 03 / 2028, 15. 03. 2028: the reader puts spaces around the marks.
    t = sub(DMY_SPACED, t, (m, s) -> fullDate(m, s, 1, 3, 4));
    // 12.2027, 03/2027, 03-2028: the usual expiry format, unless a unit follows (isAmount). A dash
    // also makes a range, so there the month has two digits.
    t = sub(MONTH_YEAR, t, (m, s) -> monthYear(m, s, 1, 2));
    t = sub(MONTH_DASH_YEAR, t, (m, s) -> monthYear(m, s, 1, 2));
    // 2028/03, 2028-03, 2028.03 (not "2028.03 TL")
    t = sub(YEAR_MONTH, t, (m, s) -> monthYear(m, s, 2, 1));
    // JUN 2027, MAR-2028, EKİ.2027, 15 MAR 2028, 15MAR2028
    t =
        sub(
            NAMED_MONTH,
            t,
            (m, s) -> {
              String words = dateWords(m.group(1), MONTH_NAMES.get(m.group(2)), m.group(3));
              return orElse(apart(m, s, words), m.group());
            });
    // Only right after an expiry word: 15 03 2028, 03/27, 03-27 (month / two-digit year), 03 2028,
    // 03 / 2028, 032028.
    t = sub(DMY_SPACES, t, (m, s) -> expiryBefore(m, s) ? fullDate(m, s, 1, 2, 3) : m.group());
    t = sub(LABEL_MONTH_YEAR, t, TrSpeechNormalizer::afterLabel);
    return sub(LABEL_SHORT_YEAR, t, TrSpeechNormalizer::afterLabel);
  }

  // ---------------------------------------------------------------------------- times and phones

  private static String timeWords(String h, String mm, String ss) {
    String words = numberWords(Integer.parseInt(h));
    int minute = Integer.parseInt(mm), second = ss == null ? 0 : Integer.parseInt(ss);
    if (minute != 0) words += (minute < 10 ? " sıfır " : " ") + numberWords(minute);
    if (second != 0) words += " " + numberWords(second) + " saniye";
    return words;
  }

  private static final Pattern DILUTION =
      re("(?<![\\d:.,])1:(\\d{1,3}(?:\\.\\d{3})+|\\d{3,6})(?![\\d:]|[.,]\\d)");
  private static final String CLOCK = "(?:[01]?\\d|2[0-4]):[0-5]\\d";
  private static final Pattern CLOCK_RANGE =
      re("(?<![\\d:])(" + CLOCK + ")\\s?-\\s?(" + CLOCK + ")(?![\\d:])");
  private static final Pattern HOURS_WITH_DOTS =
      re(
          "(?<![\\d.,:/%₺€$£-])(\\b(?:[Ss]aat|SAAT):?\\s+)?([01]?\\d|2[0-4])\\.([0-5]\\d)\\s?-\\s?"
              + "([01]?\\d|2[0-4])\\.([0-5]\\d)\\b(?![.,/-]?\\d)(?!" + AMOUNT_AHEAD
              + "|\\s?(?:°|derece))");
  private static final Pattern CLOCK_TIME =
      re("(?<![\\d:.,])([01]?\\d|2[0-4]):([0-5]\\d)(?::([0-5]\\d))?(?![\\d:])");
  private static final Pattern CLOCK_DOT =
      re(
          "(\\b(?:[Ss]aat|SAAT):?\\s+)([01]?\\d|2[0-3])\\.([0-5]\\d)\\b(?![.,]\\d)(?!" + AMOUNT_AHEAD
              + ")");
  private static final Set<String> QUARTERS = setOf("00", "15", "30", "45");

  /** 09.00-18.00: opening hours, when "saat" or whole quarters say so. */
  private static String openingHours(Matcher m, String s) {
    boolean said = m.group(1) != null;
    if (!said && !(QUARTERS.contains(m.group(3)) && QUARTERS.contains(m.group(5)))) return m.group();
    return (said ? m.group(1) : "") + timeWords(m.group(2), m.group(3), null) + " ile "
        + timeWords(m.group(4), m.group(5), null);
  }

  private static String subTimes(String t) {
    // A dilution, not a time: 1:1000, 1:10.000 (adrenaline).
    t = sub(DILUTION, t, (m, s) -> "bir bölü " + numberWords(m.group(1).replace(".", "")));
    t = sub(CLOCK_RANGE, t, (m, s) -> m.group(1) + " ile " + m.group(2)); // 08:00-17:00
    t = sub(HOURS_WITH_DOTS, t, TrSpeechNormalizer::openingHours);
    // 23:50, 09:05, 14:30:15; a dot only after "saat" ("saat 14.30", not "24 saat 12.50 TL").
    t =
        sub(
            CLOCK_TIME,
            t,
            (m, s) -> apart(m, s, timeWords(m.group(1), m.group(2), m.group(3))));
    return sub(
        CLOCK_DOT, t, (m, s) -> m.group(1) + timeWords(m.group(2), m.group(3), null));
  }

  /** Groups of digits with a pause between them. */
  private static String groups(String... groups) {
    List<String> out = new ArrayList<>();
    for (String g : groups) out.add(intWithZeros(g));
    return String.join(", ", out);
  }

  private static final Pattern DIGIT_RUN = re("\\d+");
  private static final Pattern AREA_IN_BRACKETS = re("(?<!\\d)0\\s?\\(");

  private static String phone(Matcher m, String s) {
    List<String> digits = new ArrayList<>();
    Matcher run = DIGIT_RUN.matcher(sub(AREA_IN_BRACKETS, m.group(), "(0")); // 0 (312) -> (0312)
    while (run.find()) digits.add(run.group());
    int last = digits.size() - 1;
    if (digits.get(last).length() == 4) { // 0532 123 4567 -> ... 45 67
      String four = digits.remove(last);
      digits.add(four.substring(0, 2));
      digits.add(four.substring(2));
    }
    String lead = strip(m.group()).startsWith("+") ? "artı " : "";
    return apart(m, s, lead + groups(digits.toArray(new String[0])));
  }

  private static final String SEP = "[\\s.-]";
  private static final Pattern PHONE =
      re(
          "(?<![\\w.,])(?:\\+\\d{1,3}[\\s-]?)?(?:0\\s?(?=\\())?\\(?0?\\d{3}\\)?" + SEP + "\\d{3}"
              + SEP + "\\d{2}" + SEP + "\\d{2}\\b");
  private static final Pattern PHONE_FOUR =
      re(
          "(?<![\\w.,])(?:\\+\\d{1,3}[\\s-]?\\(?[2-58]|\\(?0[2-58]|\\([2-58]|5)\\d{2}\\)?" + SEP
              + "\\d{3}" + SEP + "\\d{4}\\b");
  private static final Pattern PHONE_SOLID =
      re("(?<![\\w.,])(\\+90\\s?)?(0?[2-58]\\d{2})(\\d{3})(\\d{2})(\\d{2})\\b");
  private static final Pattern SERVICE_1_3 = re("(?<![\\w.,])(444)[\\s-](\\d)[\\s-](\\d{3})\\b");
  private static final Pattern SERVICE_2_2 =
      re("(?<![\\w.,])(444)[\\s-](\\d{2})[\\s-]?(\\d{2})\\b(?!" + AMOUNT_AHEAD + ")");
  private static final Pattern SERVICE_0850 =
      re("(?<![\\w.,])(0[58]\\d{2})[\\s-](\\d{3})[\\s-](\\d)[\\s-](\\d{3})\\b");

  private static String solidPhone(Matcher m, String s) {
    boolean abroad = m.group(1) != null;
    if (!abroad && m.group(2).charAt(0) != '0') return m.group();
    return (abroad ? "artı doksan, " : "") + groups(m.group(2), m.group(3), m.group(4), m.group(5));
  }

  private static String subPhones(String t) {
    // 0532 123 45 67, +90 532 123 45 67, (0212) 555 12 34, 0532-123-4567, 0532.123.45.67
    t = sub(PHONE, t, TrSpeechNormalizer::phone);
    t = sub(PHONE_FOUR, t, TrSpeechNormalizer::phone);
    // 05321234567, +905321234567: the same pauses as when it is printed in groups.
    t = sub(PHONE_SOLID, t, TrSpeechNormalizer::solidPhone);
    // Service numbers: 444 0 333, 444 08 33, 444 1234; 0850 222 0 100.
    t = sub(SERVICE_1_3, t, (m, s) -> groups(m.group(1), m.group(2), m.group(3)));
    t = sub(SERVICE_2_2, t, (m, s) -> groups(m.group(1), m.group(2), m.group(3)));
    return sub(SERVICE_0850, t, (m, s) -> groups(m.group(1), m.group(2), m.group(3), m.group(4)));
  }

  // ---------------------------------------------------------------- ranges, signs and fractions

  private static final Pattern SIGN_BEFORE = re("[%‰₺€$£]\\s?$");
  private static final Pattern AMOUNT_OR_DEGREE_NEXT = re(AMOUNT_AHEAD + "|\\s?(?:°|derece)");

  /**
   * The decimal dot of an amount range's first number as a comma, so that both ends are said alike
   * (0.5-1 mg).
   */
  private static String comma(Matcher m, String s, String token) {
    if (!has(SIGN_BEFORE, before(m, s, 3)) && !starts(AMOUNT_OR_DEGREE_NEXT, after(m, s)))
      return token;
    boolean oneDot = token.indexOf('.') >= 0 && token.indexOf(',') < 0;
    return oneDot && Printed.parse(token).is("dec") && token.indexOf('.') == token.lastIndexOf('.')
        ? token.replace('.', ',')
        : token;
  }

  private static final Pattern CODE_PART = re("0\\d{2,}");

  private static String range(Matcher m, String s) {
    String first = m.group(1), unit = m.group(2), second = m.group(3);
    if (starts(CODE_PART, first) || starts(CODE_PART, second)) // 0312-4441234: a code, not a range
      return first + ", " + second;
    String ahead = unitAhead(after(m, s));
    if (unit.isEmpty() && !note(first, ahead).isEmpty())
      return earlier(first, ahead) + " ile " + second;
    return comma(m, s, first) + (unit.isEmpty() ? "" : " " + unit) + " ile " + second;
  }

  private static final Pattern CODE = re("(?<![\\w.,-])\\d+(?:-\\d+){2,}(?![\\w-])");
  private static final Pattern DEGREE_RANGE =
      re(
          "(?<![\\w.,/-])(-?" + NUM + ")\\s?(°)\\s?[CF]?\\s?-\\s?([+-]?" + NUM + ")(?=\\s?°)");
  private static final Pattern UNIT_RANGE =
      re(
          "(?<![\\w.,/-])(" + NUM + ")\\s?(" + UNIT_RE + "|" + CURRENCY_RE + ")\\s?-\\s?(" + NUM
              + ")(?=\\s?\\2(?!\\w))");
  private static final Pattern RANGE =
      re("(?<![\\w.,/-])(-?" + NUM + ")()\\s?-\\s?(" + NUM + ")(?![\\d-])");
  private static final Pattern PERCENT_RANGE =
      re(FREE + "(" + NUM + " ile " + NUM + ")\\s?([%‰])");
  private static final Pattern BELOW_ZERO =
      re("(?<![\\w.,)])-\\s?(?=\\d+(?:[.,]\\d+)?\\s?(?:°|derece))");
  private static final Pattern MINUS = re("(?<![\\w.,)])-(?=%?\\d)");
  private static final Pattern NUMBER_AND_UNIT = re(NUM + "\\s?(" + UNIT_RE + ")(?!\\w)");
  private static final Pattern LIST_DASH = re("(?<![\\w.,)])-\\s+(?=\\d)");
  private static final Pattern NAME_DASH = re("(?<=[^\\W\\d_])-(?=\\d)");

  private static String sign(Matcher m, String s) {
    Matcher amount = NUMBER_AND_UNIT.matcher(after(m, s));
    return amount.lookingAt() && MATTER.contains(UNITS.get(amount.group(1))) ? ", " : "eksi ";
  }

  private static String subDashes(String t) {
    // A code with three or more parts: 123-456-789.
    t = sub(CODE, t, (m, s) -> m.group().replace("-", ", "));
    // 100-200 mg, 2-8°C, 2°C-8°C, %5-10, 3 - 5 gün: the dash is said "ile", the numbers keep their
    // own rules.
    t = sub(DEGREE_RANGE, t, TrSpeechNormalizer::range);
    t = sub(UNIT_RANGE, t, TrSpeechNormalizer::range);
    t = sub(RANGE, t, TrSpeechNormalizer::range);
    t = sub(PERCENT_RANGE, t, (m, s) -> m.group(2) + m.group(1)); // 5-10% -> %5 ile 10
    // A minus sign touches its number (a degree may stand apart). "- 5 yumurta" and "-500 mg" are
    // list dashes.
    t = sub(BELOW_ZERO, t, "eksi ");
    t = sub(MINUS, t, TrSpeechNormalizer::sign);
    t = sub(LIST_DASH, t, ", ");
    return sub(NAME_DASH, t, " "); // COVID-19, Omega-3, B-12
  }

  private static final Pattern HALF_OF =
      re(
          "\\s?(?:tablet|tb|hap|kapsül|ölçek|kaşık|çay kaşığı|tatlı kaşığı|yemek kaşığı"
              + "|çorba kaşığı|su bardağı|bardak|fincan|doz|ampul|flakon|poşet|paket|kutu|porsiyon"
              + "|ekmek|kilo|litre|saat|" + UNIT_RE + ")(?!\\w)| kere |\\s?-\\s?\\d");
  private static final Pattern NOT_A_FRACTION =
      re(
          "(?:\\b(?:[Nn]o|NO|numara|[Kk]at|[Dd]aire|[Bb]lok|[Kk]apı|[Ss]ayfa|[Bb]ölüm|[Ss]ayı"
              + "|[Kk]arar|[Ee]sas|[Aa]da|[Pp]arsel|[Mm]adde|[Tt]ansiyon)|№)\\W{0,3}$");
  private static final Pattern UNIT_ONLY_NEXT = re("\\s?(?:" + UNIT_RE + ")(?!\\w)");
  private static final Set<String> PARTS = setOf("1/2", "1/3", "2/3", "1/4", "3/4");

  /**
   * Two numbers and a slash: 3/4 -> dörtte üç, 1 1/2 -> bir buçuk, 120/80 -> yüz yirmi bölü seksen.
   *
   * <p>A fraction is said as one only when it can be nothing else: halves, thirds, quarters, and
   * "1/10" without a unit. "5/10 mg" and "2/1000 mg" are two drugs in one tablet; "onda beş
   * miligram" would be a tenth of the dose.
   */
  private static String slash(Matcher m, String s) {
    String whole = m.group(1), a = m.group(2), b = m.group(3);
    String in = s.substring(0, m.start()), rest = after(m, s);
    String lead = whole != null ? strip(whole) + ", " : "";
    if (!Printed.parse(a).is("int") || !Printed.parse(b).is("int") || hasMark(a) || hasMark(b))
      return lead + earlier(a, unitAhead(rest)) + " bölü " + b;
    BigInteger x = new BigInteger(a), y = new BigInteger(b);
    String parts = x + "/" + y;
    if (whole == null && (parts.equals("7/24") || parts.equals("24/7"))) return "yedi yirmi dört";
    if (a.length() == 4 && b.length() == 4) // 2026/2027
      return lead + numberWords(x) + " " + numberWords(y);
    boolean tenth =
        whole == null
            && x.equals(BigInteger.ONE)
            && (y.bitLength() < 31 && isTenth(y.intValue()))
            && !starts(UNIT_ONLY_NEXT, rest);
    if (a.charAt(0) == '0' || b.charAt(0) == '0' || has(NOT_A_FRACTION, in)
        || !(PARTS.contains(parts) || tenth))
      return lead + intWithZeros(a) + " bölü " + b; // b keeps its unit: 875/125 mg
    boolean half = parts.equals("1/2");
    if (whole != null)
      return numberWords(strip(whole)) + " " + (half ? "buçuk" : "tam " + fraction(x, y));
    if (half && (in.endsWith(" kere ") || starts(HALF_OF, rest)))
      return "yarım"; // "ikide bir" also means "every now and then"
    return fraction(x, y);
  }

  private static boolean hasMark(String token) {
    return token.indexOf('.') >= 0 || token.indexOf(',') >= 0;
  }

  private static boolean isTenth(int y) {
    return (y >= 2 && y <= 10) || y == 100 || y == 1000;
  }

  // ---------------------------------------------------------------------------- units and money

  private static final Pattern DENOMINATOR =
      re("/\\s?(" + NUM + ")?\\s?(" + UNIT_RE + "|" + PER_RE + ")(?!\\w)");

  /** The written denominators after an amount: "/5 ml", "/kg/gün" -> " bölü kilogram bölü gün". */
  private static String per(String text) {
    StringBuilder out = new StringBuilder();
    Matcher m = DENOMINATOR.matcher(text);
    while (m.find()) {
      String name = orElse(UNITS.get(m.group(2)), PER.get(m.group(2)));
      out.append(" bölü ").append(m.group(1) == null ? name : measured(m.group(1), name));
    }
    return out.toString();
  }

  /** Taken along so that a note comes after it: 1.250 mg'lık. */
  private static final String SUFFIX = "(?:'([" + TR_LOWER + "]+))?";

  private static final String PER_CHAIN =
      "((?:\\s?/\\s?(?:" + NUM + ")?\\s?(?:" + UNIT_RE + "|" + PER_RE + ")(?!\\w))*)";
  private static final Pattern SECOND_AMOUNT =
      re("\\s?/\\s?(" + NUM + ")\\s?(" + UNIT_RE + ")(?!\\w)");

  private static String quoted(String suffix) {
    return suffix == null ? "" : "'" + suffix;
  }

  private static String unit(Matcher m, String s) {
    String unit = UNITS.get(m.group(2)), chain = m.group(3), suffix = quoted(m.group(4));
    String words = measured(m.group(1), unit), note = note(m.group(1), unit);
    Matcher same = SECOND_AMOUNT.matcher(chain);
    if (same.lookingAt()) {
      // Two amounts side by side (875 mg/125 mg, 245 kcal / 1025 kJ), not one per the other.
      String second = UNITS.get(same.group(2));
      for (Set<String> kind : KINDS) {
        if (kind.contains(unit) && kind.contains(second))
          return pause(
              m,
              s,
              words + note + ", " + measured(same.group(1), second) + per(chain.substring(same.end()))
                  + suffix + note(same.group(1), second));
      }
    }
    return pause(m, s, words + per(chain) + suffix + note);
  }

  /** The unit written out, with its suffix: 1.250 miligramlık -> bin iki yüz elli miligramlık, ... */
  private static String namedUnit(Matcher m, String s) {
    String token = m.group(1), name = m.group(2);
    return pause(
        m, s, measured(token, "") + " " + name + m.group(3) + note(token, NAMED.get(name)));
  }

  private static String currency(Matcher m, String s) {
    if (m.group(1) != null) return money(m.group(2), m.group(1)) + per(m.group(3));
    return money(m.group(4), m.group(5)) + per(m.group(6));
  }

  private static String percent(Matcher m, String s) {
    String name = m.group().indexOf('‰') >= 0 ? "binde" : "yüzde";
    String token = orElse(m.group(1), m.group(2));
    return pause(
        m, s, name + " " + measured(token, "") + quoted(m.group(3)) + note(token, name));
  }

  /**
   * A suffix written for the short form, on the spoken word: TL'ye -> liraya, 500 mg'lık ->
   * miligramlık, 4'e -> dörde.
   */
  private static String attach(String stem, String suffix) {
    if (NUMBER_WORDS.contains(stem)) return soften(stem, suffix);
    char last = 'e';
    for (int i = 0; i < stem.length(); i++) if (isVowel(stem.charAt(i))) last = stem.charAt(i);
    if (!isVowel(stem.charAt(stem.length() - 1))
        && suffix.length() > 1
        && "ysn".indexOf(suffix.charAt(0)) >= 0
        && isVowel(suffix.charAt(1))) suffix = suffix.substring(1); // kuruş'ye -> kuruşa
    StringBuilder out = new StringBuilder(stem);
    for (int i = 0; i < suffix.length(); i++) {
      char ch = suffix.charAt(i);
      if (isVowel(ch) && !(i > 0 && suffix.substring(i - 1).equals("ki"))) { // -ki never changes
        if (ch == 'a' || ch == 'e') ch = "aıou".indexOf(last) >= 0 ? 'a' : 'e';
        else if ("ıiuü".indexOf(ch) >= 0) ch = "ııiiuuüü".charAt("aıeiouöü".indexOf(last));
        last = ch;
      }
      out.append(ch);
    }
    return out.toString();
  }

  // ---------------------------------------------------------------------------- links and letters

  private static final String TLD = "com|net|org|gov|edu|io|tr";
  private static final String TLD_END = "(?![^\\W\\d_]|-(?!\\d))";
  private static final Pattern URL_PREFIX =
      re("^(?:" + anyCase("https?") + "://)?(?:" + anyCase("www") + "\\.)?");
  private static final Map<String, String> TLD_SPOKEN = new HashMap<>();

  static {
    String[] t = {
      "com", "kom", "tr", "te re", "net", "net", "org", "org", "gov", "gov", "edu", "edu", "io",
      "ay o"
    };
    for (int i = 0; i < t.length; i += 2) TLD_SPOKEN.put(t[i], t[i + 1]);
  }

  private static String url(String whole) {
    String host = sub(URL_PREFIX, whole, "");
    int slash = host.indexOf('/');
    if (slash >= 0) host = host.substring(0, slash);
    List<String> parts = new ArrayList<>();
    for (String p : host.split("\\.", -1))
      if (!p.isEmpty()) parts.add(orElse(TLD_SPOKEN.get(p.toLowerCase(Locale.ROOT)), p));
    return String.join(" nokta ", parts);
  }

  /**
   * Acronyms that contain a vowel but are still spelled (consonant-only ones are spelled anyway).
   * LED is a word ("led").
   */
  private static final Set<String> SPELLED =
      setOf(
          "USB", "ATM", "AVM", "ABD", "AB", "OCR", "UV", "UVA", "UVB", "İETT", "İTS", "ÖTV", "EFT",
          "EKG", "İBB", "ÖSYM", "EPDK", "SOS");
  private static final Pattern CAPITALS_BEFORE = re("[" + TR_UPPER + "]{3,}\\s+$");

  private static String acronym(Matcher m, String s) {
    String word = m.group(1);
    String suffix = m.group(2) == null ? "" : m.group(2).substring(1);
    if (word.equals("SOS") && has(CAPITALS_BEFORE, s.substring(0, m.start())))
      return m.group(); // ACI SOS on a label is sauce
    if (word.equals("SMS")) return "es em es" + suffix;
    if (word.equals("SOS")) return "es o es" + suffix;
    boolean hasVowel = false;
    for (int i = 0; i < word.length(); i++) hasVowel |= isVowel(word.charAt(i));
    if (hasVowel && !SPELLED.contains(word))
      return m.group(); // ELLİ, KAPI: a word in capitals, not an acronym
    // K is said "ka" in acronyms (and written so: SGK'ya), although the alphabet calls it "ke".
    List<String> names = new ArrayList<>();
    for (char ch : word.toCharArray()) names.add(ch == 'K' ? "ka" : LETTERS.get(ch));
    return String.join(" ", names) + suffix;
  }

  /**
   * Words whose I is a dotted i, as printed by labels without Turkish letters (the neighbouring
   * vowels do not show it).
   */
  private static final Set<String> DOTTED =
      setOf(
          "VITAMIN", "VITAMINI", "ASPIRIN", "ILAÇ", "ILAC", "ILACI", "DIKKAT", "TARIH", "TARIHI",
          "FIYAT", "FIYATI", "LIRA", "LIRASI", "BILGI", "PIL", "PILI", "KIMLIK", "CIHAZ", "NISAN",
          "MILIGRAM", "TICARET", "KLINIK", "INSAN", "SICIL", "SIRKET", "IZIN", "TIP", "MINI",
          "PIRINÇ", "INDIRIM", "INDIRIMLI", "TRAFIK", "PLASTIK");

  /**
   * Lower case of a word in capitals. dotted: the text has İ somewhere, so its I is a real ı.
   * Without it ("DERI", "ADRESI") an I after a front vowel is an i; after a back vowel (KAPI,
   * EKRANI) it stays ı.
   */
  private static String labelLower(String word, boolean dotted) {
    if (dotted || word.indexOf('I') < 0) return trLower(word);
    if (DOTTED.contains(word)) return word.replace('I', 'i').toLowerCase(Locale.ROOT);
    char previous = 'A'; // an I in front of every other vowel looks at the first of them
    for (int i = word.length() - 1; i >= 0; i--)
      if (isVowel(word.charAt(i)) && word.charAt(i) != 'I') previous = word.charAt(i);
    StringBuilder out = new StringBuilder();
    for (char ch : word.toCharArray()) {
      if (ch == 'I') ch = "EİÖÜ".indexOf(previous) >= 0 ? 'i' : 'ı';
      else if (isVowel(ch)) previous = ch;
      out.append(ch);
    }
    return out.toString().toLowerCase(Locale.ROOT);
  }

  // ---------------------------------------------------------------------------- ordinals, fractions

  private static final Map<String, String> ORDINAL = new HashMap<>();

  static {
    String[] o = {
      "bir", "birinci", "iki", "ikinci", "üç", "üçüncü", "dört", "dördüncü", "beş", "beşinci",
      "altı", "altıncı", "yedi", "yedinci", "sekiz", "sekizinci", "dokuz", "dokuzuncu", "on",
      "onuncu", "yirmi", "yirminci", "otuz", "otuzuncu", "kırk", "kırkıncı", "elli", "ellinci",
      "altmış", "altmışıncı", "yetmiş", "yetmişinci", "seksen", "sekseninci", "doksan",
      "doksanıncı", "yüz", "yüzüncü", "bin", "bininci", "milyon", "milyonuncu", "milyar",
      "milyarıncı"
    };
    for (int i = 0; i < o.length; i += 2) ORDINAL.put(o[i], o[i + 1]);
  }

  private static String lastWord(String words) {
    return words.substring(words.lastIndexOf(' ') + 1);
  }

  private static String ordinal(String digits) {
    String words = numberWords(digits);
    String last = lastWord(words);
    return words.substring(0, words.length() - last.length()) + orElse(ORDINAL.get(last), last);
  }

  /** "iki" -> "ikide", "dört" -> "dörtte", "on" -> "onda" (vowel harmony + hard consonant). */
  private static String locative(String words) {
    String last = lastWord(words);
    char vowel = 'e';
    for (int i = 0; i < last.length(); i++) if (isVowel(last.charAt(i))) vowel = last.charAt(i);
    char end = last.charAt(last.length() - 1);
    return words + ("fstkçşhp".indexOf(end) >= 0 ? "t" : "d") + ("aıou".indexOf(vowel) >= 0 ? "a" : "e");
  }

  /** Turkish fractions: 1/2 -> "ikide bir", 3/4 -> "dörtte üç". */
  private static String fraction(BigInteger a, BigInteger b) {
    return locative(numberWords(b)) + " " + numberWords(a);
  }

  // ---------------------------------------------------------------------------- normalize

  private static final Pattern THIN_SPACE = Pattern.compile("[\u00A0\u202F\u2009]");
  private static final Pattern DASHES = Pattern.compile("[–−‐‑]");
  private static final Pattern DEGREE_SIGNS = Pattern.compile("[º˚]");
  private static final Pattern NUMBER_THEN_VULGAR = re("(\\d)\\s?([½¼¾⅓⅔])");
  private static final Pattern TIMES_STAR = re("(?<=\\d)\\s?\\*\\s?(?=\\d)");
  private static final Pattern BULLETS = re("[•▪●◦■□*_#]+");
  private static final Pattern LESS = re("<\\s?(?=\\d)");
  private static final Pattern MORE = re(">\\s?(?=\\d)");
  private static final Pattern ABOUT = re("~\\s?(?=\\d)");
  private static final Pattern EMAIL = re("\\b([\\w.+-]+)@([\\w-]+(?:\\.[\\w-]+)+)\\b");
  private static final Pattern URL =
      re(
          "\\b(?:" + anyCase("https?") + "://)?(?:" + anyCase("www")
              + "\\.)?[\\w-]+(?:\\.[\\w-]+)*\\.(?:" + anyCase(TLD) + ")(?:\\." + anyCase("tr") + ")?"
              + TLD_END + "(?:/\\S*)?");
  private static final Pattern GLUED_SIGN = re("(?<=[^\\W\\d_])(?=[%‰₺€$£]\\s?\\d)");
  private static final Pattern TIMES = re("(?<=\\d)\\s?[xX×]\\s?(?=[.,]?\\d)");
  private static final Pattern WORD_TIMES = re("(\\d\\s?[^\\W\\d_]{1,8})\\s+[xX×]\\s+(?=\\d)");
  private static final Pattern TIMES_ALONE = re("(?<=\\d)\\s?[xX×](?!\\w)");
  private static final Pattern MOBILE_NETWORK = re("\\b([2-6])G\\b");
  private static final Pattern PERCENT_MINUS = re("(?<![\\w%])%\\s?-(?=\\d)");
  private static final Pattern PERCENT_MARK = re("%\\s?([.,])(?=\\d)");
  private static final Pattern LEADING_MARK = re("(?<![^\\s(\\[/+-])([.,])(?=\\d)");
  private static final Pattern THREE_STRENGTHS =
      re(FREE + "((?:" + NUM + "\\s?/\\s?){2,})(?=\\d)");
  private static final Pattern NUMBER = re(NUM);
  private static final Pattern SLASHED =
      re(
          FREE + "(?:(\\d+\\s)(?=\\d+\\s?/\\s?\\d))?(" + NUM + ")\\s?/\\s?(" + NUM + ")");
  private static final Pattern SIDE_BY_SIDE = re("(?<=\\d)\\s+(?=\\d)");
  private static final Pattern PERCENT =
      re("(?:[%‰]\\s?(" + NUM + ")|" + FREE + "(" + NUM + ")\\s?[%‰])" + SUFFIX);
  private static final Pattern PERCENT_WORD = re("\\b([Yy]üzde )(" + NUM + ")");
  private static final Pattern MONEY =
      re(
          "([₺€$£])\\s?(" + NUM + ")" + PER_CHAIN + "|" + FREE + "(" + NUM + ")\\s?(" + CURRENCY_RE
              + ")(?!\\w)" + PER_CHAIN);
  private static final Pattern MONEY_CODE_FIRST = re("\\b(TL|TRY|EUR|USD|GBP)\\s?(" + NUM + ")");
  private static final Pattern DEGREE = re(FREE + "(" + NUM + ")\\s?°(?:\\s?([CF])\\b)?");
  private static final Pattern DEGREE_WORD = re(FREE + "(" + NUM + ")(?=\\s?derece\\b)");
  private static final Pattern UNIT =
      re(FREE + "(" + NUM + ")\\s?(" + UNIT_RE + ")(?!\\w)" + PER_CHAIN + SUFFIX);
  private static final Pattern NAMED_UNIT =
      re(FREE + "(" + NUM + ")\\s?(" + NAMED_RE + ")('?[" + TR_LOWER + "]*)(?!\\w)");
  private static final Pattern RATE =
      re(FREE + "(" + NUM + ")\\s?/\\s?(dk|dakika|sn|sa|saat|gün|hafta|ay|yıl)(?!\\w)");
  private static final Pattern ORDINAL_ENDING =
      re(FREE + "(\\d+)\\.(?:[ıiuü]?n)?c[ıiuü](?!\\w)");
  private static final String ORDINAL_OF =
      "Cad|Cadde|Caddesi|Sok|Sk|Sokak|Sokağı|Mah|Mahalle|Kat|Blok|Kısım|Etap|Bölge|Noter|Noterliği"
          + "|Levent|Şube|Hafta|Gün|Ay|Sınıf|Ünite|Bölüm|Sayfa|Madde|Dünya|Ulusal|Uluslararası|Yıl"
          + "|Dönem|Adım|Peron|Hat";
  private static final Pattern ORDINAL_DOT =
      re(
          "(?<!kere )" + FREE + "(\\d{1,3}(?:\\.\\d{3})+|\\d+)\\.(?=\\s+[" + TR_LOWER + "]|\\s*(?:"
              + anyCase(ORDINAL_OF) + ")\\b)");
  private static final Pattern LETTER_AND_DIGIT =
      re("(?<=[^\\W\\d_])(?=\\d)|(?<=\\d)(?=[^\\W\\d_])");
  private static final Pattern ACRONYM =
      re("\\b([" + TR_UPPER + "]{2,5})(['][" + TR_LOWER + "]+)?\\b");
  private static final Pattern CAPITALS = re("\\b[" + TR_UPPER + "]{2,}\\b");
  private static final Pattern LONG_DIGITS = re(FREE + "\\d{7,}(?![.,]?\\d)");
  private static final Pattern SUFFIXED;

  static {
    Set<String> stems = new HashSet<>(NUMBER_WORDS);
    stems.addAll(UNITS.values());
    stems.addAll(CURRENCY.values());
    stems.addAll(SUBUNIT.values());
    stems.addAll(Arrays.asList("derece", "buçuk"));
    SUFFIXED = re("\\b(" + longestFirst(stems) + ")'([" + TR_LOWER + "]+)");
  }

  private static final Pattern BRACKETS = re("[()\\[\\]{}]");
  private static final Pattern SLASH = re("\\s*/\\s*");
  private static final String NUMBER_WORDS_RE = String.join("|", NUMBER_WORDS);
  private static final Pattern DASH_BETWEEN_NUMBERS =
      re("\\b(" + NUMBER_WORDS_RE + "|yarım|buçuk)\\s*-\\s*(?=(?:" + NUMBER_WORDS_RE + ")\\b)");
  private static final Pattern SPACE_BEFORE_PUNCT = re("\\s+([,.;:!?])");
  private static final Pattern PUNCT_RUN = re("([,;:])(?:\\s*[,;:])+");
  private static final Pattern DOTS = re("\\.{2,}");
  private static final Pattern FALSE_LINK =
      re("(?<=[\\w-])\\.(?=(?:" + anyCase(TLD) + ")" + TLD_END + ")");
  private static final Pattern SPACES = re("\\s{2,}");
  private static final Pattern LEADING_PUNCT = re("^[,;:\\s]+");

  private static String strengths(Matcher m, String s) {
    String rest = after(m, s);
    Matcher last = NUMBER.matcher(rest);
    String unit = unitAhead(last.lookingAt() ? rest.substring(last.end()) : rest);
    StringBuilder out = new StringBuilder();
    Matcher n = NUMBER.matcher(m.group(1));
    while (n.find()) out.append(earlier(n.group(), unit)).append(" bölü ");
    return out.toString();
  }

  private static String ordinalBefore(Matcher m, String s) {
    boolean spaced = isPySpace(s.charAt(m.end()));
    return ordinal(m.group(1).replace(".", "")) + (spaced ? "" : " ");
  }

  private static String percentWord(Matcher m, String s) {
    String words = m.group(1) + earlier(m.group(2), "yüzde");
    while (words.endsWith(",")) words = words.substring(0, words.length() - 1);
    return pause(m, s, words);
  }

  /** Written Turkish -> what a Turkish speaker would say. normalize(normalize(x)) = normalize(x). */
  public static String normalize(String text) {
    if (text == null || text.isEmpty()) return "";
    String t = sub(THIN_SPACE, text, " ");
    t = t.replace('’', '\'').replace('‘', '\'').replace('…', '.');
    t = sub(DASHES, t, "-");
    t = sub(DEGREE_SIGNS, t, "°");
    t = sub(NUMBER_THEN_VULGAR, t, (m, s) -> m.group(1) + " " + m.group(2));
    t = t.replace("½", "1/2").replace("¼", "1/4").replace("¾", "3/4");
    t = t.replace("⅓", "1/3").replace("⅔", "2/3");
    t = sub(TIMES_STAR, t, "x"); // 2*1
    t = sub(BULLETS, t, " ");
    t = t.replace("±", " artı eksi ").replace("≤", " en çok ").replace("≥", " en az ");
    t = t.replace("≈", " yaklaşık ");
    t = sub(LESS, t, " küçüktür ");
    t = sub(MORE, t, " büyüktür ");
    t = sub(ABOUT, t, "yaklaşık ");

    // Links and e-mail before anything splits on dots.
    t = sub(EMAIL, t, (m, s) -> m.group(1) + " et " + url(m.group(2)));
    t = sub(URL, t, (m, s) -> url(m.group()));

    t = sub(GLUED_LABEL, t, " ");
    t = sub(GLUED_SIGN, t, " "); // KDV%20, Tutar₺12,50
    for (Spoken label : LABELS) t = sub(label.written, t, label.words);
    t = sub(LABEL_THEN_DIGIT, t, (m, s) -> m.group(1) + " ");
    t = subDates(t);
    t = subPhones(t);
    t = subTimes(t);

    // Dosage 2x1, 3 x 500 mg, 2 x 12,50 TL: only the x is said here, so the numbers keep their unit.
    // "2x" alone: iki kere.
    t = sub(TIMES, t, " kere ");
    t = sub(WORD_TIMES, t, (m, s) -> m.group(1) + " kere "); // 2 adet x 12,50; not "Faktör X 500 IU"
    t = sub(TIMES_ALONE, t, " kere");
    t = sub(MOBILE_NETWORK, t, (m, s) -> m.group(1) + " ge"); // 5G, before "500 G"

    t = sub(PERCENT_MINUS, t, "-%"); // %-5
    // ".5 mg" must not become "beş miligram": the mark is said, the missing digit is not invented.
    t = sub(PERCENT_MARK, t, (m, s) -> "yüzde " + mark(m.group(1).charAt(0)) + " ");
    t = sub(LEADING_MARK, t, (m, s) -> mark(m.group(1).charAt(0)) + " ");

    t = subDashes(t);
    // Three strengths in one tablet: every one stays a number of its own, the last keeps the unit.
    t = sub(THREE_STRENGTHS, t, TrSpeechNormalizer::strengths);
    t = sub(SLASHED, t, TrSpeechNormalizer::slash);

    // Two numbers side by side stay two: "D3 1000 IU" is not "üç bin", "5 00 mg" is not "beş yüz".
    t = sub(SIDE_BY_SIDE, t, ", ");

    // Percent: %20, % 2,5, 20%, 0.05%; ‰5.
    t = sub(PERCENT, t, TrSpeechNormalizer::percent);
    t = sub(PERCENT_WORD, t, TrSpeechNormalizer::percentWord);
    // Money: ₺12,50 / 12,50 TL / 1.250,00 ₺ / $5 / 45,90 TL/kg. Left to right, so a sign belongs to
    // one number only.
    t = sub(MONEY, t, TrSpeechNormalizer::currency);
    t = sub(MONEY_CODE_FIRST, t, (m, s) -> money(m.group(2), m.group(1)));

    // Number + unit: 37,5°C, 500 mg, 2,5 ml, 5 mg/ml, 250 mg/5 ml.
    t =
        sub(
            DEGREE,
            t,
            (m, s) -> measured(m.group(1), "F".equals(m.group(2)) ? "fahrenhayt derece" : "derece"));
    t = sub(DEGREE_WORD, t, (m, s) -> measured(m.group(1), ""));
    t = sub(UNIT, t, TrSpeechNormalizer::unit);
    t = sub(NAMED_UNIT, t, TrSpeechNormalizer::namedUnit);
    t = sub(RATE, t, (m, s) -> number(m.group(1)) + per("/" + m.group(2))); // a pulse of 72/dk

    // Ordinals: "3. kat", "1. sınıf" (a dotted number before a lower-case word), "2. Cad.",
    // "5. Blok", "5.kat", "2.ci".
    t = sub(ORDINAL_ENDING, t, (m, s) -> ordinal(m.group(1)));
    t = sub(ORDINAL_DOT, t, TrSpeechNormalizer::ordinalBefore);

    // Remaining abbreviations and acronyms (with an optional Turkish suffix: PTT'ye). Letters and
    // digits part first, so that "COVID19" and "5Cad." hold a whole word.
    t = sub(LETTER_AND_DIGIT, t, " "); // B12, E322, 12A
    for (Spoken a : ABBREVIATIONS) t = sub(a.written, t, (m, s) -> longForm(m, s, a.words));
    final boolean dotted = t.indexOf('İ') >= 0;
    t = sub(ACRONYM, t, TrSpeechNormalizer::acronym);
    // Words in capitals (labels, banknotes: "ELLİ TÜRK LİRASI"): Turkish lower case, read as words.
    t = sub(CAPITALS, t, (m, s) -> labelLower(m.group(), dotted));

    // Long digit strings (barcodes, IDs): digit by digit. Then every other number.
    t = sub(LONG_DIGITS, t, (m, s) -> digitsWords(m.group()));
    t = sub(NUMBER, t, (m, s) -> number(m.group()));
    t = sub(SUFFIXED, t, (m, s) -> attach(m.group(1), m.group(2))); // 2027'de, 50 TL'lik

    // Symbols. A percent sign that no number took is said wherever it stands ("% =", "%" at a line
    // end), so that a second pass says nothing else.
    t = t.replace("%", " yüzde ").replace("‰", " binde ");
    t = t.replace("&", " ve ").replace("=", " eşittir ").replace("@", " et ").replace("+", " artı ");
    t = sub(BRACKETS, t, ", ");
    t = sub(SLASH, t, " ");
    // A dash left between two spoken numbers, dates or times: "... yirmi yedi-on beş Mart ..."
    t = sub(DASH_BETWEEN_NUMBERS, t, (m, s) -> m.group(1) + " ile ");
    t = sub(SPACE_BEFORE_PUNCT, t, (m, s) -> m.group(1));
    t = sub(PUNCT_RUN, t, (m, s) -> m.group(1));
    t = sub(DOTS, t, ".");
    // The rules above can leave a word right before ".tr" ("5‰.tr"): the links are done, it must not
    // look like one.
    t = sub(FALSE_LINK, t, " .");
    t = strip(sub(SPACES, t, " "));
    return sub(LEADING_PUNCT, t, "");
  }

  /**
   * What the app hands to TextToSpeech: {@link #normalize} line by line, so the line breaks that
   * {@link SpeechChunker} turns into sentence pauses survive (normalize folds runs of whitespace).
   */
  public static String forTts(String text) {
    if (text == null || text.isEmpty()) return "";
    String[] lines = text.replace("\r\n", "\n").replace('\r', '\n').split("\n", -1);
    StringBuilder out = new StringBuilder(text.length() + 32);
    for (int i = 0; i < lines.length; i++) {
      if (i > 0) out.append('\n');
      out.append(normalize(lines[i]));
    }
    return out.toString();
  }

  private TrSpeechNormalizer() {}
}
