package org.rehber.bileklik;

/**
 * The wristband's 13 recognisable sounds (firmware {@code SoundAlert}, same numbers: bit
 * {@code code - 1} of the per-sound mask, as in SES_TANIMA.md and the PoC's NVS "snd" key).
 *
 * <p>On the phone: smoke alarm, siren, car horn and doorbell come from the rule detector
 * ({@link SoundAlertDetector}); door knock, cough, baby, dog, cat, water, beep, glass, siren and
 * horn from the model ({@link SoundModel}). The kettle whistle has only a firmware heuristic, so the
 * phone cannot hear it ({@link #onPhone} false).
 */
public enum SoundKind {
  SMOKE_ALARM(1, "Duman veya yangın alarmı", "Dikkat! Duman veya yangın alarmı algılandı.", true, Protocol.ALERT_SMOKE),
  SIREN(2, "Siren", "Dikkat! Siren sesi algılandı.", true, Protocol.ALERT_SIREN),
  CAR_HORN(3, "Araç kornası", "Dikkat! Yakında araç kornası algılandı.", true, Protocol.ALERT_HORN),
  DOORBELL(4, "Kapı zili", "Kapı zili algılandı.", false, Protocol.ALERT_DOORBELL),
  GLASS_BREAK(5, "Cam kırılması", "Dikkat! Cam kırılması sesi algılandı.", true, -1),
  DOOR_KNOCK(6, "Kapı tıklatma", "Kapı çalınıyor.", false, -1),
  COUGH(7, "Öksürük", "Öksürük sesi algılandı.", false, -1),
  BABY_CRY(8, "Bebek ağlaması", "Bebek ağlıyor.", false, -1),
  DOG(9, "Köpek havlaması", "Köpek havlaması algılandı.", false, -1),
  CAT(10, "Kedi miyavlaması", "Kedi sesi algılandı.", false, -1),
  WATER_RUNNING(11, "Akan su", "Akan su sesi algılandı. Musluk açık kalmış olabilir.", false, -1),
  BEEP(12, "Bip sesi", "Bip sesi algılandı; bir cihaz uyarı veriyor olabilir.", false, -1),
  KETTLE(13, "Çaydanlık düdüğü", "Çaydanlık düdüğü algılandı.", false, -1);

  /** Firmware SoundAlert value, 1..13. */
  public final int code;
  public final String label;
  public final String message;
  /** Safety sounds are spoken urgently (through quiet mode) and win over others in one window. */
  public final boolean safety;
  /** Wristband command for this alert's vibration pattern, or -1 when the band has none. */
  public final int bleCue;

  SoundKind(int code, String label, String message, boolean safety, int bleCue) {
    this.code = code;
    this.label = label;
    this.message = message;
    this.safety = safety;
    this.bleCue = bleCue;
  }

  /** The wristband's default: smoke, siren, horn, doorbell, glass, knock (agent::kSoundMaskDefault). */
  public static final int DEFAULT_MASK = 0x003F;
  public static final String PREF_KEY = "sound_mask";

  public int bit() {
    return 1 << (code - 1);
  }

  public boolean enabledIn(int mask) {
    return (mask & bit()) != 0;
  }

  public boolean onPhone() {
    return this != KETTLE;
  }

  /** "Duman veya yangın alarmı, siren ve kapı zili dinlenecek." for the sounds this phone can hear. */
  public static String describe(int mask) {
    java.util.List<String> on = new java.util.ArrayList<>();
    for (SoundKind k : values()) if (k.onPhone() && k.enabledIn(mask)) on.add(k.label.toLowerCase(java.util.Locale.forLanguageTag("tr-TR")));
    if (on.isEmpty()) return "Hiçbir ses seçili değil.";
    String list =
        on.size() == 1
            ? on.get(0)
            : String.join(", ", on.subList(0, on.size() - 1)) + " ve " + on.get(on.size() - 1);
    return Character.toUpperCase(list.charAt(0)) + list.substring(1) + " dinlenecek.";
  }

  public static SoundKind ofCode(int code) {
    for (SoundKind k : values()) if (k.code == code) return k;
    return null;
  }

  /** The phone's rule detector alerts in this numbering. */
  public static SoundKind of(SoundAlertDetector.Alert a) {
    if (a == null) return null;
    switch (a) {
      case SMOKE_ALARM:
        return SMOKE_ALARM;
      case SIREN:
        return SIREN;
      case CAR_HORN:
        return CAR_HORN;
      case DOORBELL:
        return DOORBELL;
      default:
        return null;
    }
  }
}
