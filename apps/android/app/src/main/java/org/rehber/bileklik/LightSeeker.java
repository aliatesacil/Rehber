package org.rehber.bileklik;

/**
 * Turns brightness into sound so a blind user can find light by sweeping the camera around,
 * and runs ultra-fast (<3 ms) pre-flight frame quality checks (covered lens, low light, glare
 * hotspots on glossy packs, and motion blur) before OCR.
 *
 * <p>Pure Java; the activity feeds mean luma (0..255) or Y-plane samples and plays the PCM that
 * {@link #tone} returns. Frequency bounds automatically adapt for {@link UserProfile#SENIOR}
 * (500-1800 Hz presbycusis-safe range).
 */
public final class LightSeeker {
  /** Coarse spoken level; announced only when it changes and has been stable. */
  public enum Level {
    DARK("Karanlık.", "dark"),
    DIM("Loş.", "dim"),
    BRIGHT("Aydınlık.", "bright"),
    VERY_BRIGHT("Çok parlak. Işık kaynağı bu yönde.", "overexposed");

    public final String turkish;
    public final String apiState;

    Level(String turkish, String apiState) {
      this.turkish = turkish;
      this.apiState = apiState;
    }
  }

  /** Pre-flight frame quality codes aligned 1:1 with services/ocr (/v1/preflight). */
  public enum QualityCode {
    OK("ok", ""),
    DARK("dark", "Ortam karanlık. Işığı açıyorum."),
    COVERED("covered", "Kamera kapalı veya örtülü olabilir. Kapağı kontrol et."),
    BLURRY("blurry", "Görüntü bulanık. Bir saniye sabit tut."),
    GLARE("glare", "Parlama var. Açıyı hafifçe eğ."),
    OVEREXPOSED("overexposed", "Görüntü aşırı parlak. Işıktan hafifçe çevir.");

    public final String apiCode;
    public final String turkishHint;

    QualityCode(String apiCode, String turkishHint) {
      this.apiCode = apiCode;
      this.turkishHint = turkishHint;
    }
  }

  public static final class FrameQuality {
    public final QualityCode code;
    public final float meanLuma;
    public final float edgeSharpness;
    public final float glareFraction;
    public final boolean torchRecommended;
    public final Level lightLevel;

    FrameQuality(
        QualityCode code,
        float meanLuma,
        float edgeSharpness,
        float glareFraction,
        boolean torchRecommended,
        Level lightLevel) {
      this.code = code;
      this.meanLuma = meanLuma;
      this.edgeSharpness = edgeSharpness;
      this.glareFraction = glareFraction;
      this.torchRecommended = torchRecommended;
      this.lightLevel = lightLevel;
    }
  }

  public static final class Cue {
    public final int frequencyHz;
    public final int intervalMs;
    public final Level level;

    Cue(int frequencyHz, int intervalMs, Level level) {
      this.frequencyHz = frequencyHz;
      this.intervalMs = intervalMs;
      this.level = level;
    }
  }

  static final int MIN_HZ = 220;
  static final int MAX_HZ = 1760;
  static final int SENIOR_MIN_HZ = 500;
  static final int SENIOR_MAX_HZ = 1800;
  static final int CHILD_MIN_HZ = 330;
  static final int CHILD_MAX_HZ = 1400;
  static final int SLOW_MS = 900;
  static final int FAST_MS = 110;
  static final int SENIOR_FAST_MS = 160;
  private static final int STABLE_FRAMES = 3;

  private Level announced;
  private Level candidate;
  private int candidateHits;

  public static Level levelFor(float luma) {
    if (luma < 40f) return Level.DARK;
    if (luma < 105f) return Level.DIM;
    if (luma < 215f) return Level.BRIGHT;
    return Level.VERY_BRIGHT;
  }

  /** Pitch rises three octaves (log scale, as the ear hears it) and beeps speed up with light. */
  public static Cue cueFor(float luma) {
    return cueFor(luma, MIN_HZ, MAX_HZ, SLOW_MS, FAST_MS);
  }

  /** Profile-aware cue: keeps Senior within 500-1800 Hz presbycusis-audible band. */
  public static Cue cueFor(float luma, UserProfile profile) {
    if (profile == UserProfile.SENIOR) {
      return cueFor(luma, SENIOR_MIN_HZ, SENIOR_MAX_HZ, SLOW_MS, SENIOR_FAST_MS);
    }
    if (profile == UserProfile.CHILD) {
      return cueFor(luma, CHILD_MIN_HZ, CHILD_MAX_HZ, SLOW_MS, 140);
    }
    return cueFor(luma);
  }

  public static Cue cueFor(float luma, int minHz, int maxHz, int slowMs, int fastMs) {
    float x = Math.max(0f, Math.min(255f, luma)) / 255f;
    int lo = Math.max(100, minHz);
    int hi = Math.max(lo, maxHz);
    int hz = (int) Math.round(lo * Math.pow((double) hi / lo, x));
    int interval = Math.round(slowMs + (fastMs - slowMs) * x);
    return new Cue(hz, Math.max(60, interval), levelFor(luma));
  }

  /**
   * Ultra-fast (<2 ms) pre-flight quality gate on a Y-plane grid: detects covered lens,
   * dark environment, specular glare hotspots (glossy medicine boxes), overexposure, and blur.
   */
  public static FrameQuality assessYPlane(
      byte[] yPlane, int rowStride, int width, int height) {
    if (yPlane == null || width <= 0 || height <= 0 || rowStride < width) {
      return new FrameQuality(QualityCode.COVERED, 0f, 0f, 0f, true, Level.DARK);
    }
    int stepX = Math.max(2, width / 40);
    int stepY = Math.max(2, height / 30);
    long sum = 0;
    long gradSum = 0;
    int count = 0;
    int gradCount = 0;
    int glareCount = 0;

    for (int y = 0; y < height; y += stepY) {
      int row = y * rowStride;
      int nextRow = (y + stepY < height) ? (y + stepY) * rowStride : -1;
      for (int x = 0; x < width; x += stepX) {
        int idx = row + x;
        if (idx >= yPlane.length) continue;
        int v = yPlane[idx] & 0xFF;
        sum += v;
        count++;
        if (v >= 245) glareCount++;
        if (x + stepX < width && idx + stepX < yPlane.length) {
          gradSum += Math.abs(v - (yPlane[idx + stepX] & 0xFF));
          gradCount++;
        }
        if (nextRow >= 0 && nextRow + x < yPlane.length) {
          gradSum += Math.abs(v - (yPlane[nextRow + x] & 0xFF));
          gradCount++;
        }
      }
    }
    if (count == 0) {
      return new FrameQuality(QualityCode.COVERED, 0f, 0f, 0f, true, Level.DARK);
    }
    float meanLuma = (float) sum / count;
    float sharpness = gradCount == 0 ? 0f : (float) gradSum / gradCount;
    float glareFrac = (float) glareCount / count;
    Level level = levelFor(meanLuma);
    boolean torchRec = meanLuma < 40f;

    QualityCode code;
    if (meanLuma < 12f && sharpness < 2.2f) {
      code = QualityCode.COVERED;
    } else if (meanLuma < 35f) {
      code = QualityCode.DARK;
    } else if (meanLuma > 240f) {
      code = QualityCode.OVEREXPOSED;
    } else if (glareFrac >= 0.14f) {
      code = QualityCode.GLARE;
    } else if (sharpness < 4.5f) {
      code = QualityCode.BLURRY;
    } else {
      code = QualityCode.OK;
    }
    return new FrameQuality(code, meanLuma, sharpness, glareFrac, torchRec, level);
  }

  /**
   * Feed one frame. Returns the level to speak when it changed and held for a few frames, else
   * {@code null}; a single flicker never triggers speech.
   */
  public Level update(float luma) {
    Level now = levelFor(luma);
    if (now == announced) {
      candidate = null;
      candidateHits = 0;
      return null;
    }
    if (now != candidate) {
      candidate = now;
      candidateHits = 1;
      return null;
    }
    if (++candidateHits < STABLE_FRAMES) return null;
    announced = now;
    candidate = null;
    candidateHits = 0;
    return now;
  }

  public Level current() {
    return announced;
  }

  /** 16-bit mono sine burst with short fades so beeps do not click. */
  public static short[] tone(int frequencyHz, int durationMs, int sampleRate, float gain) {
    int n = Math.max(1, sampleRate * Math.max(1, durationMs) / 1000);
    int fade = Math.max(1, Math.min(n / 4, sampleRate / 200));
    float g = Math.max(0f, Math.min(1f, gain));
    short[] pcm = new short[n];
    double w = 2.0 * Math.PI * frequencyHz / sampleRate;
    for (int i = 0; i < n; i++) {
      double env = Math.min(1.0, Math.min(i, n - 1 - i) / (double) fade);
      pcm[i] = (short) Math.round(Math.sin(w * i) * env * g * 32767.0);
    }
    return pcm;
  }
}
