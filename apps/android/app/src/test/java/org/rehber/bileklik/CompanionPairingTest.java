package org.rehber.bileklik;

import static org.junit.Assert.*;

import java.util.ArrayList;
import java.util.List;
import org.junit.Before;
import org.junit.Test;

/** Optional CompanionDeviceManager pairing: request plan per Android version, presence decisions. */
public class CompanionPairingTest {
  @Before
  public void reset() {
    BandPresence.resetForTest();
  }

  @Test
  public void android16PresenceEventsMapToNearAndAway() {
    // DevicePresenceEvent: BLE appeared / disappeared, Bluetooth connected / disconnected.
    assertEquals(Boolean.TRUE, CompanionPairing.presenceNear(0));
    assertEquals(Boolean.FALSE, CompanionPairing.presenceNear(1));
    assertEquals(Boolean.TRUE, CompanionPairing.presenceNear(2));
    assertEquals(Boolean.FALSE, CompanionPairing.presenceNear(3));
    // Self-managed, UUID and unknown events are not about the band.
    for (int e : new int[] {4, 5, 6, 7, -1, 99}) assertNull(CompanionPairing.presenceNear(e));
    assertEquals(36, CompanionPairing.PRESENCE_REQUEST_MIN_SDK);
    assertTrue(CompanionPairing.PRESENCE_REQUEST_MIN_SDK > CompanionPairing.PRESENCE_MIN_SDK);
  }

  @Test
  public void planPerAndroidVersion() {
    CompanionPairing.Plan p26 = CompanionPairing.plan(26, null);
    assertFalse(p26.watchProfile);
    assertFalse(p26.executorCallbacks);
    assertFalse(p26.observePresence);
    assertFalse(p26.singleDevice);
    assertNull(p26.address);
    assertEquals(Protocol.SERVICE.toString(), p26.serviceUuid);
    assertEquals(CompanionPairing.NAME_REGEX, p26.namePattern);

    CompanionPairing.Plan p31 = CompanionPairing.plan(31, null);
    assertFalse("profile-less on 26–32", p31.watchProfile);
    assertTrue("presence from Android 12", p31.observePresence);
    assertFalse(CompanionPairing.plan(32, null).watchProfile);

    CompanionPairing.Plan p33 = CompanionPairing.plan(33, null);
    assertTrue(p33.watchProfile);
    assertTrue(p33.executorCallbacks);
    assertTrue(p33.observePresence);
    assertTrue(CompanionPairing.plan(35, null).watchProfile);
  }

  @Test
  public void aKnownBandIsOneConfirmation() {
    CompanionPairing.Plan p = CompanionPairing.plan(34, "aa:bb:cc:dd:ee:0f");
    assertTrue(p.singleDevice);
    assertEquals("AA:BB:CC:DD:EE:0F", p.address);
    // A broken saved address falls back to the filtered list, never to "any device".
    CompanionPairing.Plan q = CompanionPairing.plan(34, "not-a-mac");
    assertFalse(q.singleDevice);
    assertNull(q.address);
  }

  @Test
  public void addressesAndNames() {
    assertEquals("AA:BB:CC:DD:EE:FF", CompanionPairing.normalize(" aa:bb:cc:dd:ee:ff "));
    assertNull(CompanionPairing.normalize("AA:BB:CC:DD:EE"));
    assertNull(CompanionPairing.normalize("AA-BB-CC-DD-EE-FF"));
    assertNull(CompanionPairing.normalize(null));
    assertTrue(CompanionPairing.sameBand("aa:bb:cc:dd:ee:ff", "AA:BB:CC:DD:EE:FF"));
    assertFalse(CompanionPairing.sameBand(null, null));
    assertFalse(CompanionPairing.sameBand("AA:BB:CC:DD:EE:FF", "AA:BB:CC:DD:EE:00"));
    for (String n : new String[] {"Rehber Bileklik", "Rehber PoC", "Rehber v03", "rehber", "REHBER BILEKLIK"})
      assertTrue(n, CompanionPairing.nameMatches(n));
    for (String n : new String[] {"Rehberlik", "Mi Band", "", null, "Bileklik Rehber"})
      assertFalse(String.valueOf(n), CompanionPairing.nameMatches(n));
    assertEquals("Rehber • EE:FF", CompanionPairing.shortName("aa:bb:cc:dd:ee:ff"));
  }

  @Test
  public void explanationSaysWhatTheSystemDialogDoes() {
    String old = CompanionPairing.explanation(28);
    assertTrue(old.contains("İsteğe bağlı"));
    assertTrue(old.contains("kurulum ve bağlantı yine çalışır"));
    assertFalse(old.contains("yaklaşınca"));
    assertFalse(old.contains("izin"));
    String s12 = CompanionPairing.explanation(31);
    assertTrue(s12.contains("yaklaşınca"));
    assertFalse(s12.contains("SMS"));
    String s13 = CompanionPairing.explanation(34);
    assertTrue("the watch profile's extra permissions are named", s13.contains("SMS"));
    assertTrue(CompanionPairing.associatedSpeech("aa:bb:cc:dd:ee:ff", 34).startsWith("Rehber • EE:FF"));
    // Says what really happens: in background mode, also once the app is swiped away (the
    // service keeps the link and the fall/SOS handling), until "Durdur".
    assertTrue(CompanionPairing.associatedSpeech("aa:bb:cc:dd:ee:ff", 34).contains("Arka planda çalış açıksa"));
    assertTrue(CompanionPairing.associatedSpeech("aa:bb:cc:dd:ee:ff", 34).contains("uygulama kapatılsa da"));
    assertFalse(CompanionPairing.associatedSpeech("aa:bb:cc:dd:ee:ff", 34).contains("Uygulama kapatılınca bu yapılmaz"));
    assertTrue(CompanionPairing.associatedSpeech("aa:bb:cc:dd:ee:ff", 30).contains("REHBER arka planda açıkken"));
    assertFalse(CompanionPairing.associatedSpeech("aa:bb:cc:dd:ee:ff", 34).contains("kendiliğinden"));
    assertTrue(s12.contains("REHBER arka planda açıkken"));
    assertTrue(CompanionPairing.forgottenSpeech("aa:bb:cc:dd:ee:ff").contains("Kayıtlı bilekliğe bağlan"));
  }

  @Test
  public void presenceReportsAndListener() {
    List<String> seen = new ArrayList<>();
    BandPresence.setListener((a, s) -> seen.add(a + " " + s));
    String band = "aa:bb:cc:dd:ee:ff";
    assertEquals(BandPresence.State.UNKNOWN, BandPresence.state(band));
    BandPresence.report(band, true);
    BandPresence.report("AA:BB:CC:DD:EE:FF", true); // same state: no second event
    BandPresence.report(band, false);
    BandPresence.report("garbage", true);
    assertEquals(BandPresence.State.AWAY, BandPresence.state("AA:BB:CC:DD:EE:FF"));
    assertEquals(2, seen.size());
    assertEquals("AA:BB:CC:DD:EE:FF NEAR", seen.get(0));
    assertEquals("AA:BB:CC:DD:EE:FF AWAY", seen.get(1));
    BandPresence.forget(band);
    assertEquals(BandPresence.State.UNKNOWN, BandPresence.state(band));
  }

  @Test
  public void anOldScreenDoesNotClearANewScreensListener() {
    List<String> seen = new ArrayList<>();
    BandPresence.Listener oldScreen = (a, st) -> seen.add("old");
    BandPresence.Listener newScreen = (a, st) -> seen.add("new");
    BandPresence.setListener(oldScreen);
    BandPresence.setListener(newScreen); // recreated screen registers first …
    BandPresence.clearListener(oldScreen); // … then the old one is destroyed
    assertSame(newScreen, BandPresence.listener());
    BandPresence.report("aa:bb:cc:dd:ee:ff", true);
    assertEquals("[new]", seen.toString());
    BandPresence.clearListener(newScreen);
    assertNull(BandPresence.listener());
  }

  @Test
  public void observingOnlyTheLinkedBandOnAndroid12Plus() {
    assertTrue(BandPresence.observing(31, "AA:BB:CC:DD:EE:FF", "aa:bb:cc:dd:ee:ff"));
    assertFalse(BandPresence.observing(30, "AA:BB:CC:DD:EE:FF", "AA:BB:CC:DD:EE:FF"));
    assertFalse(BandPresence.observing(34, "AA:BB:CC:DD:EE:FF", "11:22:33:44:55:66"));
    assertFalse(BandPresence.observing(34, null, "AA:BB:CC:DD:EE:FF"));
  }

  @Test
  public void reconnectDecisions() {
    BandPresence.State u = BandPresence.State.UNKNOWN, near = BandPresence.State.NEAR, away = BandPresence.State.AWAY;
    // Without presence: the old 30 s rule, unchanged.
    assertFalse(BandPresence.shouldReconnect(true, false, false, true, false, near, 29_999));
    assertTrue(BandPresence.shouldReconnect(true, false, false, true, false, away, 30_000));
    // Observed but nothing reported yet: still the 30 s rule.
    assertFalse(BandPresence.shouldReconnect(true, false, false, true, true, u, 20_000));
    assertTrue(BandPresence.shouldReconnect(true, false, false, true, true, u, 30_000));
    // Away: only a slow safety retry (a missed "appeared" must not strand the band).
    assertFalse(BandPresence.shouldReconnect(true, false, false, true, true, away, 30_000));
    assertFalse(BandPresence.shouldReconnect(true, false, false, true, true, away, BandPresence.AWAY_RETRY_MS - 1));
    assertTrue(BandPresence.shouldReconnect(true, false, false, true, true, away, BandPresence.AWAY_RETRY_MS));
    assertFalse("still never while linked", BandPresence.shouldReconnect(true, true, false, true, true, away, 3_600_000));
    // Near: a quicker retry while the link is still down.
    assertFalse(BandPresence.shouldReconnect(true, false, false, true, true, near, BandPresence.NEAR_RETRY_MS - 1));
    assertTrue(BandPresence.shouldReconnect(true, false, false, true, true, near, BandPresence.NEAR_RETRY_MS));
    // Never in the foreground, while linked, while connecting or without a known band.
    assertFalse(BandPresence.shouldReconnect(false, false, false, true, true, near, 600_000));
    assertFalse(BandPresence.shouldReconnect(true, true, false, true, true, near, 600_000));
    assertFalse(BandPresence.shouldReconnect(true, false, true, true, true, near, 600_000));
    assertFalse(BandPresence.shouldReconnect(true, false, false, false, true, near, 600_000));
    // On "appeared": at once, same guards.
    assertTrue(BandPresence.connectOnAppear(true, false, false, true));
    assertFalse(BandPresence.connectOnAppear(false, false, false, true));
    assertFalse(BandPresence.connectOnAppear(true, true, false, true));
    assertFalse(BandPresence.connectOnAppear(true, false, true, true));
    assertFalse(BandPresence.connectOnAppear(true, false, false, false));
  }
}
