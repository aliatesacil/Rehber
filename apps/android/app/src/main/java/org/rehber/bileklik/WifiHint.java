package org.rehber.bileklik;

/**
 * "Use the network this phone is on" on the setup screen: the network name the phone reports and
 * what its band means for the bracelet. The ESP32 joins 2.4 GHz networks only; a phone on 5 or 6
 * GHz is the most likely "network not found" after a setup (docs/architecture/TELEFONSUZ_AJAN.md
 * section 3.4, SETUP_RESULT 18).
 */
final class WifiHint {
  enum Band { UNKNOWN, GHZ_2_4, GHZ_5, GHZ_6 }

  /** The SSID WifiInfo reports, without its quotes; null when the phone does not say it. */
  static String ssid(String raw) {
    if (raw == null) return null;
    String s = raw.trim();
    if (s.length() >= 2 && s.startsWith("\"") && s.endsWith("\"")) s = s.substring(1, s.length() - 1);
    // Android's placeholder when location permission or location services are off, or no Wi-Fi
    if (s.isEmpty() || s.equals("<unknown ssid>") || s.equals("0x")) return null;
    return s;
  }

  static Band band(int frequencyMhz) {
    if (frequencyMhz >= 2400 && frequencyMhz < 2500) return Band.GHZ_2_4;
    if (frequencyMhz >= 4900 && frequencyMhz < 5925) return Band.GHZ_5;
    if (frequencyMhz >= 5925 && frequencyMhz <= 7125) return Band.GHZ_6;
    return Band.UNKNOWN;
  }

  /** What to say after the name was filled in; never the password. */
  static String advice(String ssid, int frequencyMhz) {
    String done = "Ağ adı yazıldı: " + ssid + ". Şimdi bu ağın şifresini yaz.";
    switch (band(frequencyMhz)) {
      case GHZ_5:
      case GHZ_6:
        String ghz = band(frequencyMhz) == Band.GHZ_5 ? "5" : "6";
        return done
            + " Dikkat: telefon bu ağa "
            + ghz
            + " GHz'den bağlı. Bileklik yalnız 2,4 GHz'e bağlanır. Modem aynı adla 2,4 GHz de"
            + " yayınlıyorsa sorun yok; yayınlamıyorsa modemin 2,4 GHz ağının adını yaz.";
      default:
        return done;
    }
  }

  private WifiHint() {}
}
