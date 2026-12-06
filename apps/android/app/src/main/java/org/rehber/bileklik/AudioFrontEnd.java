package org.rehber.bileklik;

/**
 * Pure-Java mirror of firmware {@code AudioFrontEnd.h} (16 kHz, 10 ms = 160-sample sub-frames).
 * Provides:
 *  1) Cascaded 4th-order 120 Hz Butterworth High-Pass Filter (~-48 dB at 30 Hz wind/handling rumble)
 *  2) Adaptive soft-knee noise gate + ZCR-gated fast AGC (+18 dB lift for faint speech, no clip)
 *  3) Ultra-fast <= 30 ms speech onset VAD and 240 ms trailing-silence endpoint detection.
 */
public final class AudioFrontEnd {
  public static final int SAMPLE_RATE_HZ = 16000;
  public static final int SUBFRAME_SAMPLES = 160; // 10 ms @ 16 kHz
  public static final int SUBFRAME_MS = 10;
  public static final int VAD_ONSET_FRAMES = 3; // 30 ms onset
  public static final int VAD_HANGOVER_FRAMES = 24; // 240 ms endpoint

  public static final class Status {
    public final int rawRms;
    public final int cleanRms;
    public final float agcGain;
    public final boolean speechActive;
    public final boolean speechStarted;
    public final boolean speechEnded;

    Status(
        int rawRms,
        int cleanRms,
        float agcGain,
        boolean speechActive,
        boolean speechStarted,
        boolean speechEnded) {
      this.rawRms = rawRms;
      this.cleanRms = cleanRms;
      this.agcGain = agcGain;
      this.speechActive = speechActive;
      this.speechStarted = speechStarted;
      this.speechEnded = speechEnded;
    }
  }

  private static final class Biquad {
    final float b0, b1, b2, a1, a2;
    float x1, x2, y1, y2;

    Biquad(float k, float q) {
      float kOverQ = k / q;
      float norm = 1.0f / (1.0f + kOverQ + k * k);
      b0 = norm;
      b1 = -2.0f * norm;
      b2 = norm;
      a1 = 2.0f * (k * k - 1.0f) * norm;
      a2 = (1.0f - kOverQ + k * k) * norm;
    }

    void clear() {
      x1 = x2 = y1 = y2 = 0f;
    }

    float step(float x) {
      float y = b0 * x + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2;
      x2 = x1;
      x1 = x;
      y2 = y1;
      y1 = y;
      return y;
    }
  }

  private final Biquad hpA;
  private final Biquad hpB;
  private final float[] scratch = new float[SUBFRAME_SAMPLES];

  private float noiseRms = 95.0f;
  private float agcGain = 1.0f;
  private int vadOnCount = 0;
  private int vadOffCount = 0;
  private boolean speechActive = false;
  private long echoMuteUntilMs = 0;

  public AudioFrontEnd() {
    float k = (float) Math.tan(Math.PI * 120.0 / SAMPLE_RATE_HZ);
    hpA = new Biquad(k, 0.541196100146197f);
    hpB = new Biquad(k, 1.3065629648763766f);
    reset();
  }

  public void reset() {
    hpA.clear();
    hpB.clear();
    noiseRms = 95.0f;
    agcGain = 1.0f;
    vadOnCount = 0;
    vadOffCount = 0;
    speechActive = false;
    echoMuteUntilMs = 0;
  }

  public Status processSubFrame(
      short[] input, int inOffset, short[] cleanOut, int outOffset, long nowMs, boolean speakerActive) {
    if (input == null
        || cleanOut == null
        || input.length - inOffset < SUBFRAME_SAMPLES
        || cleanOut.length - outOffset < SUBFRAME_SAMPLES) {
      return new Status(0, 0, agcGain, speechActive, false, false);
    }

    double rawPow = 0.0;
    double prePow = 0.0;
    int zcrCount = 0;
    for (int n = 0; n < SUBFRAME_SAMPLES; n++) {
      float r = input[inOffset + n];
      rawPow += r * r;
      float f = hpB.step(hpA.step(r));
      scratch[n] = f;
      prePow += f * f;
      if (n > 0 && ((f >= 0f) != (scratch[n - 1] >= 0f))) zcrCount++;
    }
    int rawRms = (int) Math.min(65535.0, Math.sqrt(rawPow / SUBFRAME_SAMPLES));
    float preRms = (float) Math.sqrt(prePow / SUBFRAME_SAMPLES);
    float zcr = (float) zcrCount / (SUBFRAME_SAMPLES - 1);

    if (!speakerActive && preRms < noiseRms * 2.1f) {
      float alpha = preRms < noiseRms ? 0.08f : 0.015f;
      noiseRms = (1.0f - alpha) * noiseRms + alpha * preRms;
      if (noiseRms < 35.0f) noiseRms = 35.0f;
      if (noiseRms > 900.0f) noiseRms = 900.0f;
    }

    float desiredGain;
    float gateScale = 1.0f;
    if (preRms < noiseRms * 1.45f || zcr < 0.015f) {
      gateScale = 0.35f;
      desiredGain = 1.0f;
    } else {
      desiredGain = 4200.0f / (preRms + 1.0f);
      if (desiredGain < 0.25f) desiredGain = 0.25f;
      if (desiredGain > 8.0f) desiredGain = 8.0f;
    }
    float rate = desiredGain < agcGain ? 0.35f : 0.14f;
    agcGain += rate * (desiredGain - agcGain);
    float appliedGain = agcGain * gateScale;

    double outPow = 0.0;
    for (int n = 0; n < SUBFRAME_SAMPLES; n++) {
      short s = softLimit(scratch[n] * appliedGain);
      cleanOut[outOffset + n] = s;
      outPow += (double) s * s;
    }
    int cleanRms = (int) Math.min(65535.0, Math.sqrt(outPow / SUBFRAME_SAMPLES));

    if (speakerActive) echoMuteUntilMs = nowMs + 160L;
    boolean muted = speakerActive || (echoMuteUntilMs != 0 && nowMs < echoMuteUntilMs);
    if (!muted) echoMuteUntilMs = 0;

    float vadThresh = Math.max(noiseRms * 2.4f, 220.0f);
    boolean frameSpeech = !muted && preRms >= vadThresh && zcr >= 0.015f && zcr <= 0.42f;
    boolean started = false;
    boolean ended = false;
    if (frameSpeech) {
      vadOffCount = 0;
      if (!speechActive && ++vadOnCount >= VAD_ONSET_FRAMES) {
        speechActive = true;
        started = true;
      }
    } else {
      vadOnCount = 0;
      if (speechActive && (muted || ++vadOffCount >= VAD_HANGOVER_FRAMES)) {
        speechActive = false;
        vadOffCount = 0;
        ended = true;
      }
    }
    return new Status(rawRms, cleanRms, appliedGain, speechActive, started, ended);
  }

  private static short softLimit(float x) {
    final float knee = 26000.0f;
    final float max = 32700.0f;
    float ax = Math.abs(x);
    if (ax <= knee) return (short) x;
    float over = ax - knee;
    float range = max - knee;
    float compressed = knee + range * (over / (over + range));
    return (short) (x >= 0f ? compressed : -compressed);
  }
}
