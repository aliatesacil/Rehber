package org.rehber.bileklik;

import java.util.Locale;

/**
 * Decides what a blind user should hear and feel while an answer is on its way.
 *
 * <p>A sighted user watches a spinner; a blind user gets silence, and silence is indistinguishable
 * from "it did not hear me" or "it froze". The policy combines staged time cues with real pipeline
 * stage updates ({@link Stage}: {@code CAPTURING}, {@code BOOSTING_LOW_LIGHT},
 * {@code HOLDING_STEADY}, {@code ANALYZING}, {@code SPEAKING}) aligned across firmware
 * {@code AnswerWait.h} and {@code services/ocr} {@code /v1/ask/stream}:
 *
 * <ol>
 *   <li><b>ACK, at once (0 ms):</b> one short tick/tap that says "heard you". No words.
 *   <li><b>Quiet first second:</b> most local answers arrive here; adding sound would only delay
 *       them.
 *   <li><b>TICK:</b> a soft heartbeat (bracelet tap + quiet earcon) while work continues.
 *   <li><b>Real stage updates / FILLER:</b> genuine pipeline status ("Karanlık, ışığı açıyorum.",
 *       "Parlama var, açıyı hafifçe eğ.", "Bakıyorum.") without overlapping ticks.
 *   <li><b>STILL_WORKING / SLOW_HINT:</b> said once each; the second always explains how to cancel.
 *   <li><b>TIMEOUT:</b> the wait ends with a reason and a next step, never with silence.
 * </ol>
 */
public final class WaitCoach {
  public enum Cue {
    NONE,
    ACK,
    TICK,
    FILLER,
    STILL_WORKING,
    SLOW_HINT,
    TIMEOUT
  }

  /** Real pipeline stages aligned with firmware AnswerWait.h and services/ocr /v1/ask/stream. */
  public enum Stage {
    NONE,
    CAPTURING,
    BOOSTING_LOW_LIGHT,
    HOLDING_STEADY,
    ANALYZING,
    SPEAKING;

    public static Stage fromServerStage(String serverStage) {
      if (serverStage == null) return NONE;
      String s = serverStage.trim().toLowerCase(Locale.ROOT);
      switch (s) {
        case "quality_ok":
        case "capturing":
          return CAPTURING;
        case "enhancing_low_light":
        case "boosting_low_light":
          return BOOSTING_LOW_LIGHT;
        case "quality_warn":
        case "quality_reject":
        case "holding_steady":
          return HOLDING_STEADY;
        case "ocr_started":
        case "analyzing":
          return ANALYZING;
        case "first_answer":
        case "full_text":
        case "audio_ready":
        case "speaking":
          return SPEAKING;
        default:
          return NONE;
      }
    }
  }

  /** What is being waited for; only changes the wording. */
  public enum Task {
    ANSWER,
    READ_TEXT,
    LOCATION,
    CONNECT
  }

  /** Stage times in milliseconds from the start of the wait. */
  public static final class Timing {
    public final long quietMs;
    public final long tickEveryMs;
    public final long fillerMs;
    public final long stillMs;
    public final long slowMs;
    public final long timeoutMs;
    public final boolean spokenFiller;

    public Timing(
        long quietMs,
        long tickEveryMs,
        long fillerMs,
        long stillMs,
        long slowMs,
        long timeoutMs,
        boolean spokenFiller) {
      if (quietMs < 0 || tickEveryMs <= 0 || fillerMs < quietMs || stillMs <= fillerMs
          || slowMs <= stillMs || timeoutMs <= slowMs) {
        throw new IllegalArgumentException("Bekleme aşamaları sıralı olmalı");
      }
      this.quietMs = quietMs;
      this.tickEveryMs = tickEveryMs;
      this.fillerMs = fillerMs;
      this.stillMs = stillMs;
      this.slowMs = slowMs;
      this.timeoutMs = timeoutMs;
      this.spokenFiller = spokenFiller;
    }

    /** Default: filler at 2.5 s, reassurance at 6 s, way out at 10 s, give up at 20 s. */
    public static Timing standard() {
      return new Timing(1000, 1500, 2500, 6000, 10000, 20000, true);
    }

    /** For new, young or older users: speaks sooner, waits longer before giving up. */
    public static Timing guided() {
      return new Timing(800, 1500, 1800, 5000, 9000, 25000, true);
    }

    /** For expert users: ticks only until something is really wrong. */
    public static Timing concise() {
      return new Timing(1000, 1500, 2500, 7000, 12000, 20000, false);
    }

    /**
     * Live camera search: the user is actively aiming, so hints come later and the search does
     * not time out on its own (the user ends it).
     */
    public static Timing liveCamera() {
      return liveCamera(true);
    }

    public static Timing liveCamera(boolean spokenFiller) {
      return new Timing(1500, 2000, 3500, 8000, 15000, Long.MAX_VALUE, spokenFiller);
    }
  }

  /** A tick is held back this long after a spoken cue so it never lands on top of speech. */
  static final long SPEECH_HOLD_MS = 1800;

  private final Timing timing;
  private boolean active;
  private long startMs;
  private long nextTickMs;
  private boolean fillerDone;
  private boolean stillDone;
  private boolean slowDone;
  private Stage currentStage = Stage.NONE;
  private int announcedStagesMask = 0;

  public WaitCoach(Timing timing) {
    this.timing = timing == null ? Timing.standard() : timing;
  }

  public WaitCoach() {
    this(Timing.standard());
  }

  /** Begins a wait. Always returns {@link Cue#ACK}: confirm the request the moment it is heard. */
  public Cue start(long nowMs) {
    active = true;
    startMs = nowMs;
    nextTickMs = nowMs + timing.quietMs;
    fillerDone = stillDone = slowDone = false;
    currentStage = Stage.NONE;
    announcedStagesMask = 0;
    return Cue.ACK;
  }

  /**
   * Feeds a genuine pipeline stage transition (from Camera2 pre-flight or {@code /v1/ask/stream}).
   * Deduplicates repeated stages, holds ticks away from speech, and returns a short spoken phrase
   * when the user benefits from knowing the transition (or {@code ""} if silent).
   */
  public String onStage(Stage stage, long nowMs, UserProfile profile) {
    if (!active || stage == null || stage == Stage.NONE) return "";
    currentStage = stage;
    if (stage == Stage.SPEAKING) {
      finish(nowMs);
      return "";
    }
    int bit = 1 << stage.ordinal();
    if ((announcedStagesMask & bit) != 0) return "";
    announcedStagesMask |= bit;

    UserProfile p = profile == null ? UserProfile.STANDARD : profile;
    if (p == UserProfile.EXPERT
        && (stage == Stage.CAPTURING || stage == Stage.ANALYZING)) {
      return "";
    }
    String msg = stagePhrase(stage, p);
    if (!msg.isEmpty()) {
      // Suppress redundant generic filler if a concrete stage message already reassured the user.
      if (stage == Stage.BOOSTING_LOW_LIGHT || stage == Stage.ANALYZING) {
        fillerDone = true;
      }
      nextTickMs = Math.max(nextTickMs, nowMs + SPEECH_HOLD_MS);
    }
    return msg;
  }

  public Stage currentStage() {
    return currentStage;
  }

  /**
   * Call a few times per second while waiting. Returns at most one cue per call; a late caller
   * gets the cue for the current stage only, never a backlog of stale ones.
   */
  public Cue poll(long nowMs) {
    if (!active) return Cue.NONE;
    long elapsed = nowMs - startMs;
    if (elapsed >= timing.timeoutMs) {
      active = false;
      return Cue.TIMEOUT;
    }
    if (!slowDone && elapsed >= timing.slowMs) {
      slowDone = stillDone = fillerDone = true;
      nextTickMs = nowMs + SPEECH_HOLD_MS + SPEECH_HOLD_MS;
      return Cue.SLOW_HINT;
    }
    if (!stillDone && elapsed >= timing.stillMs) {
      stillDone = fillerDone = true;
      nextTickMs = nowMs + SPEECH_HOLD_MS;
      return Cue.STILL_WORKING;
    }
    if (!fillerDone && elapsed >= timing.fillerMs) {
      fillerDone = true;
      if (timing.spokenFiller) {
        nextTickMs = nowMs + SPEECH_HOLD_MS;
        return Cue.FILLER;
      }
    }
    if (nowMs >= nextTickMs) {
      nextTickMs = nowMs + timing.tickEveryMs;
      return Cue.TICK;
    }
    return Cue.NONE;
  }

  /** The answer is ready (or the user cancelled): stop all cues. Returns how long the wait was. */
  public long finish(long nowMs) {
    if (!active) return 0;
    active = false;
    currentStage = Stage.NONE;
    return Math.max(0, nowMs - startMs);
  }

  public boolean isActive() {
    return active;
  }

  /** True when the cue is spoken (as opposed to a tick or tap). */
  public static boolean isSpoken(Cue cue) {
    return cue == Cue.FILLER
        || cue == Cue.STILL_WORKING
        || cue == Cue.SLOW_HINT
        || cue == Cue.TIMEOUT;
  }

  /** Short Turkish phrase for a concrete real-time stage transition. */
  public static String stagePhrase(Stage stage, UserProfile profile) {
    if (stage == null) return "";
    UserProfile p = profile == null ? UserProfile.STANDARD : profile;
    switch (stage) {
      case BOOSTING_LOW_LIGHT:
        return p == UserProfile.EXPERT
            ? "Işık artırılıyor."
            : p == UserProfile.CHILD
                ? "Burası karanlık, ışığı açıyorum."
                : "Ortam karanlık, ışığı açıyorum.";
      case HOLDING_STEADY:
        return p == UserProfile.EXPERT
            ? "Sabit tut."
            : p == UserProfile.CHILD
                ? "Azıcık sabit tut, hemen okuyacağım."
                : "Bir saniye sabit tut.";
      case ANALYZING:
        return p == UserProfile.EXPERT
            ? ""
            : p == UserProfile.SENIOR
                ? "Yazıyı okuyorum, lütfen bekleyin."
                : "Okuyorum.";
      case CAPTURING:
      case SPEAKING:
      case NONE:
      default:
        return "";
    }
  }

  /** Short Turkish wording; empty for cues that are not spoken. */
  public static String phrase(Cue cue, Task task) {
    return phrase(cue, task, UserProfile.STANDARD);
  }

  /** Profile-adapted Turkish wording for Child, Standard, Senior, and Expert users. */
  public static String phrase(Cue cue, Task task, UserProfile profile) {
    Task t = task == null ? Task.ANSWER : task;
    UserProfile p = profile == null ? UserProfile.STANDARD : profile;
    if (p == UserProfile.CHILD) {
      switch (cue) {
        case FILLER:
          return t == Task.READ_TEXT ? "Yazıyı arıyorum." : "Hemen bakıyorum.";
        case STILL_WORKING:
          return t == Task.READ_TEXT
              ? "Azıcık daha bekle, kamerayı yavaşça gezdir."
              : "Azıcık daha bekle, hemen geliyor.";
        case SLOW_HINT:
          return t == Task.READ_TEXT
              ? "Yazı görünmedi. Kâğıdı biraz uzaklaştır. İstersen geri tuşuna bas."
              : "Biraz uzun sürdü. Vazgeçmek için Durdur de.";
        case TIMEOUT:
          return t == Task.READ_TEXT
              ? "Yazı bulamadım. Birlikte tekrar deneyelim, Oku de."
              : "Cevap gelmedi. Biraz sonra tekrar deneyelim.";
        default:
          return "";
      }
    }
    if (p == UserProfile.EXPERT) {
      switch (cue) {
        case FILLER:
          return t == Task.READ_TEXT ? "Arıyorum." : "Bakıyorum.";
        case STILL_WORKING:
          return "Sürüyor.";
        case SLOW_HINT:
          return t == Task.READ_TEXT
              ? "Yazı yok. Vazgeçmek için geri tuşuna bas."
              : "Uzadı. Vazgeçmek için Durdur de.";
        case TIMEOUT:
          return t == Task.LOCATION ? "Adres zaman aşımı." : "Zaman aşımı. Tekrar dene.";
        default:
          return "";
      }
    }
    if (p == UserProfile.SENIOR) {
      switch (cue) {
        case FILLER:
          return t == Task.READ_TEXT
              ? "Yazıyı arıyorum, sabit tutun."
              : t == Task.LOCATION
                  ? "Konumunuza bakıyorum."
                  : "Bakıyorum, lütfen bekleyin.";
        case STILL_WORKING:
          return t == Task.READ_TEXT
              ? "Hâlâ arıyorum. Kamerayı yazının üstünde yavaşça gezdirin."
              : "Hâlâ çalışıyorum, biraz daha bekleyin.";
        case SLOW_HINT:
          return t == Task.READ_TEXT
              ? "Henüz yazı görünmedi. Kâğıdı 25 santimetre uzakta tutun. Vazgeçmek için geri tuşuna bas."
              : "Bu biraz uzun sürdü. Vazgeçmek için alttaki Durdur düğmesine dokun veya Durdur de.";
        case TIMEOUT:
          return t == Task.LOCATION
              ? "Adres alınamadı. İnternet bağlantısını kontrol edip tekrar deneyin."
              : "Cevap alınamadı. Biraz sonra tekrar deneyin.";
        default:
          return "";
      }
    }

    switch (cue) {
      case FILLER:
        switch (t) {
          case READ_TEXT:
            return "Yazıyı arıyorum.";
          case LOCATION:
            return "Konumuna bakıyorum.";
          case CONNECT:
            return "Bağlanıyorum.";
          default:
            return "Bakıyorum.";
        }
      case STILL_WORKING:
        switch (t) {
          case READ_TEXT:
            return "Hâlâ arıyorum. Kamerayı yazının üstünde yavaşça gezdir.";
          case LOCATION:
            return "Adres hâlâ geliyor.";
          case CONNECT:
            return "Hâlâ bağlanıyorum. Bilekliği telefona yakın tut.";
          default:
            return "Hâlâ çalışıyorum, az kaldı.";
        }
      case SLOW_HINT:
        switch (t) {
          case READ_TEXT:
            return "Henüz yazı göremedim. Kâğıdı 20–30 santimetre uzakta sabit tut ya da ışığı"
                + " aç. Vazgeçmek için geri tuşuna bas.";
          case CONNECT:
            return "Bağlantı uzun sürdü. Bilekliğin açık olduğunu kontrol et. Vazgeçmek için"
                + " Durdur de.";
          default:
            return "Bu biraz uzun sürdü. Beklemek istemezsen Durdur de.";
        }
      case TIMEOUT:
        switch (t) {
          case READ_TEXT:
            return "Yazı bulunamadı. Tekrar denemek için Oku de.";
          case LOCATION:
            return "Adres alınamadı. Bağlantı yok olabilir.";
          case CONNECT:
            return "Bilekliğe bağlanılamadı. Biraz sonra tekrar dene.";
          default:
            return "Cevap alınamadı. Biraz sonra tekrar dene.";
        }
      default:
        return "";
    }
  }
}
