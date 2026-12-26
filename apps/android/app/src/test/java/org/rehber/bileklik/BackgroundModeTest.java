package org.rehber.bileklik;

import static org.junit.Assert.*;

import android.bluetooth.BluetoothDevice;
import java.util.ArrayList;
import java.util.List;
import org.junit.Test;

/** Pure parts of "Arka planda çalış", the shared link, and the new wristband events. */
public class BackgroundModeTest {
  // ---- BackgroundPolicy ----

  @Test
  public void settingGatesEverything() {
    assertFalse(BackgroundPolicy.keepRunning(false, true));
    assertFalse(BackgroundPolicy.keepRunning(true, false)); // the system refused the service
    assertTrue(BackgroundPolicy.keepRunning(true, true));
  }

  @Test
  public void serviceTypesFollowPermissionsAndWhatRuns() {
    int dev = BackgroundPolicy.TYPE_CONNECTED_DEVICE, loc = BackgroundPolicy.TYPE_LOCATION,
        mic = BackgroundPolicy.TYPE_MICROPHONE;
    // Same values as android.content.pm.ServiceInfo.
    assertEquals(16, dev);
    assertEquals(8, loc);
    assertEquals(128, mic);
    assertEquals(0, BackgroundPolicy.serviceTypes(26, false, true, true, true, true));
    assertTrue(BackgroundPolicy.canStart(26, 0));
    assertEquals(dev, BackgroundPolicy.serviceTypes(29, false, true, true, false, true)); // no mic type on 29
    assertEquals(dev | loc | mic, BackgroundPolicy.serviceTypes(30, false, true, true, true, true));
    // Android 12+: Bluetooth permission is required for connectedDevice.
    assertEquals(0, BackgroundPolicy.serviceTypes(34, false, false, false, true, true));
    assertFalse(BackgroundPolicy.canStart(34, 0));
    assertEquals(loc, BackgroundPolicy.serviceTypes(34, false, true, false, true, true));
    // Location / microphone only while navigating / listening, and only with the permission.
    assertEquals(dev, BackgroundPolicy.serviceTypes(34, true, true, true, false, false));
    assertEquals(dev | mic, BackgroundPolicy.serviceTypes(34, true, false, true, true, true));
    assertEquals(dev | loc, BackgroundPolicy.serviceTypes(35, true, true, false, true, true));
    assertFalse(BackgroundPolicy.blockedSpeech(34, false).isEmpty());
    assertTrue(BackgroundPolicy.blockedSpeech(34, true).isEmpty());
    assertTrue(BackgroundPolicy.blockedSpeech(30, false).isEmpty());
  }

  @Test
  public void wakeLockOnlyInBackgroundAndOnlyForLinkOrWalk() {
    assertFalse(BackgroundPolicy.needsWakeLock(new BackgroundPolicy.State(true, true, true, true, false)));
    assertTrue(BackgroundPolicy.needsWakeLock(new BackgroundPolicy.State(true, false, false, false, true)));
    assertTrue(BackgroundPolicy.needsWakeLock(new BackgroundPolicy.State(false, true, false, false, true)));
    assertTrue(BackgroundPolicy.needsWakeLock(new BackgroundPolicy.State(false, false, true, false, true)));
    assertFalse(BackgroundPolicy.needsWakeLock(new BackgroundPolicy.State(false, false, false, true, true)));
    assertFalse(BackgroundPolicy.needsWakeLock(null));
  }

  @Test
  public void notificationSaysWhatRuns() {
    assertEquals(
        "Bileklik bağlı • rota takibi • çevre sesi",
        BackgroundPolicy.notificationText(new BackgroundPolicy.State(true, true, false, true, true)));
    assertEquals(
        "Bileklik bağlı değil • rota kaydı",
        BackgroundPolicy.notificationText(new BackgroundPolicy.State(false, false, true, false, true)));
    assertEquals(
        new BackgroundPolicy.State(true, false, false, false, true),
        new BackgroundPolicy.State(true, false, false, false, true));
    assertNotEquals(
        new BackgroundPolicy.State(true, false, false, false, true),
        new BackgroundPolicy.State(true, false, false, false, false));
  }

  @Test
  public void reconnectOnlyInBackgroundToAKnownBandAndNotTooOften() {
    long ok = BackgroundPolicy.RECONNECT_EVERY_MS;
    assertTrue(BackgroundPolicy.shouldReconnect(true, false, false, true, ok));
    assertFalse(BackgroundPolicy.shouldReconnect(false, false, false, true, ok));
    assertFalse(BackgroundPolicy.shouldReconnect(true, true, false, true, ok));
    assertFalse(BackgroundPolicy.shouldReconnect(true, false, true, true, ok));
    assertFalse(BackgroundPolicy.shouldReconnect(true, false, false, false, ok));
    assertFalse(BackgroundPolicy.shouldReconnect(true, false, false, true, ok - 1));
  }

  // ---- BatteryWarning ----

  @Test
  public void lowBatteryIsSpokenOncePerEpisode() {
    BatteryWarning w = new BatteryWarning();
    assertNull(w.onEvent(Protocol.EVT_STATUS, false, false, 3900));
    String first = w.onEvent(Protocol.EVT_LOW_BATTERY, false, false, 3440);
    assertNotNull(first);
    assertTrue(first, first.startsWith("Bileklik pili azaldı, yüzde "));
    assertTrue(first, first.contains("şarja tak"));
    // Flag stays on, more LOW_BATTERY events: silent.
    assertNull(w.onEvent(Protocol.EVT_STATUS, true, false, 3430));
    assertNull(w.onEvent(Protocol.EVT_LOW_BATTERY, true, false, 3420));
    // A flickering flag (one clear event) does not re-arm.
    assertNull(w.onEvent(Protocol.EVT_STATUS, false, false, 3460));
    assertNull(w.onEvent(Protocol.EVT_STATUS, true, false, 3440));
    assertTrue(w.inEpisode());
    // Charging ends the episode; the next low battery is spoken again.
    assertNull(w.onEvent(Protocol.EVT_STATUS, true, true, 3500));
    assertFalse(w.inEpisode());
    assertNotNull(w.onEvent(Protocol.EVT_STATUS, true, false, 3440));
    // Three clear events in a row also end it.
    for (int i = 0; i < BatteryWarning.CLEAR_EVENTS; i++)
      assertNull(w.onEvent(Protocol.EVT_STATUS, false, false, 3700));
    assertFalse(w.inEpisode());
    assertEquals(
        Protocol.describeExtendedEvent(Protocol.EVT_LOW_BATTERY, 0),
        w.onEvent(Protocol.EVT_LOW_BATTERY, false, false, 0));
  }

  // ---- Protocol: camera result and event names ----

  @Test
  public void cameraResultsAreDescribedAndSuccessIsSilent() {
    assertEquals("", Protocol.describeExtendedEvent(Protocol.EVT_CAMERA_RESULT, Protocol.CAM_OK));
    for (int code = 1; code <= Protocol.CAM_BATTERY; code++) {
      String msg = Protocol.describeExtendedEvent(Protocol.EVT_CAMERA_RESULT, code);
      assertFalse("code " + code, msg.isEmpty());
      assertFalse("code " + code + " must have its own text", msg.contains("kod"));
    }
    assertTrue(Protocol.describeExtendedEvent(Protocol.EVT_CAMERA_RESULT, Protocol.CAM_DARK).contains("karanlık"));
    // PoC codes added on 11 Dec 2026 (firmware/poc/PocRuntime.h ReadResult::Thermal / Battery).
    assertEquals(14, Protocol.CAM_THERMAL);
    assertEquals(15, Protocol.CAM_BATTERY);
    // One code for a warm band and for a camera that worked long (26 Dec 2026): no cause is claimed.
    String rests = Protocol.describeExtendedEvent(Protocol.EVT_CAMERA_RESULT, Protocol.CAM_THERMAL);
    assertTrue(rests, rests.contains("dinleniyor") && !rests.contains("ısın"));
    assertTrue(Protocol.describeExtendedEvent(Protocol.EVT_CAMERA_RESULT, Protocol.CAM_BATTERY).contains("acil yardım"));
    assertTrue(Protocol.describeExtendedEvent(Protocol.EVT_CAMERA_RESULT, 99).contains("kod 99"));
    assertFalse(Protocol.describeExtendedEvent(Protocol.EVT_LOW_BATTERY, 0).isEmpty());
    assertEquals("düşme onayı", Protocol.eventName(Protocol.EVT_FALL_CONFIRMED));
    assertEquals("bilinmeyen 42", Protocol.eventName(42));
  }

  /** The question before a factory reset names what the wristband deletes since 26 Dec 2026. */
  @Test
  public void aFactoryResetSaysWhatIsLost() {
    for (String lost : new String[] {"parola", "acil kişi", "alarm", "hatırlatıcı", "son cevap", "titreşim"})
      assertTrue(lost, WristbandSetupActivity.FACTORY_RESET.contains(lost));
    assertTrue(WristbandSetupActivity.FACTORY_RESET.contains("Sunucudaki kayıtlar silinmez"));
  }

  // ---- LinkHub ----

  private static final class Recorder implements BleLink.Listener {
    final List<String> got = new ArrayList<>();
    final String name;

    Recorder(String name) {
      this.name = name;
    }

    @Override
    public void status(String s) {
      got.add(name + ":status:" + s);
    }

    @Override
    public void event(byte[] p) {
      got.add(name + ":event:" + p[1]);
      p[1] = 99; // must not leak into the next listener
    }

    @Override
    public void ready(boolean r) {
      got.add(name + ":ready:" + r);
    }

    @Override
    public void found(BluetoothDevice d) {
      got.add(name + ":found");
    }
  }

  @Test
  public void oneLinkIsSharedAndClosedWithTheLastListener() {
    int[] opens = {0}, closes = {0};
    LinkHub hub =
        new LinkHub(
            new LinkHub.Backend() {
              @Override
              public BleLink open(BleLink.Listener events) {
                opens[0]++;
                return null;
              }

              @Override
              public void close(BleLink link) {
                closes[0]++;
              }
            });
    Recorder main = new Recorder("main"), setup = new Recorder("setup");
    hub.attach(main);
    hub.attach(setup);
    hub.attach(setup); // twice is once
    assertEquals(1, opens[0]);
    assertEquals(2, hub.listenerCount());
    hub.status("Bağlanıyor");
    hub.event(new byte[] {1, 10, 0, 0, 0, 0, 0, 0});
    hub.ready(true);
    hub.found(null);
    assertEquals(
        java.util.Arrays.asList("main:status:Bağlanıyor", "main:event:10", "main:ready:true", "main:found"),
        main.got);
    assertEquals(
        java.util.Arrays.asList("setup:status:Bağlanıyor", "setup:event:10", "setup:ready:true", "setup:found"),
        setup.got);
    hub.detach(setup, false);
    assertEquals(0, closes[0]); // MainActivity still uses it
    assertTrue(hub.isOpen());
    hub.detach(main, true); // configuration change: keep the connection for the new instance
    assertEquals(0, closes[0]);
    Recorder again = new Recorder("again");
    hub.attach(again);
    assertEquals(1, opens[0]); // same link, not reopened
    hub.detach(again, false);
    assertEquals(1, closes[0]);
    assertFalse(hub.isOpen());
    hub.attach(main);
    assertEquals(2, opens[0]);
  }
}
