package org.rehber.bileklik;

import java.util.ArrayList;
import java.util.Collections;
import java.util.EnumMap;
import java.util.EnumSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.regex.Pattern;

/**
 * Live framing coach for the phone camera: from word boxes (ML Kit {@code Text.Element}) it tells
 * whether the text is cut at an edge or too small, and the {@link Coach} speaks at most one short
 * hint every few seconds ("Telefonu biraz sola kaydır.", "Biraz yaklaştır.").
 *
 * <p>{@link #analyze} is a port of {@code services/ocr/app.py analyze_framing} with the same
 * constants (edge ratio 0.015, minimum confidence 50, small text 0.012) and its
 * {@code _edge_ink_sides} check of half-cut letters in the edge strips; FramingCoachTest repeats
 * tests/service/framing_test.py. Coordinates are those of the upright image (x right, y down):
 * with the back camera facing away from the user, the image's left is the user's left.
 */
public final class FramingCoach {
  static final double EDGE_RATIO = 0.015;
  static final double MIN_CONF = 50;
  static final double SMALL_TEXT_RATIO = 0.012;
  static final double INK_STRIP_RATIO = 0.02;
  static final double INK_MIN_TRANSITIONS = 3.0;

  public enum Aim {
    OK,
    LEFT,
    RIGHT,
    UP,
    DOWN,
    CLOSER,
    FARTHER
  }

  private static final Aim[] SIDES = {Aim.LEFT, Aim.RIGHT, Aim.UP, Aim.DOWN};

  /** One recognised word: box in upright image pixels, confidence 0..100 (NaN = not reported). */
  public static final class Word {
    final int left, top, width, height;
    final double conf;
    final String text;

    public Word(int left, int top, int width, int height, double conf, String text) {
      this.left = left;
      this.top = top;
      this.width = width;
      this.height = height;
      this.conf = conf;
      this.text = text == null ? "" : text;
    }

    boolean reliable() {
      return (Double.isNaN(conf) || conf >= MIN_CONF) && text.codePointCount(0, text.length()) >= 2;
    }
  }

  /** 8-bit luminance, upright, same size as the word boxes' image. */
  public interface Gray {
    int width();

    int height();

    /** 0..255 */
    int get(int x, int y);
  }

  public static final class Result {
    public final Aim aim;
    /** Cut sides, in the order left, right, up, down. */
    public final List<Aim> clipped;
    public final int words;
    public final double textHeightRatio, coverage, centerX, centerY, extentX, extentY;

    Result(Aim aim, List<Aim> clipped, int words, double ratio, double coverage, double cx, double cy, double ex, double ey) {
      this.aim = aim;
      this.clipped = Collections.unmodifiableList(clipped);
      this.words = words;
      this.textHeightRatio = ratio;
      this.coverage = coverage;
      this.centerX = cx;
      this.centerY = cy;
      this.extentX = ex;
      this.extentY = ey;
    }
  }

  /** Python round() (half to even), as used by the server. */
  private static int pyRound(double v) {
    return (int) Math.rint(v);
  }

  /** One aiming suggestion from word boxes; null when no reliable word was found. */
  public static Result analyze(List<Word> words, int width, int height, Gray gray) {
    return analyze(words, width, height, gray, 1);
  }

  /**
   * As {@link #analyze(List, int, int, Gray)}; {@code statStep} > 1 estimates the image's mean
   * and spread from every n-th pixel in both directions (the edge strips are always read in
   * full), so a phone frame costs a fraction of a millisecond more.
   */
  public static Result analyze(List<Word> words, int width, int height, Gray gray, int statStep) {
    if (width <= 0 || height <= 0 || words == null) return null;
    List<Word> good = new ArrayList<>();
    for (Word w : words) if (w.reliable()) good.add(w);
    if (good.isEmpty()) return null;
    int mx = Math.max(2, pyRound(width * EDGE_RATIO));
    int my = Math.max(2, pyRound(height * EDGE_RATIO));
    Map<Aim, Integer> touch = new EnumMap<>(Aim.class);
    for (Aim side : SIDES) touch.put(side, 0);
    for (Word w : good) {
      if (w.left <= mx) touch.merge(Aim.LEFT, 1, Integer::sum);
      if (w.left + w.width >= width - mx) touch.merge(Aim.RIGHT, 1, Integer::sum);
      if (w.top <= my) touch.merge(Aim.UP, 1, Integer::sum);
      if (w.top + w.height >= height - my) touch.merge(Aim.DOWN, 1, Integer::sum);
    }
    // One noisy word is not enough; in a frame with few words one word is.
    int need = good.size() <= 4 ? 1 : 2;
    // A horizontal cut leaves half letters: often one low-confidence "garbage" word at the edge.
    for (Word w : words) {
      if (w.text.trim().isEmpty()) continue;
      if (w.top <= my) touch.put(Aim.UP, Math.max(touch.get(Aim.UP), need));
      if (w.top + w.height >= height - my) touch.put(Aim.DOWN, Math.max(touch.get(Aim.DOWN), need));
    }
    for (Aim side : edgeInkSides(gray, good, statStep))
      touch.put(side, Math.max(touch.get(side), need));
    List<Aim> clipped = new ArrayList<>();
    for (Aim side : SIDES) if (touch.get(side) >= need) clipped.add(side);

    int[] heights = new int[good.size()];
    int x0 = Integer.MAX_VALUE, y0 = Integer.MAX_VALUE, x1 = Integer.MIN_VALUE, y1 = Integer.MIN_VALUE;
    for (int i = 0; i < good.size(); i++) {
      Word w = good.get(i);
      heights[i] = w.height;
      x0 = Math.min(x0, w.left);
      y0 = Math.min(y0, w.top);
      x1 = Math.max(x1, w.left + w.width);
      y1 = Math.max(y1, w.top + w.height);
    }
    java.util.Arrays.sort(heights);
    double ratio = heights[heights.length / 2] / (double) height;
    double coverage = ((double) (x1 - x0) * (y1 - y0)) / ((double) width * height);

    Aim aim;
    if ((clipped.contains(Aim.LEFT) && clipped.contains(Aim.RIGHT))
        || (clipped.contains(Aim.UP) && clipped.contains(Aim.DOWN))) aim = Aim.FARTHER;
    else if (!clipped.isEmpty()) {
      aim = clipped.get(0);
      for (Aim side : clipped) if (touch.get(side) > touch.get(aim)) aim = side;
    } else if (ratio < SMALL_TEXT_RATIO) aim = Aim.CLOSER;
    else aim = Aim.OK;
    return new Result(
        aim,
        clipped,
        good.size(),
        ratio,
        Math.min(1.0, coverage),
        (x0 + x1) / 2.0 / width,
        (y0 + y1) / 2.0 / height,
        (x1 - x0) / (double) width,
        (y1 - y0) / (double) height);
  }

  /**
   * Edges whose strip, level with the text block, holds half-cut letters: frequent dark/light
   * changes, which a plain shadow or the paper's edge does not make (server: _edge_ink_sides).
   */
  static Set<Aim> edgeInkSides(Gray gray, List<Word> words, int statStep) {
    int step = Math.max(1, statStep);
    Set<Aim> sides = EnumSet.noneOf(Aim.class);
    if (gray == null || words.isEmpty()) return sides;
    int w = gray.width(), h = gray.height();
    int minL = Integer.MAX_VALUE, maxR = Integer.MIN_VALUE, minT = Integer.MAX_VALUE, maxB = Integer.MIN_VALUE;
    for (Word wd : words) {
      minL = Math.min(minL, wd.left);
      maxR = Math.max(maxR, wd.left + wd.width);
      minT = Math.min(minT, wd.top);
      maxB = Math.max(maxB, wd.top + wd.height);
    }
    int x0 = Math.max(0, minL - 10), x1 = Math.min(w, maxR + 10);
    int y0 = Math.max(0, minT - 10), y1 = Math.min(h, maxB + 10);
    double sum = 0, sum2 = 0;
    long n = 0;
    for (int y = 0; y < h; y += step)
      for (int x = 0; x < w; x += step) {
        int v = gray.get(x, y);
        sum += v;
        sum2 += (double) v * v;
        n++;
      }
    if (n == 0) return sides;
    double mean = sum / n, std = Math.sqrt(Math.max(0, sum2 / n - mean * mean));
    if (std < 8) return sides;
    double cut = mean - 0.9 * std;
    int stripH = Math.max(3, pyRound(h * INK_STRIP_RATIO));
    int stripW = Math.max(3, pyRound(w * INK_STRIP_RATIO));
    if (bandHasText(gray, x0, 0, x1, stripH, true, cut)) sides.add(Aim.UP);
    if (bandHasText(gray, x0, h - stripH, x1, h, true, cut)) sides.add(Aim.DOWN);
    if (bandHasText(gray, 0, y0, stripW, y1, false, cut)) sides.add(Aim.LEFT);
    if (bandHasText(gray, w - stripW, y0, w, y1, false, cut)) sides.add(Aim.RIGHT);
    return sides;
  }

  private static boolean bandHasText(
      Gray g, int x0, int y0, int x1, int y1, boolean horizontal, double cut) {
    int lines = horizontal ? y1 - y0 : x1 - x0;
    int len = horizontal ? x1 - x0 : y1 - y0;
    if (lines <= 0 || len <= 0) return false;
    int hits = 0;
    for (int l = 0; l < lines; l++) {
      if (len < 40) continue;
      int dark = 0, transitions = 0;
      boolean prev = false;
      for (int i = 0; i < len; i++) {
        int v = horizontal ? g.get(x0 + i, y0 + l) : g.get(x0 + l, y0 + i);
        boolean d = v < cut;
        if (d) dark++;
        if (i > 0 && d != prev) transitions++;
        prev = d;
      }
      double frac = dark / (double) len;
      if (frac >= 0.03 && frac <= 0.6 && transitions * 100.0 / len >= INK_MIN_TRANSITIONS) hits++;
    }
    return hits >= Math.max(2, lines / 2);
  }

  /**
   * Words that touch the frame's edge (same margin as {@link #analyze}): half of them may be outside,
   * so "08.20" at the right edge can be the start of "08.2027". Low-confidence words count too.
   * A number counts up to half its height from the side: half a digit is often read as nothing. So
   * does a price in a line that starts outside: "(Kilogram fi)yatı 297,50 TL" (services/ocr/cut_frame.py).
   */
  public static List<String> edgeWords(List<Word> words, int width, int height) {
    List<String> out = new ArrayList<>();
    int mx = Math.max(2, pyRound(width * EDGE_RATIO)), my = Math.max(2, pyRound(height * EDGE_RATIO));
    for (Word w : words) {
      boolean number = hasDigit(w.text);
      int side = number ? Math.max(mx, w.height / 2) : mx;
      if (w.left <= side || w.top <= my || w.left + w.width >= width - side || w.top + w.height >= height - my
          || number && priceOfACutLine(w, words, mx))
        out.add(w.text);
    }
    return out;
  }

  /**
   * The amounts of a receipt that cannot be its total. ML Kit reads the names and the amounts as two
   * columns, so the first amount follows "TOPLAM"; services/ocr/cut_frame.py not_the_total.
   */
  public static List<String> notTheTotal(List<Word> words) {
    List<Word> totals = new ArrayList<>();
    for (Word w : words) if (TOTAL.matcher(w.text).matches()) totals.add(w);
    List<String> out = new ArrayList<>();
    if (totals.isEmpty()) return out;
    for (Word w : words)
      if (AMOUNT.matcher(w.text).find() && totals.stream().noneMatch(t -> belongs(w, t))) out.add(w.text);
    return out;
  }

  /** On the label's line, on a page tilted by up to 7 degrees, or just below it. */
  private static boolean belongs(Word amount, Word label) {
    int tall = Math.max(amount.height, label.height);
    double down = amount.top + amount.height / 2.0 - label.top - label.height / 2.0;
    int apart = Math.max(0, Math.max(amount.left - label.left - label.width, label.left - amount.left - amount.width));
    return Math.abs(down) <= 0.12 * apart + tall || (down > 0 && down <= 3 * tall);
  }

  private static final Pattern TOTAL =
      Pattern.compile("\\P{L}*(?:g\\P{L}?)?(?:toplam|ödenecek)\\P{L}*", Pattern.CASE_INSENSITIVE | Pattern.UNICODE_CASE);
  private static final Pattern AMOUNT = Pattern.compile("\\d[.,]\\d{2}(?!\\d)");

  private static boolean priceOfACutLine(Word price, List<Word> words, int mx) {
    boolean money = MONEY.matcher(price.text).find(), cut = false;
    Word next = null;
    for (Word w : words) {
      if (w == price || Math.abs(2 * w.top + w.height - 2 * price.top - price.height) > price.height) continue;
      if (w.left > price.left) next = next == null || w.left < next.left ? w : next;
      else cut |= w.left <= mx && w.text.chars().anyMatch(Character::isLetter) && !hasDigit(w.text);
    }
    return cut && (money || next != null && MONEY.matcher(next.text).lookingAt());
  }

  private static boolean hasDigit(String text) {
    return text.chars().anyMatch(Character::isDigit);
  }

  private static final Pattern MONEY =
      Pattern.compile("(?<!\\p{L})(?:tl|₺|lira)", Pattern.CASE_INSENSITIVE | Pattern.UNICODE_CASE);

  // ---- "closer" without word boxes ----------------------------------------------------------
  // The recogniser returns no words at all for very small print, so the word-box rule could never
  // say "closer" for it. Port of services/ocr/app.py detect_small_text: small print still leaves a
  // signature, rows with many dark/light changes in thin bands at a steady line pitch. Plain
  // paper, wood grain, checks and barcodes do not.
  static final int SMALL_STRIP_PX = 48, SMALL_MIN_CONTRAST = 40, SMALL_MIN_LINE_PX = 4;
  static final int SMALL_MIN_LINES = 3, SMALL_MIN_STRIPS = 2;
  static final double SMALL_MIN_TRANSITIONS = 4.0, SMALL_LINE_TRANSITIONS = 10.0;
  static final double SMALL_CLEAN_GAP = 0.01, SMALL_PITCH_TOLERANCE = 0.3, SMALL_MAX_BLOCK_HEIGHT = 0.85;

  /** A CLOSER result when the frame holds lines of print too small to read, else null. */
  public static Result detectSmallText(Gray gray) {
    int w = gray == null ? 0 : gray.width(), h = gray == null ? 0 : gray.height();
    if (w < 120 || h < 120) return null;
    int[] hist = new int[256];
    for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) hist[gray.get(x, y)]++;
    int lo = 0, hi = 255;
    while (lo < 255 && hist[lo] == 0) lo++;
    while (hi > 0 && hist[hi] == 0) hi--;
    if (hi <= lo) return null;
    // Min-max stretch, then the ink threshold halfway between the paper (median) and the darkest
    // level a few hundred pixels reach: small print is far under 1 % of the frame.
    double scale = 255.0 / (hi - lo);
    int[] stretched = new int[256];
    int[] stretchedHist = new int[256];
    for (int v = 0; v < 256; v++) {
      stretched[v] = Math.max(0, Math.min(255, (int) (v * scale - lo * scale)));
      stretchedHist[stretched[v]] += hist[v];
    }
    long total = (long) w * h, seen = 0;
    int paper = -1, darkest = -1;
    double few = Math.max(200, total * 0.0005);
    for (int v = 0; v < 256; v++) {
      seen += stretchedHist[v];
      if (darkest < 0 && seen >= few) darkest = v;
      if (paper < 0 && seen >= total / 2.0) paper = v;
    }
    if (paper - darkest < SMALL_MIN_CONTRAST) return null;
    double cut = (paper + darkest) / 2.0;

    int strips = Math.max(4, w / SMALL_STRIP_PX);
    int[] from = new int[strips], to = new int[strips];
    double step = (w - 1) / (double) strips;
    for (int s = 0; s < strips; s++) {
      double centre = (s + 0.5) * step;
      from[s] = Math.max(0, (int) (centre - step / 2 + 0.5));
      to[s] = Math.min(w - 1, (int) (centre + step / 2 + 0.5));
    }
    float[][] change = new float[strips][h], ink = new float[strips][h];
    for (int y = 0; y < h; y++)
      for (int s = 0; s < strips; s++) {
        int dark = 0, flips = 0;
        boolean now = stretched[gray.get(from[s], y)] < cut;
        for (int x = from[s]; x < to[s]; x++) {
          boolean next = stretched[gray.get(x + 1, y)] < cut;
          if (now) dark++;
          if (next != now) flips++;
          now = next;
        }
        int n = Math.max(1, to[s] - from[s]);
        change[s][y] = flips * 100f / n;
        ink[s][y] = dark / (float) n;
      }

    int maxH = Math.max(3, pyRound(SMALL_TEXT_RATIO * 1.6 * h));
    List<Integer> heights = new ArrayList<>();
    int hits = 0, first = strips, last = -1, top = h, bottom = 0;
    for (int s = 0; s < strips; s++) {
      List<int[]> lines = regularLines(bands(change[s], ink[s]), change[s], ink[s], maxH);
      if (lines.size() < SMALL_MIN_LINES) continue;
      for (int[] l : lines) heights.add(l[1]);
      hits++;
      first = Math.min(first, s);
      last = s;
      int[] end = lines.get(lines.size() - 1);
      top = Math.min(top, lines.get(0)[0]);
      bottom = Math.max(bottom, end[0] + end[1]);
    }
    if (hits < SMALL_MIN_STRIPS) return null;
    Collections.sort(heights);
    double ratio = heights.get(heights.size() / 2) / (double) h;
    if (ratio >= SMALL_TEXT_RATIO) return null; // readable size: not a "closer" problem
    double x0 = first / (double) strips, x1 = (last + 1) / (double) strips;
    double y0 = top / (double) h, y1 = bottom / (double) h;
    if (y1 - y0 > SMALL_MAX_BLOCK_HEIGHT) return null; // edge to edge: a texture, not a label
    return new Result(
        Aim.CLOSER, new ArrayList<>(), 0, ratio, (x1 - x0) * (y1 - y0), (x0 + x1) / 2, (y0 + y1) / 2,
        x1 - x0, y1 - y0);
  }

  /** Runs of text-like rows in one strip: {row, height}. */
  private static List<int[]> bands(float[] change, float[] ink) {
    List<int[]> bands = new ArrayList<>();
    int start = -1, gap = 0, n = change.length;
    for (int y = 0; y < n + 2; y++) {
      boolean on = y < n && change[y] >= SMALL_MIN_TRANSITIONS && ink[y] >= 0.02 && ink[y] <= 0.6;
      if (on) {
        if (start < 0) start = y;
        gap = 0;
      } else if (start >= 0 && ++gap > 1) { // one quiet row inside a letter row is allowed
        bands.add(new int[] {start, y - gap - start + 1});
        start = -1;
        gap = 0;
      }
    }
    // A big letter row cracks where only a few ascenders cross the strip; the white gap between two
    // lines is far wider than such a crack.
    List<int[]> merged = new ArrayList<>();
    for (int[] b : bands) {
      int[] p = merged.isEmpty() ? null : merged.get(merged.size() - 1);
      if (p != null && b[0] - (p[0] + p[1]) <= 0.25 * Math.max(p[1], b[1])) p[1] = b[0] + b[1] - p[0];
      else merged.add(b);
    }
    return merged;
  }

  /** The longest run of thin, letter-dense bands with a white row between them, at a steady pitch. */
  private static List<int[]> regularLines(List<int[]> bands, float[] change, float[] ink, int maxH) {
    List<int[]> best = new ArrayList<>(), run = new ArrayList<>();
    double pitch0 = -1;
    for (int[] b : bands) {
      if (b[1] < SMALL_MIN_LINE_PX || b[1] > maxH) continue;
      double density = 0;
      for (int y = b[0]; y < b[0] + b[1]; y++) density += change[y];
      if (density / b[1] < SMALL_LINE_TRANSITIONS) continue;
      if (!run.isEmpty()) {
        int[] prev = run.get(run.size() - 1);
        double pitch = b[0] - prev[0], ref = Math.max(prev[1], b[1]);
        float cleanest = Float.MAX_VALUE;
        for (int y = prev[0] + prev[1]; y < b[0]; y++) cleanest = Math.min(cleanest, ink[y]);
        boolean ok = cleanest <= SMALL_CLEAN_GAP;
        if (pitch0 < 0) ok &= 1.3 * ref <= pitch && pitch <= 3.5 * ref;
        else
          ok &=
              Math.abs(pitch - pitch0) <= SMALL_PITCH_TOLERANCE * pitch0
                  || Math.abs(pitch - 2 * pitch0) <= SMALL_PITCH_TOLERANCE * pitch0;
        if (ok) pitch0 = pitch0 < 0 ? pitch : pitch0;
        else {
          if (run.size() > best.size()) best = run;
          run = new ArrayList<>();
          pitch0 = -1;
        }
      }
      run.add(b);
    }
    return run.size() > best.size() ? run : best;
  }

  // ---- wording ------------------------------------------------------------------------------

  /** The server's wrist-camera hints, per profile (empty for OK). */
  public static String serverHint(Aim aim, UserProfile profile) {
    if (aim == null || aim == Aim.OK) return "";
    UserProfile p = profile == null ? UserProfile.STANDARD : profile;
    String[] t;
    switch (p) {
      case CHILD:
        t = new String[] {
          "Yazının bir kısmı solda kaldı. Bileğini biraz sola çevir.",
          "Yazının bir kısmı sağda kaldı. Bileğini biraz sağa çevir.",
          "Yazının bir kısmı yukarıda kaldı. Bileğini biraz kaldır.",
          "Yazının bir kısmı aşağıda kaldı. Bileğini biraz indir.",
          "Yazı çok büyük. Kâğıdı biraz uzaklaştır.",
          "Yazı çok küçük. Kâğıdı biraz yaklaştır."
        };
        break;
      case SENIOR:
        t = new String[] {
          "Yazının sol tarafı görünmedi. Bileğinizi biraz sola çevirip tekrar deneyin.",
          "Yazının sağ tarafı görünmedi. Bileğinizi biraz sağa çevirip tekrar deneyin.",
          "Yazının üst tarafı görünmedi. Bileğinizi biraz yukarı kaldırıp tekrar deneyin.",
          "Yazının alt tarafı görünmedi. Bileğinizi biraz aşağı indirip tekrar deneyin.",
          "Yazı görüntüye sığmıyor. Kâğıdı biraz uzaklaştırıp tekrar deneyin.",
          "Yazı çok küçük görünüyor. Kâğıdı biraz yaklaştırıp tekrar deneyin."
        };
        break;
      case EXPERT:
        t = new String[] {
          "Sol kesik; sola çevir.", "Sağ kesik; sağa çevir.", "Üst kesik; kaldır.",
          "Alt kesik; indir.", "Sığmıyor; uzaklaştır.", "Yazı küçük; yaklaştır."
        };
        break;
      case STANDARD:
      default:
        t = new String[] {
          "Yazının solu kadraj dışında kalmış; bileğini biraz sola çevirip tekrar oku.",
          "Yazının sağı kadraj dışında kalmış; bileğini biraz sağa çevirip tekrar oku.",
          "Yazının üstü kadraj dışında kalmış; bileğini biraz yukarı kaldırıp tekrar oku.",
          "Yazının altı kadraj dışında kalmış; bileğini biraz aşağı indirip tekrar oku.",
          "Yazı kadraja sığmıyor; kâğıdı biraz uzaklaştırıp tekrar oku.",
          "Yazı çok küçük görünüyor; kâğıdı biraz yaklaştırıp tekrar oku."
        };
    }
    return t[index(aim)];
  }

  /** Short live hints for a hand-held phone (the user moves the phone, not the wrist). */
  public static String phoneHint(Aim aim, UserProfile profile) {
    if (aim == null || aim == Aim.OK) return "";
    UserProfile p = profile == null ? UserProfile.STANDARD : profile;
    String[] t;
    switch (p) {
      case SENIOR:
        t = new String[] {
          "Telefonu biraz sola kaydırın.", "Telefonu biraz sağa kaydırın.",
          "Telefonu biraz yukarı kaldırın.", "Telefonu biraz aşağı indirin.",
          "Telefonu biraz uzaklaştırın.", "Telefonu biraz yaklaştırın."
        };
        break;
      case EXPERT:
        t = new String[] {"Sola.", "Sağa.", "Yukarı.", "Aşağı.", "Uzaklaştır.", "Yaklaştır."};
        break;
      case CHILD:
      case STANDARD:
      default:
        t = new String[] {
          "Sola kaydır.", "Sağa kaydır.", "Biraz yukarı kaldır.", "Biraz aşağı indir.",
          "Biraz uzaklaştır.", "Biraz yaklaştır."
        };
    }
    return t[index(aim)];
  }

  private static int index(Aim aim) {
    switch (aim) {
      case LEFT:
        return 0;
      case RIGHT:
        return 1;
      case UP:
        return 2;
      case DOWN:
        return 3;
      case FARTHER:
        return 4;
      case CLOSER:
      default:
        return 5;
    }
  }

  // ---- camera adapter ---------------------------------------------------------------------------

  /** {@code Surface.ROTATION_0..270} (0..3) as degrees. */
  public static int surfaceDegrees(int surfaceRotation) {
    return ((surfaceRotation % 4) + 4) % 4 * 90;
  }

  /**
   * Rotation that makes a camera frame upright on the screen, for {@code fromMediaImage} and
   * {@link #uprightLuma}: the sensor's mounting angle turned back by how far the screen is turned
   * from the device's natural orientation (the front camera is mirrored, so it adds). A phone held
   * upright (portrait lock, rotation 0) keeps the sensor angle; a large screen in landscape, where
   * Android 16 ignores the portrait lock, gets the frame upright again.
   */
  public static int imageRotation(int sensorOrientation, int displayDegrees, boolean frontFacing) {
    int r = frontFacing ? sensorOrientation + displayDegrees : sensorOrientation - displayDegrees;
    return ((r % 360) + 360) % 360;
  }

  /**
   * The camera's Y plane seen upright, as ML Kit reports boxes for {@code fromMediaImage(image,
   * rotation)}: rotation 90 turns the sensor image clockwise (upright width = sensor height).
   */
  public static Gray uprightLuma(byte[] y, int rowStride, int sensorW, int sensorH, int rotation) {
    return uprightLuma(java.nio.ByteBuffer.wrap(y), rowStride, sensorW, sensorH, rotation);
  }

  /** The same, read in place from the camera's buffer: valid only until that image is closed. */
  public static Gray uprightLuma(
      java.nio.ByteBuffer y, int rowStride, int sensorW, int sensorH, int rotation) {
    final int r = ((rotation % 360) + 360) % 360;
    final boolean swap = r == 90 || r == 270;
    final int w = swap ? sensorH : sensorW, h = swap ? sensorW : sensorH;
    return new Gray() {
      @Override
      public int width() {
        return w;
      }

      @Override
      public int height() {
        return h;
      }

      @Override
      public int get(int x, int yy) {
        int sx, sy;
        switch (r) {
          case 90:
            sx = yy;
            sy = sensorH - 1 - x;
            break;
          case 180:
            sx = sensorW - 1 - x;
            sy = sensorH - 1 - yy;
            break;
          case 270:
            sx = sensorW - 1 - yy;
            sy = x;
            break;
          default:
            sx = x;
            sy = yy;
        }
        return y.get(sy * rowStride + sx) & 0xFF;
      }
    };
  }

  // ---- live session ---------------------------------------------------------------------------

  /**
   * Turns per-frame results into at most one spoken hint every {@link #MIN_GAP_MS} (the same hint
   * not before {@link #SAME_HINT_GAP_MS}), only after the same aim held in {@link #STABLE_FRAMES}
   * frames in a row. While a cut is reported, the automatic read is held back for at most
   * {@link #HOLD_BUDGET_MS} per read so the user can re-aim; a tap always reads at once.
   */
  public static final class Coach {
    public static final long MIN_GAP_MS = 3500, SAME_HINT_GAP_MS = 7000, HOLD_BUDGET_MS = 4000;
    public static final int STABLE_FRAMES = 2;

    public static final class Decision {
      /** Hint to speak now, or null. */
      public final String speak;
      /** True: do not lock onto this frame's text yet. */
      public final boolean holdLock;

      Decision(String speak, boolean holdLock) {
        this.speak = speak;
        this.holdLock = holdLock;
      }
    }

    private final UserProfile profile;
    private Aim lastAim;
    private int streak;
    private long lastSpokenAt = Long.MIN_VALUE / 2;
    private Aim lastSpokenAim;
    private long holdStartedAt = -1;

    public Coach(UserProfile profile) {
      this.profile = profile;
    }

    /** New read: the hold budget starts again (hints keep their spacing). */
    public void restart() {
      holdStartedAt = -1;
      lastAim = null;
      streak = 0;
    }

    public Decision onFrame(Result r, long nowMs, boolean snapped) {
      Aim aim = r == null ? null : r.aim;
      if (aim == lastAim) streak++;
      else {
        lastAim = aim;
        streak = 1;
      }
      boolean problem = aim != null && aim != Aim.OK;
      String speak = null;
      if (problem && streak >= STABLE_FRAMES && nowMs - lastSpokenAt >= MIN_GAP_MS
          && (aim != lastSpokenAim || nowMs - lastSpokenAt >= SAME_HINT_GAP_MS)) {
        speak = phoneHint(aim, profile);
        lastSpokenAt = nowMs;
        lastSpokenAim = aim;
      }
      boolean hold = false;
      if (problem && !snapped) {
        if (holdStartedAt < 0) holdStartedAt = nowMs;
        hold = nowMs - holdStartedAt < HOLD_BUDGET_MS;
      }
      return new Decision(speak, hold);
    }
  }

  private FramingCoach() {}
}
