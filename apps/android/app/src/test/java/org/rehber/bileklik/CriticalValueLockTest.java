package org.rehber.bileklik;

import static org.junit.Assert.*;

import java.time.LocalDate;
import java.util.Arrays;
import java.util.Collections;
import java.util.EnumSet;
import java.util.List;
import org.junit.Test;
import org.rehber.bileklik.CriticalValueLock.Action;
import org.rehber.bileklik.CriticalValueLock.Decision;
import org.rehber.bileklik.CriticalValueLock.Hint;
import org.rehber.bileklik.SmartTextAnalyzer.Field;
import org.rehber.bileklik.SmartTextAnalyzer.QuestionIntent;

public class CriticalValueLockTest {
  private static final LocalDate TODAY = LocalDate.of(2026, 12, 20);
  private static final List<String> NO_CUT = Collections.emptyList();
  private static final String BOX = "PAROL 500 mg film tablet\n20 tablet\nSKT: 08.2027";
  private static final String BOX_MISREAD = "PAROL 500 mg film tablet\n20 tablet\nSKT: 03.2027";

  private static Decision frame(CriticalValueLock lock, String text, long at) {
    return lock.onFrame(text, TODAY, NO_CUT, false, at);
  }

  private static String spoken(Decision d, QuestionIntent q) {
    return SmartTextAnalyzer.answer(d.text, d.analysis, q, UserProfile.STANDARD, true);
  }

  @Test
  public void oneFrameNeverSpeaksAnExpiryDateDoseOrPrice() {
    for (QuestionIntent q :
        new QuestionIntent[] {QuestionIntent.EXPIRY, QuestionIntent.DOSAGE, QuestionIntent.PRICE, QuestionIntent.FULL}) {
      CriticalValueLock lock = new CriticalValueLock(q);
      // 18 letters with a space used to be enough for the very first frame.
      assertEquals(q.name(), Action.WAIT, frame(lock, BOX + "\nFİYAT: 85,50 TL", 0).action);
      assertEquals(q.name(), Action.READ, frame(lock, BOX + "\nFİYAT: 85,50 TL", 150).action);
    }
  }

  @Test
  public void sameBrandNameDoesNotHideADifferentDate() {
    CriticalValueLock lock = new CriticalValueLock(QuestionIntent.EXPIRY);
    // textMatches() compared the first 12 letters only: these two counted as the same text.
    assertTrue(CriticalValueLock.sameText(BOX, BOX_MISREAD));
    assertFalse(frame(lock, BOX_MISREAD, 0).done());
    assertFalse(frame(lock, BOX, 150).done());
    Decision d = frame(lock, BOX, 300);
    assertEquals(Action.READ, d.action);
    assertEquals("Son kullanma tarihi 08.2027. Tarihi geçerli.", spoken(d, QuestionIntent.EXPIRY));
  }

  @Test
  public void valuesAreComparedByMeaningNotByLetters() {
    CriticalValueLock lock = new CriticalValueLock(QuestionIntent.EXPIRY);
    assertFalse(frame(lock, "SKT: 08/2027", 0).done());
    assertTrue(frame(lock, "PAROL\nS.K.T. 08.2027", 150).done());

    lock.restart(QuestionIntent.DOSAGE);
    assertFalse(frame(lock, "Parol 500mg", 0).done());
    assertTrue(frame(lock, "PAROL\n500 mg", 150).done());

    lock.restart(QuestionIntent.PRICE);
    assertFalse(frame(lock, "FİYAT: 1.250,00 TL", 0).done());
    assertFalse("a different amount", frame(lock, "FİYAT: 12,50 TL", 150).done());
    assertTrue(frame(lock, "FİYAT 12.50 TL", 300).done());
  }

  @Test
  public void theTwoFramesMustBeConsecutiveAndNotTheSameInstant() {
    CriticalValueLock lock = new CriticalValueLock(QuestionIntent.EXPIRY);
    assertFalse(frame(lock, "SKT: 08.2027", 0).done());
    assertFalse("33 ms later is the same picture", frame(lock, "SKT: 08.2027", 33).done());
    assertFalse("date lost for one frame", frame(lock, "PAROL", 150).done());
    assertFalse(frame(lock, "SKT: 08.2027", 300).done());
    assertFalse("no text at all", frame(lock, "", 450).done());
    assertFalse(frame(lock, "SKT: 08.2027", 600).done());
    assertTrue(frame(lock, "SKT: 08.2027", 750).done());
  }

  @Test
  public void aTapIsFastButStillNeedsTwoFrames() {
    CriticalValueLock lock = new CriticalValueLock(QuestionIntent.EXPIRY);
    lock.onTap(0);
    assertFalse(frame(lock, BOX, 10).done());
    assertTrue(frame(lock, BOX, 150).done());

    lock.restart(QuestionIntent.EXPIRY);
    lock.onTap(0);
    assertFalse(frame(lock, BOX, 10).done());
    assertFalse(frame(lock, BOX_MISREAD, 150).done());
    Decision d = lock.onTick(10 + CriticalValueLock.TAP_MS);
    assertEquals(Action.UNSURE, d.action);
    String speech = spoken(d, QuestionIntent.EXPIRY);
    assertTrue(speech, speech.startsWith("Emin olamadım: son kullanma tarihi"));
    assertFalse(speech, speech.contains("2027"));

    // A tap long before any text came into view does not end the wait on the first frame with text.
    lock.restart(QuestionIntent.EXPIRY);
    lock.onTap(0);
    assertFalse(frame(lock, BOX, 60000).done());
    assertTrue(frame(lock, BOX, 60150).done());

    // Text without a critical value is read at once on a tap, as before.
    lock.restart(QuestionIntent.FULL);
    lock.onTap(0);
    assertTrue(frame(lock, "Çıkış", 10).done());
  }

  @Test
  public void aFlickeringValueEndsAsUnsureAndLeavesNoTrace() {
    CriticalValueLock lock = new CriticalValueLock(QuestionIntent.EXPIRY);
    Decision d = null;
    boolean hinted = false;
    long t = 0;
    for (; t < 60000; t += 150) {
      d = frame(lock, (t / 150) % 2 == 0 ? BOX : BOX_MISREAD, t);
      hinted |= d.hint == Hint.CONFIRMING;
      if (d.done()) break;
    }
    assertEquals(Action.UNSURE, d.action);
    assertTrue("the user is told to hold still first", hinted);
    assertTrue("ended at " + t, t >= CriticalValueLock.UNSURE_MS && t < CriticalValueLock.UNSURE_MS + 300);
    assertEquals(EnumSet.of(Field.EXPIRY), EnumSet.copyOf(d.unconfirmed));
    // The kept text answers later questions ("Son kullanma tarihi ne?"): the date is not in it.
    assertFalse(d.text, d.text.contains("2027"));
    assertTrue(d.text, d.text.contains("SKT: " + LabelValues.WITHHELD));
    assertNull(SmartTextAnalyzer.analyze(d.text, TODAY).expiryDate);
    // The dose was the same in every frame.
    assertTrue(d.text, d.text.contains("500 mg"));
  }

  @Test
  public void aLabelWithoutTheAskedValueAsksToTurnAndThenEnds() {
    CriticalValueLock lock = new CriticalValueLock(QuestionIntent.EXPIRY);
    String front = "PAROL film kaplı tablet\nAtabay";
    Decision d = null;
    boolean turn = false;
    long t = 0;
    // The first frame used to end the search at once with "bulunamadı".
    for (; t < 60000; t += 150) {
      d = frame(lock, front, t);
      turn |= d.hint == Hint.TURN;
      if (d.done()) break;
    }
    assertEquals(Action.NOT_FOUND, d.action);
    assertTrue(turn);
    assertTrue(spoken(d, QuestionIntent.EXPIRY).contains("bulunamadı"));
    assertEquals(front, d.text);

    // Turned in time: the date is read.
    lock.restart(QuestionIntent.EXPIRY);
    for (t = 0; t < 5000; t += 150) assertFalse(frame(lock, front, t).done());
    assertFalse(frame(lock, "SKT: 08.2027", 5000).done());
    assertTrue(frame(lock, "SKT: 08.2027", 5150).done());
  }

  @Test
  public void theWaitEndsEvenWhenNoFrameCarriesText() {
    CriticalValueLock lock = new CriticalValueLock(QuestionIntent.PRICE);
    assertFalse("nothing seen: the wait coach guides", lock.onTick(90000).done());
    frame(lock, "FİYAT: 12,50 TL", 100000);
    assertFalse(lock.onTick(101000).done());
    assertEquals(Action.UNSURE, lock.onTick(100000 + CriticalValueLock.UNSURE_MS).action);
  }

  @Test
  public void wholeTextReadsLeaveOutOnlyWhatWasNotConfirmed() {
    CriticalValueLock lock = new CriticalValueLock(QuestionIntent.FULL);
    String a = "Market Rehber\nDomates taze\nTOPLAM: 145,50 TL\nTel: 0532 123 45 67";
    String b = "Market Rehber\nDomates taze\nTOPLAM: 146,50 TL\nTel: 0532 123 45 67";
    Decision d = null;
    for (long t = 0; ; t += 150) {
      d = frame(lock, (t / 150) % 2 == 0 ? a : b, t);
      if (d.done()) break;
      assertTrue("a whole read does not wait long for one number", t <= CriticalValueLock.FULL_READ_MS + 150);
    }
    assertEquals(Action.READ, d.action);
    String speech = spoken(d, QuestionIntent.FULL);
    assertTrue(speech, speech.startsWith("Önemli bilgiler: Telefon 0532 123 45 67."));
    assertTrue(speech, speech.contains("Domates taze. TOPLAM: (emin değilim)"));
    assertFalse(speech, speech.contains("145") || speech.contains("146"));
    // ...and "Bu kaç lira?" must not pick another amount from this text later.
    assertTrue(d.unconfirmed.contains(Field.PRICE));
    assertNull(SmartTextAnalyzer.analyze(d.text + "\nEkmek 15,00 TL", TODAY).price);
  }

  @Test
  public void textWithoutCriticalValuesIsStillReadFromTheFirstFrame() {
    CriticalValueLock lock = new CriticalValueLock(QuestionIntent.FULL);
    assertTrue(frame(lock, "Lütfen kapıyı yavaşça kapatınız", 0).done());
    lock.restart(QuestionIntent.FULL);
    assertFalse("short text waits for a second look", frame(lock, "Çıkış", 0).done());
    assertTrue(frame(lock, "ÇIKIŞ", 150).done());
  }

  @Test
  public void aValueCutByTheFrameEdgeIsNeverConfirmed() {
    // "SKT: 08.2027" with the right edge of the frame inside the year: the same "08.202" or "05.28"
    // in every frame, so agreement between frames proves nothing.
    CriticalValueLock lock = new CriticalValueLock(QuestionIntent.DOSAGE);
    List<String> cut = Arrays.asList("50", "kelime");
    for (long t = 0; t < 1500; t += 150)
      assertFalse(lock.onFrame("50 mg tablet", TODAY, cut, false, t).done());
    assertFalse(lock.onFrame("150 mg tablet", TODAY, NO_CUT, false, 1500).done());
    assertTrue(lock.onFrame("150 mg tablet", TODAY, NO_CUT, false, 1650).done());

    // A number elsewhere at the edge does not hold the dose back.
    lock.restart(QuestionIntent.DOSAGE);
    lock.onFrame("150 mg tablet\n20", TODAY, Arrays.asList("20"), false, 0);
    assertTrue(lock.onFrame("150 mg tablet\n20", TODAY, Arrays.asList("20"), false, 150).done());

    // Cut right after "20": read as the year 2020, "geçmiş" - not a date either.
    lock.restart(QuestionIntent.EXPIRY);
    for (long t = 0; t < 1500; t += 150) assertFalse(frame(lock, "SKT: 08.20", t).done());
  }

  @Test
  public void framingHoldKeepsCountingButNotReading() {
    CriticalValueLock lock = new CriticalValueLock(QuestionIntent.EXPIRY);
    for (long t = 0; t < 3900; t += 150)
      assertFalse(lock.onFrame(BOX, TODAY, NO_CUT, true, t).done());
    assertTrue("released at once", lock.onFrame(BOX, TODAY, NO_CUT, false, 3900).done());
    // A hold does not outlive the frames it came from.
    lock.restart(QuestionIntent.EXPIRY);
    lock.onFrame(BOX, TODAY, NO_CUT, true, 0);
    assertEquals(Action.UNSURE, lock.onTick(20000).action);
  }

  @Test
  public void allergensAreToldAsTheUnionOfWhatWasSeen() {
    CriticalValueLock lock = new CriticalValueLock(QuestionIntent.ALLERGEN);
    assertFalse(frame(lock, "İçindekiler: un, süt, soya", 0).done());
    assertFalse(frame(lock, "İçindekiler: un, süt", 150).done());
    Decision d = frame(lock, "İçindekiler: un, süt", 300);
    assertEquals(Action.READ, d.action);
    assertEquals("Alerjen uyarısı: süt, soya.", spoken(d, QuestionIntent.ALLERGEN));
  }

  @Test
  public void anExpiredDateNextToTheDoseIsMentionedOnlyWhenItHeldToo() {
    CriticalValueLock lock = new CriticalValueLock(QuestionIntent.DOSAGE);
    frame(lock, "Parol 500 mg\nSKT: 08.2025", 0);
    Decision d = frame(lock, "Parol 500 mg\nSKT: 08.2026", 150);
    assertEquals("Dozaj bilgisi: 500 mg.", spoken(d, QuestionIntent.DOSAGE));
    lock.restart(QuestionIntent.DOSAGE);
    frame(lock, "Parol 500 mg\nSKT: 08.2025", 0);
    d = frame(lock, "Parol 500 mg\nSKT: 08.2025", 150);
    assertTrue(spoken(d, QuestionIntent.DOSAGE).contains("geçmiş: 08.2025"));
  }

  @Test
  public void theStrengthIsToldWhenOnlyTheUsageChangesBetweenFrames() {
    CriticalValueLock lock = new CriticalValueLock(QuestionIntent.DOSAGE);
    String a = "PAROL 500 mg\nGünde 2 kez 1 tablet", b = "PAROL 500 mg\nGünde 3 kez 1 tablet";
    Decision d = null;
    for (long t = 0; ; t += 150) {
      d = frame(lock, (t / 150) % 2 == 0 ? a : b, t);
      if (d.done()) break;
      assertTrue("the strength does not wait long for the rest", t <= CriticalValueLock.FULL_READ_MS + 150);
    }
    assertEquals(Action.READ, d.action);
    assertEquals(
        "Dozaj bilgisi: 500 mg. Kullanım şeklini doğrulayamadım, bu yüzden söylemiyorum.",
        spoken(d, QuestionIntent.DOSAGE));
    assertEquals("PAROL 500 mg\nKullanım: (emin değilim)", d.text);
    // A later question about the kept text gets the same answer.
    assertTrue(SmartTextAnalyzer.analyze(d.text, TODAY).uncertain.contains(Field.USAGE));

    lock.restart(QuestionIntent.DOSAGE);
    assertFalse(frame(lock, a, 0).done());
    d = frame(lock, a, 150);
    assertEquals("Dozaj bilgisi: 500 mg, Günde 2 kez 1 tablet.", spoken(d, QuestionIntent.DOSAGE));

    // The strength changes, the usage does not: nothing is told.
    lock.restart(QuestionIntent.DOSAGE);
    for (long t = 0; ; t += 150) {
      d = frame(lock, (t / 150) % 2 == 0 ? a : a.replace("500", "50"), t);
      if (d.done()) break;
    }
    assertEquals(Action.UNSURE, d.action);
    assertFalse(d.text, d.text.matches("(?s).*\\d.*"));
  }

  @Test
  public void severalPricesAreReadAsPrintedOnlyWhenTwoFramesAgree() {
    CriticalValueLock lock = new CriticalValueLock(QuestionIntent.FULL);
    String menu = "Çay 15,00 TL\nKahve 45,00 TL";
    assertFalse(frame(lock, menu, 0).done());
    Decision d = frame(lock, menu, 150);
    assertEquals(Action.READ, d.action);
    assertEquals(menu, d.text);
    assertNull(d.analysis.price);
    String speech = spoken(d, QuestionIntent.FULL);
    assertTrue(speech, speech.startsWith("Emin olamadım: fiyat. Çay 15,00 TL"));

    // One of them changes, or is cut by the edge of the frame: none is read.
    lock.restart(QuestionIntent.FULL);
    frame(lock, menu, 0);
    frame(lock, menu.replace("45", "46"), 150);
    d = lock.onTick(CriticalValueLock.FULL_READ_MS);
    assertFalse(d.text, d.text.matches("(?s).*\\d.*"));
    lock.restart(QuestionIntent.FULL);
    for (long t = 0; t < 1500; t += 150)
      assertFalse(lock.onFrame(menu, TODAY, Arrays.asList("15,00"), false, t).done());

    // Asked for the price it goes on looking, and never picks one of them.
    lock.restart(QuestionIntent.PRICE);
    for (long t = 0; t < 1500; t += 150) assertFalse(frame(lock, menu, t).done());
    d = lock.onTick(CriticalValueLock.UNSURE_MS);
    assertEquals(Action.UNSURE, d.action);
    assertFalse(spoken(d, QuestionIntent.PRICE).matches("(?s).*\\d.*"));
  }

  @Test
  public void aNewQuestionStartsFromNothing() {
    CriticalValueLock lock = new CriticalValueLock(QuestionIntent.EXPIRY);
    frame(lock, BOX, 0);
    lock.restart(QuestionIntent.EXPIRY);
    assertFalse(frame(lock, BOX, 150).done());
  }

  @Test
  public void onePhotoReadTwiceKeepsOnlyWhatBothReadingsShare() {
    Decision d = CriticalValueLock.ofTwoReadings(BOX, BOX_MISREAD, TODAY);
    assertTrue(d.unconfirmed.contains(Field.EXPIRY));
    assertFalse(d.text, d.text.contains("2027"));
    assertEquals("500 mg", d.analysis.dosage);
    d = CriticalValueLock.ofTwoReadings(BOX, "PAROL 500mg film tablet\nSKT: 08/2027", TODAY);
    assertTrue(d.unconfirmed.isEmpty());
    assertEquals(BOX, d.text);
    // No critical value: the second reading is not even needed.
    assertTrue(CriticalValueLock.ofTwoReadings("Çıkış kapısı", "", TODAY).unconfirmed.isEmpty());
  }

  @Test
  public void onePhotoReadTwiceDoesNotConfirmANumberItsEdgeCuts() {
    // "250 mg" with the 2 outside the photo: both readings of the same photo see "50 mg".
    String box = "PARASET\n50 mg tablet\nSKT: 08/2027";
    Decision d = CriticalValueLock.ofTwoReadings(box, box, Arrays.asList("50", "PARASET"), TODAY);
    assertTrue(d.unconfirmed.contains(Field.DOSAGE));
    assertFalse(d.text, d.text.contains("50 mg"));
    assertTrue(d.text, d.text.contains("08/2027"));
    assertTrue(d.unsurePlace);
    d = CriticalValueLock.ofTwoReadings(box, box, Arrays.asList("PARASET"), TODAY);
    assertEquals("50 mg", d.analysis.dosage);
    assertFalse(d.unsurePlace);
    // Not confirmed for another reason: the edge has no part in it.
    assertFalse(CriticalValueLock.ofTwoReadings(BOX, BOX_MISREAD, Arrays.asList("PAROL"), TODAY).unsurePlace);
  }

  private static final String MORE = "Etikette başka uyarılar da var; tamamı için 'hepsini oku' de.";
  private static final String WARNED =
      "X 10 mg\nGünde 2 kez 1 tablet\nİshal olursa kesiniz\nGüneşe çıkmayınız";

  @Test
  public void everyOtherLineOfAMedicineLabelNeedsTwoReadings() {
    for (QuestionIntent q : new QuestionIntent[] {QuestionIntent.DOSAGE, QuestionIntent.FULL}) {
      CriticalValueLock lock = new CriticalValueLock(q);
      assertFalse(frame(lock, WARNED, 0).done());
      Decision d = frame(lock, WARNED, 150);
      assertEquals(q.name(), Action.READ, d.action);
      assertTrue(d.unconfirmed.isEmpty());
      assertEquals("10 mg, Günde 2 kez 1 tablet, İshal olursa kesiniz, Güneşe çıkmayınız", d.analysis.dosage);
    }
    // One of the lines keeps changing: the others are said, and that there is more.
    CriticalValueLock lock = new CriticalValueLock(QuestionIntent.DOSAGE);
    for (int i = 0; i < 20; i++)
      assertFalse(frame(lock, WARNED.replace("kesiniz", i % 2 == 0 ? "kesmeyiniz" : "keşiniz"), 150 * i).done());
    Decision d = lock.onTick(CriticalValueLock.FULL_READ_MS);
    assertEquals(Action.READ, d.action);
    assertEquals(EnumSet.of(Field.REST), EnumSet.copyOf(d.unconfirmed));
    assertEquals(
        "Dozaj bilgisi: 10 mg, Günde 2 kez 1 tablet, Güneşe çıkmayınız. " + MORE, spoken(d, QuestionIntent.DOSAGE));
    // Nor is it read out of the whole text, now or later.
    assertFalse(d.text, d.text.contains("İshal"));
    assertTrue(d.text, d.text.contains("Güneşe çıkmayınız"));
  }

  @Test
  public void aPhotoKeepsTheLinesThatBothReadingsShare() {
    Decision d = CriticalValueLock.ofTwoReadings(WARNED, WARNED.replace("Güneşe", "Güreşe"), TODAY);
    assertEquals("10 mg, Günde 2 kez 1 tablet, İshal olursa kesiniz", d.analysis.dosage);
    assertTrue(d.unconfirmed.contains(Field.REST));
    d = CriticalValueLock.ofTwoReadings(WARNED, "", TODAY);
    assertNull(d.analysis.dosage);
    // Without its strength the label looks like no medicine's; its lines still need the second reading.
    assertFalse(d.text, d.text.contains("İshal") || d.text.contains("Güneşe"));
    d = CriticalValueLock.ofTwoReadings(WARNED, WARNED.replace("10 mg", "18 mg").replace("olursa", "olmazsa"), TODAY);
    assertFalse(d.text, d.text.contains("İshal") || d.text.contains("10 mg"));
    // Both have the warning, only one of them says when to take it.
    d = CriticalValueLock.ofTwoReadings("PAROL 500 mg\nSulandırmadan uygulanmaz", "PAROL 500 mg\nUygulanmaz", TODAY);
    assertFalse(d.text, d.text.contains("ygulanmaz"));
    String said = spoken(d, QuestionIntent.FULL);
    assertTrue(said, said.endsWith("Bir satır (emin değilim). En az bir satırı doğrulayamadım, söylemiyorum."));
  }

  @Test
  public void aWarningIsNotReadFromOneReadingWhenTheStrengthIsGoneToo() {
    // The same table as on the server: red_team_flow_test.py. No form ("tablet") still says what it is.
    String label = "METOTREKSAT 2,5 mg\nAmeliyattan önce kesilmelidir";
    String zyrto = "ZYRTO 10 mg\nAmeliyattan sonra kesilmelidir\nSKT: 08.2027";
    for (String[] c :
        new String[][] {
          {label, label.replace("önce", "sonra"), "METOTREKSAT"},
          {label, label.replace("önce", "sonra").replace("2,5", "2,9"), "METOTREKSAT"},
          {label, "", "METOTREKSAT"},
          {label, "Ameliyattan sonra kesilmelidir", "METOTREKSAT"},
          {"METOTREKSAT\nAmeliyattan önce kesilmelidir 5", label, "METOTREKSAT"},
          // Only the second reading knows that it is a medicine.
          {zyrto.replace("10 mg", "IO rng").replace("sonra", "önce"), zyrto, "ZYRTO"},
        }) {
      Decision d = CriticalValueLock.ofTwoReadings(c[0], c[1], TODAY);
      for (QuestionIntent q : new QuestionIntent[] {QuestionIntent.FULL, QuestionIntent.SUMMARY, QuestionIntent.DOSAGE}) {
        String said = spoken(d, q);
        assertFalse(c[0] + " / " + c[1] + ": " + said, said.contains("Ameliyattan") || said.contains("kesilmelidir"));
      }
      assertTrue(d.text, d.text.contains(c[2]) && d.text.contains(LabelValues.WITHHELD_LINE));
    }
    // No medicine in either reading: read as before.
    String cloth = "PANTOLON\nTersten ütülenmez\n250 TL";
    Decision d = CriticalValueLock.ofTwoReadings(cloth, cloth.replace("ütülenmez", "ütülenir"), TODAY);
    assertTrue(d.text, d.text.contains("Tersten ütülenmez"));
  }

  @Test
  public void framesThatFollowEachOtherQuicklyAreComparedToo() {
    CriticalValueLock lock = new CriticalValueLock(QuestionIntent.DOSAGE);
    long at = 0;
    while (at < CriticalValueLock.MIN_GAP_MS) {
      assertFalse(frame(lock, WARNED, at).done());
      at += 33;
    }
    Decision d = frame(lock, WARNED, at);
    assertEquals(Action.READ, d.action);
    assertTrue(d.unconfirmed.isEmpty());
    assertTrue(d.analysis.dosage, d.analysis.dosage.endsWith("Güneşe çıkmayınız"));
  }

  @Test
  public void aLabelWithMoreThanCanBeSaidDoesNotWaitForIt() {
    // The number of the last line may be a piece of another one, so that line is never said.
    String label = "X 10 mg\nGünde 2 kez 1 tablet\nGüneşe çıkmayınız\nNumune grubu 1 4 beyaz";
    CriticalValueLock lock = new CriticalValueLock(QuestionIntent.DOSAGE);
    assertFalse(frame(lock, label, 0).done());
    Decision d = frame(lock, label, 150);
    assertEquals(Action.READ, d.action);
    assertTrue(spoken(d, QuestionIntent.DOSAGE).endsWith(MORE));
  }
}
