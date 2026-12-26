package org.rehber.bileklik;

/**
 * Did the wearer press STOP on the wrist, or does the wristband only answer the phone? Every
 * firmware that answers a stop of the phone with STOPPED (all for STOP_ALL, the prototype before 26
 * December 2026 also for STOP) publishes it before the ACK of that command. So only a STOPPED between
 * the write and its ACK can be an echo; after the ACK it is the button. Without an ACK {@link
 * EmergencyPlan#STOP_ECHO_WINDOW_MS} ends the doubt.
 */
final class StopEcho {
  private long writtenAt = Long.MIN_VALUE;
  private int sequence = -1;

  /** The phone writes this command packet now. */
  void written(byte[] command, long now) {
    int opcode = command[1] & 255;
    if (opcode != Protocol.STOP && opcode != Protocol.STOP_ALL) return;
    writtenAt = now;
    sequence = command[2] & 255;
  }

  /** The wristband sent this event packet. */
  void received(byte[] event) {
    if ((event[1] & 255) == Protocol.EVT_ACK && (event[2] & 255) == sequence) {
      writtenAt = Long.MIN_VALUE;
      sequence = -1;
    }
  }

  /** Milliseconds since the stop that is not acknowledged yet; Long.MAX_VALUE when there is none. */
  long msOpen(long now) {
    return writtenAt == Long.MIN_VALUE ? Long.MAX_VALUE : now - writtenAt;
  }
}
