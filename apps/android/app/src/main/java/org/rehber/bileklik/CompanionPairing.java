package org.rehber.bileklik;

import java.util.Locale;
import java.util.regex.Pattern;

/**
 * Optional system pairing of the wristband through Android's CompanionDeviceManager (CDM). Pure
 * Java: what the association request asks for on which Android version, address handling and the
 * spoken texts. The Android calls are in {@link AndroidCompanionGateway} behind {@link
 * CompanionGateway}.
 *
 * <p>Why: an associated band lets the system tell the app when the band comes near or goes away
 * (API 31+, {@link BandPresenceService}), so in background mode the link reconnects at once
 * instead of at the next 30 s slot, and only seldom tries while the band is away; the association
 * also exempts the app from background limits then. That holds with the app swiped away too: the
 * link and fall/SOS handling live in {@link RehberLinkService} and {@link EmergencyCenter}, and a
 * band coming near may start the service again ({@link HeadlessPolicy#startOnPresence}). Never
 * required: setup and the ordinary Bluetooth connection work without it, and the user can decline
 * or forget it.
 */
final class CompanionPairing {
  /** The address the user picked in the system dialog (uppercase MAC), in rehber_prefs. */
  static final String PREF_ADDRESS = "companion_address";
  /** Advertised names of REHBER bands: "Rehber Bileklik", "Rehber PoC", "Rehber v03". */
  static final String NAME_REGEX = "(?i)^rehber(\\s.*)?$";
  /** DEVICE_PROFILE_WATCH is used from Android 13; earlier the association has no profile. */
  static final int WATCH_PROFILE_MIN_SDK = 33;
  /** Presence callbacks (CompanionDeviceService, startObservingDevicePresence). */
  static final int PRESENCE_MIN_SDK = 31;
  /**
   * Android 16: presence observed per association id (ObservingDevicePresenceRequest) and
   * reported as one DevicePresenceEvent; the per-address calls and callbacks are deprecated.
   */
  static final int PRESENCE_REQUEST_MIN_SDK = 36;

  /**
   * Near (true), away (false) or not about a Bluetooth band (null) for a {@code
   * DevicePresenceEvent} type: EVENT_BLE_APPEARED 0, EVENT_BLE_DISAPPEARED 1, EVENT_BT_CONNECTED 2,
   * EVENT_BT_DISCONNECTED 3 (API 36 constants, kept literal); self-managed and UUID events are not.
   */
  static Boolean presenceNear(int event) {
    switch (event) {
      case 0:
      case 2:
        return Boolean.TRUE;
      case 1:
      case 3:
        return Boolean.FALSE;
      default:
        return null;
    }
  }
  /** associate(request, executor, callback) with onAssociationPending / onAssociationCreated. */
  static final int EXECUTOR_API_MIN_SDK = 33;

  private static final Pattern NAME = Pattern.compile(NAME_REGEX);
  private static final Pattern MAC = Pattern.compile("[0-9A-F]{2}(:[0-9A-F]{2}){5}");

  /** What one association request asks the system for. */
  static final class Plan {
    /** The "watch" device profile (Android 13+). */
    final boolean watchProfile;
    /** A known band: the system shows one confirmation for exactly that address. */
    final boolean singleDevice;
    /** The known band's address (uppercase) or null: then a list filtered by service and name. */
    final String address;
    /** The wristband's GATT service, what BleLink scans for. */
    final String serviceUuid;
    /** Second filter (either matches): bands that advertise only their name. */
    final String namePattern;
    final boolean executorCallbacks;
    final boolean observePresence;

    Plan(boolean watchProfile, String address, boolean executorCallbacks, boolean observePresence) {
      this.watchProfile = watchProfile;
      this.address = address;
      this.singleDevice = address != null;
      this.serviceUuid = Protocol.SERVICE.toString();
      this.namePattern = NAME_REGEX;
      this.executorCallbacks = executorCallbacks;
      this.observePresence = observePresence;
    }
  }

  static Plan plan(int sdk, String knownAddress) {
    return new Plan(
        sdk >= WATCH_PROFILE_MIN_SDK,
        normalize(knownAddress),
        sdk >= EXECUTOR_API_MIN_SDK,
        sdk >= PRESENCE_MIN_SDK);
  }

  /** "aa:bb:…" → "AA:BB:…"; null when it is not a Bluetooth address. */
  static String normalize(String mac) {
    if (mac == null) return null;
    String m = mac.trim().toUpperCase(Locale.ROOT);
    return MAC.matcher(m).matches() ? m : null;
  }

  static boolean sameBand(String a, String b) {
    String x = normalize(a), y = normalize(b);
    return x != null && x.equals(y);
  }

  static boolean nameMatches(String name) {
    return name != null && NAME.matcher(name.trim()).matches();
  }

  /** "Rehber • EE:FF" for screens and speech; never the full address. */
  static String shortName(String mac) {
    String m = normalize(mac);
    return "Rehber • " + (m == null ? "?" : m.substring(m.length() - 5));
  }

  /** Spoken and shown before the system dialog opens. */
  static String explanation(int sdk) {
    String s =
        "İsteğe bağlı. Bileklik, Android'in eşlik eden cihaz özelliğiyle bu telefona tanıtılır."
            + " REHBER arka planda açıkken bağlantı daha kararlı olur";
    if (sdk >= PRESENCE_MIN_SDK)
      s += "; bileklik yaklaşınca hemen yeniden bağlanılır, uzaktayken seyrek aranır ve pil daha az"
          + " harcanır";
    s += ". Sistem bir pencere açar: bilekliğini seçip onayla.";
    if (sdk >= WATCH_PROFILE_MIN_SDK)
      s += " Pencere saat olarak bazı izinleri de önerebilir; örneğin acil durum SMS'i ve yakındaki"
          + " cihazlar. Ne verileceği pencerede yazar.";
    return s + " İstemezsen atla: kurulum ve bağlantı yine çalışır.";
  }

  static String associatedSpeech(String mac, int sdk) {
    return shortName(mac)
        + " sisteme tanıtıldı."
        + (sdk >= PRESENCE_MIN_SDK
            ? " Arka planda çalış açıksa, uygulama kapatılsa da bileklik yaklaşınca bağlantı hemen"
                + " yeniden kurulur; düşme ve acil uyarıları telefonda karşılanır. Bildirimdeki"
                + " Durdur ile bu da durur."
            : " REHBER arka planda açıkken bağlantı daha kararlı olur.");
  }

  static String forgottenSpeech(String mac) {
    return shortName(mac)
        + " sistemden kaldırıldı. Telefon bilekliğe yine “Kayıtlı bilekliğe bağlan” ile bağlanabilir.";
  }

  private CompanionPairing() {}
}
