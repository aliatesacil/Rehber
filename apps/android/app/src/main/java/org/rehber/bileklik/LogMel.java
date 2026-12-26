package org.rehber.bileklik;

/**
 * Streaming log-mel front end of the wristband's sound classifier, ported line by line from
 * {@code firmware/sensors/LogMel.h} (same constants, same float operations in the same order):
 * 16 kHz mono int16 in 20 ms hops (320 samples); 512-sample frame scaled by 1/32768 with a periodic
 * Hann window; 512-point real FFT (256-point complex radix-2 plus split step); 40 triangular HTK
 * mel bands 60–7000 Hz with peak weight 1; ln(mel + 1e-5). SoundModelTest compares it with the
 * firmware C++ on the same input.
 */
public final class LogMel {
  public static final int SAMPLE_RATE_HZ = 16000;
  public static final int HOP = 320;
  public static final int WIN = 512;
  public static final int BINS = WIN / 2 + 1;
  public static final int MELS = 40;
  static final float FMIN_HZ = 60f, FMAX_HZ = 7000f, LOG_FLOOR = 1e-5f;
  private static final int HALF = WIN / 2;

  private final float[] hist = new float[WIN];
  private final float[] hann = new float[WIN];
  private final float[] cos = new float[HALF], sin = new float[HALF];
  private final float[] re = new float[HALF], im = new float[HALF];
  private final float[] wUp = new float[BINS];
  private final int[] band = new int[BINS];
  private final int[] bitrev = new int[HALF];
  private final float[] mel = new float[MELS];

  public LogMel() {
    final float pi = 3.14159265358979f;
    for (int n = 0; n < WIN; n++) hann[n] = 0.5f - 0.5f * (float) Math.cos(2.f * pi * (float) n / (float) WIN);
    for (int k = 0; k < HALF; k++) {
      cos[k] = (float) Math.cos(2.f * pi * (float) k / (float) WIN);
      sin[k] = -(float) Math.sin(2.f * pi * (float) k / (float) WIN);
    }
    for (int i = 0; i < HALF; i++) {
      int r = 0;
      for (int b = 0; b < 8; b++) r |= ((i >> b) & 1) << (7 - b);
      bitrev[i] = r;
    }
    float[] edge = new float[MELS + 2];
    float m0 = hzToMel(FMIN_HZ), m1 = hzToMel(FMAX_HZ);
    for (int i = 0; i < MELS + 2; i++) edge[i] = melToHz(m0 + (m1 - m0) * (float) i / (float) (MELS + 1));
    for (int k = 0; k < BINS; k++) {
      float f = (float) k * (float) SAMPLE_RATE_HZ / (float) WIN;
      band[k] = -1;
      wUp[k] = 0f;
      for (int j = 0; j + 1 < MELS + 2; j++) {
        if (f >= edge[j] && f < edge[j + 1]) {
          band[k] = j;
          wUp[k] = (f - edge[j]) / (edge[j + 1] - edge[j]);
          break;
        }
      }
    }
  }

  public void reset() {
    java.util.Arrays.fill(hist, 0f);
  }

  /** One 20 ms hop ({@link #HOP} samples from {@code off}) in, 40 log-mel values out. */
  public void push(short[] hop, int off, float[] out40) {
    final float scale = 1.f / 32768.f;
    System.arraycopy(hist, HOP, hist, 0, WIN - HOP);
    for (int n = 0; n < HOP; n++) hist[WIN - HOP + n] = (float) hop[off + n] * scale;
    for (int n = 0; n < HALF; n++) {
      int r = bitrev[n];
      re[r] = hist[2 * n] * hann[2 * n];
      im[r] = hist[2 * n + 1] * hann[2 * n + 1];
    }
    for (int len = 2; len <= HALF; len <<= 1) {
      int half = len >> 1;
      int step = (HALF / len) * 2;
      for (int base = 0; base < HALF; base += len) {
        for (int j = 0; j < half; j++) {
          float wr = cos[j * step], wi = sin[j * step];
          int a = base + j, b = a + half;
          float tr = re[b] * wr - im[b] * wi;
          float ti = re[b] * wi + im[b] * wr;
          re[b] = re[a] - tr;
          im[b] = im[a] - ti;
          re[a] += tr;
          im[a] += ti;
        }
      }
    }
    java.util.Arrays.fill(mel, 0f);
    for (int k = 0; k < BINS; k++) {
      float p;
      if (k == 0 || k == HALF) {
        float v = k == 0 ? re[0] + im[0] : re[0] - im[0];
        p = v * v;
      } else {
        int m = HALF - k;
        float er = 0.5f * (re[k] + re[m]), ei = 0.5f * (im[k] - im[m]);
        float orr = 0.5f * (im[k] + im[m]), oi = -0.5f * (re[k] - re[m]);
        float xr = er + cos[k] * orr - sin[k] * oi;
        float xi = ei + cos[k] * oi + sin[k] * orr;
        p = xr * xr + xi * xi;
      }
      int j = band[k];
      if (j < 0) continue;
      float w = wUp[k];
      if (j < MELS) mel[j] += w * p;
      if (j >= 1) mel[j - 1] += (1.f - w) * p;
    }
    for (int b = 0; b < MELS; b++) out40[b] = (float) Math.log(mel[b] + LOG_FLOOR);
  }

  static float hzToMel(float hz) {
    return 2595.f * (float) Math.log10(1.f + hz / 700.f);
  }

  static float melToHz(float mel) {
    return 700.f * ((float) Math.pow(10.f, mel / 2595.f) - 1.f);
  }
}
