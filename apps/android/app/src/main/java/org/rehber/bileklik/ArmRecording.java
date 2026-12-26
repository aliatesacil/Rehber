package org.rehber.bileklik;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Locale;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Arm movement recordings for the watch's one-armed control (firmware/sensors/ArmGesture.h). Its thresholds come from
 * simulated arms; a phone strapped to the forearm like the watch gives real ones. No Android types here.
 *
 * <p>File: header lines, then {@code a,<us>,x,y,z} (mg), {@code g,<us>,x,y,z} (0.1 deg/s), {@code i,<us>,<motion>,<n>}
 * (from here on this movement was asked for) and {@code b,<us>} (end). Phone axes are the watch's: Y towards the hand,
 * Z out of the screen. Read by scripts/tests/eval_arm_recordings.py; both sides are tested against
 * tests/media/fixtures/kol-kaydi-ornek.csv. Nothing about the person or the phone is written.
 */
final class ArmRecording {
  static final int DAILY_MAX_MS = 30 * 60 * 1000;

  enum Kind {
    STANDING("deneme", "Dururken deneme"),
    WALKING("yuruyus", "Yürürken deneme"),
    DAILY("gunluk", "Günlük kayıt");

    final String code;
    final String title;

    Kind(String code, String title) {
      this.code = code;
      this.title = title;
    }
  }

  enum Motion {
    TWIST_DOWN("cevir-asagi"),
    TWIST_UP("cevir-yukari"),
    TWIST_WALK("cevir-yuruyus"),
    JAR("kapak"),
    EAR("kulak"),
    FREE("serbest");

    final String code;

    Motion(String code) {
      this.code = code;
    }
  }

  /** One spoken request; the movement is made after the tone, within {@code windowMs}. */
  static final class Step {
    final Motion motion;
    final String say;
    final int windowMs;

    Step(Motion motion, String say, int windowMs) {
      this.motion = motion;
      this.say = say;
      this.windowMs = windowMs;
    }
  }

  static List<Step> plan(Kind kind) {
    List<Step> out = new ArrayList<>();
    if (kind == Kind.STANDING) {
      repeat(out, 6, Motion.TWIST_DOWN, 4000,
          "Kolunu aşağı sarkıt. Her bipten sonra bileğini hızlıca iki kez çevirip geri getir.");
      repeat(out, 6, Motion.TWIST_UP, 5500,
          "Şimdi kolunu kaldır, elinin sırtını karşıya çevir ve öyle tut. Her bipten sonra bileğini iki kez çevir,"
              + " sonra kolunu kıpırdatmadan bekle.");
      repeat(out, 4, Motion.JAR, 5000, "Şimdi her bipten sonra kavanoz kapağı açar gibi yap.");
      repeat(out, 3, Motion.EAR, 5000, "Şimdi her bipten sonra elini kulağına götür, biraz bekle ve indir.");
    } else if (kind == Kind.WALKING) {
      repeat(out, 8, Motion.TWIST_WALK, 5000,
          "Kolun aşağıda, yavaşça yürü. Her bipten sonra yürümeyi bırakmadan bileğini iki kez çevir.");
    }
    return Collections.unmodifiableList(out);
  }

  private static void repeat(List<Step> out, int times, Motion motion, int windowMs, String say) {
    for (int i = 0; i < times; i++) out.add(new Step(motion, i == 0 ? say : "Bir daha.", windowMs));
  }

  static String header(Kind kind, boolean leftArm, boolean outerSide) {
    return "# rehber-kol-kaydi 1\n# tur=" + kind.code + "\n# kol=" + (leftArm ? "sol" : "sag") + "\n# yuz="
        + (outerSide ? "dis" : "ic") + "\n# birim=mg;0.1dps\n";
  }

  /** Accelerometer event: m/s² to mg. */
  static void acceleration(StringBuilder out, long ns, float x, float y, float z) {
    row(out, 'a', ns, x, y, z, 1000.0 / 9.80665);
  }

  /** Gyroscope event: rad/s to tenths of a degree per second. */
  static void rotation(StringBuilder out, long ns, float x, float y, float z) {
    row(out, 'g', ns, x, y, z, 1800.0 / Math.PI);
  }

  private static void row(StringBuilder out, char kind, long ns, float x, float y, float z, double k) {
    out.append(kind).append(',').append(ns / 1000)
        .append(',').append(Math.round(x * k))
        .append(',').append(Math.round(y * k))
        .append(',').append(Math.round(z * k)).append('\n');
  }

  static void mark(StringBuilder out, long ns, Motion motion, int n) {
    out.append("i,").append(ns / 1000).append(',').append(motion.code).append(',').append(n).append('\n');
  }

  static void end(StringBuilder out, long ns) {
    out.append("b,").append(ns / 1000).append('\n');
  }

  /** What to take off the phone's time since boot to get the sensor's own clock (most phones: the same clock, 0). */
  static long clockOffsetNs(long sinceBootNs, long eventNs) {
    long d = sinceBootNs - eventNs;
    return Math.abs(d) < 1_000_000_000L ? 0L : d;
  }

  static String fileName(Kind kind, int year, int month, int day, int hour, int minute, int second) {
    return String.format(Locale.ROOT, "kol-%s-%04d%02d%02d-%02d%02d%02d.csv", kind.code, year, month, day, hour, minute, second);
  }

  private static final Pattern NAME =
      Pattern.compile("kol-([a-z]+)-(\\d{4})(\\d{2})(\\d{2})-(\\d{2})(\\d{2})\\d{2}\\.csv");

  /** The recording's name for people, or null for a file that is not one. */
  static String title(String fileName) {
    Matcher m = NAME.matcher(fileName == null ? "" : fileName);
    if (!m.matches()) return null;
    for (Kind k : Kind.values())
      if (k.code.equals(m.group(1)))
        return k.title + ", " + m.group(4) + "." + m.group(3) + "." + m.group(2) + " " + m.group(5) + ":" + m.group(6);
    return null;
  }

  /** Is the recording good enough for a 50 Hz detector? Not thread-safe: the sensor thread's. */
  static final class Quality {
    private static final long MAX_GAP_NS = 200_000_000L;
    private static final double MIN_HZ = 45;
    private final long[] first = new long[2], last = new long[2], gap = new long[2];
    private final int[] n = new int[2];

    void acceleration(long ns) {
      add(0, ns);
    }

    void rotation(long ns) {
      add(1, ns);
    }

    private void add(int i, long ns) {
      if (n[i]++ == 0) first[i] = ns;
      else gap[i] = Math.max(gap[i], ns - last[i]);
      last[i] = ns;
    }

    private boolean slow(int i) {
      return n[i] < 2 || (n[i] - 1) * 1e9 / Math.max(1, last[i] - first[i]) < MIN_HZ;
    }

    long durationMs() {
      return n[0] == 0 ? 0 : (last[0] - first[0]) / 1_000_000;
    }

    boolean usable() {
      return !slow(0) && !slow(1) && gap[0] <= MAX_GAP_NS && gap[1] <= MAX_GAP_NS;
    }

    String sentence() {
      if (n[0] == 0 || n[1] == 0) return "Hareket sensöründen ölçüm gelmedi; bu kayıt kullanılamaz.";
      if (gap[0] > MAX_GAP_NS || gap[1] > MAX_GAP_NS) return "Kayıtta boşluk var. Yeniden denemek iyi olur.";
      if (slow(0) || slow(1)) return "Bu telefonun sensörü yavaş ölçtü; kayıt işe yaramayabilir.";
      return "Kayıt kullanılabilir.";
    }
  }

  private ArmRecording() {}
}
