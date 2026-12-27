package org.rehber.bileklik;

import java.util.UUID;

/**
 * BLE v1 wristband command & event protocol shared with firmware {@code Protocol.h}.
 *
 * <p>Commands are 4 bytes: {@code [VERSION=1, opcode, seq, crc]}. Events are 8 bytes:
 * {@code [VERSION=1, eventId, seq, batteryLo, batteryHi, flags, result, crc]}.
 * Legacy opcodes {@code 0..7} are unchanged; {@code 8} ({@code WAIT_FIX}) is firmware-local;
 * extended opcodes {@code 9..24} and events {@code 7..17} match firmware v1 extensions cleanly.
 *
 * <p>First setup (docs/architecture/TELEFONSUZ_AJAN.md §3) writes {@link SetupBlob} frames to the
 * {@link #SETUP} characteristic; the bracelet answers with event {@link #EVT_SETUP_RESULT}, an
 * ordinary 8-byte event whose result byte is a {@code SetupBlob.RESULT_*} code.
 *
 * <p>A wristband without a satellite receiver asks for the phone's position with event {@link
 * #EVT_LOCATION_WANTED}; the phone writes {@link #position} packets to {@link #LOC}
 * (docs/architecture/YOL_TARIFI.md §5).
 */
public final class Protocol {
  public static final UUID SERVICE = UUID.fromString("b87a0000-1e75-4bd0-a6f5-2d7b739a1000"),
      CMD = UUID.fromString("b87a0001-1e75-4bd0-a6f5-2d7b739a1000"),
      EVENT = UUID.fromString("b87a0002-1e75-4bd0-a6f5-2d7b739a1000"),
      /** Write with response, encrypted bond required (like {@link #CMD}). */
      SETUP = UUID.fromString("b87a0003-1e75-4bd0-a6f5-2d7b739a1000"),
      /** Optional, write with response, encrypted bond required: the phone's position. */
      LOC = UUID.fromString("b87a0004-1e75-4bd0-a6f5-2d7b739a1000"),
      CCC = UUID.fromString("00002902-0000-1000-8000-00805f9b34fb");

  // Phone -> Wristband command opcodes (0..7 legacy, 8 firmware-local, 9..24 extended).
  public static final int HEARTBEAT = 0,
      LEFT = 1,
      RIGHT = 2,
      STRAIGHT = 3,
      ARRIVED = 4,
      STOP = 5,
      FIND = 6,
      STOP_ALL = 7,
      WAIT_FIX_LOCAL = 8,
      WAIT_ACK = 9,
      WAIT_TICK = 10,
      ALERT_SMOKE = 11,
      ALERT_SIREN = 12,
      ALERT_HORN = 13,
      ALERT_DOORBELL = 14,
      HAPTIC_CLOCK = 15,
      QUIET_ON = 16,
      QUIET_OFF = 17,
      PROFILE_CHILD = 18,
      PROFILE_STANDARD = 19,
      PROFILE_SENIOR = 20,
      PROFILE_EXPERT = 21,
      LIGHT_CHECK = 22,
      /** The result of the wristband's own SOS or confirmed fall, see {@link WristCall}. Older firmware ignores both. */
      SOS_SENT = 23,
      SOS_FAILED = 24;

  // Wristband -> Phone event IDs (0..7 existing, 8..17 extended).
  public static final int EVT_STATUS = 0,
      EVT_ACK = 1,
      EVT_READ = 2,
      EVT_REPEAT = 3,
      EVT_STOPPED = 4,
      EVT_LINK_LOST = 5,
      EVT_LOW_BATTERY = 6,
      EVT_CAMERA_RESULT = 7,
      EVT_ASK_VOICE = 8,
      EVT_FALL_SUSPECTED = 9,
      EVT_FALL_CONFIRMED = 10,
      EVT_FALL_CANCELLED = 11,
      EVT_SOS_TRIGGERED = 12,
      EVT_LIGHT_STATE = 13,
      EVT_THERMAL_STATE = 14,
      EVT_FIT_ADVICE = 15,
      EVT_SETUP_RESULT = 16,
      /** Result 1: the wristband wants the phone's position (again every 20 s); 0: no more. */
      EVT_LOCATION_WANTED = 17;

  // Event result encodings aligned with firmware.
  public static final int LIGHT_DARK = 0, LIGHT_DIM = 1, LIGHT_BRIGHT = 2, LIGHT_GLARE = 3;
  public static final int THERMAL_NORMAL = 0,
      THERMAL_WARM = 1,
      THERMAL_HOT = 2,
      THERMAL_CRITICAL = 3,
      THERMAL_FAULT = 4;
  public static final int FIT_UNKNOWN = 0, FIT_GOOD = 1, FIT_LOOSE = 2, FIT_TIGHT = 3;

  public static byte crc(byte[] a, int n) {
    byte c = (byte) 0xA5;
    for (int i = 0; i < n; i++) c ^= a[i];
    return c;
  }

  public static byte[] command(int op, int seq) {
    byte[] p = {1, (byte) op, (byte) seq, 0};
    p[3] = crc(p, 3);
    return p;
  }

  /** Any event id passes framing; ids up to {@link #EVT_LOCATION_WANTED} are known. */
  public static boolean validEvent(byte[] p) {
    return p != null && p.length == 8 && p[0] == 1 && p[7] == crc(p, 7);
  }

  /** 1 or 0 for a {@link #EVT_LOCATION_WANTED} packet that says so, -1 for every other packet. */
  public static int locationWanted(byte[] p) {
    if (!validEvent(p) || (p[1] & 255) != EVT_LOCATION_WANTED) return -1;
    int result = p[6] & 255;
    return result <= 1 ? result : -1;
  }

  public static final int POSITION_BYTES = 18;
  /** Faster than this no receiver is right about someone with a wristband on. */
  private static final double MAX_SPEED_MPS = 100;

  /**
   * The {@link #LOC} packet, or null for a position that must not be sent: coordinates that are not
   * on the earth or exactly 0, 0, and an accuracy that is unknown (NaN, zero or less, infinite).
   *
   * <p>Little-endian. Coordinates, speed (cm/s) and bearing (0.1°, 0..3599) go to the nearest step;
   * accuracy (dm, 1..65535) and age (0.1 s, 255 = older) go up, so that rounding never makes a
   * position better than it is. A speed outside 0..100 m/s and a bearing that is NaN or infinite
   * are marked as not valid and written as 0.
   */
  public static byte[] position(
      double latDeg, double lonDeg, double accuracyM, double speedMps, double bearingDeg, long ageMs) {
    if (!(Math.abs(latDeg) <= 90) || !(Math.abs(lonDeg) <= 180)) return null; // NaN too
    if (!(accuracyM > 0) || Double.isInfinite(accuracyM)) return null;
    int lat = (int) Math.round(latDeg * 1e7), lon = (int) Math.round(lonDeg * 1e7);
    if (lat == 0 && lon == 0) return null;
    boolean speed = speedMps >= 0 && speedMps <= MAX_SPEED_MPS;
    boolean bearing = !Double.isNaN(bearingDeg) && !Double.isInfinite(bearingDeg);
    // The small step back: 8.3f is 8.30000019 as a double and still 83 dm.
    int dm = (int) Math.max(1, Math.min(65_535, Math.ceil(accuracyM * 10 - 1e-3)));
    int age = ageMs <= 0 ? 0 : ageMs > 25_400 ? 255 : (int) ((ageMs + 99) / 100);
    byte[] p = new byte[POSITION_BYTES];
    p[0] = 1;
    p[1] = (byte) ((speed ? 1 : 0) | (bearing ? 2 : 0));
    put(p, 2, 4, lat);
    put(p, 6, 4, lon);
    put(p, 10, 2, dm);
    put(p, 12, 2, speed ? Math.round(speedMps * 100) : 0);
    put(p, 14, 2, bearing ? Math.floorMod(Math.round(bearingDeg % 360 * 10), 3_600L) : 0);
    p[16] = (byte) age;
    p[17] = crc(p, 17);
    return p;
  }

  private static void put(byte[] p, int at, int bytes, long value) {
    for (int i = 0; i < bytes; i++) p[at + i] = (byte) (value >> 8 * i);
  }

  public static boolean isLegacyCommand(int op) {
    return op >= HEARTBEAT && op <= STOP_ALL;
  }

  public static boolean isExtendedCommand(int op) {
    return op >= WAIT_ACK && op <= SOS_FAILED;
  }

  public static boolean isUrgentCommand(int op) {
    return op == STOP
        || op == STOP_ALL
        || op == ALERT_SMOKE
        || op == ALERT_SIREN
        || op == ALERT_HORN;
  }

  public static int commandForProfile(UserProfile profile) {
    if (profile == null) return PROFILE_STANDARD;
    switch (profile) {
      case CHILD:
        return PROFILE_CHILD;
      case SENIOR:
        return PROFILE_SENIOR;
      case EXPERT:
        return PROFILE_EXPERT;
      case STANDARD:
      default:
        return PROFILE_STANDARD;
    }
  }

  // EVT_CAMERA_RESULT result codes: 0..9 as in firmware/esp32/RehberKamera, 10..15 PoC additions
  // (firmware/poc/PocRuntime.h ReadResult; 14 and 15 since 11 Dec 2026).
  public static final int CAM_OK = 0,
      CAM_CONFIG = 1,
      CAM_CAMERA = 2,
      CAM_MODEM = 3,
      CAM_NETWORK = 4,
      CAM_CLOCK = 5,
      CAM_HTTP = 6,
      CAM_MEMORY = 7,
      CAM_AUDIO = 8,
      CAM_CANCELLED = 9,
      CAM_TIMEOUT = 10,
      CAM_DARK = 11,
      CAM_PHONE = 12,
      CAM_UNAVAILABLE = 13,
      CAM_THERMAL = 14,
      CAM_BATTERY = 15;

  /** Short name of an event id for the diagnostics readout ("düşme onayı", "bilinmeyen 42"). */
  public static String eventName(int eventId) {
    switch (eventId) {
      case EVT_STATUS: return "durum";
      case EVT_ACK: return "onay";
      case EVT_READ: return "okuma tuşu";
      case EVT_REPEAT: return "tekrar tuşu";
      case EVT_STOPPED: return "durdurma";
      case EVT_LINK_LOST: return "bağlantı kaybı";
      case EVT_LOW_BATTERY: return "düşük pil";
      case EVT_CAMERA_RESULT: return "kamera sonucu";
      case EVT_ASK_VOICE: return "sesli soru";
      case EVT_FALL_SUSPECTED: return "düşme şüphesi";
      case EVT_FALL_CONFIRMED: return "düşme onayı";
      case EVT_FALL_CANCELLED: return "düşme iptali";
      case EVT_SOS_TRIGGERED: return "acil yardım";
      case EVT_LIGHT_STATE: return "ışık";
      case EVT_THERMAL_STATE: return "sıcaklık";
      case EVT_FIT_ADVICE: return "takma uyarısı";
      case EVT_SETUP_RESULT: return "kurulum sonucu";
      case EVT_LOCATION_WANTED: return "konum isteği";
      default: return "bilinmeyen " + eventId;
    }
  }

  /** Human-readable Turkish announcement for extended wristband events (empty if silent). */
  public static String describeExtendedEvent(int eventId, int result) {
    switch (eventId) {
      case EVT_LOW_BATTERY:
        return "Bileklik pili azaldı. Titreşimler kapanabilir; bilekliği şarja tak.";
      case EVT_CAMERA_RESULT:
        switch (result) {
          case CAM_OK:
            return ""; // the wristband plays the answer itself
          case CAM_CONFIG:
            return "Bileklik okuma için ayarlı değil. Bileklik kurulumunu yap.";
          case CAM_CAMERA:
            return "Bileklik kamerası çalışmadı. Bilekliği kapatıp aç, sonra yeniden dene.";
          case CAM_MODEM:
            return "Bileklik mobil ağa bağlanamadı. Açık alanda yeniden dene.";
          case CAM_NETWORK:
            return "Bileklik okuma sırasında bağlantıyı kaybetti. Yeniden dene.";
          case CAM_CLOCK:
            return "Bileklik saati henüz ayarlı değil. Biraz bekleyip yeniden dene.";
          case CAM_HTTP:
            return "Okuma sunucusu cevap vermedi. Yeniden dene.";
          case CAM_MEMORY:
            return "Bileklik belleği yetmedi. Yeniden dene.";
          case CAM_AUDIO:
            return "Bileklik cevabı çalamadı. Hoparlörü kontrol et.";
          case CAM_CANCELLED:
            return "Bileklikteki okuma iptal edildi.";
          case CAM_TIMEOUT:
            return "Bileklikteki okuma zaman aşımına uğradı. Yeniden dene.";
          case CAM_DARK:
            return "Ortam çok karanlık, bileklik okuyamadı. Işığı aç.";
          case CAM_PHONE:
            return "Bileklik okumayı telefon kamerasına bıraktı.";
          case CAM_UNAVAILABLE:
            return "Sunucunun ses tanıma hizmeti şu an kapalı. Daha sonra yeniden dene.";
          case CAM_THERMAL:
            // Warm, or worked for long: the wristband sends one code for both (ReadResult::Thermal).
            return "Kamera biraz dinleniyor. Birkaç dakika sonra yeniden dene.";
          case CAM_BATTERY:
            return "Bileklik pil tasarrufunda: kamera kapalı, acil yardım ve düşme algısı açık. Bilekliği şarja tak.";
          default:
            return "Bileklikteki okuma başarısız oldu (kod " + result + ").";
        }
      case EVT_FALL_SUSPECTED:
        return result > 0
            ? "Düştün mü? İyiysen Durdur'a bas. " + result + " saniye içinde yardım çağrılacak."
            : "Düştün mü? İyiysen Durdur düğmesine bas.";
      case EVT_FALL_CONFIRMED:
        return "Düşme onaylandı. Acil konum paylaşımı başlatılıyor.";
      case EVT_FALL_CANCELLED:
        return "Tamam, düşme uyarısı iptal edildi.";
      case EVT_SOS_TRIGGERED:
        return (result & 1) != 0
            ? "Acil yardım tetiklendi. Yakınına konum paylaşılıyor."
            : "Acil yardım tetiklendi.";
      case EVT_LIGHT_STATE:
        switch (result) {
          case LIGHT_DARK:
            return "Bileklik sensörü: Ortam karanlık. Işık kapalı olabilir.";
          case LIGHT_DIM:
            return "Bileklik sensörü: Ortam loş. Okuma için ek ışık gerekebilir.";
          case LIGHT_BRIGHT:
            return "Bileklik sensörü: Ortam aydınlık. Işık açık.";
          case LIGHT_GLARE:
            return "Bileklik sensörü: Parlama algılandı. Bileğini hafifçe eğ.";
          default:
            return "";
        }
      case EVT_THERMAL_STATE:
        switch (result) {
          case THERMAL_HOT:
            return "Bileklik biraz ısındı. Kısa bir süre çıkarıp dinlendirebilirsin.";
          case THERMAL_CRITICAL:
            return "Dikkat! Bileklik fazla ısındı. Hemen çıkar ve dinlendir.";
          case THERMAL_FAULT:
            return "Bileklik sıcaklık sensörü hatası algılandı.";
          default:
            return "";
        }
      case EVT_SETUP_RESULT:
        return SetupBlob.resultMessage(result);
      case EVT_FIT_ADVICE:
        switch (result) {
          case FIT_GOOD:
            return "Bileklik konumu ve sıkılığı uygun.";
          case FIT_LOOSE:
            return "Bileklik biraz gevşek görünüyor. Titreşimi net hissetmek için bir kademe sık.";
          case FIT_TIGHT:
            return "Bileklik biraz sıkı görünüyor. Rahat kullanım için bir kademe gevşet.";
          default:
            return "";
        }
      default:
        return "";
    }
  }

  private Protocol() {}
}
