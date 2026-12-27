package org.rehber.bileklik;

import static org.junit.Assert.*;

import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Paths;
import org.junit.Test;

/**
 * A wristband that borrows the phone's position keeps its Bluetooth off between walks
 * (docs/architecture/YOL_TARIFI.md §5): the phone waits for it, and its going is no alarm.
 */
public class BandRestTest {
  private static final int TIMEOUT = 8, BY_THE_BAND = 19;

  private static byte[] wants(int result) {
    byte[] p = {1, (byte) Protocol.EVT_LOCATION_WANTED, 3, 0, 0, 0, (byte) result, 0};
    p[7] = Protocol.crc(p, 7);
    return p;
  }

  private static String read(String file) throws Exception {
    return new String(Files.readAllBytes(Paths.get("src/main/java/org/rehber/bileklik/" + file)), StandardCharsets.UTF_8);
  }

  @Test
  public void theEndOfAWalkIsNoLoss() {
    BandRest r = new BandRest();
    r.linked(true);
    assertTrue("it never asked, e.g. after the setup", r.normalEnd(TIMEOUT, 1_000));
    r.received(wants(1), 1_000);
    assertFalse("in the middle of a walk", r.normalEnd(TIMEOUT, 21_000));
    assertTrue("the wristband itself closed it", r.normalEnd(BY_THE_BAND, 21_000));
    r.received(wants(0), 30_000);
    assertTrue("it let go, then its radio went off", r.normalEnd(TIMEOUT, 31_000));
    r.received(wants(1), 40_000);
    assertFalse(r.resting(99_999));
    assertTrue("a minute without asking", r.resting(100_000));
  }

  @Test
  public void anotherWristbandsLossIsStillSaid() {
    BandRest r = new BandRest();
    assertFalse(r.normalEnd(BY_THE_BAND, 0));
    r.linked(false);
    r.received(wants(0), 1_000);
    for (int status : new int[] {0, TIMEOUT, BY_THE_BAND, 133}) assertFalse(r.normalEnd(status, 2_000));
    assertFalse(r.resting(2_000));
    // A new link knows nothing of the walk before.
    r.linked(true);
    r.received(wants(1), 3_000);
    r.linked(true);
    assertTrue(r.resting(3_100));
  }

  /** Both speech paths look for "kesildi"; the words for a normal end must not have it. */
  @Test
  public void theWordsForItAreNotSpoken() throws Exception {
    for (String s : new String[] {BandRest.CLOSED, BandRest.NOT_REACHED}) {
      assertFalse(s, s.contains("kesildi"));
      assertNull(HeadlessPolicy.linkLostSpeech(HeadlessPolicy.Driver.SERVICE, s, true));
    }
    assertTrue(read("MainActivity.java").contains("message.contains(\"kesildi\")"));
    // The silence check speaks too: not about a wristband that rests.
    assertTrue(read("MainActivity.java").contains("if (!rests) say(\"Bileklikten yanıt yok. Yeniden bağlan.\");"));
    assertTrue(read("RehberLinkService.java").contains("if (!rests)"));
  }

  @Test
  public void itIsWaitedForOnceAndOnlyInBackgroundMode() {
    long ok = BackgroundPolicy.RECONNECT_EVERY_MS;
    assertTrue(BandPresence.shouldWait(true, false, false, true, ok));
    assertTrue("it has never come", BandPresence.shouldWait(true, false, false, true, Long.MAX_VALUE));
    assertFalse("without the service the process may end any moment", BandPresence.shouldWait(false, false, false, true, ok));
    assertFalse("linked", BandPresence.shouldWait(true, true, false, true, ok));
    assertFalse("waiting, connecting or scanning", BandPresence.shouldWait(true, false, true, true, ok));
    assertFalse("a wristband with Bluetooth always on keeps its own rule", BandPresence.shouldWait(true, false, false, false, ok));
    assertFalse("a pairing that is broken must not go round and round", BandPresence.shouldWait(true, false, false, true, ok - 1));
  }

  /**
   * While nothing is linked the phone sleeps: the waiting begins before the wake lock goes, and a
   * link that comes in the sleep keeps the phone awake until it is up or waited for again.
   */
  @Test
  public void thePhoneFallsAsleepOnlyWhileItWaits() throws Exception {
    assertTrue(BleLink.AWAKE_MS > BackgroundPolicy.RECONNECT_EVERY_MS + 2 * 2_000);
    for (String file : new String[] {"MainActivity.java", "RehberLinkService.java"}) {
      String s = read(file);
      String pulse = s.substring(s.indexOf("private final Runnable pulse ="));
      int beat = pulse.indexOf("send(Protocol.HEARTBEAT)"), wait = pulse.indexOf("waitForBand("),
          sleep = pulse.indexOf(file.startsWith("Main") ? "RehberLinkService.update(" : "refreshOwnState()");
      assertTrue(file, beat > 0 && beat < wait && wait < sleep);
    }
    String link = read("BleLink.java");
    String wait = link.substring(link.indexOf("boolean awaitAddress("), link.indexOf("public String connectedAddress()"));
    assertTrue("only a wristband that is paired: no pairing question in the pocket", wait.contains("BOND_BONDED"));
    assertTrue(wait.contains("connectGatt(context, true, callback, BluetoothDevice.TRANSPORT_LE)"));
    assertFalse("no scan", wait.contains("startScan"));
    assertFalse("no end", wait.contains("postDelayed"));
    assertTrue("switching Bluetooth off loses it silently", link.contains("BluetoothAdapter.ACTION_STATE_CHANGED"));
  }
}
