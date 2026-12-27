package org.rehber.bileklik;

import java.util.HashMap;
import java.util.Map;

/**
 * Whether the wristband wants the phone's position right now, and which one goes to it
 * (docs/architecture/YOL_TARIFI.md §5). Each position goes at most once, about one a second: the
 * wristband takes every packet for a new observation, and silence for a weak position, so an old one
 * is never repeated to fill a gap. Nothing is kept after the wristband lets go. Pure Java; times are
 * elapsedRealtime milliseconds. {@link PhonePosition} reads the providers.
 */
final class PositionFeed {
  /** The wristband asks again every 20 s; without that the phone stops by itself. */
  static final long LEASE_MS = 60_000L;
  /** Receivers give one position a second, but not to the millisecond. */
  static final long MIN_GAP_MS = 800L;
  /** Someone walks 14 m in this time: older is no position to turn a corner by. */
  static final long MAX_AGE_MS = 10_000L;
  /** A position becomes this much less certain every second: a brisk walk. */
  private static final double WALK_MPS = 2;
  /** Slower, or less certain than this, a bearing is noise. */
  private static final double MIN_BEARING_SPEED_MPS = 0.5, MAX_BEARING_ERROR_DEG = 45;

  /** One position as a provider gave it; NaN for what it does not know. */
  static final class Fix {
    final String provider;
    final double lat, lon, accuracyM, speedMps, bearingDeg, bearingErrorDeg;
    /** Made up by another app (a mock provider). */
    final boolean mock;
    final long atMs;

    Fix(
        String provider,
        double lat,
        double lon,
        double accuracyM,
        double speedMps,
        double bearingDeg,
        double bearingErrorDeg,
        boolean mock,
        long atMs) {
      this.provider = provider;
      this.lat = lat;
      this.lon = lon;
      this.accuracyM = accuracyM;
      this.speedMps = speedMps;
      this.bearingDeg = bearingDeg;
      this.bearingErrorDeg = bearingErrorDeg;
      this.mock = mock;
      this.atMs = atMs;
    }

    private byte[] packet(long nowMs) {
      boolean walks = speedMps >= MIN_BEARING_SPEED_MPS && !(bearingErrorDeg > MAX_BEARING_ERROR_DEG);
      return Protocol.position(lat, lon, accuracyM, speedMps, walks ? bearingDeg : Double.NaN, nowMs - atMs);
    }

    /** Metres it may be off by now. */
    private double doubt(long nowMs) {
      return accuracyM + WALK_MPS * Math.max(0, nowMs - atMs) / 1000;
    }
  }

  private boolean wanted;
  private long wantedMs;
  /** The newest of each provider. */
  private final Map<String, Fix> newest = new HashMap<>();
  private Fix sent;
  private long sentMs;

  /** Event {@link Protocol#EVT_LOCATION_WANTED}. */
  void wanted(boolean want, long nowMs) {
    if (!want || !active(nowMs)) stop();
    wanted = want;
    wantedMs = nowMs;
  }

  /** The wristband let go, the link is gone or the lease has run out: forget everything. */
  void stop() {
    wanted = false;
    newest.clear();
    sent = null;
  }

  boolean active(long nowMs) {
    return wanted && nowMs - wantedMs < LEASE_MS;
  }

  void add(Fix f, long nowMs) {
    if (f == null || f.mock || !active(nowMs) || f.packet(nowMs) == null) return;
    Fix old = newest.get(f.provider);
    if (old == null || f.atMs > old.atMs) newest.put(f.provider, f);
  }

  /** The packet to write now, or null. */
  byte[] due(long nowMs) {
    if (!active(nowMs) || (sent != null && nowMs - sentMs < MIN_GAP_MS)) return null;
    Fix best = null;
    for (Fix f : newest.values())
      if (nowMs - f.atMs <= MAX_AGE_MS && (best == null || f.doubt(nowMs) < best.doubt(nowMs))) best = f;
    // Not the same again, and never back to an older one.
    if (best == null || (sent != null && best.atMs <= sent.atMs)) return null;
    sent = best;
    sentMs = nowMs;
    return best.packet(nowMs);
  }
}
