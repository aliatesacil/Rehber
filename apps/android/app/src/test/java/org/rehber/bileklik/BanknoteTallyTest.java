package org.rehber.bileklik;

import static org.junit.Assert.*;

import org.junit.Test;

public class BanknoteTallyTest {
  private static BanknoteRecognizer.HueSignature hue(int deg) {
    float[] bins = new float[BanknoteRecognizer.HueSignature.BINS];
    bins[deg / 10] = 1f;
    return BanknoteRecognizer.HueSignature.of(bins, 0.6f, Float.NaN, 140f);
  }

  private static final BanknoteRecognizer.Result N200 = BanknoteRecognizer.recognize("200", hue(290));
  private static final BanknoteRecognizer.Result N100 = BanknoteRecognizer.recognize("100", hue(215));
  private static final BanknoteRecognizer.Result N20 = BanknoteRecognizer.recognize("20", hue(120));
  private static final BanknoteRecognizer.Result EMPTY =
      BanknoteRecognizer.recognize(
          "", BanknoteRecognizer.HueSignature.of(new float[BanknoteRecognizer.HueSignature.BINS], 0.02f, Float.NaN, 150f));
  private static final BanknoteRecognizer.Result UNSURE_200 = BanknoteRecognizer.recognize("200", null);

  private long t = 0;

  private BanknoteTally.Added feed(BanknoteTally tally, BanknoteRecognizer.Result r) {
    t += 140; // ~7 frames per second
    return tally.offer(r, t);
  }

  /** Feeds {@code n} frames; returns how many notes were added on the way. */
  private int feed(BanknoteTally tally, BanknoteRecognizer.Result r, int n) {
    int added = 0;
    for (int i = 0; i < n; i++) if (feed(tally, r) != null) added++;
    return added;
  }

  @Test
  public void fixturesAreWhatTheyClaim() {
    assertTrue(N200.isConfident());
    assertEquals(100, N100.value());
    assertEquals(20, N20.value());
    assertEquals(BanknoteRecognizer.Verdict.NO_NOTE, EMPTY.verdict);
    assertEquals(BanknoteRecognizer.Verdict.UNSURE, UNSURE_200.verdict);
  }

  @Test
  public void aNoteHeldStillIsCountedOnce() {
    BanknoteTally tally = new BanknoteTally();
    assertNull(feed(tally, N200)); // the voter wants two frames
    BanknoteTally.Added a = feed(tally, N200);
    assertNotNull(a);
    assertEquals(200, a.total);
    assertTrue(a.speech, a.speech.startsWith("200 lira. Toplam 200 lira."));
    assertTrue(a.speech, a.speech.contains("kameradan çek"));
    assertEquals(0, feed(tally, N200, 50)); // seven seconds of the same note
    assertEquals(200, tally.total());
  }

  @Test
  public void theSameValueAgainOnlyAfterTheNoteLeftTheFrame() {
    BanknoteTally tally = new BanknoteTally();
    assertEquals(1, feed(tally, N200, 3));
    assertEquals(0, feed(tally, EMPTY, BanknoteTally.EMPTY_FRAMES_TO_REARM - 1));
    assertEquals(0, feed(tally, N200, 10)); // not long enough away: still the same note
    assertEquals(0, feed(tally, EMPTY, BanknoteTally.EMPTY_FRAMES_TO_REARM));
    assertNull(feed(tally, N200)); // a fresh two-frame confirmation is needed
    BanknoteTally.Added second = feed(tally, N200);
    assertNotNull(second);
    assertEquals("200 lira eklendi. Toplam 400 lira.", second.speech);
  }

  @Test
  public void aDifferentNoteSlidInIsCountedAfterSteadyConfirmation() {
    BanknoteTally tally = new BanknoteTally();
    feed(tally, N200, 2);
    assertNull(feed(tally, N100));
    assertNull(feed(tally, N100)); // voter would release here, the swap rule waits
    BanknoteTally.Added swap = feed(tally, N100);
    assertNotNull(swap);
    assertEquals(300, swap.total);
    assertEquals(0, feed(tally, N100, 20));
    assertEquals(300, tally.total());
  }

  @Test
  public void aOneFrameMisreadNeverCounts() {
    BanknoteTally tally = new BanknoteTally();
    feed(tally, N200, 2);
    for (int i = 0; i < 20; i++) {
      assertNull(feed(tally, N100));
      assertNull(feed(tally, N200));
      assertNull(feed(tally, N100));
      assertNull(feed(tally, N100));
      assertNull(feed(tally, UNSURE_200));
    }
    assertEquals(200, tally.total());
  }

  @Test
  public void unsureFramesAreNeverCounted() {
    BanknoteTally tally = new BanknoteTally();
    assertEquals(0, feed(tally, UNSURE_200, 40));
    assertEquals(0, tally.count());
    assertEquals("Henüz banknot sayılmadı.", tally.summary());
    assertNull(tally.offer(null, 0));
  }

  @Test
  public void resetUndoAndSummary() {
    BanknoteTally tally = new BanknoteTally();
    feed(tally, N200, 2);
    feed(tally, EMPTY, 3);
    feed(tally, N100, 2);
    feed(tally, EMPTY, 3);
    feed(tally, N20, 2);
    feed(tally, EMPTY, 3);
    feed(tally, N20, 2);
    assertEquals(340, tally.total());
    assertEquals(4, tally.count());
    assertEquals("Toplam 340 lira: 1 tane 200, 1 tane 100, 2 tane 20 lira.", tally.summary());
    assertEquals("Son eklenen 20 lira çıkarıldı. Toplam 320 lira.", tally.undoLast());
    assertEquals(0, feed(tally, N20, 10)); // the 20 still in view is not counted again
    assertEquals(320, tally.total());
    assertEquals("Sayım sıfırlandı. Toplam sıfır lira.", tally.reset());
    assertEquals(0, tally.total());
    // After a reset the note in view starts the new count, with its own confirmation.
    assertNull(feed(tally, N20));
    assertEquals(20, feed(tally, N20).total);
    BanknoteTally empty = new BanknoteTally();
    assertEquals("Çıkarılacak banknot yok.", empty.undoLast());
  }

  @Test
  public void voiceCommandsForCounting() {
    assertEquals(VoiceCommandParser.Command.COUNT_MONEY, VoiceCommandParser.parse("Paraları say"));
    assertEquals(VoiceCommandParser.Command.COUNT_MONEY, VoiceCommandParser.parse("para sayımı yap"));
    assertEquals(VoiceCommandParser.Command.RESET_COUNT, VoiceCommandParser.parse("sıfırla"));
    assertEquals(VoiceCommandParser.Command.RESET_COUNT, VoiceCommandParser.parse("Toplamı sıfırla."));
    assertEquals(VoiceCommandParser.Command.RESET_COUNT, VoiceCommandParser.parsePartial("sıfırla"));
    // Unchanged neighbours.
    assertEquals(VoiceCommandParser.Command.IDENTIFY_MONEY, VoiceCommandParser.parse("bu kaç lira"));
    assertEquals(VoiceCommandParser.Command.STOP, VoiceCommandParser.parse("sayımı iptal et"));
    assertEquals(VoiceCommandParser.Command.UNKNOWN, VoiceCommandParser.parse("sayfa"));
  }
}
