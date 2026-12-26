package org.rehber.bileklik;

import static org.junit.Assert.*;

import java.util.Arrays;
import org.junit.Test;

public class BanknoteRecognizerTest {
  private static final float NO_SIZE = Float.NaN;

  /** All chromatic mass in the 10-degree bin containing {@code deg}. */
  private static BanknoteRecognizer.HueSignature hue(int deg, float warmRel) {
    float[] bins = new float[BanknoteRecognizer.HueSignature.BINS];
    bins[deg / 10] = 1f;
    return BanknoteRecognizer.HueSignature.of(bins, 0.6f, warmRel, 140f);
  }

  private static BanknoteRecognizer.HueSignature hue(int deg) {
    return hue(deg, Float.NaN);
  }

  private static BanknoteRecognizer.HueSignature grey() {
    return BanknoteRecognizer.HueSignature.of(
        new float[BanknoteRecognizer.HueSignature.BINS], 0.02f, Float.NaN, 150f);
  }

  @Test
  public void numeralAndMatchingColourAgree() {
    BanknoteRecognizer.Result r = BanknoteRecognizer.recognize("200", hue(290));
    assertEquals(BanknoteRecognizer.Verdict.CONFIDENT, r.verdict);
    assertEquals(200, r.value());
    assertTrue(r.agreeing.contains(BanknoteRecognizer.Cue.NUMERAL));
    assertTrue(r.agreeing.contains(BanknoteRecognizer.Cue.COLOUR));
    assertEquals("200 Türk lirası. Rakam ve renk uyuşuyor.", r.speech);
    assertEquals("200 lira.", r.speechFor(UserProfile.EXPERT));

    assertEquals(100, BanknoteRecognizer.recognize("100", hue(215)).value());
    assertEquals(20, BanknoteRecognizer.recognize("20", hue(120)).value());
    assertEquals(10, BanknoteRecognizer.recognize("10", hue(355)).value());
    assertEquals(10, BanknoteRecognizer.recognize("10", hue(5)).value());
  }

  @Test
  public void fullDenominationWordsAloneAreEnough() {
    BanknoteRecognizer.Result r =
        BanknoteRecognizer.recognize("TÜRKİYE CUMHURİYET MERKEZ BANKASI\nİKİ YÜZ TÜRK LİRASI", null);
    assertEquals(BanknoteRecognizer.Verdict.CONFIDENT, r.verdict);
    assertEquals(200, r.value());
    assertTrue(r.strongWords);
    assertTrue(r.speech.contains("yazıdan"));
    // Diacritics dropped by OCR and "İKİ YÜZ" is never mistaken for 100.
    assertEquals(200, BanknoteRecognizer.recognize("IKI YUZ TURK LIRASI", null).value());
    assertEquals(10, BanknoteRecognizer.recognize("ON TÜRK LİRASI", null).value());
    assertEquals(50, BanknoteRecognizer.recognize("Elli Türk Lirası", grey()).value());
  }

  @Test
  public void singleWeakCueIsUnsureWithHoldingAdvice() {
    BanknoteRecognizer.Result r = BanknoteRecognizer.recognize("200", null);
    assertEquals(BanknoteRecognizer.Verdict.UNSURE, r.verdict);
    assertNull(r.denomination);
    assertTrue(r.speech.startsWith("Emin değilim"));
    assertTrue(r.speech.contains("düz"));
    assertTrue(r.speech.contains("yaklaştır"));
    assertTrue(r.speech.contains("ışık"));
    // Colour alone never names a value, and without printed cues it is "no banknote seen".
    BanknoteRecognizer.Result colourOnly = BanknoteRecognizer.recognize("", hue(215));
    assertEquals(BanknoteRecognizer.Verdict.NO_NOTE, colourOnly.verdict);
    assertTrue(colourOnly.speech.startsWith("Banknot göremedim"));
    assertEquals(
        BanknoteRecognizer.Verdict.NO_NOTE,
        BanknoteRecognizer.recognize("", null, 130f / 64f).verdict);
    // A bare value word without "Türk lirası" is not banknote evidence ("YÜZ kremi", "beş yıldız").
    assertEquals(
        BanknoteRecognizer.Verdict.NO_NOTE, BanknoteRecognizer.recognize("YİRMİ", null).verdict);
    // "ON" alone is an ordinary word, not ten lira.
    assertEquals(
        BanknoteRecognizer.Verdict.NO_NOTE, BanknoteRecognizer.recognize("ON", null).verdict);
  }

  @Test
  public void disagreementBetweenCuesIsUnsure() {
    BanknoteRecognizer.Result r = BanknoteRecognizer.recognize("200", hue(215));
    assertEquals(BanknoteRecognizer.Verdict.UNSURE, r.verdict);
    assertFalse(r.conflicting.isEmpty());
    assertTrue(r.speech.contains("farklı değer"));
    assertTrue(r.speech.contains("diğer yüzünü"));

    // Strong words for 100 against a 200 numeral: still unsure.
    BanknoteRecognizer.Result w = BanknoteRecognizer.recognize("YÜZ TÜRK LİRASI 200", null);
    assertEquals(BanknoteRecognizer.Verdict.UNSURE, w.verdict);
    assertTrue(w.conflicting.contains(BanknoteRecognizer.Cue.NUMERAL));

    // Two numerals with equal votes cancel out.
    assertEquals(
        BanknoteRecognizer.Verdict.UNSURE, BanknoteRecognizer.recognize("50\n20", null).verdict);
    // Full words agreeing with the numeral but contradicted by colour: unsure.
    assertEquals(
        BanknoteRecognizer.Verdict.UNSURE,
        BanknoteRecognizer.recognize("ELLİ TÜRK LİRASI 50", hue(215)).verdict);
  }

  @Test
  public void brownAndOrangeAreSplitByBrightnessOrLeftUndecided() {
    assertEquals(50, BanknoteRecognizer.recognize("50", hue(30, 0.95f)).value());
    assertEquals(5, BanknoteRecognizer.recognize("5", hue(30, 0.45f)).value());
    // "5" read off a bright orange note: the colour contradicts.
    BanknoteRecognizer.Result slip = BanknoteRecognizer.recognize("5", hue(30, 0.95f));
    assertEquals(BanknoteRecognizer.Verdict.UNSURE, slip.verdict);
    assertTrue(slip.conflicting.contains(BanknoteRecognizer.Cue.COLOUR));
    // In-between brightness backs both notes, so it cannot be the second cue.
    BanknoteRecognizer.Result tie = BanknoteRecognizer.recognize("50", hue(30, 0.70f));
    assertEquals(BanknoteRecognizer.Verdict.UNSURE, tie.verdict);
    assertTrue(tie.conflicting.isEmpty());
  }

  @Test
  public void repairsOcrDigitSlipsButIgnoresYearsAndSerials() {
    assertEquals(200, BanknoteRecognizer.recognize("2OO", hue(300)).value());
    assertEquals(100, BanknoteRecognizer.recognize("1O0", hue(220)).value());
    assertEquals(-1, BanknoteRecognizer.numeralValue("1970"));
    assertEquals(-1, BanknoteRecognizer.numeralValue("1211"));
    assertEquals(-1, BanknoteRecognizer.numeralValue("A123456789"));
    assertEquals(-1, BanknoteRecognizer.numeralValue("ON"));
    BanknoteRecognizer.Result legal =
        BanknoteRecognizer.recognize(
            "TÜRKİYE CUMHURİYET MERKEZ BANKASI 14 OCAK 1970 TARİH VE 1211 SAYILI KANUN", null);
    assertEquals(BanknoteRecognizer.Verdict.UNSURE, legal.verdict);
    assertTrue(legal.issuerContext);
  }

  @Test
  public void sizeCountsOnlyWhenItSinglesOutOneNote() {
    // 5 TL is 130 x 64 mm (2.03): no other E9 note is that short for its width.
    assertEquals(5, BanknoteRecognizer.recognize("5", null, 130f / 64f).value());
    assertEquals(200, BanknoteRecognizer.recognize("200", null, 160f / 72f).value());
    // 2.14 fits 100 TL and 10 TL: not a second cue.
    assertEquals(
        BanknoteRecognizer.Verdict.UNSURE,
        BanknoteRecognizer.recognize("100", null, 2.14f).verdict);
    // A clearly wrong outline contradicts.
    BanknoteRecognizer.Result r = BanknoteRecognizer.recognize("5", hue(25, 0.4f), 2.30f);
    assertEquals(BanknoteRecognizer.Verdict.UNSURE, r.verdict);
    assertTrue(r.conflicting.contains(BanknoteRecognizer.Cue.SIZE));
    assertEquals(160f / 72f, BanknoteRecognizer.Denomination.TL200.aspect(), 1e-6f);
  }

  @Test
  public void nothingBanknoteLikeAndDarkRoomsGetGuidance() {
    BanknoteRecognizer.Result none = BanknoteRecognizer.recognize("", grey());
    assertEquals(BanknoteRecognizer.Verdict.NO_NOTE, none.verdict);
    assertTrue(none.speech.startsWith("Banknot göremedim"));
    BanknoteRecognizer.HueSignature dark =
        BanknoteRecognizer.HueSignature.of(
            new float[BanknoteRecognizer.HueSignature.BINS], 0f, Float.NaN, 20f);
    assertTrue(BanknoteRecognizer.recognize("", dark).speech.startsWith("Ortam karanlık"));
  }

  @Test
  public void hueSignatureFromCameraPixels() {
    int violet = (160 << 16) | (60 << 8) | 200;
    int white = (245 << 16) | (245 << 8) | 245;
    int[] px = new int[100];
    Arrays.fill(px, 0, 60, violet);
    Arrays.fill(px, 60, 100, white);
    BanknoteRecognizer.HueSignature h = BanknoteRecognizer.HueSignature.fromRgb(px);
    assertEquals(0.6f, h.chromaticFraction, 1e-4f);
    assertEquals(200, BanknoteRecognizer.recognize("200", h).value());

    int orange = (250 << 16) | (150 << 8) | 40;
    int brown = (120 << 16) | (70 << 8) | 30;
    int[] o = new int[100];
    Arrays.fill(o, 0, 50, orange);
    Arrays.fill(o, 50, 100, white);
    assertTrue(BanknoteRecognizer.HueSignature.fromRgb(o).warmRelativeValue > 0.9f);
    int[] b = new int[100];
    Arrays.fill(b, 0, 50, brown);
    Arrays.fill(b, 50, 100, white);
    BanknoteRecognizer.HueSignature bh = BanknoteRecognizer.HueSignature.fromRgb(b);
    assertTrue(bh.warmRelativeValue < 0.6f);
    assertEquals(5, BanknoteRecognizer.recognize("5", bh).value());
    assertEquals(0f, BanknoteRecognizer.HueSignature.fromRgb(new int[0]).chromaticFraction, 0f);
  }

  @Test
  public void routesPhotoTextThatLooksLikeABanknote() {
    assertTrue(BanknoteRecognizer.looksLikeBanknote("TÜRKİYE CUMHURİYET MERKEZ BANKASI"));
    assertTrue(BanknoteRecognizer.looksLikeBanknote("elli türk lirası"));
    assertTrue(BanknoteRecognizer.looksLikeBanknote("TCMB"));
    assertFalse(BanknoteRecognizer.looksLikeBanknote("Fiyat: 50 TL"));
    assertFalse(BanknoteRecognizer.looksLikeBanknote("Merkez eczanesi"));
    assertFalse(BanknoteRecognizer.looksLikeBanknote(null));
  }

  @Test
  public void liveVoterWaitsForTwoMatchingFramesUnlessWordsAreFull() {
    BanknoteRecognizer.LiveVoter v = new BanknoteRecognizer.LiveVoter();
    assertNull(v.offer(BanknoteRecognizer.recognize("200", hue(290)), 0L));
    assertNull(v.offer(BanknoteRecognizer.recognize("", grey()), 150L));
    assertEquals(200, v.offer(BanknoteRecognizer.recognize("200", hue(290)), 300L).value());

    v.reset();
    assertNull(v.offer(BanknoteRecognizer.recognize("200", hue(290)), 0L));
    assertNull(v.offer(BanknoteRecognizer.recognize("100", hue(215)), 150L));
    assertNull(v.offer(BanknoteRecognizer.recognize("200", hue(290)), 300L));

    v.reset();
    BanknoteRecognizer.Result full =
        v.offer(BanknoteRecognizer.recognize("İKİ YÜZ TÜRK LİRASI 200", hue(290)), 0L);
    assertNotNull(full);
    assertEquals(200, full.value());

    v.reset();
    v.offer(BanknoteRecognizer.recognize("50", hue(30, 0.95f)), 0L);
    v.offer(BanknoteRecognizer.recognize("50", hue(215)), 150L);
    assertEquals(BanknoteRecognizer.Verdict.UNSURE, v.best(150L).verdict);
    v.reset();
    assertNull(v.best(0L));
  }

  @Test
  public void tapNeverSpeaksThePreviousNotesValue() {
    BanknoteRecognizer.LiveVoter v = new BanknoteRecognizer.LiveVoter();
    // One confident 200 frame, then the note leaves the frame: a tap must not say 200.
    v.offer(BanknoteRecognizer.recognize("200", hue(290)), 0L);
    v.offer(BanknoteRecognizer.recognize("", grey()), 150L);
    assertEquals(BanknoteRecognizer.Verdict.NO_NOTE, v.best(150L).verdict);
    // ...and a later partial frame does not bring the old value back.
    v.offer(BanknoteRecognizer.recognize("200", null), 300L);
    assertFalse(v.best(300L).isConfident());

    // Moved straight onto another note, only partly read so far: unsure, not the old 200.
    v.reset();
    v.offer(BanknoteRecognizer.recognize("200", hue(290)), 0L);
    v.offer(BanknoteRecognizer.recognize("100", null), 150L);
    assertFalse(v.best(150L).isConfident());

    // Same note still in view with one noisy frame: the fresh confident answer is kept...
    v.reset();
    v.offer(BanknoteRecognizer.recognize("200", hue(290)), 0L);
    v.offer(BanknoteRecognizer.recognize("200", null), 150L);
    assertEquals(200, v.best(150L).value());
    // ...but only briefly.
    assertFalse(v.best(BanknoteRecognizer.LiveVoter.STALE_MS + 1L).isConfident());
  }

  @Test
  public void pricesDatesTimesUnitsAndPhoneNumbersAreNotNumerals() {
    BanknoteRecognizer.Verdict none = BanknoteRecognizer.Verdict.NO_NOTE;
    // Blue price tag.
    assertEquals(none, BanknoteRecognizer.recognize("İNDİRİM 100,00 TL", hue(215)).verdict);
    assertEquals(none, BanknoteRecognizer.recognize("100 TL", hue(215)).verdict);
    assertEquals(none, BanknoteRecognizer.recognize("₺100", hue(215)).verdict);
    assertEquals(none, BanknoteRecognizer.recognize("100 ₺", hue(215)).verdict);
    assertEquals(none, BanknoteRecognizer.recognize("50 kuruş", hue(30, 0.95f)).verdict);
    assertEquals(none, BanknoteRecognizer.recognize("%50 indirim", hue(30, 0.95f)).verdict);
    // Red paper with a date or a time.
    assertEquals(none, BanknoteRecognizer.recognize("SKT 10.10.2025", hue(355)).verdict);
    assertEquals(none, BanknoteRecognizer.recognize("Tarih: 10/10/2025", hue(355)).verdict);
    assertEquals(none, BanknoteRecognizer.recognize("Saat 20:30", hue(120)).verdict);
    // Quantities on blue packaging.
    assertEquals(none, BanknoteRecognizer.recognize("100 ml", hue(215)).verdict);
    assertEquals(none, BanknoteRecognizer.recognize("100\nADET", hue(215)).verdict);
    assertEquals(none, BanknoteRecognizer.recognize("20 kg", hue(120)).verdict);
    // Phone number groups and zero-padded numbers.
    assertEquals(none, BanknoteRecognizer.recognize("0212 200 10 10", hue(355)).verdict);
    assertEquals(none, BanknoteRecognizer.recognize("05", hue(30, 0.45f)).verdict);
    assertEquals(none, BanknoteRecognizer.recognize("2025'te 100'den fazla", hue(215)).verdict);
  }

  @Test
  public void bareValueWordsAndColourAreNotABanknote() {
    // A blue "YÜZ kremi" jar.
    BanknoteRecognizer.Result jar = BanknoteRecognizer.recognize("YÜZ KREMİ", hue(215));
    assertEquals(BanknoteRecognizer.Verdict.NO_NOTE, jar.verdict);
    assertEquals(
        BanknoteRecognizer.Verdict.NO_NOTE,
        BanknoteRecognizer.recognize("Elli yıllık lezzet", hue(30, 0.95f)).verdict);
    assertEquals(
        BanknoteRecognizer.Verdict.NO_NOTE,
        BanknoteRecognizer.recognize("BEŞ YILDIZ", hue(30, 0.45f)).verdict);
    assertEquals(
        BanknoteRecognizer.Verdict.NO_NOTE,
        BanknoteRecognizer.recognize("Yirmi", hue(120), 142f / 68f).verdict);
  }

  @Test
  public void realNoteTextIsStillRecognised() {
    BanknoteRecognizer.Result face =
        BanknoteRecognizer.recognize(
            "TÜRKİYE CUMHURİYET MERKEZ BANKASI\n100\nYÜZ TÜRK LİRASI\nA123 456789\n100",
            hue(215));
    assertEquals(BanknoteRecognizer.Verdict.CONFIDENT, face.verdict);
    assertEquals(100, face.value());
    assertTrue(face.agreeing.contains(BanknoteRecognizer.Cue.NUMERAL));
    assertTrue(face.agreeing.contains(BanknoteRecognizer.Cue.WORDS));
    assertEquals(10, BanknoteRecognizer.recognize("ON TÜRK LİRASI\n10", hue(355)).value());
    assertEquals(20, BanknoteRecognizer.recognize("YİRMİ LİRA", null).value());
    assertEquals(50, BanknoteRecognizer.recognize("50.", hue(30, 0.95f)).value());
    assertEquals(200, BanknoteRecognizer.recognize("(200)", hue(290)).value());
    // Two corner numerals read on one line are still the note's numeral.
    assertEquals(200, BanknoteRecognizer.recognize("200 2OO", hue(290)).value());
  }

  // ---- light, glare and fingers ---------------------------------------------------------------

  private static final int[] PAPER = {232, 226, 210};

  private static double linear(double v) {
    v /= 255;
    return v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
  }

  private static int channel(double l) {
    double v = l <= 0.0031308 ? 12.92 * l : 1.055 * Math.pow(l, 1 / 2.4) - 0.055;
    return (int) Math.round(255 * Math.max(0, Math.min(1, v)));
  }

  /**
   * A note's centre as the camera gives it: ink dots over paper under a lamp. {@code gains} are the
   * lamp's linear R, G, B against daylight, with what the phone's white balance leaves of them.
   */
  private static int[] note(int[] ink, double[] gains, double glare, int seed) {
    java.util.Random r = new java.util.Random(seed);
    int[] px = new int[900];
    for (int i = 0; i < px.length; i++) {
      if (r.nextDouble() < glare) {
        px[i] = 0xFCFCFA;
        continue;
      }
      double cover = 0.1 + 0.9 * r.nextDouble();
      int p = 0;
      for (int c = 0; c < 3; c++)
        p = p << 8 | channel((linear(PAPER[c]) * (1 - cover) + linear(ink[c]) * cover) * gains[c] * 0.8);
      px[i] = p;
    }
    return px;
  }

  private static final double[] DAYLIGHT = {1, 1, 1};
  /** 2700 K bulb, 70 % corrected by the phone. */
  private static final double[] BULB = {1.24, 0.95, 0.62};

  @Test
  public void theNotesOwnPaperTakesTheLampsColourOut() {
    int[][] inks = {{190, 60, 60}, {80, 140, 80}, {225, 130, 55}, {70, 110, 170}, {120, 70, 150}};
    int[] values = {10, 20, 50, 100, 200};
    for (int i = 0; i < inks.length; i++)
      for (double[] light : new double[][] {DAYLIGHT, BULB}) {
        BanknoteRecognizer.HueSignature h =
            BanknoteRecognizer.HueSignature.fromRgb(note(inks[i], light, 0, 3));
        assertEquals(
            values[i] + (light == BULB ? " under a bulb" : " in daylight"),
            values[i],
            BanknoteRecognizer.recognize("" + values[i], h).value());
      }
    // Light must not turn one note into another: the bulb used to give every note the 50's hue.
    BanknoteRecognizer.HueSignature blue = BanknoteRecognizer.HueSignature.fromRgb(note(inks[3], BULB, 0, 3));
    assertFalse(BanknoteRecognizer.recognize("50", blue).isConfident());
  }

  @Test
  public void aReflectionDoesNotMakeAFiftyLookLikeAFive() {
    int[] orange = {225, 130, 55};
    for (double[] light : new double[][] {DAYLIGHT, BULB})
      for (double glare : new double[] {0, 0.12, 0.25}) {
        BanknoteRecognizer.HueSignature h = BanknoteRecognizer.HueSignature.fromRgb(note(orange, light, glare, 5));
        assertTrue("" + h.warmRelativeValue, h.warmRelativeValue > BanknoteRecognizer.BROWN_MAX_REL);
        // "5" is what is left of "50" when its zero is under the reflection.
        assertFalse(BanknoteRecognizer.recognize("5", h).isConfident());
      }
  }

  @Test
  public void aFrameWithoutPaperIsNotBleached() {
    // A violet cloth fills the window: its own colour must not be taken for the lamp's.
    int[] violet = new int[400];
    Arrays.fill(violet, (160 << 16) | (60 << 8) | 200);
    BanknoteRecognizer.HueSignature h = BanknoteRecognizer.HueSignature.fromRgb(violet);
    assertEquals(1f, h.chromaticFraction, 1e-4f);
    assertEquals(200, BanknoteRecognizer.recognize("200", h).value());
  }
}
