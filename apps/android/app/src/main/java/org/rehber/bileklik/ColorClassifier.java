package org.rehber.bileklik;

import android.graphics.Bitmap;
import java.nio.ByteBuffer;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * Offline (<5 ms) center-region Turkish color classifier for blind users.
 * Classifies 16 clear Turkish color names with light/dark nuance, detects patterned /
 * multi-colored garments, and warns about dark rooms or warm tungsten indoor bulbs (2700-3000K)
 * that can shift dark blue toward black or white toward beige. Under such a bulb the colour without
 * the lamp's tint is said as a second possibility when something near white is in view to judge the
 * lamp by; it never replaces the seen colour, because a beige wall in daylight looks the same.
 */
public final class ColorClassifier {
  public static final class Result {
    public final String primary;
    public final String secondary;
    public final boolean patterned;
    public final float confidence;
    public final float meanLuma;
    public final boolean warmLightCast;
    public final boolean lowLightUncertain;
    public final String message;

    Result(
        String primary,
        String secondary,
        boolean patterned,
        float confidence,
        float meanLuma,
        boolean warmLightCast,
        boolean lowLightUncertain,
        String message) {
      this.primary = primary;
      this.secondary = secondary;
      this.patterned = patterned;
      this.confidence = confidence;
      this.meanLuma = meanLuma;
      this.warmLightCast = warmLightCast;
      this.lowLightUncertain = lowLightUncertain;
      this.message = message;
    }
  }

  /** Classifies an array of packed 0xRRGGBB integers (pure JVM, zero Android dependencies). */
  public static Result classifyRgbSamples(int[] rgbSamples) {
    return classifyRgbSamples(rgbSamples, false);
  }

  /**
   * Classifies RGB samples with optional {@code torchOn} context (phone LED flash is ~5500K
   * daylight-balanced, suppressing false warm-bulb warnings).
   */
  public static Result classifyRgbSamples(int[] rgbSamples, boolean torchOn) {
    return classifyRgbSamples(rgbSamples, null, torchOn);
  }

  /** {@code around}: samples of the whole frame, the reference for the lamp's own colour, or null. */
  static Result classifyRgbSamples(int[] rgbSamples, int[] around, boolean torchOn) {
    if (rgbSamples == null || rgbSamples.length == 0) {
      return new Result("bilinmiyor", null, false, 0f, 0f, false, true, "Renk algılanamadı.");
    }
    HashMap<String, Integer> counts = new HashMap<>();
    long lumaSum = 0;
    long rSum = 0, gSum = 0, bSum = 0;
    for (int px : rgbSamples) {
      int r = (px >> 16) & 0xFF;
      int g = (px >> 8) & 0xFF;
      int b = px & 0xFF;
      rSum += r;
      gSum += g;
      bSum += b;
      lumaSum += (77L * r + 150L * g + 29L * b) >> 8;
      String name = rgbToTurkishColor(r, g, b);
      Integer prev = counts.get(name);
      counts.put(name, prev == null ? 1 : prev + 1);
    }
    int total = rgbSamples.length;
    float meanLuma = (float) lumaSum / total;
    float meanR = (float) rSum / total;
    float meanG = (float) gSum / total;
    float meanB = (float) bSum / total;

    List<Map.Entry<String, Integer>> ranked = new ArrayList<>(counts.entrySet());
    ranked.sort((a, b) -> Integer.compare(b.getValue(), a.getValue()));

    String primary = ranked.get(0).getKey();
    float confidence = (float) ranked.get(0).getValue() / total;
    String secondary =
        ranked.size() > 1 && ((float) ranked.get(1).getValue() / total) >= 0.20f
            ? ranked.get(1).getKey()
            : null;
    boolean patterned = confidence < 0.58f && secondary != null;

    // Warm indoor bulb cast (2700-3000K): strong red/yellow shift relative to blue on
    // neutral/beige/dark tones (not true saturated red/orange/yellow objects).
    boolean warmCandidateColor =
        "bej".equals(primary)
            || "beyaz".equals(primary)
            || "açık gri".equals(primary)
            || "gri".equals(primary)
            || "koyu gri".equals(primary)
            || "kahverengi".equals(primary)
            || "siyah".equals(primary)
            || "lacivert".equals(primary);
    boolean warmLightCast =
        !torchOn
            && warmCandidateColor
            && meanLuma >= 22f
            && meanR > meanB * 1.32f
            && meanG > meanB * 1.15f
            && (meanR - meanB) >= 24f;

    boolean lowLightUncertain = meanLuma < 36f;

    String cap = Character.toUpperCase(primary.charAt(0)) + primary.substring(1);
    String message;
    if (patterned) {
      message = "Çok renkli veya desenli. Baskın renkler: " + primary + " ve " + secondary + ".";
    } else {
      message = cap + ".";
    }
    if (meanLuma < 22f && "siyah".equals(primary)) {
      message = "Siyah veya ortam çok karanlık. Siyah ve lacivert karışabilir, flaşla kontrol et.";
    } else if (meanLuma < 36f && ("siyah".equals(primary) || "lacivert".equals(primary))) {
      message = "Ortam karanlık, siyah ve lacivert karışabilir. " + message;
    } else if (meanLuma < 30f) {
      message = "Ortam karanlık, renk belirsiz olabilir. " + message;
    } else if (warmLightCast) {
      String unlit = patterned ? null : withoutLamp(rgbSamples, around);
      message =
          message
              + (unlit == null || unlit.equals(primary)
                  ? " Sarı oda ışığı rengi değiştirebilir; gün ışığında veya flaşla tekrar bak."
                  : " Sarı oda ışığı rengi değiştirebilir, asıl renk " + unlit
                      + " olabilir; gün ışığında veya flaşla tekrar bak.");
    }
    return new Result(
        primary, secondary, patterned, confidence, meanLuma, warmLightCast, lowLightUncertain, message);
  }

  /** The main colour once the lamp's yellow is taken out; null when nothing near white shows it. */
  private static String withoutLamp(int[] rgbSamples, int[] around) {
    double[] gains =
        around == null ? null : BanknoteRecognizer.HueSignature.lampGains(around);
    if (gains == null || gains[0] >= 1 || gains[2] <= 1) return null;
    // Green and blue are raised to the red, not all three to their mean: white stays bright.
    gains = new double[] {1, gains[1] / gains[0], gains[2] / gains[0]};
    return classifyRgbSamples(
            BanknoteRecognizer.HueSignature.relight(rgbSamples, gains), null, true)
        .primary;
  }

  /** Samples center 44% region of an Android Bitmap in <3 ms without allocating a cropped copy. */
  public static Result classifyBitmap(Bitmap bmp) {
    return classifyBitmap(bmp, false);
  }

  public static Result classifyBitmap(Bitmap bmp, boolean torchOn) {
    if (bmp == null || bmp.getWidth() <= 0 || bmp.getHeight() <= 0) {
      return new Result("bilinmiyor", null, false, 0f, 0f, false, true, "Renk algılanamadı.");
    }
    return classifyRgbSamples(bitmapSamples(bmp, 0.28f), bitmapSamples(bmp, 0f), torchOn);
  }

  private static int[] bitmapSamples(Bitmap bmp, float margin) {
    int w = bmp.getWidth(), h = bmp.getHeight();
    int x0 = (int) (w * margin), x1 = Math.max(x0 + 1, (int) (w * (1f - margin)));
    int y0 = (int) (h * margin), y1 = Math.max(y0 + 1, (int) (h * (1f - margin)));
    int stepX = Math.max(1, (x1 - x0) / 36);
    int stepY = Math.max(1, (y1 - y0) / 36);
    int cols = (x1 - x0 + stepX - 1) / stepX;
    int rows = (y1 - y0 + stepY - 1) / stepY;
    int[] samples = new int[cols * rows];
    int idx = 0;
    for (int y = y0; y < y1 && idx < samples.length; y += stepY) {
      for (int x = x0; x < x1 && idx < samples.length; x += stepX) {
        samples[idx++] = bmp.getPixel(x, y) & 0x00FFFFFF;
      }
    }
    if (idx < samples.length) {
      int[] trimmed = new int[idx];
      System.arraycopy(samples, 0, trimmed, 0, idx);
      samples = trimmed;
    }
    return samples;
  }

  /** Fast direct YUV_420_888 center-crop sampler for live Camera2 frames (zero Bitmap alloc). */
  public static Result classifyYuvCenter(
      byte[] yPlane,
      int yRowStride,
      byte[] uPlane,
      byte[] vPlane,
      int uvRowStride,
      int uvPixelStride,
      int width,
      int height) {
    return classifyYuvCenter(
        yPlane, yRowStride, uPlane, vPlane, uvRowStride, uvPixelStride, width, height, false);
  }

  public static Result classifyYuvCenter(
      byte[] yPlane,
      int yRowStride,
      byte[] uPlane,
      byte[] vPlane,
      int uvRowStride,
      int uvPixelStride,
      int width,
      int height,
      boolean torchOn) {
    if (yPlane == null || uPlane == null || vPlane == null) {
      return new Result("bilinmiyor", null, false, 0f, 0f, false, true, "Renk algılanamadı.");
    }
    return classifyYuvCenter(
        ByteBuffer.wrap(yPlane), yRowStride, ByteBuffer.wrap(uPlane), ByteBuffer.wrap(vPlane),
        uvRowStride, uvPixelStride, width, height, torchOn);
  }

  /** The same, read in place from the camera's buffers. */
  public static Result classifyYuvCenter(
      ByteBuffer yPlane,
      int yRowStride,
      ByteBuffer uPlane,
      ByteBuffer vPlane,
      int uvRowStride,
      int uvPixelStride,
      int width,
      int height,
      boolean torchOn) {
    if (yPlane == null || uPlane == null || vPlane == null || width <= 0 || height <= 0) {
      return new Result("bilinmiyor", null, false, 0f, 0f, false, true, "Renk algılanamadı.");
    }
    int[] samples =
        yuvCenterSamples(
            yPlane, yRowStride, uPlane, vPlane, uvRowStride, uvPixelStride, width, height, 0.44f);
    int[] frame =
        yuvCenterSamples(
            yPlane, yRowStride, uPlane, vPlane, uvRowStride, uvPixelStride, width, height, 1f);
    return classifyRgbSamples(samples, frame, torchOn);
  }

  /**
   * Converts a centred {@code fraction x fraction} window of a YUV_420_888 frame to packed
   * 0xRRGGBB samples on a ~32x32 grid (shared by the colour and banknote readers).
   */
  static int[] yuvCenterSamples(
      ByteBuffer yPlane,
      int yRowStride,
      ByteBuffer uPlane,
      ByteBuffer vPlane,
      int uvRowStride,
      int uvPixelStride,
      int width,
      int height,
      float fraction) {
    if (yPlane == null || uPlane == null || vPlane == null || width <= 0 || height <= 0) {
      return new int[0];
    }
    float margin = (1f - Math.max(0.05f, Math.min(1f, fraction))) / 2f;
    int x0 = (int) (width * margin), x1 = Math.max(x0 + 1, (int) (width * (1f - margin)));
    int y0 = (int) (height * margin), y1 = Math.max(y0 + 1, (int) (height * (1f - margin)));
    int stepX = Math.max(2, (x1 - x0) / 32);
    int stepY = Math.max(2, (y1 - y0) / 32);
    int maxSamples = ((x1 - x0) / stepX + 2) * ((y1 - y0) / stepY + 2);
    int[] samples = new int[maxSamples];
    int idx = 0;
    for (int y = y0; y < y1 && idx < samples.length; y += stepY) {
      int yRow = y * yRowStride;
      int uvRow = (y >> 1) * uvRowStride;
      for (int x = x0; x < x1 && idx < samples.length; x += stepX) {
        int yIdx = yRow + x;
        int uvIdx = uvRow + (x >> 1) * uvPixelStride;
        if (yIdx >= yPlane.limit() || uvIdx >= uPlane.limit() || uvIdx >= vPlane.limit()) continue;
        int yy = (yPlane.get(yIdx) & 0xFF);
        int uu = (uPlane.get(uvIdx) & 0xFF) - 128;
        int vv = (vPlane.get(uvIdx) & 0xFF) - 128;
        int r = clamp255(yy + ((1436 * vv) >> 10));
        int g = clamp255(yy - ((352 * uu + 731 * vv) >> 10));
        int b = clamp255(yy + ((1815 * uu) >> 10));
        samples[idx++] = (r << 16) | (g << 8) | b;
      }
    }
    int[] trimmed = new int[idx];
    System.arraycopy(samples, 0, trimmed, 0, idx);
    return trimmed;
  }

  private static int clamp255(int v) {
    return v < 0 ? 0 : Math.min(255, v);
  }

  static String rgbToTurkishColor(int r, int g, int b) {
    float rf = r / 255f, gf = g / 255f, bf = b / 255f;
    float max = Math.max(rf, Math.max(gf, bf));
    float min = Math.min(rf, Math.min(gf, bf));
    float delta = max - min;
    float v = max;
    float s = max == 0f ? 0f : delta / max;
    float deg = 0f;
    if (delta > 1e-5f) {
      if (max == rf) deg = 60f * (((gf - bf) / delta) % 6f);
      else if (max == gf) deg = 60f * (((bf - rf) / delta) + 2f);
      else deg = 60f * (((rf - gf) / delta) + 4f);
      if (deg < 0f) deg += 360f;
    }

    if (v < 0.16f) return "siyah";
    if (s < 0.14f || (v > 0.88f && s < 0.12f)) {
      if (v > 0.82f) return "beyaz";
      if (v < 0.42f) return "koyu gri";
      if (v > 0.66f) return "açık gri";
      return "gri";
    }
    if (deg >= 15f && deg < 48f && v < 0.56f && s > 0.22f) return "kahverengi";
    if (deg >= 22f && deg < 56f && v >= 0.66f && s < 0.42f) return "bej";
    if (deg < 14f || deg >= 345f) {
      if (v < 0.48f) return "bordo";
      if (s < 0.45f && v > 0.72f) return "pembe";
      return "kırmızı";
    }
    if (deg < 40f) return "turuncu";
    if (deg < 68f) return "sarı";
    if (deg < 165f) {
      if (v < 0.45f) return "koyu yeşil";
      if (v > 0.78f && s < 0.65f) return "açık yeşil";
      return "yeşil";
    }
    if (deg < 198f) return "turkuaz";
    if (deg < 252f) {
      if (v < 0.42f) return "lacivert";
      if (v > 0.76f && s < 0.58f) return "açık mavi";
      return "mavi";
    }
    if (deg < 296f) return "mor";
    return v > 0.62f ? "pembe" : "mor";
  }

  private ColorClassifier() {}
}
