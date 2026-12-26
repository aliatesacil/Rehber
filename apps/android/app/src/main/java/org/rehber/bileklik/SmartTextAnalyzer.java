package org.rehber.bileklik;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.time.YearMonth;
import java.time.temporal.ChronoUnit;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.EnumMap;
import java.util.EnumSet;
import java.util.HashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.TreeSet;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Pure-Java Turkish smart label extractor and direct question-answering router for blind users.
 * Surfaces critical daily facts (expired/expiring SKT/TETT warnings, medicine dosage, receipt
 * total/price, Turkish banknotes, allergens, bus/gate/door numbers, phone numbers) in the first
 * sentence of speech instead of waiting through long ingredients or headers.
 *
 * <p>Java twin of {@code services/ocr/app.py extract_smart_highlights}: the text is repaired first
 * ({@link OcrNumberRepair}), then both read the examples in {@code smart_text_golden.tsv} the same
 * way. Where a value could be wrong (a year cut at the frame edge, a dose split by a space, two
 * different dates) the field is left empty and listed in {@link Analysis#uncertain}: a blind user
 * cannot see that a number was misread, so silence beats a guess.
 *
 * <p>Patterns use explicit look-arounds instead of {@code \b} and go through {@link
 * OcrNumberRepair#turkish}: Android's regex engine (ICU) and the desktop JVM disagree on whether
 * Turkish letters are word characters and whether "İ" is an "i".
 */
public final class SmartTextAnalyzer {
  private static final Locale TR = Locale.forLanguageTag("tr-TR");

  public enum ExpiryStatus {
    NONE,
    OK,
    EXPIRING_SOON,
    EXPIRED
  }

  /** Canonical question intents aligned with services/ocr (/v1/ask). */
  public enum QuestionIntent {
    FULL("full"),
    SUMMARY("summary"),
    EXPIRY("expiry"),
    PRICE("price"),
    DOSAGE("dosage"),
    ALLERGEN("allergen"),
    PHONE("phone"),
    NUMBER("number"),
    COLOR("color"),
    LIGHT("light");

    public final String apiName;

    QuestionIntent(String apiName) {
      this.apiName = apiName;
    }

    public static QuestionIntent fromApiName(String name) {
      if (name == null) return FULL;
      String n = name.trim().toLowerCase(Locale.ROOT);
      for (QuestionIntent q : values()) {
        if (q.apiName.equals(n)) return q;
      }
      return FULL;
    }
  }

  /** Values a wrong digit makes dangerous or useless; {@link CriticalValueLock} needs them twice. */
  public enum Field {
    EXPIRY("son kullanma tarihi"),
    DOSAGE("doz"),
    /** How the dose is taken; not a question of its own. The strength may be sure when this is not. */
    USAGE("kullanım şekli"),
    /** The lines of a medicine label that no usage rule knows ("İshal olursa kesiniz"). */
    REST("diğer uyarılar"),
    PRICE("fiyat"),
    PHONE("telefon numarası"),
    NUMBER("numara"),
    ALLERGENS("alerjen listesi");

    public final String turkish;

    Field(String turkish) {
      this.turkish = turkish;
    }

    /** The field a targeted question asks for; null for whole-text reads. */
    public static Field of(QuestionIntent q) {
      if (q == null) return null;
      switch (q) {
        case EXPIRY:
          return EXPIRY;
        case DOSAGE:
          return DOSAGE;
        case PRICE:
          return PRICE;
        case PHONE:
          return PHONE;
        case NUMBER:
          return NUMBER;
        case ALLERGEN:
          return ALLERGENS;
        default:
          return null;
      }
    }
  }

  /** Turkish and English month names and the abbreviations printed on packs, folded to ASCII. */
  private static final Map<String, Integer> MONTHS = new HashMap<>();

  static {
    String[] names = {
      "ocak oca jan january", "subat sub feb february", "mart mar march", "nisan nis apr april",
      "mayis may", "haziran haz jun june", "temmuz tem jul july", "agustos agu aug august",
      "eylul eyl sep sept september", "ekim eki oct october", "kasim kas nov november",
      "aralik ara dec december"
    };
    for (int i = 0; i < names.length; i++)
      for (String n : names[i].split(" ")) MONTHS.put(n, i + 1);
  }

  private static final Pattern PHONE =
      Pattern.compile(
          "(?<!\\d)(?:\\+?90[\\s\\-]?)?(?:0?\\s?[2-58]\\d{2}[\\s\\-]?\\d{3}[\\s\\-]?\\d{2}[\\s\\-]?\\d{2}"
              + "|444[\\s\\-]?\\d[\\s\\-]?\\d{3})(?!\\d)");

  private static final Pattern TRANSIT_OR_DOOR =
      OcrNumberRepair.turkish(
          "(?<!\\p{L})(?:(?:hat|otobüs|otobus|kapı|kapi|gate|peron|gişe|gise|kat|daire|oda|no|numara)\\s*[:.\\-]?\\s*"
              + "([A-ZÇĞİÖŞÜ]?\\d{1,4}(?!\\d)[A-ZÇĞİÖŞÜ]{0,3}|[A-Z]\\d{1,3}(?!\\d)))");

  private static final Pattern BANKNOTE =
      OcrNumberRepair.turkish(
          "(?:TÜRK[İI]YE\\s+CUMHUR[İI]YET\\s+MERKEZ\\s+BANKASI|TÜRK\\s+L[İI]RASI|TCMB)");

  private static final Pattern BANKNOTE_VALUE =
      Pattern.compile("(?<!\\d)(200|100|50|20|10|5)(?!\\d)");

  /**
   * Case endings and "-lı" that may follow an allergen ("sütlü", "fındığı", "susamlı"), on folded
   * text. A closed list, not "any letters": "soyadı", "Balıkesir", "Cevizlibağ", "bademcik" and
   * "arpacık" are not allergens, and "-siz" ("glutensiz") must not match.
   */
  private static final String SUFFIX =
      "(?:l[ae]r)?(?:[ysn]?[iu](?:n(?:d[ae]n?|[ae]|[iu]n)?)?|n[iu]n|l[iu]|[dt][ae]n?|y?[ae]|y?l[ae])?";

  /** {label, group the server uses, folded stem}. Order is the order spoken. */
  private static final String[][] ALLERGENS = {
    {"gluten", "gluten", "gluten"},
    {"buğday", "gluten", "bugday"},
    {"arpa", "gluten", "arpa"},
    {"çavdar", "gluten", "cavdar"},
    {"yulaf", "gluten", "yulaf"},
    {"laktoz", "süt", "laktoz"},
    {"süt", "süt", "sut(?:lac|\\s*toz[iu]?)?|peynir(?:\\s*alti)?|kazein(?:at)?|yogur[td]|tereyagi?"},
    {"yer fıstığı", "yer fıstığı", "yer\\s*fisti[kg]"},
    {"fıstık", "fıstık", "(?<!yer)(?<!yer )fisti[kg]"},
    {"fındık", "fındık", "findi[kg]"},
    {"badem", "fındık", "badem"},
    {"ceviz", "fındık", "ceviz"},
    {"kaju", "fındık", "kaju"},
    {"yumurta", "yumurta", "yumurta"},
    {"soya", "soya", "soya|lesitin"},
    {"susam", "susam", "susam|tahin"},
    {"balık", "balık", "bali[kg]"},
    {
      "kabuklu deniz ürünü",
      "balık",
      "kabuklular|kabuklu\\s+(?:deniz|su)|karides|midye|kalamar|yengec|istakoz"
    },
    {"hardal", "hardal", "hardal"},
    {"kereviz", "kereviz", "kereviz"},
    {"sülfit", "sülfit", "sulfit|kukurt\\s*dioksit|e\\s?22[0-8]"},
    {"acı bakla", "acı bakla", "aci\\s*bakla|lupin"}
  };

  private static final Pattern[] ALLERGEN_PATTERNS = new Pattern[ALLERGENS.length];

  static {
    for (int i = 0; i < ALLERGENS.length; i++)
      ALLERGEN_PATTERNS[i] =
          Pattern.compile("(?<![a-z0-9])(?:" + ALLERGENS[i][2] + ")" + SUFFIX + "(?![a-z0-9])");
  }

  /** The first of these after the word decides: "süt içerir gluten içermez" still has milk. */
  private static final Pattern CONTAINS_OR_NOT =
      Pattern.compile(
          "(icermez|icermemekte|icermiyor|icermeyen|yok(?:tur)?(?![a-z])|bulunmaz|bulunmamakta|bulunmayan|"
              + "ilavesiz|ilave\\s+edilmemis|eklenmemis|katilmamis|free(?![a-z]))"
              + "|(icerir|icermekte|icerebilir|iceren|var(?:dir)?(?![a-z])|bulunur|bulunabilir|bulunmakta|"
              + "ihtiva|eser|iz\\s+miktar|ilaveli|eklenmis)");

  /** Before the usage that is said without the strength (server: app.STRENGTH_NOTE). */
  private static final String STRENGTH_NOTE = "Gücünü okuyamadım.";

  public static final class Analysis {
    public final String expiry;
    public final LocalDate expiryDate;
    public final ExpiryStatus expiryStatus;
    public final String price;
    public final String phone;
    public final String dosage;
    public final String allergens;
    public final String transitOrDoor;
    public final String banknote;
    /**
     * Fields that are printed but cannot be told safely; their value above is null. With {@link
     * Field#USAGE} in it {@code dosage} holds the strength alone, with {@link Field#REST} the label
     * says more about the medicine than {@code dosage}.
     */
    public final Set<Field> uncertain;
    /** What is printed of an uncertain field when every number of it was read whole ("25 €"). */
    private final Map<Field, String> undecided;
    /** What {@code dosage} is made of. */
    private final String strengths;
    private final List<LabelValues.Line> lines;
    /** A strength was seen that could not be read; {@code dosage} is the usage alone. */
    private final boolean strengthUnread;

    Analysis(
        String expiry,
        LocalDate expiryDate,
        ExpiryStatus expiryStatus,
        String price,
        String phone,
        String dosage,
        String allergens,
        String transitOrDoor,
        String banknote,
        Set<Field> uncertain,
        Map<Field, String> undecided,
        String strengths,
        List<LabelValues.Line> lines,
        boolean strengthUnread) {
      this.expiry = expiry;
      this.expiryDate = expiryDate;
      this.expiryStatus = expiryStatus == null ? ExpiryStatus.NONE : expiryStatus;
      this.price = price;
      this.phone = phone;
      this.dosage = dosage;
      this.allergens = allergens;
      this.transitOrDoor = transitOrDoor;
      this.banknote = banknote;
      this.uncertain = uncertain;
      this.undecided = undecided;
      this.strengths = strengths;
      this.lines = lines;
      this.strengthUnread = strengthUnread;
    }

    /**
     * The same reading without these fields; they are listed as uncertain instead. Of {@link
     * Field#REST} only the {@code refused} lines go.
     */
    Analysis without(Set<Field> drop, List<String> refused) {
      if (drop.isEmpty()) return this;
      EnumSet<Field> unsure = EnumSet.copyOf(drop);
      unsure.addAll(uncertain);
      if (unsure.contains(Field.DOSAGE)) unsure.remove(Field.USAGE); // "doz" says it all
      if (unsure.contains(Field.DOSAGE) || unsure.contains(Field.USAGE)) unsure.remove(Field.REST);
      boolean noDose = drop.contains(Field.DOSAGE);
      List<LabelValues.Line> left = new ArrayList<>();
      if (!noDose && !drop.contains(Field.USAGE))
        for (LabelValues.Line line : lines)
          if (!line.other || !refused.contains(line.phrase)) left.add(line);
      boolean noDate = drop.contains(Field.EXPIRY);
      return new Analysis(
          noDate ? null : expiry,
          noDate ? null : expiryDate,
          noDate ? ExpiryStatus.NONE : expiryStatus,
          drop.contains(Field.PRICE) ? null : price,
          drop.contains(Field.PHONE) ? null : phone,
          noDose ? null : LabelValues.joined(strengths, left),
          drop.contains(Field.ALLERGENS) ? null : allergens,
          drop.contains(Field.NUMBER) ? null : transitOrDoor,
          banknote,
          unsure,
          undecided,
          noDose ? "" : strengths,
          left,
          strengthUnread);
    }

    Analysis withAllergens(String all) {
      return new Analysis(
          expiry, expiryDate, expiryStatus, price, phone, dosage, all, transitOrDoor, banknote, uncertain,
          undecided, strengths, lines, strengthUnread);
    }

    /** The usage lines, or those beside them; null without any. */
    private String lines(boolean other) {
      List<LabelValues.Line> some = new ArrayList<>();
      for (LabelValues.Line line : lines) if (line.other == other) some.add(line);
      return LabelValues.joined("", some);
    }

    /** The strengths of the dose; without any the usage ("Günde 2 tablet"), or what else is printed. */
    private String dose() {
      return !strengths.isEmpty() ? strengths : lines(false) != null ? lines(false) : lines(true);
    }

    /** How it is taken, when a strength stands before it; null otherwise. */
    private String usage() {
      return strengths.isEmpty() ? null : lines(false);
    }

    /** The other lines as printed. */
    List<String> restLines() {
      List<String> out = new ArrayList<>();
      for (LabelValues.Line line : lines) if (line.other) out.add(line.phrase);
      return out;
    }

    /** ... and in comparable form. */
    Set<String> restCanon() {
      Set<String> out = new TreeSet<>();
      for (String line : restLines()) out.add(LabelValues.usageCanon(line));
      return out;
    }

    /** The value as printed on the label (without the added unit), or null when it may not be read out. */
    String printed(Field f) {
      if (uncertain.contains(f)) return undecided.get(f);
      switch (f) {
        case EXPIRY:
          return expiry;
        case PRICE:
          return price == null ? null : price.replaceAll(" (?:TL|kuruş)$", "");
        case DOSAGE:
          return dose();
        case USAGE:
          return usage();
        case REST:
          return lines(true);
        case PHONE:
          return phone;
        case NUMBER:
          return transitOrDoor;
        case ALLERGENS:
        default:
          return null;
      }
    }

    /**
     * Comparable value of a field, so "08.2027" and "08/2027" or "500mg" and "500 mg" are the same
     * reading. Null when the field is not there or its value cannot be told.
     */
    public String canonical(Field f) {
      switch (f) {
        case EXPIRY:
          return expiryDate == null ? null : expiryDate.toString();
        case PRICE:
          BigDecimal amount = price == null ? null : LabelValues.priceCanon(price);
          return amount == null ? null : amount.toPlainString();
        case DOSAGE:
          if (dosage == null) return null;
          return strengths.isEmpty() ? LabelValues.usageCanon(dose()) : LabelValues.strengthCanon(strengths);
        case USAGE:
          return usage() == null ? null : LabelValues.usageCanon(usage());
        case REST:
          return lines(true) == null ? null : String.join("|", restCanon());
        case PHONE:
          return phone == null ? null : phone.replaceAll("\\D", "");
        case NUMBER:
          return transitOrDoor == null ? null : fold(transitOrDoor).replaceAll("[^a-z0-9]", "");
        case ALLERGENS:
        default:
          return allergens;
      }
    }

    /**
     * As {@link #canonical}, also for a field whose numbers were all read but do not say which one is
     * meant (two prices, "EXP 05/03/2027"): read twice, the text may be read out as printed.
     */
    String readAs(Field f) {
      String value = canonical(f);
      // Lines that may not be said: seen twice is enough to say that there are more.
      if (f == Field.REST && uncertain.contains(f)) return value + "+";
      String printed = value != null || !uncertain.contains(f) ? null : undecided.get(f);
      return printed == null ? value : fold(printed).replaceAll("\\s", "");
    }

    public boolean isExpired() {
      return expiryStatus == ExpiryStatus.EXPIRED;
    }

    public boolean isExpiringSoon() {
      return expiryStatus == ExpiryStatus.EXPIRING_SOON;
    }

    public boolean hasHighlights() {
      return expiry != null
          || price != null
          || phone != null
          || dosage != null
          || allergens != null
          || transitOrDoor != null
          || banknote != null;
    }

    /** Printed values that had to be left out, or empty; a door number stays in the text. */
    private String leftOut() {
      EnumSet<Field> named = EnumSet.noneOf(Field.class);
      named.addAll(uncertain);
      named.remove(Field.NUMBER);
      named.remove(Field.REST); // has a sentence of its own
      return named.isEmpty() ? "" : "Emin olamadım: " + names(named) + ".";
    }

    public String leadSummary() {
      if (!hasHighlights()) return leftOut();
      StringBuilder sb = new StringBuilder();
      if (expiryStatus == ExpiryStatus.EXPIRED && expiry != null) {
        sb.append("Dikkat! Son kullanma tarihi geçmiş: ").append(expiry).append('.');
      } else if (expiryStatus == ExpiryStatus.EXPIRING_SOON && expiry != null) {
        sb.append("Uyarı: Son kullanma tarihi yaklaşıyor: ").append(expiry).append('.');
      }

      boolean hasOtherPrefix = sb.length() > 0;
      StringBuilder details = new StringBuilder();
      if (expiry != null && expiryStatus != ExpiryStatus.EXPIRED && expiryStatus != ExpiryStatus.EXPIRING_SOON) {
        details.append(" Son kullanma tarihi ").append(expiry).append('.');
      }
      if (price != null && banknote == null)
        details.append(" Tutar ").append(price).append(separatorLost(price) ? "; kuruş virgülü görünmedi." : ".");
      if (banknote != null) details.append(" Banknot ").append(banknote).append('.');
      if (phone != null) details.append(" Telefon ").append(phone).append('.');
      if (dosage != null && strengthUnread) details.append(' ').append(STRENGTH_NOTE);
      if (dosage != null) details.append(" Dozaj ").append(dosage).append('.');
      if (allergens != null) details.append(" Alerjen uyarısı: ").append(allergens).append('.');
      if (transitOrDoor != null) details.append(" Numara ").append(transitOrDoor).append('.');

      if (details.length() > 0) {
        if (hasOtherPrefix) {
          sb.append(details);
        } else {
          sb.append("Önemli bilgiler:").append(details);
        }
      }
      if (!leftOut().isEmpty()) sb.append(' ').append(leftOut());
      return sb.toString().trim();
    }
  }

  /** A pattern on the box taken for digits (server: app.bounded_text), or no word at all. */
  private static final Pattern NO_TEXT =
      Pattern.compile("\\d{60,}|\\S{" + (LabelPatterns.MAX_LINE + 1) + ",}");

  /**
   * The repaired text that the values are looked for in. A line longer than any on a label is broken at
   * a blank: a shared file may be one paragraph of 20.000 letters, and the screen stood still for it.
   */
  static String prepared(String raw) {
    StringBuilder sb = new StringBuilder(NO_TEXT.matcher(raw).replaceAll(LabelValues.WITHHELD));
    for (int i = 0, start = 0, blank = -1; i < sb.length(); i++) {
      char c = sb.charAt(i);
      if (c == '\n' || c == '\r') start = i + 1;
      else if (Character.isWhitespace(c)) blank = i;
      if (i - start < LabelPatterns.MAX_LINE || blank < start) continue;
      sb.setCharAt(blank, '\n');
      start = blank + 1;
    }
    return OcrNumberRepair.normalize(sb.toString());
  }

  public static Analysis analyze(String raw) {
    return analyze(raw, LocalDate.now());
  }

  public static Analysis analyze(String raw, LocalDate today) {
    EnumSet<Field> uncertain = EnumSet.noneOf(Field.class);
    Map<Field, String> undecided = new EnumMap<>(Field.class);
    if (raw == null || raw.trim().isEmpty()) {
      return new Analysis(
          null, null, ExpiryStatus.NONE, null, null, null, null, null, null, uncertain, undecided, "",
          new ArrayList<>(), false);
    }
    LocalDate refDate = today == null ? LocalDate.now() : today;
    String text = prepared(raw);
    LabelValues.Finding expiry = LabelValues.findExpiry(text);
    LabelValues.Finding price = LabelValues.findPrice(text);
    LabelValues.Finding dosage = LabelValues.findDosage(text);
    note(Field.EXPIRY, expiry, text, uncertain, undecided);
    note(Field.PRICE, price, text, uncertain, undecided);
    note(Field.DOSAGE, dosage, text, uncertain, undecided);
    if (dosage.usageUnsure) note(Field.USAGE, dosage, text, uncertain, undecided);
    if (dosage.restUnsure) uncertain.add(Field.REST);
    LocalDate expiryDate = expiry.value == null ? null : parseExpiryDate(expiry.value);
    int[] phone = findPhone(text);
    return new Analysis(
        expiry.value,
        expiryDate,
        classifyExpiry(expiryDate, refDate),
        price.value,
        phone == null ? null : squeeze(text.substring(phone[0], phone[1])),
        dosage.value,
        extractAllergens(text),
        extractTransitOrDoor(text),
        extractBanknote(text),
        uncertain,
        undecided,
        dosage.strengths,
        dosage.lines,
        dosage.strengthUnread);
  }

  private static void note(
      Field f, LabelValues.Finding found, String text, Set<Field> uncertain, Map<Field, String> undecided) {
    if (!found.unsure && f != Field.USAGE) return;
    uncertain.add(f);
    if (!found.doubts.isEmpty() || found.spans.isEmpty()) return;
    StringBuilder sb = new StringBuilder();
    for (int[] span : found.spans) sb.append(text, span[0], span[1]).append(' ');
    undecided.put(f, sb.toString().trim());
  }

  private static String squeeze(String s) {
    return s.trim().replaceAll("\\s+", " ");
  }

  /**
   * "08.20": most likely 08.2027 with its end cut off or hidden, and "12.01" on milk or bread is
   * 12 January (food that keeps under three months may leave out the year), not December 2001.
   */
  static boolean ambiguousShortYear(String value) {
    String[] p = value.trim().split("\\s*[./\\-]\\s*|\\s+");
    if (p.length < 2 || p[0].matches("\\d{4}")) return false;
    String year = p[p.length - 1];
    if (year.length() != 2) return false;
    return year.equals("20") || (p.length == 2 && year.compareTo("12") <= 0);
  }

  private static int[] findPhone(String text) {
    Matcher m = PHONE.matcher(text);
    return m.find() ? new int[] {m.start(), m.end()} : null;
  }

  /**
   * The text with the values of these fields replaced by {@link LabelValues#WITHHELD}, for reading
   * aloud, the screen and the "last text" that later questions are answered from. Allergen words
   * stay: a warning too many does no harm.
   */
  static String withhold(String raw, Set<Field> fields) {
    String text = prepared(raw);
    for (Field f : fields) {
      if (f == Field.USAGE) text = LabelValues.withholdUsage(text);
      // After one value is masked the next candidate may surface (a second SKT, another dose); other
      // amounts of money are not the total and stay.
      for (int guard = 0; guard < (f == Field.PRICE ? 1 : 20); guard++) {
        List<int[]> spans = spansOf(f, text);
        if (spans.isEmpty()) break;
        text = LabelValues.mask(text, spans);
      }
    }
    return withholdDoubts(text);
  }

  private static LabelValues.Finding find(Field f, String text) {
    return f == Field.EXPIRY
        ? LabelValues.findExpiry(text)
        : f == Field.PRICE
            ? LabelValues.findPrice(text)
            : f == Field.DOSAGE ? LabelValues.findDosage(text) : new LabelValues.Finding();
  }

  private static List<int[]> spansOf(Field f, String text) {
    List<int[]> spans = new ArrayList<>();
    if (f == Field.PHONE) {
      int[] phone = findPhone(text);
      if (phone != null) spans.add(phone);
      return spans;
    }
    LabelValues.Finding found = find(f, text);
    spans.addAll(found.spans);
    spans.addAll(found.doubts);
    return spans;
  }

  /** The text without the numbers that may be pieces of another one, whatever they stand for. */
  private static String withholdDoubts(String text) {
    for (Field f : new Field[] {Field.EXPIRY, Field.PRICE, Field.DOSAGE}) {
      for (int guard = 0; guard < 20; guard++) { // once one is masked the next may surface
        String masked = LabelValues.mask(text, find(f, text).doubts);
        if (masked.equals(text)) break;
        text = masked;
      }
    }
    return text;
  }

  /** '1.000 TL' = '1000' = '1.000,00'; '45,50' = '45.5'; null when the marks do not add up. */
  static BigDecimal canonAmount(String text) {
    if (text == null) return null;
    Matcher m = AMOUNT_TOKEN.matcher(text);
    if (!m.find()) return null;
    String s = m.group().replaceAll("[.,]+$", "");
    int comma = s.lastIndexOf(','), dot = s.lastIndexOf('.');
    if (comma >= 0 && dot >= 0) {
      char dec = dot > comma ? '.' : ',';
      s = s.replace(dec == '.' ? "," : ".", "").replace(dec, '.');
      if (s.indexOf('.') != s.lastIndexOf('.')) return null;
    } else if (comma >= 0 || dot >= 0) {
      String[] parts = s.split(comma >= 0 ? "," : "\\.");
      if (parts.length == 2 && parts[1].length() <= 2) s = parts[0] + "." + parts[1];
      else {
        int n = parts.length;
        String cents = n > 2 && parts[n - 1].length() <= 2 ? "." + parts[--n] : ""; // "1.000.50"
        for (int i = 1; i < n; i++) if (parts[i].length() != 3) return null;
        s = String.join("", Arrays.asList(parts).subList(0, n)) + cents;
      }
    }
    return new BigDecimal(s).setScale(2, java.math.RoundingMode.HALF_UP);
  }

  private static final Pattern AMOUNT_TOKEN = Pattern.compile("\\d[\\d.,]*");

  /** "3345 TL": 33,45 with a lost comma looks exactly like this; "1.000 TL" and "45 TL" do not. */
  static boolean separatorLost(String price) {
    Matcher m = AMOUNT_TOKEN.matcher(price == null || price.endsWith("kuruş") ? "" : price);
    return m.find() && m.group().replaceAll("[.,]+$", "").matches("\\d{3,}");
  }

  /** Lower case in Turkish with the accents dropped, one character for one. */
  static String fold(String s) {
    String lower = s.toLowerCase(TR);
    StringBuilder sb = new StringBuilder(lower.length());
    for (int i = 0; i < lower.length(); i++) {
      char c = lower.charAt(i);
      switch (c) {
        case 'ç': c = 'c'; break;
        case 'ğ': c = 'g'; break;
        case 'ı': case 'î': c = 'i'; break;
        case 'ö': c = 'o'; break;
        case 'ş': c = 's'; break;
        case 'ü': case 'û': c = 'u'; break;
        case 'â': c = 'a'; break;
        default: break;
      }
      sb.append(c);
    }
    return sb.toString();
  }

  /**
   * Parses common Turkish medicine/food expiry formats (DD.MM.YYYY, MM.YYYY, YYYY-MM-DD, DD/MM/YY,
   * "Ocak 2027", "15 Mart 2027").
   * Month-only dates resolve to the last calendar day of that month per standard labeling rules.
   */
  public static LocalDate parseExpiryDate(String rawDate) {
    if (rawDate == null || rawDate.trim().isEmpty()) return null;
    String[] parts = rawDate.trim().split("\\s*[./\\-]\\s*");
    if (parts.length == 1) return parseNamedMonth(rawDate.trim());
    try {
      if (parts.length == 2) {
        int a = Integer.parseInt(parts[0]);
        int b = Integer.parseInt(parts[1]);
        int year, month;
        if (parts[0].length() == 4) {
          year = a;
          month = b;
        } else {
          month = a;
          year = expandYear(b);
        }
        if (month < 1 || month > 12 || year < 1990 || year > 2100) return null;
        return YearMonth.of(year, month).atEndOfMonth();
      }
      if (parts.length == 3 && parts[2].length() > 1) { // "2027.08.5": the day may go on
        int a = Integer.parseInt(parts[0]);
        int b = Integer.parseInt(parts[1]);
        int c = Integer.parseInt(parts[2]);
        int year, month, day;
        if (parts[0].length() == 4) {
          year = a;
          month = b;
          day = c;
        } else {
          day = a;
          month = b;
          year = expandYear(c);
        }
        if (month < 1 || month > 12 || year < 1990 || year > 2100) return null;
        YearMonth ym = YearMonth.of(year, month);
        if (day < 1 || day > ym.lengthOfMonth()) return null;
        return LocalDate.of(year, month, day);
      }
    } catch (RuntimeException ignored) {
      return null;
    }
    return null;
  }

  private static LocalDate parseNamedMonth(String s) {
    String[] w = s.split("\\s+");
    if (w.length < 2 || w.length > 3) return null;
    Integer month = MONTHS.get(fold(w[w.length - 2]));
    if (month == null || !w[w.length - 1].matches("\\d{2}|\\d{4}")) return null;
    int year = expandYear(Integer.parseInt(w[w.length - 1]));
    if (year < 1990 || year > 2100) return null;
    YearMonth ym = YearMonth.of(year, month);
    if (w.length == 2) return ym.atEndOfMonth();
    if (!w[0].matches("\\d{1,2}")) return null;
    int day = Integer.parseInt(w[0]);
    return day < 1 || day > ym.lengthOfMonth() ? null : ym.atDay(day);
  }

  private static int expandYear(int y) {
    return y < 100 ? 2000 + y : y;
  }

  public static ExpiryStatus classifyExpiry(LocalDate expiryDate, LocalDate today) {
    if (expiryDate == null || today == null) return ExpiryStatus.NONE;
    if (expiryDate.isBefore(today)) return ExpiryStatus.EXPIRED;
    long days = ChronoUnit.DAYS.between(today, expiryDate);
    if (days <= 30) return ExpiryStatus.EXPIRING_SOON;
    return ExpiryStatus.OK;
  }

  private static String extractAllergens(String raw) {
    LinkedHashSet<String> found = new LinkedHashSet<>();
    String text = fold(raw);
    String accented = raw.toLowerCase(TR);
    boolean cereal = false;
    for (int i = 0; i < ALLERGENS.length; i++) {
      Matcher m = ALLERGEN_PATTERNS[i].matcher(text);
      while (m.find()) {
        // "Tablo sütun başlığı" is a column, "sütün" is the milk's.
        if (m.group().startsWith("sutun") && !accented.startsWith("sütün", m.start())) continue;
        if (isNegatedAllergen(text, m.end())) continue;
        found.add(ALLERGENS[i][0]);
        cereal |= ALLERGENS[i][1].equals("gluten");
        break;
      }
    }
    if (cereal && !found.contains("gluten")) {
      // "buğday, arpa" on the label: someone avoiding gluten listens for that word.
      LinkedHashSet<String> withGluten = new LinkedHashSet<>();
      withGluten.add("gluten");
      withGluten.addAll(found);
      found = withGluten;
    }
    return found.isEmpty() ? null : String.join(", ", found);
  }

  /** Prevents false alarms on Turkish allergen-free claims ("Gluten içermez"); folded text. */
  private static boolean isNegatedAllergen(String text, int tokenEnd) {
    String tail = text.substring(tokenEnd, Math.min(text.length(), tokenEnd + 36));
    for (int i = 0; i < tail.length(); i++) {
      if (".,;\n".indexOf(tail.charAt(i)) >= 0) {
        tail = tail.substring(0, i);
        break;
      }
    }
    Matcher m = CONTAINS_OR_NOT.matcher(tail);
    return m.find() && m.group(1) != null;
  }

  private static String extractTransitOrDoor(String raw) {
    Matcher m = TRANSIT_OR_DOOR.matcher(raw);
    if (m.find()) {
      return m.group(0).trim().replaceAll("\\s+", " ");
    }
    return null;
  }

  private static String extractBanknote(String raw) {
    if (!BANKNOTE.matcher(raw).find()) return null;
    Matcher m = BANKNOTE_VALUE.matcher(raw);
    if (m.find() && !WholeNumber.pieceOnTheLeft(raw, m.start()) && !WholeNumber.pieceOnTheRight(raw, m.end())) {
      return m.group(1) + " Türk Lirası";
    }
    return null;
  }

  private static final Pattern INTENT_EXPIRY =
      OcrNumberRepair.turkish(
          "(?:\\bskt\\b|\\btett\\b|\\bstt\\b|son\\s+kullanma|tarihi\\s+geçmiş|tarihi\\s+gecmis|"
              + "bozulmuş|bozulmus)");
  private static final Pattern INTENT_DOSAGE =
      OcrNumberRepair.turkish(
          "(?:\\bdoz\\p{L}*\\b|\\bmiligram\\b|\\bmg\\b|nasıl\\s+kullanılır|nasil\\s+kullanilir|"
              + "günde\\s+kaç|gunde\\s+kac|aç\\s+mı\\s+tok\\s+mu)");
  private static final Pattern INTENT_ALLERGEN =
      OcrNumberRepair.turkish(
          "(?:alerjen|gluten|laktoz|fıstık|fistik|süt\\s+var|sut\\s+var|yumurta|içindekiler|"
              + "icindekiler)");
  private static final Pattern INTENT_PRICE =
      OcrNumberRepair.turkish(
          "(?:fiyat|tutar|kaç\\s+lira|kac\\s+lira|kaç\\s+tl|kac\\s+tl|\\bpara\\b|\\bparası\\b|"
              + "\\bparasi\\b|banknot)");
  private static final Pattern INTENT_PHONE =
      OcrNumberRepair.turkish(
          "(?:telefon|\\btel\\b|numara\\s+ara)");
  private static final Pattern INTENT_NUMBER =
      OcrNumberRepair.turkish(
          "(?:otobüs|otobus|\\bhat\\b|\\bhattı\\b|\\bhatti\\b|kapı|kapi|\\bgate\\b|peron|gişe|"
              + "gise|\\bkat\\b|\\bkatta\\b|daire)");
  private static final Pattern INTENT_SUMMARY =
      OcrNumberRepair.turkish("(?:özet|ozet|kısaca|kisaca)");
  private static final Pattern INTENT_COLOR =
      OcrNumberRepair.turkish("(?:\\brenk\\p{L}*\\b|\\brengi\\b)");
  private static final Pattern INTENT_LIGHT =
      OcrNumberRepair.turkish("(?:ışık|ışığ|isik|karanlık|aydınlık)");

  /** "Bundan ne kadar içeyim?", "Çocuğa kaç damla verilir?": neither a price nor a distance. */
  static boolean asksHowMuchToTake(String question) {
    return LabelPatterns.DOSE_QUESTION.matcher(fold(question)).find();
  }

  /** Classifies a Turkish user question into the canonical intent matching services/ocr. */
  public static QuestionIntent detectIntent(String question) {
    if (question == null || question.trim().isEmpty()) return QuestionIntent.FULL;
    String s = question.toLowerCase(TR);
    if (INTENT_EXPIRY.matcher(s).find()) return QuestionIntent.EXPIRY;
    if (INTENT_DOSAGE.matcher(s).find() || asksHowMuchToTake(s)) return QuestionIntent.DOSAGE;
    if (INTENT_ALLERGEN.matcher(s).find()) return QuestionIntent.ALLERGEN;
    if (INTENT_PRICE.matcher(s).find()) return QuestionIntent.PRICE;
    if (INTENT_PHONE.matcher(s).find()) return QuestionIntent.PHONE;
    if (INTENT_NUMBER.matcher(s).find()) return QuestionIntent.NUMBER;
    if (INTENT_SUMMARY.matcher(s).find()) return QuestionIntent.SUMMARY;
    if (INTENT_COLOR.matcher(s).find()) return QuestionIntent.COLOR;
    if (INTENT_LIGHT.matcher(s).find()) return QuestionIntent.LIGHT;
    return QuestionIntent.FULL;
  }

  /** Formats OCR text for speech; when smartMode is true, leads with critical daily highlights. */
  public static String formatForSpeech(String raw, boolean smartMode) {
    return formatForSpeech(raw, smartMode, LocalDate.now());
  }

  public static String formatForSpeech(String raw, boolean smartMode, LocalDate today) {
    Analysis a = analyze(raw, today);
    return lead(readable(raw), a, smartMode);
  }

  /** A cut year or a split dose in the text itself is not read out either. */
  static String readable(String raw) {
    String text = prepared(raw), masked = withholdDoubts(text);
    return masked.equals(text) ? raw : masked;
  }

  private static String lead(String raw, Analysis a, boolean smartMode) {
    String clean = SpeechChunker.normalizeForSpeech(raw);
    String lead = smartMode ? a.leadSummary() : "";
    return lead.isEmpty() || clean.isEmpty() ? clean : lead + " " + clean;
  }

  /**
   * Produces a fast direct-answer sentence for a specific user question or intent, adapted to
   * {@link UserProfile}, so the answer is heard in the very first sentence without waiting through
   * the full label.
   */
  public static String answerQuestion(
      String raw, QuestionIntent intent, UserProfile profile, LocalDate today) {
    Analysis a = analyze(raw, today);
    return answer(readable(raw), a, intent, profile, true);
  }

  /**
   * As {@link #answerQuestion(String, QuestionIntent, UserProfile, LocalDate)} from an analysis
   * that {@link CriticalValueLock} has already checked: an unconfirmed value is said to be
   * unconfirmed, never spoken. {@code smartMode} only matters for whole-text reads.
   */
  static String answer(
      String raw, Analysis a, QuestionIntent intent, UserProfile profile, boolean smartMode) {
    String clean = SpeechChunker.normalizeForSpeech(raw);
    if (clean.isEmpty()) return "";
    QuestionIntent q = intent == null ? QuestionIntent.FULL : intent;
    UserProfile p = profile == null ? UserProfile.STANDARD : profile;
    Field asked = Field.of(q);
    if (asked != null && a.uncertain.contains(asked)) return unsure(EnumSet.of(asked), p);
    boolean terse = p == UserProfile.EXPERT;
    boolean kid = p == UserProfile.CHILD;

    switch (q) {
      case EXPIRY:
        if (a.expiry == null && LabelValues.dateOfUnknownKind(prepared(raw)))
          return "Bir tarih gördüm ama etiketini tanıyamadım; son kullanma tarihi olup olmadığını bilmiyorum.";
        if (a.expiry == null) {
          return kid
              ? "Burada son kullanma tarihi göremedim. Kutuyu biraz çevir."
              : terse
                  ? "SKT yok."
                  : "Bu metinde son kullanma tarihi bulunamadı. Kutuyu biraz çevirip tekrar dene.";
        }
        if (a.isExpired()) {
          return kid
              ? "Dikkat! Bunun tarihi geçmiş: " + a.expiry + ". Kullanma."
              : terse
                  ? "SKT geçmiş: " + a.expiry + "."
                  : "Dikkat! Son kullanma tarihi geçmiş: " + a.expiry + ". Kullanmayın.";
        }
        if (a.isExpiringSoon()) {
          return terse
              ? "SKT yaklaşıyor: " + a.expiry + "."
              : "Uyarı: Son kullanma tarihi yaklaşıyor: " + a.expiry + ".";
        }
        return terse
            ? "SKT " + a.expiry + "."
            : "Son kullanma tarihi " + a.expiry + ". Tarihi geçerli.";

      case PRICE:
        if (a.banknote != null) {
          return terse ? a.banknote + "." : "Bu " + a.banknote + " banknotu.";
        }
        if (a.price != null) {
          String value = terse ? a.price + "." : "Tutar " + a.price + ".";
          if (!separatorLost(a.price)) return value;
          return value
              + (terse
                  ? " Virgül görünmedi."
                  : " Kuruş virgülü görünmedi; virgül silinmişse tutar daha küçüktür.");
        }
        return terse ? "Fiyat bulunamadı." : "Bu metinde fiyat veya tutar bulunamadı.";

      case DOSAGE:
        if (a.dosage != null) {
          String rest = a.uncertain.contains(Field.USAGE) ? " " + usageUnsure(p) : moreOnTheLabel(a, p);
          String warn =
              a.isExpired() ? " Dikkat, son kullanma tarihi geçmiş: " + a.expiry + "." : "";
          return (a.strengthUnread ? STRENGTH_NOTE + " " : "") + (terse ? "Dozaj: " + a.dosage + "." : "Dozaj bilgisi: " + a.dosage + ".") + rest + warn;
        }
        return (terse
            ? "Dozaj bulunamadı."
            : "Bu metinde dozaj bilgisi bulunamadı. Kutu veya prospektüsü tekrar okut.")
            + (a.uncertain.contains(Field.REST) || LabelValues.unknownLine(prepared(raw)) ? restNote(p) : "");

      case ALLERGEN:
        if (a.allergens != null) {
          return kid
              ? "Dikkat! İçinde şunlar var: " + a.allergens + "."
              : "Alerjen uyarısı: " + a.allergens + ".";
        }
        return terse
            ? "Alerjen kelimesi yok."
            : "Metinde bilinen alerjen kelimesi görülmedi; yine de içindekiler kısmını kontrol et.";

      case PHONE:
        if (a.phone != null) return terse ? a.phone + "." : "Telefon numarası " + a.phone + ".";
        return terse ? "Telefon yok." : "Bu metinde telefon numarası bulunamadı.";

      case NUMBER:
        if (a.transitOrDoor != null) {
          return terse ? a.transitOrDoor + "." : "Bulunan numara: " + a.transitOrDoor + ".";
        }
        return terse ? "Numara yok." : "Otobüs, kapı veya adres numarası bulunamadı.";

      case SUMMARY:
        return summarize(raw, a, p);

      case FULL:
      default:
        // "Bir satır (emin değilim)" is heard in its place; the reason stands at the end, as on the server.
        return lead(raw, a, smartMode)
            + (!raw.contains(LabelValues.WITHHELD_LINE) ? ""
                : kid ? " En az bir satırı doğrulayamadım, söylemiyorum. Bir büyüğüne sor."
                    : " En az bir satırı doğrulayamadım, söylemiyorum.");
    }
  }

  /** "Son kullanma tarihi ve fiyat": the fields in a sentence. */
  private static String names(Set<Field> fields) {
    StringBuilder sb = new StringBuilder();
    int i = 0;
    for (Field f : fields) {
      if (i > 0) sb.append(i == fields.size() - 1 ? " ve " : ", ");
      sb.append(f.turkish);
      i++;
    }
    return sb.toString();
  }

  /** The value is there but two frames did not read it the same: say so, and what to do. */
  static String unsure(Set<Field> fields, UserProfile profile) {
    String what = names(fields);
    UserProfile p = profile == null ? UserProfile.STANDARD : profile;
    String start = what.substring(0, 1).toUpperCase(TR) + what.substring(1);
    switch (p) {
      case EXPERT:
        return start + ": emin değilim.";
      case CHILD:
        return start + " net görünmedi, yanlış söylemek istemem. Biraz yaklaştırıp sabit tut ya da bir büyüğüne sor.";
      case SENIOR:
        return "Emin olamadım: " + what + " net okunmadı, bu yüzden söylemiyorum."
            + " Işığı artırın, sabit tutun ve tekrar deneyin.";
      case STANDARD:
      default:
        return "Emin olamadım: " + what + " net okunmadı, bu yüzden söylemiyorum."
            + " Işığı artır, sabit tut ve tekrar dene.";
    }
  }

  /** After the strength: how to take it was seen and not understood. The server says the same. */
  private static String usageUnsure(UserProfile profile) {
    if (profile == UserProfile.CHILD) return "Nasıl kullanılacağını tam okuyamadım. Bir büyüğüne sor.";
    if (profile == UserProfile.EXPERT) return "Kullanım şekli doğrulanamadı.";
    return "Kullanım şeklini doğrulayamadım, bu yüzden söylemiyorum.";
  }

  /** After the dose, or in a summary: lines of the label that are not in it. The server says the same. */
  private static String moreOnTheLabel(Analysis a, UserProfile profile) {
    return a.uncertain.contains(Field.REST) ? restNote(profile) : "";
  }

  private static String restNote(UserProfile profile) {
    if (profile == UserProfile.CHILD) return " Etikette başka uyarılar da var. Bir büyüğüne sor.";
    if (profile == UserProfile.EXPERT) return " Etikette başka uyarı var: 'hepsini oku'.";
    return " Etikette başka uyarılar da var; tamamı için 'hepsini oku' "
        + (profile == UserProfile.SENIOR ? "deyin." : "de.");
  }

  /** While the second frame is awaited. */
  static String confirming(Field field, UserProfile profile) {
    if (profile == UserProfile.EXPERT) return "Doğruluyorum, sabit tut.";
    return field.turkish.substring(0, 1).toUpperCase(TR) + field.turkish.substring(1)
        + (profile == UserProfile.SENIOR ? " göründü, doğruluyorum. Sabit tutun." : " göründü, doğruluyorum. Sabit tut.");
  }

  /** Text is in view, the asked value is not on this side of the box. */
  static String turnHint(Field field, UserProfile profile) {
    if (profile == UserProfile.EXPERT) return field.turkish.substring(0, 1).toUpperCase(TR) + field.turkish.substring(1) + " yok; çevir.";
    return "Burada " + field.turkish + " görmedim."
        + (profile == UserProfile.SENIOR ? " Kutuyu ya da kamerayı yavaşça çevirin." : " Kutuyu ya da kamerayı yavaşça çevir.");
  }

  public static String answerQuestion(String raw, String question, UserProfile profile) {
    return answerQuestion(raw, detectIntent(question), profile, LocalDate.now());
  }

  public static String summarize(String raw, UserProfile profile) {
    Analysis a = analyze(raw, LocalDate.now());
    return summarize(readable(raw), a, profile);
  }

  private static String summarize(String raw, Analysis a, UserProfile profile) {
    String clean = SpeechChunker.normalizeForSpeech(raw);
    if (clean.isEmpty()) return "";
    List<String> chunks = SpeechChunker.splitForLowLatency(clean, 140);
    String firstLine = chunks.isEmpty() ? clean : chunks.get(0);
    String lead = a.leadSummary();
    String more = moreOnTheLabel(a, profile);
    if (!lead.isEmpty()) {
      if (profile == UserProfile.EXPERT) return lead + more;
      if (firstLine.length() > 90) firstLine = firstLine.substring(0, 88).trim() + ".";
      return lead + " " + firstLine + more;
    }
    return firstLine + more;
  }

  private SmartTextAnalyzer() {}
}
