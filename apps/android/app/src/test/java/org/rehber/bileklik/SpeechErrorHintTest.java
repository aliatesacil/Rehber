package org.rehber.bileklik;

import static org.junit.Assert.*;

import org.junit.Test;

public class SpeechErrorHintTest {
  @Test
  public void literalCodesMatchTheAndroidConstants() {
    // android.speech.SpeechRecognizer values (API 31-34 for 10-15).
    assertEquals(5, SpeechErrorHint.CLIENT);
    assertEquals(7, SpeechErrorHint.NO_MATCH);
    assertEquals(12, SpeechErrorHint.LANGUAGE_NOT_SUPPORTED);
    assertEquals(13, SpeechErrorHint.LANGUAGE_UNAVAILABLE);
  }

  @Test
  public void missingOfflineTurkishGetsDownloadStepsOnceThenAShortReminder() {
    String first = SpeechErrorHint.forError(SpeechErrorHint.LANGUAGE_UNAVAILABLE, true);
    assertTrue(first.contains("çevrimdışı konuşma tanıma"));
    assertTrue(first.contains("Türkçe'yi indir"));
    String again = SpeechErrorHint.forError(SpeechErrorHint.LANGUAGE_NOT_SUPPORTED, false);
    assertFalse(again.contains("Ayarları"));
    assertTrue(SpeechErrorHint.needsOfflinePack(SpeechErrorHint.NETWORK));
    assertTrue(SpeechErrorHint.forError(SpeechErrorHint.NETWORK, true).contains("indir"));
    assertFalse(SpeechErrorHint.needsOfflinePack(SpeechErrorHint.NO_MATCH));
  }

  @Test
  public void ownCancelIsSilentAndUnknownCodesNeverCrash() {
    assertTrue(SpeechErrorHint.isSilent(SpeechErrorHint.CLIENT));
    assertEquals("", SpeechErrorHint.forError(SpeechErrorHint.CLIENT, true));
    assertTrue(SpeechErrorHint.forError(SpeechErrorHint.NO_MATCH, true).contains("anlaşılamadı"));
    assertTrue(SpeechErrorHint.forError(SpeechErrorHint.RECOGNIZER_BUSY, true).contains("meşgul"));
    assertFalse(SpeechErrorHint.forError(99, true).isEmpty());
    assertFalse(SpeechErrorHint.forError(-1, false).isEmpty());
  }
}
