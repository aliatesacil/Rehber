package org.rehber.bileklik;

import static org.junit.Assert.*;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashSet;
import java.util.List;
import org.junit.Test;

/** Same cases as tests/service/framing_test.py (AnalyzeFramingTest, HorizontalCutTest). */
public class FramingCoachTest {
  private static final int W = 1000, H = 800;

  private static FramingCoach.Word w(int l, int t, int ww, int hh, double conf, String text) {
    return new FramingCoach.Word(l, t, ww, hh, conf, text);
  }

  private static List<FramingCoach.Word> centered(int n, int h) {
    List<FramingCoach.Word> out = new ArrayList<>();
    for (int i = 0; i < n; i++) out.add(w(300 + (i % 3) * 120, 300 + (i / 3) * 50, 100, h, 90, "kelime" + i));
    return out;
  }

  private static List<FramingCoach.Word> centered() {
    return centered(6, 30);
  }

  private static List<FramingCoach.Word> plus(List<FramingCoach.Word> a, FramingCoach.Word... more) {
    List<FramingCoach.Word> out = new ArrayList<>(a);
    out.addAll(Arrays.asList(more));
    return out;
  }

  private static FramingCoach.Result analyze(List<FramingCoach.Word> words) {
    return FramingCoach.analyze(words, W, H, null);
  }

  /** Mutable 8-bit image for the edge-ink tests (PIL rectangles are inclusive). */
  private static final class Img implements FramingCoach.Gray {
    final int[] px = new int[W * H];

    Img(int fill) {
      Arrays.fill(px, fill);
    }

    void rect(int x0, int y0, int x1, int y1, int v) {
      for (int y = Math.max(0, y0); y <= Math.min(H - 1, y1); y++)
        for (int x = Math.max(0, x0); x <= Math.min(W - 1, x1); x++) px[y * W + x] = v;
    }

    @Override
    public int width() {
      return W;
    }

    @Override
    public int height() {
      return H;
    }

    @Override
    public int get(int x, int y) {
      return px[y * W + x];
    }
  }

  @Test
  public void centeredTextIsOkAndSilent() {
    FramingCoach.Result f = analyze(centered());
    assertEquals(FramingCoach.Aim.OK, f.aim);
    assertTrue(f.clipped.isEmpty());
    assertEquals("", FramingCoach.serverHint(f.aim, UserProfile.STANDARD));
    assertEquals("", FramingCoach.phoneHint(f.aim, UserProfile.STANDARD));
  }

  @Test
  public void textCutOnTheRightSaysTurnRight() {
    FramingCoach.Result f =
        analyze(plus(centered(), w(900, 300, 99, 30, 90, "devamı"), w(905, 350, 95, 30, 85, "kesik")));
    assertEquals(FramingCoach.Aim.RIGHT, f.aim);
    assertTrue(f.clipped.contains(FramingCoach.Aim.RIGHT));
    assertTrue(FramingCoach.serverHint(f.aim, UserProfile.STANDARD).contains("sağa"));
    assertEquals("Sağa kaydır.", FramingCoach.phoneHint(f.aim, UserProfile.STANDARD));
  }

  @Test
  public void textCutAtTopSaysRaise() {
    FramingCoach.Result f =
        analyze(plus(centered(), w(300, 0, 100, 30, 90, "üst"), w(420, 3, 100, 30, 90, "satır")));
    assertEquals(FramingCoach.Aim.UP, f.aim);
    assertTrue(FramingCoach.serverHint(f.aim, UserProfile.STANDARD).contains("yukarı"));
  }

  @Test
  public void cutOnBothSidesSaysMoveFarther() {
    FramingCoach.Result f =
        analyze(
            plus(
                centered(),
                w(0, 300, 80, 30, 90, "sol"),
                w(2, 350, 80, 30, 90, "sol2"),
                w(920, 300, 80, 30, 90, "sağ"),
                w(921, 350, 79, 30, 90, "sağ2")));
    assertEquals(FramingCoach.Aim.FARTHER, f.aim);
    assertEquals(Arrays.asList(FramingCoach.Aim.LEFT, FramingCoach.Aim.RIGHT), f.clipped);
    assertEquals("Biraz uzaklaştır.", FramingCoach.phoneHint(f.aim, UserProfile.STANDARD));
  }

  @Test
  public void reportsTextBlockCentreAndExtent() {
    FramingCoach.Result f = analyze(centered());
    assertEquals(0.47, f.centerX, 1e-4);
    assertEquals(0.425, f.centerY, 1e-4);
    assertEquals(0.34, f.extentX, 1e-4);
    assertEquals(0.1, f.extentY, 1e-4);
  }

  @Test
  public void centreIgnoresUnreliableWords() {
    FramingCoach.Result f =
        analyze(plus(centered(), w(950, 750, 40, 30, 20, "gürültü"), w(10, 10, 40, 30, 95, "x")));
    assertEquals(0.47, f.centerX, 1e-4);
    assertEquals(0.425, f.centerY, 1e-4);
  }

  @Test
  public void tinyTextSaysMoveCloser() {
    FramingCoach.Result f = analyze(centered(6, 6));
    assertEquals(FramingCoach.Aim.CLOSER, f.aim);
    assertTrue(FramingCoach.serverHint(f.aim, UserProfile.STANDARD).contains("yaklaştır"));
    assertEquals("Biraz yaklaştır.", FramingCoach.phoneHint(f.aim, UserProfile.STANDARD));
  }

  @Test
  public void singleNoisyEdgeWordDoesNotTriggerInAFullFrame() {
    assertEquals(FramingCoach.Aim.OK, analyze(plus(centered(), w(995, 300, 5, 30, 90, "xx"))).aim);
  }

  @Test
  public void lowConfidenceWordsAreIgnored() {
    assertNull(analyze(Arrays.asList(w(0, 300, 80, 30, 20, "gürültü"), w(2, 350, 80, 30, 30, "leke"))));
    assertNull(FramingCoach.analyze(centered(), 0, H, null));
  }

  @Test
  public void profilesChangeWordingNotDirection() {
    FramingCoach.Result f =
        analyze(plus(centered(), w(900, 300, 99, 30, 90, "a1"), w(905, 350, 95, 30, 85, "b2")));
    UserProfile[] ps = {UserProfile.CHILD, UserProfile.STANDARD, UserProfile.SENIOR, UserProfile.EXPERT};
    HashSet<String> hints = new HashSet<>();
    for (UserProfile p : ps) hints.add(FramingCoach.serverHint(f.aim, p));
    assertEquals(4, hints.size());
    assertTrue(FramingCoach.serverHint(f.aim, UserProfile.SENIOR).contains("deneyin"));
    assertTrue(
        FramingCoach.serverHint(f.aim, UserProfile.EXPERT).length()
            < FramingCoach.serverHint(f.aim, UserProfile.STANDARD).length());
    for (FramingCoach.Aim aim : FramingCoach.Aim.values()) {
      boolean ok = aim == FramingCoach.Aim.OK;
      for (UserProfile p : ps) {
        assertEquals(ok, FramingCoach.serverHint(aim, p).isEmpty());
        assertEquals(ok, FramingCoach.phoneHint(aim, p).isEmpty());
      }
    }
    assertTrue(FramingCoach.phoneHint(FramingCoach.Aim.LEFT, UserProfile.SENIOR).endsWith("kaydırın."));
  }

  // ---- HorizontalCutTest ----

  @Test
  public void singleLowConfidenceFragmentAtTopMeansUp() {
    assertEquals(FramingCoach.Aim.UP, analyze(plus(centered(), w(320, 0, 140, 12, 22, "rindgik"))).aim);
  }

  @Test
  public void inkOfHalfCutLettersAtBottomMeansDown() {
    Img img = new Img(245);
    for (int x = 300; x < 660; x += 9) img.rect(x, H - 14, x + 3, H - 1, 20);
    assertEquals(FramingCoach.Aim.DOWN, FramingCoach.analyze(centered(), W, H, img).aim);
    // Estimating the image statistics from every 4th pixel gives the same answer.
    assertEquals(FramingCoach.Aim.DOWN, FramingCoach.analyze(centered(), W, H, img, 4).aim);
  }

  @Test
  public void solidShadowAtEdgeIsNotText() {
    Img img = new Img(245);
    img.rect(0, 0, W, 12, 30);
    assertEquals(FramingCoach.Aim.OK, FramingCoach.analyze(centered(), W, H, img).aim);
    assertEquals(FramingCoach.Aim.OK, FramingCoach.analyze(centered(), W, H, img, 4).aim);
  }

  // ---- phone specifics ----

  @Test
  public void mlKitWordsWithoutConfidenceStillCount() {
    List<FramingCoach.Word> words = new ArrayList<>();
    for (FramingCoach.Word x : centered()) words.add(w(x.left, x.top, x.width, x.height, Double.NaN, x.text));
    words.add(w(900, 300, 99, 30, Double.NaN, "devamı"));
    words.add(w(905, 350, 95, 30, Double.NaN, "kesik"));
    assertEquals(FramingCoach.Aim.RIGHT, analyze(words).aim);
  }

  @Test
  public void uprightLumaFollowsTheCameraRotation() {
    // Sensor 4 x 2, row stride 5 (padding). Pixel value = 10 * x + y.
    int sw = 4, sh = 2, stride = 5;
    byte[] y = new byte[stride * sh];
    for (int sy = 0; sy < sh; sy++) for (int sx = 0; sx < sw; sx++) y[sy * stride + sx] = (byte) (10 * sx + sy);
    FramingCoach.Gray r0 = FramingCoach.uprightLuma(y, stride, sw, sh, 0);
    assertEquals(4, r0.width());
    assertEquals(31, r0.get(3, 1));
    // 90: the sensor image turned clockwise; upright is 2 wide, 4 tall. Upright top-left is the
    // sensor's bottom-left, upright top-right the sensor's top-left.
    FramingCoach.Gray r90 = FramingCoach.uprightLuma(y, stride, sw, sh, 90);
    assertEquals(2, r90.width());
    assertEquals(4, r90.height());
    assertEquals(1, r90.get(0, 0));
    assertEquals(0, r90.get(1, 0));
    assertEquals(31, r90.get(0, 3));
    FramingCoach.Gray r180 = FramingCoach.uprightLuma(y, stride, sw, sh, 180);
    assertEquals(31, r180.get(0, 0));
    FramingCoach.Gray r270 = FramingCoach.uprightLuma(y, stride, sw, sh, 270);
    assertEquals(30, r270.get(0, 0));
    assertEquals(0, r270.get(0, 3));
  }

  @Test
  public void frameRotationFollowsTheScreenRotation() {
    // Surface.ROTATION_0..270 are 0..3.
    assertEquals(0, FramingCoach.surfaceDegrees(0));
    assertEquals(90, FramingCoach.surfaceDegrees(1));
    assertEquals(270, FramingCoach.surfaceDegrees(3));
    // Phone held upright (the portrait lock): the sensor angle, as before.
    assertEquals(90, FramingCoach.imageRotation(90, 0, false));
    assertEquals(270, FramingCoach.imageRotation(270, 0, false));
    // Large screen turned to landscape (Android 16 ignores the lock there): turned back.
    assertEquals(0, FramingCoach.imageRotation(90, 90, false));
    assertEquals(180, FramingCoach.imageRotation(90, 270, false));
    assertEquals(270, FramingCoach.imageRotation(90, 180, false));
    // Tablet whose natural orientation is landscape (sensor 0), held in portrait.
    assertEquals(270, FramingCoach.imageRotation(0, 90, false));
    assertEquals(90, FramingCoach.imageRotation(0, 270, false));
    // The front camera is mirrored: the screen rotation adds.
    assertEquals(0, FramingCoach.imageRotation(270, 90, true));
    assertEquals(180, FramingCoach.imageRotation(270, 270, true));
    for (int sensor : new int[] {0, 90, 180, 270})
      for (int screen : new int[] {0, 90, 180, 270}) {
        int r = FramingCoach.imageRotation(sensor, screen, false);
        assertTrue(r >= 0 && r < 360 && r % 90 == 0);
      }
  }

  @Test
  public void coachSpeaksAtMostOneStableHintEveryFewSecondsAndHoldsBriefly() {
    FramingCoach.Coach coach = new FramingCoach.Coach(UserProfile.STANDARD);
    FramingCoach.Result right =
        analyze(plus(centered(), w(900, 300, 99, 30, 90, "devamı"), w(905, 350, 95, 30, 85, "kesik")));
    FramingCoach.Result left =
        analyze(plus(centered(), w(0, 300, 99, 30, 90, "sol"), w(3, 350, 95, 30, 85, "kesik")));
    FramingCoach.Result ok = analyze(centered());
    FramingCoach.Coach.Decision d = coach.onFrame(right, 0, false);
    assertNull(d.speak); // one frame is not stable yet
    assertTrue(d.holdLock);
    d = coach.onFrame(right, 140, false);
    assertEquals("Sağa kaydır.", d.speak);
    assertTrue(d.holdLock);
    for (long t = 280; t < 3500; t += 140) assertNull(coach.onFrame(right, t, false).speak);
    // A different, stable hint after the minimum gap.
    coach.onFrame(left, 3600, false);
    assertEquals("Sola kaydır.", coach.onFrame(left, 3740, false).speak);
    // The hold budget runs out: the read goes ahead even if the user never re-aims.
    assertFalse(coach.onFrame(left, 4100, false).holdLock);
    // A tap never waits; a good frame never waits and is silent.
    FramingCoach.Coach fresh = new FramingCoach.Coach(UserProfile.STANDARD);
    assertFalse(fresh.onFrame(right, 0, true).holdLock);
    FramingCoach.Coach.Decision good = fresh.onFrame(ok, 140, false);
    assertNull(good.speak);
    assertFalse(good.holdLock);
    assertNull(fresh.onFrame(null, 280, false).speak);
    // The same hint is not repeated before SAME_HINT_GAP_MS.
    FramingCoach.Coach same = new FramingCoach.Coach(UserProfile.EXPERT);
    same.onFrame(right, 0, false);
    assertEquals("Sağa.", same.onFrame(right, 140, false).speak);
    assertNull(same.onFrame(right, 4000, false).speak);
    assertEquals("Sağa.", same.onFrame(right, 7200, false).speak);
  }

  // ---- words at the frame's edge, and print too small for word boxes -------------------------

  @Test
  public void wordsTouchingTheEdgeAreReported() {
    List<FramingCoach.Word> words =
        plus(centered(), w(900, 300, 99, 30, 90, "08.20"), w(0, 350, 60, 30, 20, "00"), w(500, 780, 80, 20, 90, "alt"));
    assertEquals(Arrays.asList("08.20", "00", "alt"), FramingCoach.edgeWords(words, W, H));
    assertTrue(FramingCoach.edgeWords(centered(), W, H).isEmpty());
  }

  @Test
  public void aNumberHalfADigitFromTheEdgeMayBeCut() {
    // Half a digit is often read as nothing: "48,75" leaves "8,75" and a gap.
    assertEquals(
        Arrays.asList("8,75"), FramingCoach.edgeWords(Arrays.asList(w(30, 300, 200, 80, 90, "8,75"), w(30, 500, 200, 80, 90, "TUZ")), W, H));
    assertTrue(FramingCoach.edgeWords(Arrays.asList(w(60, 300, 200, 80, 90, "48,75")), W, H).isEmpty());
  }

  @Test
  public void aPriceWhoseNameStartsOutsideTheFrameIsNotThePrice() {
    // "Kilogram fiyatı 297,50 TL" cut to "yatı 297,50 TL": the price of a kilo.
    assertEquals(
        Arrays.asList("yatı", "297,50"),
        FramingCoach.edgeWords(Arrays.asList(w(0, 300, 60, 30, 90, "yatı"), w(75, 302, 100, 30, 90, "297,50"), w(190, 300, 40, 30, 90, "TL")), W, H));
    // One letter left of the name: "ESKİ FİYA(T) 749,90 TL".
    assertTrue(
        FramingCoach.edgeWords(Arrays.asList(w(0, 300, 20, 30, 90, "T"), w(75, 302, 100, 30, 90, "749,90"), w(190, 300, 40, 30, 90, "TL")), W, H)
            .contains("749,90"));
    assertEquals(
        Arrays.asList("YNİR"),
        FramingCoach.edgeWords(Arrays.asList(w(0, 300, 60, 30, 90, "YNİR"), w(75, 300, 60, 30, 90, "500"), w(150, 300, 20, 30, 90, "g"),
            w(200, 400, 100, 30, 90, "48,75"), w(310, 400, 40, 30, 90, "TL")), W, H));
  }

  @Test
  public void anAmountFarFromTheWordTotalIsNotTheTotal() {
    // Read as columns: "EKMEK SÜT TOPLAM 12,50 38,90 392,60" gave "Toplam 12,50 TL".
    for (int tilt : new int[] {0, -50}) { // 4 degrees: the amounts stand 50 px higher
      List<FramingCoach.Word> receipt = new ArrayList<>();
      String[] names = {"EKMEK", "SÜT", "TOPLAM"}, amounts = {"*12,50", "*38,90", "*392,60"};
      for (int i = 0; i < 3; i++) receipt.add(w(100, 100 + 150 * i, 160, 40, 90, names[i]));
      for (int i = 0; i < 3; i++) receipt.add(w(750, 100 + 150 * i + tilt, 120, 40, 90, amounts[i]));
      assertEquals(Arrays.asList("*12,50", "*38,90"), FramingCoach.notTheTotal(receipt));
    }
    assertTrue(FramingCoach.notTheTotal(Arrays.asList(w(100, 100, 100, 40, 90, "Fiyat"), w(100, 500, 120, 40, 90, "48,75"))).isEmpty());
    assertTrue(FramingCoach.notTheTotal(Arrays.asList(w(100, 100, 100, 40, 90, "Toplam:"), w(100, 200, 200, 60, 90, "392,60"))).isEmpty());
    CriticalValueLock.Decision d =
        CriticalValueLock.ofTwoReadings("EKMEK\nTOPLAM\n*12,50\n*392,60", "EKMEK\nTOPLAM\n*12,50\n*392,60", Arrays.asList("*12,50"), java.time.LocalDate.of(2026, 12, 27));
    assertTrue(d.unconfirmed.contains(SmartTextAnalyzer.Field.PRICE));
  }

  private static final class Page implements FramingCoach.Gray {
    final int w, h;
    final int[] px;

    Page(int w, int h, int fill) {
      this.w = w;
      this.h = h;
      px = new int[w * h];
      Arrays.fill(px, fill);
    }

    void rect(int x0, int y0, int x1, int y1, int v) {
      for (int y = Math.max(0, y0); y < Math.min(h, y1); y++)
        for (int x = Math.max(0, x0); x < Math.min(w, x1); x++) px[y * w + x] = v;
    }

    /** Lines of letter-like strokes, {@code size} px high. */
    Page print(int left, int top, int lines, int letters, int size) {
      java.util.Random r = new java.util.Random(9);
      int stroke = Math.max(1, size / 6);
      for (int l = 0; l < lines; l++)
        for (int i = 0; i < letters; i++) {
          if (r.nextInt(6) == 0) continue; // a space
          int x = left + i * (size * 3 / 4), y = top + l * (size * 2);
          rect(x, y, x + stroke, y + size, 20);
          if (r.nextBoolean()) rect(x, y, x + size / 2, y + stroke, 20);
          if (r.nextBoolean()) rect(x + size / 2 - stroke, y, x + size / 2, y + size, 20);
        }
      return this;
    }

    @Override
    public int width() {
      return w;
    }

    @Override
    public int height() {
      return h;
    }

    @Override
    public int get(int x, int y) {
      return px[y * w + x];
    }
  }

  @Test
  public void linesTooSmallToReadSayCloser() {
    FramingCoach.Result r = FramingCoach.detectSmallText(new Page(960, 1280, 236).print(250, 400, 7, 50, 8));
    assertNotNull(r);
    assertEquals(FramingCoach.Aim.CLOSER, r.aim);
    assertTrue(r.textHeightRatio < FramingCoach.SMALL_TEXT_RATIO);
    assertTrue(r.centerX > 0.3 && r.centerX < 0.6 && r.centerY > 0.3 && r.centerY < 0.5);
    // The coach says it once two checks in a row agree.
    FramingCoach.Coach coach = new FramingCoach.Coach(UserProfile.STANDARD);
    assertNull(coach.onFrame(r, 0, false).speak);
    assertEquals("Biraz yaklaştır.", coach.onFrame(r, 500, false).speak);
  }

  @Test
  public void readablePrintAndFramesWithoutPrintSayNothing() {
    assertNull("readable size", FramingCoach.detectSmallText(new Page(960, 1280, 236).print(100, 300, 7, 20, 36)));
    assertNull("plain paper", FramingCoach.detectSmallText(new Page(960, 1280, 236)));
    Page checker = new Page(960, 1280, 230);
    for (int y = 0; y < 1280; y += 12)
      for (int x = (y / 12) % 2 * 12; x < 960; x += 24) checker.rect(x, y, x + 12, y + 12, 60);
    assertNull("checked cloth", FramingCoach.detectSmallText(checker));
    Page barcode = new Page(960, 1280, 240);
    for (int i = 0, x = 200; x < 760; i++, x += 7) barcode.rect(x, 400, x + 3 + i % 3, 800, 20);
    assertNull("barcode", FramingCoach.detectSmallText(barcode));
    Page grid = new Page(960, 1280, 240);
    for (int v = 0; v < 1280; v += 18) {
      grid.rect(v, 0, v + 1, 1280, 120);
      grid.rect(0, v, 960, v + 1, 120);
    }
    assertNull("squared paper", FramingCoach.detectSmallText(grid));
    assertNull(FramingCoach.detectSmallText(new Page(80, 80, 200)));
    assertNull(FramingCoach.detectSmallText(null));
  }
}
