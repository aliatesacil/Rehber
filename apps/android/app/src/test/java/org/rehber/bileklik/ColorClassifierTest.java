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
