package org.rehber.bileklik;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Iterator;
import java.util.List;

/**
 * "Bileklik tanılama": a spoken and on-screen readout of the link (signal strength), the band's
 * battery and mode flags, what its firmware supports, the background mode, and the last events.
 * Pure Java; MainActivity fills a {@link Snapshot}.
 */
public final class Diagnostics {
  public static final int UNKNOWN_RSSI = Integer.MIN_VALUE;

  /** The last few wristband events, newest first; telemetry ({@code STATUS}) and ACKs are skipped. */
  public static final class EventLog {
    private final int capacity;
    private final ArrayDeque<long[]> items = new ArrayDeque<>();

    public EventLog(int capacity) {
      this.capacity = Math.max(1, capacity);
    }

    public void add(long atMs, int eventId, int result) {
      // Routine packets would push the ones that matter out.
      if (eventId == Protocol.EVT_STATUS || eventId == Protocol.EVT_ACK || eventId == Protocol.EVT_LOCATION_WANTED)
        return;
      items.addFirst(new long[] {atMs, eventId, result});
      while (items.size() > capacity) items.removeLast();
    }

    public int size() {
      return items.size();
    }

    /** "düşme şüphesi, 2 dakika önce" … newest first. */
    public List<String> describe(long nowMs) {
      List<String> out = new ArrayList<>(items.size());
      for (Iterator<long[]> it = items.iterator(); it.hasNext(); ) {
        long[] e = it.next();
        out.add(Protocol.eventName((int) e[1]) + ", " + ago(nowMs - e[0]));
      }
      return out;
    }
  }

  public static final class Snapshot {
    public boolean linkReady;
    public int rssiDbm = UNKNOWN_RSSI;
    /** Milliseconds since the last packet from the band; negative when none. */
    public long msSinceLastPacket = -1;
    public boolean seenTelemetry;
    public int batteryMv;
    public boolean charging, batteryLow, armed, standalone;
    public boolean supportsSetup;
    /** Null: the band does not report its firmware version over BLE (true for every build today). */
    public String firmwareVersion;
    public boolean backgroundMode, serviceRunning;
    public List<String> lastEvents = new ArrayList<>();
  }

  static String ago(long ms) {
    if (ms < 0) ms = 0;
    long s = ms / 1000;
    if (s < 60) return s <= 5 ? "az önce" : s + " saniye önce";
    long m = s / 60;
    if (m < 60) return m + " dakika önce";
    return (m / 60) + " saat önce";
  }

  /** Signal quality words for an RSSI in dBm. */
  static String rssiWords(int dbm) {
    if (dbm == UNKNOWN_RSSI) return "ölçülemedi";
    String q = dbm >= -60 ? "güçlü" : dbm >= -75 ? "orta" : dbm >= -88 ? "zayıf" : "çok zayıf";
    return q + ", eksi " + Math.abs(dbm) + " dBm";
  }

  /** Lines for the screen and, joined, for speech. */
  public static List<String> lines(Snapshot s) {
    List<String> out = new ArrayList<>();
    if (!s.linkReady) {
      out.add("Bileklik bağlı değil.");
    } else {
      out.add("Bileklik bağlı. Sinyal " + rssiWords(s.rssiDbm) + ".");
      if (s.msSinceLastPacket >= 0)
        out.add("Son haber " + ago(s.msSinceLastPacket) + ".");
    }
    if (s.seenTelemetry) {
      String battery =
          s.batteryMv > 0
              ? "Bileklik pili yüzde " + QuickAnswer.spokenPercent(QuickAnswer.lipoPercent(s.batteryMv))
                  + String.format(java.util.Locale.forLanguageTag("tr-TR"), ", %.2f volt", s.batteryMv / 1000.0)
              : "Bileklik pili bilinmiyor";
      out.add(battery + (s.charging ? ", şarjda." : s.batteryLow ? ", düşük." : "."));
      out.add(
          s.charging
              ? "Mod: USB bağlı, titreşim kapalı."
              : s.batteryLow
                  ? "Mod: pil düşük, titreşim kapalı."
                  : s.standalone
                      ? "Mod: bağımsız, bileklik kendi GPS'iyle çalışıyor."
                      : s.armed ? "Mod: titreşim hazır." : "Mod: etkin değil; iki düğmeyi birlikte tut.");
    } else if (s.linkReady) {
      out.add("Bileklikten henüz durum bilgisi gelmedi.");
    }
    if (s.linkReady) {
      out.add(
          s.firmwareVersion == null || s.firmwareVersion.trim().isEmpty()
              ? "Yazılım sürümü: bileklik bildirmiyor."
              : "Yazılım sürümü: " + s.firmwareVersion.trim() + ".");
      out.add(
          s.supportsSetup
              ? "Telefonla kurulum: destekleniyor."
              : "Telefonla kurulum: bu yazılımda yok.");
    }
    out.add(
        s.backgroundMode
            ? (s.serviceRunning
                ? "Arka planda çalış: açık ve çalışıyor."
                : "Arka planda çalış: açık ama şu an çalışmıyor; uygulamayı bir kez aç.")
            : "Arka planda çalış: kapalı.");
    if (s.lastEvents == null || s.lastEvents.isEmpty()) out.add("Son olay yok.");
    else out.add("Son olaylar: " + String.join("; ", s.lastEvents) + ".");
    return out;
  }

  public static String speech(Snapshot s) {
    return String.join(" ", lines(s));
  }

  private Diagnostics() {}
}
