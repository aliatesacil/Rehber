package org.rehber.bileklik;

/**
 * Pure-Java mirror of firmware {@code HapticClock.h}: silent time by touch.
 *
 * <p>Hours (12-hour clock): {@code LONG = 5 hours}, {@code short = 1 hour}; group pause;
 * minutes (nearest 5): {@code LONG = 15 minutes}, {@code short = 5 minutes}. No minute taps means
 * on the hour. Supports {@link Timing#senior()} wider inter-tap gaps for older tactile sensitivity,
 * and converts directly into Android {@code VibrationEffect.createWaveform} timings/amplitudes.
 */
public final class HapticClock {
  public static final int MAX_STEPS = 10;

  public static final class Step {
    public final int onMs;
    public final int gapMs;
    public final int intensityPermille;

    public Step(int onMs, int gapMs, int intensityPermille) {
      this.onMs = onMs;
      this.gapMs = gapMs;
      this.intensityPermille = intensityPermille;
    }
  }

  public static final class Timing {
    public final int longMs;
    public final int shortMs;
    public final int gapMs;
    public final int groupGapMs;
    public final int intensityPermille;

    public Timing(int longMs, int shortMs, int gapMs, int groupGapMs, int intensityPermille) {
      this.longMs = longMs;
      this.shortMs = shortMs;
      this.gapMs = gapMs;
      this.groupGapMs = groupGapMs;
      this.intensityPermille = intensityPermille;
    }

    public static Timing standard() {
      return new Timing(420, 120, 200, 900, 700);
    }

    /** Wider gaps & slightly stronger drive for older wearers (matches firmware HapticClock). */
    public static Timing senior() {
      return new Timing(460, 140, 280, 1100, 880);
    }

    public static Timing forProfile(UserProfile profile) {
      if (profile == UserProfile.SENIOR) return senior();
      if (profile == UserProfile.CHILD) return new Timing(400, 120, 220, 920, 600);
      return standard();
    }
  }

  public static final class Reading {
    public final int hour12;
    public final int minute;

    public Reading(int hour12, int minute) {
      this.hour12 = hour12;
      this.minute = minute;
    }
  }

  public static final class Pattern {
    public final Step[] steps;
    public final int hourTaps;

    Pattern(Step[] steps, int hourTaps) {
      this.steps = steps;
      this.hourTaps = hourTaps;
    }

    public int count() {
      return steps.length;
    }

    public int totalDurationMs() {
      int sum = 0;
      for (Step s : steps) sum += s.onMs + s.gapMs;
      return sum;
    }

    /** Waveform timings array for {@code VibrationEffect.createWaveform}: [0, on0, gap0, on1, ...]. */
    public long[] toVibrationTimings() {
      if (steps.length == 0) return new long[0];
      long[] out = new long[steps.length * 2];
      out[0] = 0L;
      for (int i = 0; i < steps.length; i++) {
        out[i * 2 + 1] = steps[i].onMs;
        if (i + 1 < steps.length) out[(i + 1) * 2] = steps[i].gapMs;
      }
      return out;
    }

    /** Matching amplitude array (0..255) scaled by {@link UserProfile#hapticScalePermille}. */
    public int[] toVibrationAmplitudes(int hapticScalePermille) {
      if (steps.length == 0) return new int[0];
      int[] out = new int[steps.length * 2];
      out[0] = 0;
      for (int i = 0; i < steps.length; i++) {
        int scaled = Math.min(1000, Math.max(200, steps[i].intensityPermille * hapticScalePermille / 1000));
        out[i * 2 + 1] = Math.max(40, Math.min(255, Math.round(scaled * 255f / 1000f)));
        if (i + 1 < steps.length) out[(i + 1) * 2] = 0;
      }
      return out;
    }
  }

  /** Rounds to nearest 5 minutes (xx:58 rolls into next hour); hour12 in 1..12, minute in 0..55. */
  public static Reading roundedReading(int hour24, int minute) {
    int h24 = Math.floorMod(hour24, 24);
    int m = Math.floorMod(minute, 60);
    int total = ((h24 * 60 + m + 2) / 5 * 5) % 1440;
    int h = (total / 60) % 12;
    return new Reading(h == 0 ? 12 : h, total % 60);
  }

  public static Pattern encodeTime(int hour24, int minute) {
    return encodeTime(hour24, minute, Timing.standard());
  }

  public static Pattern encodeTime(int hour24, int minute, Timing timing) {
    Timing t = timing == null ? Timing.standard() : timing;
    Reading r = roundedReading(hour24, minute);
    Step[] buf = new Step[MAX_STEPS];
    int count = 0;
    int hLongs = r.hour12 / 5;
    int hShorts = r.hour12 % 5;
    for (int i = 0; i < hLongs; i++) buf[count++] = new Step(t.longMs, t.gapMs, t.intensityPermille);
    for (int i = 0; i < hShorts; i++) buf[count++] = new Step(t.shortMs, t.gapMs, t.intensityPermille);
    int hourTaps = count;

    int fives = r.minute / 5;
    if (fives > 0) {
      Step prev = buf[count - 1];
      buf[count - 1] = new Step(prev.onMs, t.groupGapMs, prev.intensityPermille);
      int mLongs = fives / 3;
      int mShorts = fives % 3;
      for (int i = 0; i < mLongs; i++) buf[count++] = new Step(t.longMs, t.gapMs, t.intensityPermille);
      for (int i = 0; i < mShorts; i++) buf[count++] = new Step(t.shortMs, t.gapMs, t.intensityPermille);
    }
    Step last = buf[count - 1];
    buf[count - 1] = new Step(last.onMs, 0, last.intensityPermille);

    Step[] trimmed = new Step[count];
    System.arraycopy(buf, 0, trimmed, 0, count);
    return new Pattern(trimmed, hourTaps);
  }

  public static Reading decodeTime(Pattern pattern, Timing timing) {
    Timing t = timing == null ? Timing.standard() : timing;
    int split = (t.longMs + t.shortMs) / 2;
    int groupSplit = (t.gapMs + t.groupGapMs) / 2;
    int hours = 0, minutes = 0;
    boolean inMinutes = false;
    for (Step s : pattern.steps) {
      boolean isLong = s.onMs > split;
      if (!inMinutes) hours += isLong ? 5 : 1;
      else minutes += isLong ? 15 : 5;
      if (s.gapMs > groupSplit) inMinutes = true;
    }
    return new Reading(hours, minutes);
  }

  private HapticClock() {}
}
