package org.rehber.bileklik;

/**
 * Decisions for the wristband link and the emergency flow when the main screen is not driving
 * them: in the background, after the app was swiped away, or after the system restarted the
 * process for a band that came near (CompanionDeviceManager presence). Pure Java, unit-tested; the
 * Android side is {@link RehberLinkService} and {@link EmergencyCenter}.
 *
 * <p>Exactly one side keeps the link alive (2 s heartbeat, 12 s silence check, reconnects): the
 * main screen while its pulse runs (on screen, or in the background with "Arka planda çalış"),
 * otherwise the service while it runs, otherwise nobody (the link is closed). Fall and SOS events
 * never depend on which side that is: {@link LinkHub} hands each packet once to {@link
 * EmergencyCenter}.
 */
final class HeadlessPolicy {
  /** Who keeps the link alive right now. */
  enum Driver {
    NONE,
    /** MainActivity's pulse (it also speaks link problems through its own speech path). */
    SCREEN,
    /** RehberLinkService's pulse: background mode on and no screen driving. */
    SERVICE
  }

  static Driver linkDriver(boolean screenDriving, boolean serviceRunning) {
    if (screenDriving) return Driver.SCREEN;
    return serviceRunning ? Driver.SERVICE : Driver.NONE;
  }

  /**
   * The screen goes away (swiped from recents, back pressed, destroyed by the system): the
   * service, and with it the link and the fall/SOS handling, carries on only in background mode.
   * The user ends it with "Durdur" in its notification or by turning the mode off.
   */
  static boolean keepServiceWithoutScreen(boolean backgroundMode) {
    return backgroundMode;
  }

  /**
   * A countdown runs while the screen goes away. With the service carrying on it continues with
   * the notification and the alert screen; without it the process may end any moment, so it is
   * cancelled, as before. A configuration change keeps it: the new screen shows it again.
   */
  static boolean keepCountdownWithoutScreen(boolean changingConfigurations, boolean serviceStaysRunning) {
    return changingConfigurations || serviceStaysRunning;
  }

  /**
   * How long the emergency wake lock is held at most: the countdown, the SMS result window and a
   * margin. Released earlier when it is cancelled or the result arrives.
   */
  static long alertWakeMs(int countdownSeconds, long reportTimeoutMs) {
    return Math.max(0, countdownSeconds) * 1000L + Math.max(0L, reportTimeoutMs) + 30_000L;
  }

  /**
   * "Durdur" in the service notification while an emergency is under way: background mode goes
   * off at once, but the service (and so the process and the countdown) stays until it is over.
   */
  static boolean stopServiceNow(boolean emergencyBusy) {
    return !emergencyBusy;
  }

  /** The countdown notification (cancel action, full-screen alert) is needed off screen only. */
  static boolean countdownNotification(boolean appOnScreen) {
    return !appOnScreen;
  }

  /**
   * The system reports that a band came near (or went away) while the service is not running:
   * start it from the background (allowed by REQUEST_COMPANION_RUN_IN_BACKGROUND while the band is
   * associated) only for a band coming near that is exactly the associated band and the one the
   * link uses, in background mode, and with "Yakındaki cihazlar" granted (Android 12+), so the
   * reconnect it starts can actually succeed.
   */
  static boolean startOnPresence(
      int sdk,
      boolean backgroundMode,
      boolean bluetoothGranted,
      boolean near,
      String companionAddress,
      String bandAddress,
      String reportedAddress,
      boolean serviceRunning) {
    if (serviceRunning || !near || !backgroundMode || !bluetoothGranted) return false;
    return BandPresence.observing(sdk, companionAddress, bandAddress)
        && CompanionPairing.sameBand(reportedAddress, bandAddress);
  }

  /** The running service hears that the band came near: connect now if it drives the link. */
  static boolean serviceConnectOnAppear(
      Driver driver,
      boolean bluetoothGranted,
      boolean near,
      String companionAddress,
      String bandAddress,
      String reportedAddress,
      int sdk,
      boolean linkReady,
      boolean connecting) {
    if (driver != Driver.SERVICE || !bluetoothGranted || !near) return false;
    if (!BandPresence.observing(sdk, companionAddress, bandAddress)
        || !CompanionPairing.sameBand(reportedAddress, bandAddress)) return false;
    return BandPresence.connectOnAppear(true, linkReady, connecting, true);
  }

  /**
   * The service pulse's reconnect decision: the same rule as the screen's background pulse
   * ({@link BandPresence#shouldReconnect}), but never without the Bluetooth permission (a headless
   * attempt would only fail every few seconds).
   */
  static boolean serviceReconnect(
      boolean bluetoothGranted,
      boolean linkReady,
      boolean connecting,
      String bandAddress,
      boolean observing,
      BandPresence.State presence,
      long msSinceLastTry) {
    if (!bluetoothGranted) return false;
    boolean known = bandAddress != null && !bandAddress.trim().isEmpty();
    return BandPresence.shouldReconnect(true, linkReady, connecting, known, observing, presence, msSinceLastTry);
  }

  /** The wristband disarms after 7 s without a phone packet; silence for this long drops the link. */
  static final long SILENCE_MS = 12_000L;

  enum Beat {
    NONE,
    HEARTBEAT,
    /** Nothing heard for {@link #SILENCE_MS}: disconnect so the reconnect rule can run. */
    DROP
  }

  /** Same rule as the screen's pulse. */
  static Beat beat(boolean linkReady, long msSinceLastReceive) {
    if (!linkReady) return Beat.NONE;
    return msSinceLastReceive > SILENCE_MS ? Beat.DROP : Beat.HEARTBEAT;
  }

  /** Where the person can cancel, which decides the last sentence of the countdown speech. */
  enum CancelHint {
    /** The main screen: the dialog's İptal button or the voice command (the existing text). */
    SCREEN_AND_VOICE,
    /** The full-screen alert: its İptal button or the band's STOP button; no voice commands. */
    ALERT_SCREEN,
    /** Off screen: the notification's İptal action or the band's STOP button. */
    NOTIFICATION
  }

  static final String ALERT_SCREEN_CANCEL_HINT =
      " Vazgeçmek için İptal'e dokun ya da bileklikteki durdurma düğmesine bas.";
  static final String NOTIFICATION_CANCEL_HINT =
      " Vazgeçmek için bildirimdeki İptal'e dokun ya da bileklikteki durdurma düğmesine bas.";

  /** {@link EmergencyPlan#countdownSpeech} with the cancel sentence for where it is shown. */
  static String countdownSpeech(
      int seconds,
      EmergencyPlan.Channel channel,
      int contactCount,
      EmergencyPlan.Reason reason,
      CancelHint hint) {
    String s = EmergencyPlan.countdownSpeech(seconds, channel, contactCount, reason);
    if (hint == null || hint == CancelHint.SCREEN_AND_VOICE || !s.endsWith(EmergencyPlan.ON_SCREEN_CANCEL_HINT))
      return s;
    String head = s.substring(0, s.length() - EmergencyPlan.ON_SCREEN_CANCEL_HINT.length());
    return head + (hint == CancelHint.ALERT_SCREEN ? ALERT_SCREEN_CANCEL_HINT : NOTIFICATION_CANCEL_HINT);
  }

  // Back never cancels a countdown. Targeting Android 16 back is predictive (an edge swipe), so
  // an accidental one must not cancel it on the main screen nor hide İptal on the alert screen.

  /** A second back within this time closes the alert screen (the countdown goes on). */
  static final long BACK_AGAIN_MS = 4_000L;

  static final String ALERT_BACK_HINT =
      "Geri sayım sürüyor; geri tuşu durdurmaz. Durdurmak için İptal'e dokun. Ekranı yine de"
          + " kapatmak için geri tuşuna bir kez daha bas; geri sayım bildirimde sürer.";
  static final String SCREEN_BACK_HINT =
      "Geri sayım sürüyor; geri tuşu durdurmaz." + EmergencyPlan.ON_SCREEN_CANCEL_HINT;

  /**
   * Back on the alert screen: closes it when no countdown runs or when it is the second press
   * within {@link #BACK_AGAIN_MS}; otherwise the screen stays and says {@link #ALERT_BACK_HINT}.
   * {@code msSincePreviousBack} is negative when there was no earlier press.
   */
  static boolean backClosesAlert(boolean countdownActive, long msSincePreviousBack) {
    return !countdownActive || (msSincePreviousBack >= 0 && msSincePreviousBack < BACK_AGAIN_MS);
  }

  /** Title of the countdown notification and the alert screen. */
  static String alertTitle(EmergencyPlan.Reason reason) {
    if (reason == EmergencyPlan.Reason.FALL_CONFIRMED) return "Düşme algılandı";
    if (reason == EmergencyPlan.Reason.BRACELET_SOS) return "Bileklikten acil yardım";
    return "Acil yardım";
  }

  /**
   * The service's notification line. Without the screen and with the band linked it also says
   * that fall and SOS alerts are handled; never while the link is down (none can arrive then).
   */
  static String serviceText(BackgroundPolicy.State s, boolean screenDriving) {
    String base = BackgroundPolicy.notificationText(s);
    return screenDriving || s == null || !s.linkReady ? base : base + " • düşme ve acil uyarısı açık";
  }

  static final String LINK_LOST_SPEECH =
      "Bileklik bağlantısı kesildi. Yeniden bağlanana kadar düşme ve acil uyarısı telefona gelmez.";
  static final String SILENT_BAND_SPEECH =
      "Bileklikten yanıt yok. Bağlantı yeniden denenecek; o zamana kadar düşme ve acil uyarısı"
          + " telefona gelmez.";

  /**
   * What the service says (off screen) about a link status, or null. Only when it drives the
   * link and an established link just dropped: a failed reconnect attempt also reports
   * "kesildi", and must not be spoken every few seconds while the band is near but unreachable.
   */
  static String linkLostSpeech(Driver driver, String status, boolean establishedLinkDropped) {
    if (driver != Driver.SERVICE || !establishedLinkDropped || status == null || !status.contains("kesildi"))
      return null;
    return LINK_LOST_SPEECH;
  }

  private HeadlessPolicy() {}
}
