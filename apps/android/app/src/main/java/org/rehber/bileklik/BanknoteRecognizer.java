package org.rehber.bileklik;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.EnumMap;
import java.util.EnumSet;
import java.util.List;
import java.util.Locale;

/**
 * Offline Turkish lira banknote recognizer (current E9 emission group) for blind users.
 *
 * <p>Seeing AI and Lookout do not reliably name Turkish lira notes, and a wrong amount costs real
 * money, so this class fuses independent cues and only names a value when they agree:
 *
 * <ol>
 *   <li><b>Numerals</b> read by ML Kit ("200", OCR slips like "2OO" are repaired). Only a
 *       standalone token that is exactly a denomination counts: not part of a price ("100,00
 *       TL", "₺100"), date ("10.10.2025"), time ("20:30"), quantity ("100 ml") or phone number.
 *   <li><b>Words</b> printed on the note: only the full "İKİ YÜZ TÜRK LİRASI" / "… LİRA" form,
 *       a single very strong cue. Bare value words ("YÜZ kremi", "beş yıldız") never count.
 *   <li><b>Colour</b>: the hue signature of the centre of the frame against each note's dominant
 *       colour. Brown (5) and orange (50) share hues, so they are split by brightness relative
 *       to the paper; when that is unclear the colour cue backs both and singles out neither.
 *   <li><b>Size</b> (optional): long/short edge ratio, counted only when it singles out one note.
 * </ol>
 *
 * <p>A value is spoken when two cues single out the same note with no contradiction, or when the
 * full denomination words are read and nothing contradicts them. Otherwise the user hears that the
 * reader is unsure and how to hold the note. Pure Java, no Android types, unit-tested.
 *
 * <p>Reference data, checked against the Central Bank of the Republic of Türkiye (TCMB) on
 * 2026-12-05. E9 has six denominations (5, 10, 20, 50, 100, 200 TL) issued in several series with
 * unchanged size and design; no newer denomination is in circulation. TCMB lists the dominant
 * colours as brown, red, green, orange, blue and violet, and notes that lengths differ by 6 mm
 * and each pair of notes differs by 4 mm in width:
 *
 * <ul>
 *   <li>https://www.tcmb.gov.tr/wps/wcm/connect/EN/TCMB+EN/Main+Menu/Banknotes/Banknotes+in+Circulation+and+Their+Security+Features
 *   <li>https://www.tcmb.gov.tr/wps/wcm/connect/EN/TCMB+EN/Main+Menu/Banknotes/Banknotes+in+Circulation+and+Their+Security+Features/1-Series-Turkish-Lira/5+Turkish+Lira
 *       (64 x 130 mm, brown)
 *   <li>…/1-Series-Turkish-Lira/10+Turkish+Lira (64 x 136 mm, red)
 *   <li>…/1-Series-Turkish-Lira/20+Turkish+Lira (68 x 142 mm, green)
 *   <li>…/1-Series-Turkish-Lira/50+Turkish+Lira (68 x 148 mm, orange)
 *   <li>…/1-Series-Turkish-Lira/100+Turkish+Lira (72 x 154 mm, blue)
 *   <li>…/1-Series-Turkish-Lira/200+Turkish+Lira (72 x 160 mm, violet)
 *   <li>https://www.tcmb.gov.tr/wps/wcm/connect/TR/TCMB+TR/Main+Menu/Banknotlar/Cumhuriyet+Donemi+Banknotlari/Emisyon+Gruplari
 * </ul>
 *
 * <p>The hue bands below are engineering estimates of how those named colours land in phone
 * camera frames; they are not TCMB colorimetry and must be field-tested with real notes.
 */
public final class BanknoteRecognizer {
  private static final Locale TR = Locale.forLanguageTag("tr-TR");

  /** E9 denominations with TCMB sizes (mm) and dominant colours. */
  public enum Denomination {
    TL5(5, 130, 64, "kahverengi"),
    TL10(10, 136, 64, "kırmızı"),
    TL20(20, 142, 68, "yeşil"),
    TL50(50, 148, 68, "turuncu"),
    TL100(100, 154, 72, "mavi"),
    TL200(200, 160, 72, "mor");

    public final int value;
    public final int lengthMm;
    public final int widthMm;
    public final String colourName;

    Denomination(int value, int lengthMm, int widthMm, String colourName) {
      this.value = value;
      this.lengthMm = lengthMm;
      this.widthMm = widthMm;
      this.colourName = colourName;
    }

    public float aspect() {
      return (float) lengthMm / widthMm;
    }

    public static Denomination ofValue(int value) {
      for (Denomination d : values()) if (d.value == value) return d;
      return null;
    }
  }

  /** Independent evidence sources; the Turkish name is spoken back as the reason. */
  public enum Cue {
    NUMERAL("rakam"),
    WORDS("yazı"),
    COLOUR("renk"),
    SIZE("boyut");

    public final String turkish;

    Cue(String turkish) {
      this.turkish = turkish;
    }
  }

  public enum Verdict {
    /** At least two cues (or the full denomination words) agree; nothing contradicts. */
    CONFIDENT,
    /** Some banknote evidence, but too little or conflicting. */
    UNSURE,
    /** Nothing that looks like a banknote. */
    NO_NOTE
  }

  // ---- Colour signature -------------------------------------------------------------------

  /** 36 hue bins of 10 degrees over chromatic pixels, plus brightness context. */
  public static final class HueSignature {
    public static final int BINS = 36;
    /** Fraction of chromatic pixels per 10-degree hue bin (sums to ~1 when any exist). */
    final float[] bins;
    /** Chromatic pixels / all samples: low means grey, white, black or blurred. */
    final float chromaticFraction;
    /**
     * Mean HSV value of warm (12–50 degree) pixels relative to the bright paper (90th percentile
     * value); separates dark brown (5 TL) from bright orange (50 TL) under any exposure. NaN if
     * the frame has no warm pixels.
     */
    final float warmRelativeValue;
    /** Mean luma 0..255 for dark-room hints. */
    final float meanLuma;

    private HueSignature(float[] bins, float chromaticFraction, float warmRelativeValue, float meanLuma) {
      this.bins = bins;
      this.chromaticFraction = chromaticFraction;
      this.warmRelativeValue = warmRelativeValue;
      this.meanLuma = meanLuma;
    }

    /** Synthetic or precomputed signature (tests, other samplers). */
    public static HueSignature of(
        float[] bins, float chromaticFraction, float warmRelativeValue, float meanLuma) {
      float[] copy = new float[BINS];
      if (bins != null) System.arraycopy(bins, 0, copy, 0, Math.min(BINS, bins.length));
      return new HueSignature(copy, chromaticFraction, warmRelativeValue, meanLuma);
    }

    /**
     * Builds the signature from packed 0xRRGGBB samples (e.g. the centre of a camera frame), after
     * taking the light's own colour out with the note's paper as the reference.
     */
    public static HueSignature fromRgb(int[] camera) {
      float[] bins = new float[BINS];
      if (camera == null || camera.length == 0) return new HueSignature(bins, 0f, Float.NaN, 0f);
      int[] rgb = paperWhite(camera);
      float[] values = new float[rgb.length];
      int chromatic = 0;
      int warm = 0;
      float warmSum = 0f;
      long lumaSum = 0;
      float[] hsv = new float[3];
      for (int i = 0; i < rgb.length; i++) {
        int r = (rgb[i] >> 16) & 0xFF, g = (rgb[i] >> 8) & 0xFF, b = rgb[i] & 0xFF;
        lumaSum += (77L * r + 150L * g + 29L * b) >> 8;
        toHsv(r, g, b, hsv);
        values[i] = clipped(camera[i]) ? 0f : hsv[2];
        if (hsv[1] < 0.18f || hsv[2] < 0.16f) continue;
        chromatic++;
        int bin = Math.min(BINS - 1, (int) (hsv[0] / 10f));
        bins[bin] += 1f;
        if (hsv[0] >= 12f && hsv[0] < 50f) {
          warm++;
          warmSum += hsv[2];
        }
      }
      if (chromatic > 0) for (int i = 0; i < BINS; i++) bins[i] /= chromatic;
      // A reflection is brighter than the paper: measured against it an orange 50 looks brown (5).
      int plain = 0;
      for (int p : camera) if (!clipped(p)) plain++;
      Arrays.sort(values);
      float paper =
          plain < rgb.length / 2 ? 1f : values[Math.min(rgb.length - 1, rgb.length - plain + (int) (plain * 0.9f))];
      float warmRel = warm == 0 || paper <= 0f ? Float.NaN : (warmSum / warm) / paper;
      return new HueSignature(
          bins, (float) chromatic / rgb.length, warmRel, (float) lumaSum / rgb.length);
    }

    /**
     * The brightest twelfth of the samples is the note's paper, which is near white: what tint it
     * has comes from the lamp. Under a warm bulb (2700 K) the tinted paper used to count as orange,
     * so on synthetic frames nearly half of the notes looked like a 50; the gains are limited and
     * a strongly coloured "paper" (no paper in view) changes nothing. Clipped reflections are left
     * out: they are white under any lamp.
     */
    private static int[] paperWhite(int[] rgb) {
      double[] gains = lampGains(rgb);
      return gains == null ? rgb : relight(rgb, gains);
    }

    /** Red, green and blue gains that make the brightest twelfth neutral, or null (see above). */
    static double[] lampGains(int[] rgb) {
      int[] count = new int[256];
      int usable = 0;
      for (int p : rgb) {
        if (clipped(p)) continue;
        count[luma(p)]++;
        usable++;
      }
      if (usable == 0) return null;
      int cut = 255, seen = count[255];
      while (cut > 0 && seen < Math.max(1, usable / 12)) seen += count[--cut];
      double r = 0, g = 0, b = 0;
      for (int p : rgb) {
        if (clipped(p) || luma(p) < cut) continue;
        r += (p >> 16) & 0xFF;
        g += (p >> 8) & 0xFF;
        b += p & 0xFF;
      }
      double max = Math.max(r, Math.max(g, b)), min = Math.min(r, Math.min(g, b));
      if (max <= 0 || (max - min) / max > 0.45) return null;
      double mean = (r + g + b) / 3;
      return new double[] {
        limit(mean / r, 0.80, 1.25), limit(mean / g, 0.90, 1.12), limit(mean / Math.max(1, b), 0.80, 1.50)
      };
    }

    static int[] relight(int[] rgb, double[] gains) {
      int[] out = new int[rgb.length];
      for (int i = 0; i < rgb.length; i++) {
        int p = rgb[i];
        out[i] =
            (int) Math.min(255, ((p >> 16) & 0xFF) * gains[0]) << 16
                | (int) Math.min(255, ((p >> 8) & 0xFF) * gains[1]) << 8
                | (int) Math.min(255, (p & 0xFF) * gains[2]);
      }
      return out;
    }

    private static int luma(int p) {
      return (77 * ((p >> 16) & 0xFF) + 150 * ((p >> 8) & 0xFF) + 29 * (p & 0xFF)) >> 8;
    }

    private static boolean clipped(int p) {
      return ((p >> 16) & 0xFF) >= 248 && ((p >> 8) & 0xFF) >= 248 && (p & 0xFF) >= 248;
    }

    private static double limit(double v, double lo, double hi) {
      return Math.max(lo, Math.min(hi, v));
    }

    static void toHsv(int r, int g, int b, float[] out) {
      float rf = r / 255f, gf = g / 255f, bf = b / 255f;
      float max = Math.max(rf, Math.max(gf, bf));
      float min = Math.min(rf, Math.min(gf, bf));
      float delta = max - min;
      float deg = 0f;
      if (delta > 1e-5f) {
        if (max == rf) deg = 60f * (((gf - bf) / delta) % 6f);
        else if (max == gf) deg = 60f * (((bf - rf) / delta) + 2f);
        else deg = 60f * (((rf - gf) / delta) + 4f);
        if (deg < 0f) deg += 360f;
      }
      out[0] = deg;
      out[1] = max == 0f ? 0f : delta / max;
      out[2] = max;
    }

    float mass(int fromDeg, int toDeg) {
      float sum = 0f;
      for (int i = 0; i < BINS; i++) {
        int center = i * 10 + 5;
        boolean in =
            fromDeg <= toDeg
                ? center >= fromDeg && center < toDeg
                : center >= fromDeg || center < toDeg;
        if (in) sum += bins[i];
      }
      return sum;
    }
  }

  /**
   * Centre share of the frame (each way) whose colour is taken. A third, not half: the fingers
   * hold the note at its edges and skin has the hue of the 5 and the 50.
   */
  static final float WINDOW = 0.32f;

  // Colour cue thresholds.
  static final float MIN_CHROMATIC = 0.12f;
  static final float COLOUR_DECISIVE = 0.35f;
  static final float COLOUR_SUPPORT = 0.25f;
  static final float COLOUR_CONTRADICT = 0.12f;
  static final float BROWN_MAX_REL = 0.62f;
  static final float ORANGE_MIN_REL = 0.78f;
  static final float SIZE_TOLERANCE = 0.035f;
  static final float SIZE_CONTRADICT = 0.10f;

  /** Share of chromatic pixels matching each note's colour band (0..1). */
  static EnumMap<Denomination, Float> colourScores(HueSignature h) {
    EnumMap<Denomination, Float> s = new EnumMap<>(Denomination.class);
    for (Denomination d : Denomination.values()) s.put(d, 0f);
    if (h == null || h.chromaticFraction < MIN_CHROMATIC) return s;
    s.put(Denomination.TL10, h.mass(340, 12));
    s.put(Denomination.TL20, h.mass(70, 170));
    s.put(Denomination.TL100, h.mass(180, 255));
    s.put(Denomination.TL200, h.mass(260, 335));
    float warm = h.mass(12, 50);
    float rel = h.warmRelativeValue;
    boolean brown = !Float.isNaN(rel) && rel <= BROWN_MAX_REL;
    boolean orange = !Float.isNaN(rel) && rel >= ORANGE_MIN_REL;
    s.put(Denomination.TL5, orange ? 0f : warm);
    s.put(Denomination.TL50, brown ? 0f : warm);
    return s;
  }

  // ---- Text cues ---------------------------------------------------------------------------

  /** Upper-cases in Turkish, folds diacritics (İ→I, Ü→U …) and splits into A–Z/0–9 tokens. */
  public static List<String> tokenize(String text) {
    return scan(text).tokens;
  }

  /** Tokens plus, per token, whether it stands alone as a number (see {@link #scan}). */
  static final class Scan {
    final List<String> tokens = new ArrayList<>();
    final List<Boolean> standalone = new ArrayList<>();
  }

  /**
   * Tokenizes like {@link #tokenize} and marks tokens that are glued to a date, time, decimal,
   * range, currency sign, percent sign or Turkish suffix ("10.10.2025", "20:30", "100,00",
   * "₺100", "%50", "100'den") or that sit in a same-line group of digits (phone numbers such as
   * "0212 200 10 10"). Only standalone tokens may count as a printed banknote numeral.
   */
  static Scan scan(String text) {
    Scan out = new Scan();
    if (text == null) return out;
    String up = text.toUpperCase(TR);
    StringBuilder sb = new StringBuilder(up.length());
    for (int i = 0; i < up.length(); i++) sb.append(fold(up.charAt(i)));
    String f = sb.toString();
    int n = f.length();
    ArrayList<int[]> spans = new ArrayList<>();
    for (int i = 0; i < n; ) {
      if (!isTokenChar(f.charAt(i))) {
        i++;
        continue;
      }
      int start = i;
      while (i < n && isTokenChar(f.charAt(i))) i++;
      spans.add(new int[] {start, i});
    }
    // Same-line runs of digit-bearing tokens ("0212 200 10 10", "10 10 2025") are one number;
    // a run is only kept when every member reads as the same denomination ("200 200").
    boolean[] inMixedGroup = new boolean[spans.size()];
    for (int k = 0; k < spans.size(); ) {
      int g = k + 1;
      if (hasDigit(f, spans.get(k))) {
        while (g < spans.size()
            && hasDigit(f, spans.get(g))
            && onlyBlanks(f, spans.get(g - 1)[1], spans.get(g)[0])) {
          g++;
        }
        boolean mixed = false;
        int first = numeralValue(f.substring(spans.get(k)[0], spans.get(k)[1]));
        for (int m = k; m < g; m++) {
          if (first < 0 || numeralValue(f.substring(spans.get(m)[0], spans.get(m)[1])) != first) {
            mixed = true;
          }
        }
        if (g - k > 1 && mixed) for (int m = k; m < g; m++) inMixedGroup[m] = true;
      }
      k = g;
    }
    for (int k = 0; k < spans.size(); k++) {
      int start = spans.get(k)[0], end = spans.get(k)[1];
      char b1 = start > 0 ? f.charAt(start - 1) : ' ';
      char b2 = start > 1 ? f.charAt(start - 2) : ' ';
      char a1 = end < n ? f.charAt(end) : ' ';
      char a2 = end + 1 < n ? f.charAt(end + 1) : ' ';
      boolean glued =
          (isNumberJoiner(b1) && isDigit(b2))
              || (isNumberJoiner(a1) && isDigit(a2))
              || isMoneyOrPercentSign(nonBlankBefore(f, start))
              || isMoneyOrPercentSign(nonBlankAfter(f, end))
              || isApostrophe(a1);
      out.tokens.add(f.substring(start, end));
      out.standalone.add(!glued && !inMixedGroup[k]);
    }
    return out;
  }

  private static boolean isTokenChar(char c) {
    return (c >= 'A' && c <= 'Z') || isDigit(c);
  }

  private static boolean isDigit(char c) {
    return c >= '0' && c <= '9';
  }

  private static boolean isNumberJoiner(char c) {
    return c == '.' || c == ',' || c == ':' || c == '/' || c == '-';
  }

  private static boolean isMoneyOrPercentSign(char c) {
    return c == '₺' || c == '$' || c == '€' || c == '£' || c == '%';
  }

  private static boolean isApostrophe(char c) {
    return c == '\'' || c == '’' || c == '‘';
  }

  private static boolean hasDigit(String f, int[] span) {
    for (int i = span[0]; i < span[1]; i++) if (isDigit(f.charAt(i))) return true;
    return false;
  }

  /** Nearest character before {@code start} on the same line, skipping spaces ('\n' if none). */
  private static char nonBlankBefore(String f, int start) {
    for (int i = start - 1; i >= 0; i--) if (!isBlank(f.charAt(i))) return f.charAt(i);
    return '\n';
  }

  /** Nearest character from {@code end} on, skipping spaces ('\n' if none). */
  private static char nonBlankAfter(String f, int end) {
    for (int i = end; i < f.length(); i++) if (!isBlank(f.charAt(i))) return f.charAt(i);
    return '\n';
  }

  private static boolean isBlank(char c) {
    return c == ' ' || c == '\t' || c == '\u00A0';
  }

  /** True when only spaces/tabs (no line break) separate the two positions. */
  private static boolean onlyBlanks(String f, int from, int to) {
    for (int i = from; i < to; i++) if (!isBlank(f.charAt(i))) return false;
    return true;
  }

  /** Units, quantities and money words that turn a number into a measurement or a price. */
  private static final java.util.Set<String> NUMBER_SUFFIXES =
      new java.util.HashSet<>(
          Arrays.asList(
              "TL", "TRY", "YTL", "KR", "KRS", "KURUS", "ML", "L", "LT", "CL", "DL", "CC", "G", "GR",
              "KG", "MG", "MCG", "CM", "MM", "M", "KM", "M2", "M3", "ADET", "AD", "PAKET", "KCAL",
              "KAL", "KJ", "W", "KW", "V", "MAH", "MB", "GB", "TB", "HZ", "KHZ", "MHZ", "GHZ",
              "DK", "DAKIKA", "SN", "SANIYE", "SAAT", "GUN", "AY", "YIL", "YAS", "KISI", "KISILIK",
              "TABLET", "KAPSUL", "DOZ", "X"));

  private static char fold(char c) {
    switch (c) {
      case 'İ':
      case 'I':
      case 'ı':
        return 'I';
      case 'Ü':
        return 'U';
      case 'Ö':
        return 'O';
      case 'Ş':
        return 'S';
      case 'Ğ':
        return 'G';
      case 'Ç':
        return 'C';
      case 'Â':
        return 'A';
      case 'Î':
        return 'I';
      case 'Û':
        return 'U';
      default:
        return c;
    }
  }

  /** "200", "2OO", "1O0", "5O" → value; anything else (years, serials, "ON") → -1. */
  static int numeralValue(String token) {
    if (token.isEmpty() || token.length() > 4) return -1;
    boolean realDigit = false;
    StringBuilder sb = new StringBuilder(token.length());
    for (int i = 0; i < token.length(); i++) {
      char c = token.charAt(i);
      if (c >= '0' && c <= '9') {
        realDigit = true;
        sb.append(c);
      } else if (c == 'O') {
        sb.append('0');
      } else if (c == 'I' || c == 'L') {
        sb.append('1');
      } else {
        return -1;
      }
    }
    if (!realDigit) return -1;
    int v;
    try {
      v = Integer.parseInt(sb.toString());
    } catch (NumberFormatException e) {
      return -1;
    }
    // Exactly the printed denomination: "05" or "0100" are not.
    if (!sb.toString().equals(Integer.toString(v))) return -1;
    return Denomination.ofValue(v) == null ? -1 : v;
  }

  /**
   * Denomination printed as a standalone numeral at token i, or -1. A price ("100 TL", "₺100",
   * "100,00"), date ("10.10.2025"), time ("20:30"), quantity ("100 ml", "100 adet"), phone group
   * or suffixed word ("100'den") is not a banknote numeral.
   */
  static int standaloneNumeral(Scan sc, int i) {
    if (!sc.standalone.get(i)) return -1;
    int v = numeralValue(sc.tokens.get(i));
    if (v < 0) return -1;
    if (i + 1 < sc.tokens.size() && NUMBER_SUFFIXES.contains(sc.tokens.get(i + 1))) return -1;
    if (i > 0) {
      String prev = sc.tokens.get(i - 1);
      if (prev.equals("TL") || prev.equals("TRY")) return -1;
    }
    return v;
  }

  private static boolean liraFollows(List<String> t, int next) {
    for (int k = next; k < Math.min(t.size(), next + 2); k++) {
      String w = t.get(k);
      if (w.startsWith("TURK") || w.equals("LIRASI") || w.equals("LIRA")) return true;
    }
    return false;
  }

  /** Banknote issuer/legal wording present (not value-specific). */
  public static boolean hasIssuerContext(List<String> t) {
    for (int i = 0; i < t.size(); i++) {
      String w = t.get(i);
      if (w.equals("TCMB") || w.equals("LIRASI") || w.equals("TURKLIRASI")) return true;
      if (w.equals("MERKEZ") && i + 1 < t.size() && t.get(i + 1).startsWith("BANKAS")) return true;
      if (w.equals("CUMHURIYET") && i + 1 < t.size() && t.get(i + 1).equals("MERKEZ")) return true;
    }
    return false;
  }

  /** True when OCR text reads like the face of a Turkish banknote (photo path routing). */
  public static boolean looksLikeBanknote(String text) {
    List<String> t = tokenize(text);
    if (hasIssuerContext(t)) return true;
    for (int i = 0; i < t.size(); i++) {
      if (wordValue(t, i) > 0 && liraFollows(t, i + wordLength(t, i))) return true;
    }
    return false;
  }

  private static int wordLength(List<String> t, int i) {
    return t.get(i).equals("IKI") && i + 1 < t.size() && t.get(i + 1).equals("YUZ") ? 2 : 1;
  }

  /** Denomination named in words at token i (0 if none). "ON" counts only with "TÜRK LİRASI". */
  private static int wordValue(List<String> t, int i) {
    String w = t.get(i);
    if (w.equals("IKIYUZ")) return 200;
    if (w.equals("IKI") && i + 1 < t.size() && t.get(i + 1).equals("YUZ")) return 200;
    if (w.equals("YUZ")) return i > 0 && t.get(i - 1).equals("IKI") ? 0 : 100;
    if (w.equals("ELLI")) return 50;
    if (w.equals("YIRMI")) return 20;
    if (w.equals("BES")) return 5;
    if (w.equals("ON")) return liraFollows(t, i + 1) ? 10 : 0;
    return 0;
  }

  // ---- Result ------------------------------------------------------------------------------

  public static final class Result {
    public final Verdict verdict;
    /** Only set when {@link #verdict} is CONFIDENT. */
    public final Denomination denomination;
    /** Cues that single out the spoken (or best-guess) note. */
    public final EnumSet<Cue> agreeing;
    /** Cues that point at a different note than the best guess. */
    public final EnumSet<Cue> conflicting;
    public final boolean strongWords;
    public final boolean issuerContext;
    /** Turkish sentence ready for TTS. */
    public final String speech;
    /** Best-supported note even when unsure (never spoken; lets the live voter spot a change). */
    final Denomination guess;

    Result(
        Verdict verdict,
        Denomination denomination,
        Denomination guess,
        EnumSet<Cue> agreeing,
        EnumSet<Cue> conflicting,
        boolean strongWords,
        boolean issuerContext,
        String speech) {
      this.verdict = verdict;
      this.denomination = denomination;
      this.guess = guess;
      this.agreeing = agreeing;
      this.conflicting = conflicting;
      this.strongWords = strongWords;
      this.issuerContext = issuerContext;
      this.speech = speech;
    }

    public boolean isConfident() {
      return verdict == Verdict.CONFIDENT;
    }

    public int value() {
      return denomination == null ? 0 : denomination.value;
    }

    /** Expert users get only the amount; others also hear which cues agreed. */
    public String speechFor(UserProfile profile) {
      if (isConfident() && profile == UserProfile.EXPERT) return denomination.value + " lira.";
      return speech;
    }
  }

  public static Result recognize(String ocrText, HueSignature hue) {
    return recognize(scan(ocrText), hue, Float.NaN);
  }

  public static Result recognize(String ocrText, HueSignature hue, float aspectRatio) {
    return recognize(scan(ocrText), hue, aspectRatio);
  }

  /**
   * Fuses the cues. {@code tokens} come from {@link #tokenize} (the separators are gone, so
   * dates and prices can only be told apart by the following unit word; prefer the
   * String overloads); {@code hue} may be null; {@code aspectRatio} is long/short edge of the
   * note outline, NaN when unknown.
   */
  public static Result recognize(List<String> tokens, HueSignature hue, float aspectRatio) {
    Scan sc = new Scan();
    if (tokens != null) {
      for (String t : tokens) {
        sc.tokens.add(t);
        sc.standalone.add(true);
      }
    }
    return recognize(sc, hue, aspectRatio);
  }

  private static Result recognize(Scan sc, HueSignature hue, float aspectRatio) {
    List<String> t = sc.tokens;
    boolean context = hasIssuerContext(t);

    // Numerals: majority vote over standalone numerals, ties are ambiguous.
    EnumMap<Denomination, Integer> numerals = new EnumMap<>(Denomination.class);
    // Words: only the full "… TÜRK LİRASI" / "… LİRA" phrase is a cue. A bare value word
    // ("YÜZ kremi", "beş yıldız", "elli yıllık") is everyday Turkish and is ignored.
    EnumMap<Denomination, Integer> strong = new EnumMap<>(Denomination.class);
    for (int i = 0; i < t.size(); i++) {
      int n = standaloneNumeral(sc, i);
      if (n > 0) numerals.merge(Denomination.ofValue(n), 1, Integer::sum);
      int w = wordValue(t, i);
      if (w > 0 && liraFollows(t, i + wordLength(t, i))) {
        strong.merge(Denomination.ofValue(w), 1, Integer::sum);
      }
    }
    Denomination numeralPick = uniqueMax(numerals);
    Denomination strongPick = uniqueMax(strong);
    Denomination wordPick = strongPick;

    EnumMap<Denomination, Float> colour = colourScores(hue);
    float topColour = 0f;
    for (float v : colour.values()) topColour = Math.max(topColour, v);
    boolean colourDecisive = topColour >= COLOUR_DECISIVE;
    EnumSet<Denomination> colourBacks = EnumSet.noneOf(Denomination.class);
    if (colourDecisive) {
      for (Denomination d : Denomination.values()) {
        float v = colour.get(d);
        if (v >= COLOUR_SUPPORT && v >= 0.6f * topColour) colourBacks.add(d);
      }
    }
    EnumSet<Denomination> sizeBacks = EnumSet.noneOf(Denomination.class);
    boolean sizeKnown = !Float.isNaN(aspectRatio) && aspectRatio > 1f;
    if (sizeKnown) {
      for (Denomination d : Denomination.values())
        if (Math.abs(aspectRatio - d.aspect()) <= SIZE_TOLERANCE) sizeBacks.add(d);
    }

    // Pick the best-supported candidate.
    Denomination best = null;
    float bestScore = 0f;
    for (Denomination d : Denomination.values()) {
      float score = 0f;
      if (d == strongPick) score += 3f;
      if (d == numeralPick) score += 1.5f + (numerals.get(d) >= 2 ? 0.5f : 0f);
      if (colourBacks.contains(d)) score += colourBacks.size() == 1 ? 1.5f : 0.75f;
      if (sizeBacks.contains(d)) score += sizeBacks.size() == 1 ? 0.75f : 0.25f;
      if (score > bestScore) {
        bestScore = score;
        best = d;
      }
    }

    // Colour or size alone cannot tell a note from a blue shirt: without any printed cue the
    // honest answer is "no banknote seen" plus how to hold it.
    boolean anyEvidence = context || !numerals.isEmpty() || !strong.isEmpty();
    float luma = hue == null ? Float.NaN : hue.meanLuma;
    if (!anyEvidence) {
      return new Result(
          Verdict.NO_NOTE,
          null,
          null,
          EnumSet.noneOf(Cue.class),
          EnumSet.noneOf(Cue.class),
          false,
          false,
          unsureSpeech(Verdict.NO_NOTE, EnumSet.noneOf(Cue.class), EnumSet.noneOf(Cue.class), luma));
    }

    EnumSet<Cue> agree = EnumSet.noneOf(Cue.class);
    EnumSet<Cue> conflict = EnumSet.noneOf(Cue.class);
    if (best != null) {
      if (best == numeralPick) agree.add(Cue.NUMERAL);
      else if (numeralPick != null) conflict.add(Cue.NUMERAL);
      if (best == wordPick) agree.add(Cue.WORDS);
      else if (wordPick != null) conflict.add(Cue.WORDS);
      // Colour only counts when it singles this note out (brown/orange ties do not).
      if (colourBacks.size() == 1 && colourBacks.contains(best)) agree.add(Cue.COLOUR);
      else if (colourDecisive && colour.get(best) < COLOUR_CONTRADICT) conflict.add(Cue.COLOUR);
      if (sizeBacks.size() == 1 && sizeBacks.contains(best)) agree.add(Cue.SIZE);
      else if (sizeKnown && Math.abs(aspectRatio - best.aspect()) > SIZE_CONTRADICT)
        conflict.add(Cue.SIZE);
    }
    boolean bestStrong = best != null && best == strongPick;
    boolean confident =
        best != null && conflict.isEmpty() && (agree.size() >= 2 || (bestStrong && agree.contains(Cue.WORDS)));
    if (confident) {
      return new Result(
          Verdict.CONFIDENT,
          best,
          best,
          agree,
          conflict,
          bestStrong,
          context,
          confidentSpeech(best, agree));
    }
    return new Result(
        Verdict.UNSURE,
        null,
        best,
        agree,
        conflict,
        bestStrong,
        context,
        unsureSpeech(Verdict.UNSURE, agree, conflict, luma));
  }

  private static Denomination uniqueMax(EnumMap<Denomination, Integer> votes) {
    Denomination best = null;
    int bestCount = 0;
    boolean tie = false;
    for (java.util.Map.Entry<Denomination, Integer> e : votes.entrySet()) {
      if (e.getValue() > bestCount) {
        best = e.getKey();
        bestCount = e.getValue();
        tie = false;
      } else if (e.getValue() == bestCount) {
        tie = true;
      }
    }
    return tie ? null : best;
  }

  static String confidentSpeech(Denomination d, EnumSet<Cue> agree) {
    StringBuilder sb = new StringBuilder();
    sb.append(d.value).append(" Türk lirası.");
    if (agree.size() >= 2) {
      sb.append(' ');
      sb.append(capitalize(joinCues(agree))).append(" uyuşuyor.");
    } else {
      sb.append(" Üzerindeki yazıdan okundu.");
    }
    return sb.toString();
  }

  static String unsureSpeech(Verdict v, EnumSet<Cue> agree, EnumSet<Cue> conflict, float meanLuma) {
    String dark =
        !Float.isNaN(meanLuma) && meanLuma < 40f ? "Ortam karanlık; flaşı aç veya ışığa dön. " : "";
    if (v == Verdict.NO_NOTE) {
      return dark
          + "Banknot göremedim. Parayı düz bir yüzeye koy, kamerayı yaklaşık 20 santimetre"
          + " yukarıdan tut ve ışığı artır.";
    }
    if (!conflict.isEmpty()) {
      EnumSet<Cue> all = EnumSet.copyOf(agree);
      all.addAll(conflict);
      return dark
          + "Emin değilim: "
          + joinCues(all)
          + " farklı değer gösteriyor. Parayı düz tut, diğer yüzünü çevir ve gün ışığında yeniden"
          + " dene.";
    }
    return dark
        + "Emin değilim, değeri doğrulayamadım. Parayı düz ve gergin tut, kameraya biraz"
        + " yaklaştır ve daha fazla ışık al.";
  }

  private static String joinCues(EnumSet<Cue> cues) {
    ArrayList<String> names = new ArrayList<>();
    for (Cue c : cues) names.add(c.turkish);
    if (names.isEmpty()) return "";
    if (names.size() == 1) return names.get(0);
    StringBuilder sb = new StringBuilder();
    for (int i = 0; i < names.size(); i++) {
      if (i > 0) sb.append(i == names.size() - 1 ? " ve " : ", ");
      sb.append(names.get(i));
    }
    return sb.toString();
  }

  private static String capitalize(String s) {
    return s.isEmpty() ? s : s.substring(0, 1).toUpperCase(TR) + s.substring(1);
  }

  // ---- Live camera stabiliser --------------------------------------------------------------

  /**
   * Live frames (~7 FPS) are noisy: a value is released after two consecutive confident frames
   * naming the same note, or at once when the full words and another cue agree. A confident
   * frame for a different note restarts the count.
   *
   * <p>A forced answer ({@link #best}) never repeats an earlier note's value once the newest
   * frame shows no banknote, points at another note, or the confident frame is older than
   * {@link #STALE_MS}: after moving to the next note the user hears "unsure", not the old value.
   */
  public static final class LiveVoter {
    /** How long a confident frame may stand in for a following noisy frame of the same note. */
    public static final long STALE_MS = 1500L;

    private Denomination streakNote;
    private int streak;
    private Result last;
    private Result lastConfident;
    private long lastConfidentAtMs;

    /** Returns the result to speak now, or null to keep looking. {@code nowMs} is monotonic. */
    public Result offer(Result r, long nowMs) {
      if (r == null) return null;
      last = r;
      if (r.verdict == Verdict.NO_NOTE) {
        // The note left the frame (or was swapped): its value must not come back on a tap.
        lastConfident = null;
        return null;
      }
      if (!r.isConfident()) return null;
      lastConfident = r;
      lastConfidentAtMs = nowMs;
      if (r.strongWords && r.agreeing.size() >= 2) return r;
      if (r.denomination == streakNote) streak++;
      else {
        streakNote = r.denomination;
        streak = 1;
      }
      return streak >= 2 ? r : null;
    }

    /** What to say if the user forces an answer now (tap / volume key). */
    public Result best(long nowMs) {
      if (last == null || last.isConfident()) return last;
      boolean sameNoteStillInView =
          lastConfident != null
              && nowMs - lastConfidentAtMs <= STALE_MS
              && last.verdict == Verdict.UNSURE
              && last.conflicting.isEmpty()
              && last.guess == lastConfident.denomination;
      return sameNoteStillInView ? lastConfident : last;
    }

    public void reset() {
      streakNote = null;
      streak = 0;
      last = null;
      lastConfident = null;
      lastConfidentAtMs = 0L;
    }
  }

  private BanknoteRecognizer() {}
}
