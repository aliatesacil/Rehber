package org.rehber.bileklik;

import static org.junit.Assert.*;

import android.bluetooth.BluetoothDevice;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import org.junit.Test;

/** The phone lends its position to a wristband without a receiver (docs/architecture/YOL_TARIFI.md §5). */
public class PhonePositionTest {
  private static final double LAT = 41.036985, LON = 28.985043;
  private static final double NONE = Double.NaN;

  private static byte[] event(int id, int result) {
    byte[] p = {1, (byte) id, 7, 0, 0, 0, (byte) result, 0};
    p[7] = Protocol.crc(p, 7);
    return p;
  }

  private static String hex(byte[] b) {
    StringBuilder s = new StringBuilder();
    for (byte x : b) s.append(String.format("%02x", x & 255));
    return s.toString();
  }

  private static int u16(byte[] p, int at) {
    return (p[at] & 255) | (p[at + 1] & 255) << 8;
  }

  private static int i32(byte[] p, int at) {
    return u16(p, at) | u16(p, at + 2) << 16;
  }

  private static String read(String file) throws Exception {
    return new String(Files.readAllBytes(Paths.get("src/main/java/org/rehber/bileklik/" + file)), StandardCharsets.UTF_8);
  }

  // ---- Event 17 ----

  @Test
  public void theWristbandAsksAndLetsGo() {
    assertEquals(17, Protocol.EVT_LOCATION_WANTED);
    assertEquals("b87a0004-1e75-4bd0-a6f5-2d7b739a1000", Protocol.LOC.toString());
    assertEquals(1, Protocol.locationWanted(event(17, 1)));
    assertEquals(0, Protocol.locationWanted(event(17, 0)));
    assertEquals("not in the contract", -1, Protocol.locationWanted(event(17, 2)));
    assertEquals(-1, Protocol.locationWanted(event(Protocol.EVT_SETUP_RESULT, 1)));
    byte[] broken = event(17, 1);
    broken[7] ^= 1;
    assertEquals(-1, Protocol.locationWanted(broken));
    assertEquals(-1, Protocol.locationWanted(null));
    assertFalse(EmergencyFlow.isSafetyEvent(Protocol.EVT_LOCATION_WANTED));
    // It comes every 20 s: silent, and it must not push the real events out of the diagnostics.
    assertEquals("", Protocol.describeExtendedEvent(17, 1));
    assertEquals("konum isteği", Protocol.eventName(17));
    Diagnostics.EventLog log = new Diagnostics.EventLog(2);
    log.add(0, Protocol.EVT_FALL_SUSPECTED, 5);
    for (int i = 1; i < 9; i++) log.add(i * 20_000L, Protocol.EVT_LOCATION_WANTED, 1);
    assertEquals(1, log.size());
  }

  // ---- The 18 bytes; the expected ones were made with Python's struct, not with this code ----

  @Test
  public void thePacketHasTheBytesOfTheContract() {
    assertEquals("01033abf75183ec44611530086009b0a04a2", hex(Protocol.position(LAT, LON, 8.3f, 1.34f, 271.5f, 340)));
    assertEquals(
        "south and west, everything else unknown or too large",
        "01005cddd1eb7960dea5ffff00000000ff82",
        hex(Protocol.position(-33.8567844, -151.2152967, 9_000, NONE, NONE, 60_000)));
    assertEquals(
        "0103811a7018800c491101001027000000b6",
        hex(Protocol.position(41.0000001, 29.0, 0.01, 100, 359.96, -5)));
  }

  @Test
  public void roundingNeverMakesThePositionBetterThanItIs() {
    // Accuracy and age go up to the next tenth, the rest to the nearest step.
    assertEquals(42, u16(Protocol.position(LAT, LON, 4.2f, NONE, NONE, 0), 10));
    assertEquals(43, u16(Protocol.position(LAT, LON, 4.21, NONE, NONE, 0), 10));
    assertEquals("0 would read as unknown", 1, u16(Protocol.position(LAT, LON, 0.001, NONE, NONE, 0), 10));
    assertEquals(65_535, u16(Protocol.position(LAT, LON, 6_553.6, NONE, NONE, 0), 10));
    int[][] ages = {{-300, 0}, {0, 0}, {1, 1}, {100, 1}, {101, 2}, {25_400, 254}, {25_401, 255}, {Integer.MAX_VALUE, 255}};
    for (int[] a : ages) assertEquals(a[0] + " ms", a[1], Protocol.position(LAT, LON, 5, NONE, NONE, a[0])[16] & 255);
    assertEquals(255, Protocol.position(LAT, LON, 5, NONE, NONE, Long.MAX_VALUE)[16] & 255);
    byte[] p = Protocol.position(41.00000004, 28.99999996, 5, 1.344, 0.04, 0);
    assertEquals(410_000_000, i32(p, 2));
    assertEquals(290_000_000, i32(p, 6));
    assertEquals(134, u16(p, 12));
    assertEquals(0, u16(p, 14));
    assertEquals(3_599, u16(Protocol.position(LAT, LON, 5, 1, 359.94, 0), 14));
    assertEquals(3_599, u16(Protocol.position(LAT, LON, 5, 1, -0.1, 0), 14));
    p = Protocol.position(-90, 180, 5, NONE, NONE, 0);
    assertEquals(-900_000_000, i32(p, 2));
    assertEquals(1_800_000_000, i32(p, 6));
  }

  @Test
  public void speedAndBearingAreMarkedOnlyWhenTheyAreReal() {
    double[][] cases = { // speed, bearing, flags
      {1.2, 90, 3}, {1.2, NONE, 1}, {NONE, 90, 2}, {0, NONE, 1}, {-1, NONE, 0}, {101, NONE, 0},
      {Double.POSITIVE_INFINITY, Double.NEGATIVE_INFINITY, 0}
    };
    for (double[] c : cases) {
      byte[] p = Protocol.position(LAT, LON, 5, c[0], c[1], 0);
      assertEquals(Arrays.toString(c), (int) c[2], p[1]);
      if ((p[1] & 1) == 0) assertEquals(0, u16(p, 12));
      if ((p[1] & 2) == 0) assertEquals(0, u16(p, 14));
      assertEquals(18, p.length);
      assertEquals(Protocol.crc(p, 17), p[17]);
    }
  }

  @Test
  public void aPositionThatCannotBeTrueIsNotSent() {
    double[][] bad = {
      {NONE, LON, 5}, {LAT, NONE, 5}, {90.1, LON, 5}, {-90.1, LON, 5}, {LAT, 180.1, 5}, {LAT, -180.1, 5},
      {Double.POSITIVE_INFINITY, LON, 5}, {0, 0, 5}, {1e-9, -1e-9, 5}, // nobody walks in the Gulf of Guinea
      {LAT, LON, NONE}, {LAT, LON, 0}, {LAT, LON, -1}, {LAT, LON, Double.POSITIVE_INFINITY}
    };
    for (double[] b : bad) assertNull(Arrays.toString(b), Protocol.position(b[0], b[1], b[2], 1, 90, 0));
    assertNotNull("on the equator", Protocol.position(0, LON, 5, NONE, NONE, 0));
  }

  // ---- When it is read and which one goes ----

  private static PositionFeed.Fix fix(String from, double lat, float accuracy, long at) {
    return new PositionFeed.Fix(from, lat, LON, accuracy, NONE, NONE, NONE, false, at);
  }

  private static int lat(byte[] p) {
    return i32(p, 2);
  }

  @Test
  public void theLeaseIsRenewedAndRunsOut() {
    PositionFeed f = new PositionFeed();
    assertFalse("nobody asked", f.active(0));
    f.wanted(true, 1_000);
    assertTrue(f.active(60_999));
    assertFalse("a minute without a word from the wristband", f.active(61_000));
    f.wanted(true, 70_000);
    f.wanted(true, 90_000); // every 20 s
    assertTrue(f.active(149_999));
    f.wanted(false, 100_000);
    assertFalse(f.active(100_000));
    f.wanted(true, 110_000);
    f.stop(); // the link is gone
    assertFalse(f.active(110_001));
  }

  @Test
  public void nothingGoesOutOrStaysUnlessTheWristbandWantsIt() {
    PositionFeed f = new PositionFeed();
    f.add(fix("gps", LAT, 5, 900), 1_000);
    assertNull(f.due(1_000));
    f.wanted(true, 1_100);
    assertNull("read before it was asked for", f.due(1_100));
    f.add(fix("gps", LAT, 5, 1_200), 1_200);
    f.wanted(false, 1_300);
    assertNull(f.due(1_300));
    f.wanted(true, 1_400);
    assertNull("forgotten when it was let go", f.due(1_400));
    f.add(fix("gps", LAT, 5, 1_500), 1_500);
    f.wanted(true, 1_600);
    assertNotNull("a renewal forgets nothing", f.due(1_600));
    f.add(fix("gps", LAT, 5, 61_599), 61_599);
    assertNull("the lease has run out", f.due(61_600));
  }

  @Test
  public void onceASecondAndEachPositionOnlyOnce() {
    PositionFeed f = new PositionFeed();
    f.wanted(true, 0);
    int sent = 0;
    // Receivers are not punctual: 1 Hz with some jitter must not become 0.5 Hz.
    for (int i = 1; i <= 20; i++) {
      long at = i * 1_000L + (i % 2 == 0 ? -80 : 80);
      f.add(fix("gps", LAT + i * 1e-5, 5, at), at);
      if (f.due(at) != null) sent++;
      assertNull("the same one again", f.due(at + 900));
    }
    assertEquals(20, sent);
    // A burst: only its newest, and the next one when its second has come.
    for (int i = 0; i < 5; i++) f.add(fix("gps", 41.1 + i, 5, 30_000 + i * 100), 30_000 + i * 100);
    assertEquals(451_000_000, lat(f.due(30_400)));
    f.add(fix("gps", 46.1, 5, 30_500), 30_500);
    assertNull(f.due(30_500));
    assertEquals(461_000_000, lat(f.due(31_400)));
    f.add(fix("gps", 46.2, 5, 32_000), 32_100);
    assertEquals("the age is that of the moment it goes", 9, f.due(32_900)[16] & 255);
  }

  @Test
  public void theBetterProviderWinsUntilItFallsSilent() {
    PositionFeed f = new PositionFeed();
    f.wanted(true, 0);
    f.add(fix("network", 40.0, 30, 1_000), 1_000);
    assertEquals("better than nothing", 400_000_000, lat(f.due(1_000)));
    f.add(fix("gps", 41.0, 8, 2_000), 2_000);
    assertEquals(410_000_000, lat(f.due(2_000)));
    f.add(fix("network", 40.0, 30, 3_000), 3_000);
    assertNull("30 m against 8 m a second ago", f.due(3_000));
    f.add(fix("gps", 41.1, 14, 4_000), 4_000);
    assertEquals("the receiver's newest, though its last was sharper", 411_000_000, lat(f.due(4_000)));
    // Under a bridge: 14 m grow by a walker's 2 m every second.
    f.add(fix("network", 40.1, 30, 11_000), 11_000);
    assertNull(f.due(11_000));
    f.add(fix("network", 40.2, 30, 13_000), 13_000);
    assertEquals(402_000_000, lat(f.due(13_000)));
    f.add(fix("network", 40.3, 90, 14_000), 14_000);
    assertNull("never back to an older one", f.due(14_000));
  }

  @Test
  public void anOldPositionIsNoPosition() {
    PositionFeed f = new PositionFeed();
    f.wanted(true, 100_000);
    f.add(fix("gps", LAT, 5, 89_000), 100_000); // the last one the phone knew
    assertNull(f.due(100_000));
    f.add(fix("gps", LAT, 5, 92_000), 100_100);
    assertEquals(81, f.due(100_100)[16] & 255);
    f.add(fix("gps", LAT, 5, 0), 100_200); // a provider that does not say when
    assertNull(f.due(101_200));
  }

  @Test
  public void aMadeUpPositionIsNotLent() {
    PositionFeed f = new PositionFeed();
    f.wanted(true, 0);
    f.add(new PositionFeed.Fix("gps", LAT, LON, 5, 1, 90, NONE, true, 1_000), 1_000);
    f.add(fix("gps", 95, 5, 1_000), 1_000);
    f.add(fix("gps", LAT, Float.NaN, 1_000), 1_000);
    f.add(null, 1_000);
    assertNull(f.due(1_000));
    f.add(fix("network", LAT, 40, 1_000), 1_000);
    assertNotNull("the true one is not lost with it", f.due(1_000));
  }

  @Test
  public void theBearingIsRealOnlyForSomeoneWhoWalks() {
    double[][] cases = { // speed, bearing, its accuracy, flags
      {1.3, 90, NONE, 3}, {1.3, 90, 20, 3}, {1.3, 90, 46, 1}, {0.5, 90, NONE, 3}, {0.4, 90, NONE, 1},
      {0, 0, NONE, 1}, {NONE, 90, NONE, 0}, {1.3, NONE, NONE, 1}
    };
    for (double[] c : cases) {
      PositionFeed f = new PositionFeed();
      f.wanted(true, 0);
      f.add(new PositionFeed.Fix("gps", LAT, LON, 5, c[0], c[1], c[2], false, 1_000), 1_000);
      assertEquals(Arrays.toString(c), (int) c[3], f.due(1_000)[1]);
    }
  }

  // ---- The link: a position waits for everything else ----

  @Test
  public void onlyTheNewestPositionWaits() {
    PositionLane l = new PositionLane();
    assertNull(l.next());
    assertFalse(l.writing());
    byte[] a = {1}, b = {2};
    l.offer(a);
    l.offer(b);
    assertSame(b, l.next());
    assertTrue(l.writing());
    assertNull("one, not two", l.next());
    assertTrue("still the one on its way", l.writing());
    l.done();
    assertFalse(l.writing());
    l.offer(a);
    l.forget(); // the wristband let go
    assertNull(l.next());
  }

  /** The wristband disarms after 7 s without a heartbeat: one that comes during a position must not be left out. */
  @Test
  public void aPositionOnItsWayDoesNotSwallowTheHeartbeat() {
    PositionLane l = new PositionLane();
    assertFalse(l.leaveOut(false, false));
    assertTrue("a command is on its way: proof enough", l.leaveOut(true, false));
    assertTrue(l.leaveOut(false, true));
    l.offer(new byte[18]);
    l.next();
    assertFalse(l.leaveOut(true, false));
    assertTrue("another one waits already", l.leaveOut(true, true));
    l.done();
    assertTrue(l.leaveOut(true, false));
  }

  @Test
  public void theLinkWritesAPositionLastAndNeverBreaksForIt() throws Exception {
    String link = read("BleLink.java");
    String pump = link.substring(link.indexOf("private void pump() {"), link.indexOf("private byte[] nextCommand()"));
    assertTrue(pump.indexOf("nextCommand()") < pump.indexOf("pumpSetup()"));
    assertTrue(pump.contains("if (!pumpSetup()) pumpPosition();"));
    assertTrue(link.contains("position.leaveOut(busy, !queue.isEmpty())"));
    String send = link.substring(link.indexOf("void sendPosition("), link.indexOf("void forgetPosition("));
    assertFalse("never among the commands", send.contains("queue"));
    String configure = link.substring(link.indexOf("private void configure()"), link.indexOf("private void enableEvents()"));
    assertTrue("optional: older wristbands have none", configure.contains("s.getCharacteristic(Protocol.LOC)"));
    assertFalse(configure.contains("loc == null"));
    assertTrue("before the events are on", configure.indexOf("rest.linked(loc != null)") < configure.indexOf("enableEvents()"));
  }

  // ---- Who hears the request ----

  private static final class Sink implements LinkHub.PositionSink {
    final List<String> got = new ArrayList<>();

    @Override
    public void wanted(boolean want) {
      got.add("want " + want);
    }

    @Override
    public void linked(boolean up) {
      got.add("link " + up);
    }
  }

  @Test
  public void theHubHandsTheRequestOnOnceWhateverListens() {
    LinkHub hub =
        new LinkHub(
            new LinkHub.Backend() {
              @Override
              public BleLink open(BleLink.Listener events) {
                return null;
              }

              @Override
              public void close(BleLink link) {}
            });
    Sink sink = new Sink();
    hub.setPositionSink(sink);
    BleLink.Listener listener =
        new BleLink.Listener() {
          @Override
          public void status(String s) {}

          @Override
          public void event(byte[] p) {
            sink.got.add("event " + p[1]);
          }

          @Override
          public void ready(boolean r) {
            sink.got.add("ready " + r);
          }

          @Override
          public void found(BluetoothDevice d) {}
        };
    hub.attach(listener);
    hub.ready(true);
    hub.event(event(17, 1));
    hub.event(event(Protocol.EVT_STATUS, 1));
    hub.event(event(17, 0));
    hub.ready(false);
    // The band's ability is known before the screen chooses the service types in ready(true).
    assertEquals(
        Arrays.asList(
            "link true", "ready true", "want true", "event 17", "event 0", "want false", "event 17", "link false", "ready false"),
        sink.got);
    assertFalse("no link", hub.takesPosition());
    hub.sendPosition(new byte[18]); // nowhere to go
    hub.forgetPosition();
  }

  // ---- The foreground service needs the location type before the wristband asks ----

  @Test
  public void theServiceHoldsTheLocationTypeForAWristbandThatMayAsk() {
    int dev = BackgroundPolicy.TYPE_CONNECTED_DEVICE, loc = BackgroundPolicy.TYPE_LOCATION, mic = BackgroundPolicy.TYPE_MICROPHONE;
    assertFalse("a wristband with its own receiver", BackgroundPolicy.wantsLocation(false, false, false));
    assertTrue(BackgroundPolicy.wantsLocation(false, false, true));
    assertTrue(BackgroundPolicy.wantsLocation(true, false, false));
    assertTrue(BackgroundPolicy.wantsLocation(false, true, false));
    // The screen goes away: the microphone goes, a location type that is there stays for that wristband.
    assertEquals(dev | loc, BackgroundPolicy.typesWithoutScreen(34, true, true, true, dev | loc | mic));
    assertEquals(dev, BackgroundPolicy.typesWithoutScreen(34, true, true, false, dev | loc | mic));
    // Android 14+ refuses to add it off screen, and refuses it without the permission.
    assertEquals(dev, BackgroundPolicy.typesWithoutScreen(34, true, true, true, dev | mic));
    assertEquals(dev, BackgroundPolicy.typesWithoutScreen(34, true, false, true, dev | loc));
    assertEquals(0, BackgroundPolicy.typesWithoutScreen(28, true, true, true, 0));
  }

  @Test
  public void onlyTheWristbandThatHasShownItMayAsk() {
    String band = "AA:BB:CC:DD:EE:FF";
    assertTrue(BackgroundPolicy.bandAsksPosition(band, "aa:bb:cc:dd:ee:ff"));
    assertFalse(BackgroundPolicy.bandAsksPosition(band, "11:22:33:44:55:66"));
    assertFalse(BackgroundPolicy.bandAsksPosition("", ""));
    assertFalse(BackgroundPolicy.bandAsksPosition(null, band));
  }

  // ---- What the user is told, and what the code keeps to ----

  @Test
  public void thePositionIsNeitherKeptNorSentElsewhere() throws Exception {
    for (String file : new String[] {"PhonePosition.java", "PositionFeed.java", "PositionLane.java"}) {
      String s = read(file);
      for (String no : new String[] {"HttpsClient", "FileOutputStream", "Log.", "putFloat", "putLong", "Intent"})
        assertFalse(file + " " + no, s.contains(no));
    }
    String glue = read("PhonePosition.java");
    assertEquals("only which wristband may ask", 1, glue.split("\\.putString\\(", -1).length - 1);
    assertTrue(glue.contains("removeUpdates("));
    assertTrue("said under Gizlilik", read("AssistantActivity.java").contains("\"Konum: "));
  }
}
