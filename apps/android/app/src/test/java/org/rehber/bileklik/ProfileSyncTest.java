package org.rehber.bileklik;

import static org.junit.Assert.*;

import org.junit.Test;

/** The wristband gets the profile as soon as it can, but not while a fall may be counted down there. */
public class ProfileSyncTest {
  private static final int OLD = Protocol.PROFILE_STANDARD, NEW = Protocol.PROFILE_SENIOR;
  private final ProfileSync sync = new ProfileSync();
  private int sequence = 7;

  private static byte[] event(int id, int sequence, int result) {
    return new byte[] {1, (byte) id, (byte) sequence, 0, 0, 0, (byte) result, 0};
  }

  /** Sends when it is time, as the main screen does; true when it was. */
  private boolean send(int wanted, int known, long now) {
    if (sync.waitMs(wanted, known, now, false) > 0) return false;
    sync.sent(now);
    sync.written(Protocol.command(wanted, ++sequence));
    return true;
  }

  @Test
  public void aChangedProfileGoesAtOnceUntilItIsAcknowledged() {
    sync.connected(1_000);
    assertTrue(send(NEW, OLD, 1_000));
    assertEquals(-1, sync.acknowledged());
    assertEquals(ProfileSync.RETRY_MS, sync.waitMs(NEW, OLD, 1_000, false));
    // The connection broke off before the answer: again at once, however often that happens.
    for (long now = 10_000; now < 100_000; now += 10_000) {
      sync.connected(now);
      assertTrue(send(NEW, OLD, now));
    }
    sync.received(event(Protocol.EVT_ACK, sequence - 1, 0), 100_000);
    assertEquals("the answer to another command", -1, sync.acknowledged());
    sync.received(event(Protocol.EVT_ACK, sequence, 0), 100_000);
    assertEquals(NEW, sync.acknowledged());
    assertEquals("once", -1, sync.acknowledged());
    assertEquals("just sent, not repeated", ProfileSync.NEVER, sync.waitMs(NEW, NEW, 100_000, false));
    sync.changed(200_000);
    assertTrue(send(OLD, NEW, 200_000));
  }

  @Test
  public void withoutAnAnswerItIsNotRepeatedForEver() {
    sync.connected(0);
    int sent = 0;
    for (long now = 0; now < 600_000; now += 1_000) if (send(NEW, OLD, now)) sent++;
    assertEquals(ProfileSync.TRIES, sent);
    sync.connected(600_000);
    assertTrue(send(NEW, OLD, 600_000));
    // Software that does not know the command says so.
    sync.received(event(Protocol.EVT_ACK, sequence, 1), 600_100);
    assertEquals(-1, sync.acknowledged());
    assertEquals(ProfileSync.NEVER, sync.waitMs(NEW, OLD, 700_000, false));
  }

  /** What it has is only repeated in case it was reset; meanwhile a fall that the phone does not know of can end. */
  @Test
  public void theOneItHasIsRepeatedLaterAndOnce() {
    sync.connected(1_000);
    assertEquals(ProfileSync.FALL_MS, sync.waitMs(NEW, NEW, 1_000, false));
    boolean sent = false;
    for (long now = 1_000; now <= 1_000 + ProfileSync.FALL_MS; now += 1_000) {
      if (now % 30_000 == 0) sync.connected(now); // a link that never holds for 45 s
      sent = send(NEW, NEW, now);
    }
    assertTrue(sent);
    assertEquals(ProfileSync.NEVER, sync.waitMs(NEW, NEW, 90_000, false));
    // settle 1.5 s, stillness within 10 s, countdown 30 s (FallDetector.h)
    assertTrue(ProfileSync.FALL_MS >= 1_500 + 10_000 + 30_000);
  }

  @Test
  public void nothingGoesIntoAnAlarm() {
    long now = 100_000;
    for (int id : new int[] {Protocol.EVT_FALL_SUSPECTED, Protocol.EVT_FALL_CONFIRMED, Protocol.EVT_SOS_TRIGGERED}) {
      sync.received(event(id, 1, 0), now);
      sync.connected(now + 5_000); // a new connection or a new screen does not forget it
      assertEquals(ProfileSync.FALL_MS - 5_000, sync.waitMs(NEW, OLD, now + 5_000, false));
      now += ProfileSync.FALL_MS;
      assertEquals(0, sync.waitMs(NEW, OLD, now, false));
    }
    for (int id : new int[] {Protocol.EVT_STATUS, Protocol.EVT_ACK, Protocol.EVT_STOPPED, Protocol.EVT_FALL_CANCELLED}) {
      sync.received(event(id, 1, 0), now);
      assertEquals(0, sync.waitMs(NEW, OLD, now, false));
    }
    assertTrue("a countdown on the phone", sync.waitMs(NEW, OLD, now, true) > 0);
  }

  /** One place sends it, and that one asks first; every packet and event passes by here. */
  @Test
  public void nothingSendsItPastTheWait() throws Exception {
    String main = source("MainActivity"), link = source("BleLink");
    assertEquals(2, main.split("commandForProfile\\(", -1).length);
    assertTrue(main.contains("if (wait <= 0) {\n          ble.send(wanted);"));
    assertTrue(main.contains("ble.profileSync().connected(SystemClock.elapsedRealtime());"));
    assertTrue(link.contains("profileSync.received(copy, lastReceive);"));
    assertTrue(link.contains("profileSync.written(packet);"));
  }

  private static String source(String name) throws Exception {
    return new String(
        java.nio.file.Files.readAllBytes(java.nio.file.Paths.get("src/main/java/org/rehber/bileklik/" + name + ".java")),
        java.nio.charset.StandardCharsets.UTF_8);
  }
}
