package org.rehber.bileklik;

import java.util.Arrays;

/**
 * The single owner of the emergency countdown in this process: at most one {@link
 * EmergencyPlan.Session} at a time, whoever starts it (the SOS button or a voice command on the
 * main screen, the wristband's SOS or confirmed fall while the app is on screen, in the background
 * or swiped away). {@link EmergencyCenter} executes what this decides; this class is pure Java and
 * unit-tested.
 *
 * <ul>
 *   <li>A second trigger during a countdown never starts another one: a stronger reason upgrades
 *       the running one (never later), anything else is ignored.
 *   <li>{@link #claimDispatch} hands the countdown out for sending exactly once, however many
 *       paths ask ("Şimdi gönder" in the dialog, on the alert screen, the deadline).
 *   <li>The duplicate/rate gate ({@link EmergencyPlan.Gate}) records an SMS batch provisionally
 *       while it is in flight and keeps it only when something went out.
 *   <li>{@link EventFilter} drops a repeat of the same wristband packet (same event id and the
 *       firmware's sequence byte), e.g. one delivered twice around a reconnect.
 * </ul>
 */
final class EmergencyFlow {
  /** What a trigger leads to. */
  enum Start {
    /** A countdown runs and this stronger reason took it over (the deadline never moves later). */
    UPGRADED,
    /** A countdown runs already for this or a stronger reason: nothing new starts. */
    ALREADY_RUNNING,
    /** The same or a weaker reason went out less than a minute ago. */
    DUPLICATE,
    /** Too many sends this hour: hand over to the user-driven share sheet. */
    RATE_LIMITED,
    /** A child/senior manual SOS: ask on screen first, then {@link #begin}. */
    CONFIRM,
    /** Start the countdown with {@link #begin}. */
    BEGIN
  }

  /** What the once-a-second tick should do. */
  enum Tick {
    /** No countdown runs (cancelled, sent, or never started): stop ticking. */
    IDLE,
    /** Still counting: refresh the countdown and tick again. */
    WAIT,
    /** The deadline passed: send now. */
    DUE
  }

  private final EmergencyPlan.Gate gate;
  private EmergencyPlan.Session session;
  private long smsToken = Long.MIN_VALUE;
  /** Counts the requests for help; {@link #first} is the one that began the countdown. */
  private int requests, first;

  EmergencyFlow(EmergencyPlan.Gate gate) {
    this.gate = gate == null ? new EmergencyPlan.Gate() : gate;
  }

  EmergencyPlan.Gate gate() {
    return gate;
  }

  /**
   * A trigger arrived. {@code canConfirm}: a visible screen can ask the child/senior confirmation
   * (the existing rule for a manual SOS); without one the countdown begins at once, because nobody
   * would answer a question that is not seen.
   */
  Start start(EmergencyPlan.Reason reason, UserProfile profile, long nowMs, boolean canConfirm) {
    if (isActive()) {
      requests++;
      return session.upgrade(reason, nowMs, EmergencyPlan.countdownSeconds(profile, reason))
          ? Start.UPGRADED
          : Start.ALREADY_RUNNING;
    }
    EmergencyPlan.Decision d = gate.check(reason, nowMs);
    if (d == EmergencyPlan.Decision.DUPLICATE) return Start.DUPLICATE;
    if (d == EmergencyPlan.Decision.RATE_LIMITED) return Start.RATE_LIMITED;
    if (canConfirm && EmergencyPlan.requiresConfirmation(profile, reason)) return Start.CONFIRM;
    return Start.BEGIN;
  }

  /**
   * Starts the countdown. False, and nothing changes, while another one runs: e.g. "Gönder" in a
   * confirmation dialog pressed after the wristband had already started one.
   */
  boolean begin(EmergencyPlan.Reason reason, int seconds, long nowMs) {
    if (isActive()) return false;
    session = new EmergencyPlan.Session(reason, nowMs, seconds);
    first = ++requests;
    return true;
  }

  /** The last request for help of the running countdown, 0 without one: an "iptal" from before it does not end it. */
  int request() {
    return isActive() ? requests : 0;
  }

  /** Begun by a sentence or the SOS button, and nobody has asked for help again since. */
  boolean askedOnce() {
    return isActive() && requests == first && session.reason() == EmergencyPlan.Reason.MANUAL_SOS;
  }

  boolean isActive() {
    return session != null && session.isActive();
  }

  /** The running (or last) countdown's reason; MANUAL_SOS when there never was one. */
  EmergencyPlan.Reason reason() {
    return session == null ? EmergencyPlan.Reason.MANUAL_SOS : session.reason();
  }

  int secondsLeft(long nowMs) {
    return isActive() ? session.secondsLeft(nowMs) : 0;
  }

  Tick tick(long nowMs) {
    if (!isActive()) return Tick.IDLE;
    return session.due(nowMs) ? Tick.DUE : Tick.WAIT;
  }

  /**
   * A stop word is heard, but the sentence may go on ("iptal etme"): the message waits for it.
   * Returns the time left to the message, Long.MAX_VALUE when no countdown runs.
   */
  long hold(long nowMs, long ms) {
    return isActive() ? session.hold(nowMs, ms) : Long.MAX_VALUE;
  }

  /** "Şimdi gönder": the deadline becomes now; the caller then calls {@link #claimDispatch}. */
  void sendNow(long nowMs) {
    if (isActive()) session.sendNow(nowMs);
  }

  /** Stops the running countdown; true when there was one to stop. */
  boolean cancel() {
    return session != null && session.cancel();
  }

  /**
   * Takes the running countdown for sending: its reason the first time, null afterwards (or when
   * it was cancelled), so the message goes out once however many paths ask.
   */
  EmergencyPlan.Reason claimDispatch() {
    if (!isActive()) return null;
    session.markDispatched();
    return session.reason();
  }

  /** An SMS batch is starting: recorded provisionally so a repeated trigger cannot double-send. */
  void smsStarted(EmergencyPlan.Reason reason, long nowMs) {
    smsToken = gate.begin(reason, nowMs);
  }

  /** The batch finished: the record stays only when at least one SMS part went out. */
  void smsSettled(boolean delivered) {
    if (smsToken == Long.MIN_VALUE) return;
    gate.settle(smsToken, delivered);
    smsToken = Long.MIN_VALUE;
  }

  /** The share sheet really opened (counted like a send). */
  void shareOpened(EmergencyPlan.Reason reason, long nowMs) {
    gate.recordSent(reason, nowMs);
  }

  // ---- Wristband events --------------------------------------------------------------------

  /** Events the emergency flow acts on: fall/SOS start it, FALL_CANCELLED/STOPPED may stop it. */
  static boolean isSafetyEvent(int eventId) {
    return startsEmergency(eventId)
        || eventId == Protocol.EVT_FALL_CANCELLED
        || eventId == Protocol.EVT_STOPPED;
  }

  static boolean startsEmergency(int eventId) {
    return eventId == Protocol.EVT_FALL_CONFIRMED || eventId == Protocol.EVT_SOS_TRIGGERED;
  }

  /** The reason for an event that {@link #startsEmergency}; null otherwise. */
  static EmergencyPlan.Reason reasonFor(int eventId) {
    if (eventId == Protocol.EVT_FALL_CONFIRMED) return EmergencyPlan.Reason.FALL_CONFIRMED;
    if (eventId == Protocol.EVT_SOS_TRIGGERED) return EmergencyPlan.Reason.BRACELET_SOS;
    return null;
  }

  /**
   * Drops a repeat of a packet already handled: the firmware numbers every event (byte 2,
   * {@code ++eventSeq}), so the same id with the same number within {@link #REPEAT_WINDOW_MS} is
   * the same press or fall delivered twice. The number wraps after 256 events (a status packet
   * every 5 s: about 20 minutes), far longer than the window.
   */
  static final class EventFilter {
    static final long REPEAT_WINDOW_MS = 30_000L;
    private final int[] lastSeq = new int[256];
    private final long[] lastAt = new long[256];

    EventFilter() {
      Arrays.fill(lastSeq, -1);
    }

    boolean accept(int eventId, int seq, long nowMs) {
      int id = eventId & 255, s = seq & 255;
      long age = nowMs - lastAt[id];
      boolean repeat = lastSeq[id] == s && age >= 0 && age < REPEAT_WINDOW_MS;
      lastSeq[id] = s;
      lastAt[id] = nowMs;
      return !repeat;
    }
  }
}
