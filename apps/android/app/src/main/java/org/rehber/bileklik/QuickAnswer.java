package org.rehber.bileklik;

/**
 * Instant, on-device answers to the everyday questions a blind user asks most often.
 *
 * <p>The fastest answer is the one that never leaves the phone: time, date, battery, cached room
 * light status, last-read summary, profile/quiet state, and wear-fit status are known locally, so
 * they are answered in <50 ms with no camera, no network and no waiting cue. Every sentence puts
 * the asked-for fact first ("Saat 14:05.") so the user can stop listening as soon as they have it.
 */
public final class QuickAnswer {
  private static final String[] MONTHS = {
    "Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
    "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"
  };
  // ISO-8601: 1 = Monday.
  private static final String[] DAYS = {
    "Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"
  };

  // Resting single-cell Li-Po voltage (mV) -> remaining charge (%).
  private static final int[][] LIPO = {
    {4200, 100}, {4110, 90}, {4020, 80}, {3950, 70}, {3870, 60}, {3840, 50},
    {3800, 40}, {3770, 30}, {3730, 20}, {3690, 10}, {3610, 5}, {3300, 0}
  };

  public static String time(int hour, int minute) {
    int h = Math.floorMod(hour, 24);
    int m = Math.floorMod(minute, 60);
    return "Saat " + h + ":" + (m < 10 ? "0" : "") + m + ".";
  }

  /** {@code month} is 1..12, {@code isoDayOfWeek} is 1 (Monday) .. 7 (Sunday). */
  public static String date(int year, int month, int day, int isoDayOfWeek) {
    String monthName = MONTHS[Math.max(1, Math.min(12, month)) - 1];
    String dayName = DAYS[Math.max(1, Math.min(7, isoDayOfWeek)) - 1];
    return "Bugün " + day + " " + monthName + " " + year + ", " + dayName + ".";
  }

  /** Approximate charge of a resting single Li-Po cell, 0..100. */
  public static int lipoPercent(int millivolts) {
    if (millivolts >= LIPO[0][0]) return 100;
    for (int i = 1; i < LIPO.length; i++) {
      if (millivolts >= LIPO[i][0]) {
        int hiMv = LIPO[i - 1][0];
        int hiPct = LIPO[i - 1][1];
        int loMv = LIPO[i][0];
        int loPct = LIPO[i][1];
        return loPct + (millivolts - loMv) * (hiPct - loPct) / (hiMv - loMv);
      }
    }
    return 0;
  }

  /** Rounds to the nearest 5 so the spoken number does not jitter between questions. */
  static int spokenPercent(int percent) {
    int p = Math.max(0, Math.min(100, percent));
    return (p + 2) / 5 * 5;
  }

  /**
   * @param braceletMillivolts last battery telemetry, or {@code <= 0} when none was received
   * @param phonePercent phone battery 0..100, or negative when unknown
   */
  public static String battery(
      boolean braceletConnected,
      int braceletMillivolts,
      boolean braceletLow,
      boolean braceletCharging,
      int phonePercent) {
    StringBuilder sb = new StringBuilder();
    if (!braceletConnected || braceletMillivolts <= 0) {
      sb.append("Bileklik bağlı değil.");
    } else if (braceletCharging) {
      sb.append("Bileklik şarjda.");
    } else {
      int pct = spokenPercent(lipoPercent(braceletMillivolts));
      sb.append("Bileklik pili yaklaşık yüzde ").append(pct).append('.');
      if (braceletLow || pct <= 15) sb.append(" Pil düşük, şarj et.");
    }
    if (phonePercent >= 0) {
      sb.append(" Telefon pili yüzde ").append(Math.min(100, phonePercent)).append('.');
    }
    return sb.toString();
  }

  /** Everything at a glance, shortest fact first. */
  public static String status(String time, String date, String battery) {
    return time + " " + date + " " + battery;
  }

  /**
   * Zero-camera cached room light answer when a fresh sensor or camera reading exists (within
   * {@code maxAgeMs}), or {@code null} when a live measurement is needed.
   */
  public static String cachedRoomLight(LightSeeker.Level level, long ageMs, long maxAgeMs) {
    if (level == null || ageMs < 0 || ageMs > maxAgeMs) return null;
    switch (level) {
      case DARK:
        return "Ortam karanlık. Işık kapalı olabilir.";
      case DIM:
        return "Ortam loş. Okuma için ek ışık gerekebilir.";
      case BRIGHT:
        return "Ortam aydınlık. Işık açık.";
      case VERY_BRIGHT:
        return "Ortam çok aydınlık. Işık açık.";
      default:
        return null;
    }
  }

  /** Instant local summary of the last read text without opening the camera again. */
  public static String summarizeLastRead(String lastRawRead, UserProfile profile) {
    if (lastRawRead == null || lastRawRead.trim().isEmpty()) {
      return "Henüz okunmuş metin yok. Önce kamerayla oku.";
    }
    return SmartTextAnalyzer.summarize(lastRawRead, profile);
  }

  public static String quietModeState(boolean quietOn, UserProfile profile) {
    if (quietOn) {
      return profile == UserProfile.CHILD
          ? "Okul sessiz modu açıldı. Yalnız titreşim verilecek; acil alarmlar yine konuşur."
          : "Sessiz mod açıldı. Yalnız titreşimle bilgi verilecek; acil alarmlar sesli kalır.";
    }
    return "Sessiz mod kapatıldı. Sesli bildirimler yeniden açık.";
  }

  public static String wearFitStatus(int fitCode) {
    String desc = Protocol.describeExtendedEvent(Protocol.EVT_FIT_ADVICE, fitCode);
    return desc.isEmpty()
        ? "Takma durumu henüz bileklikten gelmedi. Takma rehberini dinleyebilirsin."
        : desc;
  }

  public static String help() {
    return help(UserProfile.STANDARD);
  }

  public static String help(UserProfile profile) {
    if (profile == UserProfile.CHILD) {
      return "Şunları sorabilirsin: Saat kaç. Bugün günlerden ne. Pil ne kadar. Bu ne renk. Işık"
          + " açık mı. Işığı bul. Yazıyı oku. Bu kaç lira. Son kullanma tarihi ne. Sessiz mod."
          + " Sessiz saat."
          + " Tekrar. Susturmak için Durdur de.";
    }
    return "Şunları sorabilirsin: Saat kaç. Bugün günlerden ne. Pil ne kadar. Neredeyim. Bu ne"
        + " renk. Işık açık mı. Işığı bul. Yazıyı oku. Bu kaç lira. Karekodu oku. Son kullanma"
        + " tarihi ne. Fiyatı ne kadar. Acil kişiler."
        + " Son okunanı özetle. Yavaş tekrar. Sessiz saat. Sessiz mod. Takma rehberi. Tekrar."
        + " Bilekliğimi bul. Bileklik kurulumu. Asistana sor. Asistan ayarları. Susturmak için"
        + " Durdur de.";
  }

  /** Spoken when a question is understood as speech but matches nothing we can answer. */
  public static String unknown(String spoken) {
    String s = spoken == null ? "" : spoken.trim();
    return (s.isEmpty() ? "Anlayamadım." : "Bunu anlayamadım: " + s + ".")
        + " Neler sorabileceğini duymak için Ne yapabilirsin de.";
  }

  private QuickAnswer() {}
}
