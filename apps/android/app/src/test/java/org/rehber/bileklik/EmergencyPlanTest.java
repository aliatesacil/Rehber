package org.rehber.bileklik;

import static org.junit.Assert.*;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import org.junit.Test;

public class EmergencyPlanTest {
  @Test
  public void normalisesTurkishMobileAndInternationalNumbers() {
    assertEquals("+905321234567", EmergencyPlan.normalize("0532 123 45 67"));
    assertEquals("+905321234567", EmergencyPlan.normalize("(0532) 123-45-67"));
    assertEquals("+905321234567", EmergencyPlan.normalize("532 123 4567"));
    assertEquals("+905321234567", EmergencyPlan.normalize("+90 532 123 45 67"));
    assertEquals("+905321234567", EmergencyPlan.normalize("0090 532 123 45 67"));
    assertEquals("+905321234567", EmergencyPlan.normalize("905321234567"));
    assertEquals("+4930123456", EmergencyPlan.normalize("+49 30 123456"));
    assertNull(EmergencyPlan.normalize("112"));
    assertNull(EmergencyPlan.normalize("0212 555 12 34")); // landline: no SMS
    assertNull(EmergencyPlan.normalize("0532 123 45"));
    assertNull(EmergencyPlan.normalize("05321234567x"));
    assertNull(EmergencyPlan.normalize(""));
    assertNull(EmergencyPlan.normalize(null));
  }

  @Test
  public void explainsRefusedNumbersInTurkish() {
    assertNull(EmergencyPlan.problem("05321234567"));
    assertTrue(EmergencyPlan.problem("112").contains("112'yi ara"));
    assertTrue(EmergencyPlan.problem("0212 555 12 34").contains("sabit hat"));
    assertTrue(EmergencyPlan.problem("abc").contains("rakam"));
    assertTrue(EmergencyPlan.problem("").contains("boş"));
    assertTrue(EmergencyPlan.problem("0532 12").contains("geçersiz"));
  }

  @Test
  public void displaysAndSpeaksNumbersDigitGrouped() {
    assertEquals("0532 123 45 67", EmergencyPlan.display("+905321234567"));
    assertEquals("0, 532, 123, 45, 67", EmergencyPlan.spoken("+905321234567"));
    assertEquals("+493 012 345 6", EmergencyPlan.display("+4930123456"));
    assertTrue(EmergencyPlan.spoken("+4930123456").startsWith("artı, "));
  }

  @Test
  public void dictatedDigitsAreAcceptedButCompoundNumbersAreNotGuessed() {
    assertEquals("05321234567", EmergencyPlan.digitsFromSpeech("0532 123 45 67"));
    assertEquals(
        "05321234567",
        EmergencyPlan.digitsFromSpeech("sıfır beş üç iki bir iki üç dört beş altı yedi"));
    assertEquals("+905321234567", EmergencyPlan.normalize(EmergencyPlan.digitsFromSpeech("artı 90 532 123 45 67")));
    assertNull(EmergencyPlan.digitsFromSpeech("beş yüz otuz iki"));
    assertNull(EmergencyPlan.digitsFromSpeech("annemi ara"));
    assertNull(EmergencyPlan.digitsFromSpeech("  "));
  }

  @Test
  public void contactListAddsRemovesDedupesAndCapsAtThree() {
    List<String> list = new ArrayList<>();
    EmergencyPlan.Change c = EmergencyPlan.add(list, "0532 123 45 67");
    assertTrue(c.ok);
    assertTrue(c.message.contains("0, 532, 123, 45, 67"));
    c = EmergencyPlan.add(c.contacts, "+90 532 123 45 67");
    assertFalse(c.ok);
    assertTrue(c.message.contains("zaten"));
    c = EmergencyPlan.add(c.contacts, "0533 000 00 01");
    c = EmergencyPlan.add(c.contacts, "0533 000 00 02");
    assertEquals(3, c.contacts.size());
    EmergencyPlan.Change full = EmergencyPlan.add(c.contacts, "0533 000 00 03");
    assertFalse(full.ok);
    assertTrue(full.message.contains("En fazla 3"));
    EmergencyPlan.Change bad = EmergencyPlan.add(c.contacts, "112");
    assertFalse(bad.ok);
    assertEquals(3, bad.contacts.size());

    String stored = EmergencyPlan.serialize(c.contacts);
    assertEquals(c.contacts, EmergencyPlan.parseStored(stored));
    assertEquals(
        Arrays.asList("+905321234567"),
        EmergencyPlan.parseStored("+905321234567|junk|+905321234567"));
    assertTrue(EmergencyPlan.parseStored(null).isEmpty());

    EmergencyPlan.Change removed = EmergencyPlan.remove(c.contacts, "+905321234567");
    assertTrue(removed.ok);
    assertEquals(2, removed.contacts.size());
    assertFalse(EmergencyPlan.remove(removed.contacts, "+905321234567").ok);

    assertTrue(EmergencyPlan.listSpeech(new ArrayList<>()).startsWith("Kayıtlı acil kişi yok"));
    String spoken = EmergencyPlan.listSpeech(removed.contacts);
    assertTrue(spoken.contains("birinci, 0, 533, 000, 00, 01"));
    assertTrue(spoken.contains("ikinci, 0, 533, 000, 00, 02"));
  }

  @Test
  public void countdownAndConfirmationFollowTheProfile() {
    EmergencyPlan.Reason manual = EmergencyPlan.Reason.MANUAL_SOS;
    EmergencyPlan.Reason fall = EmergencyPlan.Reason.FALL_CONFIRMED;
    assertTrue(EmergencyPlan.requiresConfirmation(UserProfile.CHILD, manual));
    assertTrue(EmergencyPlan.requiresConfirmation(UserProfile.SENIOR, manual));
    assertFalse(EmergencyPlan.requiresConfirmation(UserProfile.STANDARD, manual));
    // A fallen user may be unable to answer: never wait for a confirmation.
    for (UserProfile p : UserProfile.values()) {
      assertFalse(EmergencyPlan.requiresConfirmation(p, fall));
      assertFalse(EmergencyPlan.requiresConfirmation(p, EmergencyPlan.Reason.BRACELET_SOS));
      assertTrue(EmergencyPlan.countdownSeconds(p, fall) >= 5);
    }
    assertEquals(0, EmergencyPlan.countdownSeconds(UserProfile.SENIOR, manual));
    assertEquals(5, EmergencyPlan.countdownSeconds(UserProfile.STANDARD, manual));
    assertEquals(3, EmergencyPlan.countdownSeconds(UserProfile.EXPERT, manual));
    assertEquals(10, EmergencyPlan.countdownSeconds(UserProfile.SENIOR, fall));
    // Nobody can be asked in the dark: then there is always time to cancel, as after the wristband's SOS.
    for (UserProfile p : UserProfile.values())
      for (EmergencyPlan.Reason r : EmergencyPlan.Reason.values()) {
        assertTrue(p + " " + r, EmergencyPlan.countdownSeconds(p, r, false) >= 3);
        assertEquals(EmergencyPlan.countdownSeconds(p, r), EmergencyPlan.countdownSeconds(p, r, true));
      }
    assertEquals(8, EmergencyPlan.countdownSeconds(UserProfile.SENIOR, manual, false));
    assertEquals(5, EmergencyPlan.countdownSeconds(UserProfile.CHILD, manual, false));
    assertTrue(
        EmergencyPlan.countdownSeconds(UserProfile.SENIOR, fall)
            > EmergencyPlan.countdownSeconds(UserProfile.EXPERT, fall));
    String speech =
        EmergencyPlan.countdownSpeech(8, EmergencyPlan.Channel.SMS, 2, fall);
    assertTrue(speech.startsWith("Düşme algılandı. 8 saniye içinde 2 acil kişiye SMS"));
    assertTrue(speech.contains("iptal de"));
    assertEquals(
        "Acil mesaj için paylaşım ekranı açılıyor.",
        EmergencyPlan.countdownSpeech(0, EmergencyPlan.Channel.SHARE_SHEET, 0, manual));
    assertTrue(
        EmergencyPlan.countdownSpeech(5, EmergencyPlan.Channel.SMS, 1, EmergencyPlan.Reason.BRACELET_SOS)
            .startsWith("Bileklikten acil yardım istendi. 5 saniye"));
  }

  @Test
  public void composesTurkishMessageWithLocationAgeAccuracyBatteryAndTime() {
    EmergencyPlan.Fix fix = new EmergencyPlan.Fix(41.0082, 28.9784, 12.4f, 120_000L);
    String msg =
        EmergencyPlan.compose(EmergencyPlan.Reason.FALL_CONFIRMED, fix, 45, 14, 5);
    assertTrue(msg.startsWith("ACİL DURUM (REHBER): Bileklik düşme algıladı"));
    assertTrue(msg.contains("https://maps.google.com/?q=41.008200,28.978400"));
    assertTrue(msg.contains("doğruluk yaklaşık 12 m"));
    assertTrue(msg.contains("2 dk önce"));
    assertTrue(msg.contains("Telefon pili %45."));
    assertTrue(msg.endsWith("Saat 14:05."));
    assertTrue(msg.contains("112"));

    String manual =
        EmergencyPlan.compose(EmergencyPlan.Reason.MANUAL_SOS, null, -1, 9, 30);
    assertTrue(manual.contains("Kullanıcı acil yardım istedi"));
    assertTrue(manual.contains("Konum alınamadı."));
    assertFalse(manual.contains("pili"));

    String stale =
        EmergencyPlan.compose(
            EmergencyPlan.Reason.MANUAL_SOS,
            new EmergencyPlan.Fix(39.9, 32.8, Float.NaN, 3 * 3_600_000L),
            80,
            8,
            0);
    assertTrue(stale.contains("3 sa önce, eski olabilir"));
    assertFalse(stale.contains("doğruluk"));
    assertEquals("az önce", EmergencyPlan.agePhrase(5_000L));
    assertEquals("", EmergencyPlan.agePhrase(-1L));
  }

  @Test
  public void picksTheBetterFix() {
    EmergencyPlan.Fix fresh = new EmergencyPlan.Fix(41, 29, 50f, 5_000L);
    EmergencyPlan.Fix accurate = new EmergencyPlan.Fix(41, 29, 8f, 20_000L);
    EmergencyPlan.Fix old = new EmergencyPlan.Fix(41, 29, 5f, 900_000L);
    assertSame(accurate, EmergencyPlan.Fix.better(fresh, accurate));
    assertSame(fresh, EmergencyPlan.Fix.better(old, fresh));
    assertSame(fresh, EmergencyPlan.Fix.better(null, fresh));
    assertNull(EmergencyPlan.Fix.better(null, new EmergencyPlan.Fix(Double.NaN, 0, 1f, 0)));
  }

  @Test
  public void choosesSmsOnlyWhenContactsPermissionAndTelephonyExist() {
    assertEquals(EmergencyPlan.Channel.SMS, EmergencyPlan.channel(2, true, true));
    assertEquals(EmergencyPlan.Channel.SHARE_SHEET, EmergencyPlan.channel(0, true, true));
    assertEquals(EmergencyPlan.Channel.SHARE_SHEET, EmergencyPlan.channel(2, false, true));
    assertEquals(EmergencyPlan.Channel.SHARE_SHEET, EmergencyPlan.channel(2, true, false));
    assertTrue(EmergencyPlan.fallbackSpeech(0, true, true).contains("acil kişi ekle"));
    assertTrue(EmergencyPlan.fallbackSpeech(1, false, true).contains("SMS izni"));
    assertTrue(EmergencyPlan.fallbackSpeech(1, true, false).contains("SIM"));
    assertEquals("", EmergencyPlan.fallbackSpeech(1, true, true));
  }

  @Test
  public void gateMergesDuplicatesLetsAFallThroughAndRateLimits() {
    EmergencyPlan.Gate g = new EmergencyPlan.Gate();
    long t = 1_000_000L;
    assertEquals(EmergencyPlan.Decision.ALLOW, g.check(EmergencyPlan.Reason.MANUAL_SOS, t));
    g.recordSent(EmergencyPlan.Reason.MANUAL_SOS, t);
    assertEquals(
        EmergencyPlan.Decision.DUPLICATE, g.check(EmergencyPlan.Reason.BRACELET_SOS, t + 10_000));
    assertEquals(
        EmergencyPlan.Decision.ALLOW, g.check(EmergencyPlan.Reason.FALL_CONFIRMED, t + 10_000));
    g.recordSent(EmergencyPlan.Reason.FALL_CONFIRMED, t + 10_000);
    assertEquals(
        EmergencyPlan.Decision.DUPLICATE, g.check(EmergencyPlan.Reason.FALL_CONFIRMED, t + 20_000));
    assertEquals(EmergencyPlan.Decision.ALLOW, g.check(EmergencyPlan.Reason.MANUAL_SOS, t + 80_000));
    for (int i = 0; i < 3; i++) g.recordSent(EmergencyPlan.Reason.MANUAL_SOS, t + 100_000 + i * 70_000);
    assertEquals(
        EmergencyPlan.Decision.RATE_LIMITED, g.check(EmergencyPlan.Reason.MANUAL_SOS, t + 400_000));
    // An hour later the budget is back.
    assertEquals(
        EmergencyPlan.Decision.ALLOW, g.check(EmergencyPlan.Reason.MANUAL_SOS, t + 4_000_000));
    assertTrue(EmergencyPlan.Gate.speech(EmergencyPlan.Decision.DUPLICATE).contains("az önce"));
    assertEquals("", EmergencyPlan.Gate.speech(EmergencyPlan.Decision.ALLOW));
  }

  @Test
  public void gateKeepsASendOnlyWhenSomethingWentOut() {
    EmergencyPlan.Gate g = new EmergencyPlan.Gate();
    long t = 1_000_000L;
    // Provisional record at dispatch: a repeated trigger while SMS is in flight is merged.
    long token = g.begin(EmergencyPlan.Reason.FALL_CONFIRMED, t);
    assertEquals(
        EmergencyPlan.Decision.DUPLICATE, g.check(EmergencyPlan.Reason.FALL_CONFIRMED, t + 2_000));
    // No SMS part succeeded: the record is dropped so a retry within the minute is allowed.
    g.settle(token, false);
    assertEquals(
        EmergencyPlan.Decision.ALLOW, g.check(EmergencyPlan.Reason.FALL_CONFIRMED, t + 5_000));
    // At least one part went out: the record stays.
    long sent = g.begin(EmergencyPlan.Reason.MANUAL_SOS, t + 6_000);
    g.settle(sent, true);
    assertEquals(
        EmergencyPlan.Decision.DUPLICATE, g.check(EmergencyPlan.Reason.MANUAL_SOS, t + 10_000));
    // Settling an unknown token changes nothing.
    g.settle(42L, false);
    assertEquals(
        EmergencyPlan.Decision.DUPLICATE, g.check(EmergencyPlan.Reason.MANUAL_SOS, t + 10_000));
  }

  @Test
  public void gateSurvivesActivityRecreationButNotAReboot() {
    EmergencyPlan.Gate g = new EmergencyPlan.Gate();
    long t = 5_000_000L;
    g.recordSent(EmergencyPlan.Reason.MANUAL_SOS, t - 4_000_000L); // over an hour ago
    for (int i = 0; i < 4; i++) g.recordSent(EmergencyPlan.Reason.MANUAL_SOS, t - 600_000L + i * 70_000L);
    g.recordSent(EmergencyPlan.Reason.FALL_CONFIRMED, t);
    String stored = g.serialize(7L);

    EmergencyPlan.Gate same = EmergencyPlan.Gate.restore(stored, 7L, t + 10_000L);
    assertEquals(
        EmergencyPlan.Decision.DUPLICATE, same.check(EmergencyPlan.Reason.FALL_CONFIRMED, t + 10_000L));
    assertEquals(
        EmergencyPlan.Decision.RATE_LIMITED, same.check(EmergencyPlan.Reason.MANUAL_SOS, t + 70_000L));
    assertEquals(5, same.count(t + 10_000L));

    // Another boot (elapsed-realtime restarted): old entries are meaningless and dropped.
    EmergencyPlan.Gate rebooted = EmergencyPlan.Gate.restore(stored, 8L, t + 10_000L);
    assertEquals(0, rebooted.count(t + 10_000L));
    // Entries "in the future" are dropped even when the boot id is unknown.
    assertEquals(0, EmergencyPlan.Gate.restore(stored, -1L, 1_000L).count(1_000L));
    // Corrupt or empty storage gives an empty gate, never a crash.
    assertEquals(0, EmergencyPlan.Gate.restore("x;1,a;;", 7L, t).count(t));
    assertEquals(0, EmergencyPlan.Gate.restore(null, 7L, t).count(t));
    assertEquals(0, EmergencyPlan.Gate.restore("", 7L, t).count(t));
  }

  @Test
  public void braceletStopCancelsUnlessItEchoesThePhonesOwnStop() {
    long never = Long.MAX_VALUE;
    assertTrue(EmergencyPlan.braceletEventCancels(Protocol.EVT_FALL_CANCELLED, 0L));
    // Physical STOP on the bracelet: the wearer's cancel (after FALL_CONFIRMED the firmware
    // reports only STOPPED, because its own pre-alarm is already over).
    assertTrue(EmergencyPlan.braceletEventCancels(Protocol.EVT_STOPPED, never));
    assertTrue(
        EmergencyPlan.braceletEventCancels(
            Protocol.EVT_STOPPED, EmergencyPlan.STOP_ECHO_WINDOW_MS + 1));
    // The PoC firmware also reports STOPPED for the phone's own stop (StopEchoTest).
    assertFalse(EmergencyPlan.braceletEventCancels(Protocol.EVT_STOPPED, 300L));
    assertFalse(EmergencyPlan.braceletEventCancels(Protocol.EVT_STATUS, never));
    assertFalse(EmergencyPlan.braceletEventCancels(Protocol.EVT_LINK_LOST, never));
  }

  @Test
  public void backgroundFailureIsSpokenAndExplained() {
    String noPerm = EmergencyPlan.backgroundFailureSpeech(2, false, true);
    assertTrue(noPerm.startsWith("Acil mesaj otomatik gönderilemedi"));
    assertTrue(noPerm.contains("SMS izni"));
    assertTrue(noPerm.contains("bildirim"));
    assertTrue(noPerm.contains("112"));
    assertTrue(EmergencyPlan.backgroundFailureSpeech(0, true, true).contains("acil kişi"));
    assertTrue(EmergencyPlan.backgroundFailureSpeech(1, true, false).contains("SIM"));
    assertTrue(EmergencyPlan.backgroundFailureSpeech(1, true, true).contains("SMS gönderilemedi"));
    String limited = EmergencyPlan.backgroundRateLimitedSpeech();
    assertTrue(limited.contains("çok sayıda"));
    assertTrue(limited.contains("bildirim"));
    assertTrue(limited.contains("112"));
  }

  @Test
  public void countdownSessionCancelsUpgradesAndNeverExtends() {
    EmergencyPlan.Session s = new EmergencyPlan.Session(EmergencyPlan.Reason.MANUAL_SOS, 0L, 5);
    assertEquals(5, s.secondsLeft(0L));
    assertEquals(3, s.secondsLeft(2_500L));
    assertFalse(s.due(4_999L));
    assertTrue(s.upgrade(EmergencyPlan.Reason.FALL_CONFIRMED, 1_000L, 10));
    assertEquals(EmergencyPlan.Reason.FALL_CONFIRMED, s.reason());
    assertTrue(s.due(5_000L)); // the earlier deadline is kept
    assertFalse(s.upgrade(EmergencyPlan.Reason.MANUAL_SOS, 1_000L, 1));
    s.markDispatched();
    assertFalse(s.isActive());
    assertFalse(s.cancel());

    EmergencyPlan.Session c = new EmergencyPlan.Session(EmergencyPlan.Reason.FALL_CONFIRMED, 0L, 8);
    assertTrue(c.cancel());
    assertFalse(c.due(60_000L));
    // "İptal …" at the last moment: nothing goes out until the sentence is decided, and never earlier.
    EmergencyPlan.Session held = new EmergencyPlan.Session(EmergencyPlan.Reason.MANUAL_SOS, 0L, 3);
    held.hold(2_900L, VoiceTurn.DECIDED_MS);
    assertFalse(held.due(2_900L + VoiceTurn.WORDS_MS + VoiceTurn.ANSWER_MS));
    assertTrue("\"iptal etme\" lets it go on", held.due(2_900L + VoiceTurn.DECIDED_MS));
    EmergencyPlan.Session longer = new EmergencyPlan.Session(EmergencyPlan.Reason.FALL_CONFIRMED, 0L, 30);
    longer.hold(1_000L, VoiceTurn.DECIDED_MS);
    assertEquals(29, longer.secondsLeft(1_000L));
    longer.cancel();
    longer.hold(1_000L, VoiceTurn.DECIDED_MS);
    assertFalse(longer.isActive());
    EmergencyPlan.Session now = new EmergencyPlan.Session(EmergencyPlan.Reason.MANUAL_SOS, 0L, 5);
    now.sendNow(100L);
    assertTrue(now.due(100L));
  }

  /** "İptal" that never ends (a television goes on talking) delays the message once, by 5 s at most. */
  @Test
  public void aCountdownIsHeldOnceAndNotForLong() {
    for (int every : new int[] {50, 300, 700, 2_000, 4_900}) {
      EmergencyPlan.Session s = new EmergencyPlan.Session(EmergencyPlan.Reason.MANUAL_SOS, 0L, 3);
      long at = 0;
      while (!s.due(at) && at < 3_600_000L) s.hold(at += every, VoiceTurn.DECIDED_MS);
      assertTrue(every + " ms: sent after " + at, at <= 8_000L + every);
    }
    // A fall that takes the countdown over brings no second extension.
    EmergencyPlan.Session s = new EmergencyPlan.Session(EmergencyPlan.Reason.MANUAL_SOS, 0L, 5);
    s.hold(4_000L, VoiceTurn.DECIDED_MS);
    s.upgrade(EmergencyPlan.Reason.FALL_CONFIRMED, 6_000L, 8);
    s.hold(8_000L, VoiceTurn.DECIDED_MS);
    assertTrue(s.due(10_000L));
  }

  @Test
  public void deliveryReportSummarisesPartResults() {
    List<String> nums = Arrays.asList("+905321234567", "+905330000001", "+905330000002");
    EmergencyPlan.Delivery d = new EmergencyPlan.Delivery(nums, 2);
    d.onPart(0, true);
    d.onPart(0, true);
    d.onPart(1, true);
    d.onPart(1, false);
    assertFalse(d.isComplete());
    d.markFailed(2);
    assertTrue(d.isComplete());
    assertEquals(1, d.sentCount());
    assertEquals(2, d.failedCount());
    assertEquals(Arrays.asList("+905330000001", "+905330000002"), d.failedNumbers());
    String s = d.summary(false);
    assertTrue(s.startsWith("Acil SMS 1 kişiye gönderildi. 2 kişiye gönderilemedi."));
    assertTrue(s.contains("112'yi ara"));

    EmergencyPlan.Delivery none = new EmergencyPlan.Delivery(nums.subList(0, 1), 1);
    none.onPart(0, false);
    assertTrue(none.noneSent());
    assertTrue(none.summary(false).startsWith("Acil SMS gönderilemedi"));

    EmergencyPlan.Delivery slow = new EmergencyPlan.Delivery(nums.subList(0, 2), 1);
    slow.onPart(0, true);
    slow.onPart(7, true); // ignored
    assertEquals(1, slow.unknownCount());
    assertTrue(slow.summary(true).contains("1 kişi için şebekeden sonuç gelmedi"));
  }

  @Test
  public void countdownFollowsTheAccessibilityTimeoutOnlyAfterAFall() {
    EmergencyPlan.Reason fall = EmergencyPlan.Reason.FALL_CONFIRMED;
    assertEquals(8, EmergencyPlan.accessibleCountdown(fall, 8, 5000)); // the setting's default
    assertEquals(8, EmergencyPlan.accessibleCountdown(fall, 8, 2000)); // never shorter
    assertEquals(20, EmergencyPlan.accessibleCountdown(fall, 8, 19_001));
    assertEquals(
        EmergencyPlan.MAX_ACCESSIBLE_COUNTDOWN_S, EmergencyPlan.accessibleCountdown(fall, 8, 120_000));
    assertEquals(0, EmergencyPlan.accessibleCountdown(fall, 0, 120_000));
    // A deliberate SOS (button, voice, bracelet chord) is never delayed.
    for (EmergencyPlan.Reason r :
        new EmergencyPlan.Reason[] {EmergencyPlan.Reason.MANUAL_SOS, EmergencyPlan.Reason.BRACELET_SOS}) {
      assertEquals(r.name(), 5, EmergencyPlan.accessibleCountdown(r, 5, 120_000));
      assertEquals(r.name(), 3, EmergencyPlan.accessibleCountdown(r, 3, 30_000));
    }
  }
}
