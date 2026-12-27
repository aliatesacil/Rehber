package org.rehber.bileklik;

import java.util.ArrayList;
import java.util.List;

/**
 * Decisions for the optional "Arka planda çalış" mode (off by default; the product's default is
 * still "phone only for first setup"). When on, {@link RehberLinkService} runs as a foreground
 * service: the BLE link and fall/SOS handling ({@link EmergencyCenter}) go on with the screen off
 * and after the app is swiped away; phone navigation, route recording and the sound monitor go on
 * with the screen off while MainActivity exists. Who keeps the link alive when is decided in
 * {@link HeadlessPolicy}. Pure Java, unit-tested.
 */
public final class BackgroundPolicy {
  public static final String PREF_KEY = "background_mode";

  // android.content.pm.ServiceInfo.FOREGROUND_SERVICE_TYPE_* (API 29/30 constants, kept literal).
  public static final int TYPE_LOCATION = 0x08, TYPE_CONNECTED_DEVICE = 0x10, TYPE_MICROPHONE = 0x80;

  /** What is running right now; drives the service type, the wake lock and the notification. */
  public static final class State {
    public final boolean linkReady, navigating, recording, soundMonitor, inBackground;

    public State(
        boolean linkReady,
        boolean navigating,
        boolean recording,
        boolean soundMonitor,
        boolean inBackground) {
      this.linkReady = linkReady;
      this.navigating = navigating;
      this.recording = recording;
      this.soundMonitor = soundMonitor;
      this.inBackground = inBackground;
    }

    @Override
    public boolean equals(Object o) {
      if (!(o instanceof State)) return false;
      State s = (State) o;
      return linkReady == s.linkReady
          && navigating == s.navigating
          && recording == s.recording
          && soundMonitor == s.soundMonitor
          && inBackground == s.inBackground;
    }

    @Override
    public int hashCode() {
      return (linkReady ? 1 : 0)
          | (navigating ? 2 : 0)
          | (recording ? 4 : 0)
          | (soundMonitor ? 8 : 0)
          | (inBackground ? 16 : 0);
    }
  }

  /** onPause keeps work running only when the user turned the mode on and the service runs. */
  public static boolean keepRunning(boolean settingOn, boolean serviceRunning) {
    return settingOn && serviceRunning;
  }

  /**
   * Foreground service types to pass to startForeground. Android 14 refuses a type whose runtime
   * permission is missing, so each type is included only with its permission. 0 on API 26–28
   * means "no type" (types did not exist yet).
   */
  public static int serviceTypes(
      int sdk,
      boolean bluetoothGranted,
      boolean locationGranted,
      boolean micGranted,
      boolean wantLocation,
      boolean wantMic) {
    if (sdk < 29) return 0;
    int t = 0;
    if (sdk < 31 || bluetoothGranted) t |= TYPE_CONNECTED_DEVICE;
    if (wantLocation && locationGranted) t |= TYPE_LOCATION;
    if (wantMic && micGranted && sdk >= 30) t |= TYPE_MICROPHONE;
    return t;
  }

  /**
   * Whether the service takes the location type while the app is on screen. For a wristband that may
   * ask for the phone's position it must be there before it asks: Android 14+ refuses to add the
   * type once the app is off screen (SecurityException), Android 11–13 add it without access.
   */
  public static boolean wantsLocation(boolean navigating, boolean recording, boolean bandAsksPosition) {
    return navigating || recording || bandAsksPosition;
  }

  /** {@code savedBand}: the last wristband seen with the {@link Protocol#LOC} characteristic. */
  public static boolean bandAsksPosition(String savedBand, String band) {
    return CompanionPairing.sameBand(savedBand, band);
  }

  /**
   * The types without the main screen: no microphone, and a location type only if it is already
   * {@code held} and the wristband may ask for the position. Leaving a type out is allowed off
   * screen, adding one is not.
   */
  public static int typesWithoutScreen(
      int sdk, boolean bluetoothGranted, boolean locationGranted, boolean bandAsksPosition, int held) {
    boolean keep = bandAsksPosition && (held & TYPE_LOCATION) != 0;
    return serviceTypes(sdk, bluetoothGranted, locationGranted, false, keep, false);
  }

  /** On API 29+ a foreground service needs at least one type it is allowed to use. */
  public static boolean canStart(int sdk, int types) {
    return sdk < 29 || types != 0;
  }

  /**
   * The wristband disarms 7 s after the last phone packet, and a sleeping CPU stops the 2 s
   * heartbeat; so in the background a partial wake lock is held while the link is up or a walk
   * is being guided or recorded. Never in the foreground, never for the sound monitor alone
   * (audio capture keeps its own wake lock).
   */
  public static boolean needsWakeLock(State s) {
    return s != null && s.inBackground && (s.linkReady || s.navigating || s.recording);
  }

  /** Minimum time between background reconnect attempts to the last band. */
  public static final long RECONNECT_EVERY_MS = 30_000L;

  /**
   * In the background a dropped link is retried (fall/SOS events need it), at most every
   * {@link #RECONNECT_EVERY_MS}, only to a known band and never while a connection is underway.
   * In the foreground the user reconnects with the buttons, as before.
   */
  public static boolean shouldReconnect(
      boolean inBackground, boolean linkReady, boolean connecting, boolean knownBand, long msSinceLastTry) {
    return inBackground && !linkReady && !connecting && knownBand && msSinceLastTry >= RECONNECT_EVERY_MS;
  }

  /** Ongoing notification text: "Bileklik bağlı • rota takibi • çevre sesi". */
  public static String notificationText(State s) {
    List<String> parts = new ArrayList<>();
    parts.add(s != null && s.linkReady ? "Bileklik bağlı" : "Bileklik bağlı değil");
    if (s != null && s.navigating) parts.add("rota takibi");
    if (s != null && s.recording) parts.add("rota kaydı");
    if (s != null && s.soundMonitor) parts.add("çevre sesi");
    return String.join(" • ", parts);
  }

  /** Why the mode cannot start, as speech; empty when it can. */
  public static String blockedSpeech(int sdk, boolean bluetoothGranted) {
    if (sdk >= 31 && !bluetoothGranted)
      return "Arka planda çalışmak için Yakındaki cihazlar iznini ver.";
    return "";
  }

  private BackgroundPolicy() {}
}
