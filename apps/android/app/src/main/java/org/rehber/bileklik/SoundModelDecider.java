package org.rehber.bileklik;

/**
 * Decision layer for the model's windows, ported from {@code SoundRecognizer::onModelWindow} in
 * firmware/sensors/SoundRecognizer.h: per sound a probability threshold and "k of the last n
 * windows" (from the model file), a per-sound cooldown (SES_TANIMA.md §5), the user's per-sound
 * mask, at most one alert per window (safety sounds first, then the most probable), no
 * confirmation across a gap in the window sequence or across our own speech. Siren and horn are
 * also heard by the phone's rule detector: {@link #onRuleAlert} starts the same cooldown so one
 * siren is announced once.
 *
 * <p>{@link Pipeline} feeds it from raw 20 ms hops (LogMel -> 50-frame window every 0.5 s ->
 * {@link SoundModel#classify}). Single thread.
 */
public final class SoundModelDecider {
  private static final int ALERTS = 14; // index 0 unused, 1..13 = SoundKind.code
  /** Cooldowns per firmware SoundAlert value (SoundRecognizer::setDefaults). */
  static final long[] COOLDOWN_MS = {
    0, 4000, 15000, 4000, 4000, 20000, 10000, 30000, 30000, 30000, 30000, 60000, 30000, 60000
  };

  private final SoundModel model;
  private final float[] threshold = new float[ALERTS];
  private final int[] confirmK = new int[ALERTS];
  private final boolean[] fromModel = new boolean[ALERTS];
  private final int confirmN;
  private final int[] hist = new int[ALERTS];
  private final boolean[] fired = new boolean[ALERTS];
  private final long[] lastFire = new long[ALERTS];
  private volatile int mask = SoundKind.DEFAULT_MASK;
  private boolean hasSeq;
  private long lastSeq;

  public SoundModelDecider(SoundModel model) {
    this.model = model;
    confirmN = model.confirmN;
    for (int k = 1; k < model.classes; k++) {
      int a = model.labelAlert[k];
      if (a <= 0 || a >= ALERTS) continue;
      fromModel[a] = true;
      threshold[a] = model.thresholds[k];
      confirmK[a] = model.confirmK[k];
    }
  }

  /** Bit (code - 1) per sound; disabled sounds are never raised. Any thread. */
  public void setMask(int mask) {
    this.mask = mask;
  }

  private boolean enabled(int a) {
    return ((mask >> (a - 1)) & 1) != 0;
  }

  private boolean cooling(int a, long nowMs) {
    return fired[a] && nowMs - lastFire[a] < COOLDOWN_MS[a];
  }

  private boolean fire(int a, long nowMs) {
    if (!enabled(a) || cooling(a, nowMs)) return false;
    fired[a] = true;
    lastFire[a] = nowMs;
    return true;
  }

  /** The rule detector raised {@code kind}: true when it should be announced (not cooling, enabled). */
  public boolean onRuleAlert(SoundKind kind, long nowMs) {
    return kind != null && fire(kind.code, nowMs);
  }

  /** One classified window; returns the sound to announce, or null. */
  public SoundKind onModelWindow(float[] probs, long endMs, long seq, boolean selfNoise) {
    boolean consecutive = hasSeq && seq == lastSeq + 1;
    hasSeq = true;
    lastSeq = seq;
    if (!consecutive || selfNoise) java.util.Arrays.fill(hist, 0);
    if (selfNoise) return null;
    int best = 0;
    float bestP = 0f;
    boolean bestSafety = false;
    int nMask = confirmN >= 8 ? 0xFF : (1 << confirmN) - 1;
    for (int k = 1; k < model.classes; k++) {
      int a = model.labelAlert[k];
      if (a <= 0 || a >= ALERTS || !fromModel[a]) continue;
      hist[a] = ((hist[a] << 1) | (probs[k] >= threshold[a] ? 1 : 0)) & nMask;
      if (Integer.bitCount(hist[a]) < confirmK[a] || !enabled(a) || cooling(a, endMs)) continue;
      SoundKind kind = SoundKind.ofCode(a);
      boolean safety = kind != null && kind.safety;
      if (best == 0 || (safety && !bestSafety) || (safety == bestSafety && probs[k] > bestP)) {
        best = a;
        bestP = probs[k];
        bestSafety = safety;
      }
    }
    if (best == 0 || !fire(best, endMs)) return null;
    hist[best] = 0;
    return SoundKind.ofCode(best);
  }

  /** Raw 16 kHz hops in, model alerts out: one window of 50 hops every 25 hops (0.5 s). */
  public static final class Pipeline {
    public static final int WINDOW_EVERY_HOPS = 25;
    private final SoundModel model;
    private final SoundModelDecider decider;
    private final LogMel logMel = new LogMel();
    private final float[] ring;
    private final float[] window;
    private final float[] mel = new float[LogMel.MELS];
    private final float[] probs;
    private final boolean[] noisyRing;
    private long hops;
    private long seq;
    /** Last probabilities (for tests and diagnostics); null before the first window. */
    float[] lastProbs;

    public Pipeline(SoundModel model, SoundModelDecider decider) {
      if (model.mels != LogMel.MELS) throw new IllegalArgumentException("mel band count");
      this.model = model;
      this.decider = decider;
      ring = new float[model.frames * model.mels];
      window = new float[model.frames * model.mels];
      noisyRing = new boolean[model.frames];
      probs = new float[model.classes];
    }

    /**
     * One 20 ms hop ({@link LogMel#HOP} samples). {@code selfNoise}: REHBER is speaking (or just
     * was); a window containing such a hop is not trusted. Returns a sound to announce, or null.
     */
    public SoundKind push(short[] hop, int off, long nowMs, boolean selfNoise) {
      logMel.push(hop, off, mel);
      int slot = (int) (hops % model.frames);
      System.arraycopy(mel, 0, ring, slot * model.mels, model.mels);
      noisyRing[slot] = selfNoise;
      hops++;
      if (hops < model.frames || hops % WINDOW_EVERY_HOPS != 0) return null;
      boolean noisy = false;
      for (int i = 0; i < model.frames; i++) {
        int src = (int) ((hops + i) % model.frames); // oldest first
        System.arraycopy(ring, src * model.mels, window, i * model.mels, model.mels);
        noisy |= noisyRing[src];
      }
      // One model object may briefly serve an old and a new monitor loop (stop() joins 250 ms).
      synchronized (model) {
        model.classify(window, probs);
      }
      lastProbs = probs.clone();
      return decider.onModelWindow(probs, nowMs, ++seq, noisy);
    }
  }
}
