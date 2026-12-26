package org.rehber.bileklik;

/**
 * Speaks the wristband's low battery once per episode. An episode starts with event
 * {@link Protocol#EVT_LOW_BATTERY} or the "battery low" flag (bit 1) in any telemetry event; it
 * ends when the band is charging (bit 0, USB) or {@link #CLEAR_EVENTS} events in a row arrive
 * without the flag (the PoC clears it at 3.6 V, so a flickering flag does not repeat the warning).
 */
public final class BatteryWarning {
  static final int CLEAR_EVENTS = 3;
  private boolean episode;
  private int clearRun;

  /**
   * Feeds one telemetry event; returns the warning to speak now, or null. {@code millivolts} is
   * the event's battery field (0 when unknown).
   */
  public String onEvent(int eventId, boolean lowFlag, boolean charging, int millivolts) {
    if (charging) {
      episode = false;
      clearRun = 0;
      return null;
    }
    boolean low = lowFlag || eventId == Protocol.EVT_LOW_BATTERY;
    if (!low) {
      if (episode && ++clearRun >= CLEAR_EVENTS) {
        episode = false;
        clearRun = 0;
      }
      return null;
    }
    clearRun = 0;
    if (episode) return null;
    episode = true;
    return speech(millivolts);
  }

  public boolean inEpisode() {
    return episode;
  }

  static String speech(int millivolts) {
    String base = Protocol.describeExtendedEvent(Protocol.EVT_LOW_BATTERY, 0);
    if (millivolts <= 0) return base;
    int pct = QuickAnswer.lipoPercent(millivolts);
    return "Bileklik pili azaldı, yüzde " + QuickAnswer.spokenPercent(pct) + "."
        + base.substring(base.indexOf('.') + 1);
  }
}
