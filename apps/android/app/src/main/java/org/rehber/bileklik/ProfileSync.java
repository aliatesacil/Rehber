package org.rehber.bileklik;

/**
 * When the wristband is told the user's profile, which also turns its fall detection on or off. One that it has not
 * acknowledged yet goes at once and again until it has; the one it has is only repeated once per connection, in case it
 * was reset. Older wristband software starts its fall detection anew with every profile, so a fall that is being
 * counted down would end without a word: nothing goes while a fall or SOS alarm may be running, and the repetition
 * waits as well, because after a lost connection the phone may not know of one.
 */
final class ProfileSync {
  /**
   * From the hit to the call for help on the wristband (firmware/health/FallDetector.h: settleMs 1.5 s, stillWindowMs
   * 10 s, prealarmMs 30 s), rounded up.
   */
  static final long FALL_MS = 45_000L;
  /** Without an acknowledgement; chosen, not measured. */
  static final long RETRY_MS = 5_000L;
  /** Per connection: older software would never come to the end of a fall otherwise. */
  static final int TRIES = 3;
  /** Nothing to send on this connection. */
  static final long NEVER = Long.MAX_VALUE;

  private long alarmUntil, repeatAt = NEVER, retryAt;
  private int tries, sequence = -1, opcode, acknowledged = -1;

  /** Also when a screen takes over a connection; one that breaks off again and again does not put it off for ever. */
  void connected(long now) {
    if (repeatAt == NEVER) repeatAt = now + FALL_MS;
    changed(now);
  }

  /** The user has chosen another one. */
  void changed(long now) {
    tries = 0;
    retryAt = now;
  }

  /** How long to wait before sending {@code wanted}; {@code known}: what this wristband acknowledged last, or -1. */
  long waitMs(int wanted, int known, long now, boolean calling) {
    long due = wanted == known ? repeatAt : tries < TRIES ? retryAt : NEVER;
    return due == NEVER ? NEVER : Math.max(calling ? 1_000L : 0L, Math.max(due, alarmUntil) - now);
  }

  void sent(long now) {
    tries++;
    retryAt = now + RETRY_MS;
    repeatAt = NEVER;
  }

  /** This command packet leaves the phone. */
  void written(byte[] command) {
    int op = command[1] & 255;
    if (op < Protocol.PROFILE_CHILD || op > Protocol.PROFILE_EXPERT) return;
    opcode = op;
    sequence = command[2] & 255;
  }

  /** Every event of the wristband. */
  void received(byte[] event, long now) {
    int id = event[1] & 255;
    if (id == Protocol.EVT_FALL_SUSPECTED || EmergencyFlow.startsEmergency(id)) alarmUntil = now + FALL_MS;
    if (id != Protocol.EVT_ACK || (event[2] & 255) != sequence) return;
    sequence = -1;
    if (event[6] == 0) acknowledged = opcode;
    else tries = TRIES; // this wristband does not know it; asked again at the next connection
  }

  /** Once: the profile that was acknowledged, or -1. */
  int acknowledged() {
    int op = acknowledged;
    acknowledged = -1;
    return op;
  }
}
