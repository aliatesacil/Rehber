package org.rehber.bileklik;

import java.time.LocalDate;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collection;
import java.util.Collections;
import java.util.EnumMap;
import java.util.EnumSet;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import org.rehber.bileklik.SmartTextAnalyzer.Analysis;
import org.rehber.bileklik.SmartTextAnalyzer.Field;
import org.rehber.bileklik.SmartTextAnalyzer.QuestionIntent;

/**
 * Decides when the live camera may speak: text without critical values at once, an expiry date,
 * dose, price, phone or door number only after two consecutive frames gave the same value.
 *
 * <p>One frame used to be enough (any text of 18 letters locked immediately, and two texts counted
 * as equal when their first 12 letters were), so a single misread digit of a medicine's expiry date
 * or dose was spoken. Values are compared in canonical form ("08.2027" = "08/2027"), never as text,
 * and a value that touches the edge of the frame does not count: "08.2027" cut after "08.20" reads
 * the same in every frame.
 *
 * <p>A dose has two parts: when only the strength is read the same, it is said, with the remark that
 * how to take it could not be confirmed. The other lines of a medicine label are compared one by one:
 * a line that two frames did not read the same is left out, and the listener is told that there is
 * more. Numbers that were read twice but do not say which one is
 * meant (two prices without "toplam") are read out as printed and are nobody's answer.
 *
 * <p>The wait always ends: a value that keeps changing is reported as "Emin olamadım" and is not
 * spoken; a label without the asked value gets the usual "bulunamadı". Pure Java, one thread.
 */
final class CriticalValueLock {
  /** Same value twice, but at least this far apart: two frames 33 ms apart are one picture. */
  static final long MIN_GAP_MS = 90;
  /** Asked value seen once: "göründü, doğruluyorum, sabit tut" when the second frame takes long. */
  static final long CONFIRM_HINT_MS = 2500;
  /** Text in view without the asked value: "kutuyu yavaşça çevir". */
  static final long TURN_HINT_MS = 4000;
  /** The asked value was seen but two frames never agreed. */
  static final long UNSURE_MS = 7000;
  /** The asked value was never seen on the text in view. */
  static final long NOT_FOUND_MS = 12000;
  /** Whole-text reads do not wait that long for one number; they leave it out. */
  static final long FULL_READ_MS = 3000;
  /** After a tap ("read now") every budget ends here. */
  static final long TAP_MS = 2000;
  /** How long "hold back, the user is re-aiming" from one frame stands without a newer frame. */
  private static final long HOLD_STALE_MS = 600;

  enum Action {
    /** Keep looking. */
    WAIT,
    /** Speak {@link Decision#text}; unconfirmed values are already taken out. */
    READ,
    /** The asked value was seen but not confirmed. */
    UNSURE,
    /** Text was read but the asked value is not on it. */
    NOT_FOUND
  }

  enum Hint {
    NONE,
    CONFIRMING,
    TURN
  }

  static final class Decision {
    final Action action;
    /** Something to say while waiting. */
    final Hint hint;
    /** Text to show and keep; holds no unconfirmed value. Null while waiting. */
    final String text;
    final Analysis analysis;
    /** Fields that must not be answered from this text later. */
    final Set<Field> unconfirmed;
    /** One of them was left out for where it stands in a photograph ({@link #ofTwoReadings}). */
    boolean unsurePlace;

    private Decision(Action action, Hint hint, String text, Analysis analysis, Set<Field> unconfirmed) {
      this.action = action;
      this.hint = hint;
      this.text = text;
      this.analysis = analysis;
      this.unconfirmed = unconfirmed;
    }

    boolean done() {
      return action != Action.WAIT;
    }
  }

  private static final class Seen {
    final String text;
    final long at;

    Seen(String text, long at) {
      this.text = text;
      this.at = at;
    }
  }

  private static Decision waitWith(Hint hint) {
    return new Decision(Action.WAIT, hint, null, null, Collections.emptySet());
  }

  private QuestionIntent intent;
  /** The asked field, or null when the whole text is read. */
  private Field asked;
  /** Value of the newest frame per field and when that run of equal values began. */
  private final Map<Field, String> value = new EnumMap<>(Field.class);
  private final Map<Field, Long> since = new EnumMap<>(Field.class);
  private final Set<Field> confirmed = EnumSet.noneOf(Field.class);
  /** Every allergen word seen in this look: one missed in the last frame is still a warning. */
  private final Set<String> allergens = new LinkedHashSet<>();
  private String lastText, previousPlain;
  private Analysis lastAnalysis;
  /** The last frames that are less than {@link #MIN_GAP_MS} old. */
  private final ArrayDeque<Seen> frames = new ArrayDeque<>();
  /** The newest older one, for the lines of a medicine label; empty without one. */
  private String otherText;
  private Collection<String> newestCut;
  private long firstTextAt, firstSeenAt, tapAt, heldAt;
  private boolean confirmHinted, turnHinted;

  CriticalValueLock(QuestionIntent intent) {
    restart(intent);
  }

  /** A new question or a new look: nothing carries over. */
  void restart(QuestionIntent newIntent) {
    intent = newIntent == null ? QuestionIntent.FULL : newIntent;
    asked = Field.of(intent);
    forgetRuns();
    allergens.clear();
    lastText = "";
    lastAnalysis = null;
    firstTextAt = firstSeenAt = tapAt = heldAt = -1;
    confirmHinted = turnHinted = false;
  }

  private void forgetRuns() {
    value.clear();
    since.clear();
    frames.clear();
    otherText = "";
    newestCut = null;
    confirmed.clear();
    previousPlain = "";
  }

  /** The asked value is in view and waits for its second frame. */
  boolean confirming() {
    return asked != null && firstSeenAt >= 0;
  }

  /** The user tapped: read as soon as possible, but a critical value still needs two frames. */
  void onTap(long nowMs) {
    tapAt = nowMs;
  }

  /**
   * One OCR result. {@code cutWords} are the recognised words that touch the edge of the frame
   * ({@link FramingCoach#edgeWords}); {@code hold} keeps the answer back while the user is being
   * told to re-aim (a tap overrides it), but the frames still count.
   */
  Decision onFrame(String text, LocalDate today, Collection<String> cutWords, boolean hold, long nowMs) {
    String raw = text == null ? "" : text.trim();
    heldAt = hold && tapAt < 0 ? nowMs : -1;
    if (raw.length() < 2) {
      forgetRuns(); // nothing readable in between: the next value starts a new run
      return onTick(nowMs);
    }
    if (firstTextAt < 0) firstTextAt = nowMs;
    Analysis a = SmartTextAnalyzer.analyze(raw, today);
    if (a.allergens != null) allergens.addAll(Arrays.asList(a.allergens.split(", ")));
    for (Seen old; (old = frames.peek()) != null && nowMs - old.at >= MIN_GAP_MS; frames.poll())
      otherText = old.text;
    frames.add(new Seen(raw, nowMs));
    lastText = raw;
    lastAnalysis = a;
    newestCut = cutWords;
    confirmed.clear();
    boolean anyValue = false, allConfirmed = true;
    for (Field f : Field.values()) {
      String now = cut(a, f, cutWords) ? null : a.readAs(f);
      if (now == null) {
        value.remove(f);
        since.remove(f);
      } else if (!now.equals(value.get(f))) {
        value.put(f, now);
        since.put(f, nowMs);
      } else if (nowMs - since.get(f) >= MIN_GAP_MS) {
        confirmed.add(f);
      }
      if (!present(a, f)) continue;
      anyValue = true;
      // A warning list is not held back on a whole-text read: one word too many does no harm.
      boolean counts =
          asked == null
              ? f != Field.ALLERGENS
              : f == asked || (asked == Field.DOSAGE && (f == Field.USAGE || f == Field.REST));
      if (!counts) continue;
      boolean beside = asked != null && f == Field.REST; // it is no answer, so it starts no clock
      if (firstSeenAt < 0 && !beside) firstSeenAt = nowMs;
      allConfirmed &= asked == null || beside ? confirmed.contains(f) : told(f);
    }
    boolean ready;
    if (asked != null) ready = told(asked) && allConfirmed;
    else if (anyValue) ready = allConfirmed;
    else {
      // No number to get wrong: crisp multi-word text is read from its first clean frame.
      ready = tapAt >= 0 || fastClear(raw) || sameText(previousPlain, raw);
      previousPlain = raw;
    }
    if (asked == null && ready && withheldLines(raw, refusedLines()).contains(LabelValues.WITHHELD_LINE)) {
      ready = false; // a line about a medicine that is new in this frame
      if (firstSeenAt < 0) firstSeenAt = nowMs;
    }
    return ready && heldAt < 0 ? finish(Action.READ) : onTick(nowMs);
  }

  /** The same value twice, and it is the field's: the numbers of an undecided one are no answer. */
  private boolean told(Field f) {
    return confirmed.contains(f) && !lastAnalysis.uncertain.contains(f);
  }

  /** Call a few times a second: ends the wait when no frame does (text lost, lens covered). */
  Decision onTick(long nowMs) {
    if (firstTextAt < 0 || (heldAt >= 0 && nowMs - heldAt < HOLD_STALE_MS)) return waitWith(Hint.NONE);
    if (firstSeenAt >= 0) {
      // The strength is there: how to take it gets the time that a whole-text read gives a number.
      long budget = asked == null || told(asked) ? FULL_READ_MS : UNSURE_MS;
      if (nowMs >= deadline(firstSeenAt, budget)) {
        // Allergens are told as the union of what was seen, so there is nothing to be unsure of.
        boolean tell = asked == null || asked == Field.ALLERGENS || told(asked);
        return finish(tell ? Action.READ : Action.UNSURE);
      }
      if (asked != null && !confirmHinted && nowMs - firstSeenAt >= CONFIRM_HINT_MS) {
        confirmHinted = true;
        return waitWith(Hint.CONFIRMING);
      }
    } else if (asked != null) {
      if (nowMs >= deadline(firstTextAt, NOT_FOUND_MS)) return finish(Action.NOT_FOUND);
      if (!turnHinted && nowMs - firstTextAt >= TURN_HINT_MS) {
        turnHinted = true;
        return waitWith(Hint.TURN);
      }
    }
    return waitWith(Hint.NONE);
  }

  private long deadline(long start, long budget) {
    long end = start + budget;
    return tapAt < 0 ? end : Math.min(end, Math.max(tapAt, start) + TAP_MS);
  }

  private Decision finish(Action action) {
    EnumSet<Field> drop = EnumSet.noneOf(Field.class);
    for (Field f : Field.values())
      if (f != Field.ALLERGENS && present(lastAnalysis, f) && !confirmed.contains(f)) drop.add(f);
    // Seen in an earlier frame, gone from the last one: still "could not confirm", not "not there".
    if (action == Action.UNSURE) drop.add(asked);
    List<String> refused = refusedLines();
    String text =
        withheldLines(
            drop.isEmpty() ? SmartTextAnalyzer.readable(lastText) : SmartTextAnalyzer.withhold(lastText, drop),
            refused);
    Analysis a = lastAnalysis.without(drop, refused);
    if (!allergens.isEmpty()) a = a.withAllergens(String.join(", ", allergens));
    return new Decision(action, Hint.NONE, text, a, drop);
  }

  /** The lines beside the dose that the frame before did not have, or that the frame's edge cuts. */
  private List<String> refusedLines() {
    List<String> out = new ArrayList<>(), mine = lastAnalysis.restLines();
    if (mine.isEmpty()) return out;
    Set<String> theirs = SmartTextAnalyzer.analyze(otherText).restCanon();
    for (String line : mine)
      if (!theirs.contains(LabelValues.usageCanon(line)) || cut(line, newestCut)) out.add(line);
    return out;
  }

  private String withheldLines(String text, List<String> refused) {
    boolean compared = told(Field.DOSAGE) && (!present(lastAnalysis, Field.USAGE) || told(Field.USAGE));
    return LabelValues.withholdLines(
        text, SmartTextAnalyzer.prepared(otherText), compared, refused, SmartTextAnalyzer.prepared(lastText));
  }

  /** True when a text holds a value that one reading is not enough for. */
  static boolean needsSecondReading(String text, LocalDate today) {
    Analysis a = SmartTextAnalyzer.analyze(text, today);
    for (Field f : Field.values()) if (f != Field.ALLERGENS && present(a, f)) return true;
    return LabelValues.isMedicine(SmartTextAnalyzer.prepared(text));
  }

  /**
   * One photograph read twice (as taken and rescaled): the same rule for a picture that has no next
   * frame. Values the two readings do not share are left out, and so are those that {@code
   * cutWords} ({@link FramingCoach#edgeWords}, {@link FramingCoach#notTheTotal}) hold: both readings
   * make the same mistake there.
   */
  static Decision ofTwoReadings(String first, String second, Collection<String> cutWords, LocalDate today) {
    CriticalValueLock lock = new CriticalValueLock(QuestionIntent.FULL);
    lock.onTap(0);
    Decision d = lock.onFrame(first, today, cutWords, false, 0);
    if (d.done()) return d;
    lock.onFrame(second, today, cutWords, false, MIN_GAP_MS);
    // The first reading is the one shown: it is the photo as it was taken.
    lock.lastText = first.trim();
    lock.otherText = second;
    lock.lastAnalysis = SmartTextAnalyzer.analyze(lock.lastText, today);
    Analysis read = lock.lastAnalysis;
    d = lock.finish(Action.READ);
    for (Field f : d.unconfirmed) d.unsurePlace |= cut(read, f, cutWords);
    return d;
  }

  static Decision ofTwoReadings(String first, String second, LocalDate today) {
    return ofTwoReadings(first, second, null, today);
  }

  private static boolean present(Analysis a, Field f) {
    return a.uncertain.contains(f) || a.canonical(f) != null;
  }

  /** A word at the frame's edge is part of the value: its missing half cannot be seen. */
  private static boolean cut(Analysis a, Field f, Collection<String> cutWords) {
    return cut(a.printed(f), cutWords);
  }

  static boolean cut(String printed, Collection<String> cutWords) {
    if (printed == null || cutWords == null || cutWords.isEmpty()) return false;
    for (String token : printed.split("\\s+")) {
      if (!hasDigit(token)) continue;
      for (String word : cutWords)
        if (word.equals(token)
            || (token.length() > 1 && word.contains(token))
            || (word.length() > 1 && hasDigit(word) && token.contains(word))) return true;
    }
    return false;
  }

  private static boolean hasDigit(String s) {
    for (int i = 0; i < s.length(); i++) if (Character.isDigit(s.charAt(i))) return true;
    return false;
  }

  /** Enough clean text to be read from a single frame. */
  static boolean fastClear(String text) {
    return text.length() >= 18 && text.contains(" ");
  }

  /** Loose comparison for text without critical values: similar length, same beginning. */
  static boolean sameText(String a, String b) {
    if (a == null || b == null || a.isEmpty() || b.isEmpty()) return false;
    String na = SmartTextAnalyzer.fold(a).replaceAll("\\s+", " ").trim();
    String nb = SmartTextAnalyzer.fold(b).replaceAll("\\s+", " ").trim();
    if (na.equals(nb)) return true;
    int minLen = Math.min(na.length(), nb.length());
    int maxLen = Math.max(na.length(), nb.length());
    if (minLen < 4 || maxLen > minLen * 1.45) return false;
    int prefix = Math.min(12, minLen);
    return na.substring(0, prefix).equals(nb.substring(0, prefix));
  }
}
