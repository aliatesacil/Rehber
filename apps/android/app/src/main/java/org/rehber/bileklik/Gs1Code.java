package org.rehber.bileklik;

import java.time.LocalDate;
import java.time.YearMonth;
import java.time.temporal.ChronoUnit;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * GS1 barcodes, the Turkish drug-tracking (İTS) DataMatrix and TR Karekod payment codes. Java twin
 * of {@code services/ocr/gs1.py}; both are tested against the same payloads.
 *
 * <p>Every medicine box sold in Türkiye carries an İTS GS1 DataMatrix: GTIN (AI 01), serial (21),
 * expiry (17, YYMMDD) and lot (10). Read from the code the expiry date is exact, so nothing here
 * guesses: a lot or serial without its FNC1 separator in front of more data is never split (the
 * expiry is then "not safely separable"), check digits are verified and a TR Karekod whose CRC-16
 * does not match is reported as possibly tampered. Pure Java, unit-tested.
 */
public final class Gs1Code {
  public static final char GS = '\u001d';
  static final int EXPIRING_SOON_DAYS = 30;

  private static final String[] SYMBOLOGY = {
    "]d2", "]C1", "]Q3", "]e0", "]J1", "]d1", "]Q1", "]E0", "]E4", "]E3"
  };
  private static final String[] GS1_SYMBOLOGY = {"]d2", "]C1", "]Q3", "]e0", "]J1"};
  public static final String EAN13_PREFIX = "]E0";
  public static final String EAN8_PREFIX = "]E4";

  private static final Map<String, Integer> PREDEFINED_TOTAL = new HashMap<>();
  private static final Map<String, Integer> VARIABLE = new HashMap<>();
  private static final Map<String, String> NAMES = new HashMap<>();

  static {
    String[][] fixed = {
      {"00", "20"}, {"01", "16"}, {"02", "16"}, {"03", "16"}, {"04", "18"}, {"11", "8"}, {"12", "8"},
      {"13", "8"}, {"14", "8"}, {"15", "8"}, {"16", "8"}, {"17", "8"}, {"18", "8"}, {"19", "8"},
      {"20", "4"}, {"31", "10"}, {"32", "10"}, {"33", "10"}, {"34", "10"}, {"35", "10"}, {"36", "10"},
      {"41", "16"}
    };
    for (String[] f : fixed) PREDEFINED_TOTAL.put(f[0], Integer.parseInt(f[1]));
    String[][] variable = {
      {"10", "20"}, {"21", "20"}, {"22", "20"}, {"30", "8"}, {"37", "8"}, {"240", "30"}, {"241", "30"},
      {"250", "30"}, {"251", "30"}, {"400", "30"}, {"401", "30"}, {"403", "30"}, {"710", "20"},
      {"711", "20"}, {"712", "20"}, {"713", "20"}, {"714", "20"}, {"715", "20"}, {"91", "90"},
      {"92", "90"}, {"93", "90"}, {"94", "90"}, {"95", "90"}, {"96", "90"}, {"97", "90"}, {"98", "90"},
      {"99", "90"}
    };
    for (String[] v : variable) VARIABLE.put(v[0], Integer.parseInt(v[1]));
    NAMES.put("01", "gtin");
    NAMES.put("10", "lot");
    NAMES.put("11", "production_date");
    NAMES.put("15", "best_before");
    NAMES.put("17", "expiry");
    NAMES.put("21", "serial");
  }

  private static final Pattern HRI = Pattern.compile("\\((\\d{2,4})\\)");
  private static final Pattern EMBEDDED_DATE =
      Pattern.compile("1[157]\\d{2}(?:0[1-9]|1[0-2])(?:[0-2]\\d|3[01])");
  private static final Pattern AMOUNT = Pattern.compile("\\d+(\\.\\d{1,2})?");

  private Gs1Code() {}

  /** Parsed GS1 element string. Unknown fields stay out; {@code ambiguous} means "stop trusting here". */
  public static final class Fields {
    public final List<String[]> elements = new ArrayList<>();
    public String gtin, lot, serial, expiryRaw, bestBeforeRaw;
    public LocalDate expiry, bestBefore;
    public boolean gtinOk = true, ambiguous, openTail, its;
  }

  /** EMVCo merchant-presented QR (TR Karekod). */
  public static final class Payment {
    public boolean valid, crcOk, dynamic;
    public String merchant = "", city = "", amount = "", currency = "";
  }

  // ------------------------------------------------------------------ check digits & dates
  static boolean checkDigitOk(String digits) {
    if (digits == null || digits.length() < 2 || !digits.chars().allMatch(Character::isDigit)) {
      return false;
    }
    int total = 0;
    for (int i = digits.length() - 2, k = 0; i >= 0; i--, k++) {
      total += (digits.charAt(i) - '0') * (k % 2 == 0 ? 3 : 1);
    }
    return (10 - total % 10) % 10 == digits.charAt(digits.length() - 1) - '0';
  }

  /** YYMMDD with the GS1 century rule (§7.12); DD=00 is the month's last day; null if invalid. */
  static LocalDate gs1Date(String yymmdd, LocalDate today) {
    if (yymmdd == null || yymmdd.length() != 6 || !yymmdd.chars().allMatch(Character::isDigit)) {
      return null;
    }
    int yy = Integer.parseInt(yymmdd.substring(0, 2));
    int mm = Integer.parseInt(yymmdd.substring(2, 4));
    int dd = Integer.parseInt(yymmdd.substring(4));
    if (mm < 1 || mm > 12) return null;
    int century = today.getYear() / 100 * 100;
    int diff = yy - today.getYear() % 100;
    if (diff >= 51 && diff <= 99) century -= 100;
    else if (diff >= -99 && diff <= -50) century += 100;
    int year = century + yy;
    int last = YearMonth.of(year, mm).lengthOfMonth();
    if (dd == 0) dd = last;
    if (dd < 1 || dd > last) return null;
    return LocalDate.of(year, mm, dd);
  }

  // ------------------------------------------------------------------ GS1 element strings
  private static String clean(String raw) {
    if (raw == null) return "";
    String s = raw.replace("<GS>", String.valueOf(GS));
    int a = 0, b = s.length();
    while (a < b && " \t\r\n".indexOf(s.charAt(a)) >= 0) a++;
    while (b > a && " \t\r\n".indexOf(s.charAt(b - 1)) >= 0) b--;
    return s.substring(a, b);
  }

  private static String[] stripSymbology(String s) {
    for (String p : SYMBOLOGY) if (s.startsWith(p)) return new String[] {s.substring(p.length()), p};
    return new String[] {s, ""};
  }

  private static boolean isGs1Symbology(String prefix) {
    for (String p : GS1_SYMBOLOGY) if (p.equals(prefix)) return true;
    return false;
  }

  static boolean looksLikeGs1(String raw) {
    String s = clean(raw);
    if (s.isEmpty()) return false;
    String[] split = stripSymbology(s);
    String body = split[0];
    if (isGs1Symbology(split[1]) || body.charAt(0) == GS) return true;
    if (HRI.matcher(body).lookingAt()) return true;
    if (body.length() < 16 || !(body.startsWith("01") || body.startsWith("02"))) return false;
    String gtin = body.substring(2, 16);
    if (!gtin.chars().allMatch(Character::isDigit) || !checkDigitOk(gtin)) return false;
    if (body.length() == 16 || body.indexOf(GS) >= 0) return true;
    String next = body.substring(16, Math.min(18, body.length()));
    return next.equals("10") || next.equals("11") || next.equals("15") || next.equals("17")
        || next.equals("21") || next.equals("30");
  }

  /** Parse a GS1 element string; null when the payload is not GS1 data. */
  public static Fields parse(String raw, LocalDate today) {
    String s = clean(raw);
    if (!looksLikeGs1(s)) return null;
    String body = stripSymbology(s)[0];
    Fields f = new Fields();
    if (HRI.matcher(body).lookingAt()) {
      Matcher m = HRI.matcher(body);
      List<int[]> marks = new ArrayList<>();
      List<String> ais = new ArrayList<>();
      while (m.find()) {
        marks.add(new int[] {m.start(), m.end()});
        ais.add(m.group(1));
      }
      for (int n = 0; n < marks.size(); n++) {
        int end = n + 1 < marks.size() ? marks.get(n + 1)[0] : body.length();
        f.elements.add(new String[] {ais.get(n), body.substring(marks.get(n)[1], end).trim()});
      }
    } else {
      int start = 0;
      while (start < body.length() && body.charAt(start) == GS) start++;
      body = body.substring(start);
      boolean noSeparators = body.indexOf(GS) < 0;
      int i = 0;
      while (i < body.length()) {
        if (body.charAt(i) == GS) {
          i++;
          continue;
        }
        String two = body.substring(i, Math.min(i + 2, body.length()));
        Integer total = PREDEFINED_TOTAL.get(two);
        if (total != null) {
          String ai = two.charAt(0) == '3' && "123456".indexOf(two.charAt(1)) >= 0
              ? body.substring(i, Math.min(i + 4, body.length()))
              : two;
          if (i + total > body.length()) {
            f.ambiguous = true;
            break;
          }
          f.elements.add(new String[] {ai, body.substring(i + ai.length(), i + total)});
          i += total;
          continue;
        }
        String ai = null;
        int max = 0;
        for (int size = 2; size <= 4 && i + size <= body.length(); size++) {
          Integer len = VARIABLE.get(body.substring(i, i + size));
          if (len != null) {
            ai = body.substring(i, i + size);
            max = len;
            break;
          }
        }
        if (ai == null) {
          f.ambiguous = true;
          break;
        }
        int end = body.indexOf(GS, i);
        String value = end < 0 ? body.substring(i + ai.length()) : body.substring(i + ai.length(), end);
        if (end < 0 && value.length() > max) {
          f.ambiguous = true;
          break;
        }
        if (end < 0 && noSeparators) {
          f.openTail = true;
          if (EMBEDDED_DATE.matcher(value).find()) {
            f.ambiguous = true;
            break;
          }
        }
        f.elements.add(new String[] {ai, value});
        i = end < 0 ? body.length() : end + 1;
      }
    }
    if (f.elements.isEmpty()) return null;
    boolean has01 = false, has10 = false, has17 = false, has21 = false;
    for (String[] e : f.elements) {
      String name = NAMES.get(e[0]);
      if ("gtin".equals(name) && f.gtin == null) f.gtin = e[1];
      else if ("lot".equals(name) && f.lot == null) f.lot = e[1];
      else if ("serial".equals(name) && f.serial == null) f.serial = e[1];
      else if ("expiry".equals(name) && f.expiryRaw == null) f.expiryRaw = e[1];
      else if ("best_before".equals(name) && f.bestBeforeRaw == null) f.bestBeforeRaw = e[1];
      has01 |= e[0].equals("01");
      has10 |= e[0].equals("10");
      has17 |= e[0].equals("17");
      has21 |= e[0].equals("21");
    }
    if (f.gtin != null) f.gtinOk = f.gtin.length() == 14 && checkDigitOk(f.gtin);
    if (f.expiryRaw != null) f.expiry = gs1Date(f.expiryRaw, today);
    if (f.bestBeforeRaw != null) f.bestBefore = gs1Date(f.bestBeforeRaw, today);
    f.its = has01 && has10 && has17 && has21;
    return f;
  }

  /** "ean13" | "ean8" | "upca" | "isbn" | null for a digit string with a valid check digit. */
  static String classifyLinear(String digits) {
    if (digits == null || digits.isEmpty() || !digits.chars().allMatch(Character::isDigit)) return null;
    if (digits.length() == 13 && checkDigitOk(digits)) {
      return digits.startsWith("978") || digits.startsWith("979") ? "isbn" : "ean13";
    }
    if (digits.length() == 12 && checkDigitOk(digits)) return "upca";
    if (digits.length() == 8 && checkDigitOk(digits)) return "ean8";
    return null;
  }

  // ------------------------------------------------------------------ TR Karekod
  static int crc16(String data) {
    int crc = 0xFFFF;
    for (byte b : data.getBytes(java.nio.charset.StandardCharsets.UTF_8)) {
      crc ^= (b & 0xFF) << 8;
      for (int k = 0; k < 8; k++) {
        crc = (crc & 0x8000) != 0 ? (crc << 1) ^ 0x1021 : crc << 1;
        crc &= 0xFFFF;
      }
    }
    return crc;
  }

  static boolean looksLikeEmv(String raw) {
    return clean(raw).startsWith("000201");
  }

  public static Payment parseEmv(String raw) {
    String s = clean(raw);
    if (!s.startsWith("000201")) return null;
    Payment p = new Payment();
    Map<String, String> tags = new HashMap<>();
    int i = 0;
    while (i < s.length()) {
      if (i + 4 > s.length()) return p;
      String tag = s.substring(i, i + 2);
      int len;
      try {
        len = Integer.parseInt(s.substring(i + 2, i + 4));
      } catch (NumberFormatException e) {
        return p;
      }
      if (len < 0 || i + 4 + len > s.length()) return p;
      tags.put(tag, s.substring(i + 4, i + 4 + len));
      i += 4 + len;
    }
    p.valid = true;
    String crc = tags.get("63");
    if (crc != null && crc.length() == 4 && s.endsWith(crc)) {
      try {
        p.crcOk = crc16(s.substring(0, s.length() - 4)) == Integer.parseInt(crc, 16);
      } catch (NumberFormatException e) {
        p.crcOk = false;
      }
    }
    p.merchant = tags.getOrDefault("59", "").trim();
    p.city = tags.getOrDefault("60", "").trim();
    p.amount = tags.getOrDefault("54", "").trim();
    p.currency = tags.getOrDefault("53", "").trim();
    p.dynamic = "12".equals(tags.get("01"));
    return p;
  }

  // ------------------------------------------------------------------ speech
  private static String dateText(LocalDate d) {
    return String.format(Locale.ROOT, "%02d.%02d.%d", d.getDayOfMonth(), d.getMonthValue(), d.getYear());
  }

  static String expirySentence(LocalDate expiry, LocalDate today) {
    long days = ChronoUnit.DAYS.between(today, expiry);
    String shown = dateText(expiry);
    if (days < 0) return "Dikkat! Son kullanma tarihi geçmiş: " + shown + ". Kullanmayın.";
    if (days == 0) return "Dikkat! Son kullanma tarihi bugün: " + shown + ".";
    if (days <= EXPIRING_SOON_DAYS) {
      return "Dikkat! Son kullanma tarihi yaklaşıyor: " + shown + ", " + days + " gün kaldı.";
    }
    return "Son kullanma tarihi " + shown + ".";
  }

  /** AI 15 in its own words (server: gs1.best_before_sentence): a quality date, not AI 17's "use by". */
  private static String bestBeforeSentence(LocalDate best, LocalDate today) {
    if (best.isBefore(today)) return "Dikkat! Tavsiye edilen tüketim tarihi geçmiş: " + dateText(best) + ".";
    return "Tavsiye edilen tüketim tarihi " + dateText(best) + ".";
  }

  static final String CODES_DIFFER =
      "Görüntüde son kullanma tarihleri farklı iki karekod var, bu yüzden tarih söylemiyorum. "
          + "Kameraya tek kutu gösterip tekrar dene.";
  static final String PRINT_DIFFERS =
      "Karekoddaki tarih ile kutuda okuduğum tarih farklı çıktı, bu yüzden son kullanma tarihini "
          + "söylemiyorum. Kameraya tek kutu gösterip tekrar dene.";
  static final String WHICH_BOX =
      "Görüntüde iki ayrı ürünün kodu var, son kullanma tarihi yalnız birinde yazıyor. Hangisine ait "
          + "olduğunu bilemediğim için söylemiyorum. Kameraya tek kutu gösterip tekrar dene.";
  /** Kept as the read text when no date was told: a later question must not hear "bulunamadı". */
  static final String NO_DATE_TEXT = "SKT: " + LabelValues.WITHHELD;

  /** "Son kullanma tarihi ne?" answered from a code on the pack. */
  static final class CodeExpiry {
    /** Null: the codes in view do not say which date is meant; {@link #why} is said instead. */
    final LocalDate date;
    /** AI 15 (food): best before, not a safety limit. */
    final boolean bestBefore;
    private final String why;

    private CodeExpiry(LocalDate date, boolean bestBefore, String why) {
      this.date = date;
      this.bestBefore = bestBefore;
      this.why = why;
    }

    /** Kept as the read text: {@link SmartTextAnalyzer} finds the date in it again. */
    String text() {
      if (date == null) return NO_DATE_TEXT;
      return (bestBefore ? "Tavsiye edilen tüketim tarihi: " : "Son kullanma tarihi: ") + dateText(date);
    }

    String speech(LocalDate today) {
      if (date == null) return why;
      return "Karekoda göre: " + (bestBefore ? bestBeforeSentence(date, today) : expirySentence(date, today));
    }
  }

  /**
   * The expiry date the codes in one frame give (server: gs1.code_date), or null: only an
   * unambiguous GS1 element string with a valid GTIN gives one. AI 17 (use by) comes before AI 15
   * (best before). Different dates, whatever the codes are like, mean two packs in view, and so does
   * a date on one of two products: {@link CodeExpiry#date} is null then. A decoded code is
   * error-corrected, so one frame is enough.
   */
  static CodeExpiry expiryOf(Iterable<String> payloads, LocalDate today) {
    LocalDate useBy = null, bestBefore = null;
    Set<LocalDate> dates = new HashSet<>();
    Set<String> products = new HashSet<>(), dated = new HashSet<>();
    for (String raw : payloads) {
      Fields f = parse(raw, today);
      String product = product(raw, f);
      products.add(product);
      if (f == null) continue;
      boolean best = f.expiryRaw == null;
      LocalDate date = best ? f.bestBefore : f.expiry;
      if (date == null) continue;
      dates.add(date);
      dated.add(product);
      if (f.ambiguous || !f.gtinOk) continue;
      if (best) bestBefore = date;
      else useBy = date;
    }
    if (useBy == null && bestBefore == null) return null;
    if (dates.size() > 1) return new CodeExpiry(null, false, CODES_DIFFER);
    products.removeAll(dated);
    products.remove(null);
    if (!dated.contains(null) && !products.isEmpty()) return new CodeExpiry(null, false, WHICH_BOX);
    return useBy != null ? new CodeExpiry(useBy, false, null) : new CodeExpiry(bestBefore, true, null);
  }

  /** The product number as 14 digits: a box has the same one in its square code and its barcode. */
  private static String product(String raw, Fields f) {
    String digits = f != null && f.gtin != null ? f.gtin : stripSymbology(clean(raw))[0];
    if (!digits.matches("\\d{14}") && classifyLinear(digits) == null) return null;
    return "00000000000000".substring(digits.length()) + digits;
  }

  private static String spaced(String value) {
    StringBuilder sb = new StringBuilder();
    for (char c : value.toCharArray()) {
      if (Character.isLetterOrDigit(c)) {
        if (sb.length() > 0) sb.append(' ');
        sb.append(c);
      }
    }
    return sb.toString();
  }

  private static String grouped(String digits) {
    StringBuilder sb = new StringBuilder();
    for (int i = 0; i < digits.length(); i += 4) {
      if (sb.length() > 0) sb.append(' ');
      sb.append(digits, i, Math.min(digits.length(), i + 4));
    }
    return sb.toString();
  }

  static String describeGs1(Fields f, LocalDate today) {
    if (f.gtin != null && !f.gtinOk) {
      return "Karekod okundu ama ürün kodu hatalı görünüyor. Yazıdan okutmayı dene.";
    }
    StringBuilder sb = new StringBuilder(f.its ? "İlaç takip karekodu." : "Ürün karekodu.");
    if (f.expiry != null) {
      sb.append(' ').append(expirySentence(f.expiry, today));
    } else if (f.expiryRaw != null) {
      sb.append(" Son kullanma tarihi karekodda bozuk.");
    } else if (f.ambiguous || f.openTail) {
      sb.append(" Son kullanma tarihini karekoddan güvenle ayıramadım; yazıdan okut.");
    } else if (f.bestBefore != null) {
      sb.append(' ').append(bestBeforeSentence(f.bestBefore, today));
    } else {
      sb.append(" Karekodda son kullanma tarihi yok.");
    }
    if (f.lot != null && !f.lot.isEmpty() && !f.ambiguous) {
      sb.append(" Parti numarası: ").append(spaced(f.lot)).append('.');
    }
    return sb.toString();
  }

  static String describeLinear(String digits, String kind) {
    if ("isbn".equals(kind)) return "Kitap barkodu, ISBN " + grouped(digits) + ".";
    return "Ürün barkodu: " + grouped(digits) + ". Ürün adı barkodda yazmaz.";
  }

  static String describeEmv(Payment p) {
    if (p == null || !p.valid || !p.crcOk) {
      return "Dikkat! Ödeme karekodu bozuk ya da değiştirilmiş olabilir. Bu karekodla ödeme yapma.";
    }
    StringBuilder sb = new StringBuilder("Ödeme karekodu.");
    if (!p.merchant.isEmpty()) {
      sb.append(" Alıcı: ").append(p.merchant);
      if (!p.city.isEmpty()) sb.append(", ").append(p.city);
      sb.append('.');
    } else {
      sb.append(" Alıcı adı karekodda yok.");
    }
    String amount = amountText(p.amount, p.currency);
    sb.append(amount.isEmpty() ? " Tutar karekodda yok." : " Tutar: " + amount + ".");
    sb.append(" Ödeme yapılmadı.");
    return sb.toString();
  }

  private static String amountText(String amount, String currency) {
    if (amount == null || !AMOUNT.matcher(amount).matches()) return "";
    String[] parts = amount.split("\\.", 2);
    String whole = String.valueOf(Long.parseLong(parts[0]));
    String shown = parts.length == 2 ? whole + "," + (parts[1] + "00").substring(0, 2) : whole;
    String unit;
    switch (currency == null ? "" : currency) {
      case "949": unit = "Türk lirası"; break; // the phone has no tr_speech: "TL" is spelled
      case "978": unit = "avro"; break;
      case "840": unit = "dolar"; break;
      case "826": unit = "sterlin"; break;
      default: unit = "";
    }
    return unit.isEmpty() ? shown : shown + " " + unit;
  }

  /** Turkish sentence for a GS1 / EAN / TR Karekod payload, or null if it is none of them. */
  public static String describe(String raw, LocalDate today) {
    String s = clean(raw);
    if (s.isEmpty()) return null;
    if (s.startsWith("000201")) return describeEmv(parseEmv(s));
    String[] split = stripSymbology(s);
    if (split[1].equals("]E0") || split[1].equals("]E3") || split[1].equals("]E4")) {
      String kind = classifyLinear(split[0]);
      return kind != null
          ? describeLinear(split[0], kind)
          : "Barkod okundu ama numarası hatalı. Biraz uzaklaştırıp tekrar dene.";
    }
    Fields f = parse(s, today);
    return f == null ? null : describeGs1(f, today);
  }
}
