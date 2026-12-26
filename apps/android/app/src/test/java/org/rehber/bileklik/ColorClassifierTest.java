package org.rehber.bileklik;

import static org.junit.Assert.*;

import java.util.Arrays;
import org.junit.Test;

public class ColorClassifierTest {
  private static int[] solid(int r, int g, int b) {
    int[] arr = new int[100];
    Arrays.fill(arr, (r << 16) | (g << 8) | b);
    return arr;
  }

  @Test
  public void identifiesCommonTurkishColorsAccurately() {
    assertEquals("lacivert", ColorClassifier.classifyRgbSamples(solid(20, 35, 100)).primary);
    assertEquals("kırmızı", ColorClassifier.classifyRgbSamples(solid(210, 30, 30)).primary);
    assertEquals("yeşil", ColorClassifier.classifyRgbSamples(solid(40, 170, 60)).primary);
    assertEquals("sarı", ColorClassifier.classifyRgbSamples(solid(235, 220, 40)).primary);
    assertEquals("beyaz", ColorClassifier.classifyRgbSamples(solid(245, 245, 245)).primary);
    assertEquals("siyah", ColorClassifier.classifyRgbSamples(solid(10, 10, 10)).primary);
  }

  @Test
  public void detectsPatternedMultiColorGarments() {
    int[] striped = new int[100];
    for (int i = 0; i < 100; i++) {
      striped[i] = (i % 2 == 0) ? ((245 << 16) | (245 << 8) | 245) : ((20 << 16) | (35 << 8) | 100);
    }
    ColorClassifier.Result res = ColorClassifier.classifyRgbSamples(striped);
    assertTrue(res.patterned);
    assertTrue(res.message.contains("Çok renkli veya desenli"));
    assertTrue(res.message.contains("beyaz"));
    assertTrue(res.message.contains("lacivert"));
  }

  @Test
  public void warnsOnWarmIndoorBulbCastAndLowLightDarkConfusion() {
    // White cloth under warm 2700K tungsten lamp appears warm beige (high R/G vs low B).
    ColorClassifier.Result warmNoFlash = ColorClassifier.classifyRgbSamples(solid(210, 185, 130), false);
    assertTrue("Should detect warm indoor light cast", warmNoFlash.warmLightCast);
    assertTrue(warmNoFlash.message, warmNoFlash.message.contains("Sarı oda ışığı"));

    // Same RGB when phone flash (5500K neutral white) is on is actually beige, not warm-bulb cast.
    ColorClassifier.Result warmWithFlash = ColorClassifier.classifyRgbSamples(solid(210, 185, 130), true);
    assertFalse(warmWithFlash.warmLightCast);

    // Very dark fabric warns that black and navy can be confused.
    ColorClassifier.Result veryDark = ColorClassifier.classifyRgbSamples(solid(12, 14, 18), false);
    assertTrue(veryDark.lowLightUncertain);
    assertTrue(veryDark.message, veryDark.message.contains("lacivert"));
  }

  private static int lit(int r, int g, int b, double[] lamp) {
    int p = 0;
    int[] c = {r, g, b};
    for (int i = 0; i < 3; i++) {
      double v = c[i] / 255.0;
      v = (v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4)) * lamp[i] * 0.8;
      v = v <= 0.0031308 ? 12.92 * v : 1.055 * Math.pow(v, 1 / 2.4) - 0.055;
      p = p << 8 | (int) Math.round(255 * Math.max(0, Math.min(1, v)));
    }
    return p;
  }

  private static int[] filled(int px) {
    int[] arr = new int[100];
    Arrays.fill(arr, px);
    return arr;
  }

  /** 2700 K bulb, 70 % corrected by the phone (as in BanknoteRecognizerTest). */
  private static final double[] BULB = {1.24, 0.95, 0.62};

  @Test
  public void underAYellowBulbTheColourWithoutTheLampIsSaidToo() {
    int[] wall = filled(lit(235, 235, 230, BULB));
    // A white cloth next to a white wall looks beige: the answer must not stop at "Bej".
    ColorClassifier.Result white =
        ColorClassifier.classifyRgbSamples(filled(lit(240, 240, 240, BULB)), wall, false);
    assertEquals("bej", white.primary);
    assertTrue(white.message, white.message.contains("asıl renk beyaz olabilir"));
    assertTrue(white.message, white.message.contains("flaşla tekrar bak"));

    // Nothing in view to judge the lamp by, or a green wall: only the doubt, no guess.
    for (int[] around : new int[][] {null, new int[0], filled(0x3C8C46)}) {
      String message =
          ColorClassifier.classifyRgbSamples(filled(lit(240, 240, 240, BULB)), around, false).message;
      assertTrue(message, message.contains("Sarı oda ışığı"));
      assertFalse(message, message.contains("asıl renk"));
    }
    // Daylight and the phone's own light: the colour is said without a doubt, as before.
    double[] daylight = {1, 1, 1};
    int[] dayWall = filled(lit(235, 235, 230, daylight));
    assertEquals(
        "Beyaz.",
        ColorClassifier.classifyRgbSamples(filled(lit(250, 250, 250, daylight)), dayWall, false).message);
    assertEquals(
        "Bej.",
        ColorClassifier.classifyRgbSamples(filled(lit(240, 240, 240, BULB)), wall, true).message);
    // A saturated colour is not the lamp's doing.
    assertFalse(
        ColorClassifier.classifyRgbSamples(filled(lit(210, 30, 30, BULB)), wall, false)
            .message.contains("olabilir"));
  }

  @Test
  public void classifiesDirectYuvCenterCleanly() {
    int w = 64, h = 64;
    byte[] y = new byte[w * h];
    byte[] u = new byte[(w / 2) * (h / 2)];
    byte[] v = new byte[(w / 2) * (h / 2)];
    Arrays.fill(y, (byte) 240);
    Arrays.fill(u, (byte) 128);
    Arrays.fill(v, (byte) 128);
    ColorClassifier.Result res =
        ColorClassifier.classifyYuvCenter(y, w, u, v, w / 2, 1, w, h, true);
    assertEquals("beyaz", res.primary);
    assertFalse(res.warmLightCast);
  }
}
