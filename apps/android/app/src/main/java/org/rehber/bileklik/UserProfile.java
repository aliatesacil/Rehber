package org.rehber.bileklik;

import java.util.Locale;

/**
 * One-tap usage profiles so the same bracelet and Android app suit a child, an adult, an older
 * user (with presbycusis, low vision, tremor, or neuropathy), and an experienced user.
 *
 * <p>Values stay aligned 1:1 with firmware {@code UserProfile.h} (WPM, haptic scale, volume caps,
 * fall detection, guardian SOS) and {@code services/ocr} API profile codes ({@code cocuk},
 * {@code yetiskin}, {@code yasli}, {@code uzman}).
 */
public enum UserProfile {
  CHILD(
      "Çocuk",
      "cocuk",
      Protocol.PROFILE_CHILD,
      "Çocuk profili: kısa ve yavaş cümleler, erken sesli bilgi, hafif titreşim, kulak korumalı"
          + " ses.",
      0,
      150,
      true,
      850,
      70,
      330,
      1400,
      784,
      587,
      false,
      400L,
      true,
      true,
      true),
  STANDARD(
      "Standart",
      "yetiskin",
      Protocol.PROFILE_STANDARD,
      "Standart profil: normal hız, kısa bilgilendirme.",
      1,
      165,
      true,
      1000,
      85,
      220,
      1760,
      880,
      660,
      false,
      250L,
      false,
      false,
      false),
  SENIOR(
      "Kıdemli",
      "yasli",
      Protocol.PROFILE_SENIOR,
      "Kıdemli profil: yavaş ve net ses, büyük düğmeler, 500–1800 hertz işitme dostu tonlar,"
          + " güçlü titreşim, düşme algılama açık.",
      0,
      140,
      true,
      1250,
      100,
      500,
      1800,
      900,
      650,
      true,
      650L,
      true,
      true,
      false),
  EXPERT(
      "Uzman",
      "uzman",
      Protocol.PROFILE_EXPERT,
      "Uzman profil: hızlı konuşma, beklerken yalnız tik sesi, en kısa cümleler.",
      2,
      220,
      false,
      1000,
      85,
      220,
      1760,
      1046,
      740,
      false,
      150L,
      false,
      false,
      false);

  public final String label;
  /** Canonical API profile code matching services/ocr (cocuk | yetiskin | yasli | uzman). */
  public final String apiCode;
  /** BLE v1 extension opcode for syncing this profile to the wristband. */
  public final int bleProfileOpcode;
  public final String spokenDescription;
  /** Index into the app's speech-rate table (0 = slow .. 3 = very fast). */
  public final int speechRateIndex;
  /** Target words-per-minute shared with firmware and services/ocr. */
  public final int speechRateWpm;
  /** Step-by-step spoken prompts and an early spoken filler while waiting. */
  public final boolean guidedPrompts;
  /** Vibration strength relative to the authored patterns, in permille. */
  public final int hapticScalePermille;
  /** Upper bound for TTS/earcon volume, percent; capped at 70% for children to protect hearing. */
  public final int maxVolumePercent;
  /** Earcon and LightSeeker audio frequency bounds (Hz); Senior clamped to presbycusis band. */
  public final int earconMinHz;
  public final int earconMaxHz;
  public final int earconAckHz;
  public final int earconTickHz;
  /** Enlarged high-contrast buttons and typography for older low-vision users. */
  public final boolean highContrastLargeUi;
  /** Minimum ms between non-STOP taps to shield against hand tremor double-taps. */
  public final long tremorGuardMs;
  /** Require explicit confirmation on SOS / destructive actions to prevent accidental triggers. */
  public final boolean confirmDestructiveOrSos;
  /** Notify caregiver/guardian by default on SOS (matches firmware notifyGuardianOnSos). */
  public final boolean guardianSosDefault;
  /** Simpler Turkish phrasing and hearing-safe volume cap for children. */
  public final boolean childSafeMode;

  UserProfile(
      String label,
      String apiCode,
      int bleProfileOpcode,
      String spokenDescription,
      int speechRateIndex,
      int speechRateWpm,
      boolean guidedPrompts,
      int hapticScalePermille,
      int maxVolumePercent,
      int earconMinHz,
      int earconMaxHz,
      int earconAckHz,
      int earconTickHz,
      boolean highContrastLargeUi,
      long tremorGuardMs,
      boolean confirmDestructiveOrSos,
      boolean guardianSosDefault,
      boolean childSafeMode) {
    this.label = label;
    this.apiCode = apiCode;
    this.bleProfileOpcode = bleProfileOpcode;
    this.spokenDescription = spokenDescription;
    this.speechRateIndex = speechRateIndex;
    this.speechRateWpm = speechRateWpm;
    this.guidedPrompts = guidedPrompts;
    this.hapticScalePermille = hapticScalePermille;
    this.maxVolumePercent = maxVolumePercent;
    this.earconMinHz = earconMinHz;
    this.earconMaxHz = earconMaxHz;
    this.earconAckHz = earconAckHz;
    this.earconTickHz = earconTickHz;
    this.highContrastLargeUi = highContrastLargeUi;
    this.tremorGuardMs = tremorGuardMs;
    this.confirmDestructiveOrSos = confirmDestructiveOrSos;
    this.guardianSosDefault = guardianSosDefault;
    this.childSafeMode = childSafeMode;
  }

  /** Waiting feedback: who needs words sooner, who wants only ticks. */
  public WaitCoach.Timing waitTiming() {
    switch (this) {
      case CHILD:
      case SENIOR:
        return WaitCoach.Timing.guided();
      case EXPERT:
        return WaitCoach.Timing.concise();
      default:
        return WaitCoach.Timing.standard();
    }
  }

  /** Falls matter most for older users; children at play would trigger it constantly. */
  public boolean fallDetectionDefault() {
    return this == SENIOR;
  }

  /** Clamps an arbitrary earcon frequency into this profile's safe audible band. */
  public int clampEarconHz(int hz) {
    return Math.max(earconMinHz, Math.min(earconMaxHz, hz));
  }

  /** TTS gain (0.0..1.0) respecting the profile volume ceiling. */
  public float ttsVolumeFraction() {
    return Math.max(0.2f, Math.min(1.0f, maxVolumePercent / 100f));
  }

  public UserProfile next() {
    UserProfile[] all = values();
    return all[(ordinal() + 1) % all.length];
  }

  public static UserProfile fromName(String name) {
    if (name == null) return STANDARD;
    for (UserProfile p : values()) if (p.name().equals(name)) return p;
    return fromApiCode(name);
  }

  /** Resolves API profile codes and aliases shared with services/ocr. */
  public static UserProfile fromApiCode(String code) {
    if (code == null) return STANDARD;
    String n = code.trim().toLowerCase(Locale.ROOT);
    switch (n) {
      case "cocuk":
      case "çocuk":
      case "child":
        return CHILD;
      case "yasli":
      case "yaşlı":
      case "kidemli":
      case "kıdemli":
      case "senior":
        return SENIOR;
      case "uzman":
      case "expert":
        return EXPERT;
      case "yetiskin":
      case "yetişkin":
      case "standard":
      case "standart":
      default:
        return STANDARD;
    }
  }
}
