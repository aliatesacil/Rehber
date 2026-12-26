package org.rehber.bileklik;

import static org.junit.Assert.*;

import org.junit.Test;

public class QuickAnswerTest {
  @Test
  public void timePutsTheFactFirstAndPadsMinutes() {
    assertEquals("Saat 14:05.", QuickAnswer.time(14, 5));
    assertEquals("Saat 0:00.", QuickAnswer.time(24, 60));
    assertEquals("Saat 9:30.", QuickAnswer.time(9, 30));
  }

  @Test
  public void dateUsesTurkishMonthAndWeekday() {
    assertEquals("Bugün 5 Aralık 2026, Cumartesi.", QuickAnswer.date(2026, 12, 5, 6));
    assertEquals("Bugün 1 Ocak 2027, Cuma.", QuickAnswer.date(2027, 1, 1, 5));
    assertEquals("Bugün 29 Şubat 2028, Salı.", QuickAnswer.date(2028, 2, 29, 2));
  }

  @Test
  public void lipoCurveIsMonotonicAndAnchored() {
    assertEquals(100, QuickAnswer.lipoPercent(4250));
    assertEquals(100, QuickAnswer.lipoPercent(4200));
    assertEquals(50, QuickAnswer.lipoPercent(3840));
    assertEquals(0, QuickAnswer.lipoPercent(3300));
    assertEquals(0, QuickAnswer.lipoPercent(2500));
    int prev = -1;
    for (int mv = 3000; mv <= 4300; mv += 5) {
      int pct = QuickAnswer.lipoPercent(mv);
      assertTrue(mv + " mV", pct >= prev && pct >= 0 && pct <= 100);
      prev = pct;
    }
  }

  @Test
  public void batterySpeaksPercentNotVolts() {
    assertEquals(
        "Bileklik pili yaklaşık yüzde 80. Telefon pili yüzde 64.",
        QuickAnswer.battery(true, 4020, false, false, 64));
    String low = QuickAnswer.battery(true, 3650, true, false, -1);
    assertTrue(low, low.startsWith("Bileklik pili yaklaşık yüzde 5.") && low.contains("şarj et"));
    assertFalse(low.contains("Telefon"));
    assertEquals("Bileklik şarjda.", QuickAnswer.battery(true, 4150, false, true, -1));
    assertEquals(
        "Bileklik bağlı değil. Telefon pili yüzde 100.",
        QuickAnswer.battery(false, 0, true, false, 100));
    assertFalse(QuickAnswer.battery(true, 3900, false, false, 50).contains(" V"));
  }

  @Test
  public void spokenPercentIsRoundedToFive() {
    assertEquals(80, QuickAnswer.spokenPercent(78));
    assertEquals(75, QuickAnswer.spokenPercent(77));
    assertEquals(0, QuickAnswer.spokenPercent(-4));
    assertEquals(100, QuickAnswer.spokenPercent(104));
  }

  @Test
  public void helpListsOnlyQuestionsTheParserUnderstands() {
    for (UserProfile p : UserProfile.values()) {
      String help = QuickAnswer.help(p);
      for (String sentence : help.replace("Şunları sorabilirsin:", "").split("\\.")) {
        String q = sentence.trim();
        if (q.isEmpty() || q.startsWith("Susturmak")) continue;
        assertNotEquals(p + ": " + q, VoiceCommandParser.Command.UNKNOWN, VoiceCommandParser.parse(q));
      }
    }
    assertEquals(VoiceCommandParser.Command.STOP, VoiceCommandParser.parse("Durdur"));
  }

  @Test
  public void cachedRoomLightSummaryQuietModeAndWearFitAnswerInstantly() {
    assertEquals(
        "Ortam aydınlık. Işık açık.",
        QuickAnswer.cachedRoomLight(LightSeeker.Level.BRIGHT, 3000L, 20000L));
    assertEquals(
        "Ortam karanlık. Işık kapalı olabilir.",
        QuickAnswer.cachedRoomLight(LightSeeker.Level.DARK, 0L, 20000L));
    assertNull(QuickAnswer.cachedRoomLight(LightSeeker.Level.BRIGHT, 25000L, 20000L));
    assertNull(QuickAnswer.cachedRoomLight(null, 0L, 20000L));

    String sum = QuickAnswer.summarizeLastRead("Parol 500 mg\nTOPLAM: 40 TL", UserProfile.EXPERT);
    assertTrue(sum, sum.contains("40 TL"));
    assertTrue(QuickAnswer.summarizeLastRead("", UserProfile.STANDARD).contains("Henüz okunmuş"));

    assertTrue(QuickAnswer.quietModeState(true, UserProfile.CHILD).contains("Okul sessiz modu"));
    assertTrue(QuickAnswer.quietModeState(false, UserProfile.STANDARD).contains("kapatıldı"));
    assertTrue(QuickAnswer.wearFitStatus(Protocol.FIT_LOOSE).contains("gevşek"));
    assertTrue(QuickAnswer.wearFitStatus(Protocol.FIT_UNKNOWN).contains("Takma rehberini"));
  }

  @Test
  public void unknownQuestionPointsToHelp() {
    assertTrue(QuickAnswer.unknown("hava nasıl").contains("hava nasıl"));
    assertTrue(QuickAnswer.unknown(null).startsWith("Anlayamadım."));
    assertTrue(QuickAnswer.unknown("x").contains("Ne yapabilirsin de"));
    assertEquals(VoiceCommandParser.Command.HELP, VoiceCommandParser.parse("Ne yapabilirsin"));
  }
}
