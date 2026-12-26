package org.rehber.bileklik;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.function.BooleanSupplier;
import org.rehber.bileklik.VoiceCommandParser.Command;

/**
 * One press of "Konuş": when may the words heard so far act? The whole sentence decides, so the end
 * of "Saat kaç? Göğsüm çok ağrıyor" is heard, and "dur" that goes on as "durak nerede" stops
 * nothing. A stop word only silences the phone at once. When the recogniser breaks off or hangs,
 * what it had heard by then counts, and a call for help counts even when it comes too late or the
 * recogniser changed its mind about it. Both voice screens use this from the main thread; only
 * {@link #open} is asked from other threads too.
 */
final class VoiceTurn {
  /** What was said and what it means; the command may be UNKNOWN. */
  static final class Act {
    final Command command;
    final String said;
    /** Someone needs help: before everything else, also while a phone number is being said. */
    final boolean call;
    /** The sentence itself when {@link #said} is only what stood there before: for after a no, or null. */
    final Act then;
    /** Heard after the first words had begun the countdown: the question takes its place. */
    final boolean takesBack;

    private Act(Command command, String said, boolean call, Act then) {
      this(command, said, call, then, false);
    }

    private Act(Command command, String said, boolean call, Act then, boolean takesBack) {
      this.command = command;
      this.said = said;
      this.call = call;
      this.then = then;
      this.takesBack = takesBack;
    }

    /** What another screen decided: the command is not looked for in the words a second time. */
    static Act carried(String command, String said, String then) {
      Act next = then == null ? null : new Act(VoiceCommandParser.parse(then), then, false, null);
      Command c;
      try {
        c = Command.valueOf(command);
      } catch (IllegalArgumentException | NullPointerException e) {
        c = VoiceCommandParser.parse(said);
      }
      return new Act(c, said, calls(c), next);
    }

    private static boolean calls(Command c) {
      return c == Command.SOS_CAREGIVER || c == Command.CONFIRM_SOS || c == Command.DIAL_EMERGENCY;
    }

    /** "Dur, düştüm": what was running ends as well. */
    boolean stopToo() {
      return call && (VoiceCommandParser.saysStop(said) || (then != null && then.command == Command.STOP));
    }
  }

  enum Next {
    LISTEN,
    /** Ask the recogniser for its result ({@code stopListening}); it does not end by itself. */
    FINISH,
    /** The wait is over: {@link #giveUp}. */
    GIVE_UP
  }

  // Limits for a recogniser that does not end by itself; chosen, not measured on phones.
  /** Nothing was heard since the recogniser began to listen. */
  static final long NOTHING_MS = 10_000L;
  /** No new word since the last one. */
  static final long WORDS_MS = 2_500L;
  /** From the end of the speech to the result, when the words are known already. */
  static final long ANSWER_MS = 2_000L;
  /** The same when something was said but no word of it is known yet: some recognisers show none. */
  static final long NO_WORDS_MS = 8_000L;
  /** After a client error the recogniser must begin to listen within this. */
  static final long READY_MS = 3_000L;
  /** From the first word to the decision, also when a television goes on talking. */
  static final long SENTENCE_MS = 12_000L;
  /** The same for a phone number, which is said with pauses. */
  static final long NUMBER_MS = 22_000L;
  /** From the first stop word to the decision. */
  static final long STOP_MS = WORDS_MS + ANSWER_MS;
  /** A message that waits for the decision goes out this much later. */
  private static final long SPARE_MS = 500L;
  static final long DECIDED_MS = STOP_MS + SPARE_MS;

  /** A countdown runs or its question is open: "iptal" may become "iptal etme". */
  private final BooleanSupplier calling;

  private volatile boolean open;
  private boolean number, ready, spoke, ending, broken, stopping, late, cut;
  /** The call that was acted on before the result came, or null. */
  private Command called;
  private long deadline;
  /** Decided by then whatever the recogniser does: the turn, and a stop word that stands there. */
  private long by, stopBy;
  private String heard;
  private Act held;
  /** What the recogniser wrote before it changed its mind. */
  private final List<String> dropped = new ArrayList<>();

  VoiceTurn(BooleanSupplier calling) {
    this.calling = calling;
  }

  /** {@code number}: a phone number is being said, with pauses; its words are no commands. */
  void start(long now, boolean number) {
    this.number = number;
    ready = spoke = ending = broken = stopping = late = cut = false;
    called = null;
    heard = null;
    held = null;
    dropped.clear();
    stopBy = Long.MAX_VALUE;
    waitForWords(now);
    open = true;
  }

  private void waitForWords(long now) {
    by = now + NOTHING_MS + NO_WORDS_MS;
    deadline = until(now, NOTHING_MS);
  }

  /** While listening the answer still has to fit in. */
  private long until(long now, long ms) {
    long last = stopping ? Math.min(by, stopBy) : by;
    return Math.min(now + ms, ending ? last : last - ANSWER_MS);
  }

  /** The recogniser listens from now on. */
  void ready(long now) {
    if (!open || ending) return;
    if (!ready && heard == null) waitForWords(now);
    ready = true;
    broken = false;
  }

  /**
   * ERROR_CLIENT. It may still belong to the cancel() before this turn, so before the recogniser
   * listens it only shortens the wait; afterwards it is this turn's: true, and {@link #failed} is next.
   */
  boolean clientError(long now) {
    if (!open) return false;
    if (ready || spoke) return true;
    broken = true;
    deadline = Math.min(deadline, now + READY_MS);
    return false;
  }

  void speechBegan() {
    spoke = true;
  }

  /** True when a stop word begins to stand there: silence the phone now and go on listening. */
  boolean partial(String said, long now) {
    boolean first = heard == null;
    if (!open || !hear(said)) return false;
    spoke = true;
    if (first) by = now + (number ? NUMBER_MS : SENTENCE_MS);
    Command c = VoiceCommandParser.parsePartial(said);
    boolean before = stopping;
    stopping = c == Command.STOP && !number;
    if (stopping && stopBy == Long.MAX_VALUE) stopBy = now + STOP_MS;
    deadline = until(now, ending ? ANSWER_MS : WORDS_MS);
    if (c != Command.STOP && c != Command.UNKNOWN) held = new Act(c, said, false, null);
    return stopping && !before;
  }

  /**
   * The words so far are a stop word: a message waits for the sentence, if it still can
   * (EmergencyCenter.holdFor). If it cannot it goes: half a sentence that may become "iptal etme" cancels nothing.
   */
  boolean stopping() {
    return open && stopping;
  }

  /** The recogniser heard the end of the speech and owes a result. */
  void endOfSpeech(long now) {
    spoke = true;
    end(now);
  }

  /** The user pressed "Konuş" again: that was all. Pressing once more does not begin the wait anew. */
  void finish(long now) {
    if (!ending) endOfSpeech(now);
  }

  private void end(long now) {
    ending = true;
    deadline = until(now, spoke && heard == null ? NO_WORDS_MS : ANSWER_MS);
  }

  /** The final sentence. Null when nothing was said at all. */
  Act result(String said) {
    if (!open) return null;
    open = false;
    hear(said);
    return heard == null ? null : decide();
  }

  /** No result will come (an error, or the screen goes away): what was heard, or null. */
  Act failed() {
    if (!open) return null;
    open = false;
    if (heard == null) return null;
    Act act = decide();
    // Not a held stop word: "iptal" that went on as "iptal etme" stops nothing.
    return act.command == Command.UNKNOWN && held != null ? held : act;
  }

  /** {@link #failed} for a recogniser that is perhaps only slow: do not cancel it, see {@link #late}. */
  Act giveUp() {
    if (!open) return null;
    Act act = failed();
    late = true;
    called = act != null && act.call ? act.command : null;
    return act;
  }

  /**
   * The phone is about to say something urgent: the recogniser has to finish. Until then it may have heard a call for
   * help of which no word was shown yet, so its result still comes to {@link #late}; nothing else in it counts, the
   * phone's own words in it are taken out, and a call in words that are much like them is asked about ({@link Ears}).
   */
  Act cut() {
    if (!open) return null;
    Act act = giveUp();
    cut = true;
    return act;
  }

  boolean mayComeLate() {
    return late;
  }

  /** The recogniser was asked for its result; otherwise it may still be recording. */
  boolean ending() {
    return ending;
  }

  /**
   * A result after {@link #giveUp}. The user has been answered by now, so only a call for help, a
   * stop, or an answer while someone is being called still counts; else null. A countdown that began with the
   * first words goes on, unless the whole sentence clearly says that all is well ("düştüm sandım ama iyiyim"): that is
   * asked about, where it can be answered.
   */
  Act late(String said) {
    if (!late) return null;
    late = false;
    if (!hear(cut ? Ears.withoutOwnWords(said) : said)) return null; // nothing new: acted on already
    Act act = decide();
    if (cut) {
      String rest = Ears.withoutWordsLikeOwn(act.said);
      Act alone = act(rest);
      boolean refused = EmergencyWords.refuses(Ears.notSpoken(act.said, rest));
      if (alone.command == Command.SOS_CAREGIVER && !refused) act = alone; // the "durdur" behind it is the phone's
      else if (act.call && (refused || act.command != alone.command))
        act = new Act(Command.CONFIRM_SOS, act.said, true, act.then); // may be the phone's own voice: asked about
    }
    if (act.call) {
      if (called == null || (called != Command.SOS_CAREGIVER && act.command == Command.SOS_CAREGIVER)) return act;
      return called == Command.SOS_CAREGIVER && act.command == Command.CONFIRM_SOS && !cut && EmergencyWords.clearlyFine(heard)
          ? new Act(act.command, act.said, true, act.then, true)
          : null;
    }
    if (number || cut) return null;
    return act.command == Command.STOP || (act.command == Command.UNKNOWN && calling.getAsBoolean()) ? act : null;
  }

  /** Cancelled: whatever still comes from the recogniser is not for this turn. */
  void close() {
    open = late = false;
  }

  /** Someone is speaking to the phone: nothing else may talk, end the screen or act meanwhile. */
  boolean open() {
    return open;
  }

  Next next(long now) {
    if (!open || now < deadline) return Next.LISTEN;
    if (ending || broken) return Next.GIVE_UP;
    end(now);
    return Next.FINISH;
  }

  long waitMs(long now) {
    return Math.max(0L, deadline - now);
  }

  /** False when this is nothing new. */
  private boolean hear(String said) {
    if (said == null || said.trim().isEmpty() || said.equals(heard)) return false;
    if (heard != null && !within(heard, said) && !dropped.contains(heard)) dropped.add(heard);
    heard = said;
    return true;
  }

  private Act decide() {
    Act act = act(heard);
    boolean calledOff =
        EmergencyWords.of(heard) == EmergencyWords.Kind.REFUSE
            || (calling.getAsBoolean()
                && (act.command == Command.STOP || EmergencyWords.calledBack(heard)));
    // The recogniser may be right the first time or the second: a call for help that is gone from
    // the sentence starts nothing by itself, it is asked about; after a no the sentence counts.
    if (!act.call && !calledOff)
      for (String s : dropped)
        if (!within(s, heard) && act(s).call) {
          boolean something = number || act.command != Command.UNKNOWN;
          return new Act(Command.CONFIRM_SOS, s, true, something ? act : null);
        }
    return act;
  }

  private Act act(String said) {
    Command c = VoiceCommandParser.parse(said);
    boolean call = Act.calls(c);
    // "0532 112 33 44" is a number, "112'yi ara" is none.
    if (number && c == Command.DIAL_EMERGENCY)
      call = EmergencyWords.asksFor112(said) || !said.matches(".*\\d.*");
    return new Act(c, said, call, null);
  }

  /** "Yardım" on its way to "yardım menüsü" was not dropped, it grew. */
  private static boolean within(String before, String now) {
    return plain(now).contains(plain(before));
  }

  private static String plain(String s) {
    return s.toLowerCase(new Locale("tr", "TR")).replaceAll("[^\\p{L}\\p{N}]+", " ").trim();
  }
}
