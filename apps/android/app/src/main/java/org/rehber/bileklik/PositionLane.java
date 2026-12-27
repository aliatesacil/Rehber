package org.rehber.bileklik;

/**
 * The place of the phone's position on the link to the wristband: behind everything else. It never
 * stands among the commands (a full queue drops the oldest, a stop drops them all); at most one
 * waits, the newest, and it goes when neither a command, nor the result of a call for help, nor a
 * setup frame is left. What comes while it is on its way waits for that one write. {@link BleLink}
 * asks; main thread only.
 */
final class PositionLane {
  private byte[] waiting;
  private boolean writing;

  void offer(byte[] packet) {
    waiting = packet;
  }

  /** The wristband let go, or the link is gone. */
  void forget() {
    waiting = null;
  }

  /** Nothing else is left to write: the packet that goes now, or null. */
  byte[] next() {
    byte[] p = waiting;
    waiting = null;
    if (p != null) writing = true;
    return p;
  }

  /** The write has its answer, or never began. */
  void done() {
    writing = false;
  }

  boolean writing() {
    return writing;
  }

  /**
   * Heartbeats and waiting ticks are left out while something else is on its way or waits: that is
   * proof enough of the phone. A position is not: the wristband counts commands only and disarms 7 s
   * after the last one.
   */
  boolean leaveOut(boolean busy, boolean othersWait) {
    return (busy && !writing) || othersWait;
  }
}
