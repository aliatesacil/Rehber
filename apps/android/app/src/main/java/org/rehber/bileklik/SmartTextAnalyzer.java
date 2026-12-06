package org.rehber.bileklik;

import java.time.LocalDate;
import java.time.YearMonth;
import java.time.temporal.ChronoUnit;
import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Pure-Java Turkish smart label extractor and direct question-answering router for blind users.
 * Surfaces critical daily facts (expired/expiring SKT/TETT warnings, medicine dosage, receipt
 * total/price, Turkish banknotes, allergens, bus/gate/door numbers, phone numbers) in the first
 * sentence of speech instead of waiting through long ingredients or headers.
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

  private static final Pattern EXPIRY =
      Pattern.compile(
          "(?:S\\.?\\s*K\\.?\\s*T\\.?|T\\.?\\s*E\\.?\\s*T\\.?\\s*T\\.?|S\\.?\\s*T\\.?\\s*T\\.?|"
              + "EXP(?:IRY)?|SON\\s+KULLANMA(?:\\s+TAR[İI]H[İI])?|TÜKET[İI]M\\s+TAR[İI]H[İI])"
              + "\\s*[:.\\-]?\\s*"
              + "(\\d{1,2}[./\\-]\\d{1,2}[./\\-]\\d{2,4}|\\d{1,2}[./\\-]\\d{2,4}|"
              + "\\d{4}[./\\-]\\d{1,2}(?:[./\\-]\\d{1,2})?)",
          Pattern.CASE_INSENSITIVE | Pattern.UNICODE_CASE);

  private static final Pattern TOTAL_PRICE =
      Pattern.compile(
          "(?:GENEL\\s+TOPLAM|TOPLAM|TUTAR|ÖDENECEK|F[İI]YAT)\\s*[:.\\-]?\\s*"
              + "(?:₺|TL)?\\s*(\\d{1,3}(?:[.,]\\d{3})*(?:[.,]\\d{1,2})?|\\d+(?:[.,]\\d{1,2})?)"
              + "\\s*(?:₺|TL)?",
          Pattern.CASE_INSENSITIVE | Pattern.UNICODE_CASE);

  private static final Pattern CURRENCY =
      Pattern.compile(
          "(?:(?:₺|TL)\\s*(\\d{1,3}(?:[.,]\\d{3})*(?:[.,]\\d{1,2})?|\\d+(?:[.,]\\d{1,2})?)|"
              + "(\\d{1,3}(?:[.,]\\d{3})*(?:[.,]\\d{1,2})?|\\d+(?:[.,]\\d{1,2})?)\\s*(?:₺|TL(?![\\p{L}])))",
          Pattern.CASE_INSENSITIVE | Pattern.UNICODE_CASE);

  private static final Pattern PHONE =
      Pattern.compile(
          "(?<!\\d)(?:\\+?90[\\s\\-]?)?(?:0?\\s?[2-58]\\d{2}[\\s\\-]?\\d{3}[\\s\\-]?\\d{2}[\\s\\-]?\\d{2}"
              + "|444[\\s\\-]?\\d[\\s\\-]?\\d{3})(?!\\d)");

  private static final Pattern DOSAGE_STRENGTH =
      Pattern.compile(
          "(?<!\\d)(\\d+(?:[.,]\\d+)?\\s*(?:mg|mcg|µg|ml|gr|g|IU)(?:\\s*/\\s*\\d*\\s*(?:ml|g))?)(?![\\p{L}])",
          Pattern.CASE_INSENSITIVE | Pattern.UNICODE_CASE);

  private static final Pattern DOSAGE_SCHEDULE =
      Pattern.compile(
          "((?:günde|gunde)\\s+\\d+\\s*(?:kez|kere|defa|tablet|kapsül|ölçek|damla)|"
              + "\\b\\d\\s*[xX×]\\s*\\d\\b|"
              + "\\b(?:aç|tok)\\s+karnına\\b|"
              + "\\bsabah\\s+(?:öğle\\s+)?akşam\\b)",
          Pattern.CASE_INSENSITIVE | Pattern.UNICODE_CASE);

  private static final Pattern TRANSIT_OR_DOOR =
      Pattern.compile(
          "(?:(?:hat|otobüs|otobus|kapı|kapi|gate|peron|gişe|gise|kat|daire|oda|no|numara)\\s*[:.\\-]?\\s*"
              + "([A-ZÇĞİÖŞÜ]?\\d{1,4}[A-ZÇĞİÖŞÜ]{0,3}|[A-Z]\\d{1,3}))",
          Pattern.CASE_INSENSITIVE | Pattern.UNICODE_CASE);

  private static final Pattern BANKNOTE =
      Pattern.compile(
          "(?:TÜRK[İI]YE\\s+CUMHUR[İI]YET\\s+MERKEZ\\s+BANKASI|TÜRK\\s+L[İI]RASI|TCMB)",
          Pattern.CASE_INSENSITIVE | Pattern.UNICODE_CASE);

  private static final Pattern BANKNOTE_VALUE =
      Pattern.compile("(?<!\\d)(200|100|50|20|10|5)(?!\\d)");

  private static final String[][] ALLERGEN_PATTERNS = {
    {"gluten", "gluten"},
    {"buğday", "buğday"},
    {"bugday", "buğday"},
    {"laktoz", "laktoz"},
    {"süt", "süt"},
    {"sut tozu", "süt"},
    {"peynir altı suyu", "süt"},
    {"yer fıstığı", "yer fıstığı"},
    {"yer fistigi", "yer fıstığı"},
    {"fıstık", "fıstık"},
    {"fistik", "fıstık"},
    {"fındık", "fındık"},
    {"findik", "fındık"},
    {"badem", "badem"},
    {"ceviz", "ceviz"},
    {"yumurta", "yumurta"},
    {"soya", "soya"},
    {"susam", "susam"},
    {"balık", "balık"},
    {"kabuklu", "kabuklu deniz ürünü"},
    {"hardal", "hardal"},
    {"kereviz", "kereviz"},
    {"kükürt dioksit", "sülfit"},
    {"sülfit", "sülfit"}
  };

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

    Analysis(
        String expiry,
        LocalDate expiryDate,
        ExpiryStatus expiryStatus,
        String price,
        String phone,
        String dosage,
        String allergens,
        String transitOrDoor,
        String banknote) {
      this.expiry = expiry;
      this.expiryDate = expiryDate;
      this.expiryStatus = expiryStatus == null ? ExpiryStatus.NONE : expiryStatus;
      this.price = price;
      this.phone = phone;
      this.dosage = dosage;
      this.allergens = allergens;
      this.transitOrDoor = transitOrDoor;
      this.banknote = banknote;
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

    public String leadSummary() {
      if (!hasHighlights()) return "";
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
      if (price != null) details.append(" Tutar ").append(price).append('.');
      if (banknote != null) details.append(" Banknot ").append(banknote).append('.');
      if (phone != null) details.append(" Telefon ").append(phone).append('.');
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
      return sb.toString().trim();
    }
  }

  public static Analysis analyze(String raw) {
    return analyze(raw, LocalDate.now());
  }

  public static Analysis analyze(String raw, LocalDate today) {
    if (raw == null || raw.trim().isEmpty()) {
      return new Analysis(null, null, ExpiryStatus.NONE, null, null, null, null, null, null);
    }
    LocalDate refDate = today == null ? LocalDate.now() : today;
    String expiry = null;
    LocalDate expiryDate = null;
    ExpiryStatus expiryStatus = ExpiryStatus.NONE;
    Matcher m = EXPIRY.matcher(raw);
    if (m.find()) {
      expiry = m.group(1).trim();
      expiryDate = parseExpiryDate(expiry);
      expiryStatus = classifyExpiry(expiryDate, refDate);
    }

    String price = null;
    Matcher tm = TOTAL_PRICE.matcher(raw);
    if (tm.find()) {
      price = tm.group(1).trim() + " TL";
    } else {
      Matcher cm = CURRENCY.matcher(raw);
      if (cm.find()) {
        String amount = cm.group(1) != null ? cm.group(1) : cm.group(2);
        if (amount != null && !amount.trim().isEmpty()) price = amount.trim() + " TL";
      }
    }

    String phone = null;
    Matcher pm = PHONE.matcher(raw);
    if (pm.find()) phone = pm.group(0).trim().replaceAll("\\s+", " ");

    String dosage = extractDosage(raw);
    String allergens = extractAllergens(raw);
    String transitOrDoor = extractTransitOrDoor(raw);
    String banknote = extractBanknote(raw);

    return new Analysis(
        expiry, expiryDate, expiryStatus, price, phone, dosage, allergens, transitOrDoor, banknote);
  }

  /**
   * Parses common Turkish medicine/food expiry formats (DD.MM.YYYY, MM.YYYY, YYYY-MM-DD, DD/MM/YY).
   * Month-only dates resolve to the last calendar day of that month per standard labeling rules.
   */
  public static LocalDate parseExpiryDate(String rawDate) {
    if (rawDate == null || rawDate.trim().isEmpty()) return null;
    String[] parts = rawDate.trim().split("[./\\-]");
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
        if (month < 1 || month > 12 || year < 1990 || year > 2150) return null;
        return YearMonth.of(year, month).atEndOfMonth();
      }
      if (parts.length == 3) {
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
        if (month < 1 || month > 12 || year < 1990 || year > 2150) return null;
        YearMonth ym = YearMonth.of(year, month);
        if (day < 1 || day > ym.lengthOfMonth()) return null;
        return LocalDate.of(year, month, day);
      }
    } catch (RuntimeException ignored) {
      return null;
    }
    return null;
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

  private static String extractDosage(String raw) {
    List<String> parts = new ArrayList<>();
    Matcher sm = DOSAGE_STRENGTH.matcher(raw);
    if (sm.find()) parts.add(sm.group(1).trim().replaceAll("\\s+", " "));
    Matcher sch = DOSAGE_SCHEDULE.matcher(raw);
    if (sch.find()) {
      String s = sch.group(1).trim().replaceAll("\\s+", " ");
      if (!parts.contains(s)) parts.add(s);
    }
    return parts.isEmpty() ? null : String.join(", ", parts);
  }

  private static String extractAllergens(String raw) {
    String lower = raw.toLowerCase(TR);
    LinkedHashSet<String> found = new LinkedHashSet<>();
    for (String[] pair : ALLERGEN_PATTERNS) {
      if (containsAllergenToken(lower, pair[0])) {
        found.add(pair[1]);
      }
    }
    return found.isEmpty() ? null : String.join(", ", found);
  }

  private static boolean containsAllergenToken(String text, String token) {
    int idx = text.indexOf(token);
    while (idx >= 0) {
      boolean leftOk = idx == 0 || !Character.isLetter(text.charAt(idx - 1));
      int end = idx + token.length();
      boolean rightOk = isRightBoundaryOk(text, token, end);
      if (leftOk && rightOk && !isNegatedAllergen(text, end)) return true;
      idx = text.indexOf(token, idx + 1);
    }
    return false;
  }

  private static boolean isRightBoundaryOk(String text, String token, int end) {
    if (end >= text.length() || !Character.isLetter(text.charAt(end))) return true;
    if (token.length() >= 4) return true;
    // Short Turkish allergen root ("süt"): allow inflections like "sütlü", "sütün", "sütten",
    // "sütle", "sütü", while rejecting unrelated words such as "sütun".
    if ("süt".equals(token)) {
      String tail = text.substring(end);
      if (tail.startsWith("un")) return false;
      return tail.startsWith("lü")
          || tail.startsWith("lu")
          || tail.startsWith("ün")
          || tail.startsWith("ten")
          || tail.startsWith("te")
          || tail.startsWith("le")
          || tail.startsWith("ü")
          || tail.startsWith("e");
    }
    return false;
  }

  /** Prevents false alarms on Turkish allergen-free claims ("Gluten içermez", "Laktozsuz"). */
  private static boolean isNegatedAllergen(String lowerText, int tokenEnd) {
    if (tokenEnd >= lowerText.length()) return false;
    int windowEnd = Math.min(lowerText.length(), tokenEnd + 36);
    String tail = lowerText.substring(tokenEnd, windowEnd);
    if (tail.startsWith("siz")
        || tail.startsWith("sız")
        || tail.startsWith("suz")
        || tail.startsWith("süz")) {
      return true;
    }
    int stop = tail.indexOf('.');
    int comma = tail.indexOf(',');
    int nl = tail.indexOf('\n');
    int cut = tail.length();
    if (stop >= 0 && stop < cut) cut = stop;
    if (comma >= 0 && comma < cut) cut = comma;
    if (nl >= 0 && nl < cut) cut = nl;
    String clause = tail.substring(0, cut);
    return clause.contains("içermez")
        || clause.contains("icermez")
        || clause.contains("içermemektedir")
        || clause.contains("icermemektedir")
        || clause.contains("içermiyor")
        || clause.contains("icermiyor")
        || clause.contains("yoktur")
        || clause.contains("bulunmaz")
        || clause.contains("bulunmamaktadır")
        || clause.contains("bulunmamaktadir")
        || clause.contains("bulunmamakta")
        || clause.contains("free");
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
    if (m.find()) {
      return m.group(1) + " Türk Lirası";
    }
    return null;
  }

  private static final Pattern INTENT_EXPIRY =
      Pattern.compile(
          "(?:\\bskt\\b|\\btett\\b|\\bstt\\b|son\\s+kullanma|tarihi\\s+geçmiş|tarihi\\s+gecmis|"
              + "bozulmuş|bozulmus)",
          Pattern.CASE_INSENSITIVE | Pattern.UNICODE_CASE);
  private static final Pattern INTENT_DOSAGE =
      Pattern.compile(
          "(?:\\bdoz\\p{L}*\\b|\\bmiligram\\b|\\bmg\\b|nasıl\\s+kullanılır|nasil\\s+kullanilir|"
              + "günde\\s+kaç|gunde\\s+kac|aç\\s+mı\\s+tok\\s+mu)",
          Pattern.CASE_INSENSITIVE | Pattern.UNICODE_CASE);
  private static final Pattern INTENT_ALLERGEN =
      Pattern.compile(
          "(?:alerjen|gluten|laktoz|fıstık|fistik|süt\\s+var|sut\\s+var|yumurta|içindekiler|"
              + "icindekiler)",
          Pattern.CASE_INSENSITIVE | Pattern.UNICODE_CASE);
  private static final Pattern INTENT_PRICE =
      Pattern.compile(
          "(?:fiyat|tutar|kaç\\s+lira|kac\\s+lira|kaç\\s+tl|kac\\s+tl|\\bpara\\b|\\bparası\\b|"
              + "\\bparasi\\b|banknot)",
          Pattern.CASE_INSENSITIVE | Pattern.UNICODE_CASE);
  private static final Pattern INTENT_PHONE =
      Pattern.compile(
          "(?:telefon|\\btel\\b|numara\\s+ara)",
          Pattern.CASE_INSENSITIVE | Pattern.UNICODE_CASE);
  private static final Pattern INTENT_NUMBER =
      Pattern.compile(
          "(?:otobüs|otobus|\\bhat\\b|\\bhattı\\b|\\bhatti\\b|kapı|kapi|\\bgate\\b|peron|gişe|"
              + "gise|\\bkat\\b|\\bkatta\\b|daire)",
          Pattern.CASE_INSENSITIVE | Pattern.UNICODE_CASE);
  private static final Pattern INTENT_SUMMARY =
      Pattern.compile("(?:özet|ozet|kısaca|kisaca)", Pattern.CASE_INSENSITIVE | Pattern.UNICODE_CASE);
  private static final Pattern INTENT_COLOR =
      Pattern.compile("(?:\\brenk\\p{L}*\\b|\\brengi\\b)", Pattern.CASE_INSENSITIVE | Pattern.UNICODE_CASE);
  private static final Pattern INTENT_LIGHT =
      Pattern.compile("(?:ışık|ışığ|isik|karanlık|aydınlık)", Pattern.CASE_INSENSITIVE | Pattern.UNICODE_CASE);

  /** Classifies a Turkish user question into the canonical intent matching services/ocr. */
  public static QuestionIntent detectIntent(String question) {
    if (question == null || question.trim().isEmpty()) return QuestionIntent.FULL;
    String s = question.toLowerCase(TR);
    if (INTENT_EXPIRY.matcher(s).find()) return QuestionIntent.EXPIRY;
    if (INTENT_DOSAGE.matcher(s).find()) return QuestionIntent.DOSAGE;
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
    String clean = SpeechChunker.normalizeForSpeech(raw);
    if (!smartMode || clean.isEmpty()) return clean;
    Analysis a = analyze(raw, today);
    if (!a.hasHighlights()) return clean;
    return a.leadSummary() + " " + clean;
  }

  /**
   * Produces a fast direct-answer sentence for a specific user question or intent, adapted to
   * {@link UserProfile}, so the answer is heard in the very first sentence without waiting through
   * the full label.
   */
  public static String answerQuestion(
      String raw, QuestionIntent intent, UserProfile profile, LocalDate today) {
    String clean = SpeechChunker.normalizeForSpeech(raw);
    if (clean.isEmpty()) return "";
    QuestionIntent q = intent == null ? QuestionIntent.FULL : intent;
    UserProfile p = profile == null ? UserProfile.STANDARD : profile;
    Analysis a = analyze(raw, today);
    boolean terse = p == UserProfile.EXPERT;
    boolean kid = p == UserProfile.CHILD;

    switch (q) {
      case EXPIRY:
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
          return terse ? a.price + "." : "Tutar " + a.price + ".";
        }
        return terse ? "Fiyat bulunamadı." : "Bu metinde fiyat veya tutar bulunamadı.";

      case DOSAGE:
        if (a.dosage != null) {
          String warn =
              a.isExpired() ? " Dikkat, son kullanma tarihi geçmiş: " + a.expiry + "." : "";
          return (terse ? "Dozaj: " + a.dosage + "." : "Dozaj bilgisi: " + a.dosage + ".") + warn;
        }
        return terse
            ? "Dozaj bulunamadı."
            : "Bu metinde dozaj bilgisi bulunamadı. Kutu veya prospektüsü tekrar okut.";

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
        return formatForSpeech(raw, true, today);
    }
  }

  public static String answerQuestion(String raw, String question, UserProfile profile) {
    return answerQuestion(raw, detectIntent(question), profile, LocalDate.now());
  }

  public static String summarize(String raw, UserProfile profile) {
    return summarize(raw, analyze(raw, LocalDate.now()), profile);
  }

  private static String summarize(String raw, Analysis a, UserProfile profile) {
    String clean = SpeechChunker.normalizeForSpeech(raw);
    if (clean.isEmpty()) return "";
    List<String> chunks = SpeechChunker.splitForLowLatency(clean, 140);
    String firstLine = chunks.isEmpty() ? clean : chunks.get(0);
    if (a.hasHighlights()) {
      String lead = a.leadSummary();
      if (profile == UserProfile.EXPERT) return lead;
      if (firstLine.length() > 90) firstLine = firstLine.substring(0, 88).trim() + ".";
      return lead + " " + firstLine;
    }
    return firstLine;
  }

  private SmartTextAnalyzer() {}
}
