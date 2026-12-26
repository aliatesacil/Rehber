package org.rehber.bileklik;

import java.util.function.Function;
import java.util.regex.MatchResult;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Java twin of {@code services/ocr/scene.py normalize_ocr_numbers}: repairs what OCR garbles around
 * a label's numbers ("SKI: 12.2027", "02.08 2027", "75 mgfilm", "220, ,83 TL") before
 * {@link SmartTextAnalyzer} looks for the expiry date, dose and price.
 *
 * <p>Only forms with a single reading are repaired. A letter is never turned into a digit and no
 * digit of a value is changed, added, joined or reordered: "5 00 mg" stays as it is, because
 * joining it could confirm a dose 100 times too high. Both twins are tested against
 * {@code ocr_number_repair_golden.tsv}.
 *
 * <p>The patterns use explicit look-arounds instead of {@code \b}: Android's regex engine (ICU) and
 * the desktop JVM disagree on whether Turkish letters are word characters.
 */
final class OcrNumberRepair {
  static final String LETTERS = "A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû";
  private static final String JUNK = "‘’`´\"“”«»‹›";

  private static final Pattern LEADING_JUNK =
      Pattern.compile("(?:(?<=[ \\t])|^)[" + JUNK + "]+(?=[" + LETTERS + "])", Pattern.MULTILINE);
  /** Both an S and a K must be there, so a production label (ÜT, UT, OT) never becomes an SKT. */
  private static final Pattern SKT_FUZZY =
      Pattern.compile(
          "(?<![" + LETTERS + "\\d])"
              + "(?:[Ss5$§][" + JUNK + ".]?(?:[İI1|l][" + JUNK + ".]?)?[Kk«‹<][" + JUNK + ".]?"
              + "[ \\t]?[TtİIıil1|7][A-Za-zı]?"
              + "|[Ss][Kk][A-Za-z]?)"
              + "(?![" + LETTERS + "\\d])[ \\t:;.," + JUNK + "]+(?=\\d)");
  private static final Pattern SKT_CLEAN =
      turkish("S\\.?\\s*K\\.?\\s*T\\.?\\s*[:;,.\\-]?\\s*$");
  private static final Pattern TUKETIM_FUZZY =
      Pattern.compile(
          "(?<=[Ss]on[ \\t])T[" + LETTERS + "]{1,3}k[" + LETTERS + "]{1,2}t[" + LETTERS
              + "]{1,3}(?=[ \\t]+T)");
  private static final Pattern TUKETIM_CLEAN = turkish("T[ÜUİIıi]{1,2}KET[İI]M$");
  /** Right after an expiry label only: MM/YYYY whose slash was read as 1, 7 or 4. */
  private static final Pattern LABEL_SLASH =
      turkish(
          "(?<![" + LETTERS + "])(SKT|STT|TETT|EXP)([:;.,]?[ \\t]*)(\\d{2})[174lI|](\\d{4})(?!\\d)");
  private static final String MONTH =
      "(?:ocak|oca|şubat|subat|şub|sub|mart|mar|nisan|nis|mayıs|mayis|may|haziran|haz|temmuz|tem|"
          + "ağustos|agustos|ağu|agu|eylül|eylul|eyl|ekim|eki|kasım|kasim|kas|aralık|aralik|ara|"
          + "jan|feb|apr|jun|jul|aug|sept|sep|oct|nov|dec)";
  private static final Pattern MONTH_DOT =
      turkish("(?<![" + LETTERS + "])(" + MONTH + ")\\.(?=[ \\t]+\\d{2,4}(?!\\d))");
  private static final Pattern ZERO_OCAK =
      Pattern.compile("(?<![" + LETTERS + "\\d])0(cak|ca|CAK|CA)(?=[ \\t.]+\\d)");
  private static final Pattern DATE_GAPS =
      Pattern.compile(
          "(?<![\\d.,])(\\d{1,2})[ \\t]*([./])[ \\t]*(\\d{1,2})[ \\t]*\\2[ \\t]*(\\d{4})(?![\\d.,])");
  private static final Pattern MONTH_YEAR_GAPS =
      Pattern.compile("(?<![\\d.,])(\\d{1,2})[ \\t]*([./])[ \\t]*(\\d{4})(?![\\d.,])");
  private static final Pattern DATE_ONE_SEP =
      Pattern.compile(
          "(?<![\\d.,/])(?<!\\d[ \\t])(\\d{2})([./, \\t])(\\d{2})([./, \\t])(\\d{4})(?![\\d.,])");
  private static final Pattern UNIT_MG =
      Pattern.compile("(?<=\\d)([ \\t]*)(?:mq|my|rng|rnq)(?![" + LETTERS + "])");
  private static final String PHARMA_FORM =
      "(?:film|tablet|kaps[üu]l|efervesan|draje|[şs]urup|damla|ampul|flakon|krem|jel|merhem|saşe|"
          + "gran[üu]l|s[üu]spansiyon|sol[üu]syon|enjeksiyon)";
  private static final Pattern UNIT_GLUED =
      turkish("(?<=\\d)([ \\t]*(?:mg|mcg|µg|μg|ml))(?=" + PHARMA_FORM + ")");
  private static final Pattern UNIT_APOSTROPHE =
      turkish("(?<=\\d)['’`´](?=[ \\t]?(?:mg|mcg|µg|μg|ml)(?![" + LETTERS + "]))");
  private static final Pattern PER_UNIT_TL =
      Pattern.compile(
          "(?<=\\d)([ \\t]*)T[LUuIl|1](?:[ \\t]*/[ \\t]*|[iIl1|]?)(kg|gr|g|lt|l|ml|adet)(?!["
              + LETTERS + "])");
  private static final Pattern PER_UNIT_CLEAN = Pattern.compile("[ \\t]*TL[ \\t]*/[ \\t]*\\w+");
  private static final Pattern BIRIM_FUZZY =
      Pattern.compile(
          "(?<![" + LETTERS + "])[Bb8][iıl1I|][a-zı]{1,2}[iıl1I|]m(?=[ \\t]+f[iıİI1l]yat)");
  private static final Pattern PRICE_COMMA_GAPS =
      Pattern.compile("(\\d)[ \\t]*[,;][ \\t,;]*(\\d{2})(?=[ \\t]*[:;]?[ \\t]*(?:TL|₺))");
  private static final Pattern PRICE_COLON =
      Pattern.compile("(?<=\\d)[ \\t]*[:;](?=[ \\t]*(?:TL|₺)(?![" + LETTERS + "]))");

  private OcrNumberRepair() {}

  /**
   * Case-insensitive pattern in which i, ı, I and İ are one letter. The desktop JVM (where the unit
   * tests run) and the server's Python match them so; Android's engine (ICU) keeps them apart, and
   * "film" would not find "FİLM" on the phone.
   */
  static Pattern turkish(String regex) {
    StringBuilder sb = new StringBuilder(regex.length() * 2);
    boolean set = false;
    for (int i = 0; i < regex.length(); i++) {
      char c = regex.charAt(i);
      if (c == '\\') {
        sb.append(c).append(regex.charAt(++i));
        continue;
      }
      if (c == '[') set = true;
      else if (c == ']') set = false;
      if ("iıIİ".indexOf(c) < 0) sb.append(c);
      else sb.append(set ? "iıIİ" : "[iıIİ]");
    }
    return Pattern.compile(sb.toString(), Pattern.CASE_INSENSITIVE | Pattern.UNICODE_CASE);
  }

  /** The text with the forms above repaired; unchanged when nothing needs repair. */
  static String normalize(String text) {
    String s = text == null ? "" : text;
    if (s.isEmpty()) return s;
    s = LEADING_JUNK.matcher(s).replaceAll("");
    String read = s; // "Lale Sk. T. 12/2025" is a street
    s = sub(SKT_FUZZY, s,
        m -> SKT_CLEAN.matcher(m.group()).lookingAt() || LabelValues.isStreet(read, m.start(), m.group())
            ? m.group() : "SKT: ");
    s = sub(TUKETIM_FUZZY, s, m -> TUKETIM_CLEAN.matcher(m.group()).lookingAt() ? m.group() : "Tüketim");
    s = sub(LABEL_SLASH, s,
        m -> realMonth(m.group(3), m.group(4))
            ? m.group(1) + m.group(2) + m.group(3) + "/" + m.group(4) : m.group());
    s = MONTH_DOT.matcher(s).replaceAll("$1");
    s = ZERO_OCAK.matcher(s).replaceAll("O$1");
    s = sub(DATE_GAPS, s,
        m -> realDate(m.group(1), m.group(3), m.group(4))
            ? m.group(1) + m.group(2) + m.group(3) + m.group(2) + m.group(4) : m.group());
    s = sub(MONTH_YEAR_GAPS, s,
        m -> realMonth(m.group(1), m.group(3)) ? m.group(1) + m.group(2) + m.group(3) : m.group());
    s = sub(DATE_ONE_SEP, s, OcrNumberRepair::oneSeparator);
    s = UNIT_MG.matcher(s).replaceAll("$1mg");
    s = UNIT_GLUED.matcher(s).replaceAll("$1 ");
    s = UNIT_APOSTROPHE.matcher(s).replaceAll(" ");
    s = sub(PER_UNIT_TL, s,
        m -> PER_UNIT_CLEAN.matcher(m.group()).matches() ? m.group() : " TL/" + m.group(2));
    s = BIRIM_FUZZY.matcher(s).replaceAll("Birim");
    s = PRICE_COMMA_GAPS.matcher(s).replaceAll("$1,$2");
    return PRICE_COLON.matcher(s).replaceAll(" ");
  }

  /** "02.08 2027": one separator read as ',' or ' ' while a real '.' or '/' is left. */
  private static String oneSeparator(MatchResult m) {
    String a = m.group(2), b = m.group(4);
    String real = isDateSign(a) ? a : isDateSign(b) ? b : null;
    if (real == null || (a.equals(real) && b.equals(real))
        || !realDate(m.group(1), m.group(3), m.group(5))) return m.group();
    return m.group(1) + real + m.group(3) + real + m.group(5);
  }

  private static boolean isDateSign(String s) {
    return s.equals(".") || s.equals("/");
  }

  private static boolean realMonth(String month, String year) {
    int m = Integer.parseInt(month), y = Integer.parseInt(year);
    return m >= 1 && m <= 12 && y >= 1990 && y <= 2100;
  }

  private static boolean realDate(String day, String month, String year) {
    int d = Integer.parseInt(day);
    return d >= 1 && d <= 31 && realMonth(month, year);
  }

  /** Matcher.replaceAll(Function) is Java 9 / API 34; the app starts at API 26. */
  private static String sub(Pattern p, String s, Function<MatchResult, String> f) {
    Matcher m = p.matcher(s);
    if (!m.find()) return s;
    StringBuffer sb = new StringBuffer(s.length() + 8);
    do {
      m.appendReplacement(sb, Matcher.quoteReplacement(f.apply(m)));
    } while (m.find());
    return m.appendTail(sb).toString();
  }
}
