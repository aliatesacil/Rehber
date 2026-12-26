package org.rehber.bileklik;

import java.nio.ByteBuffer;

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
    return assessYPlane(yPlane == null ? null : ByteBuffer.wrap(yPlane), rowStride, width, height);
  }

  /**
   * The same straight from the camera's buffer: about 1,200 samples are read in place. This runs on
   * every camera frame; copying the plane first made 1.2 MB of garbage per frame, also for the
   * four out of five frames that the ~7 FPS throttle then dropped.
   */
  public static FrameQuality assessYPlane(
      ByteBuffer yPlane, int rowStride, int width, int height) {
    if (yPlane == null || width <= 0 || height <= 0 || rowStride < width) {
      return new FrameQuality(QualityCode.COVERED, 0f, 0f, 0f, true, Level.DARK);
    }
    int length = yPlane.limit();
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
        if (idx >= length) continue;
        int v = yPlane.get(idx) & 0xFF;
        sum += v;
        count++;
        if (v >= 245) glareCount++;
        if (x + stepX < width && idx + stepX < length) {
          gradSum += Math.abs(v - (yPlane.get(idx + stepX) & 0xFF));
          gradCount++;
        }
        if (nextRow >= 0 && nextRow + x < length) {
          gradSum += Math.abs(v - (yPlane.get(nextRow + x) & 0xFF));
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
   * How sharp the strongest edges are, 0..255: the 99.5th percentile of the brightness step over
   * two pixels, in the less sharp of the two directions (a sideways shake leaves level edges crisp).
   * {@link FrameQuality#edgeSharpness} compares samples 30 pixels apart and cannot see blur: on
   * 1,440 synthetic label frames it told readable from unreadable no better than chance (AUC 0.56,
   * this one 0.88).
   */
  public static float sharpness(ByteBuffer yPlane, int rowStride, int width, int height) {
    if (yPlane == null || width < 16 || height < 16 || rowStride < width) return 0f;
    int length = yPlane.limit();
    int[] across = new int[256], down = new int[256];
    int rows = 0, cols = 0;
    for (int y = 0; y < height && (long) y * rowStride + width <= length; y += Math.max(1, height / 96)) {
      int at = y * rowStride;
      int a = yPlane.get(at) & 0xFF, b = yPlane.get(at + 1) & 0xFF, c = yPlane.get(at + 2) & 0xFF;
      for (int x = 3; x < width; x++) {
        int d = yPlane.get(at + x) & 0xFF;
        across[Math.abs(c + d - a - b) >> 1]++;
        a = b;
        b = c;
        c = d;
      }
      rows += width - 3;
    }
    int usable = (int) Math.min(height, (length - (long) width) / rowStride + 1);
    for (int x = 0; x < width && usable > 3; x += Math.max(1, width / 96)) {
      int a = yPlane.get(x) & 0xFF, b = yPlane.get(rowStride + x) & 0xFF, c = yPlane.get(2 * rowStride + x) & 0xFF;
      for (int y = 3; y < usable; y++) {
        int d = yPlane.get(y * rowStride + x) & 0xFF;
        down[Math.abs(c + d - a - b) >> 1]++;
        a = b;
        b = c;
        c = d;
      }
      cols += usable - 3;
    }
    return Math.min(top(across, rows), top(down, cols));
  }

  /** The level that the top 0.5 % of the counted steps reach. */
  private static int top(int[] histogram, int total) {
    long left = Math.max(1, total / 200);
    for (int v = 255; v > 0; v--) if ((left -= histogram[v]) <= 0) return v;
    return 0;
  }

  /**
   * Lets blurred frames pass without OCR while the hand is shaking: a frame is skipped when its
   * edges are less than half as sharp as those of the last second, or when it has no edges at all.
   * Never longer than {@link #MAX_SKIP_MS} in a row, so a scene that only offers soft frames is
   * still read.
   */
  public static final class BlurGate {
    static final float RELATIVE = 0.45f;
    /** Below this there is no print in the frame (blank wall, table top). */
    static final float FLAT = 7f;
    static final long MAX_SKIP_MS = 450;

    private float best;
    private long bestAt, skippingSince = -1;

    public boolean skip(float sharpness, long nowMs) {
      // The reference fades by half every second: the camera may have moved to softer print.
      float reference = best * (float) Math.pow(0.5, Math.max(0, nowMs - bestAt) / 1000.0);
      if (sharpness >= reference) {
        best = sharpness;
        bestAt = nowMs;
        reference = sharpness;
      }
      boolean blurred = sharpness < FLAT || sharpness < RELATIVE * reference;
      if (!blurred || (skippingSince >= 0 && nowMs - skippingSince >= MAX_SKIP_MS)) {
        skippingSince = -1;
        return false;
      }
      if (skippingSince < 0) skippingSince = nowMs;
      return true;
    }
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
