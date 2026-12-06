package org.rehber.bileklik;

import java.util.UUID;

/**
 * BLE v1 wristband command & event protocol shared with firmware {@code Protocol.h}.
 *
 * <p>Commands are 4 bytes: {@code [VERSION=1, opcode, seq, crc]}. Events are 8 bytes:
 * {@code [VERSION=1, eventId, seq, batteryLo, batteryHi, flags, result, crc]}.
 * Legacy opcodes {@code 0..7} are unchanged; {@code 8} ({@code WAIT_FIX}) is firmware-local;
 * extended opcodes {@code 9..22} and events {@code 7..15} match firmware v1 extensions cleanly.
 */
public final class Protocol {
  public static final UUID SERVICE = UUID.fromString("b87a0000-1e75-4bd0-a6f5-2d7b739a1000"),
      CMD = UUID.fromString("b87a0001-1e75-4bd0-a6f5-2d7b739a1000"),
      EVENT = UUID.fromString("b87a0002-1e75-4bd0-a6f5-2d7b739a1000"),
      CCC = UUID.fromString("00002902-0000-1000-8000-00805f9b34fb");

  // Phone -> Wristband command opcodes (0..7 legacy, 8 firmware-local, 9..22 extended).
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
      LIGHT_CHECK = 22;

  // Wristband -> Phone event IDs (0..7 existing, 8..15 extended).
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
      EVT_FIT_ADVICE = 15;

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

  public static boolean validEvent(byte[] p) {
    return p != null && p.length == 8 && p[0] == 1 && p[7] == crc(p, 7);
  }

  public static boolean isLegacyCommand(int op) {
    return op >= HEARTBEAT && op <= STOP_ALL;
  }

  public static boolean isExtendedCommand(int op) {
    return op >= WAIT_ACK && op <= LIGHT_CHECK;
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

  /** Human-readable Turkish announcement for extended wristband events (empty if silent). */
  public static String describeExtendedEvent(int eventId, int result) {
    switch (eventId) {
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
