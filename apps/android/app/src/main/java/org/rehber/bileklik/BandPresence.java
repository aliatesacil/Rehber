package org.rehber.bileklik;

import java.util.HashMap;
import java.util.Map;

/**
 * Whether the associated wristband is near, as the system reports it to {@link
 * BandPresenceService} (CompanionDeviceManager presence, API 31+), and the background reconnect
 * decision that follows from it. Pure Java; the per-process state is main-thread only.
 *
 * <ul>
 *   <li>No association, older Android or no report yet: the old rule — a dropped link is retried
 *       at most every 30 s ({@link BackgroundPolicy#shouldReconnect}).
 *   <li>The band appeared: connect at once, then retry every {@link #NEAR_RETRY_MS} while it stays
 *       near and the link is still down.
 *   <li>The band went away: only a slow attempt every {@link #AWAY_RETRY_MS} (5 min), in case an
 *       "appeared" report was missed (Bluetooth switched off and on, the presence service ended);
 *       no 30 s GATT timeouts in a loop.
 * </ul>
 *
 * <p>Presence speeds up the link in background mode, whichever side drives it: MainActivity's
 * pulse while it runs, otherwise {@link RehberLinkService} (also with the app swiped away; the
 * band's fall/SOS events are then handled by {@link EmergencyCenter}). A "near" report may even
 * start the service again ({@link HeadlessPolicy#startOnPresence}).
 */
final class BandPresence {
  enum State { UNKNOWN, NEAR, AWAY }

  interface Listener {
    void changed(String address, State state);
  }

  static final long NEAR_RETRY_MS = 10_000L;
  /** Slow safety retry while the band is reported away. */
  static final long AWAY_RETRY_MS = 5 * 60_000L;

  private static final Map<String, State> states = new HashMap<>();
  private static Listener listener;

  /** From the presence service: {@code appeared} true = near, false = away. */
  static void report(String address, boolean appeared) {
    String a = CompanionPairing.normalize(address);
    if (a == null) return;
    State now = appeared ? State.NEAR : State.AWAY;
    State old = states.put(a, now);
    Listener l = listener;
    if (old != now && l != null) l.changed(a, now);
  }

  static State state(String address) {
    String a = CompanionPairing.normalize(address);
    State s = a == null ? null : states.get(a);
    return s == null ? State.UNKNOWN : s;
  }

  static void forget(String address) {
    String a = CompanionPairing.normalize(address);
    if (a != null) states.remove(a);
  }

  static void setListener(Listener l) {
    listener = l;
  }

  /**
   * Clears the listener only if it is still {@code l}: a recreated MainActivity registers its own
   * before the old one is destroyed, and the old one must not remove it.
   */
  static void clearListener(Listener l) {
    if (listener == l) listener = null;
  }

  /** Tests: the registered listener. */
  static Listener listener() {
    return listener;
  }

  /** Presence applies when the system observes exactly the band the link uses. */
  static boolean observing(int sdk, String companionAddress, String bandAddress) {
    return sdk >= CompanionPairing.PRESENCE_MIN_SDK && CompanionPairing.sameBand(companionAddress, bandAddress);
  }

  /** The pulse's reconnect decision (every 2 s while REHBER runs in the background). */
  static boolean shouldReconnect(
      boolean inBackground,
      boolean linkReady,
      boolean connecting,
      boolean knownBand,
      boolean observing,
      State presence,
      long msSinceLastTry) {
    if (!observing || presence == null || presence == State.UNKNOWN)
      return BackgroundPolicy.shouldReconnect(inBackground, linkReady, connecting, knownBand, msSinceLastTry);
    if (!inBackground || linkReady || connecting || !knownBand) return false;
    if (presence == State.AWAY) return msSinceLastTry >= AWAY_RETRY_MS;
    return msSinceLastTry >= NEAR_RETRY_MS;
  }

  /**
   * Begin to wait for a wristband that keeps its Bluetooth off between walks ({@link
   * BleLink#awaitAddress}), instead of the attempts above. Also on screen, but only in background
   * mode: without the service the process, and the waiting with it, may end any moment. {@code
   * busy}: waiting already, connecting or scanning. The 30 s after it came last hold back a pairing
   * that is broken; nothing else does, for example Bluetooth switched off and on.
   */
  static boolean shouldWait(
      boolean backgroundMode, boolean linkReady, boolean busy, boolean bandAsksPosition, long msSinceItCame) {
    return backgroundMode
        && !linkReady
        && !busy
        && bandAsksPosition
        && msSinceItCame >= BackgroundPolicy.RECONNECT_EVERY_MS;
  }

  /** The band just appeared: connect now, without waiting for the next retry slot. */
  static boolean connectOnAppear(boolean inBackground, boolean linkReady, boolean connecting, boolean knownBand) {
    return inBackground && !linkReady && !connecting && knownBand;
  }

  /** Tests only. */
  static void resetForTest() {
    states.clear();
    listener = null;
  }

  private BandPresence() {}
}
