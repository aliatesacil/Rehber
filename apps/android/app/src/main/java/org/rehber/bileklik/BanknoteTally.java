package org.rehber.bileklik;

import java.util.ArrayList;
import java.util.EnumMap;
import java.util.List;
import java.util.Map;

/**
 * Counting several banknotes one after another: "50 lira eklendi. Toplam 170 lira."
 *
 * <p>Only notes the existing {@link BanknoteRecognizer.LiveVoter} released (two agreeing confident
 * frames, or full words plus another cue) are counted; it is owned here so its streak can be reset.
 * A note held still is never counted twice: after a count the next one is accepted only when
 * <ul>
 *   <li>the frame was empty ({@code NO_NOTE}) for {@link #EMPTY_FRAMES_TO_REARM} frames in a row
 *       (the note left the camera), followed by a fresh voter confirmation; or
 *   <li>a <em>different</em> denomination was seen confidently in {@link #SWAP_FRAMES} frames in a
 *       row and the voter confirmed it (one note slid over another).
 * </ul>
 * Two notes of the same value swapped without emptying the frame cannot be told apart, so the user
 * is told to take each note away before showing the next.
 */
public final class BanknoteTally {
  static final int EMPTY_FRAMES_TO_REARM = 3;
  static final int SWAP_FRAMES = 3;

  public static final class Added {
    public final BanknoteRecognizer.Denomination note;
    public final int total;
    public final String speech;

    Added(BanknoteRecognizer.Denomination note, int total, String speech) {
      this.note = note;
      this.total = total;
      this.speech = speech;
    }
  }

  private final BanknoteRecognizer.LiveVoter voter = new BanknoteRecognizer.LiveVoter();
  private final List<BanknoteRecognizer.Denomination> counted = new ArrayList<>();
  private int total;
  private boolean armed = true;
  private int emptyRun;
  private BanknoteRecognizer.Denomination lastCounted;
  private BanknoteRecognizer.Denomination swapNote;
  private int swapRun;

  /** One live frame's recognition result; returns what to say when a note was added, else null. */
  public Added offer(BanknoteRecognizer.Result frame, long nowMs) {
    if (frame == null) return null;
    BanknoteRecognizer.Result confirmed = voter.offer(frame, nowMs);
    if (frame.verdict == BanknoteRecognizer.Verdict.NO_NOTE) {
      swapNote = null;
      swapRun = 0;
      if (!armed && ++emptyRun >= EMPTY_FRAMES_TO_REARM) {
        armed = true;
        emptyRun = 0;
        voter.reset(); // the next note needs its own fresh confirmation
      }
      return null;
    }
    emptyRun = 0;
    boolean released = confirmed != null && confirmed.isConfident();
    if (armed) return released ? add(confirmed.denomination) : null;
    if (frame.isConfident() && frame.denomination != lastCounted) {
      if (frame.denomination == swapNote) swapRun++;
      else {
        swapNote = frame.denomination;
        swapRun = 1;
      }
      if (swapRun >= SWAP_FRAMES && released && confirmed.denomination == swapNote)
        return add(swapNote);
    } else {
      swapNote = null;
      swapRun = 0;
    }
    return null;
  }

  private Added add(BanknoteRecognizer.Denomination d) {
    counted.add(d);
    total += d.value;
    armed = false;
    emptyRun = 0;
    lastCounted = d;
    swapNote = null;
    swapRun = 0;
    String speech =
        counted.size() == 1
            ? d.value + " lira. Toplam " + total + " lira. Sıradaki banknotu göstermeden önce bunu"
                + " kameradan çek."
            : d.value + " lira eklendi. Toplam " + total + " lira.";
    return new Added(d, total, speech);
  }

  /** "Sayım sıfırlandı." Starts over and forgets the last note. */
  public String reset() {
    counted.clear();
    total = 0;
    armed = true;
    emptyRun = 0;
    lastCounted = null;
    swapNote = null;
    swapRun = 0;
    voter.reset();
    return "Sayım sıfırlandı. Toplam sıfır lira.";
  }

  /** Takes the last counted note back out (a miscount); the note in view is not counted again. */
  public String undoLast() {
    if (counted.isEmpty()) return "Çıkarılacak banknot yok.";
    BanknoteRecognizer.Denomination d = counted.remove(counted.size() - 1);
    total -= d.value;
    return "Son eklenen " + d.value + " lira çıkarıldı. Toplam " + total + " lira.";
  }

  public int total() {
    return total;
  }

  public int count() {
    return counted.size();
  }

  /** "Toplam 170 lira: 1 tane 100, 1 tane 50, 1 tane 20 lira." */
  public String summary() {
    if (counted.isEmpty()) return "Henüz banknot sayılmadı.";
    Map<BanknoteRecognizer.Denomination, Integer> n = new EnumMap<>(BanknoteRecognizer.Denomination.class);
    for (BanknoteRecognizer.Denomination d : counted) n.merge(d, 1, Integer::sum);
    List<String> parts = new ArrayList<>();
    BanknoteRecognizer.Denomination[] all = BanknoteRecognizer.Denomination.values();
    for (int i = all.length - 1; i >= 0; i--) {
      Integer k = n.get(all[i]);
      if (k != null) parts.add(k + " tane " + all[i].value);
    }
    return "Toplam " + total + " lira: " + String.join(", ", parts) + " lira.";
  }
}
