package org.rehber.bileklik;

/**
 * What the wristband hears about its own call for help (SOS or confirmed fall): {@link Protocol#SOS_SENT} when the
 * system has reported that the message went out to somebody, {@link Protocol#SOS_FAILED} when it is certain that it
 * went to nobody, and nothing while neither is known. One result per call; the same call again gets the same result
 * and no second message. A call that is cancelled before its message goes ends with one STOP_ALL instead, whoever
 * cancelled it: also with the wristband's own key, because its last word was that the phone has the call.
 *
 * <p>{@link EmergencyCenter} says what has happened and {@link BleLink} asks what to write. The result waits here, not
 * among the commands of the link: those are dropped when newer ones or a stop come, and when the link breaks.
 * Main thread only.
 */
final class WristCall {
  /** A result is still news for this long: for a message that is slow to go, and for a link that comes back. */
  static final long NEWS_MS = 5 * 60_000L;
  /** So long after the call no STOP_ALL for it is written. */
  static final long CANCEL_MS = 45_000L;
  /** The wristband may be waiting for its result: STOP_ALL would tell it that the call was cancelled. */
  static final long WAIT_MS = 60_000L;
  /** A refused write ends the link: a wristband that cannot take a result must not lose its link again and again. */
  static final int MAX_WRITES = 3;

  /** It has called at {@link #calledMs}, and the countdown runs. */
  private boolean calling;
  private long calledMs;
  /** Its message is under way since {@link #sinceMs}. */
  private boolean waiting;
  private long sinceMs;
  /** The result of the last message, whoever asked for it, and of the wristband's last call; 0 while unknown. */
  private int message, told;
  /** The last call was cancelled and its STOP_ALL is not yet written. It does not wait for the result of another one. */
  private boolean stop;
  /** The result to be written until {@link #owedUntilMs}, 0 when there is none. */
  private int owed;
  /** It stands for the STOP_ALL of a cancelled call, see {@link #linkBack}. */
  private boolean calledOff;
  private long owedUntilMs;
  private int writes, number, writing;

  // ---- EmergencyCenter ---------------------------------------------------------------------

  /** The wristband calls: it began the countdown or joined the one that runs. */
  void called(long nowMs) {
    calling = true;
    calledMs = nowMs;
    told = 0;
    newAlarm();
  }

  /** The wristband counts down again: the end of the cancelled call before would be taken for the end of this one. */
  void newAlarm() {
    stop = false;
    if (calledOff) owed = 0;
  }

  /** The countdown was cancelled. */
  void cancelled() {
    if (calling) stop = true;
    calling = false;
  }

  /** The countdown is over and its message goes out. */
  void handedOut(long nowMs) {
    waiting = calling;
    calling = false;
    sinceMs = nowMs;
    message = 0;
  }

  /** {@code sent}: the system has reported that somebody's message went out; otherwise it is certain that none did. */
  void settled(boolean sent, long nowMs) {
    message = sent ? Protocol.SOS_SENT : Protocol.SOS_FAILED;
    if (!waiting) return;
    waiting = false;
    if (nowMs - sinceMs <= NEWS_MS) tell(message, nowMs);
  }

  /** The same packet once more. */
  void repeated(long nowMs) {
    if (!calling && !waiting && told != 0) tell(told, nowMs);
  }

  /** A new call within the minute after a message: no second message, it gets the result of that one. */
  void merged(boolean underWay, long nowMs) {
    if (message != 0) {
      tell(message, nowMs);
    } else if (underWay) {
      waiting = true;
      sinceMs = nowMs;
    }
  }

  /** The wristband has called and may still wait for the end of it. */
  boolean waits(long nowMs) {
    return calling || (waiting && nowMs - sinceMs < WAIT_MS);
  }

  private void tell(int result, long nowMs) {
    told = result;
    owe(result, nowMs + NEWS_MS, false);
  }

  private void owe(int opcode, long untilMs, boolean ofCancelled) {
    owed = opcode;
    calledOff = ofCancelled;
    owedUntilMs = untilMs;
    writes = 0;
    number++;
  }

  // ---- BleLink -----------------------------------------------------------------------------

  /**
   * A link begins. While there was none a fall may have begun on the wristband, unknown here, and a STOP_ALL from before
   * would end it. SOS_FAILED ends nothing and is as true. The result of the message before it, still to come, goes instead.
   */
  void linkBack(long nowMs) {
    if (!stop) return;
    stop = false;
    boolean result = waiting || (owed != 0 && nowMs <= owedUntilMs);
    if (!result) owe(Protocol.SOS_FAILED, calledMs + NEWS_MS, true);
  }

  /** The opcode to write now, 0 when there is none. It is asked again until {@link #written}. */
  int next(long nowMs) {
    if (owed != 0 && (nowMs > owedUntilMs || writes >= MAX_WRITES)) owed = 0;
    if (owed != 0) {
      writes++;
      writing = number;
      return owed;
    }
    if (nowMs - calledMs > CANCEL_MS) stop = false;
    return stop ? Protocol.STOP_ALL : 0;
  }

  /** The wristband has taken this command, from {@link #next} or, a STOP_ALL, from "Durdur" as well. */
  void written(int opcode) {
    if (opcode == Protocol.STOP_ALL) stop = false;
    else if (opcode == owed && writing == number) owed = 0;
  }
}
